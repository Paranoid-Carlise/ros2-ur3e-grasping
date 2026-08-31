"""Fail-closed Mac supervisor for vision-to-ROS grasp requests."""

import argparse
from enum import Enum, auto
import math
from pathlib import Path
import sys

from ros_grasp_client import check_health, send_grasp_request


DEFAULT_PROJECT = Path('/Users/carl/Vscode/Robotic_arms')
DEFAULT_MODEL = DEFAULT_PROJECT / 'database/runs/apple_pen_bottle/weights/best.pt'
VALID_OBJECTS = {'pen', 'apple', 'bottle'}
APPLE_PIXEL_OFFSET_X = 20
APPLE_PIXEL_OFFSET_Y = 0
BOTTLE_PIXEL_OFFSET_X = 15
BOTTLE_PIXEL_OFFSET_Y = 15


class State(Enum):
    CREATED = auto()
    CONFIG_VALIDATED = auto()
    HEALTHY = auto()
    TARGET_SELECTED = auto()
    DETECTION_CONFIRMED = auto()
    PLAN_VALIDATED = auto()
    SUBMISSION_CONFIRMED = auto()
    SUBMITTED = auto()
    ITEM_COMPLETED = auto()
    COMPLETED = auto()
    FAILED = auto()


ALLOWED_TRANSITIONS = {
    State.CREATED: {State.CONFIG_VALIDATED, State.FAILED},
    State.CONFIG_VALIDATED: {State.HEALTHY, State.FAILED},
    State.HEALTHY: {State.TARGET_SELECTED, State.FAILED},
    State.TARGET_SELECTED: {State.DETECTION_CONFIRMED, State.FAILED},
    State.DETECTION_CONFIRMED: {State.PLAN_VALIDATED, State.FAILED},
    State.PLAN_VALIDATED: {State.SUBMISSION_CONFIRMED, State.FAILED},
    State.SUBMISSION_CONFIRMED: {State.SUBMITTED, State.FAILED},
    State.SUBMITTED: {State.ITEM_COMPLETED, State.COMPLETED, State.FAILED},
    State.ITEM_COMPLETED: {State.TARGET_SELECTED, State.FAILED},
    State.COMPLETED: set(),
    State.FAILED: set(),
}


