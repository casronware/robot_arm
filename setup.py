#!/usr/bin/python

#from lerobot.robots.so_follower import SO101Follower, SO101FollowerConfig
#
#config = SO101FollowerConfig(
#    port="/dev/tty.ACM0",
#    id="follower",
#)
#follower = SO101Follower(config)
#follower.setup_motors()


from lerobot.robots.so_follower import SO101FollowerConfig, SO101Follower

config = SO101FollowerConfig(
    port="/dev/ttyACM0",
    id="follower",
)

follower = SO101Follower(config)
follower.connect(calibrate=False)
follower.calibrate()
follower.disconnect()
