#!/usr/bin/env python3
"""Tests for the example (the LiDAR vs depth camera report). Run from the example folder:
    .venv/bin/python tests/test_example.py          (run_example.sh sets up .venv and runs this for you)

1. REPRODUCE
   - full data (data/sweep_2026-11-02, see get_full_data.sh): every number must equal tests/expected_summary.csv,
     which is Table 3 of the report. Skipped if the full data has not been downloaded.
   - sample (data/sample_2026-11-02, every 10th set, in the repository): must equal tests/expected_sample_summary.csv,
     and its LiDAR readings must be within 1 cm of Table 3 (the LiDAR is steady, so 10 sets are enough for it).
2. EDGE CASES: the LiDAR reading, the depth reading and the fusion rule, each on small made-up inputs where the
   right answer is known.
Needs numpy, matplotlib, pillow (no robot, no ROS).
"""
import contextlib, csv, io, json, os, sys, tempfile, unittest, warnings
warnings.simplefilter("ignore", ResourceWarning)
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import fuse_compare as fc  # noqa: E402

FULL = os.path.join(ROOT, "data", "sweep_2026-11-02")
SAMPLE = os.path.join(ROOT, "data", "sample_2026-11-02")


def summarise(data):
    """Run the analysis on a data folder; return its summary.csv rows."""
    out = tempfile.mkdtemp()
    cwd = os.getcwd(); os.chdir(ROOT)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            fc.main(data, out)
    finally:
        os.chdir(cwd)
    with open(os.path.join(out, "summary.csv")) as fh:
        return list(csv.DictReader(fh))


def expected(name):
    with open(os.path.join(ROOT, "tests", name)) as fh:
        return list(csv.DictReader(fh))


def scan(beams):
    """Made-up LiDAR scan: 756 beams all 'no echo', then set {angle_deg: range_m}."""
    ang = np.linspace(-180, 180, 756, endpoint=False).astype(np.float32)
    rng = np.zeros(756, np.float32)
    for a, r in beams.items():
        rng[np.argmin(np.abs(ang - a))] = r
    return np.vstack([ang, rng])


def around(a0, a1, r):
    """Every beam between two angles at one range."""
    ang = np.linspace(-180, 180, 756, endpoint=False)
    return {float(a): r for a in ang if a0 <= a <= a1}


class Reproduce(unittest.TestCase):
    def compare(self, got, want, what):
        self.assertEqual(len(got), len(want), what)
        for g, w in zip(got, want):
            for k in w:
                self.assertEqual(g[k], w[k], "%s, %s: %s is %s, expected %s" % (what, w["label"], k, g[k], w[k]))

    @unittest.skipUnless(os.path.isdir(FULL), "full data not downloaded (zsh get_full_data.sh)")
    def test_full_data_matches_report_table_3(self):
        self.compare(summarise(FULL), expected("expected_summary.csv"), "full data vs Table 3")

    def test_sample_matches_its_expected_table(self):
        self.compare(summarise(SAMPLE), expected("expected_sample_summary.csv"), "sample")

    def test_sample_lidar_within_1_cm_of_report(self):
        table3 = {w["label"]: float(w["lidar_m"]) for w in expected("expected_summary.csv")}
        for g in summarise(SAMPLE):
            self.assertLessEqual(abs(float(g["lidar_m"]) - table3[g["label"]]), 0.01, g["label"])


class LidarReading(unittest.TestCase):
    def test_no_echo_at_all(self):
        self.assertIsNone(fc.lidar_distance(scan({}), 0.0))

    def test_single_stray_beam_is_ignored(self):
        self.assertIsNone(fc.lidar_distance(scan({0.5: 1.2}), 0.0))

    def test_object_in_front_of_wall(self):
        b = around(-4, 4, 5.0); b.update(around(-2, 2, 2.0))
        self.assertAlmostEqual(fc.lidar_distance(scan(b), 0.0), 2.0, places=3)

    def test_object_outside_window(self):
        self.assertIsNone(fc.lidar_distance(scan(around(20, 30, 1.0)), 0.0))

    def test_window_across_plus_minus_180(self):
        self.assertAlmostEqual(fc.lidar_distance(scan(around(176, 179.9, 3.0)), 180.0), 3.0, places=3)

    def test_too_close_readings_ignored(self):
        self.assertIsNone(fc.lidar_distance(scan(around(-3, 3, 0.03)), 0.0))


class DepthReading(unittest.TestCase):
    BOX = [300, 200, 340, 260]                     # colour-picture pixels -> depth 150-170, 100-130

    def pic(self, background_mm=0):
        return np.full((240, 320), background_mm, np.uint16)

    def test_blank_picture(self):
        self.assertIsNone(fc.depth_distance(self.pic(0), self.BOX)[0])

    def test_wall_only_returns_the_wall(self):
        self.assertAlmostEqual(fc.depth_distance(self.pic(7000), self.BOX)[0], 7.0, places=3)

    def test_object_in_front_of_wall(self):
        d = self.pic(7000); d[100:130, 150:170] = 1500
        self.assertAlmostEqual(fc.depth_distance(d, self.BOX)[0], 1.5, places=3)

    def test_object_too_small_is_ignored(self):
        d = self.pic(7000); d[110:113, 155:160] = 1500          # 15 pixels < MIN_PIX
        self.assertAlmostEqual(fc.depth_distance(d, self.BOX)[0], 7.0, places=3)

    def test_closer_than_0_3_m_ignored(self):
        d = self.pic(0); d[100:130, 150:170] = 200
        self.assertIsNone(fc.depth_distance(d, self.BOX)[0])

    def test_shifted_object_still_found(self):
        d = self.pic(7000); d[100:130, 150 - 15:170 - 15] = 2000   # depth picture shifted left of the colour box
        self.assertAlmostEqual(fc.depth_distance(d, self.BOX)[0], 2.0, places=3)

    def test_box_at_picture_edge(self):
        d = self.pic(3000)
        self.assertAlmostEqual(fc.depth_distance(d, [0, 0, 20, 20])[0], 3.0, places=3)


class Fusion(unittest.TestCase):
    def test_agree_gives_average(self):
        self.assertAlmostEqual(fc.fuse(2.00, 2.08), 2.04)

    def test_disagree_gives_nearer(self):
        self.assertEqual(fc.fuse(3.26, 7.80), 3.26)

    def test_one_sensor_missing(self):
        self.assertEqual(fc.fuse(None, 1.5), 1.5)
        self.assertEqual(fc.fuse(1.5, None), 1.5)
        self.assertIsNone(fc.fuse(None, None))


class Boxes(unittest.TestCase):
    def test_every_sweep_run_has_a_box(self):
        for data in [d for d in (SAMPLE, FULL) if os.path.isdir(d)]:
            for d in sorted(x for x in os.listdir(data) if x.startswith("run_")):
                run = fc._load(os.path.join(data, d, "run.json"))
                box = fc.object_box(d, run)
                self.assertTrue(0 <= box[0] < box[2] <= 640 and 0 <= box[1] < box[3] <= 480, d)

    def test_missing_box_stops_with_a_message(self):
        with self.assertRaises(SystemExit):
            fc.object_box("run_unknown", {"tape_m": 9.999})


if __name__ == "__main__":
    unittest.main(verbosity=2)
