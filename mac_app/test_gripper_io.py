import socket
import time


ROBOT_IP = "192.168.64.10"
PORT = 30002

# Common choices:
#   "tool_digital_out"      -> set_tool_digital_out(pin, True/False)
#   "standard_digital_out"  -> set_standard_digital_out(pin, True/False)
GRIPPER_MODE = "standard_digital_out"
GRIPPER_PIN = 0
TOOL_VOLTAGE = 24

# Swap these if the gripper moves in the opposite direction.
OPEN_VALUE = True
CLOSE_VALUE = False


def gripper_command(value):
    if GRIPPER_MODE == "tool_digital_out":
        return f"set_tool_digital_out({GRIPPER_PIN}, {value})"
    if GRIPPER_MODE == "standard_digital_out":
        return f"set_standard_digital_out({GRIPPER_PIN}, {value})"
    raise ValueError(
        'GRIPPER_MODE must be "tool_digital_out" or "standard_digital_out".'
    )


def build_urscript():
    open_cmd = gripper_command(OPEN_VALUE)
    close_cmd = gripper_command(CLOSE_VALUE)
    setup_cmd = ""
    if GRIPPER_MODE == "tool_digital_out":
        setup_cmd = f"""
  popup("Setting tool voltage to {TOOL_VOLTAGE}V", "Python", False, False, blocking=False)
  set_tool_voltage({TOOL_VOLTAGE})
  sleep(1.0)
"""

    return f"""
def test_gripper_io():
{setup_cmd}
  popup("Testing gripper close", "Python", False, False, blocking=False)
  {close_cmd}
  sleep(2.0)

  popup("Testing gripper open", "Python", False, False, blocking=False)
  {open_cmd}
  sleep(2.0)

  popup("Gripper IO test complete", "Python", False, False, blocking=False)
end
"""


def send_script(script):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(5)
        s.connect((ROBOT_IP, PORT))
        s.sendall((script + "\n").encode("utf-8"))
        time.sleep(3)


def main():
    print("Gripper IO test")
    print("Mode:", GRIPPER_MODE)
    print("Pin:", GRIPPER_PIN)
    if GRIPPER_MODE == "tool_digital_out":
        print("Tool voltage:", TOOL_VOLTAGE)
    print("Close value:", CLOSE_VALUE)
    print("Open value:", OPEN_VALUE)
    print()
    print("Only run this if the gripper is safely clear of objects and people.")
    answer = input('Type "GRIPPER" to send this test: ').strip()
    if answer != "GRIPPER":
        print("Cancelled. No robot command sent.")
        return

    send_script(build_urscript())
    print("Gripper IO test command sent")


if __name__ == "__main__":
    main()
