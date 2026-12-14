#!/usr/bin/env python3
"""LiDAR vs depth camera on recorded runs: measure the same object with both sensors and compare.

Usage (from the example folder):  python scripts/fuse_compare.py [data folder] [results folder]
         defaults: data/sweep_2026-11-02 and results   (boxes.json sits next to this script)
         run_example.sh picks data/sweep_2026-11-02 (full data) if present, else data/sample_2026-11-02
Output:  <results>/results.csv (one line per recorded set), <results>/summary.csv (one line per run), plots

A run folder holds:
  run.json         tape_m = true distance by tape (floor point under the camera lens -> front face of the light housing)
  scan_NNNNN.npy   LiDAR scan: row 0 = angle (deg, 0 = straight ahead, + = left), row 1 = range (m, 0 = no echo)
  depth_NNNNN.png  depth picture 320x240, each pixel = distance in mm (0 = no reading), lined up with the colour camera
  img_NNNNN.jpg    colour picture 640x480 (same NNNNN = same moment)
boxes.json gives where the object is in the colour picture, keyed by run folder name or by tape distance "%.3f"
(the 2026-11-02 sweep). Drawn on one picture per run (see Figure 1 of the report); nothing moved during a run.

NOTE: these are the rules used for the example report. The student kit (../lab/robot/measure.py) uses the same LiDAR
rule but a different depth rule (biggest surface inside exactly your box, instead of the nearest surface in a widened
window). See ../docs/04_how_a_depth_camera_measures_distance.md.
"""
import csv, glob, json, math, os, sys
import numpy as np
from PIL import Image

FX = 470.0          # colour camera focal length in pixels (measured in the range sweep from the lamp spacing)
CX = 320.0          # picture centre column
AGREE_M = 0.10      # two readings "agree" if within 10 cm
SEARCH_PX = 20      # look this many depth pixels around the marked box (depth and colour pictures are not perfectly lined up)
MIN_PIX = 20        # an object must cover at least this many depth pixels
GROUP_M = 0.15      # pixels / beams within 15 cm of each other belong to one surface

HERE = os.path.dirname(os.path.abspath(__file__))
def _load(path):
    with open(path) as fh:
        return json.load(fh)


BOXES = _load(os.path.join(HERE, "boxes.json"))


def bearing_deg(box):
    """Direction of the box centre seen from the camera (deg, + = left)."""
    cx = (box[0] + box[2]) / 2
    return math.degrees(math.atan((CX - cx) / FX))


LIDAR_HALF_DEG = 5.0


def lidar_distance(scan, bearing, half_width=LIDAR_HALF_DEG):
    """Nearest group of >= 3 LiDAR beams (within 15 cm of each other) inside +/- half_width of the bearing."""
    ang, rng = scan[0], scan[1]
    d = (ang - bearing + 180) % 360 - 180
    r = np.sort(rng[(np.abs(d) <= half_width) & (rng > 0.05)])
    for i in range(len(r) - 2):
        if r[i + 2] - r[i] <= GROUP_M:
            return float(np.median(r[i:][r[i:] <= r[i] + GROUP_M]))
    return None


