import argparse
import socket
import time

from pixel_to_robot import pixel_to_robot


ROBOT_IP = "192.168.64.10"
SCRIPT_PORT = 30002
DASHBOARD_PORT = 29999

CLOSE_PROGRAMS = {
    "pen": "rg2_close_pen.urp",
    "apple": "rg2_close_apple.urp",
    "bottle": "rg2_close_bottle.urp",
}
OPEN_PROGRAM = "rg2_open.urp"

DEFAULT_OBJECT = "pen"
DEFAULT_PIXEL_X = 927
DEFAULT_PIXEL_Y = 803
TESTED_SOURCE_X = 0.290266
TESTED_SOURCE_Y = -0.061121

# TCP pose measured when the gripper reached the desk.
DESK_TOUCH_Z = -0.008163
VERTICAL_OBJECT_ORIENTATION = (3.141, -0.126276, 0.090007)
HORIZONTAL_OBJECT_ORIENTATION = (2.199, -2.301, 0.062)
OBJECT_ORIENTATIONS = {
    "vertical": VERTICAL_OBJECT_ORIENTATION,
    "horizontal": HORIZONTAL_OBJECT_ORIENTATION,
}

# Backwards-compatible defaults used by the existing standalone integration.
RX, RY, RZ = VERTICAL_OBJECT_ORIENTATION

APPROACH_Z = 0.066805
GRASP_Z = DESK_TOUCH_Z + 0.017
LIFT_Z = DESK_TOUCH_Z + 0.120
PLACE_Z = GRASP_Z+0.01

# First fixed place location: 10 cm in +Y from the pickup position.
PLACE_X = TESTED_SOURCE_X
PLACE_Y = TESTED_SOURCE_Y + 0.100

MOTION_ACCEL = 0.08
MOTION_SPEED = 0.10
DESCEND_SPEED = 0.015

MOTION_WAIT_SECONDS = 8
PLACE_TRANSFER_WAIT_SECONDS = 16
PLACE_DESCEND_WAIT_SECONDS = 10
DASHBOARD_WAIT_SECONDS = 0.2
POLL_SECONDS = 0.5
PROGRAM_TIMEOUT_SECONDS = 20

# Response/settle time after each RG2 open/close command.
RG2_RESPONSE_SECONDS = 5


def pose(x, y, z, object_orientation="vertical"):
    rx, ry, rz = OBJECT_ORIENTATIONS[object_orientation]
    return [x, y, z, rx, ry, rz]


def send_urscript(script, wait_seconds):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(5)
        s.connect((ROBOT_IP, SCRIPT_PORT))
        s.sendall((script + "\n").encode("utf-8"))
    time.sleep(wait_seconds)


def dashboard_cmd(command):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(5)
        s.connect((ROBOT_IP, DASHBOARD_PORT))
        banner = s.recv(1024).decode(errors="ignore").strip()
        if banner:
            print("Dashboard:", banner)
        s.sendall((command + "\n").encode("utf-8"))
        time.sleep(DASHBOARD_WAIT_SECONDS)
        return s.recv(4096).decode(errors="ignore").strip()


def program_state():
    return dashboard_cmd("programState")


def print_dashboard_diagnostics():
    print("Dashboard diagnostics:")
    for command in (
        "robotmode",
        "safetystatus",
        "programState",
        "is in remote control",
        "get operational mode",
    ):
        try:
            print(f"{command} =>", dashboard_cmd(command))
        except OSError as exc:
            print(f"{command} => ERROR: {exc}")


def wait_until_stopped():
    started_at = time.time()
    while time.time() - started_at < PROGRAM_TIMEOUT_SECONDS:
        state = program_state()
        print("programState =>", state)
        if "STOPPED" in state:
            return
        time.sleep(POLL_SECONDS)
    raise TimeoutError("Pendant program did not stop before timeout.")


