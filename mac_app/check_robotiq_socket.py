import socket


ROBOT_IP = "192.168.64.10"
GRIPPER_PORT = 63352
TIMEOUT_SECONDS = 3


def send_command(sock, command):
    sock.sendall((command + "\n").encode("utf-8"))
    try:
        return sock.recv(1024).decode("utf-8", errors="replace").strip()
    except socket.timeout:
        return "<no reply>"


def main():
    print("Checking Robotiq gripper socket")
    print("Robot:", ROBOT_IP)
    print("Port:", GRIPPER_PORT)
    print()

    try:
        with socket.create_connection(
            (ROBOT_IP, GRIPPER_PORT),
            timeout=TIMEOUT_SECONDS,
        ) as sock:
            sock.settimeout(TIMEOUT_SECONDS)
            print("Connected to gripper socket.")
            for command in ("GET STA", "GET ACT", "GET POS", "GET PRE", "GET OBJ"):
                reply = send_command(sock, command)
                print(f"{command} -> {reply}")
    except OSError as exc:
        print("Could not connect to Robotiq socket.")
        print("Reason:", exc)
        print()
        print("This usually means the gripper is not controlled by the Robotiq")
        print("socket interface on port 63352, or the Robotiq URCap/daemon is not running.")


if __name__ == "__main__":
    main()