def depth_distance(depth_mm, box640):
    """Nearest surface (>= MIN_PIX pixels within 15 cm) in the depth picture around the marked box.
    Returns (distance m or None, centre column of those pixels in colour-picture coordinates or None)."""
    x0, y0, x1, y1 = (int(v / 2) for v in box640)
    x0, y0 = max(x0 - SEARCH_PX, 0), max(y0 - SEARCH_PX // 2, 0)
    x1, y1 = min(x1 + SEARCH_PX, depth_mm.shape[1]), min(y1 + SEARCH_PX // 2, depth_mm.shape[0])
    win = depth_mm[y0:y1, x0:x1].astype(float) / 1000.0
    vals = np.sort(win[(win > 0.3) & (win < 8.0)])
    for i in range(len(vals) - MIN_PIX + 1):
        if vals[i + MIN_PIX - 1] - vals[i] <= GROUP_M:
            lo, hi = vals[i], vals[i] + GROUP_M
            ys, xs = np.nonzero((win >= lo) & (win <= hi))
            return float(np.median(win[ys, xs])), float(2 * (x0 + xs.mean()))
    return None, None


def fuse(lidar_m, depth_m):
    """One distance from both sensors: average if they agree within AGREE_M, else the nearer one (safer for a robot);
    if only one sensor has a reading, that reading; None if neither."""
    if lidar_m is not None and depth_m is not None:
        return (lidar_m + depth_m) / 2 if abs(lidar_m - depth_m) <= AGREE_M else min(lidar_m, depth_m)
    return lidar_m if lidar_m is not None else depth_m


def object_box(folder, run):
    """The hand-marked object box [x0, y0, x1, y1] for this run (colour-picture pixels)."""
    b = BOXES.get(os.path.basename(folder.rstrip("/"))) or BOXES.get("%.3f" % run["tape_m"])
    if b is None:
        sys.exit("No object box for %s: add one to scripts/boxes.json" % folder)
    return b.get("object") or b["housing"]


def analyse_run(folder):
    run = _load(os.path.join(folder, "run.json"))
    box = object_box(folder, run)
    b = 0.0   # object was set straight ahead; LiDAR looks +/- LIDAR_HALF_DEG around straight ahead
    rows = []
    for scan_path in sorted(glob.glob(os.path.join(folder, "scan_*.npy"))):
        n = int(os.path.basename(scan_path)[5:10])
        dpath = os.path.join(folder, "depth_%05d.png" % n)
        if not os.path.exists(dpath):
            continue
        dm = np.array(Image.open(dpath))
        lid = lidar_distance(np.load(scan_path), b)
        dh, ch = depth_distance(dm, box)
        fused = fuse(lid, dh)
        rows.append(dict(run=os.path.basename(folder), label=run.get("label", ""), tape_m=run["tape_m"],
                         pitch_deg=run.get("pitch_deg", 0.0), roll_deg=run.get("roll_deg", 0.0), img=n, bearing_deg=round(b, 2),
                         lidar_m=lid, depth_m=dh, fused_m=fused,
                         depth_col=ch, colour_col=(box[0] + box[2]) / 2))
    return rows


def med(v):
    v = [x for x in v if x is not None]
    return (round(float(np.median(v)), 3), round(float(np.std(v)) * 100, 1), len(v)) if v else (None, None, 0)


def main(data_dir, out="results"):
    os.makedirs(out, exist_ok=True)
    rows = []
    for d in sorted(glob.glob(os.path.join(data_dir, "run_*"))):
        rows += analyse_run(d)
    with open(os.path.join(out, "results.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    summary = []
    for run in sorted({r["run"] for r in rows}, key=lambda k: (next(r["tape_m"] for r in rows if r["run"] == k), k)):
        R = [r for r in rows if r["run"] == run]
        tape = R[0]["tape_m"]
        L, D, F = med([r["lidar_m"] for r in R]), med([r["depth_m"] for r in R]), med([r["fused_m"] for r in R])
        pairs = [(r["lidar_m"], r["depth_m"]) for r in R if r["lidar_m"] is not None and r["depth_m"] is not None]
        gap = med([d - l for l, d in pairs])[0]
        shift = med([r["depth_col"] - r["colour_col"] for r in R if r["depth_col"] is not None])[0]
        cm = lambda v: None if v is None else round(100 * (v - tape), 1)
        summary.append(dict(
            run=run, label=R[0]["label"], tape_m=tape, tape_ft=round(tape / 0.3048, 1),
            pitch_deg=R[0]["pitch_deg"], roll_deg=R[0]["roll_deg"], pictures=len(R),
            lidar_seen_pct=round(100 * L[2] / len(R)), lidar_m=L[0], lidar_minus_tape_cm=cm(L[0]), lidar_wobble_cm=L[1],
            depth_seen_pct=round(100 * D[2] / len(R)), depth_m=D[0], depth_minus_tape_cm=cm(D[0]), depth_wobble_cm=D[1],
            fused_m=F[0], fused_minus_tape_cm=cm(F[0]),
            depth_minus_lidar_cm=None if gap is None else round(100 * gap, 1),
            agree_within_10cm_pct=round(100 * sum(abs(d - l) <= AGREE_M for l, d in pairs) / len(pairs)) if pairs else None,
            depth_vs_colour_shift_px=None if shift is None else round(shift)))
    with open(os.path.join(out, "summary.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(summary[0])); w.writeheader(); w.writerows(summary)
    for s in summary:
        print(s)
    plots(summary, out)


def plots(S, out="results"):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "serif", "font.size": 10})
    sets = (("lidar", "LiDAR", "tab:orange", "o"), ("depth", "Depth camera", "tab:blue", "s"))
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    ax.plot([0, 4.6], [0, 4.6], "k--", lw=1, label="reading = tape")
    for k, lab, c, mk in sets:
        xs = [s["tape_m"] for s in S if s[k + "_m"] is not None]
        ax.plot(xs, [s[k + "_m"] for s in S if s[k + "_m"] is not None], mk + "-", color=c, label=lab)
    ax.set_xlabel("Tape distance (m)"); ax.set_ylabel("Sensor reading (m), median of each 30 s recording"); ax.grid(alpha=.3); ax.legend()
    fig.tight_layout(); fig.savefig(os.path.join(out, "fig_reading_vs_tape.png"), dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.5, 4))
    for k, lab, c, mk in sets:
        xs = [s["tape_m"] for s in S if s[k + "_minus_tape_cm"] is not None and abs(s[k + "_minus_tape_cm"]) < 100]
        ax.plot(xs, [s[k + "_minus_tape_cm"] for s in S if s[k + "_minus_tape_cm"] is not None and abs(s[k + "_minus_tape_cm"]) < 100], mk + "-", color=c, label=lab)
    ax.axhline(0, color="k", lw=1); ax.set_xlabel("Tape distance (m)"); ax.set_ylabel("Reading minus tape (cm)")
    ax.set_title("Marks where a sensor was more than 1 m off are left out (see Table 3)", fontsize=9)
    ax.grid(alpha=.3); ax.legend(); fig.tight_layout(); fig.savefig(os.path.join(out, "fig_difference.png"), dpi=150); plt.close(fig)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/sweep_2026-11-02", sys.argv[2] if len(sys.argv) > 2 else "results")
