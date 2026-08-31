from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
import os


def generate_launch_description():
    config = os.path.join(
        get_package_share_directory('ur3e_rtde_control'), 'config', 'ur3e_rtde.yaml')
    return LaunchDescription([
        DeclareLaunchArgument('config', default_value=config),
        DeclareLaunchArgument('dry_run', default_value='true'),
        Node(
            package='ur3e_rtde_control', executable='controller_node',
            name='ur3e_rtde_controller', output='screen',
            parameters=[LaunchConfiguration('config'), {
                'dry_run': ParameterValue(LaunchConfiguration('dry_run'), value_type=bool)}]),
        Node(
            package='ur3e_rtde_control', executable='detection_bridge',
            name='ur3e_detection_bridge', output='screen',
            parameters=[LaunchConfiguration('config'), {
                'dry_run': ParameterValue(LaunchConfiguration('dry_run'), value_type=bool)}]),
    ])
