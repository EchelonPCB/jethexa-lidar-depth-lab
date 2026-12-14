# Worked example: a finished LiDAR vs depth camera report

This folder holds a complete lab report (by Bartek Broclawik, Seth Guzman and Jacob Schatteman) written from a real
recording on the JetHexa, together with the data and the
scripts that produce every number and figure in it. Use it to see what a finished report looks like, and to practise
the analysis before you have your own data. **No robot is needed here.**

- Report: [`report/LiDAR_vs_Depth_Report.pdf`](report/LiDAR_vs_Depth_Report.pdf) (19 pages)
- The test: the robot stood still and level on the floor, facing a traffic light on a cardboard box, at eight tape
  distances from 3 ft to 14 ft (0.91 to 4.27 m), recorded for 30 s at each (about 100 sets of LiDAR scan + depth
  picture + colour picture per distance). Recorded 2 November 2026.

## Rebuild it
```bash
zsh run_example.sh
```
This sets up Python (numpy, matplotlib, pillow in `.venv/`, first time only), runs the tests, and writes
`results/summary.csv` (= Table 3), `results/results.csv` (one line per recorded set) and every figure
(`results/fig_*.png`).

The repository carries a **sample**: every 10th set of each recording (`data/sample_2026-11-02/`, 8.7 MB). With it the
LiDAR numbers are within 1 cm of the report and the depth numbers close to it (10 sets per distance instead of about
100 change some medians and percentages). For the report's exact numbers, get the full recording (83 MB):
```bash
zsh get_full_data.sh
```
then run `zsh run_example.sh` again: it uses the full data automatically and the test checks every value of Table 3.

## Files
```
report/LiDAR_vs_Depth_Report.pdf   the report
report/report_paper.html           its source; open it in a browser after running the example to see it with your figures
scripts/fuse_compare.py            reads one distance per sensor per set, compares, fuses -> results/*.csv, Figures 2-3
scripts/make_figures.py            the other figures (1, 4-7, C1-C8)
scripts/boxes.json                 where the object is in each run's colour picture
data/sample_2026-11-02/            the sample (every 10th set); data/sweep_2026-11-02/ = the full data, after get_full_data.sh
tests/test_example.py              reproduces Table 3 (full data) / the sample table, plus edge cases of every rule
tests/expected_summary.csv         Table 3 of the report
tests/expected_sample_summary.csv  the same table computed from the sample
```
Each run folder holds `run.json` (label, tape distance, how it was measured), `scan_N.npy` (LiDAR: angles and
ranges), `depth_N.png` (depth picture in millimetres, 0 = no reading) and `img_N.jpg` (colour picture); the same `N`
means the same moment. The `0302` in the folder names comes from the robot's clock, which was wrong (see
[docs/01](../docs/01_safety_and_the_robot.md)).

## Notes on the report
- **Revised for publication (12/14/26):** the LiDAR's measuring principle is now described correctly (triangulation,
  not the round-trip time of the light; see [docs/03](../docs/03_how_lidar_measures_distance.md)), the description of
  how the object boxes were drawn is consistent throughout, and Appendix A and the references point to this
  repository. No measured number changed. The revision is noted in the report's Appendix B.
- **Different depth rule:** this report used "the nearest surface in a widened box". The lab kit in `../lab/` uses
  "the biggest surface inside exactly your box" ([docs/04](../docs/04_how_a_depth_camera_measures_distance.md)).
  Your own numbers come from the kit's rule.
