#!/bin/zsh
# Rebuild the example report's tables and figures from the recorded data, on any Mac or Linux computer with Python 3
# (no robot needed).
#   zsh run_example.sh
# Data: the FULL recording (data/sweep_2026-11-02/, see get_full_data.sh) if it is there, otherwise the SAMPLE that
# comes with the repository (data/sample_2026-11-02/, every 10th set). With the full data every number matches the
# report's Table 3 exactly; with the sample the numbers are close but not identical (10 sets per distance, not 100).
# Output: results/summary.csv (Table 3), results/results.csv (one line per set), results/fig_*.png (Figures 1-7, C1-C8).
set -e
cd ${0:A:h}
if [[ ! -x .venv/bin/python ]]; then
  echo "== setting up Python in .venv (first time only)"
  python3 -m venv .venv && .venv/bin/pip -q install -r requirements.txt
fi
PY=.venv/bin/python
if [[ -d data/sweep_2026-11-02 ]]; then
  DATA=data/sweep_2026-11-02; echo "== using the FULL data ($DATA)"
else
  DATA=data/sample_2026-11-02; echo "== using the SAMPLE ($DATA, every 10th set). For the report's exact numbers: zsh get_full_data.sh"
fi
echo "== tests";   $PY tests/test_example.py
echo "== tables";  $PY scripts/fuse_compare.py $DATA results > /dev/null; echo "   results/summary.csv, results/results.csv"
echo "== figures"; $PY scripts/make_figures.py $DATA
echo "== done. Compare results/summary.csv with Table 3 in report/LiDAR_vs_Depth_Report.pdf."
