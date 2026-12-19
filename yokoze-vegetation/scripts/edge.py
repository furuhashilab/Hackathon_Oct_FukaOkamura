"""横瀬川流域の「森と暮らしの境界（里山エッジ）」を求める。

暮らしの場 = 植生自然度 1〜3（市街地等・農耕地（水田・畑）・農耕地（樹園地））
森        = 植生自然度 6・7・9（植林地・二次林・自然林）

使い方: python3 scripts/edge.py   （先に scripts/process.py を実行しておく）
入力:  data/processed/YOKOZEatlas2026_morigawa_vegetation2024_v0.1.0_FO.geojson
出力:  data/processed/YOKOZEatlas2026_morigawa_satoyama-edge_v0.1.0_FO.geojson
         … 森と暮らしの場が接する境界線（どの森と、どの土地が接しているか）
       data/processed/YOKOZEatlas2026_morigawa_forest-distance_v0.1.0_FO.geojson
         … 森を「暮らしの場からの距離」で 4 つの帯に分けたポリゴン
       data/processed/YOKOZEatlas2026_morigawa_satoyama-edge-stats_v0.1.0_FO.csv
         … 集計
"""
import collections
import csv
import json

import shapely
import shapely.ops
from pyproj import Transformer
from shapely.geometry import mapping, shape
from shapely.strtree import STRtree

VEG = "data/processed/YOKOZEatlas2026_morigawa_vegetation2024_v0.1.0_FO.geojson"
EDGE = "data/processed/YOKOZEatlas2026_morigawa_satoyama-edge_v0.1.0_FO.geojson"
DIST = "data/processed/YOKOZEatlas2026_morigawa_forest-distance_v0.1.0_FO.geojson"
STATS = "data/processed/YOKOZEatlas2026_morigawa_satoyama-edge-stats_v0.1.0_FO.csv"

LIVING = {1: "市街地等", 2: "農耕地（水田・畑）", 3: "農耕地（樹園地）"}
FOREST = {6: "植林地", 7: "二次林", 9: "自然林"}
BANDS = [(0, 50, "0〜50m"), (50, 100, "50〜100m"), (100, 200, "100〜200m"), (200, None, "200m以上")]

# 計算は平面直角座標系 第IX系（JGD2011, EPSG:6677）、出力は WGS84
to_m = Transformer.from_crs(4326, 6677, always_xy=True).transform
to_deg = Transformer.from_crs(6677, 4326, always_xy=True).transform


def polygons(geom):
    if geom.geom_type == "Polygon":
        return [geom]
    if geom.geom_type in ("MultiPolygon", "GeometryCollection"):
        return [p for g in geom.geoms for p in polygons(g)]
    return []


def lines(geom):
    if geom.geom_type == "LineString":
        return [geom]
    if geom.geom_type in ("MultiLineString", "GeometryCollection"):
        return [l for g in geom.geoms for l in lines(g)]
    return []


def out_geom(geom):
    return mapping(shapely.set_precision(shapely.ops.transform(to_deg, geom), 1e-7))


def candidate(kind, band):
    """距離帯と森の種類から、活動の候補を決める。"""
    if kind in ("自然林", "二次林") and band in ("0〜50m", "50〜100m"):
        return "体験"   # 暮らしの場から 100m 以内の自然林・二次林
    if kind == "植林地" and band == "0〜50m":
        return "手入れ"  # 暮らしの場に 50m 以内で接する植林地
    return ""


def main():
    feats = json.load(open(VEG, encoding="utf-8"))["features"]
    living, forest = [], []
    for f in feats:
        p = f["properties"]
        g = shapely.make_valid(shapely.ops.transform(to_m, shape(f["geometry"])))
        if p["植生自然度"] in LIVING:
            living.append((p, g))
        elif p["植生自然度"] in FOREST:
            forest.append((p, g))

    living_all = shapely.union_all([g for _, g in living])

    # ---- 境界線：森ポリゴンの外周のうち、暮らしの場に接している部分 ----
    tree = STRtree([g for _, g in living])
    edges = []
    for fp, fg in forest:
        ring = fg.boundary
        for i in tree.query(ring, predicate="intersects"):
            lp, lg = living[i]
            shared = [l for l in lines(ring.intersection(lg.buffer(0.5))) if l.length >= 1]
            if not shared:
                continue
            geom = shapely.line_merge(shapely.MultiLineString(shared)) if len(shared) > 1 else shared[0]
            edges.append({"type": "Feature", "geometry": out_geom(geom), "properties": {
                "森の種類": FOREST[fp["植生自然度"]],
                "森の凡例名": fp["凡例名"],
                "接する土地": LIVING[lp["植生自然度"]],
                "接する土地の凡例名": lp["凡例名"],
                "長さ_m": round(geom.length, 1),
            }})

    # ---- 距離帯：森を暮らしの場からの距離で分ける ----
    rings = []
    for lo, hi, label in BANDS:
        outer = living_all.buffer(hi, quad_segs=8) if hi else None
        inner = living_all.buffer(lo, quad_segs=8) if lo else living_all
        rings.append((label, outer, inner))

    dist = []
    for fp, fg in forest:
        kind = FOREST[fp["植生自然度"]]
        for label, outer, inner in rings:
            piece = fg.intersection(outer) if outer is not None else fg
            piece = piece.difference(inner)
            parts = [p for p in polygons(piece) if p.area >= 1]
            if not parts:
                continue
            geom = parts[0] if len(parts) == 1 else shapely.MultiPolygon(parts)
            dist.append({"type": "Feature", "geometry": out_geom(geom), "properties": {
                "森の種類": kind,
                "凡例名": fp["凡例名"],
                "距離帯": label,
                "候補": candidate(kind, label),
                "面積_m2": round(geom.area, 1),
            }})

    for path, fs in ((EDGE, edges), (DIST, dist)):
        with open(path, "w", encoding="utf-8") as fp:
            json.dump({"type": "FeatureCollection", "features": fs}, fp, ensure_ascii=False, separators=(",", ":"))

    # ---- 集計 ----
    rows = []
    edge_len = collections.defaultdict(float)
    for e in edges:
        p = e["properties"]
        edge_len[(p["森の種類"], p["接する土地"])] += p["長さ_m"]
    for (k, l), v in sorted(edge_len.items()):
        rows.append(["境界線の長さ_km", k, l, round(v / 1000, 2)])

    area = collections.defaultdict(float)
    total = collections.defaultdict(float)
    cand = collections.defaultdict(float)
    for d in dist:
        p = d["properties"]
        area[(p["森の種類"], p["距離帯"])] += p["面積_m2"]
        total[p["森の種類"]] += p["面積_m2"]
        if p["候補"]:
            cand[p["候補"]] += p["面積_m2"]
    for kind in FOREST.values():
        for _, _, label in BANDS:
            a = area[(kind, label)]
            rows.append(["森の面積_ha", kind, label, round(a / 1e4, 1)])
            rows.append(["森の面積の割合_%", kind, label, round(a / total[kind] * 100, 1)])
    for k in ("体験", "手入れ"):
        rows.append(["候補の面積_ha", k, "", round(cand[k] / 1e4, 1)])

    with open(STATS, "w", encoding="utf-8", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(["集計項目", "森の種類・候補", "区分", "値"])
        w.writerows(rows)

    print(f"edges {len(edges)} ({sum(edge_len.values()) / 1000:.1f} km), distance pieces {len(dist)}")


if __name__ == "__main__":
    main()
