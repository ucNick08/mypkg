#!/bin/bash/env python3
# SPDX-FileCopyrightText: 2026 Chikato Onodera
# SPDX-License-Identifier: BSD-3-Clause

import copy
from collections import deque

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu


class SensorProcessor(Node):

    def __init__(self):
        super().__init__('sensor_processor')

        # ROS 2 parameters
        self.declare_parameter('input_topic', 'imu/raw')
        self.declare_parameter('output_topic', 'imu/processed')
        self.declare_parameter('window_size', 5)

        # Acceleration calibration offsets
        self.declare_parameter('accel_offset_x', 0.0)
        self.declare_parameter('accel_offset_y', 0.0)
        self.declare_parameter('accel_offset_z', 0.0)

        # Angular velocity calibration offsets
        self.declare_parameter('gyro_offset_x', 0.0)
        self.declare_parameter('gyro_offset_y', 0.0)
        self.declare_parameter('gyro_offset_z', 0.0)

        # Automatic gyro calibration
        self.declare_parameter('auto_calibrate', False)
        self.declare_parameter('calibration_samples', 100)
        self.declare_parameter('gyro_still_threshold', 0.05)
        
        # Anomaly detection thresholds
        self.declare_parameter('max_acceleration', 0.0)
        self.declare_parameter('max_angular_velocity', 0.0)

        self.input_topic = self.get_parameter(
            'input_topic').value
        self.output_topic = self.get_parameter(
            'output_topic').value

        self.window_size = self.get_parameter(
            'window_size').value

        if self.window_size < 1:
            raise ValueError('window_size must be at least 1')

        self.calibration_samples = self.get_parameter(
            'calibration_samples').value

        if self.calibration_samples < 1:
            raise ValueError(
                'calibration_samples must be at least 1'
            )

        self.auto_calibrate = self.get_parameter(
            'auto_calibrate').value

        self.accel_offsets = [
            self.get_parameter('accel_offset_x').value,
            self.get_parameter('accel_offset_y').value,
            self.get_parameter('accel_offset_z').value
        ]

        self.gyro_offsets = [
            self.get_parameter('gyro_offset_x').value,
            self.get_parameter('gyro_offset_y').value,
            self.get_parameter('gyro_offset_z').value
        ]

        self.max_acceleration = self.get_parameter(
            'max_acceleration').value
        self.max_angular_velocity = self.get_parameter(
            'max_angular_velocity').value

        # Automatic calibration buffers
        self.calibration_buffer = [[], [], []]
        self.calibration_done = not self.auto_calibrate
        self.previous_angular_velocity = None

        # Moving average buffers
        self.accel_buffer = [
            deque(maxlen=self.window_size) for _ in range(3)
        ]

        self.gyro_buffer = [
            deque(maxlen=self.window_size) for _ in range(3)
        ]

        self.anomaly_count = 0

        # Publisher and Subscriber
        self.publisher = self.create_publisher(
            Imu,
            self.output_topic,
            10
        )

        self.subscription = self.create_subscription(
            Imu,
            self.input_topic,
            self.sensor_callback,
            10
        )

        self.get_logger().info('Sensor Processor started')
        self.get_logger().info(f'Input: {self.input_topic}')
        self.get_logger().info(f'Output: {self.output_topic}')

        if self.auto_calibrate:
            self.get_logger().info(
                'Automatic gyro calibration started. '
                'Keep the sensor stationary.'
            )
            self.gyro_still_threshold = self.get_parameter(
                'gyro_still_threshold').value
    
    def moving_average(self, buffer, value):
        buffer.append(value)
        return sum(buffer) / len(buffer)

    def sensor_callback(self, msg):

        # Get raw acceleration and angular velocity
        acceleration = [
            msg.linear_acceleration.x,
            msg.linear_acceleration.y,
            msg.linear_acceleration.z
        ]

        angular_velocity = [
            msg.angular_velocity.x,
            msg.angular_velocity.y,
            msg.angular_velocity.z
        ]

        # Automatic gyro calibration
        if not self.calibration_done:

            # Check angular velocity change
            if self.previous_angular_velocity is not None:
                difference = [
                    abs(angular_velocity[i] -
                        self.previous_angular_velocity[i])
                    for i in range(3)
                ]

                if any(v > self.gyro_still_threshold
                       for v in difference):

                    # Reset calibration buffers
                    self.calibration_buffer = [[], [], []]

                    self.get_logger().warning(
                        'Sensor movement detected. '
                        'Calibration restarted.'
                    )

                    self.previous_angular_velocity = (
                        angular_velocity.copy()
                    )
                    return

            self.previous_angular_velocity = (
                angular_velocity.copy()
            )

            # Collect calibration samples
            for i in range(3):
                self.calibration_buffer[i].append(
                    angular_velocity[i]
                )

            sample_count = len(self.calibration_buffer[0])

            if sample_count >= self.calibration_samples:

                self.gyro_offsets = [
                    sum(buffer) / len(buffer)
                    for buffer in self.calibration_buffer
                ]

                self.calibration_done = True

                for buffer in self.gyro_buffer:
                    buffer.clear()

                self.get_logger().info(
                    'Automatic gyro calibration completed'
                )
                self.get_logger().info(
                    f'Gyro offsets: {self.gyro_offsets}'
                )

            else:
                if sample_count % 10 == 0:
                    self.get_logger().info(
                        f'Calibrating gyro: '
                        f'{sample_count}/'
                        f'{self.calibration_samples}'
                    )

                return

        # Copy input message
        processed_msg = copy.deepcopy(msg)

        # Manual and automatic calibration
        acceleration = [
            value - offset
            for value, offset in zip(
                acceleration, self.accel_offsets)
        ]

        angular_velocity = [
            value - offset
            for value, offset in zip(
                angular_velocity, self.gyro_offsets)
        ]

        # Anomaly detection
        anomaly = False

        if self.max_acceleration > 0.0:
            if any(abs(v) > self.max_acceleration
                   for v in acceleration):
                anomaly = True

        if self.max_angular_velocity > 0.0:
            if any(abs(v) > self.max_angular_velocity
                   for v in angular_velocity):
                anomaly = True

        if anomaly:
            self.anomaly_count += 1

            if self.anomaly_count == 1 or \
                    self.anomaly_count % 100 == 0:
                self.get_logger().warning(
                    f'Abnormal sensor data detected: '
                    f'{self.anomaly_count} occurrences'
                )

        # Moving average filtering
        filtered_accel = [
            self.moving_average(self.accel_buffer[i], value)
            for i, value in enumerate(acceleration)
        ]

        filtered_gyro = [
            self.moving_average(self.gyro_buffer[i], value)
            for i, value in enumerate(angular_velocity)
        ]

        # Update output message
        processed_msg.linear_acceleration.x = filtered_accel[0]
        processed_msg.linear_acceleration.y = filtered_accel[1]
        processed_msg.linear_acceleration.z = filtered_accel[2]

        processed_msg.angular_velocity.x = filtered_gyro[0]
        processed_msg.angular_velocity.y = filtered_gyro[1]
        processed_msg.angular_velocity.z = filtered_gyro[2]

        # Publish processed data
        self.publisher.publish(processed_msg)


def main(args=None):
    rclpy.init(args=args)

    node = SensorProcessor()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