class Supervisor:
    def __init__(self, args):
        self.args = args
        self.state = State.CREATED

    def transition(self, new_state, reason):
        if new_state not in ALLOWED_TRANSITIONS[self.state]:
            raise RuntimeError(f'illegal transition {self.state.name} -> {new_state.name}')
        print(f'STATE {self.state.name} -> {new_state.name}: {reason}')
        self.state = new_state

    def fail(self, exc):
        if self.state not in {State.COMPLETED, State.FAILED}:
            self.transition(State.FAILED, f'{type(exc).__name__}: {exc}')

    def run_object(self, object_name, detect_target, pixel_to_robot, is_last):
        if object_name not in VALID_OBJECTS:
            raise ValueError('unsupported target object')
        self.transition(State.TARGET_SELECTED, object_name)

        # auto_confirm is deliberately always false. The operator must press c.
        detection = detect_target(object_name, auto_confirm=False)
        if detection.get('label') != object_name:
            raise RuntimeError('confirmed detection label does not match requested object')
        orientation = detection.get('orientation')
        if orientation == 'ambiguous':
            raise RuntimeError('object orientation is ambiguous')
        if object_name != 'apple' and orientation not in {'horizontal', 'vertical'}:
            raise RuntimeError('object orientation is invalid')
        if object_name == 'apple':
            orientation = 'not_required'
        confidence = detection.get('confidence')
        if not isinstance(confidence, (int, float)) or not math.isfinite(confidence):
            raise RuntimeError('detection confidence is invalid')
        self.transition(State.DETECTION_CONFIRMED, 'operator pressed c on highlighted target')

        raw_x, raw_y = detection['center']
        offset_x = 0
        offset_y = 0
        if object_name == 'apple':
            offset_x = self.args.apple_offset_x
            offset_y = self.args.apple_offset_y
        elif object_name == 'bottle':
            offset_x = self.args.bottle_offset_x
            offset_y = self.args.bottle_offset_y
        pixel_x = int(raw_x + offset_x)
        pixel_y = int(raw_y + offset_y)
        robot_x, robot_y = pixel_to_robot.pixel_to_robot(
            pixel_x, pixel_y, object_name)
        if not all(math.isfinite(v) for v in (robot_x, robot_y)):
            raise RuntimeError('pixel-to-robot conversion returned non-finite coordinates')
        self.transition(
            State.PLAN_VALIDATED,
            f'{object_name} pixel=({pixel_x},{pixel_y}) '
            f'robot=({robot_x:.6f},{robot_y:.6f})')

        mode = 'live' if self.args.live else 'dry-run'
        self.transition(
            State.SUBMISSION_CONFIRMED,
            f'visual c confirmation authorizes {mode} submission')
        self.transition(
            State.SUBMITTED,
            f'one {object_name} grasp request sent; automatic retries are disabled')
        response = send_grasp_request(
            self.args.ubuntu_ip, object_name, orientation, robot_x, robot_y,
            pixel_x, pixel_y, confidence, self.args.port, self.args.action_timeout)
        if is_last:
            self.transition(State.COMPLETED, response['message'])
        else:
            self.transition(State.ITEM_COMPLETED, f'{object_name}: {response["message"]}')

    def run(self):
        project = self.args.project.resolve()
        model_path = self.args.model.resolve()
        required = [
            project / 'select_target_object.py', project / 'auto_pick_and_place.py',
            project / 'pixel_to_robot.py', project / 'calibration_points.py', model_path,
        ]
        missing = [str(path) for path in required if not path.is_file()]
        if missing:
            raise FileNotFoundError(f'missing required files: {missing}')
        sys.path.insert(0, str(project))
        self.transition(State.CONFIG_VALIDATED, f'model={model_path}')

        expected_dry_run = not self.args.live
        check_health(
            self.args.ubuntu_ip, self.args.port,
            expected_dry_run=expected_dry_run)
        mode = 'live' if self.args.live else 'dry-run'
        self.transition(State.HEALTHY, f'Ubuntu bridge and ROS Action report {mode} ready')

        from auto_pick_and_place import ask_for_target_object, detect_target
        import auto_pick_and_place
        import select_target_object
        import pixel_to_robot

        select_target_object.MODEL_PATH = str(model_path)
        auto_pick_and_place.MODEL_PATH = str(model_path)
        if self.args.batch:
            targets = ('pen', 'apple', 'bottle')
            print('Batch order: pen -> apple -> bottle (one c confirmation each)')
        else:
            targets = (self.args.object or ask_for_target_object(),)
        for index, object_name in enumerate(targets):
            self.run_object(
                object_name, detect_target, pixel_to_robot,
                is_last=index == len(targets) - 1)


def parse_args():
    parser = argparse.ArgumentParser(description='Fail-closed grasp supervisor')
    target_group = parser.add_mutually_exclusive_group()
    target_group.add_argument('--object', choices=sorted(VALID_OBJECTS))
    target_group.add_argument(
        '--batch', action='store_true',
        help='process pen, apple, then bottle with one c confirmation each')
    parser.add_argument('--project', type=Path, default=DEFAULT_PROJECT)
    parser.add_argument('--model', type=Path, default=DEFAULT_MODEL)
    parser.add_argument('--ubuntu-ip', default='192.168.64.4')
    parser.add_argument('--port', type=int, default=5005)
    parser.add_argument('--action-timeout', type=float, default=130.0)
    parser.add_argument('--apple-offset-x', type=int, default=APPLE_PIXEL_OFFSET_X)
    parser.add_argument('--apple-offset-y', type=int, default=APPLE_PIXEL_OFFSET_Y)
    parser.add_argument('--bottle-offset-x', type=int, default=BOTTLE_PIXEL_OFFSET_X)
    parser.add_argument('--bottle-offset-y', type=int, default=BOTTLE_PIXEL_OFFSET_Y)
    parser.add_argument(
        '--live', action='store_true',
        help='allow submission only when Ubuntu explicitly reports dry_run=false')
    return parser.parse_args()


def main():
    supervisor = Supervisor(parse_args())
    try:
        supervisor.run()
    except (Exception, KeyboardInterrupt) as exc:
        supervisor.fail(exc)
        print('WORKFLOW STOPPED. No automatic retry will occur.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
