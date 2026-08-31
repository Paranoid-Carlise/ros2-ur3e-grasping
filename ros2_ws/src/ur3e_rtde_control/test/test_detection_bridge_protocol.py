import json
import socket

import pytest

pytest.importorskip('rclpy')

from ur3e_rtde_control.detection_bridge import DetectionBridge, PROTOCOL_VERSION


def test_validate_accepts_complete_grasp_request():
    request = {
        'type': 'grasp', 'protocol_version': PROTOCOL_VERSION,
        'object_name': 'pen', 'object_orientation': 'horizontal',
        'target_x': 0.28, 'target_y': 0.02,
        'pixel_x': 900, 'pixel_y': 700, 'confidence': 0.91,
    }
    assert DetectionBridge._validate(request) == ('pen', 'horizontal', 0.28, 0.02)


@pytest.mark.parametrize('change', [
    {'unexpected': True},
    {'protocol_version': 999},
    {'object_orientation': 'ambiguous'},
    {'confidence': 1.1},
    {'pixel_x': 900.5},
])
def test_validate_rejects_invalid_request(change):
    request = {
        'type': 'grasp', 'protocol_version': PROTOCOL_VERSION,
        'object_name': 'pen', 'object_orientation': 'horizontal',
        'target_x': 0.28, 'target_y': 0.02,
        'pixel_x': 900, 'pixel_y': 700, 'confidence': 0.91,
    }
    request.update(change)
    with pytest.raises((KeyError, TypeError, ValueError)):
        DetectionBridge._validate(request)


def test_read_message_requires_newline():
    reader, writer = socket.socketpair()
    try:
        writer.sendall(json.dumps({'type': 'health'}).encode())
        writer.shutdown(socket.SHUT_WR)
        with pytest.raises(ValueError, match='newline'):
            DetectionBridge._read_message(reader)
    finally:
        reader.close()
        writer.close()
