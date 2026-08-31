import socket
import time

ROBOT_IP = "192.168.64.10"
PORT = 30001

script = """
def small_joint_move():
  popup("Start small move", "Python", False, False, blocking=False)
  sleep(0.5)

  q = get_actual_joint_positions()
  target = [q[0], q[1], q[2], q[3], q[4], q[5] + 0.10]

  movej(target, a=0.3, v=0.08)

  popup("Move finished", "Python", False, False, blocking=False)
end
"""

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.settimeout(5)
    s.connect((ROBOT_IP, PORT))
    s.sendall((script + "\n").encode("utf-8"))
    time.sleep(2)

print("Small joint move sent")