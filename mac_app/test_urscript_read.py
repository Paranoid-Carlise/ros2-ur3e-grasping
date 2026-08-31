import socket
import time

ROBOT_IP = "192.168.64.10"

def dashboard_cmd(cmd):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(3)
        s.connect((ROBOT_IP, 29999))
        print(s.recv(1024).decode(errors="ignore").strip())
        s.sendall((cmd + "\n").encode())
        time.sleep(0.2)
        print(cmd, "=>", s.recv(4096).decode(errors="ignore").strip())

for cmd in [
    "robotmode",
    "safetystatus",
    "programState",
    "get operational mode",
    "is in remote control",
]:
    try:
        dashboard_cmd(cmd)
    except Exception as e:
        print(cmd, "ERROR:", e)

script = """def py_popup():
  popup("Hello from Python", "Python Test", False, False, blocking=False)
end
"""

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.settimeout(3)
    s.connect((ROBOT_IP, 30002))
    s.sendall((script + "\n").encode("utf-8"))
    time.sleep(1)

print("sent to 30002")