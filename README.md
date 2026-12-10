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
| ケース | OpenSCAD のパラメトリック設計（3室構成：PMS / 基板 / センサー室） |

![ケース組立イメージ](docs/images/case-assembly.png)

## ドキュメント

| # | 内容 |
|---|---|
| [00 背景と要件](docs/00-background.md) | なぜ作るか、何を測るか、検討の経緯と決定事項 |
| [01 システム設計](docs/01-system-design.md) | 構成図、電源、GPIO 割り当て、熱と気流の設計方針、要実測項目 |
| [02 ユニバーサル基板での試作](docs/02-protoboard.md) | 5 × 7 cm 基板の部品配置と配線表 |
| [03 専用基板（KiCad）](docs/03-pcb.md) | 回路図・基板の生成方法、DRC、発注前チェックリスト |
| [04 ケース](docs/04-enclosure.md) | 3室構成の考え方、パラメーター、印刷設定、組立 |
| [05 ファームウェア](docs/05-firmware.md) | ESPHome の導入、エンティティ、VOC Index の読み方、自動化例 |
| [06 部品表](docs/06-bom.md) | 部品、調達先、参考価格 |

## リポジトリ構成

```
docs/                     設計ドキュメントと図
firmware/esphome/         ESPHome 設定（air-sensor.yaml）
hardware/protoboard/      ユニバーサル基板の配置図ジェネレーター
hardware/kicad/
  air-sensor/             KiCad 7 プロジェクト（回路図・基板・製造データ）
  scripts/                netlist.py を唯一の正として回路図/基板を生成・検証
enclosure/                OpenSCAD ケースと STL
```

## クイックスタート

```bash
# ファームウェア
cd firmware/esphome
cp secrets.example.yaml secrets.yaml   # Wi-Fi などを記入
esphome run air-sensor.yaml            # 初回は USB-C、以降は OTA

# ケース（OpenSCAD 2021.01 以降）
openscad -D 'part="base"' -o enclosure/stl/base.stl enclosure/air-sensor-case.scad
openscad -D 'part="lid"'  -o enclosure/stl/lid.stl  enclosure/air-sensor-case.scad

# 専用基板（KiCad 7.0.x + kiutils）
PY=python3 hardware/kicad/scripts/build.sh
```

## 現状と注意

- **v0.2 です。** v0.1 は SuperMini Plus のピン列の左右を逆に想定していたため、v0.2 で修正しました（実物で確認済み）。v0.1 の配置図・基板データは使わないでください。回路図・基板は DRC エラー 0、回路図と基板の接続は `netlist.py` と自動照合済みですが、実機での組立確認はまだです。
- **発注・印刷の前に実測が必要な寸法があります**（SuperMini のピン列間隔、PMS7003 の吸排気口の位置など）。一覧は [01 システム設計の「要実測項目」](docs/01-system-design.md#要実測項目) を見てください。
- ケースは **PETG か PLA で印刷**してください。ABS/ASA の新しい造形物はそれ自体がスチレンを出すので、VOC センサーの値を狂わせます。
