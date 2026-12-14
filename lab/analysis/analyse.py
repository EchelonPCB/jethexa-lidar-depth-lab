#!/usr/bin/env python3
"""Turn YOUR recordings into tables and graphs for your report.

Usage:   python analysis/analyse.py my_data my_results          (4_collect_and_analyse.sh runs this for you)

For every recording (my_data/run_*), the LiDAR and depth readings are worked out again from the saved raw data
(LiDAR scans and depth pictures) with the rules in robot/measure.py and the object box saved with that recording.
So if you change a setting in robot/measure.py, running this again shows you the effect (say so in your report).

Writes into my_results/:
  summary.csv            one line per recording: label, tape, tilt, both readings (median), each minus the tape,
                         wobble (spread), how often each sensor saw the object, how often they agree, fused reading
  all_sets.csv           one line per saved moment of every recording
  fig_reading_vs_tape.png     level recordings: each sensor's reading against your tape distance
  fig_error_vs_tape.png       level recordings: reading minus tape (cm)
  fig_depth_minus_lidar.png   every recording: how far apart the two sensors are (cm), with its spread
  fig_seen_agree.png          every recording: % of moments each sensor saw the object, % they agreed
  fig_tilt.png                (only if you recorded tilted runs) reading minus tape against pitch / roll
  runs/<run>.png              one page per recording: colour + depth picture, LiDAR from above, readings over time
"""
import csv, glob, json, os, sys
import numpy as np
from PIL import Image
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Wedge

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "robot"))
import measure  # noqa: E402

plt.rcParams.update({"font.size": 10})
LIDAR_C, DEPTH_C = "tab:orange", "tab:blue"


def load_run(folder):
    with open(os.path.join(folder, "run.json")) as fh:
        info = json.load(fh)
    box = info["box"]
    b = measure.bearing_deg(box)
    rows = []
    for sp in sorted(glob.glob(os.path.join(folder, "scan_*.npy"))):
        n = int(os.path.basename(sp)[5:10])
        dp = os.path.join(folder, "depth_%05d.png" % n)
        if not os.path.exists(dp):
            continue
        lid = measure.lidar_distance(np.load(sp), b)
        dep, valid = measure.depth_distance(np.array(Image.open(dp)), box)
        rows.append(dict(run=os.path.basename(folder), label=info.get("label", ""), tape_m=info["tape_m"],
                         pitch_deg=tilt(info)[0], roll_deg=tilt(info)[1], n=n,
                         lidar_m=lid, depth_m=dep, fused_m=measure.fuse(lid, dep),
                         depth_minus_lidar_cm=None if lid is None or dep is None else 100 * (dep - lid)))
    return info, rows


def tilt(info):
    """(pitch, roll, source): the IMU's median tilt over the recording if it sent data, otherwise what was typed."""
    if info.get("imu_pitch_deg") is not None:
        return round(info["imu_pitch_deg"], 1), round(info["imu_roll_deg"], 1), "imu"
    return info.get("pitch_deg", 0) or 0, info.get("roll_deg", 0) or 0, "typed"


def is_level(s):
    return abs(s["pitch_deg"]) < measure.LEVEL_DEG and abs(s["roll_deg"]) < measure.LEVEL_DEG


def stat(v):
    v = np.array([x for x in v if x is not None], float)
    return (float(np.median(v)), float(np.std(v))) if v.size else (None, None)


def r3(v, k=3):
    return None if v is None else round(v, k)


def summarise(info, rows, folder):
    t = info["tape_m"]; n = len(rows)
    L, Ls = stat([r["lidar_m"] for r in rows]); D, Ds = stat([r["depth_m"] for r in rows]); F, _ = stat([r["fused_m"] for r in rows])
    G, Gs = stat([r["depth_minus_lidar_cm"] for r in rows])
    both = [r for r in rows if r["depth_minus_lidar_cm"] is not None]
    return dict(run=os.path.basename(folder), label=info.get("label", ""), tape_m=t, tape_ft=round(t / 0.3048, 2),
                pitch_deg=tilt(info)[0], roll_deg=tilt(info)[1], tilt_from=tilt(info)[2],
                typed_pitch_deg=info.get("pitch_deg", 0), typed_roll_deg=info.get("roll_deg", 0), note=info.get("note", ""), sets=n,
                lidar_seen_pct=round(100 * sum(r["lidar_m"] is not None for r in rows) / n) if n else 0,
                lidar_m=r3(L), lidar_minus_tape_cm=r3(None if L is None else 100 * (L - t), 1), lidar_spread_cm=r3(None if Ls is None else 100 * Ls, 1),
                depth_seen_pct=round(100 * sum(r["depth_m"] is not None for r in rows) / n) if n else 0,
                depth_m=r3(D), depth_minus_tape_cm=r3(None if D is None else 100 * (D - t), 1), depth_spread_cm=r3(None if Ds is None else 100 * Ds, 1),
                depth_minus_lidar_cm=r3(G, 1), depth_minus_lidar_spread_cm=r3(Gs, 1),
                agree_pct=round(100 * sum(abs(r["depth_minus_lidar_cm"]) <= 100 * measure.AGREE_M for r in both) / len(both)) if both else None,
                fused_m=r3(F), fused_minus_tape_cm=r3(None if F is None else 100 * (F - t), 1))


