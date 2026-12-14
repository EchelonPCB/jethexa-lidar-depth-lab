#!/bin/zsh
# STEP 2: start the dashboard on the robot (if it is not already running) and open it in this laptop's browser.
# The dashboard keeps the colour camera open, so it is started only ONCE per robot power-on; running this script again
# just reopens the browser.        Usage:  zsh 2_open_dashboard.sh
set -e
cd ${0:A:h}; source ./config.sh
if ssh $ROBOT "pgrep -f '$DASH_PAT' >/dev/null"; then
  echo "== dashboard already running on the robot (not restarted: keeps the colour camera steady)"
else
  echo "== starting the dashboard on the robot"
  ssh $ROBOT "cd ~ && setsid nohup bash -ic 'python3 ~/$RDIR/dashboard.py --port $PORT' > ~/$RDIR/dashboard.log 2>&1 < /dev/null &" > /dev/null 2>&1
  for i in {1..20}; do sleep 1; ssh $ROBOT "curl -s -m 2 localhost:$PORT/status.json >/dev/null" && break; done
  ssh $ROBOT "curl -s -m 2 localhost:$PORT/status.json >/dev/null" || { echo "Dashboard did not start. Its log:"; ssh $ROBOT "tail -20 ~/$RDIR/dashboard.log"; exit 1; }
fi
if ! pgrep -f -- "-L ${PORT}:localhost:${PORT}" >/dev/null; then
  echo "== opening a tunnel: this laptop's port $PORT -> robot's dashboard"
  ssh -f -N -o ExitOnForwardFailure=yes -L ${PORT}:localhost:${PORT} $ROBOT
fi
echo "== dashboard: http://localhost:$PORT"
open "http://localhost:$PORT" 2>/dev/null || xdg-open "http://localhost:$PORT" 2>/dev/null || true
echo
echo "On the page: drag a box around the object, check both readings, then record each position"
echo "(Record button on the page, or for example:  zsh 3_record.sh 6ft_level 1.829 )."
