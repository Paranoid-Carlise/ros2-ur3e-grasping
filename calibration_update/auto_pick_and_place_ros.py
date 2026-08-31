"""Mac YOLO selection client for the Ubuntu ROS grasp Action."""

import argparse

from auto_pick_and_place import ask_for_target_object, detect_target
from pixel_to_robot import pixel_to_robot
from ros_grasp_client import send_grasp_request
from select_target_object import VALID_OBJECTS


APPLE_PIXEL_OFFSET_X = 20
APPLE_PIXEL_OFFSET_Y = 0
BOTTLE_PIXEL_OFFSET_X = 15
BOTTLE_PIXEL_OFFSET_Y = 15


def main():
    parser = argparse.ArgumentParser(description='Detect on Mac and request ROS grasp on Ubuntu')
    parser.add_argument('--object', choices=sorted(VALID_OBJECTS))
    parser.add_argument('--ubuntu-ip', default='192.168.64.4')
    parser.add_argument('--port', type=int, default=5005)
    parser.add_argument('--auto-confirm-detection', action='store_true')
    args = parser.parse_args()

    object_name = args.object or ask_for_target_object()
    detection = detect_target(object_name, args.auto_confirm_detection)
    raw_pixel_x, raw_pixel_y = detection['center']
    apple_offset_x = APPLE_PIXEL_OFFSET_X if object_name == 'apple' else 0
    apple_offset_y = APPLE_PIXEL_OFFSET_Y if object_name == 'apple' else 0
    bottle_offset_x = BOTTLE_PIXEL_OFFSET_X if object_name == 'bottle' else 0
    bottle_offset_y = BOTTLE_PIXEL_OFFSET_Y if object_name == 'bottle' else 0
    pixel_x = raw_pixel_x + apple_offset_x + bottle_offset_x
    pixel_y = raw_pixel_y + apple_offset_y + bottle_offset_y
    robot_x, robot_y = pixel_to_robot(pixel_x, pixel_y, object_name)
    orientation = detection['orientation']
    print(f'Selected: {object_name}, confidence={detection["confidence"]:.3f}')
    print(
        f'Orientation: {orientation} '
        f'(aspect ratio={detection["aspect_ratio"]:.2f})')
    print(f'Raw pixel center: ({raw_pixel_x}, {raw_pixel_y})')
    print(f'Apple pixel X offset: {apple_offset_x}')
    print(f'Apple pixel Y offset: {apple_offset_y}')
    print(f'Bottle pixel X offset: {bottle_offset_x}')
    print(f'Bottle pixel Y offset: {bottle_offset_y}')
    print(f'Final pickup pixel: ({pixel_x}, {pixel_y})')
    print(f'Robot XY: ({robot_x:.6f}, {robot_y:.6f})')
    if orientation == 'ambiguous':
        print('Cancelled: object orientation is ambiguous; no ROS goal was sent.')
        return
    confirmation = input(f'Type SEND {object_name.upper()} to submit the ROS grasp: ')
    if confirmation != f'SEND {object_name.upper()}':
        print('Cancelled; nothing was sent.')
        return
    response = send_grasp_request(
        args.ubuntu_ip, object_name, orientation, robot_x, robot_y,
        pixel_x, pixel_y, detection['confidence'], args.port)
    print('Ubuntu response:', response)


if __name__ == '__main__':
    main()
