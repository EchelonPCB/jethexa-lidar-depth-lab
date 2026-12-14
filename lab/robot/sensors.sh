#!/bin/bash
# Turn the LiDAR on/off on the JetHexa, ON TOP of the robot's normal start-up (jethexa_bringup). Runs ON THE ROBOT.
# NOTHING here sends a walking/servo command.
#   sensors.sh start    LiDAR driver (vendor lidar.launch) + its position on the robot (tf)
#   sensors.sh stop     stop what start started (the IMU is left on: it only sends readings)
#   sensors.sh imu      switch the IMU (tilt sensor) on
#   sensors.sh status   is each sensor sending data?
# Why this is needed: the robot's start-up keeps the LiDAR switched off. `lidar.launch` starts a driver with the SAME name
# as the start-up's driver, so ROS replaces the old one (no fight). After `stop`, the LiDAR stays off until the robot restarts.
# The colour/depth camera is started by the robot's start-up; the dashboard keeps it open (see dashboard.py).
cd "$(dirname "$0")"
PIDF=.sensor_pids
launch() { local n=$1; shift; setsid nohup "$@" > /tmp/assignment_$n.log 2>&1 < /dev/null & echo "$n $!" >> $PIDF; }
ours() { local c; c=$(ps -o cmd= -p "$2" 2>/dev/null); case "$1" in lidar) [[ "$c" == *lidar.launch* ]] ;; tf) [[ "$c" == *assignment_laser_tf* ]] ;; *) false ;; esac; }
rate() { timeout 6 rostopic hz "$1" 2>&1 | grep -E "average rate" | tail -1 | awk '{print $3}'; }
case "$1" in
start)
  [ "$(systemctl is-active jethexa_bringup)" = "active" ] || { echo "STOP: the robot's start-up (jethexa_bringup) is not running. Wait 2 min after power-on, or restart the robot."; exit 1; }
  if [ -s $PIDF ]; then
    alive=0; while read n pid; do ours "$n" "$pid" && alive=1; done < $PIDF
    [ $alive = 1 ] && { echo "LiDAR already started by this kit."; exec "$0" status; }
    rm -f $PIDF
  fi
  "$0" imu    # the robot's start-up keeps the IMU switched off too; switching it on only makes it send tilt readings
  if [ -n "$(rate /scan)" ]; then echo "LiDAR is already sending data (started by something else): not starting another driver."; exec "$0" status; fi
  : > $PIDF
  echo "starting LiDAR driver (about 15 s) ..."
  "$0" imu
  launch lidar roslaunch jethexa_peripherals lidar.launch; sleep 10
  launch tf rosrun tf static_transform_publisher 0 0 0.031 0 0 0 body_link laser_link 50 __name:=assignment_laser_tf; sleep 2
  n=$(ps -eo cmd | grep -c "[y]dlidar_ros_driver_node")
  [ "$n" = 1 ] || echo "WARNING: $n LiDAR driver processes (expected 1)"
  exec "$0" status ;;
imu)
  rosservice call /start_imu >/dev/null 2>&1 && echo "IMU switched on" || echo "WARNING: could not call /start_imu" ;;
stop)
  if [ -s $PIDF ]; then
    tac $PIDF | while read n pid; do ours "$n" "$pid" && kill -TERM "$pid"; done; sleep 5
    tac $PIDF | while read n pid; do ours "$n" "$pid" && kill -KILL "$pid" 2>/dev/null; done; rm -f $PIDF
    echo "LiDAR stopped (it stays off until the robot restarts)."
  else
    echo "LiDAR was not started by this kit: nothing to stop."
  fi ;;
status)
  # The colour camera is NOT checked here on purpose: briefly opening and closing it has jammed it before. The dashboard shows it.
  s=$(rate /scan); d=$(rate /camera/depth_registered/image_raw)
  echo "LiDAR        /scan                              : ${s:-NO DATA} per second (expect about 12)"
  echo "Depth camera /camera/depth_registered/image_raw : ${d:-NO DATA} per second (expect about 30)"
  i=$(rate /imu/filtered)
  echo "IMU (tilt)   /imu/filtered                      : ${i:-NO DATA} per second (expect about 50)"
  echo "Colour camera: shown on the dashboard"
  echo "Robot start-up (jethexa_bringup)                : $(systemctl is-active jethexa_bringup)" ;;
*) echo "usage: $0 start | stop | status" ;;
esac
