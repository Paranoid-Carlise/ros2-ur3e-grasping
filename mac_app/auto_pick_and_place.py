import argparse

import cv2
from ultralytics import YOLO

import planned_pick_and_place as pick
from pixel_to_robot import pixel_to_robot
from select_target_object import (
    CONFIDENCE_THRESHOLD,
    MODEL_PATH,
    VALID_OBJECTS,
    draw_detection,
    get_best_matching_detection,
)


APPLE_PIXEL_OFFSET_X = 0
APPLE_PIXEL_OFFSET_Y = 0
BOTTLE_PIXEL_OFFSET_X = 45
BOTTLE_PIXEL_OFFSET_Y = 60
DISPLAY_SCALE = 0.45


def ask_for_target_object():
    target = input("Target object (pen, apple, bottle): ").strip().lower()
    if target not in VALID_OBJECTS:
        valid_names = ", ".join(sorted(VALID_OBJECTS))
        raise ValueError(f"Unknown object '{target}'. Choose one of: {valid_names}")
    return target


def detect_target(target_object, auto_confirm=False):
    model = YOLO(MODEL_PATH)
    camera = cv2.VideoCapture(0)
    if not camera.isOpened():
        raise RuntimeError("Camera could not be opened")

    print(f"Looking for: {target_object}")
    print("Press c to confirm the highlighted target, or q to cancel.")

    selected_detection = None
    try:
        while True:
            ret, frame = camera.read()
            if not ret:
                raise RuntimeError("Could not read frame from camera")

            results = model(frame, verbose=False)
            selected_detection = get_best_matching_detection(results[0], model, target_object)
            display_frame = results[0].plot()

            if selected_detection:
                draw_detection(display_frame, selected_detection)
                if auto_confirm:
                    return selected_detection
            else:
                cv2.putText(
                    display_frame,
                    f"No {target_object} above {CONFIDENCE_THRESHOLD:.2f}",
                    (20, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2,
                )

            display_preview = cv2.resize(
                display_frame,
                None,
                fx=DISPLAY_SCALE,
                fy=DISPLAY_SCALE,
                interpolation=cv2.INTER_AREA,
            )
            cv2.imshow("Auto Pick Target", display_preview)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("c") and selected_detection:
                return selected_detection
            if key == ord("q"):
                raise RuntimeError("Cancelled target detection")
    finally:
        camera.release()
        cv2.destroyAllWindows()


def make_poses(source_x, source_y, place_x, place_y, grasp_z, place_z, object_orientation):
    source_pose = pick.pose(source_x, source_y, pick.APPROACH_Z, object_orientation)
    grasp_pose = pick.pose(source_x, source_y, grasp_z, object_orientation)
    lift_pose = pick.pose(source_x, source_y, pick.LIFT_Z, object_orientation)
    place_above_pose = pick.pose(place_x, place_y, pick.LIFT_Z, object_orientation)
    place_pose = pick.pose(place_x, place_y, place_z, object_orientation)
    return source_pose, grasp_pose, lift_pose, place_above_pose, place_pose


def move_above_target_only(source_x, source_y, object_orientation):
    source_pose = pick.pose(source_x, source_y, pick.APPROACH_Z, object_orientation)
    print("Move-above-only target pose:", source_pose)

    confirmation = input('\nType "MOVE ABOVE" to move above the detected target: ')
    if confirmation != "MOVE ABOVE":
        print("Cancelled. No robot command sent.")
        return

    pick.send_urscript(
        pick.make_move_motion(
            "move_above_detected_target",
            "Moving above detected target",
            source_pose,
            pick.MOTION_SPEED,
        ),
        wait_seconds=pick.MOTION_WAIT_SECONDS,
    )
    print("Move-above-only command finished.")


def run_pick_and_place(
    object_name,
    object_orientation,
    source_x,
    source_y,
    place_x,
    place_y,
    grasp_z,
    place_z,
    auto_release,
):
    source_pose, grasp_pose, lift_pose, place_above_pose, place_pose = make_poses(
        source_x,
        source_y,
        place_x,
        place_y,
        grasp_z,
        place_z,
        object_orientation,
    )

    print()
    pick.print_plan(object_name, source_pose, grasp_pose, lift_pose, place_above_pose, place_pose)

    required_confirmation = f"MOVE {object_name.upper()}"
    confirmation = input(f'\nType "{required_confirmation}" to run the real sequence: ')
    if confirmation != required_confirmation:
        print("Cancelled. No robot command sent.")
        return

    pick.run_pendant_program(pick.OPEN_PROGRAM)

    pick.send_urscript(
        pick.make_move_motion("move_above_pick", "Moving above pickup", source_pose, pick.MOTION_SPEED),
        wait_seconds=pick.MOTION_WAIT_SECONDS,
    )
    pick.send_urscript(
        pick.make_move_motion("descend_to_grasp", "Descending to grasp", grasp_pose, pick.DESCEND_SPEED),
        wait_seconds=pick.MOTION_WAIT_SECONDS,
    )

    print()
    print("At grasp pose:", grasp_pose)
    answer = input('If the TCP is at grasp position, type "REACHED": ')
    if answer != "REACHED":
        print("Cancelled before close.")
        return

    pick.run_pendant_program(pick.CLOSE_PROGRAMS[object_name])

    pick.send_urscript(
        pick.make_place_transfer_motion(lift_pose, place_above_pose),
        wait_seconds=pick.PLACE_TRANSFER_WAIT_SECONDS,
    )
    pick.send_urscript(
        pick.make_move_motion("descend_to_place", "Descending to place", place_pose, pick.DESCEND_SPEED),
        wait_seconds=pick.PLACE_DESCEND_WAIT_SECONDS,
    )

    print()
    print("At place pose:", place_pose)
    if not auto_release:
        answer = input('If the TCP is at place position, type "RELEASE": ')
        if answer != "RELEASE":
            print("Cancelled before release. The object should still be held.")
            return

    pick.run_pendant_program(pick.OPEN_PROGRAM)

    pick.send_urscript(
        pick.make_move_motion(
            "lift_after_release",
            "Lifting after release",
            place_above_pose,
            pick.MOTION_SPEED,
        ),
        wait_seconds=pick.MOTION_WAIT_SECONDS,
    )
    print("Automatic pick-and-place finished.")


def parse_args():
    parser = argparse.ArgumentParser(description="YOLO-selected automatic pick-and-place.")
    parser.add_argument("--object", choices=sorted(VALID_OBJECTS))
    parser.add_argument("--auto-confirm-detection", action="store_true")
    parser.add_argument("--place-x", type=float, default=pick.PLACE_X)
    parser.add_argument("--place-y", type=float, default=pick.PLACE_Y)
    parser.add_argument("--place-pixel-x", type=int)
    parser.add_argument("--place-pixel-y", type=int)
    parser.add_argument("--pixel-offset-x", type=int, default=0)
    parser.add_argument("--pixel-offset-y", type=int, default=0)
    parser.add_argument("--robot-offset-x", type=float, default=0.0)
    parser.add_argument("--robot-offset-y", type=float, default=0.0)
    parser.add_argument("--grasp-z", type=float, default=pick.GRASP_Z)
    parser.add_argument("--place-z", type=float, default=pick.PLACE_Z)
    parser.add_argument("--move-above-only", action="store_true")
    parser.add_argument("--auto-release", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()
    object_name = args.object or ask_for_target_object()

    detection = detect_target(object_name, auto_confirm=args.auto_confirm_detection)
    detected_orientation = detection["orientation"]
    if detected_orientation == "ambiguous":
        raise RuntimeError(
            "Object orientation is ambiguous. Reposition the object or camera; "
            "no robot command was sent."
        )
    object_orientation = (
        "vertical" if detected_orientation == "not_required" else detected_orientation
    )
    raw_pixel_x, raw_pixel_y = detection["center"]
    apple_offset_x = APPLE_PIXEL_OFFSET_X if object_name == "apple" else 0
    apple_offset_y = APPLE_PIXEL_OFFSET_Y if object_name == "apple" else 0
    bottle_offset_x = BOTTLE_PIXEL_OFFSET_X if object_name == "bottle" else 0
    bottle_offset_y = BOTTLE_PIXEL_OFFSET_Y if object_name == "bottle" else 0
    pixel_x = raw_pixel_x + args.pixel_offset_x + apple_offset_x + bottle_offset_x
    pixel_y = raw_pixel_y + args.pixel_offset_y + apple_offset_y + bottle_offset_y
    source_x, source_y = pixel_to_robot(pixel_x, pixel_y, object_name)
    source_x += args.robot_offset_x
    source_y += args.robot_offset_y

    if (args.place_pixel_x is None) != (args.place_pixel_y is None):
        raise ValueError("Use both --place-pixel-x and --place-pixel-y, or neither.")

    if args.place_pixel_x is not None:
        place_x, place_y = pixel_to_robot(
            args.place_pixel_x, args.place_pixel_y, object_name)
        place_source = "pixel_to_robot place XY"
    else:
        place_x = args.place_x
        place_y = args.place_y
        place_source = "fixed robot place XY"

    source_pose, grasp_pose, lift_pose, place_above_pose, place_pose = make_poses(
        source_x,
        source_y,
        place_x,
        place_y,
        args.grasp_z,
        args.place_z,
        object_orientation,
    )

    print()
    print("Selected target:")
    print("label:", detection["label"])
    print("confidence:", f"{detection['confidence']:.2f}")
    print("bbox:", detection["bbox"])
    print("detected object pose:", detected_orientation)
    print("selected robot orientation:", object_orientation)
    print("TCP orientation [RX, RY, RZ]:", source_pose[3:])
    print("raw pixel center:", detection["center"])
    print("final pickup pixel:", (pixel_x, pixel_y))
    print("pixel offset:", (args.pixel_offset_x, args.pixel_offset_y))
    print("apple pixel X offset:", apple_offset_x)
    print("apple pixel Y offset:", apple_offset_y)
    print("bottle pixel X offset:", bottle_offset_x)
    print("bottle pixel Y offset:", bottle_offset_y)
    print("robot offset:", (args.robot_offset_x, args.robot_offset_y))
    print("robot pickup XY:", source_x, source_y)
    print("place source:", place_source)
    print("robot place XY:", place_x, place_y)
    print()
    pick.print_plan(object_name, source_pose, grasp_pose, lift_pose, place_above_pose, place_pose)

    if args.dry_run:
        print("Dry run only. Remove --dry-run to move the robot.")
        return

    if args.move_above_only:
        move_above_target_only(source_x, source_y, object_orientation)
        return

    run_pick_and_place(
        object_name=object_name,
        object_orientation=object_orientation,
        source_x=source_x,
        source_y=source_y,
        place_x=place_x,
        place_y=place_y,
        grasp_z=args.grasp_z,
        place_z=args.place_z,
        auto_release=args.auto_release,
    )


if __name__ == "__main__":
    main()
