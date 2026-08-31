import socket
import time

ROBOT_IP = "192.168.64.10"
MAC_IP = "192.168.64.3"
LISTEN_PORT = 50001


urscript = f"""
def send_robot_state():
  socket_open("{MAC_IP}", {LISTEN_PORT})

  q = get_actual_joint_positions()
  p = get_actual_tcp_pose()

  socket_send_string("JOINTS:")
  socket_send_line(to_str(q))

  socket_send_string("TCP:")
  socket_send_line(to_str(p))

  socket_close()
end
"""


# 1. Start a small server on your Mac
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((MAC_IP, LISTEN_PORT))
server.listen(1)

print("Listening for robot reply...")


# 2. Send URScript to the robot
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.settimeout(5)
    s.connect((ROBOT_IP, 30002))
    s.sendall((urscript + "\n").encode("utf-8"))

print("Script sent. Waiting...")


# 3. Receive the reply from the robot
conn, addr = server.accept()
with conn:
    print("Connected by:", addr)

    data = b""
    while True:
        chunk = conn.recv(4096)
        if not chunk:
            break
        data += chunk

print("\nRobot state:")
print(data.decode("utf-8", errors="ignore"))

server.close()