def run_pendant_program(program_name):
    print()
    print("Loading:", program_name)
    load_reply = dashboard_cmd(f"load {program_name}")
    print("load =>", load_reply)
    if "loading program" not in load_reply.lower():
        raise RuntimeError(f"Could not load {program_name}: {load_reply}")

    play_reply = dashboard_cmd("play")
    print("play =>", play_reply)
    if "starting program" not in play_reply.lower():
        print_dashboard_diagnostics()
        raise RuntimeError(f"Could not start {program_name}: {play_reply}")

    print(f"Waiting {RG2_RESPONSE_SECONDS} seconds for RG2 response.")
    time.sleep(RG2_RESPONSE_SECONDS)
    state = program_state()
    print("programState =>", state)
    if "PLAYING" in state:
        print("Program is still playing after response time; stopping:", program_name)
        print("stop =>", dashboard_cmd("stop"))
    elif "STOPPED" in state:
        print("Finished pendant program:", program_name)
    else:
        print("Program state after response time:", state)


def make_move_motion(name, message, target_pose, speed):
    return f"""
def {name}():
  popup("{message}", "Python", False, False, blocking=False)
  movel(p{target_pose}, a={MOTION_ACCEL}, v={speed})
  sleep(0.2)
end
"""


def make_place_transfer_motion(lift_pose, place_above_pose):
    return f"""
def place_transfer_motion():
  popup("Lifting object", "Python", False, False, blocking=False)
  movel(p{lift_pose}, a={MOTION_ACCEL}, v={MOTION_SPEED})
  popup("Moving to place location", "Python", False, False, blocking=False)
  movel(p{place_above_pose}, a={MOTION_ACCEL}, v={MOTION_SPEED})
end
"""


def print_plan(object_name, source_pose, grasp_pose, lift_pose, place_above_pose, place_pose):
    print("Planned pick-and-place")
    print("Object:", object_name)
    print("TCP orientation [RX, RY, RZ]:", source_pose[3:])
    print("Move above pickup:", source_pose)
    print("Descend to grasp:", grasp_pose)
    print("Close gripper program:", CLOSE_PROGRAMS[object_name])
    print("Lift:", lift_pose)
    print("Move above place:", place_above_pose)
    print("Descend to place:", place_pose)
    print("Open gripper program:", OPEN_PROGRAM)
    print("Lift after release:", place_above_pose)
    print("RG2 response time:", RG2_RESPONSE_SECONDS, "seconds")


