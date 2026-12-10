# 03 専用基板（KiCad）

| 項目 | 値 |
|---|---|
| 外形 | 56 × 40 mm、角 R2、厚さ 1.6 mm |
| 層 | 2層（F.Cu：信号、B.Cu：+5V と I2C バス、両面に GND ベタ） |
| 部品 | すべてスルーホール（手はんだ前提）。SMD 実装サービスは不要 |
| 取付穴 | M2 × 4、四隅から 3 mm、GND に接続 |
| KiCad | 7.0.x で生成・確認（8 / 9 でも開けます） |

![回路図](images/schematic.svg)

| 部品面 | はんだ面（左右反転表示） |
|---|---|
| ![部品面](images/pcb-front.svg) | ![はんだ面](images/pcb-back.svg) |

## コネクタ一覧

| 記号 | 部品 | ピン順 |
|---|---|---|
| J1 | 1×8 ピンソケット（SuperMini 右列） | 5V, GND, 3V3, IO4(SDA), IO3(SCL), IO2, IO1, IO0 |
| J2 | 1×8 ピンソケット（SuperMini 左列） | IO5(RX←PMS TX), IO6(TX→PMS RX), IO7(PMS_RST), IO8, IO9, IO10(PMS_SET), IO20, IO21 |
| J3 | 1.27 mm 2×5 ピンヘッダー（PMS7003 直結、180° 回転：1番ピンは右下） | PMS7003 のコネクタと同じ（1-2 VCC, 3-4 GND, 5 RESET, 7 RX, 9 TX, 10 SET） |
| J4 | 1×6 ピンヘッダー（PMS 予備） | TX, RX, RESET, 5V, GND, SET（センサー側から見た名前） |
| J5 | 1×4（SGP41） | 3V3, GND, SCL, SDA（1番ピンが右端。左から読むと SDA, SCL, G, 3V3） |
| J6 | 1×4（SHT40） | 同上 |
| J7 | 1×4（I2C 拡張） | 同上 |
| C1 | 100 µF / 10V 以上、電解 φ6.3、ピッチ 2.5 mm | 5V |
| C2 | 100 nF セラミック、ピッチ 2.5 mm | 5V |
| C3 | 10 µF / 10V 以上、電解 φ5、ピッチ 2.0 mm | 3.3V |
| C4 | 100 nF セラミック、ピッチ 2.5 mm | 3.3V |
| R1, R2 | 4.7 kΩ（**標準は実装しない**） | I2C プルアップ |

## 生成の仕組み

回路図と基板は手で描いたものではなく、`hardware/kicad/scripts/netlist.py` から生成しています。**部品・配置・ネット・配線の唯一の正は `netlist.py`** です。

| スクリプト | 役割 |
|---|---|
| `netlist.py` | 部品・配置・ネット・ピン名・手配線ルートの定義 |
| `gen_schematic.py` | 回路図（.kicad_sch）を生成。ピンごとにネットラベルを付ける方式（kiutils を使用） |
| `gen_pcb.py` | 基板（.kicad_pcb）を生成。外形、フットプリント、シルク、配線、GND ベタ |
| `check_pcb.py` | DRC を実行。ライブラリ設定の警告以外が 0 件であることを確認 |
| `check_netlist.py` | 回路図から出力したネットリストと、基板のパッドのネットを、それぞれ `netlist.py` と照合 |
| `build.sh` | 上記を順に実行し、ガーバー・ドリル・回路図 PDF・ドキュメント用 SVG を出力 |

```bash
# 前提：KiCad 7（kicad-cli と pcbnew の Python モジュール）、kiutils
python3 -m venv .venv && .venv/bin/pip install kiutils
PY=.venv/bin/python hardware/kicad/scripts/build.sh
```

出力先：

- `hardware/kicad/air-sensor/fab/air-sensor-gerbers.zip`（ガーバー + ドリル）
- `hardware/kicad/air-sensor/fab/air-sensor-schematic.pdf`
- `hardware/kicad/air-sensor/drc-report.txt`
- `docs/images/schematic.svg`、`pcb-front.svg`、`pcb-back.svg`

KiCad の GUI で直接修正してもかまいません。ただし、その後に `build.sh` を実行すると上書きされます。GUI で修正した場合は、同じ内容を `netlist.py` にも反映してください。

### 配線について

配線は自動配線ツールを使わず、`netlist.py` の `ROUTES` に座標で書いています（配線幅：電源 0.6 mm、信号 0.4 mm）。

- +5V：B.Cu で基板の上端に沿って J1 → C1 / J3 / C2 / J4 へ
- PMS の信号：F.Cu で J2 → J4（ピンを経由）→ J3
- I2C と +3V3：J1 から基板下側のバス（+3V3 は F.Cu、SDA / SCL は B.Cu）に出し、J5〜J7 と R1/R2 へ枝分かれ
- GND：両面のベタ（サーマルの隙間 0.3 mm、スポーク幅 0.35 mm）。J4 の GND ピンだけはベタに直接つないでいます

## 検証結果（v0.2）

- DRC：エラー 0、未配線 0（残っているのは「ライブラリが設定に含まれていない」という警告のみ。フットプリントは KiCad 標準ライブラリから直接読み込んでいるためで、製造には影響しません）
- 回路図 ↔ `netlist.py`：9 ネットすべて一致
- 基板 ↔ `netlist.py`：9 ネットすべて一致

## 発注前チェックリスト

- [ ] **SuperMini Plus のピン列間隔を実測**し、`SUPERMINI_ROW_SPACING`（現在 15.24 mm）と一致することを確かめる
- [x] **SuperMini Plus のピンの並び**を実物で確認（v0.2 で修正済み。左列 J2：5〜10, 20, 21 / 右列 J1：5V, GND, 3V3, 4, 3, 2, 1, 0）
- [ ] ユニバーサル基板で一通り動作を確かめた（→[02](02-protoboard.md)）
- [ ] 1.27 mm の IDC ケーブルの向き（▼マーク = 1番ピン）が、J3 と PMS7003 側で一致することを確かめる
- [ ] 修正後に `build.sh` を再実行し、DRC と照合がどちらも OK であることを確かめる
- [ ] ガーバーをメーカーのビューアーで確認する（外形、穴、シルクの欠け）

### 発注時の設定（JLCPCB の例）

| 項目 | 設定 |
|---|---|
| Layers | 2 |
| Dimensions | 56 × 40 mm |
| PCB Thickness | 1.6 mm |
| Surface Finish | HASL（鉛フリーでも可） |
| Min hole size | 既定値のままで可（このデータの最小穴は 0.4 mm のビア） |
| 注文番号の印字 | 既定のままだとシルクのどこかに印字されます。気になる場合は印字なしのオプションを選んでください |

5枚の最小ロットで十分です（2台分 + 予備）。
