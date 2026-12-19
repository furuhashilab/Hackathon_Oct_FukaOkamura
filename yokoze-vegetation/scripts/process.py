"""RAW の植生図（横瀬町周辺の矩形範囲）を横瀬川流域で切り抜き、面積を付与する。

使い方: python3 scripts/process.py
入力:  data/raw/veg2024bk3_yokoze_bbox_raw.geojson
       data/reference/YOKOZEriverWatershed.geojson
出力:  data/processed/YOKOZEatlas2026_morigawa_vegetation2024_v0.1.0_FO.geojson
       data/processed/YOKOZEatlas2026_morigawa_vegetation2024_stats_v0.1.0_FO.csv
"""
import collections
import csv
import json

import shapely
import shapely.ops
from pyproj import Transformer
from shapely.geometry import mapping, shape

RAW = "data/raw/veg2024bk3_yokoze_bbox_raw.geojson"
WATERSHED = "data/reference/YOKOZEriverWatershed.geojson"
OUT = "data/processed/YOKOZEatlas2026_morigawa_vegetation2024_v0.1.0_FO.geojson"
STATS = "data/processed/YOKOZEatlas2026_morigawa_vegetation2024_stats_v0.1.0_FO.csv"

# 面積計算用：平面直角座標系 第IX系（JGD2011, 埼玉県）
to_m = Transformer.from_crs(4326, 6677, always_xy=True).transform


def area_m2(geom):
    return shapely.ops.transform(to_m, geom).area


def polygons(geom):
    if geom.geom_type == "Polygon":
        return [geom]
    if geom.geom_type in ("MultiPolygon", "GeometryCollection"):
        return [p for g in geom.geoms for p in polygons(g)]
    return []


def main():
    ws = shape(json.load(open(WATERSHED, encoding="utf-8"))["features"][0]["geometry"])
    ws = shapely.make_valid(ws)
    shapely.prepare(ws)

    out = []
    by_degree, by_class = collections.defaultdict(float), collections.defaultdict(float)
    for f in json.load(open(RAW, encoding="utf-8"))["features"]:
        g = shapely.make_valid(shape(f["geometry"]))
        if not ws.intersects(g):
            continue
        parts = [p for p in polygons(ws.intersection(g)) if area_m2(p) >= 1]
        if not parts:
            continue
        clipped = parts[0] if len(parts) == 1 else shapely.MultiPolygon(parts)
        a = area_m2(clipped)
        p = f["properties"]
        props = {
            "src_fid": p["fid"],
            "凡例コード": p["凡例コード"],
            "凡例名": p["凡例名"],
            "植生自然度": int(p["植生自然度"]),
            "植生自然度区分": p["植生自然度区分"],
            "植生区分": p["植生区分"],
            "作成年度": p["作成年度"],
            "面積_m2": round(a, 1),
        }
        geom = shapely.set_precision(clipped, 1e-7)
        out.append({"type": "Feature", "properties": props, "geometry": mapping(geom)})
        by_degree[(props["植生自然度"], props["植生自然度区分"])] += a
        by_class[props["植生区分"]] += a

    with open(OUT, "w", encoding="utf-8") as fp:
        json.dump({"type": "FeatureCollection", "features": out}, fp, ensure_ascii=False, separators=(",", ":"))

    total = sum(by_degree.values())
    with open(STATS, "w", encoding="utf-8", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(["集計項目", "値", "名称", "面積_km2", "割合_%"])
        for (deg, name), a in sorted(by_degree.items()):
            w.writerow(["植生自然度", deg, name, round(a / 1e6, 3), round(a / total * 100, 1)])
        for name, a in sorted(by_class.items(), key=lambda x: -x[1]):
            w.writerow(["植生区分", name, name, round(a / 1e6, 3), round(a / total * 100, 1)])

    print(f"{len(out)} features, {total / 1e6:.2f} km2 (watershed {area_m2(ws) / 1e6:.2f} km2)")


if __name__ == "__main__":
    main()
