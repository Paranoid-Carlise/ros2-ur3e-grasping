from calibration_points import CALIBRATION_POINTS
from pixel_to_robot import pixel_to_robot

print("Calibration accuracy check:\n")

for point in CALIBRATION_POINTS:
    pixel_x, pixel_y, real_robot_x, real_robot_y = point

    predicted_x, predicted_y = pixel_to_robot(pixel_x, pixel_y)

    error_x = predicted_x - real_robot_x
    error_y = predicted_y - real_robot_y

    error_mm_x = error_x * 1000
    error_mm_y = error_y * 1000

    print(f"Pixel: ({pixel_x}, {pixel_y})")
    print(f"Real robot:      x={real_robot_x:.6f}, y={real_robot_y:.6f}")
    print(f"Predicted robot: x={predicted_x:.6f}, y={predicted_y:.6f}")
    print(f"Error: x={error_mm_x:.1f} mm, y={error_mm_y:.1f} mm")
    print()