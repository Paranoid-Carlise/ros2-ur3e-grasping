import socket
import time


ROBOT_IP = "192.168.64.10"
PORT = 30002

# Robotiq URCap gripper daemon usually listens on the robot controller itself.
GRIPPER_SOCKET_HOST = "127.0.0.1"
GRIPPER_SOCKET_PORT = 63352

# Robotiq position range is usually 0=open, 255=closed.
OPEN_POS = 0
CLOSE_POS = 255
SPEED = 120
FORCE = 80


def build_urscript():
    return f"""
def test_robotiq_gripper():
  popup("URScript received: Robotiq test", "Python", False, False, blocking=False)
  sleep(0.5)

  popup("Opening Robotiq socket", "Python", False, False, blocking=False)
  socket_open("{GRIPPER_SOCKET_HOST}", {GRIPPER_SOCKET_PORT}, "robotiq")
  sleep(0.5)

  popup("Activating Robotiq gripper", "Python", False, False, blocking=False)
  socket_send_string("SET ACT 1", "robotiq")
  socket_send_byte(10, "robotiq")
  sleep(0.1)
  socket_send_string("SET GTO 1", "robotiq")
  socket_send_byte(10, "robotiq")
  sleep(0.1)
  socket_send_string("SET SPE {SPEED}", "robotiq")
  socket_send_byte(10, "robotiq")
  sleep(0.1)
  socket_send_string("SET FOR {FORCE}", "robotiq")
  socket_send_byte(10, "robotiq")
  sleep(1.0)

  popup("Closing Robotiq gripper", "Python", False, False, blocking=False)
  socket_send_string("SET POS {CLOSE_POS}", "robotiq")
  socket_send_byte(10, "robotiq")
  sleep(2.0)

  popup("Opening Robotiq gripper", "Python", False, False, blocking=False)
  socket_send_string("SET POS {OPEN_POS}", "robotiq")
  socket_send_byte(10, "robotiq")
  sleep(2.0)

  socket_close("robotiq")
  popup("Robotiq gripper test complete", "Python", False, False, blocking=False)
end
"""


def send_script(script):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(5)
        s.connect((ROBOT_IP, PORT))
        s.sendall((script + "\n").encode("utf-8"))
        time.sleep(3)


def main():
    print("Robotiq gripper test")
    print("Robot:", ROBOT_IP)
    print("Controller gripper socket:", GRIPPER_SOCKET_HOST, GRIPPER_SOCKET_PORT)
    print("Close position:", CLOSE_POS)
    print("Open position:", OPEN_POS)
    print("Speed:", SPEED)
    print("Force:", FORCE)
    print()
    print("Only run this if the gripper is safely clear of objects and people.")
    answer = input('Type "ROBOTIQ" to send this test: ').strip()
    if answer != "ROBOTIQ":
        print("Cancelled. No robot command sent.")
        return

    send_script(build_urscript())
    print("Robotiq gripper test command sent")


if __name__ == "__main__":
    main()
