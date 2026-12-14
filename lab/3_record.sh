#!/bin/zsh
# STEP 3 (alternative to the Record button on the dashboard): record one position from the laptop.
# Uses the object box you drew on the dashboard. Nothing here moves the robot.
#   zsh 3_record.sh <label> <tape_m> [seconds] [pitch_deg] [roll_deg] [note...]
#   zsh 3_record.sh 6ft_level 1.829
#   zsh 3_record.sh 6ft_noseup3 1.829 30 3 0 "2 cm book under the back legs"
# pitch + = nose up, roll + = left side up. Feet x 0.3048 = metres.
set -e
cd ${0:A:h}; source ./config.sh
[[ $# -ge 2 ]] || { sed -n 2,7p $0; exit 1; }
NOTE="${(j: :)@[6,-1]}"
BODY=$(python3 -c 'import json,sys; a=sys.argv[1:]; print(json.dumps({"label":a[0],"tape_m":float(a[1]),"seconds":float(a[2]),"pitch_deg":float(a[3]),"roll_deg":float(a[4]),"note":a[5]}))' \
       "$1" "$2" "${3:-30}" "${4:-0}" "${5:-0}" "$NOTE")
R=$(ssh $ROBOT "curl -s -m 5 -X POST --data-binary @- localhost:$PORT/record" <<< "$BODY")
print -r -- "$R" | grep -q '"error"' && { echo "Not recording: $R"; echo "(Is the dashboard running? zsh 2_open_dashboard.sh)"; exit 1; }
echo "recording ... stand still and keep out of the camera's view"
while true; do
  sleep 2
  S=$(ssh $ROBOT "curl -s -m 3 localhost:$PORT/status.json")
  python3 -c 'import json,sys; s=json.loads(sys.argv[1]); r=s["rec"]; l=s["last_run"]
if r: print("  %s: %d sets saved, %d s left" % (r["run"], r["saved"], max(0, r["end"]-s["now"])))
else: print("done: %s, %d sets saved, %d skipped (stale data)" % (l["run"], l["saved"], l["skipped"])); sys.exit(3)' "$S" || break
done
echo "Next position, or when finished:  zsh 4_collect_and_analyse.sh"
