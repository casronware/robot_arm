#!/usr/bin/python

import sys
import os
import time
from lerobot.robots.so_follower import SO101FollowerConfig, SO101Follower
from lerobot.teleoperators.so_leader import SO101LeaderConfig, SO101Leader
from lerobot.cameras.opencv import OpenCVCamera, OpenCVCameraConfig
from lerobot.cameras import ColorMode, Cv2Rotation
from lerobot.utils.visualization_utils import init_visualization, log_visualization_data, shutdown_visualization

def init_camera(cameraConfig: OpenCVCameraConfig):
    # Instantiate and connect an `OpenCVCamera`, performing a warm-up read (default).
    with OpenCVCamera(cameraConfig) as camera:

        # Read a frame synchronously — blocks until hardware delivers a new frame
        frame = camera.read()
        print(f"read() call returned frame with shape:", frame.shape)

        # Read a frame asynchronously with a timeout — returns the latest unconsumed frame or waits up to timeout_ms for a new one
        try:
            for i in range(10):
                frame = camera.async_read(timeout_ms=200)
                print(f"async_read call returned frame {i} with shape:", frame.shape)
        except TimeoutError as e:
            print(f"No frame received within timeout: {e}")

        # Instantly return a frame - returns the most recent frame captured by the camera
        try:
            initial_frame = camera.read_latest(max_age_ms=1000)
            for i in range(10):
                frame = camera.read_latest(max_age_ms=1000)
                print(f"read_latest call returned frame {i} with shape:", frame.shape)
                print(f"Was a new frame received by the camera? {not (initial_frame == frame).any()}")
        except TimeoutError as e:
            print(f"Frame too old: {e}")

def calibrate_arms(leaderConfig: SO101LeaderConfig, followerConfig: SO101FollowerConfig, use_cached: bool = True):
    print(f"Calibrating follower [{followerConfig.port}]")
    follower = SO101Follower(followerConfig)
    follower.connect(calibrate=use_cached)

    if (not use_cached):
            follower.calibrate()

    follower.disconnect()

    print(f"Calibrating leader [{leaderConfig.port}]")  
    leader = SO101Leader(leaderConfig)
    leader.connect(calibrate=use_cached)

    if (not use_cached):
        leader.calibrate()

    leader.disconnect()

def connect_devices(leaderConfig: SO101LeaderConfig, followerConfig: SO101FollowerConfig):
    robot = SO101Follower(followerConfig)
    teleop_device = SO101Leader(leaderConfig)
    robot.connect()
    teleop_device.connect()

    return teleop_device, robot

def teleoperate_with_camera(leader: SO101Leader, follower: SO101Follower):
    print("Teleoperating with camera...")
    init_visualization("rerun", session_name="teleoperation")

    TARGET_HZ = 30
    TIME_PER_FRAME = 1.0 / TARGET_HZ

    while True:
        start_time = time.perf_counter()

        observation = follower.get_observation()
        action = leader.get_action()
        follower.send_action(action)
        log_visualization_data("rerun", observation=observation, action=action)

        elapsed_time = time.perf_counter() - start_time
        sleep_time = TIME_PER_FRAME - elapsed_time
        if sleep_time > 0:
            time.sleep(sleep_time)


def teleoperate(leader: SO101Leader, follower: SO101Follower):
    print("Teleoperating...")

    while True:
        try:
            action = leader.get_action()
            follower.send_action(action)
        except KeyboardInterrupt:
            print("Shutting down...")
            sys.exit()


def main():
    followerPort = "/dev/ttyACM1"
    leaderPort = "/dev/ttyACM0"
    ports = [followerPort, leaderPort]
    rtn = ""
    useCachedCalibration = True


    for p in ports:
        rtn = os.system(f"sudo chmod 666 {p}")
        if rtn != 0:
            print(f"Failed to set permissions on {p}")


    # calibrate both arms b4 teleoperate
    followerConfig = SO101FollowerConfig(
        port=followerPort,
        id="follower",
        cameras={
            "wrist": OpenCVCameraConfig(index_or_path=0, width=640, height=480, fps=30)
            # "top": OpenCVCameraConfig(index_or_path=1, width=640, height=480, fps=30)
        }
    )
    leaderConfig = SO101LeaderConfig(
        port=leaderPort,
        id="leader",
    )

    # Construct an `OpenCVCameraConfig` with your desired FPS, resolution, color mode, and rotation.
    cameraConfig = OpenCVCameraConfig(
        index_or_path=0,
        fps=10,
        width=1280,
        height=720,
        color_mode=ColorMode.RGB,
        rotation=Cv2Rotation.NO_ROTATION
    )

    # init_camera(cameraConfig)
    calibrate_arms(leaderConfig, followerConfig, useCachedCalibration)
    leader, follower = connect_devices(leaderConfig, followerConfig)
    teleoperate(leader, follower)



if __name__ == '__main__':
    main()