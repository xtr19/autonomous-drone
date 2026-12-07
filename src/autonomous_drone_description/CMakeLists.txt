cmake_minimum_required(VERSION 3.8)

project(autonomous_drone_description)

find_package(ament_cmake REQUIRED)

install(
  DIRECTORY
    urdf
    meshes
    config
    rviz
    launch
    worlds
  DESTINATION
    share/${PROJECT_NAME}
)

ament_package()
