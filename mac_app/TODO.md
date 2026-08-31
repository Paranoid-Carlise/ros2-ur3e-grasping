# TODO

## Project Goal

Build an autonomous robotic grasping system where a user can type the object they want, and the UR3e robot will detect, localize, grasp, and place that object.

Final workflow:

```text
User text command
      |
      v
Object selection agent
      |
      v
YOLO object detection
      |
      v
Target pixel center
      |
      v
Pixel-to-robot coordinate transform
      |
      v
Safe robot motion planning
      |
      v
UR3e pick-and-place
      |
      v
Object grasp complete
```

## Completed

- [x] Robot network configured
- [x] Dashboard communication tested
- [x] URScript socket communication tested
- [x] Small joint movement tested
- [x] Python virtual environment created
- [x] VSCode environment configured
- [x] TCP pose reading tested
- [x] Joint position reading tested
- [x] Home position movement tested
- [x] YOLO camera detection tested
- [x] Pixel coordinate extraction tested
- [x] Camera calibration completed
- [x] Pixel-to-robot coordinate transformation implemented
- [x] Robot movement above pixel target tested
- [x] Custom YOLO model trained
- [x] Stable TCP approach pose tested above a pixel target
- [x] RG2 pendant-program runner created using the robot Dashboard socket
- [x] Object-specific RG2 close programs mapped for pen, apple, and bottle
- [x] RG2 open, close, hold/open, close/open, and stop command flow added

## YOLO Retraining

- [x] Decide final object classes for grasping: pen, apple, bottle
- [x] Collect image dataset for target objects
- [x] Capture images from the same camera angle used in the lab
- [x] Include different object positions and rotations
- [x] Label images with bounding boxes
- [x] Split dataset into train and validation sets
- [x] Retrain YOLO model on custom object classes
- [x] Export best trained model
- [x] Create custom YOLO test script using `/Users/carl/Vscode/runs/detect/train5/weights/best.pt`
- [x] Confirm the final trained model path is stable or copy `best.pt` into this project
- [x] Replace `yolov8n.pt` in `yolo_camera_test.py` with the custom trained model
- [x] Compare new model accuracy against the original YOLO model
- [x] Test whether detected object center is stable enough for grasping
- [x] Add confidence threshold filtering for custom object detection
- [x] Add optional frame averaging or repeated-detection check for a stable center pixel

## Next Step: Text-Selected Detection To Robot Approach

- [x] Create `select_target_object.py`
- [x] Load the custom trained YOLO model
- [x] Ask the user to type one target object: pen, apple, or bottle
- [x] Reject unknown object names clearly
- [x] Detect only matching objects from the live camera frame
- [x] If multiple matching objects are detected, select one target by highest confidence first
- [x] Output selected object label, confidence, bounding box, and pixel center
- [x] Convert selected pixel center using `pixel_to_robot.py`
- [x] Print the planned robot pose before sending any URScript
- [ ] Add a dry-run mode that does not move the robot
- [ ] Add a typed confirmation before real robot movement
- [ ] Reuse the stable TCP orientation from `move_above_pixel_target.py`
- [ ] Move above the selected object using the tested approach height
- [ ] Test with one object class at a time in the lab

## Text Command Agent

- [x] Create a command input script
- [x] Allow user to type target object name
- [x] Match typed object name to YOLO class name
- [x] Reject unknown object names clearly
- [x] If multiple matching objects are detected, choose one target
- [ ] Add target selection rule:
  - [x] highest confidence
  - [x] closest to image center
  - [x] largest bounding box
- [x] Output selected object label, confidence, and pixel center
- [ ] Connect selected pixel center to pixel-to-robot conversion
- [ ] Add dry-run confirmation before real robot movement

## Pick And Place

- [x] Create planned pick-and-place script
- [x] Move above selected object
- [x] Descend slowly to grasp height
- [x] Close gripper
- [x] Lift object
- [x] Move to fixed place location
- [x] Open gripper
- [x] Return robot to home position
- [x] Test each movement step separately in lab
- [x] Test complete pick-and-place sequence in lab

## Gripper Control

