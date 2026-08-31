"""Preserved pick-and-place sequence, independent of ROS."""


class PickAndPlaceExecutor:
    STAGES = (
        'clearance', 'above_target', 'approach', 'descend', 'grasp',
        'lift', 'transfer', 'release', 'return')

    def __init__(self, robot, config, limits):
        self.robot = robot
        self.c = config
        self.limits = limits

    def _orientation(self, object_name, object_orientation):
        if object_name == 'apple':
            return self.c['apple_orientation']
        if object_orientation == 'horizontal':
            return self.c['horizontal_object_orientation']
        if object_orientation == 'vertical':
            return self.c['vertical_object_orientation']
        raise ValueError(
            f'{object_name} orientation must be horizontal or vertical, '
            f'not {object_orientation!r}')

    @staticmethod
    def _pose(x, y, z, orientation):
        return [x, y, z, *orientation]

    def plan(self, x, y, object_name, object_orientation):
        orientation = self._orientation(object_name, object_orientation)
        if object_name not in self.c['place_poses']:
            raise ValueError(f'no place pose configured for {object_name!r}')
        place = self.c['place_poses'][object_name]
        poses = {
            'approach': self._pose(x, y, self.c['approach_z'], orientation),
            'descend': self._pose(x, y, self.c['grasp_z'], orientation),
            'lift': self._pose(x, y, self.c['lift_z'], orientation),
            'transfer': self._pose(place[0], place[1], self.c['lift_z'], orientation),
            'place': self._pose(place[0], place[1], place[2], orientation),
        }
        for name, pose in poses.items():
            self.limits.validate_pose(pose, name)
        return poses

    def execute(self, object_name, object_orientation, x, y, feedback, cancelled):
        close_programs = self.c['close_programs']
        if object_name not in close_programs:
            raise ValueError(f'unsupported object {object_name!r}')
        p = self.plan(x, y, object_name, object_orientation)

        def check(stage, progress):
            if cancelled() or self.robot.stop_requested():
                self.robot.request_stop()
                raise InterruptedError('grasp cancelled')
            feedback(stage, progress)

        # Live approach order: rise vertically at the current XY, travel at
        # clearance height to the target XY, lower vertically to approach Z,
        # then descend vertically to grasp Z.
        self.robot.run_gripper_program(self.c['open_program'], self.c['gripper_response_seconds'])
        current_pose = self.robot.current_tcp_pose()
        if current_pose is not None:
            transit_z = max(
                float(current_pose[2]), self.c['lift_z'], self.c['approach_z'])
            clearance_pose = list(current_pose)
            clearance_pose[2] = transit_z
            above_target_pose = list(p['approach'])
            above_target_pose[2] = transit_z
            self.limits.validate_pose(clearance_pose, 'vertical clearance')
            self.limits.validate_pose(above_target_pose, 'above target transit')
            check('clearance', 0.05)
            self.robot.move_linear(
                clearance_pose, self.c['motion_speed'],
                self.c['motion_acceleration'], 'vertical clearance')
            check('above_target', 0.10)
            self.robot.move_linear(
                above_target_pose, self.c['motion_speed'],
                self.c['motion_acceleration'], 'horizontal above target')
        check('approach', 0.18)
        self.robot.move_linear(p['approach'], self.c['motion_speed'], self.c['motion_acceleration'], 'approach')
        check('descend', 0.30)
        self.robot.move_linear(p['descend'], self.c['descend_speed'], self.c['motion_acceleration'], 'descend')
        check('grasp', 0.40)
        self.robot.run_gripper_program(close_programs[object_name], self.c['gripper_response_seconds'])
        check('lift', 0.55)
        self.robot.move_linear(p['lift'], self.c['motion_speed'], self.c['motion_acceleration'], 'lift')
        check('transfer', 0.70)
        self.robot.move_linear(p['transfer'], self.c['motion_speed'], self.c['motion_acceleration'], 'transfer')
        self.robot.move_linear(p['place'], self.c['descend_speed'], self.c['motion_acceleration'], 'place descend')
        check('release', 0.88)
        self.robot.run_gripper_program(self.c['open_program'], self.c['gripper_response_seconds'])
        check('return', 0.95)
        self.robot.move_linear(p['transfer'], self.c['motion_speed'], self.c['motion_acceleration'], 'lift after release')
        feedback('return', 1.0)
