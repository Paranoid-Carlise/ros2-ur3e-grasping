"""Low-level UR RTDE and Dashboard wrapper."""

import socket
import threading
import time


class RtdeRobot:
    def __init__(self, robot_ip, timeout, dry_run, logger):
        self.robot_ip = robot_ip
        self.timeout = timeout
        self.dry_run = dry_run
        self.logger = logger
        self.control = None
        self.receive = None
        self._stop = threading.Event()

    def connect(self):
        if self.dry_run:
            self.logger.info('Dry-run: RTDE connection skipped')
            return
        import rtde_control
        import rtde_receive
        self.control = rtde_control.RTDEControlInterface(self.robot_ip)
        self.receive = rtde_receive.RTDEReceiveInterface(self.robot_ip)
        if not self.receive.isConnected():
            raise ConnectionError('RTDE receive interface did not connect')

    def clear_stop(self):
        self._stop.clear()

    def stop_requested(self):
        return self._stop.is_set()

    def request_stop(self):
        self._stop.set()
        if self.dry_run:
            self.logger.warning('Dry-run: stop requested')
            return
        if self.control is not None:
            try:
                self.control.stopL(0.5)
            except Exception as exc:
                self.logger.error(f'RTDE stopL failed: {exc}')
        try:
            self.dashboard_command('stop')
        except OSError as exc:
            self.logger.error(f'Dashboard stop failed: {exc}')

    def current_tcp_pose(self):
        if self.dry_run:
            return None
        if self.receive is None or not self.receive.isConnected():
            raise ConnectionError('RTDE receive interface is not connected')
        pose = list(self.receive.getActualTCPPose())
        if len(pose) != 6:
            raise RuntimeError('RTDE returned an invalid TCP pose')
        return pose

    def move_linear(self, pose, speed, acceleration, label):
        if self._stop.is_set():
            raise InterruptedError('stop requested')
        if self.dry_run:
            self.logger.info(f'Dry-run: {label}: moveL({pose}, {speed=}, {acceleration=})')
            return
        started = time.monotonic()
        ok = self.control.moveL(pose, speed, acceleration)
        if not ok:
            raise RuntimeError(f'{label}: RTDE moveL returned false')
        if time.monotonic() - started > self.timeout:
            raise TimeoutError(f'{label}: motion exceeded timeout')

    def dashboard_command(self, command):
        with socket.create_connection((self.robot_ip, 29999), self.timeout) as sock:
            sock.settimeout(self.timeout)
            sock.recv(1024)
            sock.sendall((command + '\n').encode())
            time.sleep(0.2)
            return sock.recv(4096).decode(errors='ignore').strip()

    def run_gripper_program(self, program_name, response_seconds):
        if self._stop.is_set():
            raise InterruptedError('stop requested')
        if self.dry_run:
            self.logger.info(f'Dry-run: load/play gripper program {program_name}')
            return
        # A UR controller runs one program at a time. Temporarily stop the
        # ur_rtde control script before Dashboard loads the RG2 pendant program.
        if self.control is None:
            raise RuntimeError('RTDE control interface is not connected')
        self.control.stopScript()
        self.control.disconnect()
        self.control = None
        reply = self.dashboard_command(f'load {program_name}')
        if 'loading program' not in reply.lower():
            raise RuntimeError(f'Could not load {program_name}: {reply}')
        reply = self.dashboard_command('play')
        if 'starting program' not in reply.lower():
            raise RuntimeError(f'Could not play {program_name}: {reply}')
        deadline = time.monotonic() + min(response_seconds, self.timeout)
        while time.monotonic() < deadline:
            if self._stop.wait(0.1):
                raise InterruptedError('stop requested')
        state = self.dashboard_command('programState')
        if 'PLAYING' in state:
            self.dashboard_command('stop')
            deadline = time.monotonic() + self.timeout
            while time.monotonic() < deadline:
                state = self.dashboard_command('programState')
                if 'STOPPED' in state:
                    break
                if self._stop.wait(0.1):
                    raise InterruptedError('stop requested')
            else:
                raise TimeoutError(f'{program_name} did not stop before timeout')
        # Dashboard and RTDE each own the robot's single program slot. Create
        # a new RTDE session after the pendant program releases that slot;
        # reusing the stopped session can make the next moveL return false.
        import rtde_control
        self.control = rtde_control.RTDEControlInterface(self.robot_ip)

    def disconnect(self):
        if self.control is not None:
            try:
                self.control.stopScript()
                self.control.disconnect()
            except Exception as exc:
                self.logger.warning(f'RTDE control disconnect warning: {exc}')
            self.control = None
        if self.receive is not None:
            try:
                self.receive.disconnect()
            except Exception as exc:
                self.logger.warning(f'RTDE receive disconnect warning: {exc}')
            self.receive = None
