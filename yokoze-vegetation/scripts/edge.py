"""横瀬川流域の「森と暮らしの境界（里山エッジ）」を求める。

暮らしの場 = 植生図の住宅地・市街地・農地・公園墓地（LIVING_LEGENDS）＋ 国土地理院の建物
            （造成地・工場地帯・竹林・ニセアカシア群落は含めない。造成地・工場地帯の中の建物も除く）
森        = 植生自然度 6・7・9（植林地・二次林・自然林）

森の各部分について、次の 3 つを求める。
- 暮らしの場からの直線距離（0〜50m / 50〜100m / 100〜200m / 200m以上 の帯に分ける）
- 道のり：暮らしの場から道路を通って、その森の入口（森から 30m 以内の道路上の点）までの距離
- 平均傾斜：国土地理院の標高（5m メッシュ）から計算

使い方: python3 scripts/edge.py   （先に process.py と fetch_gsi.py を実行しておく）
入力:  data/processed/YOKOZEatlas2026_morigawa_vegetation2024_v0.1.0_FO.geojson
       data/raw/gsi_bvmap_building_raw.geojson, gsi_bvmap_road_raw.geojson, gsi_dem_yokoze_raw.tif
出力:  data/processed/YOKOZEatlas2026_morigawa_satoyama-edge_v0.2.0_FO.geojson
         … 森と暮らしの場が接する境界線
       data/processed/YOKOZEatlas2026_morigawa_forest-distance_v0.2.0_FO.geojson
         … 森を暮らしの場からの距離で分けたポリゴン（道のり・傾斜・候補つき）
       data/processed/YOKOZEatlas2026_morigawa_building_v0.2.0_FO.geojson
         … 計算に使った建物（流域とその周り、重複を除いたもの）
       data/processed/YOKOZEatlas2026_morigawa_satoyama-edge-stats_v0.2.0_FO.csv
         … 集計
"""
import collections
import csv
import json
import math

import networkx as nx
import numpy as np
import rasterio
import rasterio.features
import shapely
import shapely.ops
from pyproj import Transformer
from shapely.geometry import box, mapping, shape
from shapely.strtree import STRtree

VEG = "data/processed/YOKOZEatlas2026_morigawa_vegetation2024_v0.1.0_FO.geojson"
WATERSHED = "data/reference/YOKOZEriverWatershed.geojson"
RAW_BUILDING = "data/raw/gsi_bvmap_building_raw.geojson"
RAW_ROAD = "data/raw/gsi_bvmap_road_raw.geojson"
RAW_DEM = "data/raw/gsi_dem_yokoze_raw.tif"
OUT = "data/processed/YOKOZEatlas2026_morigawa_{}_v0.2.0_FO"

# 暮らしの場とみなす植生図の凡例と、地図に出すときのまとめ方
LIVING_LEGENDS = {
    "市街地": "住宅地・市街地",
    "緑の多い住宅地": "住宅地・市街地",
    "水田雑草群落": "農地",
    "畑雑草群落": "農地",
    "果樹園": "農地",
    "茶畑": "農地",
    "残存・植栽樹群をもった公園、墓地等": "公園・墓地",
}
NOT_LIVING_LEGENDS = ("造成地", "工場地帯")  # この中にある建物は暮らしの場に含めない
FOREST = {6: "植林地", 7: "二次林", 9: "自然林"}
BANDS = [(0, 50, "0〜50m"), (50, 100, "50〜100m"), (100, 200, "100〜200m"), (200, None, "200m以上")]

ENTRANCE_M = 30      # 森の入口とみなす、森から道路までの距離
WALK_M = 400         # 徒歩 5 分（不動産の表示に関する公正競争規約の 1 分 = 80m）
MAX_ROUTE_M = 5000   # 道のりを計算する上限
# 傾斜区分（林野庁「森林作業道作設指針」の区分）
SLOPE_CLASSES = [(15, "緩傾斜（15°未満）"), (30, "中傾斜（15〜30°）"), (35, "急傾斜（30〜35°）"), (90, "急峻（35°以上）")]

to_m = Transformer.from_crs(4326, 6677, always_xy=True).transform     # 平面直角座標系 第IX系
to_deg = Transformer.from_crs(6677, 4326, always_xy=True).transform
m_to_merc = Transformer.from_crs(6677, 3857, always_xy=True).transform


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
    """WGS84 に戻し、約 1cm 単位に丸める。丸めて消えるほど小さい図形は None。"""
    g = shapely.set_precision(shapely.ops.transform(to_deg, geom), 1e-7)
    return None if g.is_empty else mapping(g)


def write(path, features):
    features = [f for f in features if f["geometry"] is not None]
    with open(path, "w", encoding="utf-8") as fp:
        json.dump({"type": "FeatureCollection", "features": features}, fp, ensure_ascii=False, separators=(",", ":"))
    return len(features)


def tile_bounds(tile):
    """'z/x/y' のタイルの範囲（経緯度）。"""
    z, x, y = map(int, tile.split("/"))
    n = 2 ** z
    lon = lambda i: i / n * 360 - 180
    lat = lambda j: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * j / n))))
    return box(lon(x), lat(y + 1), lon(x + 1), lat(y))


