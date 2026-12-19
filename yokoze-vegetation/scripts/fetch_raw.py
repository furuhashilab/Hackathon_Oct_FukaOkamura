"""環境省「現存植生図2024 関東ブロック」から横瀬町周辺の植生ポリゴンを取得する（RAW データ）。

取得範囲は YOKOZE Atlas の「横瀬町境界 3km バッファ」の外接矩形。
範囲に交差するポリゴンを、切り抜かずにそのまま GeoJSON（WGS84）で保存する。

使い方: python3 scripts/fetch_raw.py
出力:  data/raw/veg2024bk3_yokoze_bbox_raw.geojson
"""
import json
import urllib.parse
import urllib.request

URL = "https://svr-moej.gisservice.jp/arcgis/rest/services/Hosted/veg2024bk3/FeatureServer/0/query"
BBOX = "139.059873,35.905407,139.205590,36.030570"  # 横瀬町境界 3km バッファの外接矩形
OUT = "data/raw/veg2024bk3_yokoze_bbox_raw.geojson"
PAGE = 1000


def main():
    params = dict(
        where="1=1", geometry=BBOX, geometryType="esriGeometryEnvelope", inSR="4326",
        spatialRel="esriSpatialRelIntersects", outFields="*", outSR="4326",
        returnGeometry="true", orderByFields="fid", resultRecordCount=str(PAGE), f="geojson",
    )
    features, offset = [], 0
    while True:
        query = urllib.parse.urlencode(dict(params, resultOffset=str(offset)))
        with urllib.request.urlopen(f"{URL}?{query}", timeout=120) as res:
            page = json.load(res)["features"]
        features += page
        if len(page) < PAGE:
            break
        offset += len(page)

    with open(OUT, "w", encoding="utf-8") as fp:
        json.dump({"type": "FeatureCollection", "features": features}, fp, ensure_ascii=False)
    print(f"{len(features)} features -> {OUT}")


if __name__ == "__main__":
    main()
