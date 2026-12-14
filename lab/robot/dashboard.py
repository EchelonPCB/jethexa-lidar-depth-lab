#!/usr/bin/env python3
"""Live LiDAR vs depth camera dashboard + recorder. Runs ON THE ROBOT; open it in a laptop browser through an ssh tunnel.

SAFE: it only LISTENS to the LiDAR, the cameras and the IMU (tilt). It never sends anything to the servos or the walking controller.

What it does
  - shows the colour picture, the depth picture and the LiDAR (from above), refreshed a few times per second
  - you drag a box around the object on the colour picture; it then reads the object's distance from BOTH sensors
    (rules in measure.py), shows them side by side, whether they agree, the combined (fused) value and a 60 s graph
  - Record: saves, for each moment (4 per second by default), the LiDAR scan, the depth picture, the colour picture
    and the readings, together with your tape distance, tilt and notes, into  runs/run_<time>_<label>/
  - it holds the colour camera open the whole time it runs (start it ONCE per robot power-on: opening and closing the
    colour camera many times has jammed it before; a robot restart fixes that)

Start:  python3 dashboard.py [--port 8010]          (normally done by 2_open_dashboard.sh on the laptop)
API (used by the page and by 3_record.sh):
  GET  /status.json                      readings, sensor ages, recording state
  POST /box     {"box": [x0, y0, x1, y1]} (colour-picture pixels, 640 x 480)
  POST /record  {"label", "tape_m", "seconds", "pitch_deg", "roll_deg", "note"}
  GET  /runs.json                        recordings saved so far
"""
import argparse, collections, json, os, socketserver, sys, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer

import numpy as np
import cv2
import rospy
from sensor_msgs.msg import Image, Imu, LaserScan

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import measure  # noqa: E402

RUNS = os.path.join(HERE, "runs")
BOX_FILE = os.path.join(HERE, "box.json")
lock = threading.Lock()
S = {"scan": None, "depth": None, "rgb": None, "imu": None,  # imu = (time, (pitch_deg, roll_deg))
                        # (time, data)
     "box": [290, 190, 350, 290], "read": {}, "hist": collections.deque(maxlen=600),
     "rec": None, "last_run": None}


# ---------------- sensors ----------------
def on_scan(m):
    r = np.array(m.ranges, np.float32)
    ang = np.degrees(m.angle_min + np.arange(len(r)) * m.angle_increment).astype(np.float32)
    ang = (ang + 180.0) % 360.0 - 180.0
    r[~np.isfinite(r) | (r < m.range_min) | (r > m.range_max)] = 0.0
    S["scan"] = (time.time(), np.vstack([ang, r]))


def on_imu(m):
    o = m.orientation
    S["imu"] = (time.time(), measure.imu_tilt(o.x, o.y, o.z, o.w))


def on_depth(m):
    if m.encoding == "32FC1":
        d = np.frombuffer(m.data, np.float32).reshape(m.height, m.width) * 1000.0
    elif m.encoding in ("16UC1", "mono16"):
        d = np.frombuffer(m.data, np.uint16).reshape(m.height, m.width).astype(np.float32)
    else:
        return
    d = np.nan_to_num(d[::2, ::2], nan=0.0, posinf=0.0, neginf=0.0)
    S["depth"] = (time.time(), np.clip(d, 0, 65000).astype(np.uint16))


def on_rgb(m):
    a = np.frombuffer(m.data, np.uint8).reshape(m.height, m.width, -1)
    S["rgb"] = (time.time(), np.ascontiguousarray(a if m.encoding.lower().startswith("bgr") else a[:, :, ::-1]))


def age(k):
    v = S[k]
    return None if v is None else round(time.time() - v[0], 2)


# ---------------- readings (about 5 per second) ----------------
def read_now():
    box = list(S["box"])
    b = measure.bearing_deg(box)
    lid = measure.lidar_distance(S["scan"][1], b) if S["scan"] else None
    dep, valid = measure.depth_distance(S["depth"][1], box) if S["depth"] else (None, 0.0)
    both = lid is not None and dep is not None
    return dict(t=time.time(), box=box, bearing_deg=round(b, 2), lidar_m=lid, depth_m=dep,
                depth_valid_frac=round(valid, 3), fused_m=measure.fuse(lid, dep),
                diff_cm=round(100 * (dep - lid), 1) if both else None,
                agree=(abs(dep - lid) <= measure.AGREE_M) if both else None)


