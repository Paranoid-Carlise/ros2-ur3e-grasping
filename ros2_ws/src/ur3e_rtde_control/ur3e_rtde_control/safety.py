"""Validation helpers that do not communicate with the robot."""

from dataclasses import dataclass
from math import isfinite
from typing import Sequence


class SafetyError(ValueError):
    pass


@dataclass(frozen=True)
class WorkspaceLimits:
    x_min: float
    x_max: float
    y_min: float
    y_max: float
    z_min: float
    z_max: float

    def validate_pose(self, pose: Sequence[float], label: str) -> None:
        if len(pose) != 6 or not all(isfinite(float(v)) for v in pose):
            raise SafetyError(f'{label} must contain six finite values')
        x, y, z = pose[:3]
        if not (self.x_min <= x <= self.x_max):
            raise SafetyError(f'{label} x={x:.4f} is outside configured limits')
        if not (self.y_min <= y <= self.y_max):
            raise SafetyError(f'{label} y={y:.4f} is outside configured limits')
        if not (self.z_min <= z <= self.z_max):
            raise SafetyError(f'{label} z={z:.4f} is outside configured limits')


def validate_motion_settings(speed: float, acceleration: float, timeout: float) -> None:
    if not (0.0 < speed <= 0.25):
        raise SafetyError('speed must be in (0, 0.25] m/s')
    if not (0.0 < acceleration <= 1.0):
        raise SafetyError('acceleration must be in (0, 1.0] m/s^2')
    if timeout <= 0.0:
        raise SafetyError('timeout must be positive')
