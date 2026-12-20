"""国土地理院のタイルから、横瀬川流域とその周りの建物・道路・標高を取得する（RAW データ）。

- 建物・道路：地理院地図Vector（ベクトルタイル experimental_bvmap, ズーム 16）
- 標高：数値標高モデル 5m メッシュ（dem5a_png, ズーム 15）。欠けている所は 10m メッシュ（dem_png, ズーム 14）で補う

使い方: python3 scripts/fetch_gsi.py
出力:  data/raw/gsi_bvmap_building_raw.geojson   … 建物の外形（属性はタイルのまま）
       data/raw/gsi_bvmap_road_raw.geojson       … 道路中心線（属性はタイルのまま）
       data/raw/gsi_dem_yokoze_raw.tif           … 標高（m, EPSG:3857 の GeoTIFF）
必要なもの: Python 3, mapbox-vector-tile, numpy, pillow, rasterio
"""
import io
import json
import math
import time
import urllib.error
import urllib.request

import mapbox_vector_tile
import numpy as np
import rasterio
from PIL import Image
from rasterio.transform import from_origin

# 横瀬川流域の外接矩形に、道をたどるための余白（約 1km）を足した範囲
WEST, SOUTH, EAST, NORTH = 139.073, 35.917, 139.190, 36.036

BVMAP = "https://cyberjapandata.gsi.go.jp/xyz/experimental_bvmap/{z}/{x}/{y}.pbf"
DEM5 = "https://cyberjapandata.gsi.go.jp/xyz/dem5a_png/{z}/{x}/{y}.png"
DEM10 = "https://cyberjapandata.gsi.go.jp/xyz/dem_png/{z}/{x}/{y}.png"

OUT_BUILDING = "data/raw/gsi_bvmap_building_raw.geojson"
OUT_ROAD = "data/raw/gsi_bvmap_road_raw.geojson"
OUT_DEM = "data/raw/gsi_dem_yokoze_raw.tif"

R = 6378137.0  # Web メルカトルの地球半径


def tile_range(z):
    def tx(lon):
        return int((lon + 180) / 360 * 2 ** z)

    def ty(lat):
        r = math.radians(lat)
        return int((1 - math.asinh(math.tan(r)) / math.pi) / 2 * 2 ** z)

    return range(tx(WEST), tx(EAST) + 1), range(ty(NORTH), ty(SOUTH) + 1)


def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as res:
                return res.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 ** attempt)
        except urllib.error.URLError:
            time.sleep(2 ** attempt)
    raise RuntimeError(f"failed: {url}")


def to_lonlat(z, x, y, px, py, extent):
    n = 2 ** z
    lon = (x + px / extent) / n * 360 - 180
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y + py / extent) / n))))
    return [round(lon, 7), round(lat, 7)]


def convert(coords, f):
    if isinstance(coords[0], (int, float)):
        return f(*coords)
    return [convert(c, f) for c in coords]


def fetch_vector():
    z = 16
    xs, ys = tile_range(z)
    buildings, roads = [], []
    for x in xs:
        for y in ys:
            data = get(BVMAP.format(z=z, x=x, y=y))
            if not data:
                continue
            tile = mapbox_vector_tile.decode(data, default_options={"y_coord_down": True})
            for name, out in (("building", buildings), ("road", roads)):
                layer = tile.get(name)
                if not layer:
                    continue
                ext = layer["extent"]
                for f in layer["features"]:
                    g = f["geometry"]
                    coords = convert(g["coordinates"], lambda px, py: to_lonlat(z, x, y, px, py, ext))
                    props = dict(f["properties"], tile=f"{z}/{x}/{y}")
                    out.append({"type": "Feature", "properties": props,
                                "geometry": {"type": g["type"], "coordinates": coords}})
    for path, fs in ((OUT_BUILDING, buildings), (OUT_ROAD, roads)):
        with open(path, "w", encoding="utf-8") as fp:
            json.dump({"type": "FeatureCollection", "features": fs}, fp, ensure_ascii=False, separators=(",", ":"))
    print(f"buildings {len(buildings)}, roads {len(roads)}")


def decode_dem(png):
    a = np.asarray(Image.open(io.BytesIO(png)).convert("RGB"), dtype=np.int64)
    v = a[..., 0] * 65536 + a[..., 1] * 256 + a[..., 2]
    h = np.where(v < 2 ** 23, v, v - 2 ** 24).astype(np.float64) * 0.01
    h[v == 2 ** 23] = np.nan  # 値なし
    return h


def fetch_dem():
    z = 15
    xs, ys = tile_range(z)
    mosaic = np.full((len(ys) * 256, len(xs) * 256), np.nan, dtype=np.float32)
    filled5 = 0
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            png = get(DEM5.format(z=z, x=x, y=y))
            if png:
                mosaic[j * 256:(j + 1) * 256, i * 256:(i + 1) * 256] = decode_dem(png)
                filled5 += 1
    # 5m メッシュがない所は、10m メッシュ（ズーム 14）を 2 倍に引き伸ばして埋める
    if np.isnan(mosaic).any():
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                block = mosaic[j * 256:(j + 1) * 256, i * 256:(i + 1) * 256]
                if not np.isnan(block).any():
                    continue
                png = get(DEM10.format(z=14, x=x // 2, y=y // 2))
                if not png:
                    continue
                h = decode_dem(png)
                ox, oy = (x % 2) * 128, (y % 2) * 128
                coarse = np.repeat(np.repeat(h[oy:oy + 128, ox:ox + 128], 2, 0), 2, 1)
                block[np.isnan(block)] = coarse[np.isnan(block)]
    res = 2 * math.pi * R / (256 * 2 ** z)
    left = xs[0] * 256 * res - math.pi * R
    top = math.pi * R - ys[0] * 256 * res
    with rasterio.open(OUT_DEM, "w", driver="GTiff", height=mosaic.shape[0], width=mosaic.shape[1],
                       count=1, dtype="float32", crs="EPSG:3857", nodata=np.nan,
                       transform=from_origin(left, top, res, res), compress="deflate", predictor=3) as dst:
        dst.write(mosaic, 1)
    print(f"dem {mosaic.shape}, 5m tiles {filled5}/{len(xs) * len(ys)}, nan {int(np.isnan(mosaic).sum())}")


if __name__ == "__main__":
    fetch_vector()
    fetch_dem()
