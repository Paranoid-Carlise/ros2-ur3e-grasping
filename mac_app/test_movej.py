import socket
import time

ROBOT_IP = "192.168.64.10"
PORT = 30002

script = """
def test_move_up_movej():
  popup("Tiny up using movej", "Python", False, False, blocking=False)

  p = get_actual_tcp_pose()
  p[2] = p[2] + 0.005

  q_target = get_inverse_kin(p)

  movej(q_target, a=0.05, v=0.02)

  sleep(1.0)
  popup("Tiny movej up finished", "Python", False, False, blocking=False)
end
"""

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.settimeout(5)
    s.connect((ROBOT_IP, PORT))
    s.sendall((script + "\n").encode("utf-8"))
    time.sleep(10)

print("Tiny upward movej command sent")