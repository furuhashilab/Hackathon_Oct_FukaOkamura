# 横瀬川流域の「植生」を地図にしてみた！ ― 現存植生図2024 × YOKOZE Atlas

12月 YOKOZE Atlas ハッカソン by MORIGAWA の成果物です。

👉 **ウェブマップ：https://furuhashilab.github.io/Hackathon_Oct_FukaOkamura/yokoze-vegetation/**

---

## 何をつくったか

環境省 生物多様性センターの「現存植生図2024（関東ブロック）」から、埼玉県秩父郡横瀬町とその周辺のデータを取り出し、**横瀬川の流域で切り抜いて**、MapLibre GL JS でウェブマップにしました。

- 流域内の植生を **植生自然度**（人の手がどれだけ入っているか）または **植生区分** で色分け
- 凡例に、流域内でそれぞれが占める **面積の割合** を表示
- ポリゴンをクリックすると、群落名・植生自然度・植生区分・面積・調査年度を表示
- 流域の外（横瀬町の町境から 3km 以内）の植生も薄く表示し、流域界・町境と重ねて比較
- 背景を地理院タイルの淡色地図と航空写真で切り替え

## わかったこと

横瀬川流域（約 59.9 km²）の植生自然度別の面積は次のとおりです（`data/processed/…_stats_….csv`）。

| 植生自然度 | 区分 | 面積 (km²) | 割合 |
| --- | --- | ---: | ---: |
| 6 | 植林地 | 28.47 | 47.5% |
| 7 | 二次林 | 19.20 | 32.0% |
| 1 | 市街地等 | 6.06 | 10.1% |
| 2 | 農耕地（水田・畑） | 3.46 | 5.8% |
| 3 | 農耕地（樹園地） | 1.20 | 2.0% |
| 4 | 二次草原（背の低い草原） | 0.64 | 1.1% |
| 9 | 自然林 | 0.55 | 0.9% |
| 99 | 開放水域 | 0.29 | 0.5% |
| 10 | 自然草原 | 0.08 | 0.1% |

- 流域の **ほぼ半分（47.5%）が植林地**。そのほとんど（28.5 km² のうち 27.9 km²）が「スギ・ヒノキ・サワラ植林」で、流域の東側にまとまっています。
- 二次林（最も広いのはクリ－コナラ群集の 14.8 km²）を合わせると、**流域の約 8 割が人の手が入った森林** です。
- **自然林は 1% に届かず**、39 か所に小さく点在するだけでした（最大でも約 4.3 ha）。
- 市街地や農地は、流域の西側に集まっています。

「森側 -MORIGAWA-」が目指す、自然と人がつながる森を考えるうえで、**流域の森の大半が植林地と二次林である** ことは出発点になりそうです。

---

## データ

ルールは [YOKOZE Atlas 2026](https://github.com/furuhashilab/YOKOZEatlas2026) のデータ形式の方針（[Issue #16](https://github.com/furuhashilab/YOKOZEatlas2026/issues/16)）に合わせています。ファイル名は `YOKOZEatlas2026_<分類>_<データ名>_v<版>_<作成者イニシャル>` です。

```
yokoze-vegetation/
├── index.html                 … ウェブマップ（MapLibre GL JS + PMTiles）
├── data/
│   ├── raw/                   … RAW データ（取得したまま、加工なし）
│   │   └── veg2024bk3_yokoze_bbox_raw.geojson
│   ├── processed/             … 加工データ
│   │   ├── YOKOZEatlas2026_morigawa_vegetation2024_v0.1.0_FO.geojson   … 流域で切り抜き（原則形式）
│   │   ├── YOKOZEatlas2026_morigawa_vegetation2024_v0.1.0_FO.fgb       … 同じ内容の FlatGeobuf
│   │   ├── YOKOZEatlas2026_morigawa_vegetation2024_v0.1.0_FO.pmtiles   … ウェブ表示用ベクタタイル
│   │   └── YOKOZEatlas2026_morigawa_vegetation2024_stats_v0.1.0_FO.csv … 流域内の面積集計
│   └── reference/             … 切り抜き・表示に使った境界データ（YOKOZE Atlas から複製）
└── scripts/                   … 取得・加工の手順
```

### RAW データ

| 項目 | 内容 |
| --- | --- |
| データ | 現存植生図2024_関東ブロック（環境省 生物多様性センター） |
| 入手元 | [環境ジオポータル](https://geoportal.env.go.jp/datasets/490a48eaae6d464f8feacc50ad5bf6e5)（FeatureServer `veg2024bk3`） |
| 取得範囲 | 横瀬町境界 3km バッファの外接矩形（139.0599–139.2056E, 35.9054–36.0306N）に交差するポリゴン 2,469 件 |
| 取得日 | 2026-12-19 |
| 形式 | GeoJSON（WGS84。元データは JGD2011 / EPSG:6668） |
| 調査年度 | この範囲はすべて 2011 年度作成 |

### 加工データ（`data/processed/`）

- RAW を **横瀬川流域界**（`reference/YOKOZEriverWatershed.geojson`）で切り抜いた 864 ポリゴン。
- 属性：`src_fid`（元データの fid）、`凡例コード`、`凡例名`、`植生自然度`（整数）、`植生自然度区分`、`植生区分`、`作成年度`、`面積_m2`（流域内の面積。平面直角座標系第 IX 系 EPSG:6677 で計算）。
- PMTiles には 2 つのレイヤーがあります。`vegetation`（流域内・上と同じ属性）と `around`（町境 3km バッファ内の植生。表示用に属性を絞ったもの）。

### 作り直し方

GDAL（ogr2ogr）、tippecanoe、Python 3（shapely, pyproj）が必要です。

```bash
cd yokoze-vegetation
python3 scripts/fetch_raw.py      # RAW データの取得
python3 scripts/process.py        # 流域で切り抜き・面積計算・集計
./scripts/build_tiles.sh          # FlatGeobuf と PMTiles の作成
```

---

## ライセンスと出典

本リポジトリのウェブマップ・加工データは **[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ja)** で公開します（リポジトリ直下の `LICENSE.md`）。利用の際は次の出典を表示してください。

- **植生データ**：環境省 生物多様性センター「現存植生図2024」（[生物多様性センターウェブサイト利用規約](https://www.biodic.go.jp/copyright/terms_of_service.html)。CC BY 4.0 と互換）を加工して作成
- **横瀬川流域界**（`reference/YOKOZEriverWatershed.geojson`）：国土数値情報（流域界・非集水域データ）をもとに [YOKOZE Atlas 2026](https://github.com/furuhashilab/YOKOZEatlas2026) が作成したもの
- **横瀬町の町境・3km バッファ**（`reference/YokozeTownBoundary_OSM*.geojson`）：© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)（**ODbL**）。この 2 ファイルは CC BY 4.0 ではなく ODbL に従います
- **背景地図**：[地理院タイル](https://maps.gsi.go.jp/development/ichiran.html)（淡色地図・全国最新写真）

---

## 使った技術

- [MapLibre GL JS](https://maplibre.org/) 4.7.1 ・ [PMTiles](https://protomaps.com/docs/pmtiles) 3.2.1
- GDAL 3.8 ・ tippecanoe 2.49 ・ Python（shapely, pyproj）
- AI：Claude Code（データの取得・加工、ウェブマップの実装）
