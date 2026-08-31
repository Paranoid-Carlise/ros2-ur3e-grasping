import socket
import time
from math import sqrt

from run_rg2_pendant_program import CLOSE_PROGRAMS, OPEN_PROGRAM, run_program


ROBOT_IP = "192.168.64.10"
PORT = 30002

# Known safe home from go_home.py
HOME_Q = [0.927201, -1.464465, -1.723238, -1.463026, 1.538185, -0.573029]

# Stable TCP orientation from move_above_pixel_target.py
RX = -3.109186
RY = 0.11285
RZ = -0.101005

# Use the tested table/object Z from move_above_pixel_target.py.
# Increase this value if the gripper/object needs more clearance.
GRASP_Z = 0.001789
APPROACH_OFFSET = 0.10
APPROACH_Z = GRASP_Z + APPROACH_OFFSET

# Two known calibrated robot XY positions from calibration_points.py.
# Pick pixel:  (262, 788) -> robot: (0.16974, 0.076783)
# Place pixel: (658, 965) -> robot: (0.251388, 0.016445)
PICK_X = 0.16974
PICK_Y = 0.076783

PLACE_X = 0.251388
PLACE_Y = 0.016445

MOVE_A = 0.03
MOVE_V = 0.01
DESCEND_A = 0.02
DESCEND_V = 0.005

# Start with approach-only until both fixed spots are confirmed reachable.
# Change to "full" after approach-only succeeds.
TEST_MODE = "approach_only"  # "approach_only" or "full"
OBJECT_NAME = "apple"  # "pen", "apple", or "bottle"

# Conservative reach sanity check for UR3e-style base-frame x/y values.
# This is not a full safety model, but it catches obvious bad coordinates.
MAX_XY_RADIUS = 0.50


def pose(x, y, z):
    return [x, y, z, RX, RY, RZ]


PICK_APPROACH = pose(PICK_X, PICK_Y, APPROACH_Z)
PICK_GRASP = pose(PICK_X, PICK_Y, GRASP_Z)
PLACE_APPROACH = pose(PLACE_X, PLACE_Y, APPROACH_Z)
PLACE_RELEASE = pose(PLACE_X, PLACE_Y, GRASP_Z)


def build_approach_only_script():
    return f"""
def two_spot_motion_test():
  popup("Approach-only two spot test", "Python", False, False, blocking=False)

  movej({HOME_Q}, a=0.3, v=0.08)

  popup("Moving above pick spot", "Python", False, False, blocking=False)
  movel(p{PICK_APPROACH}, a={MOVE_A}, v={MOVE_V})

  popup("Moving above place spot", "Python", False, False, blocking=False)
  movel(p{PLACE_APPROACH}, a={MOVE_A}, v={MOVE_V})

  movej({HOME_Q}, a=0.3, v=0.08)

  popup("Approach-only test complete", "Python", False, False, blocking=False)
end
"""


def build_move_to_pick_script():
    return f"""
def move_to_pick_spot():
  popup("Moving to pick spot", "Python", False, False, blocking=False)
  movej({HOME_Q}, a=0.3, v=0.08)
  movel(p{PICK_APPROACH}, a={MOVE_A}, v={MOVE_V})
  movel(p{PICK_GRASP}, a={DESCEND_A}, v={DESCEND_V})
end
"""


def build_move_to_place_script():
    return f"""
def move_to_place_spot():
  popup("Moving to place spot", "Python", False, False, blocking=False)
  movel(p{PICK_APPROACH}, a={MOVE_A}, v={MOVE_V})
  movel(p{PLACE_APPROACH}, a={MOVE_A}, v={MOVE_V})
  movel(p{PLACE_RELEASE}, a={DESCEND_A}, v={DESCEND_V})
end
"""


def build_finish_script():
    return f"""
def finish_two_spot_test():
  popup("Finishing two spot test", "Python", False, False, blocking=False)
  movel(p{PLACE_APPROACH}, a={MOVE_A}, v={MOVE_V})
  movej({HOME_Q}, a=0.3, v=0.08)
  popup("Two spot grip/release test complete", "Python", False, False, blocking=False)
end
"""


