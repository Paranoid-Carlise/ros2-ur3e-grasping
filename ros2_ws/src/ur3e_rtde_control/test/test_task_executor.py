from ur3e_rtde_control.safety import WorkspaceLimits
from ur3e_rtde_control.task_executor import PickAndPlaceExecutor


class FakeRobot:
    def __init__(self):
        self.calls = []

    def stop_requested(self):
        return False

    def request_stop(self):
        self.calls.append(('stop',))

    def run_gripper_program(self, name, seconds):
        self.calls.append(('gripper', name))

    def move_linear(self, pose, speed, acceleration, label):
        self.calls.append(('move', label))


def test_preserved_sequence():
    robot = FakeRobot()
    config = {
        'vertical_object_orientation': [3.141, -0.126276, 0.090007],
        'horizontal_object_orientation': [2.199, -2.301, 0.062],
        'apple_orientation': [3.141, -0.126276, 0.090007],
        'fixed_place_pose': [0.275017, 0.156018, 0.016837],
        'approach_z': 0.021837,
        'grasp_z': 0.006837,
        'lift_z': 0.111837,
        'motion_speed': 0.01,
        'descend_speed': 0.005,
        'motion_acceleration': 0.03,
        'gripper_response_seconds': 5.0,
        'open_program': 'rg2_open.urp',
        'close_programs': {'pen': 'rg2_close_pen.urp'},
    }
    limits = WorkspaceLimits(0.15, 0.50, -0.15, 0.30, -0.02, 0.25)
    executor = PickAndPlaceExecutor(robot, config, limits)
    stages = []
    executor.execute('pen', 'vertical', 0.275017, 0.056018,
                     lambda stage, _: stages.append(stage), lambda: False)
    assert robot.calls == [
        ('gripper', 'rg2_open.urp'), ('move', 'approach'),
        ('move', 'descend'), ('gripper', 'rg2_close_pen.urp'),
        ('move', 'lift'), ('move', 'transfer'), ('move', 'place descend'),
        ('gripper', 'rg2_open.urp'), ('move', 'lift after release')]
    assert stages == [
        'approach', 'descend', 'grasp', 'lift', 'transfer',
        'release', 'return', 'return']


def test_horizontal_object_uses_calibrated_orientation():
    robot = FakeRobot()
    config = {
        'vertical_object_orientation': [3.141, -0.126276, 0.090007],
        'horizontal_object_orientation': [2.199, -2.301, 0.062],
        'apple_orientation': [3.141, -0.126276, 0.090007],
        'fixed_place_pose': [0.275017, 0.156018, 0.016837],
        'approach_z': 0.021837,
        'grasp_z': 0.006837,
        'lift_z': 0.111837,
        'motion_speed': 0.01,
        'descend_speed': 0.005,
        'motion_acceleration': 0.03,
        'gripper_response_seconds': 5.0,
        'open_program': 'rg2_open.urp',
        'close_programs': {'pen': 'rg2_close_pen.urp'},
    }
    limits = WorkspaceLimits(0.15, 0.50, -0.15, 0.30, -0.02, 0.25)
    plan = PickAndPlaceExecutor(robot, config, limits).plan(
        0.275017, 0.056018, 'pen', 'horizontal')
    assert plan['approach'][3:] == [2.199, -2.301, 0.062]
