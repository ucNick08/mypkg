# ROS2_sensor_tools

## 概要

ROS2_sensor_toolsは、ROS2ロボット向けのセンサー処理パッケージです。


IMUセンサーから取得したデータに対して以下の処理を行います。


- 移動平均に夜ノイズ低減
- センサーデータの異常検知
- タイムスタンプと受信間隔の監視
- 遅延の検出

## インストール
```

$ git clone https://github.com/ucNick08/mypkg.git
$ cd mypkg
$ chmod +x ROS2_sensor_tools

```

## 使い方

## 動作環境
- OS: Ubuntu 24.04 LTS
- Python: 3.10〜3.14（テスト済み）


## 著作権とLICENSE
- このソフトウェアパッケージは、3条項BSDライセンスの下、再頒布および使用が許可されます。
- © 2026 Chikato Onodera
