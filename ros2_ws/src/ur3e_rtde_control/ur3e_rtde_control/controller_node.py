"""ROS 2 action server for serialized UR3e grasp operations."""

import threading

import rclpy
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from std_srvs.srv import Trigger

from ur3e_rtde_interfaces.action import Grasp

from .rtde_wrapper import RtdeRobot
from .safety import WorkspaceLimits, validate_motion_settings
from .task_executor import PickAndPlaceExecutor


class ControllerNode(Node):
    def __init__(self):
        super().__init__('ur3e_rtde_controller')
        defaults = {
            'robot_ip': '192.168.64.10',
            'motion_speed': 0.10,
            'descend_speed': 0.015,
            'motion_acceleration': 0.08,
            'approach_z': 0.066805,
            'grasp_z': 0.008837,
            'lift_z': 0.111837,
            'place_pose_pen': [0.179187, 0.113113, 0.016837],
            'place_pose_apple': [0.275017, 0.156018, 0.016837],
            'place_pose_bottle': [0.412032, 0.142542, 0.016837],
            'vertical_object_orientation': [3.141, -0.126276, 0.090007],
            'horizontal_object_orientation': [2.199, -2.301, 0.062],
            'apple_orientation': [3.141, -0.126276, 0.090007],
            'timeout': 60.0,
            'gripper_response_seconds': 5.0,
            'dry_run': True,
            'open_program': 'rg2_open.urp',
            'close_program_pen': 'rg2_close_pen.urp',
            'close_program_apple': 'rg2_close_apple.urp',
            'close_program_bottle': 'rg2_close_bottle.urp',
            'workspace_x': [0.15, 0.50],
            'workspace_y': [-0.15, 0.30],
            'workspace_z': [-0.02, 0.25],
        }
        for name, value in defaults.items():
            self.declare_parameter(name, value)
        self._busy = threading.Lock()
        self._robot = None
        self._executor = None
        self._configure()
        group = ReentrantCallbackGroup()
        self._server = ActionServer(
            self, Grasp, 'grasp', execute_callback=self._execute,
            goal_callback=self._goal, cancel_callback=self._cancel,
            callback_group=group)
        self._stop_service = self.create_service(Trigger, 'stop', self._stop_callback)
        self.get_logger().info(
            f'Grasp action ready (dry_run={self._config["dry_run"]}); no motion is run at startup')

    def _p(self, name):
        return self.get_parameter(name).value

    def _configure(self):
        self._config = {
            'motion_speed': self._p('motion_speed'),
            'descend_speed': self._p('descend_speed'),
            'motion_acceleration': self._p('motion_acceleration'),
            'approach_z': self._p('approach_z'),
            'grasp_z': self._p('grasp_z'),
            'lift_z': self._p('lift_z'),
            'place_poses': {
                name: list(self._p(f'place_pose_{name}'))
                for name in ('pen', 'apple', 'bottle')},
            'vertical_object_orientation': list(self._p('vertical_object_orientation')),
            'horizontal_object_orientation': list(self._p('horizontal_object_orientation')),
            'apple_orientation': list(self._p('apple_orientation')),
            'gripper_response_seconds': self._p('gripper_response_seconds'),
            'dry_run': self._p('dry_run'),
            'open_program': self._p('open_program'),
            'close_programs': {
                name: self._p(f'close_program_{name}')
                for name in ('pen', 'apple', 'bottle')},
        }
        validate_motion_settings(
            self._config['motion_speed'], self._config['motion_acceleration'], self._p('timeout'))
        validate_motion_settings(
            self._config['descend_speed'], self._config['motion_acceleration'], self._p('timeout'))
        limits = WorkspaceLimits(
            *self._p('workspace_x'), *self._p('workspace_y'), *self._p('workspace_z'))
        self._robot = RtdeRobot(
            self._p('robot_ip'), self._p('timeout'), self._config['dry_run'], self.get_logger())
        self._robot.connect()
        self._executor = PickAndPlaceExecutor(self._robot, self._config, limits)

    def _goal(self, request):
        if request.object_name not in self._config['close_programs']:
            self.get_logger().warning(f'Rejecting unsupported object: {request.object_name}')
            return GoalResponse.REJECT
        try:
            self._executor.plan(
                request.target_x, request.target_y,
                request.object_name, request.object_orientation)
        except ValueError as exc:
            self.get_logger().warning(f'Rejecting unsafe goal: {exc}')
            return GoalResponse.REJECT
        # Reserve here, not in execute(), so concurrent goals cannot both be accepted.
        if not self._busy.acquire(blocking=False):
            self.get_logger().warning('Rejecting grasp: another command is active')
            return GoalResponse.REJECT
        return GoalResponse.ACCEPT

    def _cancel(self, _goal_handle):
        self.get_logger().warning('Cancel accepted; stopping active motion')
        if self._robot is not None:
            self._robot.request_stop()
        return CancelResponse.ACCEPT

    def _stop_callback(self, _request, response):
        self.get_logger().warning('Explicit stop service called')
        self._robot.request_stop()
        response.success = True
        response.message = 'stop requested'
        return response

    def _execute(self, goal_handle):
        result = Grasp.Result()
        self._robot.clear_stop()
        try:
            def feedback(stage, progress):
                msg = Grasp.Feedback()
                msg.stage = stage
                msg.progress = progress
                goal_handle.publish_feedback(msg)
                self.get_logger().info(f'{stage}: {progress:.0%}')

            self._executor.execute(
                goal_handle.request.object_name,
                goal_handle.request.object_orientation,
                goal_handle.request.target_x,
                goal_handle.request.target_y,
                feedback,
                lambda: goal_handle.is_cancel_requested)
            goal_handle.succeed()
            result.success = True
            result.message = 'dry-run plan completed' if self._config['dry_run'] else 'grasp completed'
        except InterruptedError as exc:
            goal_handle.canceled()
            result.message = str(exc)
        except Exception as exc:
            self.get_logger().error(f'Grasp failed: {exc}')
            self._robot.request_stop()
            goal_handle.abort()
            result.message = str(exc)
        finally:
            self._busy.release()
        return result

    def destroy_node(self):
        if self._robot is not None:
            self._robot.request_stop()
            self._robot.disconnect()
        if hasattr(self, '_server'):
            self._server.destroy()
        return super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = ControllerNode()
        executor = MultiThreadedExecutor(num_threads=2)
        executor.add_node(node)
        executor.spin()
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
