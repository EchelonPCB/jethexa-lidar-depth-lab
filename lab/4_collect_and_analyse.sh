#!/bin/zsh
# STEP 4: copy every recording from the robot to my_data/ on this laptop, then make the tables and graphs in my_results/.
# Safe to run as often as you like (already-copied recordings are skipped). Works without the robot too (analyses what is in my_data/).
#   zsh 4_collect_and_analyse.sh
set -e
cd ${0:A:h}; source ./config.sh
mkdir -p my_data
if ssh -o ConnectTimeout=5 $ROBOT true 2>/dev/null; then
  echo "== copying new recordings from the robot"
  for r in $(ssh $ROBOT "ls -d ~/$RDIR/runs/run_* 2>/dev/null"); do
    n=${r:t}
    if [[ -d my_data/$n ]]; then continue; fi
    if ssh $ROBOT "[ -f $r/run.json ] && grep -q sets_saved $r/run.json"; then
      scp -qr "$ROBOT:$r" my_data/ && echo "   $n"
    else
      echo "   $n is still recording: skipped (run this again later)"
    fi
  done
else
  echo "== robot not reachable: analysing what is already in my_data/"
fi
[[ -x .venv/bin/python ]] || { echo "== setting up Python (first time only)"; python3 -m venv .venv && .venv/bin/pip -q install -r requirements.txt; }
echo "== analysing"
.venv/bin/python analysis/analyse.py my_data my_results
