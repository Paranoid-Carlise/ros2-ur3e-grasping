
---

# Real-Time Object Detection for Robotic Grasping

## Project Status (June 2026)

## 1. Project Overview

**Project Title**

Real-Time Object Detection for Robotic Grasping using YOLOv8 and UR3e Robot

### Objective

Develop a real-time robotic grasping system capable of:

1. Detecting objects using YOLOv8
2. Obtaining object center coordinates
3. Transforming image coordinates into robot coordinates
4. Controlling a UR3e collaborative robot
5. Executing an autonomous grasp sequence

The complete workflow is

```
Camera
      │
      ▼
YOLOv8 Detection
      │
      ▼
Object Center (Pixel)
      │
      ▼
Coordinate Transformation
      │
      ▼
Robot Coordinate
      │
      ▼
UR3e Motion Control
      │
      ▼
Grasp
      │
      ▼
Place
```

---

# 2. Hardware

Robot

```
Universal Robots UR3e
```

Controller

```
PolyScope 5+
```

Network

```
Robot IP:
192.168.64.10
```

Computer

```
MacBook Air (Apple Silicon)
```

Development

```
VSCode
```

---

# 3. Current Network Configuration

Robot

```
IP
192.168.64.10

Subnet
255.255.255.0

Gateway
192.168.64.1
```

Mac

```
USB Ethernet Adapter

IP
192.168.64.3

Subnet
255.255.255.0
```

Communication has been verified using

```
ping 192.168.64.10
```

---

# 4. Software Environment

Python

```
Python 3.11
```

Virtual Environment

```
Robotic_arms/.venv
```

VSCode

Interpreter

```
Robotic_arms/.venv
```

---

# 5. Current Folder Structure

```
Robotic_arms/

│
├── .venv
│
├── test.py
│
├── test_urscript_read.py
│
├── test_small_move.py
│
├── Basic RTD.py
│
└── yolov8n.pt
```

---

# 6. Communication Status

## Verified

### Dashboard Server

Connection successful.

Robot mode can be queried.

Example:

```
Robotmode: RUNNING
```

---

### URScript Socket

Socket communication established successfully.

```
socket.connect()
```

works correctly.

---

### Robot Motion

Robot is now capable of executing **small joint movements** from Python.

This confirms that

* Python → Robot communication works
* Robot accepts URScript
* External Control is functioning
* Network configuration is correct

---

# 7. Robot Configuration

Verified

✓ Power ON

✓ Brake Released

✓ Robot Active

✓ Normal Mode

✓ Simulation OFF

✓ External Control URCap Installed

✓ Remote Control Enabled

---

# 8. YOLO Status

YOLOv8 has already been installed.

Model

```
yolov8n.pt
```

Current test

```
from ultralytics import YOLO

model = YOLO("yolov8n.pt")
```

works correctly.

---

# 9. Completed Milestones

✓ Build development environment

✓ Configure Python

✓ Configure VSCode

✓ Create virtual environment

✓ Configure robot network

✓ Verify robot connectivity

✓ Dashboard communication

✓ URScript communication

✓ Execute first robot movement

---

# 10. Remaining Tasks

## Phase 1

Robot Control Module

* MoveJ

* MoveL

* Speed control

* Acceleration control

* TCP Pose

* Joint State

---

## Phase 2

YOLO Integration

```
Camera

↓

YOLO Detection

↓

Bounding Box

↓

Object Center
```

---

## Phase 3

Coordinate Transformation

Need to implement

```
Pixel

↓

Camera Coordinate

↓

Robot Coordinate
```

Including

Camera intrinsic calibration

Extrinsic calibration

Homogeneous transformation

---

## Phase 4

Robot Grasp Pipeline

```
Move Home

↓

Detect

↓

Calculate Position

↓

Move Above Object

↓

Move Down

↓

Grasp

↓

Lift

↓

Move Target

↓

Release

↓

Return Home
```

---

## Phase 5

Error Handling

Need to implement

Connection Lost

Emergency Stop

Protective Stop

Robot Not Ready

Timeout Recovery

---

# 11. Future Improvements

Potential future work

* Depth Camera
* RealSense Integration
* ArUco Marker Calibration
* Multi-object Detection
* Object Tracking
* Pick-and-Place Optimization
* ROS2 Integration
* Gripper Feedback
* Collision Avoidance

---

# 12. Current Goal

Current development priority

```
Integrate YOLO detection with UR3e motion control.

Input:

Camera Image

↓

YOLO Detection

↓

Object Center

↓

Robot Motion

↓

Pick Object
```

---

# 13. Important Notes

The project currently **does not use ROS2** for robot control.

Communication is performed directly through

```
Python
        ↓
Socket
        ↓
URScript
        ↓
UR3e
```

The project is developed entirely in VSCode on macOS.


