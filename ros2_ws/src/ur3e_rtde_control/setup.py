from glob import glob
from setuptools import find_packages, setup

package_name = 'ur3e_rtde_control'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    tests_require=['pytest'],
    zip_safe=True,
    maintainer='Carl',
    maintainer_email='carl@example.com',
    description='UR3e RTDE grasp action controller',
    license='MIT',
    entry_points={'console_scripts': [
        'controller_node = ur3e_rtde_control.controller_node:main',
        'detection_bridge = ur3e_rtde_control.detection_bridge:main',
    ]},
)
