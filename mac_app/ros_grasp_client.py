"""Strict newline-delimited JSON client for the Ubuntu ROS grasp bridge."""

import json
import math
import socket


PROTOCOL_VERSION = 1
MAX_RESPONSE_BYTES = 65536
HEALTH_RESPONSE_KEYS = {
    'protocol_version', 'response_type', 'healthy', 'dry_run', 'message'}
GRASP_RESPONSE_KEYS = {
    'protocol_version', 'response_type', 'accepted', 'success', 'message', 'status'}
REJECTED_RESPONSE_KEYS = {
    'protocol_version', 'response_type', 'accepted', 'success', 'message'}


class BridgeProtocolError(RuntimeError):
    """The peer returned data that does not match the fixed protocol."""


def _exchange(host, port, request, connect_timeout=5.0, response_timeout=130.0):
    payload = (json.dumps(request, allow_nan=False, separators=(',', ':')) + '\n').encode()
    with socket.create_connection((host, port), timeout=connect_timeout) as connection:
        connection.settimeout(response_timeout)
        connection.sendall(payload)
        data = bytearray()
        while b'\n' not in data:
            chunk = connection.recv(4096)
            if not chunk:
                raise BridgeProtocolError('bridge disconnected before a complete response')
            data.extend(chunk)
            if len(data) > MAX_RESPONSE_BYTES:
                raise BridgeProtocolError('bridge response is too large')
    line, remainder = bytes(data).split(b'\n', 1)
    if remainder:
        raise BridgeProtocolError('bridge returned unexpected data after the response')
    try:
        response = json.loads(line.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BridgeProtocolError('bridge returned malformed JSON') from exc
    if not isinstance(response, dict):
        raise BridgeProtocolError('bridge response must be a JSON object')
    return response


def _require_exact_keys(response, expected):
    if set(response) != expected:
        missing = sorted(expected - set(response))
        unknown = sorted(set(response) - expected)
        raise BridgeProtocolError(
            f'bridge response schema mismatch; missing={missing}, unknown={unknown}')
    if response['protocol_version'] != PROTOCOL_VERSION:
        raise BridgeProtocolError('bridge protocol version mismatch')


def check_health(host, port=5005, expected_dry_run=True):
    response = _exchange(
        host, port,
        {'type': 'health', 'protocol_version': PROTOCOL_VERSION},
        response_timeout=5.0)
    _require_exact_keys(response, HEALTH_RESPONSE_KEYS)
    if response['response_type'] != 'health':
        raise BridgeProtocolError('unexpected health response type')
    if type(response['healthy']) is not bool or type(response['dry_run']) is not bool:
        raise BridgeProtocolError('health flags must be booleans')
    if not isinstance(response['message'], str):
        raise BridgeProtocolError('health message must be a string')
    if not response['healthy']:
        raise BridgeProtocolError(f'Ubuntu health check failed: {response["message"]}')
    if response['dry_run'] is not expected_dry_run:
        expected = 'dry-run' if expected_dry_run else 'live'
        actual = 'dry-run' if response['dry_run'] else 'live'
        raise BridgeProtocolError(
            f'Ubuntu controller mode mismatch: expected {expected}, reported {actual}')
    return response


def send_grasp_request(ubuntu_ip, object_name, object_orientation, target_x, target_y,
                       pixel_x=None, pixel_y=None, confidence=None,
                       port=5005, timeout=130.0):
    if object_name not in {'pen', 'apple', 'bottle'}:
        raise ValueError('unsupported object')
    if object_name == 'apple':
        object_orientation = 'not_required'
    elif object_orientation not in {'horizontal', 'vertical'}:
        raise ValueError('orientation must be horizontal or vertical')
    if type(pixel_x) is not int or type(pixel_y) is not int:
        raise ValueError('pixel coordinates must be integers')
    values = (target_x, target_y, confidence)
    if not all(isinstance(value, (int, float)) and math.isfinite(float(value)) for value in values):
        raise ValueError('coordinates and confidence must be finite numbers')
    if not 0.0 <= float(confidence) <= 1.0:
        raise ValueError('confidence must be in [0, 1]')
    request = {
        'type': 'grasp',
        'protocol_version': PROTOCOL_VERSION,
        'object_name': object_name,
        'object_orientation': object_orientation,
        'target_x': float(target_x),
        'target_y': float(target_y),
        'pixel_x': pixel_x,
        'pixel_y': pixel_y,
        'confidence': float(confidence),
    }
    response = _exchange(ubuntu_ip, port, request, response_timeout=timeout)
    if set(response) == REJECTED_RESPONSE_KEYS:
        if response.get('protocol_version') != PROTOCOL_VERSION:
            raise BridgeProtocolError('bridge protocol version mismatch')
        if response.get('response_type') not in {'grasp', 'error'}:
            raise BridgeProtocolError('unexpected rejected response type')
        if response.get('accepted') is not False or response.get('success') is not False:
            raise BridgeProtocolError('invalid rejected response flags')
        if not isinstance(response.get('message'), str):
            raise BridgeProtocolError('rejected response message must be a string')
        raise BridgeProtocolError(f'ROS grasp request rejected: {response["message"]}')
    _require_exact_keys(response, GRASP_RESPONSE_KEYS)
    if response['response_type'] != 'grasp':
        raise BridgeProtocolError('unexpected grasp response type')
    if type(response['accepted']) is not bool or type(response['success']) is not bool:
        raise BridgeProtocolError('grasp result flags must be booleans')
    if not isinstance(response['message'], str) or type(response['status']) is not int:
        raise BridgeProtocolError('invalid grasp result field types')
    if not response['accepted']:
        raise BridgeProtocolError(f'ROS grasp goal was rejected: {response["message"]}')
    if not response['success'] or response['status'] != 4:
        raise BridgeProtocolError(
            f'ROS grasp failed: status={response["status"]}, message={response["message"]}')
    return response
