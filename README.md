# ros2_automatic_calibration_imu
![test](https://github.com/ucNick08/mypkg/actions/workflows/test.yml/badge.svg)

## 概要

ros2_automatic_calibration_imuは、ROS2ロボット向けのIMUセンサ処理パッケージです。


IMUセンサから取得したデータに対して以下の処理を行います。


- 移動平均フィルタ: 加速度・角速度のノイズ低減
- 手動キャリブレーション: パラメータによる加速度・角速度のオフセット補正
- 自動ジャイロ校正: 起動時に複数のセンサデータからジャイロのオフセットを算出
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

```
$ ros2 run mypkg sensor_processor
```

デフォルトでは、以下のトピックを使用します。

| 項目 | トピック名 | メッセージ型 |
|---|---|---|
| Subscribe | `/imu/raw` | sensor_msgs/msg/Imu |
| Publish | `/imu/processed` | sensor_msgs/msg/Imu |

入力には `sensor_msgs/msg/Imu` 型のメッセージを使用します。

### 自動キャリブレーションの確認

- ターミナル1
  - 自動キャリブレーションの実行及び状況確認。
```
$ ros2 run mypkg sensor_processor --ros-args \
-p auto_calibrate:=true \
-p calibration_samples:=100 \
-p gyro_still_threshold:=0.05

[INFO] [1798114309.778615213] [sensor_processor]: Sensor Processor started
[INFO] [1798114309.778947762] [sensor_processor]: Input: imu/raw
[INFO] [1798114309.779449698] [sensor_processor]: Output: imu/processed
[INFO] [1798114309.779814214] [sensor_processor]: Automatic gyro calibration started. Keep the sensor stationary.
[INFO] [1798114319.240717128] [sensor_processor]: Calibrating gyro: 10/100
[INFO] [1798114329.269194923] [sensor_processor]: Calibrating gyro: 20/100
[INFO] [1798114339.260396118] [sensor_processor]: Calibrating gyro: 30/100
[INFO] [1798114349.258885560] [sensor_processor]: Calibrating gyro: 40/100
[INFO] [1798114359.244223603] [sensor_processor]: Calibrating gyro: 50/100
[INFO] [1798114369.239771892] [sensor_processor]: Calibrating gyro: 60/100
[INFO] [1798114379.243178543] [sensor_processor]: Calibrating gyro: 70/100
[INFO] [1798114389.244411744] [sensor_processor]: Calibrating gyro: 80/100
[INFO] [1798114399.270675987] [sensor_processor]: Calibrating gyro: 90/100
[INFO] [1798114409.271627027] [sensor_processor]: Automatic gyro calibration completed
[INFO] [1798114409.272418570] [sensor_processor]: Gyro offsets: [0.1, 0.2, 0.3]

```

- ターミナル2
   - 処理結果を監視。
   - 自動キャリブレーション完了後、ターミナル3から送信されたIMUデータの補正結果がターミナル2に表示。 
```

$ ros2 topic echo /imu/processed

header:
  stamp:
    sec: 0
    nanosec: 0
  frame_id: ''
orientation:
  x: 0.0
  y: 0.0
  z: 0.0
  w: 1.0
orientation_covariance:
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
angular_velocity:
  x: 0.0
  y: 0.0
  z: 0.0
angular_velocity_covariance:
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
linear_acceleration:
  x: 1.0
  y: 2.0
  z: 9.8
linear_acceleration_covariance:
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
---

```

- ターミナル3
  - ターミナルからテスト用IMUデータを送信。　

```

$ ros2 topic pub -r 1 /imu/raw sensor_msgs/msg/Imu \
   "{linear_acceleration: {x: 1.0, y: 2.0, z: 9.8}, angular_velocity: {x: 0.1, y: 0.2, z: 0.3}}"

publisher: beginning loop
publishing #1: sensor_msgs.msg.Imu(header=std_msgs.msg.Header(stamp=builtin_interfaces.msg.Time(sec=0, nanosec=0), frame_id=''), orientation=geometry_msgs.msg.Quaternion(x=0.0, y=0.0, z=0.0, w=1.0), orientation_covariance=array([0., 0., 0., 0., 0., 0., 0., 0., 0.]), angular_velocity=geometry_msgs.msg.Vector3(x=0.1, y=0.2, z=0.3), angular_velocity_covariance=array([0., 0., 0., 0., 0., 0., 0., 0., 0.]), linear_acceleration=geometry_msgs.msg.Vector3(x=1.0, y=2.0, z=9.8), linear_acceleration_covariance=array([0., 0., 0., 0., 0., 0., 0., 0., 0.]))

publishing #2: sensor_msgs.msg.Imu(header=std_msgs.msg.Header(stamp=builtin_interfaces.msg.Time(sec=0, nanosec=0), frame_id=''), orientation=geometry_msgs.msg.Quaternion(x=0.0, y=0.0, z=0.0, w=1.0), orientation_covariance=array([0., 0., 0., 0., 0., 0., 0., 0., 0.]), angular_velocity=geometry_msgs.msg.Vector3(x=0.1, y=0.2, z=0.3), angular_velocity_covariance=array([0., 0., 0., 0., 0., 0., 0., 0., 0.]), linear_acceleration=geometry_msgs.msg.Vector3(x=1.0, y=2.0, z=9.8), linear_acceleration_covariance=array([0., 0., 0., 0., 0., 0., 0., 0., 0.]))

```
※  ターミナルの実行値は全てサンプル値です。

- `auto_calibrate`：自動校正の有効・無効
- `calibration_samples`：校正に使用するサンプル数
- `gyro_still_threshold`：動作検知に使用する角速度のサンプル間変化のしきい値

校正中にセンサの動きを検知すると、取得中の校正データを破棄して再計測します。

### 通常の処理結果の確認

- ターミナル1
  - 手動起動。

```

$ ros2 run mypkg sensor_processor

[INFO] [1798117156.279474447] [sensor_processor]: Sensor Processor started
[INFO] [1798117156.279873481] [sensor_processor]: Input: imu/raw
[INFO] [1798117156.280429374] [sensor_processor]: Output: imu/processed

```

- ターミナル2
  - 処理結果を監視。

```

$ ros2 topic echo /imu/processed

header:
  stamp:
    sec: 0
    nanosec: 0
  frame_id: ''
orientation:
  x: 0.0
  y: 0.0
  z: 0.0
  w: 1.0
orientation_covariance:
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
angular_velocity:
  x: 0.1
  y: 0.2
  z: 0.3
angular_velocity_covariance:
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
linear_acceleration:
  x: 1.0
  y: 2.0
  z: 9.8
linear_acceleration_covariance:
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
---


```

- ターミナル3
  - ターミナルからテスト用IMUデータを送信。

```

$ ros2 topic pub -r 1 /imu/raw sensor_msgs/msg/Imu \
"{linear_acceleration: {x: 1.0, y: 2.0, z: 9.8}, angular_velocity: {x: 0.1, y: 0.2, z: 0.3}}"

publisher: beginning loop
publishing #1: sensor_msgs.msg.Imu(header=std_msgs.msg.Header(stamp=builtin_interfaces.msg.Time(sec=0, nanosec=0), frame_id=''), orientation=geometry_msgs.msg.Quaternion(x=0.0, y=0.0, z=0.0, w=1.0), orientation_covariance=array([0., 0., 0., 0., 0., 0., 0., 0., 0.]), angular_velocity=geometry_msgs.msg.Vector3(x=0.1, y=0.2, z=0.3), angular_velocity_covariance=array([0., 0., 0., 0., 0., 0., 0., 0., 0.]), linear_acceleration=geometry_msgs.msg.Vector3(x=1.0, y=2.0, z=9.8), linear_acceleration_covariance=array([0., 0., 0., 0., 0., 0., 0., 0., 0.]))

publishing #2: sensor_msgs.msg.Imu(header=std_msgs.msg.Header(stamp=builtin_interfaces.msg.Time(sec=0, nanosec=0), frame_id=''), orientation=geometry_msgs.msg.Quaternion(x=0.0, y=0.0, z=0.0, w=1.0), orientation_covariance=array([0., 0., 0., 0., 0., 0., 0., 0., 0.]), angular_velocity=geometry_msgs.msg.Vector3(x=0.1, y=0.2, z=0.3), angular_velocity_covariance=array([0., 0., 0., 0., 0., 0., 0., 0., 0.]), linear_acceleration=geometry_msgs.msg.Vector3(x=1.0, y=2.0, z=9.8), linear_acceleration_covariance=array([0., 0., 0., 0., 0., 0., 0., 0., 0.]))

```
※  ターミナルの実行値は全てサンプル値です。

※  移動平均フィルタを使用しているため、入力値が安定した後の出力結果を確認します。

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
- ROS 2: Jazzy

## 参考資料

- [ROS 2 setup-ros](https://github.com/ros-tooling/setup-ros)
- [ROS 2 action-ros-ci](https://github.com/ros-tooling/action-ros-ci)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)

## 著作権とLICENSE
- このソフトウェアパッケージは、3条項BSDライセンスの下、再頒布および使用が許可されます。
- © 2026 Chikato Onodera