def parse_args():
    parser = argparse.ArgumentParser(description="UR3e + RG2 planned pick-and-place.")
    parser.add_argument("--object", default=DEFAULT_OBJECT, choices=sorted(CLOSE_PROGRAMS))
    parser.add_argument(
        "--orientation",
        default="vertical",
        choices=sorted(OBJECT_ORIENTATIONS),
        help="Detected pen/bottle pose in the camera image.",
    )
    parser.add_argument("--pixel-x", type=int, default=DEFAULT_PIXEL_X)
    parser.add_argument("--pixel-y", type=int, default=DEFAULT_PIXEL_Y)
    parser.add_argument("--source-x", type=float)
    parser.add_argument("--source-y", type=float)
    parser.add_argument("--use-pixel-source", action="store_true")
    parser.add_argument("--place-x", type=float, default=PLACE_X)
    parser.add_argument("--place-y", type=float, default=PLACE_Y)
    parser.add_argument("--place-pixel-x", type=int)
    parser.add_argument("--place-pixel-y", type=int)
    parser.add_argument("--grasp-z", type=float, default=GRASP_Z)
    parser.add_argument("--place-z", type=float, default=PLACE_Z)
    parser.add_argument("--skip-initial-open", action="store_true")
    parser.add_argument("--skip-reach-confirmation", action="store_true")
    parser.add_argument("--auto-release", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()

    if (args.source_x is None) != (args.source_y is None):
        raise ValueError("Use both --source-x and --source-y, or neither.")

    pickup_from_pixel_x, pickup_from_pixel_y = pixel_to_robot(
        args.pixel_x, args.pixel_y, args.object)
    if args.source_x is not None:
        source_x = args.source_x
        source_y = args.source_y
        source_note = "command-line robot XY"
    elif args.use_pixel_source:
        source_x = pickup_from_pixel_x
        source_y = pickup_from_pixel_y
        source_note = "pixel_to_robot XY"
    else:
        source_x = TESTED_SOURCE_X
        source_y = TESTED_SOURCE_Y
        source_note = "default tested robot XY"

    if (args.place_pixel_x is None) != (args.place_pixel_y is None):
        raise ValueError("Use both --place-pixel-x and --place-pixel-y, or neither.")

    if args.place_pixel_x is not None:
        place_x, place_y = pixel_to_robot(
            args.place_pixel_x, args.place_pixel_y, args.object)
        place_note = "pixel_to_robot place XY"
    else:
        place_x = args.place_x
        place_y = args.place_y
        place_note = "fixed robot place XY"

    source_pose = pose(source_x, source_y, APPROACH_Z, args.orientation)
    grasp_pose = pose(source_x, source_y, args.grasp_z, args.orientation)
    lift_pose = pose(source_x, source_y, LIFT_Z, args.orientation)
    place_above_pose = pose(place_x, place_y, LIFT_Z, args.orientation)
    place_pose = pose(place_x, place_y, args.place_z, args.orientation)

    print("Pickup pixel:", args.pixel_x, args.pixel_y)
    print("Pickup pixel_to_robot result:", pickup_from_pixel_x, pickup_from_pixel_y)
    print("Final pickup XY:", source_x, source_y)
    print("Pickup source:", source_note)
    print("Object orientation:", args.orientation)
    print("Place source:", place_note)
    if args.place_pixel_x is not None:
        print("Place pixel:", args.place_pixel_x, args.place_pixel_y)
    print()
    print_plan(args.object, source_pose, grasp_pose, lift_pose, place_above_pose, place_pose)

    if args.dry_run:
        print()
        print("Dry run only. Remove --dry-run to send robot and gripper commands.")
        return

    required_confirmation = f"MOVE {args.object.upper()}"
    confirmation = input(f'\nType "{required_confirmation}" to run the real sequence: ')
    if confirmation != required_confirmation:
        print("Cancelled. No robot command sent.")
        return

    if not args.skip_initial_open:
        run_pendant_program(OPEN_PROGRAM)

    send_urscript(
        make_move_motion("move_above_pick", "Moving above pickup", source_pose, MOTION_SPEED),
        wait_seconds=MOTION_WAIT_SECONDS,
    )
    send_urscript(
        make_move_motion("descend_to_grasp", "Descending to grasp", grasp_pose, DESCEND_SPEED),
        wait_seconds=MOTION_WAIT_SECONDS,
    )

    print()
    print("At grasp pose:", grasp_pose)
    if not args.skip_reach_confirmation:
        answer = input('If the TCP is at grasp position, type "REACHED": ')
        if answer != "REACHED":
            print("Cancelled before close.")
            return

    run_pendant_program(CLOSE_PROGRAMS[args.object])

    send_urscript(
        make_place_transfer_motion(lift_pose, place_above_pose),
        wait_seconds=PLACE_TRANSFER_WAIT_SECONDS,
    )
    send_urscript(
        make_move_motion("descend_to_place", "Descending to place", place_pose, DESCEND_SPEED),
        wait_seconds=PLACE_DESCEND_WAIT_SECONDS,
    )

    print()
    print("At place pose:", place_pose)
    if not args.auto_release:
        answer = input('If the TCP is at place position, type "RELEASE": ')
        if answer != "RELEASE":
            print("Cancelled before release. The object should still be held.")
            return

    run_pendant_program(OPEN_PROGRAM)

    send_urscript(
        make_move_motion("lift_after_release", "Lifting after release", place_above_pose, MOTION_SPEED),
        wait_seconds=MOTION_WAIT_SECONDS,
    )
    print("Pick-and-place sequence finished.")


if __name__ == "__main__":
    main()