def slope_class(deg):
    for limit, name in SLOPE_CLASSES:
        if deg < limit:
            return name
    return SLOPE_CLASSES[-1][1]


def load_buildings(area, exclude):
    """建物の外形（面のみ）を読み、タイルの重なりで重複したものと、exclude の中にあるものを除く。"""
    shapely.prepare(exclude)
    seen, out = set(), []
    for f in json.load(open(RAW_BUILDING, encoding="utf-8"))["features"]:
        if f["geometry"]["type"] not in ("Polygon", "MultiPolygon"):
            continue
        g = shapely.make_valid(shape(f["geometry"])).intersection(tile_bounds(f["properties"]["tile"]))
        if g.is_empty:
            continue
        g = shapely.ops.transform(to_m, g)
        if not area.intersects(g) or exclude.contains(g.centroid):
            continue
        key = (round(g.centroid.x), round(g.centroid.y), round(g.area))
        if key in seen:
            continue
        seen.add(key)
        out.append(g)
    return out


def road_graph():
    """道路中心線（自動車専用道を除く）から、交点でつながったネットワークを作る。"""
    graph = nx.Graph()
    for f in json.load(open(RAW_ROAD, encoding="utf-8"))["features"]:
        p = f["properties"]
        if not (2700 <= (p.get("ftCode") or 0) < 2800) or p.get("motorway") == 1:
            continue
        # タイルの余白部分を切り落としてから、1m 単位でそろえてタイルの継ぎ目をつなぐ
        g = shape(f["geometry"]).intersection(tile_bounds(p["tile"]))
        for line in lines(g):
            pts = [tuple(round(c) for c in to_m(x, y)) for x, y in line.coords]
            for a, b in zip(pts, pts[1:]):
                if a != b:
                    graph.add_edge(a, b, weight=math.dist(a, b))
    return graph


def mean_slopes(geoms):
    """各ポリゴン内の平均傾斜（度）。"""
    with rasterio.open(RAW_DEM) as src:
        dem = src.read(1).astype(np.float64)
        tr = src.transform
        rows = np.arange(dem.shape[0])
        # Web メルカトルの 1 画素の実際の大きさ（緯度で縮む）
        lat = np.degrees(np.arctan(np.sinh((tr.f + rows * tr.e + tr.e / 2) / 6378137.0)))
        px = tr.a * np.cos(np.radians(lat))[:, None]
        gy, gx = np.gradient(dem)
        slope = np.degrees(np.arctan(np.hypot(gx / px, gy / px)))
        labels = rasterio.features.rasterize(
            ((shapely.ops.transform(m_to_merc, g), i + 1) for i, g in enumerate(geoms)),
            out_shape=dem.shape, transform=tr, fill=0, dtype="int32", all_touched=False)
    ok = (labels > 0) & np.isfinite(slope)
    s = np.bincount(labels[ok], weights=slope[ok], minlength=len(geoms) + 1)
    n = np.bincount(labels[ok], minlength=len(geoms) + 1)
    return [float(s[i + 1] / n[i + 1]) if n[i + 1] else None for i in range(len(geoms))]


def candidate(kind, band, route, slope):
    if (kind in ("自然林", "二次林") and band in ("0〜50m", "50〜100m")
            and route is not None and route <= WALK_M and slope is not None and slope < 30):
        return "体験"    # 暮らしの場から 100m 以内・道を通って徒歩 5 分以内・傾斜 30°未満の自然林・二次林
    if kind == "植林地" and band == "0〜50m":
        return "手入れ"  # 暮らしの場から 50m 以内の植林地
    return ""


