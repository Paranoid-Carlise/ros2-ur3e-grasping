"""Dependency-free TCP client for sending a Mac detection to Ubuntu ROS 2."""

import json
import socket


def send_grasp_request(ubuntu_ip, object_name, object_orientation, target_x, target_y,
                       pixel_x=None, pixel_y=None, confidence=None,
                       port=5005, timeout=130.0):
    request = {
        'object_name': object_name,
        'object_orientation': object_orientation,
        'target_x': float(target_x),
        'target_y': float(target_y),
        'pixel_x': pixel_x,
        'pixel_y': pixel_y,
        'confidence': confidence,
    }
    with socket.create_connection((ubuntu_ip, port), timeout=5.0) as connection:
        connection.settimeout(timeout)
        connection.sendall((json.dumps(request) + '\n').encode('utf-8'))
        data = bytearray()
        while b'\n' not in data:
            chunk = connection.recv(4096)
            if not chunk:
                break
            data.extend(chunk)
    if not data:
        raise ConnectionError('Ubuntu bridge closed without a response')
    return json.loads(bytes(data).split(b'\n', 1)[0].decode('utf-8'))
