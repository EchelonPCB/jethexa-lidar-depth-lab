#!/usr/bin/env python3
"""Figures from the recorded sweep: real camera pictures, depth pictures and LiDAR scans.
Run from the example folder, after fuse_compare.py:   python scripts/make_figures.py [data folder]   -> results/fig_*.png"""
import csv, glob, json, os, sys
import numpy as np
from PIL import Image
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Wedge
from fuse_compare import lidar_distance, depth_distance, object_box, SEARCH_PX, LIDAR_HALF_DEG

plt.rcParams.update({"font.family": "serif", "font.size": 10})
D = sys.argv[1] if len(sys.argv) > 1 else "data/sweep_2026-11-02"
RUNS = sorted(glob.glob(os.path.join(D, "run_*")), key=lambda d: json.load(open(d + "/run.json"))["tape_m"])
PIC = 10   # set shown for every mark (set 10 is in both the full data and the sample)
tape = lambda r: json.load(open(r + "/run.json"))["tape_m"]
name = lambda t: "%.0f ft (%.2f m)" % (t / 0.3048, t)
box = lambda r: object_box(r, json.load(open(r + "/run.json")))
depth = lambda r, n=PIC: np.array(Image.open("%s/depth_%05d.png" % (r, n)))

# Figure: colour pictures with the marked object
fig, ax = plt.subplots(2, 4, figsize=(11, 4.6))
for a, r in zip(ax.flat, RUNS):
    a.imshow(Image.open("%s/img_%05d.jpg" % (r, PIC)))
    x0, y0, x1, y1 = box(r)
    a.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="yellow", lw=1.5))
    a.set_title(name(tape(r))); a.axis("off")
fig.tight_layout(); fig.savefig("results/fig_camera_grid.png", dpi=150); plt.close(fig)

# Figure: depth pictures at the same moment, with the search window
fig, ax = plt.subplots(2, 4, figsize=(11, 5))
for a, r in zip(ax.flat, RUNS):
    dm = depth(r); show = dm.astype(float) / 1000; show[show == 0] = np.nan
    im = a.imshow(show, cmap="turbo", vmin=0, vmax=8)
    x0, y0, x1, y1 = (v / 2 for v in box(r))
    a.add_patch(Rectangle((x0 - SEARCH_PX, y0 - SEARCH_PX / 2), x1 - x0 + 2 * SEARCH_PX, y1 - y0 + SEARCH_PX, fill=False, ec="k", lw=1.2))
    d, _ = depth_distance(dm, box(r))
    a.set_title("%s\nreading: %s" % (name(tape(r)), "none" if d is None else "%.2f m" % d), fontsize=9)
    a.axis("off")
