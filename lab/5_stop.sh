#!/bin/zsh
# STEP 5: stop the dashboard and the LiDAR on the robot, close the tunnel. Run 4_collect_and_analyse.sh first!
# After this, the LiDAR stays off until the robot restarts (its normal start-up keeps it off).
#   zsh 5_stop.sh
cd ${0:A:h}; source ./config.sh
echo "== closing the tunnel on this laptop"
pkill -f -- "-L ${PORT}:localhost:${PORT}" 2>/dev/null && echo "   closed" || echo "   none open"
echo "== stopping the dashboard on the robot"
ssh $ROBOT "pkill -f '$DASH_PAT' && echo '   stopped' || echo '   was not running'"
echo "== stopping the LiDAR"
rsh "~/$RDIR/sensors.sh stop"
echo "Recordings stay on the robot in ~/$RDIR/runs/ (about 25 MB per 30 s); delete them there once copied."
