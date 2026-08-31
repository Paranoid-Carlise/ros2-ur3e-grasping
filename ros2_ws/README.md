# UR3e ROS 2 Jazzy workspace

This clean workspace contains the `ur3e_rtde_control` Python package and its
custom action interface package. It never moves at startup and defaults to dry-run.

The action goal uses robot-base-frame X/Y coordinates. Camera pixel conversion and
YOLO publishing should remain upstream; the surviving calibration data needs review
before reuse because one point has robot Y `-0.87873`, which is inconsistent with
the other measurements and is likely a decimal-place typo.

## Ubuntu 24.04 ARM64 setup

```bash
sudo apt update
sudo apt install -y ros-jazzy-desktop python3-colcon-common-extensions python3-rosdep python3-venv
sudo rosdep init 2>/dev/null || true
rosdep update

python3 -m venv --system-site-packages ~/ur3e_venv
source ~/ur3e_venv/bin/activate
python -m pip install --upgrade pip
python -m pip install ur-rtde

source /opt/ros/jazzy/setup.bash
python -c "import rclpy, rtde_control, rtde_receive; print('imports OK')"

cd ~/ros2_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

## Dry-run launch and action test

Terminal 1:

```bash
source ~/ur3e_venv/bin/activate
source /opt/ros/jazzy/setup.bash
cd ~/ros2_ws
source install/setup.bash
ros2 launch ur3e_rtde_control ur3e_rtde_control.launch.py dry_run:=true
```

Terminal 2:

```bash
source ~/ur3e_venv/bin/activate
source /opt/ros/jazzy/setup.bash
cd ~/ros2_ws
source install/setup.bash
ros2 action list
ros2 action send_goal --feedback /grasp ur3e_rtde_interfaces/action/Grasp \
  "{object_name: pen, object_orientation: vertical, target_x: 0.275017, target_y: 0.056018}"
```

Action clients can request cancellation through the standard ROS 2 Action API. An
operator stop is also available from another terminal:

```bash
ros2 service call /stop std_srvs/srv/Trigger '{}'
```

Keep `dry_run` true
until the robot installation, safety envelope, pendant programs, TCP, and poses have
all been independently revalidated on the rebuilt system.
