#!/usr/bin/env python3
"""Checks the kit on MADE-UP data where the right answer is known (no robot, no ROS needed).
Run from the kit folder:   .venv/bin/python tests/test_kit.py      (step 4 sets up .venv)

- measuring rules (robot/measure.py): normal cases and edge cases
- the analysis (analysis/analyse.py): builds fake recordings with a known object distance and checks the tables
"""
import csv, json, math, os, shutil, subprocess, sys, tempfile, unittest, warnings
import numpy as np
from PIL import Image

warnings.simplefilter("ignore", ResourceWarning)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "robot"))
import measure as m  # noqa: E402

ANG = np.linspace(-180, 180, 756, endpoint=False).astype(np.float32)


def scan(spans):
    """Fake LiDAR scan. spans = [(from_deg, to_deg, range_m), ...]; everything else = no echo."""
    r = np.zeros(756, np.float32)
    for a0, a1, d in spans:
        r[(ANG >= a0) & (ANG <= a1)] = d
    return np.vstack([ANG, r])


def depth(background_mm=0, rect=None, value_mm=0):
    """Fake 240x320 depth picture; rect = (y0, y1, x0, x1) set to value_mm."""
    d = np.full((240, 320), background_mm, np.uint16)
    if rect:
        y0, y1, x0, x1 = rect
        d[y0:y1, x0:x1] = value_mm
    return d


BOX = [290, 190, 350, 290]          # centred box in colour pixels -> depth rows 95-145, cols 145-175


class Bearing(unittest.TestCase):
    def test_centre_is_straight_ahead(self):
        self.assertAlmostEqual(m.bearing_deg([300, 0, 340, 10]), 0.0)

    def test_left_is_positive(self):
        self.assertGreater(m.bearing_deg([0, 0, 40, 10]), 0)
        self.assertAlmostEqual(m.bearing_deg([0, 0, 40, 10]), math.degrees(math.atan(300 / m.FX)), places=6)


class Lidar(unittest.TestCase):
    def test_object_in_front_of_wall(self):
        self.assertAlmostEqual(m.lidar_distance(scan([(-10, 10, 5.0), (-2, 2, 1.5)]), 0.0), 1.5, places=4)

    def test_no_echo(self):
        self.assertIsNone(m.lidar_distance(scan([]), 0.0))

    def test_one_stray_beam_ignored(self):
        s = scan([]); s[1][378] = 0.8
        self.assertIsNone(m.lidar_distance(s, 0.0))

    def test_object_outside_window(self):
        self.assertIsNone(m.lidar_distance(scan([(30, 40, 1.0)]), 0.0))

    def test_window_follows_bearing(self):
        self.assertAlmostEqual(m.lidar_distance(scan([(28, 32, 2.0)]), 30.0), 2.0, places=4)

    def test_across_the_180_seam(self):
        self.assertAlmostEqual(m.lidar_distance(scan([(176, 180, 3.0)]), 179.0), 3.0, places=4)

    def test_own_body_ignored(self):
        self.assertIsNone(m.lidar_distance(scan([(-3, 3, 0.03)]), 0.0))


class Depth(unittest.TestCase):
    def test_blank(self):
        self.assertIsNone(m.depth_distance(depth(0), BOX)[0])

    def test_wall_only(self):
        self.assertAlmostEqual(m.depth_distance(depth(6000), BOX)[0], 6.0, places=3)

    def test_object_in_front_of_wall(self):
        d, valid = m.depth_distance(depth(6000, (100, 140, 150, 170), 1250), BOX)
        self.assertAlmostEqual(d, 1.25, places=3); self.assertEqual(valid, 1.0)

    def test_too_few_pixels_gives_the_wall(self):
        self.assertAlmostEqual(m.depth_distance(depth(6000, (100, 103, 150, 155), 1250), BOX)[0], 6.0, places=3)

    def test_too_close_ignored(self):
        self.assertIsNone(m.depth_distance(depth(0, (100, 140, 150, 170), 200), BOX)[0])

    def test_too_far_ignored(self):
        self.assertIsNone(m.depth_distance(depth(9000), BOX)[0])

    def test_nearer_thing_at_box_edge_does_not_steal_reading(self):
        # seen live 2026-12-07: box face 1.57 m fills the box, a bin at 1.21 m pokes into its right edge
        d = depth(6000, (95, 145, 145, 175), 1570); d[95:145, 168:175] = 1210
        self.assertAlmostEqual(m.depth_distance(d, BOX)[0], 1.57, places=3)

    def test_box_mostly_wall_gives_the_wall(self):
        # object only clips the box edge: the wall is the biggest surface, so draw the box ON the object
        self.assertAlmostEqual(m.depth_distance(depth(6000, (100, 140, 132, 152), 2000), BOX)[0], 6.0, places=3)

    def test_box_at_picture_corner(self):
        self.assertAlmostEqual(m.depth_distance(depth(3000), [0, 0, 20, 20])[0], 3.0, places=3)
        self.assertAlmostEqual(m.depth_distance(depth(3000), [620, 460, 639, 479])[0], 3.0, places=3)


class Fuse(unittest.TestCase):
    def test_rules(self):
        self.assertAlmostEqual(m.fuse(2.00, 2.06), 2.03)
        self.assertEqual(m.fuse(1.0, 4.0), 1.0)
        self.assertEqual(m.fuse(None, 1.2), 1.2)
        self.assertEqual(m.fuse(1.2, None), 1.2)
        self.assertIsNone(m.fuse(None, None))