def reader():
    while not rospy.is_shutdown():
        try:
            r = read_now()
            with lock:
                S["read"] = r
                S["hist"].append((r["t"], r["lidar_m"], r["depth_m"]))
        except Exception as e:
            S["read"] = {"error": str(e)}
        time.sleep(0.2)


# ---------------- recording ----------------
def settings():
    return {k: getattr(measure, k) for k in ("FX", "CX", "LIDAR_HALF_DEG", "LIDAR_MIN_BEAMS", "DEPTH_MIN_PIX",
                                             "GROUP_M", "SEARCH_PX", "DEPTH_MIN_M", "DEPTH_MAX_M", "AGREE_M")}


def record(job):
    label = "".join(c if c.isalnum() or c in "_-" else "_" for c in job["label"]) or "run"
    run = os.path.join(RUNS, "run_%s_%s" % (time.strftime("%Y%m%d_%H%M%S"), label))
    os.makedirs(run)
    info = dict(job, label=label, box=list(S["box"]), started_robot_clock=time.strftime("%Y-%m-%d %H:%M:%S"),
                started_epoch=time.time(), recorder="LiDAR_vs_Depth_Assignment dashboard.py v1", settings=settings(),
                tape_rule="floor point straight under the camera lens -> front face of the object",
                files="scan_N.npy (2xN: angle deg +left, range m 0=no echo) | depth_N.png (320x240 mm, 0=no reading) | img_N.jpg (640x480) | readings.csv")
    json.dump(info, open(os.path.join(run, "run.json"), "w"), indent=1)
    S["rec"] = dict(run=os.path.basename(run), label=label, saved=0, skipped=0, end=time.time() + job["seconds"])
    csvf = open(os.path.join(run, "readings.csv"), "w")
    csvf.write("n,time_s,bearing_deg,lidar_m,depth_m,fused_m,depth_minus_lidar_cm,agree,imu_pitch_deg,imu_roll_deg\n")
    tilts = []
    t0, n, period = time.time(), 0, 1.0 / float(job.get("rate_hz", 4.0))
    while time.time() < S["rec"]["end"] and not rospy.is_shutdown():
        tick = time.time()
        sc, dp, rg = S["scan"], S["depth"], S["rgb"]
        if sc and dp and rg and max(tick - sc[0], tick - dp[0], tick - rg[0]) <= 0.5:
            np.save(os.path.join(run, "scan_%05d.npy" % n), sc[1])
            cv2.imwrite(os.path.join(run, "depth_%05d.png" % n), dp[1])
            cv2.imwrite(os.path.join(run, "img_%05d.jpg" % n), rg[1], [cv2.IMWRITE_JPEG_QUALITY, 90])
            b = measure.bearing_deg(info["box"])
            lid = measure.lidar_distance(sc[1], b); dep = measure.depth_distance(dp[1], info["box"])[0]
            f = lambda v: "" if v is None else "%.4f" % v
            im = S["imu"]
            tilt = im[1] if im and tick - im[0] <= 0.5 else None      # IMU is optional: blank if it sends nothing
            if tilt: tilts.append(tilt)
            csvf.write("%d,%.2f,%.2f,%s,%s,%s,%s,%s,%s,%s\n" % (n, tick - t0, b, f(lid), f(dep), f(measure.fuse(lid, dep)),
                       "" if lid is None or dep is None else "%.1f" % (100 * (dep - lid)),
                       "" if lid is None or dep is None else int(abs(dep - lid) <= measure.AGREE_M),
                       "" if tilt is None else "%.2f" % tilt[0], "" if tilt is None else "%.2f" % tilt[1]))
            n += 1; S["rec"]["saved"] = n
        else:
            S["rec"]["skipped"] += 1
        time.sleep(max(0.0, period - (time.time() - tick)))
    csvf.close()
    info.update(sets_saved=n, sets_skipped_stale=S["rec"]["skipped"], ended_epoch=time.time(),
                imu_sets=len(tilts),
                imu_pitch_deg=round(float(np.median([t[0] for t in tilts])), 2) if tilts else None,
                imu_roll_deg=round(float(np.median([t[1] for t in tilts])), 2) if tilts else None)
    json.dump(info, open(os.path.join(run, "run.json"), "w"), indent=1)
    S["last_run"] = dict(S["rec"], done=True); S["rec"] = None


