#!/usr/bin/env bash
# 加工済み GeoJSON（process.py, edge.py の出力）から FlatGeobuf と PMTiles を作る。
# 必要なもの: GDAL (ogr2ogr), tippecanoe, Python 3
set -euo pipefail
cd "$(dirname "$0")/.."

D=data/processed
P=$D/YOKOZEatlas2026_morigawa_vegetation2024_v0.1.0_FO
EDGE=$D/YOKOZEatlas2026_morigawa_satoyama-edge_v0.2.0_FO
DIST=$D/YOKOZEatlas2026_morigawa_forest-distance_v0.2.0_FO
BLDG=$D/YOKOZEatlas2026_morigawa_building_v0.2.0_FO
AROUND=$(mktemp --suffix=.geojson)
trap 'rm -f "$AROUND"' EXIT

ogr2ogr -f FlatGeobuf "$P.fgb" "$P.geojson" -nln vegetation
ogr2ogr -f FlatGeobuf "$EDGE.fgb" "$EDGE.geojson" -nln edge
ogr2ogr -f FlatGeobuf "$DIST.fgb" "$DIST.geojson" -nln distance
ogr2ogr -f FlatGeobuf "$BLDG.fgb" "$BLDG.geojson" -nln building

# 周辺部（横瀬町境界 3km バッファ内）は表示に使う属性だけに絞り、バッファで切り抜く
python3 - "$AROUND" <<'PY'
import json, sys
import shapely
from shapely.geometry import mapping, shape
buf = shape(json.load(open("data/reference/YokozeTownBoundary_OSM_3kmBuffer.geojson"))["features"][0]["geometry"])
d = json.load(open("data/raw/veg2024bk3_yokoze_bbox_raw.geojson", encoding="utf-8"))
out = []
for f in d["features"]:
    g = shapely.make_valid(shape(f["geometry"])).intersection(buf)
    if g.is_empty or g.area == 0:
        continue
    p = f["properties"]
    out.append({"type": "Feature", "geometry": mapping(g), "properties": {
        "凡例名": p["凡例名"], "植生自然度": int(p["植生自然度"]),
        "植生自然度区分": p["植生自然度区分"], "植生区分": p["植生区分"]}})
json.dump({"type": "FeatureCollection", "features": out}, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False)
PY

tippecanoe -q -f -o "$P.pmtiles" -Z9 -z15 --detect-shared-borders \
  --no-tile-size-limit --no-feature-limit \
  -L vegetation:"$P.geojson" -L around:"$AROUND" \
  -L edge:"$EDGE.geojson" -L distance:"$DIST.geojson" \
  -L building:"$BLDG.geojson"
