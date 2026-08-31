import socket
import time

ROBOT_IP = "192.168.64.10"
PORT = 30002

HOME_Q = [0.927201, -1.464465, -1.723238, -1.463026, 1.538185, -0.573029]

script = f"""
def go_home():
  popup("Moving to home", "Python", False, False, blocking=False)
  movej({HOME_Q}, a=0.3, v=0.08)
  popup("Home reached", "Python", False, False, blocking=False)
end
"""

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.settimeout(5)
    s.connect((ROBOT_IP, PORT))
    s.sendall((script + "\n").encode("utf-8"))
    time.sleep(3)

print("Home command sent")