def fake_run(folder, label, tape, lidar_m, depth_m, pitch=0.0, n=12, lidar_noise=0.004, seed=0):
    """A fake recording in the dashboard's format: object straight ahead, wall at 6 m behind it."""
    rng = np.random.default_rng(seed)
    os.makedirs(folder)
    for i in range(n):
        L = None if lidar_m is None else lidar_m + rng.normal(0, lidar_noise)
        np.save(os.path.join(folder, "scan_%05d.npy" % i), scan([(-15, 15, 6.0)] + ([(-3, 3, L)] if L else [])))
        D = 0 if depth_m is None else int(round(depth_m * 1000))
        Image.fromarray(depth(6000, (100, 140, 150, 170), D) if D else depth(6000)).save(os.path.join(folder, "depth_%05d.png" % i))
        Image.fromarray(np.full((480, 640, 3), 128, np.uint8)).save(os.path.join(folder, "img_%05d.jpg" % i))
    with open(os.path.join(folder, "run.json"), "w") as fh:
        json.dump(dict(label=label, tape_m=tape, pitch_deg=pitch, roll_deg=0, note="fake", box=BOX, sets_saved=n), fh)


class ImuTilt(unittest.TestCase):
    def q(self, axis, deg):          # quaternion for a rotation about ROS axis x or y
        h = math.radians(deg) / 2
        return (math.sin(h), 0, 0, math.cos(h)) if axis == "x" else (0, math.sin(h), 0, math.cos(h))

    def test_level(self):
        p, r = m.imu_tilt(0, 0, 0, 1); self.assertAlmostEqual(p, 0); self.assertAlmostEqual(r, 0)

    def test_nose_up_is_positive_pitch(self):
        # ROS: + rotation about y (left) tips the nose DOWN, so nose up 5 deg = -5 deg about y
        p, r = m.imu_tilt(*self.q("y", -5)); self.assertAlmostEqual(p, 5, places=6); self.assertAlmostEqual(r, 0, places=6)

    def test_left_up_is_positive_roll(self):
        p, r = m.imu_tilt(*self.q("x", 3)); self.assertAlmostEqual(r, 3, places=6); self.assertAlmostEqual(p, 0, places=6)


class Analysis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        data = os.path.join(cls.tmp, "my_data")
        fake_run(os.path.join(data, "run_a_1m"), "1m_level", 1.0, 1.10, 1.12)
        fake_run(os.path.join(data, "run_b_2m"), "2m_level", 2.0, 2.10, 2.30)
        fake_run(os.path.join(data, "run_c_2m_tilt"), "2m_noseup4", 2.0, None, 2.11, pitch=4.0)
        fake_run(os.path.join(data, "run_d_imu"), "1m_imu", 1.0, 1.10, 1.12, pitch=9.9)   # typed 9.9, IMU says 2.5
        j = os.path.join(data, "run_d_imu", "run.json")
        with open(j) as fh:
            info = json.load(fh)
        info.update(imu_pitch_deg=2.5, imu_roll_deg=-0.4, imu_sets=info["sets_saved"])
        with open(j, "w") as fh:
            json.dump(info, fh)
        cls.out = os.path.join(cls.tmp, "my_results")
        p = subprocess.run([sys.executable, os.path.join(ROOT, "analysis", "analyse.py"), data, cls.out], capture_output=True, text=True)
        cls.log = p.stdout + p.stderr
        assert p.returncode == 0, cls.log
        with open(os.path.join(cls.out, "summary.csv")) as fh:
            cls.S = {r["label"]: r for r in csv.DictReader(fh)}

    def test_imu_tilt_beats_typed_tilt(self):
        r = self.S["1m_imu"]
        self.assertEqual(float(r["pitch_deg"]), 2.5); self.assertEqual(float(r["roll_deg"]), -0.4)
        self.assertEqual(r["tilt_from"], "imu"); self.assertEqual(float(r["typed_pitch_deg"]), 9.9)
        self.assertEqual(self.S["2m_noseup4"]["tilt_from"], "typed")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_known_values(self):
        s = self.S["1m_level"]
        self.assertAlmostEqual(float(s["lidar_m"]), 1.10, delta=0.01)
        self.assertAlmostEqual(float(s["depth_m"]), 1.12, delta=0.002)
        self.assertEqual(s["agree_pct"], "100")
        self.assertAlmostEqual(float(s["depth_minus_tape_cm"]), 12.0, delta=0.2)

    def test_disagreement_detected(self):
        s = self.S["2m_level"]
        self.assertEqual(s["agree_pct"], "0")
        self.assertAlmostEqual(float(s["depth_minus_lidar_cm"]), 20.0, delta=1.5)
        self.assertAlmostEqual(float(s["fused_m"]), 2.10, delta=0.01)          # disagree -> nearer

    def test_lidar_missing_object(self):
        s = self.S["2m_noseup4"]
        self.assertAlmostEqual(float(s["lidar_m"]), 6.0, delta=0.01)            # LiDAR only sees the wall
        self.assertEqual(s["pitch_deg"], "4.0")

    def test_outputs_exist(self):
        for f in ("summary.csv", "all_sets.csv", "fig_reading_vs_tape.png", "fig_error_vs_tape.png",
                  "fig_depth_minus_lidar.png", "fig_seen_agree.png", "fig_tilt.png"):
            self.assertTrue(os.path.exists(os.path.join(self.out, f)), f)
        self.assertEqual(len(os.listdir(os.path.join(self.out, "runs"))), 4)

    def test_empty_data_folder_gives_a_clear_message(self):
        empty = os.path.join(self.tmp, "empty"); os.makedirs(empty)
        p = subprocess.run([sys.executable, os.path.join(ROOT, "analysis", "analyse.py"), empty, os.path.join(self.tmp, "o")],
                           capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0); self.assertIn("No recordings", p.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
