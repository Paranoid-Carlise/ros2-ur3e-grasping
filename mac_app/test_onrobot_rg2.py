import socket
import time


ROBOT_IP = "192.168.64.10"
PORT = 30002

# RG2 width is in millimeters.
# RG2 force is normally in newtons.
OPEN_WIDTH_MM = 80
CLOSE_WIDTH_MM = 20
FORCE_N = 20


def build_popup_script():
    return f"""
def test_onrobot_rg2_popup():
  popup("Python connected: RG2 test starting", "Python", False, False, blocking=False)
  sleep(1.0)
end
"""


def build_rg2_script():
    return f"""
def test_onrobot_rg2():
  popup("RG2 close command", "Python", False, False, blocking=False)
  rg_grip({CLOSE_WIDTH_MM}, {FORCE_N})
  sleep(2.0)

  popup("RG2 open command", "Python", False, False, blocking=False)
  rg_grip({OPEN_WIDTH_MM}, {FORCE_N})
  sleep(2.0)

  popup("OnRobot RG2 test complete", "Python", False, False, blocking=False)
end
"""


def send_script(script):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(5)
        s.connect((ROBOT_IP, PORT))
        s.sendall((script + "\n").encode("utf-8"))
        time.sleep(3)


def main():
    print("OnRobot RG2 gripper test")
    print("Robot:", ROBOT_IP)
    print("Close width:", CLOSE_WIDTH_MM, "mm")
    print("Open width:", OPEN_WIDTH_MM, "mm")
    print("Force:", FORCE_N, "N")
    print()
    print("Only run this if the RG2 is safely clear of objects and people.")
    answer = input('Type "RG2" to send this test: ').strip()
    if answer != "RG2":
        print("Cancelled. No robot command sent.")
        return

    print("Sending popup-only confirmation first...")
    send_script(build_popup_script())
    time.sleep(1)

    print("Sending RG2 command test...")
    send_script(build_rg2_script())
    print("OnRobot RG2 test command sent")


if __name__ == "__main__":
    main()
