#!/bin/zsh
# STEP 1: copy the kit to the robot and switch the LiDAR on. Checks that the LiDAR and the depth camera send data.
# Nothing here moves the robot.        Usage:  zsh 1_start_sensors.sh
set -e
cd ${0:A:h}; source ./config.sh
echo "== robot reachable?"
ssh -o ConnectTimeout=8 $ROBOT true || { echo "Cannot reach '$ROBOT'. Check the cable / Wi-Fi and the ssh name in config.sh."; exit 1; }
echo "== copying the robot programs to ~/$RDIR"
ssh $ROBOT "mkdir -p ~/$RDIR"
scp -q robot/measure.py robot/sensors.sh robot/dashboard.py robot/dashboard.html $ROBOT:$RDIR/
ssh $ROBOT "chmod +x ~/$RDIR/sensors.sh"
echo "== switching the LiDAR on"
rsh "~/$RDIR/sensors.sh start"
echo
echo "Next:  zsh 2_open_dashboard.sh"
