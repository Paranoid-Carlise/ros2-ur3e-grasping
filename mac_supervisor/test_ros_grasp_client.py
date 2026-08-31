import json
import socket
import threading

import pytest

import ros_grasp_client as client


def serve_once(response_bytes):
    server = socket.socket()
    server.bind(('127.0.0.1', 0))
    server.listen(1)
    port = server.getsockname()[1]

    def worker():
        try:
            connection, _ = server.accept()
            with connection:
                request = bytearray()
                while b'\n' not in request:
                    request.extend(connection.recv(4096))
                connection.sendall(response_bytes)
        finally:
            server.close()

    thread = threading.Thread(target=worker)
    thread.start()
    return port, thread


def health_response(**changes):
    response = {
        'protocol_version': 1, 'response_type': 'health',
        'healthy': True, 'dry_run': True, 'message': 'ready'}
    response.update(changes)
    return (json.dumps(response) + '\n').encode()


def test_health_accepts_strict_dry_run_response():
    port, thread = serve_once(health_response())
    try:
        assert client.check_health('127.0.0.1', port)['healthy'] is True
    finally:
        thread.join()


@pytest.mark.parametrize('response', [
    b'not json\n',
    health_response(dry_run=False),
    health_response(healthy=False),
    health_response(extra='unknown'),
    health_response(protocol_version=2),
])
def test_health_fails_closed(response):
    port, thread = serve_once(response)
    try:
        with pytest.raises(client.BridgeProtocolError):
            client.check_health('127.0.0.1', port)
    finally:
        thread.join()
