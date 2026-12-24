#!/bin/bash
# SPDX-FileCopyrightText: 2026 Chikato Onodera
# SPDX-License-Identifier: BSD-3-Clause

set -e

WS="${1:-$HOME/ros2_ws}"

cd "$WS"

source /opt/ros/jazzy/setup.bash

colcon build --packages-select mypkg

source install/setup.bash

LOG=$(mktemp)
trap 'rm -f "$LOG"' EXIT

set +e
timeout 5 ros2 run mypkg sensor_processor > "$LOG" 2>&1
STATUS=$?
set -e

cat "$LOG"

if grep -q "Sensor Processor started" "$LOG"; then
    echo "Test passed: sensor_processor started successfully."
else
    echo "Test failed: sensor_processor did not start."
    exit 1
fi

if [ "$STATUS" -ne 0 ] && [ "$STATUS" -ne 124 ]; then
    echo "Test failed: process exited with status $STATUS."
    exit 1
fi
