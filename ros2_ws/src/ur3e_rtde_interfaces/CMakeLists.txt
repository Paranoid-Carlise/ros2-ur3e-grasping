cmake_minimum_required(VERSION 3.10)
project(ur3e_rtde_interfaces)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "action/Grasp.action"
)

ament_export_dependencies(rosidl_default_runtime)
ament_package()