def main():
    ws = shapely.ops.transform(to_m, shapely.make_valid(shape(json.load(open(WATERSHED))["features"][0]["geometry"])))
    area = ws.buffer(300)

    living_veg, forest, not_living = [], [], []
    for f in json.load(open(VEG, encoding="utf-8"))["features"]:
        p = f["properties"]
        g = shapely.make_valid(shapely.ops.transform(to_m, shape(f["geometry"])))
        if p["凡例名"] in LIVING_LEGENDS:
            living_veg.append((p, g))
        elif p["植生自然度"] in FOREST:
            forest.append((p, g))
        elif p["凡例名"] in NOT_LIVING_LEGENDS:
            not_living.append(g)

    buildings = load_buildings(area, shapely.union_all(not_living))
    living_all = shapely.union_all([g for _, g in living_veg] + buildings)
    print(f"buildings {len(buildings)}")

    # ---- 境界線：森の外周のうち、暮らしの場（植生図）に接している部分 ----
    tree = STRtree([g for _, g in living_veg])
    edges = []
    for fp, fg in forest:
        ring = fg.boundary
        for i in tree.query(ring, predicate="intersects"):
            lp, lg = living_veg[i]
            shared = [l for l in lines(ring.intersection(lg.buffer(0.5))) if l.length >= 1]
            if not shared:
                continue
            geom = shapely.line_merge(shapely.MultiLineString(shared)) if len(shared) > 1 else shared[0]
            edges.append({"type": "Feature", "geometry": out_geom(geom), "properties": {
                "森の種類": FOREST[fp["植生自然度"]],
                "森の凡例名": fp["凡例名"],
                "接する土地": LIVING_LEGENDS[lp["凡例名"]],
                "接する土地の凡例名": lp["凡例名"],
                "長さ_m": round(geom.length, 1),
            }})

    # ---- 距離帯：森を暮らしの場からの直線距離で分ける ----
    rings = []
    for lo, hi, label in BANDS:
        outer = living_all.buffer(hi, quad_segs=8) if hi else None
        inner = living_all.buffer(lo, quad_segs=8) if lo else living_all
        rings.append((label, outer, inner))
    pieces = []
    for fp, fg in forest:
        for label, outer, inner in rings:
            piece = (fg.intersection(outer) if outer is not None else fg).difference(inner)
            parts = [p for p in polygons(piece) if p.area >= 1]
            if parts:
                geom = parts[0] if len(parts) == 1 else shapely.MultiPolygon(parts)
                pieces.append((fp, label, geom))

    # ---- 道のり：暮らしの場の中や近く（30m 以内）の道路から、道路網を通って森の入口まで ----
    graph = road_graph()
    nodes = list(graph.nodes)
    node_pts = shapely.points(np.array(nodes, dtype=float))
    near_living = living_all.buffer(ENTRANCE_M)
    shapely.prepare(near_living)
    sources = [n for n, inside in zip(nodes, shapely.contains(near_living, node_pts)) if inside]
    route = nx.multi_source_dijkstra_path_length(graph, sources, cutoff=MAX_ROUTE_M, weight="weight")
    node_tree = STRtree(node_pts)
    print(f"road nodes {len(nodes)}, sources {len(sources)}, reached {len(route)}")

    def route_to(geom):
        best = None
        for i in node_tree.query(geom.buffer(ENTRANCE_M), predicate="intersects"):
            d = route.get(nodes[i])
            if d is not None and (best is None or d < best):
                best = d
        return best

    slopes = mean_slopes([g for _, _, g in pieces])

    dist = []
    for (fp, label, geom), slope in zip(pieces, slopes):
        kind = FOREST[fp["植生自然度"]]
        r = route_to(geom)
        dist.append({"type": "Feature", "geometry": out_geom(geom), "properties": {
            "森の種類": kind,
            "凡例名": fp["凡例名"],
            "距離帯": label,
            "道のり_m": None if r is None else round(r),
            "平均傾斜_度": None if slope is None else round(slope, 1),
            "傾斜区分": None if slope is None else slope_class(slope),
            "候補": candidate(kind, label, r, slope),
            "面積_m2": round(geom.area, 1),
        }})

    write(OUT.format("satoyama-edge") + ".geojson", edges)
    write(OUT.format("forest-distance") + ".geojson", dist)
    n_buildings = write(OUT.format("building") + ".geojson",
          [{"type": "Feature", "properties": {}, "geometry": out_geom(g)} for g in buildings])

    # ---- 集計 ----
    rows = []
    edge_len = collections.defaultdict(float)
    for e in edges:
        p = e["properties"]
        edge_len[(p["森の種類"], p["接する土地"])] += p["長さ_m"]
    for (k, l), v in sorted(edge_len.items()):
        rows.append(["境界線の長さ_km", k, l, round(v / 1000, 2)])

    area_by = collections.defaultdict(float)
    total = collections.defaultdict(float)
    cand = collections.defaultdict(float)
    for d in dist:
        p = d["properties"]
        area_by[(p["森の種類"], p["距離帯"])] += p["面積_m2"]
        total[p["森の種類"]] += p["面積_m2"]
        if p["候補"]:
            cand[p["候補"]] += p["面積_m2"]
        if p["候補"] == "手入れ":
            area_by[("手入れの候補", p["傾斜区分"])] += p["面積_m2"]
    for kind in FOREST.values():
        for _, _, label in BANDS:
            a = area_by[(kind, label)]
            rows.append(["森の面積_ha", kind, label, round(a / 1e4, 1)])
            rows.append(["森の面積の割合_%", kind, label, round(a / total[kind] * 100, 1)])
    for k in ("体験", "手入れ"):
        rows.append(["候補の面積_ha", k, "", round(cand[k] / 1e4, 1)])
    for _, name in SLOPE_CLASSES:
        rows.append(["手入れの候補の傾斜別面積_ha", "手入れ", name, round(area_by[("手入れの候補", name)] / 1e4, 1)])
    rows.append(["建物の数", "流域とその周り300m", "", n_buildings])

    with open(OUT.format("satoyama-edge-stats") + ".csv", "w", encoding="utf-8", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(["集計項目", "森の種類・候補", "区分", "値"])
        w.writerows(rows)

    print(f"edges {len(edges)} ({sum(edge_len.values()) / 1000:.1f} km), distance pieces {len(dist)}")


if __name__ == "__main__":
    main()