fig.colorbar(im, ax=ax, shrink=0.8, label="distance (m); white = no reading")
fig.savefig("results/fig_depth_grid.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# Figure: LiDAR scan from above at 6 ft and 10 ft
fig, ax = plt.subplots(1, 2, figsize=(10, 5))
for a, r in zip(ax, [r for r in RUNS if round(tape(r), 2) in (1.83, 3.05)]):
    s = np.load("%s/scan_%05d.npy" % (r, PIC)); ok = s[1] > 0.05
    th, rr = np.radians(s[0][ok]), s[1][ok]
    a.scatter(-rr * np.sin(th), rr * np.cos(th), s=3, c="0.35", label="LiDAR echoes")
    a.add_patch(Wedge((0, 0), 6, 90 - LIDAR_HALF_DEG, 90 + LIDAR_HALF_DEG, color="tab:orange", alpha=.25, label="search window ±%g°" % LIDAR_HALF_DEG))
    L = lidar_distance(s, 0.0)
    a.plot(0, L, "o", color="tab:orange", ms=9, label="LiDAR reading %.2f m" % L)
    a.axhline(tape(r), color="k", ls="--", lw=1, label="tape %.2f m" % tape(r))
    a.plot(0, 0, "k^", ms=10, label="robot, facing up")
    a.set_xlim(-3, 3); a.set_ylim(-1, 5); a.set_aspect("equal"); a.grid(alpha=.3)
    a.set_xlabel("left (-) / right (+), m"); a.set_ylabel("ahead, m"); a.set_title(name(tape(r)))
    a.legend(loc="lower right", fontsize=7.5)
fig.tight_layout(); fig.savefig("results/fig_lidar_topdown.png", dpi=150); plt.close(fig)

# Figure: what the depth window contains at 6 ft and 10 ft
fig, ax = plt.subplots(1, 2, figsize=(10, 3.5))
for a, r in zip(ax, [r for r in RUNS if round(tape(r), 2) in (1.83, 3.05)]):
    dm = depth(r); x0, y0, x1, y1 = (int(v / 2) for v in box(r))
    p = dm[max(y0 - SEARCH_PX // 2, 0):y1 + SEARCH_PX // 2, max(x0 - SEARCH_PX, 0):x1 + SEARCH_PX].ravel() / 1000
    blank = int((p == 0).sum()); p = p[p > 0]
    a.hist(p, bins=np.arange(0, 8.2, 0.1), color="tab:blue")
    a.axvline(tape(r), color="k", ls="--", label="tape %.2f m" % tape(r))
    a.set_title("%s: %d pixels in window, %d blank" % (name(tape(r)), p.size + blank, blank), fontsize=9)
    a.set_xlabel("pixel distance (m)"); a.set_ylabel("pixels"); a.legend()
fig.tight_layout(); fig.savefig("results/fig_depth_hist.png", dpi=150); plt.close(fig)

# Figure: every picture, both sensors, at 8 ft and 10 ft
rows = list(csv.DictReader(open("results/results.csv")))
fig, ax = plt.subplots(1, 2, figsize=(10, 3.5))
for a, t in zip(ax, ("2.438", "3.048")):
    R = [r for r in rows if r["tape_m"] == t]
    f = lambda k: [float(r[k]) if r[k] else np.nan for r in R]
    a.plot(f("lidar_m"), ".", color="tab:orange", label="LiDAR")
    a.plot(f("depth_m"), ".", color="tab:blue", label="Depth camera")
    a.axhline(float(t), color="k", ls="--", label="tape")
    a.set_ylim(0, 8.2); a.set_xlabel("recorded picture number (30 s recording)"); a.set_ylabel("distance (m)")
    a.set_title(name(float(t))); a.grid(alpha=.3); a.legend(fontsize=8)
fig.tight_layout(); fig.savefig("results/fig_per_picture.png", dpi=150); plt.close(fig)
print("figures written")

# Appendix figures: full-size colour + depth picture for every mark (one file per mark)
for r in RUNS:
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.9))
    ax[0].imshow(Image.open("%s/img_%05d.jpg" % (r, PIC)))
    x0, y0, x1, y1 = box(r)
    ax[0].add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="yellow", lw=1.5))
    ax[0].set_title("colour camera"); ax[0].axis("off")
    dm = depth(r); show = dm.astype(float) / 1000; show[show == 0] = np.nan
    im = ax[1].imshow(show, cmap="turbo", vmin=0, vmax=8); ax[1].set_title("depth camera (same moment)"); ax[1].axis("off")
    fig.colorbar(im, ax=ax[1], shrink=0.85, label="m; white = no reading")
    s = np.load("%s/scan_%05d.npy" % (r, PIC)); L = lidar_distance(s, 0.0); d, _ = depth_distance(dm, box(r))
    fig.suptitle("%s   |   LiDAR %s   |   depth %s" % (name(tape(r)), "%.2f m" % L if L else "none", "%.2f m" % d if d else "none"))
    fig.tight_layout(); fig.savefig("results/fig_pair_%.2fm.png" % tape(r), dpi=130); plt.close(fig)
print("pair figures written")