- [x] Confirm gripper model/type: OnRobot RG2
- [x] Find correct gripper control method: pendant-saved OnRobot RG2 program nodes controlled through the Dashboard socket
- [x] Create `run_rg2_pendant_program.py`
- [x] Map object-specific close programs:
  - [x] `rg2_close_pen.urp`
  - [x] `rg2_close_apple.urp`
  - [x] `rg2_close_bottle.urp`
- [x] Add open program command using `rg2_open.urp`
- [x] Add hold/open test flow for checking grip before release
- [x] Create reusable `gripper.py` wrapper around the pendant-program runner
- [x] Implement `open_gripper()`
- [x] Implement `close_gripper(object_name)`
- [x] Test gripper open command on the real robot
- [x] Test gripper close command on the real robot for pen, apple, and bottle
- [x] Combine gripper commands with robot motion

## ROS 2 Prototype / Migration

Current strategy: keep real YOLO detection on macOS, then send the detected object label and pixel center into the UTM ROS 2 dry-run pipeline. UTM does not need to run YOLO inference.

- [x] Decide ROS 2 environment:
  - [x] VM using UTM
- [x] Create ROS 2 workspace in UTM
- [x] Create ROS 2 package for robotic grasping
- [x] Create fake detection publisher node for early pipeline testing
- [x] Create dry-run grasp pipeline node
- [x] Create object command node for typed user requests
- [x] Test ROS 2 topics without robot using fake detections
- [x] Decide to keep YOLO detection on macOS using the final working camera/model setup
- [ ] Get real Mac YOLO output for the selected object:
  - [ ] object class
  - [ ] confidence
  - [ ] pixel center `u`, `v`
- [ ] Publish the Mac YOLO result into UTM ROS 2 on `/detections`
- [ ] Copy real calibration files into the UTM ROS 2 package:
  - [ ] `pixel_to_robot.py`
  - [ ] `calibration_points.py`
- [ ] Replace fake UTM pixel scaling with real homography-based `pixel_to_robot()`
- [ ] Copy final TCP and pick-and-place constants into UTM ROS 2 pipeline:
  - [ ] `RX`, `RY`, `RZ`
  - [ ] `APPROACH_Z`, `GRASP_Z`, `LIFT_Z`, `PLACE_Z`
  - [ ] fixed place pose values
  - [ ] RG2 open/close program names
- [ ] Make UTM ROS 2 print the real dry-run pick-and-place plan from Mac detection pixels
- [ ] Save screenshot evidence of Mac YOLO output plus UTM ROS 2 dry-run plan
- [ ] Document that the UTM ROS 2 version is a prototype/dry-run migration, not full Linux YOLO inference
- [ ] Later connect ROS 2 pipeline to UR3e driver and RG2 control

## Final Autonomous System

- [ ] User types desired object
- [ ] Agent checks whether object class exists
- [ ] Camera captures live frame
- [ ] YOLO detects available objects
- [ ] System selects requested object
- [ ] System extracts target pixel center
- [ ] Pixel coordinate converts to robot coordinate
- [ ] Safety checks approve or reject target
- [ ] Robot executes pick-and-place
- [ ] System reports success or failure

## Report And Demo Evidence

- [ ] Add system architecture diagram
- [ ] Add YOLO retraining explanation
- [ ] Add calibration method
- [ ] Add calibration error table
- [ ] Add safety limits explanation
- [ ] Add text-command agent explanation
- [ ] Add ROS 2 migration plan
- [ ] Add screenshots of detection results
- [ ] Add photos or videos of robot tests
- [ ] Add final limitations and future work

## Final Milestones

- [x] Milestone 1: Accurate custom YOLO model
- [x] Milestone 2: Text command selects correct detected object
- [x] Milestone 3: Pixel-to-robot target is accurate and safe
- [x] Milestone 4: Robot moves above requested object
- [x] Milestone 5: Gripper opens and closes correctly
- [x] Milestone 6: Full autonomous grasp works in lab
- [ ] Milestone 7: ROS 2 version demonstrated or documented
- [ ] Milestone 8: Final report completed
