import socket
import time


ROBOT_IP = "192.168.64.10"
DASHBOARD_PORT = 29999


def dashboard_cmd(command):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(5)
        s.connect((ROBOT_IP, DASHBOARD_PORT))
        banner = s.recv(1024).decode(errors="ignore").strip()
        if banner:
            print("Dashboard:", banner)
        s.sendall((command + "\n").encode("utf-8"))
        time.sleep(0.2)
        return s.recv(4096).decode(errors="ignore").strip()


def main():
    print("Clearing dashboard-controlled operational mode...")
    print("clear operational mode =>", dashboard_cmd("clear operational mode"))
    print("get operational mode =>", dashboard_cmd("get operational mode"))


if __name__ == "__main__":
    main()
