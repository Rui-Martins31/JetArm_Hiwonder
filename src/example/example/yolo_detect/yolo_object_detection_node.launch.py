import os
from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node
from launch import LaunchDescription, LaunchService
from launch.substitutions import LaunchConfiguration
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument, OpaqueFunction

def launch_setup(context):
    compiled = os.environ['need_compile']
    start = LaunchConfiguration('start', default='true')
    start_arg = DeclareLaunchArgument('start', default_value=start)
    enable_display = LaunchConfiguration('enable_display', default='true')
    enable_display_arg = DeclareLaunchArgument('enable_display', default_value=enable_display)
    yolo_model = LaunchConfiguration('yolo', default='yolov11').perform(context)
    yolo_model_arg = DeclareLaunchArgument('yolo', default_value=yolo_model)
    if compiled == 'True':
        peripherals_package_path = get_package_share_directory('peripherals')

    else:
        peripherals_package_path = '/home/ubuntu/ros2_ws/src/peripherals'

    depth_camera_launch = IncludeLaunchDescription(
        
        PythonLaunchDescriptionSource(
            os.path.join(peripherals_package_path, 'launch/depth_camera.launch.py')),
    )
    
    if yolo_model == "yolov8":
        engine_file = 'garbage_classification_640_yolov8s.engine'
    else:
        # engine_file = 'garbage_classification_640_yolov11s.engine'
        engine_file = 'yolo11n.engine'


    yolo_node = Node(
        package='example',
        executable='yolo_node',
        output='screen',
        parameters=[{'task': 'obb', 'engine': engine_file, 'conf': 0.7, 'start': start, 'display': enable_display}]
    )

    return [start_arg,
            yolo_model_arg,
            enable_display_arg,
            depth_camera_launch,
            yolo_node,
            ]

def generate_launch_description():
    return LaunchDescription([
        OpaqueFunction(function = launch_setup)
    ])

if __name__ == '__main__':
    # 创建一个LaunchDescription对象
    ld = generate_launch_description()

    ls = LaunchService()
    ls.include_launch_description(ld)
    ls.run()


