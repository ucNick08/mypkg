# ros2_sensor_tools

## 概要

ros2_sensor_toolsは、ROS2ロボット向けのセンサー処理パッケージです。


IMUセンサーから取得したデータに対して以下の処理を行います。


- 移動平均フィルタ: 加速度・角速度のノイズ低減
- 手動キャリブレーション: パラメータによる加速度・角速度のオフセット補正
- 自動ジャイロ校正: 起動時に複数のセンサデータ～ジャイロのオフセットを算出
- 動作検知: 校正中に角速度の変化を検出
- 校正リセット: センサの動きを検知した場合、それまでの校正データを破棄して再計測
- 異常検知: 設定した加速度・角速度の上限を超えた場合に警告
## インストール

ROS 2 JazzyがインストールされたUbuntu 24.04環境を想定しています。

```
$ mkdir -p ~/ros2_ws/src
$ cd ~/ros2_ws/src
$ git clone https://github.com/ucNick08/mypkg.git
$ cd ~/ros2_ws
$ source /opt/ros/jazzy/setup.bash
$ colcon build --packages-select mypkg --symlink-install
$ source install/setup.bash
```

## 使い方

### ノードの起動

'''
ros2 run mypkg sensor_processor
'''

デフォルトでは、以下のトピックを使用します。

| 項目 | トピック名 |
|---|---|
| 入力 | `/imu/raw` |
| 出力 | `/imu/processed` |

入力には `sensor_msgs/msg/Imu` 型のメッセージを使用します。

### 自動ジャイロ校正を有効にする

```
ros2 run mypkg sensor_processor --ros-args \
-p auto_calibrate:=true \
-p calibration_samples:=300 \
-p gyro_still_threshold:=0.05
```

- `auto_calibrate`：自動校正の有効・無効
- `calibration_samples`：校正に使用するサンプル数
- `gyro_still_threshold`：動作検知に使用する角速度のサンプル間変化のしきい値

校正中にセンサーの動きを検知すると、取得済みの校正データを破棄して再計測します。

### パラメータ

| パラメータ | デフォルト値 | 説明 |
|---|---:|---|
| `input_topic` | `imu/raw` | 入力トピック |
| `output_topic` | `imu/processed` | 出力トピック |
| `window_size` | `5` | 移動平均のサンプル数 |
| `accel_offset_x` | `0.0` | X軸加速度オフセット |
| `accel_offset_y` | `0.0` | Y軸加速度オフセット |
| `accel_offset_z` | `0.0` | Z軸加速度オフセット |
| `gyro_offset_x` | `0.0` | X軸角速度オフセット |
| `gyro_offset_y` | `0.0` | Y軸角速度オフセット |
| `gyro_offset_z` | `0.0` | Z軸角速度オフセット |
| `auto_calibrate` | `false` | 自動ジャイロ校正 |
| `calibration_samples` | `100` | 自動校正のサンプル数 |
| `gyro_still_threshold` | `0.05` | 動作検知のしきい値 |
| `max_acceleration` | `0.0` | 加速度の異常検知しきい値 |
| `max_angular_velocity` | `0.0` | 角速度の異常検知しきい値 |

※ 異常検知のしきい値が `0.0` の場合、その項目の異常検知は無効です。

## 動作環境
- OS: Ubuntu 24.04 LTS
- Python: 3.10〜3.14（テスト済み）
- ROS 2: Jazzy

## 著作権とLICENSE
- このソフトウェアパッケージは、3条項BSDライセンスの下、再頒布および使用が許可されます。
- © 2026 Chikato Onodera
