# 05 ファームウェア（ESPHome）

`firmware/esphome/air-sensor.yaml`。ESPHome 2026.11 で `esphome config` による検証を通しています（警告なし）。ただし**ビルドと書き込みはまだ確かめていません**。

## 初回の書き込み

```bash
cd firmware/esphome
cp secrets.example.yaml secrets.yaml
# wifi_ssid / wifi_password / fallback_password を記入
# api_encryption_key は次で生成：
python3 -c "import base64,os;print(base64.b64encode(os.urandom(32)).decode())"

esphome run air-sensor.yaml       # USB-C でつなぎ、シリアルポートを選ぶ
```

- 書き込みに失敗する場合は、**BOOT ボタンを押したまま RESET を押して離し**、ダウンロードモードにしてから再実行してください。
- 2台目以降は、`substitutions` の `name` と `friendly_name` を変えます（例：`air-sensor-printer`、`air-sensor-desk`）。
- 2回目以降は OTA で更新できます（`esphome run` で IP アドレスかホスト名を選ぶ）。

## セキュリティ上の設定

| 項目 | 設定 | 理由 |
|---|---|---|
| ネイティブ API | 暗号化キー必須 | 同じネットワーク内からの不正な接続を防ぐ |
| OTA | 同じキーで暗号化 | 書き換えられるのはキーを持つ人だけ |
| Web サーバー | 閲覧のみ（`ota: false`） | ブラウザーからの書き換えを無効にする |
| フォールバック AP | パスワード必須 | Wi-Fi につながらないときに立ち上がる AP を勝手に使われないようにする |
| ログ | USB-Serial/JTAG | UART を PMS 専用にし、ログはケーブル接続時のみ |

`secrets.yaml` は `.gitignore` に入れてあります。

## エンティティ

| エンティティ | 内容 | 更新間隔 |
|---|---|---|
| PM1.0 / PM2.5 / PM10 | µg/m³（読み取りの合間はセンサーをスリープさせ、ファンとレーザーの寿命を延ばす） | 60 秒 |
| Particles >0.3 / 0.5 / 1.0 µm | 0.1 L あたりの粒子数 | 60 秒 |
| Temperature / Humidity | SHT40 | 10 秒 |
| VOC Index / NOx Index | SGP41（SHT40 の温湿度で補正、ベースラインを保存） | 10 秒 |
| VOC High | VOC Index ≥ 250（250 未満に戻ってから 5 分後に解除） | — |
| PMS7003 Fan | SET ピン。オフにするとファンとレーザーが止まる | — |
| PMS7003 Reset Released | RESET ピン（内部用。通常は常にオン） | — |
| VOC LED Indicator | オンボード LED を VOC の色表示に使うか | 10 秒 |
| Status LED | オンボード LED そのもの | — |
| WiFi Signal / Uptime | 診断用 | — |

LED の色：VOC Index < 150 で緑、150〜250 で橙、250 以上で赤（`substitutions` の `voc_warn` と `voc_high` で変更できます）。

## VOC Index の読み方

- **100 がその場所の「いつもの平均」**です。値の範囲は 1〜500。
- 100 より上：いつもより VOC が多い。100 より下：いつもより少ない（換気直後など）。
- 絶対的な濃度（ppm）ではありません。部屋がずっと汚れていると、その状態を「平常」として学習してしまいます。
- 電源を入れてから**約 45 秒は値が出ず**、そのあと**12 時間ほど**で学習が落ち着きます（Sensirion の資料による）。比較するときは、2台とも同じだけ慣らし運転してください。
- ABS/ASA の印刷では、PM よりも VOC Index のほうが先に、長く反応する傾向があります。両方を同じグラフに載せて比べるのがおすすめです。

## Home Assistant での使い方（例）

```yaml
# 印刷中に VOC が高くなったら換気扇（スマートプラグ）を入れる例
automation:
  - alias: "VOC High -> 換気扇オン"
    triggers:
      - trigger: state
        entity_id: binary_sensor.air_sensor_voc_high
        to: "on"
    actions:
      - action: switch.turn_on
        target:
          entity_id: switch.ventilation_fan
```

- エンティティ ID は `name` / `friendly_name` によって変わります。Home Assistant の画面で確かめてください。
- Bambu Lab の連携（HACS の `ha-bambulab`）を入れると、印刷の状態と VOC / PM のグラフを並べて見られます。材料ごとの比較に便利です。
- PM の読み取りは 60 秒間隔で、合間は ESPHome がセンサーをスリープさせています。長期間使わないときは `PMS7003 Fan` をオフにすれば完全に止められます。オンに戻してから 30 秒ほどは値が安定しません。
