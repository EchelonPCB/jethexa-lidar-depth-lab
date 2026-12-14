"""How one distance is read from each sensor, and how the two are combined.
Used by the live dashboard on the robot AND by the analysis on the laptop, so both give the same numbers.
Works with Python 3.6+ and numpy only. Change the settings below if you want to experiment (write down what you changed).
"""
import math
import numpy as np

FX = 470.0              # colour camera focal length in pixels (found by measuring a known object; the robot's stored 362 is wrong)
CX = 320.0              # centre column of the 640 x 480 colour picture
LIDAR_HALF_DEG = 5.0    # LiDAR looks this many degrees either side of the object's direction
LIDAR_MIN_BEAMS = 3     # an object must give at least this many LiDAR beams
DEPTH_MIN_PIX = 20      # an object must cover at least this many depth pixels
GROUP_M = 0.15          # beams / pixels within 15 cm of each other count as one surface
SEARCH_PX = 0           # depth window = exactly your box (half size). Raise to widen it left/right (half that up/down)
                        # if your object is thin and the depth picture is shifted from the colour picture
DEPTH_MIN_M, DEPTH_MAX_M = 0.3, 8.0
AGREE_M = 0.10          # the two sensors "agree" if within 10 cm


def bearing_deg(box):
    """Direction of the box centre seen from the camera, degrees, + = left of straight ahead."""
    cx = (box[0] + box[2]) / 2.0
    return math.degrees(math.atan((CX - cx) / FX))


def lidar_distance(scan, bearing, half_width=None):
    """scan = 2 x N array (row 0 angle deg, 0 = ahead, + = left; row 1 range m, 0 = no echo).
    Returns the median range of the NEAREST group of >= LIDAR_MIN_BEAMS beams within GROUP_M of each other,
    inside +/- half_width degrees of the bearing; None if there is none."""
    hw = LIDAR_HALF_DEG if half_width is None else half_width
    ang, rng = scan[0], scan[1]
    d = (ang - bearing + 180.0) % 360.0 - 180.0
    r = np.sort(rng[(np.abs(d) <= hw) & (rng > 0.05)])
    k = LIDAR_MIN_BEAMS
    for i in range(len(r) - k + 1):
        if r[i + k - 1] - r[i] <= GROUP_M:
            return float(np.median(r[i:][r[i:] <= r[i] + GROUP_M]))
    return None


def depth_window(box, shape=(240, 320)):
    """The search window in the half-size depth picture (x0, y0, x1, y1) for a box in colour-picture pixels."""
    x0, y0, x1, y1 = (int(v / 2) for v in box)
    return (max(x0 - SEARCH_PX, 0), max(y0 - SEARCH_PX // 2, 0),
            min(x1 + SEARCH_PX, shape[1]), min(y1 + SEARCH_PX // 2, shape[0]))


def depth_distance(depth_mm, box):
    """depth_mm = 240 x 320 depth picture in millimetres (0 = no reading); box = [x0, y0, x1, y1] in colour pixels.
    Returns (median distance in m of the BIGGEST surface in the box = the 15 cm-deep slice with the most pixels,
             needing >= DEPTH_MIN_PIX pixels, or None; fraction of the window that had any reading).
    The biggest surface, not the nearest, so a cable or a neighbouring object poking into the edge of your box
    cannot steal the reading: draw the box tightly on your object so your object fills most of it."""
    x0, y0, x1, y1 = depth_window(box, depth_mm.shape)
    win = depth_mm[y0:y1, x0:x1].astype(np.float32) / 1000.0
    if win.size == 0:
        return None, 0.0
    valid = (win > DEPTH_MIN_M) & (win < DEPTH_MAX_M)
    vals = np.sort(win[valid])
    if len(vals) < DEPTH_MIN_PIX:
        return None, float(valid.mean())
    ends = np.searchsorted(vals, vals + GROUP_M, side="right")   # for each start value: pixels within 15 cm above it
    counts = ends - np.arange(len(vals))
    i = int(np.argmax(counts))                                    # first (nearest) of the biggest slices on a tie
    return float(np.median(vals[i:ends[i]])), float(valid.mean())


LEVEL_DEG = 1.0         # a recording counts as "level" if the IMU's pitch and roll are both within 1 degree


def imu_tilt(qx, qy, qz, qw):
    """Robot tilt from the IMU's orientation (quaternion, ROS axes: x forward, y left, z up).
    Returns (pitch_deg, roll_deg) with + pitch = NOSE UP and + roll = LEFT SIDE UP (the kit's convention).
    ROS's own pitch is + nose DOWN, so its sign is flipped here."""
    roll = math.degrees(math.atan2(2 * (qw * qx + qy * qz), 1 - 2 * (qx * qx + qy * qy)))
    pitch_ros = math.degrees(math.asin(max(-1.0, min(1.0, 2 * (qw * qy - qz * qx)))))
    return -pitch_ros, roll


def fuse(lidar_m, depth_m):
    """One distance from both: their average if they agree (within AGREE_M), otherwise the NEARER one
    (safer for a robot); the one that exists if only one does; None if neither."""
    if lidar_m is not None and depth_m is not None:
        return (lidar_m + depth_m) / 2.0 if abs(lidar_m - depth_m) <= AGREE_M else min(lidar_m, depth_m)
    return lidar_m if lidar_m is not None else depth_m