# ---------------- pictures for the page ----------------
def jpg(img, q=80):
    return cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes()


def rgb_view():
    if not S["rgb"]:
        return blank("no colour picture yet")
    img = S["rgb"][1].copy()
    x0, y0, x1, y1 = S["box"]
    cv2.rectangle(img, (x0, y0), (x1, y1), (0, 255, 255), 2)
    return jpg(img)


def depth_view():
    if not S["depth"]:
        return blank("no depth picture yet")
    d = S["depth"][1].astype(np.float32) / 1000.0
    v = (np.clip(d / 8.0, 0, 1) * 255).astype(np.uint8)
    img = cv2.applyColorMap(255 - v, cv2.COLORMAP_JET)
    img[d <= 0] = (255, 255, 255)
    x0, y0, x1, y1 = measure.depth_window(S["box"], d.shape)
    cv2.rectangle(img, (x0, y0), (x1, y1), (0, 0, 0), 1)
    return jpg(cv2.resize(img, (640, 480), interpolation=cv2.INTER_NEAREST))


def lidar_view(size=480, span_m=6.0):
    img = np.full((size, size, 3), 255, np.uint8)
    s = size / span_m                                   # pixels per metre; robot at bottom centre, forward = up
    ox, oy = size // 2, size - 30
    for r in range(1, int(span_m) + 1):
        cv2.circle(img, (ox, oy), int(r * s), (225, 225, 225), 1)
        cv2.putText(img, "%d m" % r, (ox + 3, oy - int(r * s) + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (150, 150, 150), 1)
    rd = S["read"] or {}
    b = rd.get("bearing_deg", 0.0)
    for a in (b - measure.LIDAR_HALF_DEG, b + measure.LIDAR_HALF_DEG):
        t = np.radians(a)
        cv2.line(img, (ox, oy), (int(ox - np.sin(t) * span_m * s), int(oy - np.cos(t) * span_m * s)), (80, 160, 255), 1)
    if S["scan"]:
        ang, rng = S["scan"][1]
        ok = rng > 0.05
        t = np.radians(ang[ok]); xs = (ox - np.sin(t) * rng[ok] * s).astype(int); ys = (oy - np.cos(t) * rng[ok] * s).astype(int)
        keep = (xs >= 0) & (xs < size) & (ys >= 0) & (ys < size)
        img[ys[keep], xs[keep]] = (60, 60, 60)
        for x, y in zip(xs[keep], ys[keep]):
            cv2.circle(img, (x, y), 1, (60, 60, 60), -1)
    if rd.get("lidar_m"):
        t = np.radians(b); L = rd["lidar_m"]
        cv2.circle(img, (int(ox - np.sin(t) * L * s), int(oy - np.cos(t) * L * s)), 7, (0, 120, 255), -1)
    cv2.drawMarker(img, (ox, oy), (0, 0, 0), cv2.MARKER_TRIANGLE_UP, 16, 2)
    return jpg(img, 85)


def blank(text):
    img = np.full((480, 640, 3), 235, np.uint8)
    cv2.putText(img, text, (150, 240), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (90, 90, 90), 2)
    return jpg(img)


# ---------------- web server ----------------
def PAGE():
    with open(os.path.join(HERE, "dashboard.html"), "rb") as f:
        return f.read()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, ctype, code=200):
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def js(self, obj, code=200):
        self.send(json.dumps(obj).encode(), "application/json", code)

    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/":
            self.send(PAGE(), "text/html; charset=utf-8")
        elif p == "/rgb.jpg":
            self.send(rgb_view(), "image/jpeg")
        elif p == "/depth.jpg":
            self.send(depth_view(), "image/jpeg")
        elif p == "/lidar.jpg":
            self.send(lidar_view(), "image/jpeg")
        elif p == "/status.json":
            with lock:
                hist = [h for h in S["hist"] if time.time() - h[0] <= 60]
                self.js(dict(read=S["read"], ages=dict(lidar=age("scan"), depth=age("depth"), colour=age("rgb"), imu=age("imu")),
                             imu=None if not S["imu"] else [round(v, 2) for v in S["imu"][1]],
                             rec=S["rec"], last_run=S["last_run"], now=time.time(), agree_m=measure.AGREE_M,
                             hist=[[round(h[0] - time.time(), 2), h[1], h[2]] for h in hist]))
        elif p == "/runs.json":
            out = []
            for d in sorted(os.listdir(RUNS)) if os.path.isdir(RUNS) else []:
                try:
                    j = json.load(open(os.path.join(RUNS, d, "run.json")))
                    out.append(dict(run=d, label=j.get("label"), tape_m=j.get("tape_m"), pitch_deg=j.get("imu_pitch_deg", j.get("pitch_deg")),
                                    roll_deg=j.get("imu_roll_deg", j.get("roll_deg")), sets=j.get("sets_saved")))
                except Exception:
                    pass
            self.js(out)
        else:
            self.send(b"not found", "text/plain", 404)

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except Exception:
            return self.js({"error": "bad JSON"}, 400)
        if self.path == "/box":
            b = [int(v) for v in body.get("box", [])]
            if len(b) != 4:
                return self.js({"error": "box must be [x0, y0, x1, y1]"}, 400)
            x0, x1 = sorted((max(0, min(639, b[0])), max(0, min(639, b[2]))))
            y0, y1 = sorted((max(0, min(479, b[1])), max(0, min(479, b[3]))))
            if x1 - x0 < 4 or y1 - y0 < 4:
                return self.js({"error": "box too small"}, 400)
            S["box"] = [x0, y0, x1, y1]; json.dump(S["box"], open(BOX_FILE, "w"))
            return self.js({"box": S["box"]})
        if self.path == "/record":
            if S["rec"]:
                return self.js({"error": "already recording " + S["rec"]["run"]}, 409)
            try:
                job = dict(label=str(body.get("label", "")).strip(), tape_m=float(body["tape_m"]),
                           seconds=float(body.get("seconds", 30)), pitch_deg=float(body.get("pitch_deg", 0) or 0),
                           roll_deg=float(body.get("roll_deg", 0) or 0), note=str(body.get("note", "")),
                           rate_hz=float(body.get("rate_hz", 4)))
            except (KeyError, ValueError):
                return self.js({"error": "tape_m (metres) is required and must be a number"}, 400)
            if not job["label"]:
                return self.js({"error": "label is required"}, 400)
            if not (0 < job["seconds"] <= 300 and 0.1 <= job["tape_m"] <= 20 and 0.5 <= job["rate_hz"] <= 10):
                return self.js({"error": "seconds 1-300, tape 0.1-20 m, rate 0.5-10 per second"}, 400)
            missing = [k for k in ("lidar", "depth", "colour") if (age({"lidar": "scan", "depth": "depth", "colour": "rgb"}[k]) or 99) > 1.0]
            if missing:
                return self.js({"error": "no fresh data from: " + ", ".join(missing) + " (run 1_start_sensors.sh)"}, 409)
            threading.Thread(target=record, args=(job,), daemon=True).start()
            time.sleep(0.2)
            return self.js({"started": S["rec"]})
        self.js({"error": "unknown"}, 404)


class Server(socketserver.ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8010)
    a = ap.parse_args()
    os.makedirs(RUNS, exist_ok=True)
    if os.path.exists(BOX_FILE):
        try:
            S["box"] = json.load(open(BOX_FILE))
        except Exception:
            pass
    rospy.init_node("assignment_dashboard", anonymous=True, disable_signals=True)
    rospy.Subscriber("/scan", LaserScan, on_scan, queue_size=1)
    rospy.Subscriber("/imu/filtered", Imu, on_imu, queue_size=1)
    rospy.Subscriber("/camera/depth_registered/image_raw", Image, on_depth, queue_size=1, buff_size=2 ** 24)
    rospy.Subscriber("/camera/rgb/image_raw", Image, on_rgb, queue_size=1, buff_size=2 ** 24)   # held open while running
    threading.Thread(target=reader, daemon=True).start()
    print("dashboard on http://127.0.0.1:%d (robot)" % a.port, flush=True)
    Server(("127.0.0.1", a.port), H).serve_forever()


if __name__ == "__main__":
    main()
