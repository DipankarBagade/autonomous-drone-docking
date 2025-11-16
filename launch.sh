#!/bin/bash

cd ~/drone_docking_project
source venv/bin/activate
export PYTHONPATH="${PYTHONPATH}:${PWD}"

case "$1" in
    "sim")
        echo "Launching PX4 Gazebo with landing pad..."
        export GAZEBO_MODEL_PATH="${PWD}/models:${GAZEBO_MODEL_PATH}"
        cd PX4-Autopilot
        make px4_sitl gazebo-classic
        ;;
    "sim-world")
        echo "Launching with custom world..."
        export GAZEBO_MODEL_PATH="${PWD}/models:${GAZEBO_MODEL_PATH}"
        cd PX4-Autopilot
        WORLD=${PWD}/../worlds/landing_pad.world make px4_sitl gazebo-classic
        ;;
    "mission")
        echo "Running full precision landing mission..."
        PYTHONPATH=. python3 src/main.py --mode full
        ;;
    "test")
        echo "Running test flight..."
        PYTHONPATH=. python3 src/main.py --mode test
        ;;
    "vision")
        echo "Testing vision system..."
        PYTHONPATH=. python3 src/main.py --mode vision
        ;;
    "dashboard")
        echo "Starting dashboard..."
        PYTHONPATH=. python3 dashboard/app.py
        ;;
    *)
        echo "Usage: ./launch.sh [sim|sim-world|mission|test|vision|dashboard]"
        ;;
esac
