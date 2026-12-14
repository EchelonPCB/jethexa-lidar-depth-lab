# Settings shared by the numbered scripts. Change ROBOT if your ssh name for the robot is different.
ROBOT=${ROBOT:-spider}                         # ssh alias of the robot (Ethernet). Wi-Fi example: ROBOT=hiwonder@192.168.149.1
RDIR=HiwonderSpider/lidar_depth_assignment     # folder on the robot (in the hiwonder home folder) where the kit runs
PORT=${PORT:-8010}                             # dashboard port (on the robot and on this laptop)
DASH_PAT="lidar_depth_assignmen[t]/dashboard.py" # finds the running dashboard (the [t] stops the ssh command matching itself)
# On the robot, programs must be started through a login shell so ROS is set up:
rsh() { ssh -o ConnectTimeout=8 $ROBOT "cd ~; bash -ic ${(q)1} 2>&1" | grep -v -e 'ROBOT_MIRROR' -e 'cargo/env' -e 'job control' -e 'process group' -e '环境' -e 'TYPE:' -e '^ROS_' ; }
