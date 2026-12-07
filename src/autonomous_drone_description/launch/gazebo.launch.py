import os
import subprocess
import tempfile

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    share = get_package_share_directory("autonomous_drone_description")
    world = os.path.join(share, "worlds", "drone_test.sdf")
    xacro_file = os.path.join(share, "urdf", "autonomous_drone.urdf.xacro")
    gz_sim = os.path.join(
        get_package_share_directory("ros_gz_sim"), "launch", "gz_sim.launch.py"
    )

    robot_description = ParameterValue(Command(["xacro ", xacro_file]), value_type=str)

    # Spawn an SDF model so Harmonic loads both Gazebo system plugins from the
    # existing Xacro extensions. robot_state_publisher still uses the same Xacro.
    model_dir = tempfile.mkdtemp(prefix="autonomous_drone_gz_")
    expanded_urdf = os.path.join(model_dir, "autonomous_drone.urdf")
    model_sdf = os.path.join(model_dir, "autonomous_drone.sdf")
    xacro_result = subprocess.run(
        ["xacro", xacro_file], check=True, capture_output=True, text=True
    )
    with open(expanded_urdf, "w", encoding="utf-8") as urdf_out:
        urdf_out.write(xacro_result.stdout)
    sdf_result = subprocess.run(
        ["gz", "sdf", "-p", expanded_urdf], check=True, capture_output=True, text=True
    )
    with open(model_sdf, "w", encoding="utf-8") as sdf_out:
        sdf_out.write(sdf_result.stdout)

    return LaunchDescription([
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(gz_sim),
            launch_arguments={"gz_args": ["-r ", world], "gz_version": "8"}.items(),
        ),
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            parameters=[{"robot_description": robot_description, "use_sim_time": True}],
            output="screen",
        ),
        Node(
            package="ros_gz_sim",
            executable="create",
            arguments=["-name", "autonomous_drone", "-file", model_sdf,
                       "-x", "0", "-y", "0", "-z", "1.0"],
            output="screen",
        ),
        Node(
            package="ros_gz_bridge",
            executable="parameter_bridge",
            arguments=[
                "/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan",
                "/world/drone_test/model/autonomous_drone/joint_state@sensor_msgs/msg/JointState[gz.msgs.Model",
                "/model/autonomous_drone/lidar_servo_joint/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double",
                "--ros-args", "-p", "use_sim_time:=true",
            ],
            remappings=[
                ("/world/drone_test/model/autonomous_drone/joint_state", "/joint_states"),
            ],
            output="screen",
        ),
    ])