def run_page(folder, info, rows, out):
    imgs = sorted(glob.glob(os.path.join(folder, "img_*.jpg")))
    if not imgs:
        return
    mid = imgs[len(imgs) // 2]; n = int(os.path.basename(mid)[4:9]); box = info["box"]; b = measure.bearing_deg(box)
    fig = plt.figure(figsize=(14, 7.5)); g = fig.add_gridspec(2, 3, height_ratios=[1.15, 1])
    a = fig.add_subplot(g[0, 0]); a.imshow(Image.open(mid)); a.axis("off"); a.set_title("colour camera (yellow = your box)")
    a.add_patch(Rectangle((box[0], box[1]), box[2] - box[0], box[3] - box[1], fill=False, ec="yellow", lw=2))
    a = fig.add_subplot(g[0, 1]); dm = np.array(Image.open(os.path.join(folder, "depth_%05d.png" % n))).astype(float) / 1000
    dm[dm == 0] = np.nan; im = a.imshow(dm, cmap="turbo", vmin=0, vmax=8); a.axis("off"); a.set_title("depth camera (white = no reading)")
    x0, y0, x1, y1 = measure.depth_window(box)
    a.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="k", lw=1.2)); fig.colorbar(im, ax=a, shrink=0.8, label="m")
    a = fig.add_subplot(g[0, 2]); s = np.load(os.path.join(folder, "scan_%05d.npy" % n)); ok = s[1] > 0.05
    th, rr = np.radians(s[0][ok]), s[1][ok]
    a.scatter(-rr * np.sin(th), rr * np.cos(th), s=3, c="0.35")
    lim = max(3.0, info["tape_m"] + 1.0)
    a.add_patch(Wedge((0, 0), lim * 1.5, 90 + b - measure.LIDAR_HALF_DEG, 90 + b + measure.LIDAR_HALF_DEG, color=LIDAR_C, alpha=.25))
    a.axhline(info["tape_m"], color="k", ls="--", lw=1); a.plot(0, 0, "k^", ms=9)
    a.set_xlim(-lim / 2, lim / 2); a.set_ylim(-0.5, lim); a.set_aspect("equal"); a.grid(alpha=.3)
    a.set_title("LiDAR from above (dashed = your tape)"); a.set_xlabel("left (-) / right (+), m")
    a = fig.add_subplot(g[1, :])
    f = lambda k: [np.nan if r[k] is None else r[k] for r in rows]
    a.plot(f("lidar_m"), ".", color=LIDAR_C, label="LiDAR"); a.plot(f("depth_m"), ".", color=DEPTH_C, label="depth camera")
    a.axhline(info["tape_m"], color="k", ls="--", label="tape")
    a.set_xlabel("saved moment number"); a.set_ylabel("distance (m)"); a.grid(alpha=.3); a.legend()
    fig.suptitle("%s | tape %.3f m | pitch %+g deg, roll %+g deg | %s" % (info.get("label", ""), info["tape_m"], tilt(info)[0],
                 tilt(info)[1], info.get("note", "")))
    fig.tight_layout(); fig.savefig(os.path.join(out, "runs", os.path.basename(folder) + ".png"), dpi=100); plt.close(fig)


