# 5. Combining two sensors

## What you will learn
- A simple, safe rule for combining ("fusing") two distance readings
- The difference between a sensor that is **steady** and one that is **right** (noise and bias)
- What fusion can fix and what only calibration can fix
- How the robot's IMU reports tilt, and how to check its directions

## Why two sensors?
The LiDAR sees all the way round but only in one thin slice. The depth camera sees a whole area in front of the
robot, above and below that slice, but loses thin and far objects. If both give the same answer for the same object
we can trust it more; if they disagree, the disagreement tells us something about the sensors or the scene.

## The fusion rule used here
For every saved moment the kit computes (function `fuse()` in [`lab/robot/measure.py`](../lab/robot/measure.py)):

| Situation | Fused reading |
|---|---|
| both have a reading and they are within 10 cm ("agree") | their average |
| both have a reading but differ by more than 10 cm | the **nearer** one |
| only one has a reading | that one |
| neither | none |

Taking the nearer one when they disagree is a safety choice: for a moving robot, believing an obstacle is closer
than it is costs a little time; believing it is further than it is can cost a collision. In the example data this
rule always landed on the object: at 10 and 14 ft, where the depth camera reported the wall, it chose the LiDAR.

More advanced fusion weights each sensor by how much it can be trusted (for example a Kalman filter uses each
sensor's variance). The rule here is deliberately simple so you can see exactly what it does.

## Steady is not the same as right
Record the same position for 30 s and you get two kinds of error:
- **Noise** (random error): how much the reading wobbles around its own middle value. The kit reports it as the
  *spread* (standard deviation) of a recording.
- **Bias** (systematic error, offset): how far that middle value is from the truth, the same way every time.

In the example, from 3 to 6 ft both sensors wobbled by about 1 cm or less, yet both read **10.7 to 14.2 cm more than
the tape**. Two sensors that work differently making the same "mistake" points to the comparison, not the sensors:
the tape was measured from the floor under the camera lens to the front of the object, while each sensor measures
from its own internal reference point; the LiDAR and the depth camera are also about 6.2 to 6.4 cm apart on the
robot. Averaging two readings reduces noise but **cannot remove a bias both sensors share**. Only calibration can:
measure a known distance, find the offset, subtract it.

## Tilt and the IMU
Lesson 3 showed that a tilt moves the LiDAR slice. The kit therefore records the robot's tilt from its IMU
(inertial measurement unit). The IMU reports its orientation as a **quaternion** `(x, y, z, w)`, a compact way to
store a 3D rotation. ROS uses axes x = forward, y = left, z = up. The kit converts it to two angles
(`imu_tilt()` in `measure.py`):

    roll  = atan2( 2(w·x + y·z), 1 − 2(x² + y²) )          + = left side up
    pitch = −asin( 2(w·y − z·x) )                          + = nose up (ROS's own pitch is + nose DOWN, hence the minus)

**Sign conventions are easy to get wrong, so check them on the real robot** before collecting data: with the dashboard
open, put a book under the back legs (pitch should go positive) and then under the left legs (roll should go
positive). This is the first step of a good experiment: confirm your instrument reads what you think it reads.
A recording counts as "level" when both angles are within 1 degree.

## Check your understanding
1. LiDAR 2.00 m, depth 2.06 m. What is the fused reading? And for LiDAR 3.26 m, depth 7.80 m?
2. Ten recordings of the same position give 1.95, 1.96, 1.94, 1.95 ... m; the tape says 1.83 m. Is the sensor noisy,
   biased, or both? Which of the two can averaging more recordings fix?
3. Why might "take the nearer reading" be a bad rule for a robot that must drive through a doorway?
4. You put a book under the back legs and pitch goes negative. What do you do?

## Try it (no robot needed)
In `example/scripts/fuse_compare.py`, change `AGREE_M` from 0.10 to 0.03 and rerun
`.venv/bin/python scripts/fuse_compare.py data/sample_2026-11-02 my_try` from `example/`. How do the agree percentages
and fused readings change? Is a stricter "agree" better? Put the setting back afterwards.

Next: run the lab, [lab/README.md](../lab/README.md), then write it up with
[lab/REPORT_TEMPLATE.md](../lab/REPORT_TEMPLATE.md).
