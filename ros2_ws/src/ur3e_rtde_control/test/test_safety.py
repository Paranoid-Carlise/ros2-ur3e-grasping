import pytest

from ur3e_rtde_control.safety import SafetyError, WorkspaceLimits


def test_pose_inside_limits():
    WorkspaceLimits(0, 1, 0, 1, 0, 1).validate_pose([.5, .5, .5, 0, 0, 0], 'test')


def test_pose_outside_limits():
    with pytest.raises(SafetyError):
        WorkspaceLimits(0, 1, 0, 1, 0, 1).validate_pose([2, .5, .5, 0, 0, 0], 'test')