def graphs(S, out):
    level = sorted([s for s in S if is_level(s)], key=lambda s: s["tape_m"])
    if level:
        fig, a = plt.subplots(figsize=(6.5, 4.5)); top = max(s["tape_m"] for s in level) + 0.5
        a.plot([0, top], [0, top], "k--", lw=1, label="reading = tape")
        for k, lab, c, m in (("lidar_m", "LiDAR", LIDAR_C, "o"), ("depth_m", "Depth camera", DEPTH_C, "s")):
            p = [(s["tape_m"], s[k]) for s in level if s[k] is not None]
            if p: a.plot(*zip(*p), m, color=c, label=lab)
        a.set_xlabel("your tape distance (m)"); a.set_ylabel("sensor reading (m, median)"); a.grid(alpha=.3); a.legend()
        a.set_title("Level recordings"); fig.tight_layout(); fig.savefig(os.path.join(out, "fig_reading_vs_tape.png"), dpi=140); plt.close(fig)
        fig, a = plt.subplots(figsize=(6.5, 4))
        for k, lab, c, m in (("lidar_minus_tape_cm", "LiDAR", LIDAR_C, "o"), ("depth_minus_tape_cm", "Depth camera", DEPTH_C, "s")):
            p = [(s["tape_m"], s[k]) for s in level if s[k] is not None]
            if p: a.plot(*zip(*p), m, color=c, label=lab)
        a.axhline(0, color="k", lw=1); a.set_xlabel("your tape distance (m)"); a.set_ylabel("reading minus tape (cm)")
        a.grid(alpha=.3); a.legend(); a.set_title("Level recordings"); fig.tight_layout(); fig.savefig(os.path.join(out, "fig_error_vs_tape.png"), dpi=140); plt.close(fig)
    labs = [s["label"] for s in S]; x = np.arange(len(S))
    fig, a = plt.subplots(figsize=(max(6.5, 0.6 * len(S) + 2), 4))
    a.bar(x, [s["depth_minus_lidar_cm"] or 0 for s in S], yerr=[s["depth_minus_lidar_spread_cm"] or 0 for s in S], color="0.55")
    for i, s in enumerate(S):
        if s["depth_minus_lidar_cm"] is None: a.text(i, 0, "no pair", ha="center", va="bottom", fontsize=8)
    a.axhline(0, color="k", lw=1); a.axhspan(-100 * measure.AGREE_M, 100 * measure.AGREE_M, color="tab:green", alpha=.12, label="agree zone")
    a.set_xticks(x); a.set_xticklabels(labs, rotation=45, ha="right"); a.set_ylabel("depth minus LiDAR (cm)"); a.legend()
    fig.tight_layout(); fig.savefig(os.path.join(out, "fig_depth_minus_lidar.png"), dpi=140); plt.close(fig)
    fig, a = plt.subplots(figsize=(max(6.5, 0.6 * len(S) + 2), 4))
    a.bar(x - .27, [s["lidar_seen_pct"] for s in S], .27, color=LIDAR_C, label="LiDAR saw it")
    a.bar(x, [s["depth_seen_pct"] for s in S], .27, color=DEPTH_C, label="depth saw it")
    a.bar(x + .27, [s["agree_pct"] or 0 for s in S], .27, color="tab:green", label="they agree")
    a.set_xticks(x); a.set_xticklabels(labs, rotation=45, ha="right"); a.set_ylabel("% of saved moments"); a.set_ylim(0, 105); a.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(out, "fig_seen_agree.png"), dpi=140); plt.close(fig)
    tilted = [s for s in S if not is_level(s)]
    if tilted:
        fig, ax = plt.subplots(1, 2, figsize=(11, 4))
        for a, key in zip(ax, ("pitch_deg", "roll_deg")):
            for tape in sorted({s["tape_m"] for s in S}):
                grp = sorted([s for s in S if s["tape_m"] == tape and (abs(s[key]) >= measure.LEVEL_DEG or is_level(s))], key=lambda s: s[key])
                for k, c, m in (("lidar_minus_tape_cm", LIDAR_C, "o-"), ("depth_minus_tape_cm", DEPTH_C, "s--")):
                    p = [(s[key], s[k]) for s in grp if s[k] is not None]
                    if len(p) >= 1: a.plot(*zip(*p), m, color=c, alpha=.8, label="%s %.2f m" % ("LiDAR" if "lidar" in k else "depth", tape))
            a.axhline(0, color="k", lw=1); a.set_xlabel(key.replace("_deg", " (deg)")); a.set_ylabel("reading minus tape (cm)"); a.grid(alpha=.3)
            if any(abs(s[key]) >= measure.LEVEL_DEG for s in S):
                a.legend(fontsize=7)
            else:
                a.text(0.5, 0.5, "no recordings with %s" % key.replace("_deg", ""), transform=a.transAxes, ha="center", color="0.4")
        fig.suptitle("Effect of tilt (level runs at the same distance included at 0 deg)")
        fig.tight_layout(); fig.savefig(os.path.join(out, "fig_tilt.png"), dpi=140); plt.close(fig)


def main(data, out):
    runs = sorted(d for d in glob.glob(os.path.join(data, "run_*")) if os.path.exists(os.path.join(d, "run.json")))
    if not runs:
        sys.exit("No recordings in %s yet. Record some positions first (dashboard Record button or 3_record.sh)." % data)
    os.makedirs(os.path.join(out, "runs"), exist_ok=True)
    S, allrows = [], []
    for d in runs:
        info, rows = load_run(d)
        if not rows:
            print("skipped (no saved moments):", os.path.basename(d)); continue
        S.append(summarise(info, rows, d)); allrows += rows
        run_page(d, info, rows, out)
    S.sort(key=lambda s: (s["tape_m"], s["pitch_deg"], s["roll_deg"], s["run"]))
    for name, data_rows in (("summary.csv", S), ("all_sets.csv", allrows)):
        with open(os.path.join(out, name), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(data_rows[0])); w.writeheader(); w.writerows(data_rows)
    graphs(S, out)
    print("%d recordings analysed -> %s/summary.csv, all_sets.csv, fig_*.png, runs/*.png" % (len(S), out))
    print("%-28s %7s %6s %6s | %8s %8s | %8s %6s" % ("label", "tape m", "pitch", "roll", "LiDAR m", "depth m", "d-L cm", "agree"))
    for s in S:
        f = lambda v, p: "-" if v is None else p % v
        print("%-28s %7.3f %6g %6g | %8s %8s | %8s %6s" % (s["label"][:28], s["tape_m"], s["pitch_deg"], s["roll_deg"],
              f(s["lidar_m"], "%.3f"), f(s["depth_m"], "%.3f"), f(s["depth_minus_lidar_cm"], "%+.1f"), f(s["agree_pct"], "%d%%")))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "my_data", sys.argv[2] if len(sys.argv) > 2 else "my_results")
