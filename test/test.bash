#!/bin/bash
# SPDX-FileCopyrightText: 2026 Chikato Onodera
# SPDX-License-Identifier: BSD-3-Clause

set -e

WS="${1:-$HOME/ros2_ws}"
cd "$WS"

source /opt/ros/jazzy/setup.bash

colcon build --packages-select mypkg
source install/setup.bash

NODE_LOG=$(mktemp)
OUTPUT_LOG=$(mktemp)

NODE_PID=""
ECHO_PID=""

cleanup() {
    if [ -n "$ECHO_PID" ]; then
        kill -INT "$ECHO_PID" 2>/dev/null || true
        wait "$ECHO_PID" 2>/dev/null || true
    fi

    if [ -n "$NODE_PID" ]; then
        kill "$NODE_PID" 2>/dev/null || true
        wait "$NODE_PID" 2>/dev/null || true
    fi

    rm -f "$NODE_LOG" "$OUTPUT_LOG"
}

trap cleanup EXIT

# Start sensor processor
ros2 run mypkg sensor_processor --ros-args \
    -p window_size:=2 \
    -p accel_offset_x:=1.0 \
    -p accel_offset_y:=1.0 \
    -p accel_offset_z:=1.0 \
    -p gyro_offset_x:=0.1 \
    -p gyro_offset_y:=0.2 \
    -p gyro_offset_z:=0.1 \
    > "$NODE_LOG" 2>&1 &

NODE_PID=$!

# Wait for node startup
for i in {1..50}; do
    if grep -q "Sensor Processor started" "$NODE_LOG"; then
        break
    fi

    if ! kill -0 "$NODE_PID" 2>/dev/null; then
        echo "FAIL: sensor_processor stopped unexpectedly."
        exit 1
    fi

    sleep 0.2
done

if ! grep -q "Sensor Processor started" "$NODE_LOG"; then
    echo "FAIL: sensor_processor did not start."
    exit 1
fi

echo "PASS: sensor_processor started successfully."

# Start persistent subscriber
PYTHONUNBUFFERED=1 timeout 15s ros2 topic echo \
    /imu/processed > "$OUTPUT_LOG" 2>&1 &

ECHO_PID=$!

# Wait until the subscriber is connected
CONNECTED=false

for i in {1..50}; do
    SUB_COUNT=$(ros2 topic info /imu/processed 2>/dev/null |
        awk '/Subscription count:/ {print $3}')

    if [[ "$SUB_COUNT" =~ ^[0-9]+$ ]] && [ "$SUB_COUNT" -ge 1 ]; then
        CONNECTED=true
        break
    fi

    sleep 0.2
done

if [ "$CONNECTED" != true ]; then
    echo "FAIL: Output subscriber did not connect."
    exit 1
fi

echo "PASS: ROS 2 subscriber connected."

# Publish first IMU message
ros2 topic pub --once /imu/raw sensor_msgs/msg/Imu \
    "{linear_acceleration: {x: 3.0, y: 4.0, z: 9.0}, angular_velocity: {x: 0.2, y: 0.4, z: 0.3}}" \
    > /dev/null

sleep 0.3

# Publish second IMU message
ros2 topic pub --once /imu/raw sensor_msgs/msg/Imu \
    "{linear_acceleration: {x: 5.0, y: 6.0, z: 11.0}, angular_velocity: {x: 0.4, y: 0.6, z: 0.5}}" \
    > /dev/null

# Wait until two processed messages arrive
RECEIVED=false

for i in {1..50}; do
    COUNT=$(grep -c '^linear_acceleration:$' "$OUTPUT_LOG" || true)

    if [ "$COUNT" -ge 2 ]; then
        RECEIVED=true
        break
    fi

    sleep 0.2
done

if [ "$RECEIVED" != true ]; then
    echo "FAIL: Did not receive two processed messages."
    cat "$OUTPUT_LOG"
    exit 1
fi

echo "PASS: Two processed messages received."

# Stop subscriber and flush output
kill -INT "$ECHO_PID" 2>/dev/null || true
wait "$ECHO_PID" 2>/dev/null || true
ECHO_PID=""

# Extract the last processed message
check_value() {
    SECTION="$1"
    AXIS="$2"
    EXPECTED="$3"

    ACTUAL=$(awk -v section="$SECTION" -v axis="$AXIS" '
        $0 == section ":" {
            inside = 1
            next
        }

        /^[^[:space:]]/ {
            inside = 0
        }

        inside && $1 == axis ":" {
            value = $2
        }

        END {
            print value
        }
    ' "$OUTPUT_LOG")

    if [ -z "$ACTUAL" ]; then
        echo "FAIL: Could not read $SECTION $AXIS"
        exit 1
    fi

    if ! awk -v actual="$ACTUAL" -v expected="$EXPECTED" \
        'BEGIN { exit !(actual + 0 - expected < 0.00001 && actual + 0 - expected > -0.00001) }'; then
        echo "FAIL: $SECTION $AXIS expected $EXPECTED, got $ACTUAL"
        exit 1
    fi

    echo "PASS: $SECTION $AXIS = $ACTUAL"
}

check_value linear_acceleration x 3.0
check_value linear_acceleration y 4.0
check_value linear_acceleration z 9.0

check_value angular_velocity x 0.2
check_value angular_velocity y 0.3
check_value angular_velocity z 0.3

echo "All sensor processing tests passed."

