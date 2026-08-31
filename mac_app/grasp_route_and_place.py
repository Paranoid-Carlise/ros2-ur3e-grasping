"""YOLO-guided standalone UR3e/RG2 routed grasp and transfer."""

import argparse
import math

import planned_pick_and_place as pick
from auto_pick_and_place import detect_target
from pixel_to_robot import pixel_to_robot


ROUTE_XY = (
    (0.183740, -0.117227),
    (0.412930, -0.122034),
    (0.412921, 0.142542),
    (0.179187, 0.113113),
)
PLACE_XY = (0.295198, -0.002304)
TRANSFER_AND_PLACE_WAIT_SECONDS = 26
ROUTE_BLEND_RADIUS = 0.010
APPLE_PIXEL_OFFSET_X = 0
APPLE_PIXEL_OFFSET_Y = 0
BOTTLE_PIXEL_OFFSET_X = 15
BOTTLE_PIXEL_OFFSET_Y = 15


def make_route_script(object_orientation):
    rx, ry, rz = pick.OBJECT_ORIENTATIONS[object_orientation]
    route_poses = [
        [x, y, pick.LIFT_Z, rx, ry, rz]
        for x, y in ROUTE_XY
    ]
    place_above = [
        PLACE_XY[0], PLACE_XY[1], pick.LIFT_Z, rx, ry, rz]
    place_pose = [
        PLACE_XY[0], PLACE_XY[1], pick.PLACE_Z, rx, ry, rz]
    route_moves = "\n".join(
        f'  movel(p{pose}, a={pick.MOTION_ACCEL}, '
        f'v={pick.MOTION_SPEED}, r={ROUTE_BLEND_RADIUS})'
        for pose in route_poses
    )
    return f"""
def grasp_route_and_place():
  current = get_actual_tcp_pose()
  clearance = p[current[0], current[1], {pick.LIFT_Z},
                current[3], current[4], current[5]]
  popup("Lifting vertically", "Python", False, False, blocking=False)
  movel(clearance, a={pick.MOTION_ACCEL}, v={pick.MOTION_SPEED})
  popup("Following transfer route", "Python", False, False, blocking=False)
{route_moves}
  movel(p{place_above}, a={pick.MOTION_ACCEL}, v={pick.MOTION_SPEED})
  popup("Descending vertically to place", "Python", False, False, blocking=False)
  movel(p{place_pose}, a={pick.MOTION_ACCEL}, v={pick.DESCEND_SPEED})
end
"""


def print_plan(object_name, orientation, detection, pickup_pixel, pickup_xy):
    rx, ry, rz = pick.OBJECT_ORIENTATIONS[orientation]
    print("YOLO-guided grasp-route-place plan")
    print("Object:", object_name)
    print("Detection confidence:", f"{detection['confidence']:.3f}")
    print("Raw detection center:", detection["center"])
    print("Final pickup pixel:", pickup_pixel)
    print("Robot pickup XY:", pickup_xy)
    print("Move above pickup:", [pickup_xy[0], pickup_xy[1], pick.APPROACH_Z])
    print("Descend to grasp:", [pickup_xy[0], pickup_xy[1], pick.GRASP_Z])
    print("Close program:", pick.CLOSE_PROGRAMS[object_name])
    print("Vertical lift Z:", pick.LIFT_Z)
    for index, (x, y) in enumerate(ROUTE_XY, start=1):
        print(f"Route {index}: [{x}, {y}, {pick.LIFT_Z}]")
    print("Place above:", [PLACE_XY[0], PLACE_XY[1], pick.LIFT_Z])
    print("Place:", [PLACE_XY[0], PLACE_XY[1], pick.PLACE_Z])
    print("TCP orientation:", [rx, ry, rz])
    print("Open program:", pick.OPEN_PROGRAM)


def parse_args():
    parser = argparse.ArgumentParser(
        description="YOLO detect, grasp, follow a fixed route, and place.")
    parser.add_argument(
        "--object", required=True, choices=sorted(pick.CLOSE_PROGRAMS))
    parser.add_argument("--apple-offset-x", type=int, default=APPLE_PIXEL_OFFSET_X)
    parser.add_argument("--apple-offset-y", type=int, default=APPLE_PIXEL_OFFSET_Y)
    parser.add_argument("--bottle-offset-x", type=int, default=BOTTLE_PIXEL_OFFSET_X)
    parser.add_argument("--bottle-offset-y", type=int, default=BOTTLE_PIXEL_OFFSET_Y)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()

    # The operator must press c on the highlighted target. There is no
    # auto-confirm path and no second typed motion confirmation.
    detection = detect_target(args.object, auto_confirm=False)
    if detection.get("label") != args.object:
        raise RuntimeError("Confirmed detection does not match requested object")
    detected_orientation = detection.get("orientation")
    if detected_orientation == "ambiguous":
        raise RuntimeError("Object orientation is ambiguous; no command was sent")
    orientation = (
        "vertical" if detected_orientation == "not_required"
        else detected_orientation
    )
    if orientation not in pick.OBJECT_ORIENTATIONS:
        raise RuntimeError("Detected object orientation is invalid")

    raw_x, raw_y = detection["center"]
    offset_x = 0
    offset_y = 0
    if args.object == "apple":
        offset_x, offset_y = args.apple_offset_x, args.apple_offset_y
    elif args.object == "bottle":
        offset_x, offset_y = args.bottle_offset_x, args.bottle_offset_y
    pixel_x = int(raw_x + offset_x)
    pixel_y = int(raw_y + offset_y)
    robot_x, robot_y = pixel_to_robot(pixel_x, pixel_y, args.object)
    if not all(math.isfinite(value) for value in (robot_x, robot_y)):
        raise RuntimeError("Pixel-to-robot conversion returned invalid coordinates")

    print_plan(
        args.object,
        orientation,
        detection,
        (pixel_x, pixel_y),
        (robot_x, robot_y),
    )
    if args.dry_run:
        print("Dry run only. The c confirmation did not send any robot command.")
        return

    approach_pose = pick.pose(robot_x, robot_y, pick.APPROACH_Z, orientation)
    grasp_pose = pick.pose(robot_x, robot_y, pick.GRASP_Z, orientation)
    pick.run_pendant_program(pick.OPEN_PROGRAM)
    pick.send_urscript(
        pick.make_move_motion(
            "move_above_routed_pick",
            "Moving above detected object",
            approach_pose,
            pick.MOTION_SPEED,
        ),
        wait_seconds=pick.MOTION_WAIT_SECONDS,
    )
    pick.send_urscript(
        pick.make_move_motion(
            "descend_to_routed_grasp",
            "Descending vertically to grasp",
            grasp_pose,
            pick.DESCEND_SPEED,
        ),
        wait_seconds=pick.MOTION_WAIT_SECONDS,
    )
    pick.run_pendant_program(pick.CLOSE_PROGRAMS[args.object])
    pick.send_urscript(
        make_route_script(orientation),
        wait_seconds=TRANSFER_AND_PLACE_WAIT_SECONDS,
    )
    pick.run_pendant_program(pick.OPEN_PROGRAM)

    release_lift_pose = pick.pose(
        PLACE_XY[0], PLACE_XY[1], pick.LIFT_Z, orientation)
    pick.send_urscript(
        pick.make_move_motion(
            "lift_after_routed_release",
            "Lifting after release",
            release_lift_pose,
            pick.MOTION_SPEED,
        ),
        wait_seconds=pick.MOTION_WAIT_SECONDS,
    )
    print("Routed grasp-and-place sequence finished.")


if __name__ == "__main__":
    main()
