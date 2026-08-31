# ROS 2 UR3e Vision-Guided Grasping

This project implements a modular vision-guided pick-and-place system for a
Universal Robots UR3e with an OnRobot RG2 gripper.

The camera and YOLO detector run on macOS. Selected object data is converted
from image pixels into robot-base coordinates and sent over a small TCP/JSON
bridge to ROS 2 Jazzy on Ubuntu 24.04 ARM64. Ubuntu validates the request and
executes the multi-stage grasp through a ROS 2 Action and `ur_rtde`.

## Architecture

```text
Mac YOLO detector
  -> target class, confidence, pixel centre and orientation
  -> calibrated pixel-to-robot transform
  -> TCP/JSON bridge
Ubuntu ROS 2 Grasp Action
  -> safety and workspace validation
  -> approach, descend, grasp, lift, transfer, release and return
  -> UR3e RTDE motion + RG2 pendant programs
```

## Repository layout

- `mac_app/`: authoritative Mac detector, calibration, supervisor and
  standalone grasping scripts.
- `ros2_ws/src/ur3e_rtde_control/`: ROS 2 controller, task executor, RTDE
  wrapper, safety validation, bridge, launch file and parameters.
- `ros2_ws/src/ur3e_rtde_interfaces/`: custom `Grasp.action` interface.
- `mac_bridge/` and `mac_supervisor/`: smaller integration/supervisor modules.
- `*_update/`: development snapshots retained for project traceability.

## Important safety behavior

- The ROS launch configuration defaults to `dry_run: true`.
- Starting the controller never initiates motion.
- Only one grasp command may execute at a time.
- Unsafe coordinates and ambiguous elongated-object orientations are rejected.
- Action cancellation and an explicit `/stop` service are available.
- Real operation requires deliberate `dry_run:=false` selection in the lab.

Always validate the active TCP, installation, workspace, calibration, robot
mode, safety mode and pendant emergency stop before physical operation.

## ROS build

On Ubuntu with ROS 2 Jazzy and the project Python environment active:

```bash
cd ~/ros2_ws
source /opt/ros/jazzy/setup.bash
python -m colcon build --symlink-install
source install/setup.bash
```

Safe launch:

```bash
ros2 launch ur3e_rtde_control ur3e_rtde_control.launch.py dry_run:=true
```

See [`ros2_ws/README.md`](ros2_ws/README.md) for detailed setup and testing
commands.

## Model and dataset files

Virtual environments, ROS build products, trained `.pt` weights, datasets and
generated presentation/report assets are intentionally not committed. Set the
local model path in the Mac configuration after cloning and retain trained
weights through an appropriate model-artifact store or Git LFS.
