# DATA_SCHEMAS

Metadata-only catalog of `data/input/*`. Do not load full data files into agent context.

## `data/input/copenaghen_bydel.geojson` (250,640 B)
- Top-level keys: `type` (str), `features` (list), `totalFeatures` (int), `numberMatched` (int), `numberReturned` (int), `timeStamp` (str), `crs` (dict)
- Feature count: 10
- First feature geometry: `MultiPolygon` | `properties`: `id`:int, `bydel_nr`:int, `navn`:str, `areal_m2`:float, `ogc_fid`:int

## `data/input/copenaghen_popolazione.csv` (1,842 B)
- Encoding: `cp1252` | Delimiter: `;` | Lines: 29 | Header line: 3
- Columns (14): ``, ``, ``, ``, `District - Indre By`, `District - Østerbro`, `District - Nørrebro`, `District - Vesterbro/Kongens ...`, `District - Valby`, `District - Vanløse`, `District - Brønshøj-Husum`, `District - Bispebjerg`, `District - Amager Øst`, `District - Amager Vest`
- Sample row: `"Marital status total"`

## `data/input/copenaghen_reddito.csv` (668 B)
- Encoding: `cp1252` | Delimiter: `;` | Lines: 12 | Header line: 4
- Columns (14): ``, ``, ``, ``, `District - Indre By`, `District - Østerbro`, `District - Nørrebro`, `District - Vesterbro/Kongens ...`, `District - Valby`, `District - Vanløse`, `District - Brønshøj-Husum`, `District - Bispebjerg`, `District - Amager Øst`, `District - Amager Vest`
- Sample row: `"Disposable income"`

## `data/input/frederiksberg_boundary.geojson` (29,365 B)
- Top-level keys: `type` (str), `features` (list)
- Feature count: 1
- First feature geometry: `Polygon` | `properties`: `name`:str, `kommune_kode`:str

## `data/input/kkbef1_18_35.csv` (89,783 B)
- Encoding: `cp1252` | Delimiter: `,` | Lines: 1701 | Header line: 1
- Columns (4): `Population by marital status`, `sex`, `age`, `district and time`
- Sample row: ``

## `data/input/kkbef1_total.csv` (5,385 B)
- Encoding: `cp1252` | Delimiter: `,` | Lines: 103 | Header line: 1
- Columns (4): `Population by marital status`, `age`, `sex`, `district and time`
- Sample row: ``

## `data/input/osm_frederiksberg_second_hand_textile.json` (7,229 B)
- Top-level keys: `version` (float), `generator` (str), `osm3s` (dict), `elements` (list)
- Element count: 22
- First element keys: `type`:str, `id`:int, `lat`:float, `lon`:float, `tags`:dict
- First element `tags`: `name`:str, `shop`:str, `source`:str

## `data/input/osm_second_hand_textile.json` (69,793 B)
- Top-level keys: `version` (float), `generator` (str), `osm3s` (dict), `elements` (list)
- Element count: 206
- First element keys: `type`:str, `id`:int, `lat`:float, `lon`:float, `tags`:dict
- First element `tags`: `name`:str, `shop`:str, `wheelchair`:str

