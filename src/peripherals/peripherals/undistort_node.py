#!/usr/bin/env python3
import rclpy
from rclpy.node import Node

import yaml
import numpy as np
import cv2
from cv_bridge import CvBridge
from sensor_msgs.msg import Image


class UndistortNode(Node):
    def __init__(self):
        super().__init__('undistort_node')

        # === 1. 读取标定参数 ===
        yaml_path = '/home/ubuntu/ros2_ws/src/peripherals/config/camera_info.yaml'  
        self.get_logger().info(f'Loading camera info from: {yaml_path}')

        with open(yaml_path, 'r') as f:
            data = yaml.safe_load(f)

        self.width  = int(data['image_width'])
        self.height = int(data['image_height'])

        K = np.array(data['camera_matrix']['data'], dtype=np.float32).reshape((3, 3))
        D = np.array(data['distortion_coefficients']['data'], dtype=np.float32).reshape((-1, 1))
        R = np.array(data['rectification_matrix']['data'], dtype=np.float32).reshape((3, 3))
        P = np.array(data['projection_matrix']['data'], dtype=np.float32).reshape((3, 4))

        self.get_logger().info(f'Loaded K:\n{K}')
        self.get_logger().info(f'Loaded D: {D.ravel()}')

        # === 2. 预计算去畸变映射 ===
        # 使用 yaml 里的 R 和 P（单目情况下 R=I, P 相当于新相机矩阵）
        self.map1, self.map2 = cv2.initUndistortRectifyMap(
            K, D, R, P[:, :3],  # P 的前 3x3 是新相机矩阵
            (self.width, self.height),
            cv2.CV_32FC1
        )

        self.bridge = CvBridge()

        # === 3. 创建订阅 / 发布 ===
        self.sub = self.create_subscription(
            Image,
            '/image_raw',   # 原始相机话题
            self.image_callback,
            10
        )

        self.pub = self.create_publisher(
            Image,
            'depth_cam/rgb/image_raw',  # 去畸变后的新话题
            10
        )

        self.get_logger().info('UndistortNode initialized. Subscribing to /depth_cam/rgb/image_raw')

    def image_callback(self, msg: Image):
        # === 4. Image → OpenCV ===
        try:
            cv_img = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        except Exception as e:
            self.get_logger().error(f'Failed to convert image: {e}')
            return

        # === 5. 去畸变 ===
        undistorted = cv2.remap(cv_img, self.map1, self.map2, interpolation=cv2.INTER_LINEAR)

        # === 6. OpenCV → Image，再发布 ===
        out_msg = self.bridge.cv2_to_imgmsg(undistorted, encoding='bgr8')
        out_msg.header = msg.header  # 保留时间戳和 frame_id
        self.pub.publish(out_msg)


def main(args=None):
    rclpy.init(args=args)
    node = UndistortNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

