import socket
import time
from pixel_to_robot import pixel_to_robot

ROBOT_IP = "192.168.64.10"
PORT = 30002

# Test pixel from YOLO
PIXEL_X = 1191
PIXEL_Y = 862

# Use the orientation from your calibration TCP reading
RX = -3.109186
RY = 0.11285
RZ = -0.101005

# Your table/object z from the TCP reading
TARGET_Z = 0.001789

# Move 5 cm above the object first
APPROACH_Z = TARGET_Z+0.10 

robot_x, robot_y = pixel_to_robot(PIXEL_X, PIXEL_Y)

target_pose = [
    robot_x,
    robot_y,
    APPROACH_Z,
    RX,
    RY,
    RZ,
]

script = f"""
def move_above_target():
  popup("Moving above target", "Python", False, False, blocking=False)
  movel(p{target_pose}, a=0.03, v=0.01)
  popup("Above target reached", "Python", False, False, blocking=False)
end
"""

print("Pixel target:", PIXEL_X, PIXEL_Y)
print("Robot target:", target_pose)

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.settimeout(5)
    s.connect((ROBOT_IP, PORT))
    s.sendall((script + "\n").encode("utf-8"))
    time.sleep(3)

print("Move above target command sent")