def build_urscript():
    if TEST_MODE == "approach_only":
        return build_approach_only_script()

    return f"""
def open_gripper():
  # TODO: replace with real gripper open command.
  sleep(1.0)
end

def close_gripper():
  # TODO: replace with real gripper close command.
  sleep(1.0)
end

def two_spot_grip_release_test():
  popup("Starting two spot grip/release test", "Python", False, False, blocking=False)

  movej({HOME_Q}, a=0.3, v=0.08)

  open_gripper()

  popup("Moving above pick spot", "Python", False, False, blocking=False)
  movel(p{PICK_APPROACH}, a={MOVE_A}, v={MOVE_V})
  popup("Descending at pick spot", "Python", False, False, blocking=False)
  movel(p{PICK_GRASP}, a={DESCEND_A}, v={DESCEND_V})
  close_gripper()
  movel(p{PICK_APPROACH}, a={MOVE_A}, v={MOVE_V})

  popup("Moving above place spot", "Python", False, False, blocking=False)
  movel(p{PLACE_APPROACH}, a={MOVE_A}, v={MOVE_V})
  popup("Descending at place spot", "Python", False, False, blocking=False)
  movel(p{PLACE_RELEASE}, a={DESCEND_A}, v={DESCEND_V})
  open_gripper()
  movel(p{PLACE_APPROACH}, a={MOVE_A}, v={MOVE_V})

  movej({HOME_Q}, a=0.3, v=0.08)

  popup("Two spot grip/release test complete", "Python", False, False, blocking=False)
end
"""


def validate_spots():
    if TEST_MODE not in ("approach_only", "full"):
        raise ValueError('TEST_MODE must be "approach_only" or "full".')
    if TEST_MODE == "full" and OBJECT_NAME not in CLOSE_PROGRAMS:
        raise ValueError(
            f"Unknown OBJECT_NAME: {OBJECT_NAME}. "
            f"Known objects: {', '.join(CLOSE_PROGRAMS)}"
        )
    if (PICK_X, PICK_Y) == (0.0, 0.0) or (PLACE_X, PLACE_Y) == (0.0, 0.0):
        raise ValueError(
            "Set PICK_X/PICK_Y and PLACE_X/PLACE_Y before running this robot test."
        )
    for name, x, y in (
        ("pick", PICK_X, PICK_Y),
        ("place", PLACE_X, PLACE_Y),
    ):
        xy_radius = sqrt((x * x) + (y * y))
        if xy_radius > MAX_XY_RADIUS:
            raise ValueError(
                f"{name} spot looks too far away: x={x}, y={y}, "
                f"xy radius={xy_radius:.3f} m. Check that these are robot TCP "
                "x/y values in meters, not image pixels or another coordinate frame."
            )


def send_script(script):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(5)
        s.connect((ROBOT_IP, PORT))
        s.sendall((script + "\n").encode("utf-8"))
        time.sleep(1)


def run_full_sequence():
    close_program = CLOSE_PROGRAMS[OBJECT_NAME]

    print("Opening RG2 with:", OPEN_PROGRAM)
    run_program(OPEN_PROGRAM)

    print("Moving to pick spot...")
    send_script(build_move_to_pick_script())
    time.sleep(8)

    print(f"Closing RG2 for {OBJECT_NAME} with:", close_program)
    run_program(close_program)

    print("Moving to place spot...")
    send_script(build_move_to_place_script())
    time.sleep(8)

    print("Opening RG2 with:", OPEN_PROGRAM)
    run_program(OPEN_PROGRAM)

    print("Returning home...")
    send_script(build_finish_script())
    time.sleep(8)


def main():
    validate_spots()

    print("Two spot motion test")
    print("Mode:", TEST_MODE)
    print("Object:", OBJECT_NAME)
    print("Pick approach:", PICK_APPROACH)
    print("Pick grasp:   ", PICK_GRASP)
    print("Place approach:", PLACE_APPROACH)
    print("Place release: ", PLACE_RELEASE)
    print()
    if TEST_MODE == "approach_only":
        print("This mode only moves above the two fixed spots. It will not descend.")
    else:
        print("This mode uses pendant RG2 programs for open/close.")
        print("Close program:", CLOSE_PROGRAMS[OBJECT_NAME])
        print("Open program:", OPEN_PROGRAM)
    print()

    answer = input('Type "MOVE" to send this motion to the robot: ').strip()
    if answer != "MOVE":
        print("Cancelled. No robot command sent.")
        return

    if TEST_MODE == "full":
        run_full_sequence()
    else:
        send_script(build_urscript())
        time.sleep(8)
    print("Two spot grip/release command sent")


if __name__ == "__main__":
    main()
