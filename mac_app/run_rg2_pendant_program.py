import socket
import time


ROBOT_IP = "192.168.64.10"
DASHBOARD_PORT = 29999

# Create these on the teach pendant using real OnRobot RG2 program nodes.
# Save them in the robot's default Programs folder with these names, or edit
# the names below to match your saved files.
CLOSE_PROGRAMS = {
    "pen": "rg2_close_pen.urp",
    "apple": "rg2_close_apple.urp",
    "bottle": "rg2_close_bottle.urp",
}
OPEN_PROGRAM = "rg2_open.urp"

POLL_SECONDS = 0.5
TIMEOUT_SECONDS = 20
HOLD_SECONDS = 10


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


def program_state():
    return dashboard_cmd("programState")


def stop_robot():
    print("stop =>", dashboard_cmd("stop"))


def print_dashboard_diagnostics():
    print("Dashboard diagnostics:")
    for command in (
        "robotmode",
        "safetystatus",
        "programState",
        "is in remote control",
        "get operational mode",
    ):
        try:
            print(f"{command} =>", dashboard_cmd(command))
        except OSError as exc:
            print(f"{command} => ERROR: {exc}")


def wait_until_stopped():
    started_at = time.time()
    while time.time() - started_at < TIMEOUT_SECONDS:
        state = program_state()
        print("programState =>", state)
        if "STOPPED" in state:
            return
        time.sleep(POLL_SECONDS)
    raise TimeoutError("Program did not stop before timeout.")


def run_program(program_name):
    print("Loading:", program_name)
    load_reply = dashboard_cmd(f"load {program_name}")
    print("load =>", load_reply)
    if "loading program" not in load_reply.lower():
        raise RuntimeError(f"Could not load {program_name}: {load_reply}")
    play_reply = dashboard_cmd("play")
    print("play =>", play_reply)
    if "starting program" not in play_reply.lower():
        print_dashboard_diagnostics()
        raise RuntimeError(f"Could not start {program_name}: {play_reply}")
    wait_until_stopped()


def main():
    print("OnRobot RG2 pendant-program runner")
    print("Robot:", ROBOT_IP)
    print("Close programs:", CLOSE_PROGRAMS)
    print("Open program:", OPEN_PROGRAM)
    print()
    print("This requires pendant-saved programs containing real OnRobot RG2 nodes.")
    choice = input(
        'Type "pen", "apple", "bottle", "hold <object>", "open", "both <object>", or "stop": '
    ).strip().lower()

    if choice in CLOSE_PROGRAMS:
        run_program(CLOSE_PROGRAMS[choice])
    elif choice.startswith("hold "):
        object_name = choice.split(maxsplit=1)[1]
        if object_name not in CLOSE_PROGRAMS:
            print(f"Unknown object: {object_name}")
            print("Known objects:", ", ".join(CLOSE_PROGRAMS))
            return
        run_program(CLOSE_PROGRAMS[object_name])
        print(f"Holding for {HOLD_SECONDS} seconds before opening.")
        time.sleep(HOLD_SECONDS)
        run_program(OPEN_PROGRAM)
        print("Hold/open test finished.")
    elif choice == "open":
        run_program(OPEN_PROGRAM)
    elif choice.startswith("both "):
        object_name = choice.split(maxsplit=1)[1]
        if object_name not in CLOSE_PROGRAMS:
            print(f"Unknown object: {object_name}")
            print("Known objects:", ", ".join(CLOSE_PROGRAMS))
            return
        run_program(CLOSE_PROGRAMS[object_name])
        run_program(OPEN_PROGRAM)
    elif choice == "stop":
        stop_robot()
    else:
        print("Cancelled. No program loaded.")


if __name__ == "__main__":
    main()
