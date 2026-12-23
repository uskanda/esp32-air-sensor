# esp32-air-sensor

3Dプリンター（Bambu Lab X2D）で ABS/ASA を印刷する部屋の空気質を測るための、ESP32-C3 + ESPHome 製の自作センサーです。
VOC（揮発性有機化合物）と粒子状物質（PM）を同時に測り、Home Assistant で「印刷中にどれだけ上がり、換気や空気清浄機でどれだけで戻るか」を記録・可視化することを目的にしています。

| 項目 | 内容 |
|---|---|
| マイコン | ESP32-C3 SuperMini Plus（赤基板、セラミックアンテナ + U.FL） |
| VOC / NOx | Sensirion SGP41（VOC Index / NOx Index） |
| 温湿度 | Sensirion SHT40（SGP41 の補正にも使用） |
| 粒子 | Plantower PMS7003（PM1.0 / PM2.5 / PM10、粒子数） |
| ファームウェア | ESPHome（Home Assistant ネイティブ API、OTA は暗号化） |
| 基板 | ①ユニバーサル基板で試作 → ②KiCad の専用キャリア基板（56 × 40 mm、2層） |
| ケース | OpenSCAD のパラメトリック設計（3室構成：PMS / 基板 / センサー室、144 × 47 × 34 mm） |

![ケース組立イメージ](docs/images/case-assembly.png)

## ドキュメント

| # | 内容 |
|---|---|
| [00 背景と要件](docs/00-background.md) | なぜ作るか、何を測るか、検討の経緯と決定事項 |
| [01 システム設計](docs/01-system-design.md) | 構成図、電源、GPIO 割り当て、熱と気流の設計方針、要実測項目 |
| [02 ユニバーサル基板での試作](docs/02-protoboard.md) | 5 × 7 cm 基板の部品配置と配線表、自動チェック |
| [03 専用基板（KiCad）](docs/03-pcb.md) | 回路図・基板の生成方法、DRC、発注前チェックリスト |
| [04 ケース](docs/04-enclosure.md) | 3室構成の考え方、干渉チェック、パラメーター、印刷設定、組立、壁掛け |
| [05 ファームウェア](docs/05-firmware.md) | ESPHome の導入、エンティティ、VOC Index の読み方、自動化例 |
| [06 部品表](docs/06-bom.md) | 部品、調達先、参考価格 |

## リポジトリ構成

```
docs/                     設計ドキュメントと図
firmware/esphome/         ESPHome 設定（air-sensor.yaml）
hardware/protoboard/      ユニバーサル基板の配置図ジェネレーター（netlist.py と照合）
hardware/kicad/
  air-sensor/             KiCad 7 プロジェクト（回路図・基板・製造データ）
  scripts/                netlist.py を唯一の正として回路図/基板を生成・検証
enclosure/                OpenSCAD ケース、干渉チェック（check_fit.py）、STL
```

## クイックスタート

```bash
# ファームウェア
cd firmware/esphome
cp secrets.example.yaml secrets.yaml   # Wi-Fi、API キー、Web ページのログインを記入
esphome run air-sensor.yaml            # 初回は USB-C、以降は OTA（ESPHome 2026.12 以降）

# ケース（OpenSCAD 2021.01 以降）
python3 enclosure/check_fit.py         # 部品との干渉が 0 であることを確認
xvfb-run -a enclosure/build.sh         # チェック → STL → ドキュメント用の画像

# ユニバーサル基板の配置図（配線の自動チェックつき）
python3 hardware/protoboard/gen_layout.py

# 専用基板（KiCad 7.0.x + kiutils）
PY=python3 hardware/kicad/scripts/build.sh
```

## 現状と注意

- **v0.3 です。v0.2 以前の配置図・基板データ・STL は使わないでください。** v0.2 を机上で検査したところ、組み立てられない・ショートする不具合が見つかったため、v0.3 で直しました。
  - ケース：USB-C の穴が基板と反対側の壁にあった、フタの縁が内壁に当たって閉まらなかった、PMS7003 が隅のネジ柱に当たって入らなかった、Dupont コネクタの高さが足りなかった、壁掛けネジの頭が基板のはんだ面のすぐ下に来ていた
  - ユニバーサル基板：別のネットの線が同じ穴を通る箇所が 14 か所あった、J5 の SDA がつながっていなかった
  - 専用基板：J3 の向きが、ケースに収めた PMS7003 のコネクタと合っていなかった（ケーブルをねじる必要があった）、J3 に挿すケーブルのソケットが C1 に当たっていた
  - ファームウェア：Web ページに認証がなかった（スイッチを誰でも操作できた）、PMS7003 のファンをオフ→オンしたあとに PM 値が止まりうる
- 検証の状況：回路図・基板は DRC エラー 0、回路図と基板の接続は `netlist.py` と自動照合済み。ユニバーサル基板の配線とケースの干渉も、スクリプトで自動チェックしています。ただし**実機での組立確認と、ファームウェアのビルドはまだ**です（v0.1 の誤りは SuperMini Plus のピン列の左右で、これは実物で確認済み）。
- **発注・印刷の前に実測が必要な寸法があります**（SuperMini のピン列間隔、PMS7003 の吸排気口の位置など）。一覧は [01 システム設計の「要実測項目」](docs/01-system-design.md#要実測項目) を見てください。
- ケースは **PETG か PLA で印刷**してください。ABS/ASA の新しい造形物はそれ自体がスチレンを出すので、VOC センサーの値を狂わせます。
