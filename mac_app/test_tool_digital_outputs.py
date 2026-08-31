import socket
import time


ROBOT_IP = "192.168.64.10"
PORT = 30002

TOOL_VOLTAGE = 24
PINS_TO_TEST = [0, 1]
DWELL_SECONDS = 2.0


def build_urscript():
    steps = []
    for pin in PINS_TO_TEST:
        steps.append(
            f"""
  popup("Tool DO{pin} ON", "Python", False, False, blocking=False)
  set_tool_digital_out({pin}, True)
  sleep({DWELL_SECONDS})
  popup("Tool DO{pin} OFF", "Python", False, False, blocking=False)
  set_tool_digital_out({pin}, False)
  sleep({DWELL_SECONDS})
"""
        )

    return f"""
def test_tool_digital_outputs():
  popup("Setting tool voltage to {TOOL_VOLTAGE}V", "Python", False, False, blocking=False)
  set_tool_voltage({TOOL_VOLTAGE})
  sleep(1.0)
{''.join(steps)}
  popup("Tool digital output test complete", "Python", False, False, blocking=False)
end
"""


def send_script(script):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(5)
        s.connect((ROBOT_IP, PORT))
        s.sendall((script + "\n").encode("utf-8"))
        time.sleep(3)


def main():
    print("Tool digital output test")
    print("Robot:", ROBOT_IP)
    print("Tool voltage:", TOOL_VOLTAGE)
    print("Pins:", PINS_TO_TEST)
    print()
    print("Only run this if the gripper is safely clear of objects and people.")
    answer = input('Type "TOOLIO" to send this test: ').strip()
    if answer != "TOOLIO":
        print("Cancelled. No robot command sent.")
        return

    send_script(build_urscript())
    print("Tool digital output test command sent")


if __name__ == "__main__":
    main()
