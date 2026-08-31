"""TCP JSON gateway from the macOS detector to the ROS grasp Action."""

import json
import math
import socket
import threading

import rclpy
from rclpy.action import ActionClient
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node

from ur3e_rtde_interfaces.action import Grasp

PROTOCOL_VERSION = 1
MAX_MESSAGE_BYTES = 65536
VALID_REQUEST_KEYS = {
    'type', 'protocol_version', 'object_name', 'object_orientation',
    'target_x', 'target_y', 'pixel_x', 'pixel_y', 'confidence',
}


class DetectionBridge(Node):
    def __init__(self):
        super().__init__('ur3e_detection_bridge')
        self.declare_parameter('listen_host', '0.0.0.0')
        self.declare_parameter('listen_port', 5005)
        self.declare_parameter('action_timeout', 120.0)
        self.declare_parameter('dry_run', True)
        self._action = ActionClient(self, Grasp, 'grasp')
        self._shutdown = threading.Event()
        self._server = None
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self):
        host = self.get_parameter('listen_host').value
        port = self.get_parameter('listen_port').value
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
                self._server = server
                server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                server.bind((host, port))
                server.listen(1)
                server.settimeout(0.5)
                self.get_logger().info(f'Mac detection bridge listening on {host}:{port}')
                while not self._shutdown.is_set():
                    try:
                        connection, address = server.accept()
                    except socket.timeout:
                        continue
                    with connection:
                        self.get_logger().info(f'Detection connection from {address[0]}')
                        self._handle(connection)
        except OSError as exc:
            if not self._shutdown.is_set():
                self.get_logger().error(f'Detection bridge stopped: {exc}')

    @staticmethod
    def _read_message(connection):
        connection.settimeout(5.0)
        data = bytearray()
        while b'\n' not in data:
            chunk = connection.recv(4096)
            if not chunk:
                break
            data.extend(chunk)
            if len(data) > MAX_MESSAGE_BYTES:
                raise ValueError('message is too large')
        if not data:
            raise ValueError('empty request')
        if b'\n' not in data:
            raise ValueError('request is not newline terminated')
        message = json.loads(bytes(data).split(b'\n', 1)[0].decode('utf-8'))
        if not isinstance(message, dict):
            raise ValueError('request must be a JSON object')
        return message

    @staticmethod
    def _validate(message):
        unknown = set(message) - VALID_REQUEST_KEYS
        if unknown:
            raise ValueError(f'unknown request fields: {sorted(unknown)}')
        if message.get('type') != 'grasp':
            raise ValueError('request type must be grasp')
        if message.get('protocol_version') != PROTOCOL_VERSION:
            raise ValueError('unsupported protocol version')
        object_name = str(message['object_name']).strip().lower()
        if object_name not in {'pen', 'apple', 'bottle'}:
            raise ValueError(f'unsupported object {object_name!r}')
        x = float(message['target_x'])
        y = float(message['target_y'])
        if not math.isfinite(x) or not math.isfinite(y):
            raise ValueError('target coordinates must be finite')
        pixel_x = message['pixel_x']
        pixel_y = message['pixel_y']
        if type(pixel_x) is not int or type(pixel_y) is not int:
            raise ValueError('pixel coordinates must be integers')
        confidence = float(message['confidence'])
        if not math.isfinite(confidence) or not 0.0 <= confidence <= 1.0:
            raise ValueError('confidence must be finite and in [0, 1]')
        orientation = str(message.get('object_orientation', '')).strip().lower()
        if object_name == 'apple':
            orientation = 'not_required'
        elif orientation not in {'horizontal', 'vertical'}:
            raise ValueError(
                f'{object_name} orientation must be horizontal or vertical')
        return object_name, orientation, x, y

    @staticmethod
    def _send(connection, response):
        response = {'protocol_version': PROTOCOL_VERSION, **response}
        connection.sendall((json.dumps(response) + '\n').encode('utf-8'))

    def _health_response(self):
        available = self._action.wait_for_server(timeout_sec=1.0)
        return {
            'response_type': 'health',
            'healthy': bool(available),
            'dry_run': bool(self.get_parameter('dry_run').value),
            'message': 'ready' if available else 'ROS grasp Action server is unavailable',
        }

    def _handle(self, connection):
        completed = threading.Event()
        response = {}
        goal_handle = [None]
        try:
            message = self._read_message(connection)
            if message == {'type': 'health', 'protocol_version': PROTOCOL_VERSION}:
                self._send(connection, self._health_response())
                return
            object_name, orientation, x, y = self._validate(message)
            self.get_logger().info(
                f'Mac target: object={object_name}, orientation={orientation}, '
                f'robot_xy=({x:.6f}, {y:.6f}), '
                f'pixel=({message.get("pixel_x")}, {message.get("pixel_y")}), '
                f'confidence={message.get("confidence")}')
            if not self._action.wait_for_server(timeout_sec=5.0):
                raise TimeoutError('ROS grasp Action server is unavailable')
            goal = Grasp.Goal()
            goal.object_name = object_name
            goal.object_orientation = orientation
            goal.target_x = x
            goal.target_y = y

            def result_done(future):
                wrapped = future.result()
                response.update({
                    'response_type': 'grasp',
                    'accepted': True,
                    'success': bool(wrapped.result.success),
                    'message': wrapped.result.message,
                    'status': int(wrapped.status),
                })
                completed.set()

            def goal_done(future):
                handle = future.result()
                goal_handle[0] = handle
                if not handle.accepted:
                    response.update({'response_type': 'grasp',
                                     'accepted': False, 'success': False,
                                     'message': 'grasp goal rejected'})
                    completed.set()
                    return
                handle.get_result_async().add_done_callback(result_done)

            def feedback(message):
                value = message.feedback
                self.get_logger().info(
                    f'Grasp feedback: {value.stage} {value.progress:.0%}')

            self._action.send_goal_async(goal, feedback_callback=feedback).add_done_callback(goal_done)
            timeout = self.get_parameter('action_timeout').value
            if not completed.wait(timeout):
                if goal_handle[0] is not None:
                    goal_handle[0].cancel_goal_async()
                raise TimeoutError(f'grasp did not finish within {timeout:.1f} seconds')
            self._send(connection, response)
        except Exception as exc:
            self.get_logger().error(f'Detection request failed: {exc}')
            try:
                self._send(connection, {
                    'response_type': 'error', 'accepted': False,
                    'success': False, 'message': str(exc)})
            except OSError:
                pass

    def destroy_node(self):
        self._shutdown.set()
        if self._server is not None:
            try:
                self._server.close()
            except OSError:
                pass
        self._thread.join(timeout=2.0)
        self._action.destroy()
        return super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = DetectionBridge()
    executor = MultiThreadedExecutor(num_threads=2)
    executor.add_node(node)
    try:
        executor.spin()
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
