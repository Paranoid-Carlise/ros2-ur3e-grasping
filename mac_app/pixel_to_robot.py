import cv2
import numpy as np

from calibration_apple import CALIBRATION_POINTS as APPLE_CALIBRATION_POINTS
from calibration_points import CALIBRATION_POINTS as STANDARD_CALIBRATION_POINTS


RANSAC_THRESHOLD_METERS = 0.005  # 5 mm robot-space reprojection error

_POINTS_BY_OBJECT = {
    "apple": APPLE_CALIBRATION_POINTS,
    "pen": STANDARD_CALIBRATION_POINTS,
    "bottle": STANDARD_CALIBRATION_POINTS,
    "standard": STANDARD_CALIBRATION_POINTS,
}
_CALIBRATION_CACHE = {}


def _calibration_name(object_name):
    name = "standard" if object_name is None else str(object_name).strip().lower()
    if name not in _POINTS_BY_OBJECT:
        raise ValueError(f"No calibration is configured for object {object_name!r}")
    return name


def _build_calibration(name):
    points = _POINTS_BY_OBJECT[name]
    pixel_points = np.array([[p[0], p[1]] for p in points], dtype=np.float32)
    robot_points = np.array([[p[2], p[3]] for p in points], dtype=np.float32)

    if name == "apple":
        # Apple detections have object-specific centre shifts. Fit every
        # measured correspondence so RANSAC cannot select a minimal four-point
        # subset that reverses or severely warps the image axes.
        homography, _ = cv2.findHomography(
            pixel_points, robot_points, method=0)
        inlier_mask = np.ones(len(points), dtype=bool)
        method_name = "all-points"
    else:
        homography_ransac, status = cv2.findHomography(
            pixel_points,
            robot_points,
            method=cv2.RANSAC,
            ransacReprojThreshold=RANSAC_THRESHOLD_METERS,
            maxIters=5000,
            confidence=0.995,
        )
        if homography_ransac is None or status is None:
            raise RuntimeError(f"RANSAC could not estimate the {name} homography")
        inlier_mask = status.ravel().astype(bool)
        homography, _ = cv2.findHomography(
            pixel_points[inlier_mask], robot_points[inlier_mask], method=0)
        method_name = "RANSAC"
    if homography is None:
        raise RuntimeError(f"Could not estimate the {name} homography")
    return {
        "points": points,
        "pixel_points": pixel_points,
        "robot_points": robot_points,
        "inlier_mask": inlier_mask,
        "homography": homography,
        "method": method_name,
    }


def get_calibration(object_name=None):
    name = _calibration_name(object_name)
    cache_name = "apple" if name == "apple" else "standard"
    if cache_name not in _CALIBRATION_CACHE:
        _CALIBRATION_CACHE[cache_name] = _build_calibration(cache_name)
    return _CALIBRATION_CACHE[cache_name]


def calibration_errors_mm(object_name=None):
    calibration = get_calibration(object_name)
    predicted = cv2.perspectiveTransform(
        calibration["pixel_points"].reshape(-1, 1, 2),
        calibration["homography"],
    ).reshape(-1, 2)
    return np.linalg.norm(predicted - calibration["robot_points"], axis=1) * 1000.0


def calibration_inlier_mask(object_name=None):
    return get_calibration(object_name)["inlier_mask"].copy()


def pixel_to_robot(pixel_x, pixel_y, object_name=None):
    if not np.isfinite(pixel_x) or not np.isfinite(pixel_y):
        raise ValueError("Pixel coordinates must be finite")
    calibration = get_calibration(object_name)
    pixel = np.array([[[pixel_x, pixel_y]]], dtype=np.float32)
    robot = cv2.perspectiveTransform(pixel, calibration["homography"])
    return float(robot[0][0][0]), float(robot[0][0][1])


if __name__ == "__main__":
    for object_name in ("pen", "apple"):
        calibration = get_calibration(object_name)
        errors = calibration_errors_mm(object_name)
        mask = calibration["inlier_mask"]
        print(
            f"{object_name}: {calibration['method']} points "
            f"{int(mask.sum())}/{len(mask)}, "
            f"mean={errors[mask].mean():.2f} mm, max={errors[mask].max():.2f} mm"
        )
