# 森と暮らしの境界マップ ― 横瀬川流域の「里山エッジ」

12月 YOKOZE Atlas ハッカソン by MORIGAWA の成果物です。

👉 **ウェブマップ：https://furuhashilab.github.io/Hackathon_Oct_FukaOkamura/yokoze-vegetation/**

---

## テーマ：森は、どこで暮らしと接しているか

横瀬町は「日本一チャレンジする町」として、企業・大学・個人のさまざまな挑戦を受け入れています。森に関わる挑戦（森林体験、間伐や木の活用、MORIGAWA の森づくりなど）を始めるとき、最初に知りたいのは **「どの森なら、人が行きやすく、手を入れる意味があるのか」** です。

横瀬川流域の約 8 割は森です。ただ、森の構成（植林地が約半分、自然林は 1% 未満）を示すだけでは、どこで何を始めればよいかはわかりません。そこでこの地図では、環境省「現存植生図2024」を使って、**森と暮らしの場（市街地・農地）が接している線（里山エッジ）** と、**暮らしの場からの距離** を地図にしました。

## できること

ウェブマップでは、次の 4 つを切り替えて見られます。

| 表示 | 内容 |
| --- | --- |
| **境界と距離** | 森を暮らしの場からの距離（0〜50m / 50〜100m / 100〜200m / 200m 以上）で色分けし、森と暮らしの場が接する線を森の種類（植林地・二次林・自然林）ごとに表示 |
| **体験の候補** | 暮らしの場から 100m 以内の自然林・二次林。歩いて行ける身近な森として、森林体験や観察会の場所探しに |
| **手入れの候補** | 暮らしの場から 50m 以内の植林地。家や畑のすぐそばの植林地を、間伐や見回りを考える優先候補として表示 |
| **植生** | 元の植生図を植生自然度で色分けし、流域内の面積割合を表示 |

森や線をクリックすると、群落名・距離帯・面積や、どの森とどの土地が接しているかを表示します。

## わかったこと

`data/processed/…_satoyama-edge-stats_….csv` の集計から。

- 森と暮らしの場が接する線は、流域全体で **約 119 km**。内訳は二次林 57.8 km、植林地 55.9 km、自然林 5.3 km です。
- 暮らしの場から 100m 以内にある森は **約 927 ha**。流域の森（約 4,822 ha）の約 2 割にあたります。
- **体験の候補**（100m 以内の自然林・二次林）は **約 446 ha**。大部分はクリ－コナラ群集（約 336 ha）です。
- **自然林の約 3 割（34%）は、暮らしの場から 100m 以内** にあります。二次林（22%）・植林地（17%）よりも人の近くに残っていて、その多くはイロハモミジ－ケヤキ群集です。数少ない自然林は、遠い奥山ではなく身近な場所にあります。
- **手入れの候補**（50m 以内の植林地）は **約 264 ha**。その 95% がスギ・ヒノキ・サワラ植林です。
- 一方、植林地の約 7 割は暮らしの場から 200m 以上離れていて、人が日常的に近づきにくい森です。

## 横瀬町にとっての価値

- **チャレンジする人へ**：森で何かを始めたい人が、「集落から行ける森」「手を入れたい森」を地図上で探せます。
- **町・MORIGAWA へ**：家や畑に接する植林地の広がり（約 264 ha、接する線 55.9 km）を、森づくりや見回りの計画を立てる材料にできます。
- **オープンデータだけで作成**：植生データ・流域界・町境・背景地図はすべてオープンデータです。加工データも CC BY 4.0 で公開するので、商用・非商用を問わず再利用できます。

## 注意

- 植生図の横瀬町付近のポリゴンは **すべて 2011 年度の作成** です。「現存植生図2024」は環境省が公開している植生図の最新版ですが、現在の状態とは違う場合があります。
- 「暮らしの場」は植生図の区分（市街地等・農耕地）で決めています。個々の建物の位置は使っていません。
- 「候補」は地図上の距離だけで選んだものです。**所有者、立ち入りの可否、森の実際の状態（手入れが必要かどうか、獣の出没など）は、この地図からはわかりません。** 現地や関係者への確認が必要です。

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
│   │   ├── YOKOZEatlas2026_morigawa_vegetation2024_v0.1.0_FO.pmtiles   … ウェブ表示用ベクタタイル（全レイヤー入り）
│   │   ├── YOKOZEatlas2026_morigawa_vegetation2024_stats_v0.1.0_FO.csv … 流域内の植生の面積集計
│   │   ├── YOKOZEatlas2026_morigawa_satoyama-edge_v0.1.0_FO.geojson/.fgb   … 森と暮らしの場が接する線
│   │   ├── YOKOZEatlas2026_morigawa_forest-distance_v0.1.0_FO.geojson/.fgb … 森の距離帯ポリゴン
│   │   └── YOKOZEatlas2026_morigawa_satoyama-edge-stats_v0.1.0_FO.csv     … 里山エッジの集計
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

**植生（`vegetation2024`）**
- RAW を **横瀬川流域界**（`reference/YOKOZEriverWatershed.geojson`）で切り抜いた 864 ポリゴン。
- 属性：`src_fid`（元データの fid）、`凡例コード`、`凡例名`、`植生自然度`（整数）、`植生自然度区分`、`植生区分`、`作成年度`、`面積_m2`（流域内の面積）。

**里山エッジ（`satoyama-edge`）** … 森と暮らしの場が接する線（589 本）
- 暮らしの場 = 植生自然度 1〜3（市街地等・農耕地（水田・畑）・農耕地（樹園地））、森 = 植生自然度 6・7・9（植林地・二次林・自然林）。
- 森ポリゴンの外周のうち、暮らしの場のポリゴンに接している部分を線として取り出したもの。
- 属性：`森の種類`、`森の凡例名`、`接する土地`、`接する土地の凡例名`、`長さ_m`。

**森の距離帯（`forest-distance`）** … 森を暮らしの場からの距離で 4 つに分けたポリゴン（1,114 件）
- 属性：`森の種類`、`凡例名`、`距離帯`（0〜50m / 50〜100m / 100〜200m / 200m以上）、`候補`、`面積_m2`。
- `候補`：「体験」= 100m 以内の自然林・二次林、「手入れ」= 50m 以内の植林地。

距離・面積・長さは、平面直角座標系第 IX 系（JGD2011, EPSG:6677）で計算しています。PMTiles には `vegetation`・`around`（町境 3km 以内の植生。表示用に属性を絞ったもの）・`edge`・`distance` の 4 レイヤーがあります。

### 作り直し方

GDAL（ogr2ogr）、tippecanoe、Python 3（shapely, pyproj）が必要です。

```bash
cd yokoze-vegetation
python3 scripts/fetch_raw.py      # RAW データの取得
python3 scripts/process.py        # 流域で切り抜き・面積計算・集計
python3 scripts/edge.py           # 里山エッジ（接する線・距離帯・候補）の計算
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
