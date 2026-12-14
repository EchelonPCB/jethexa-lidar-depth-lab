# 3. How a LiDAR measures distance

## What you will learn
- The two common ways a laser scanner measures distance, and which one this robot's LiDAR uses
- What a LiDAR scan looks like as data (angles and ranges)
- Why the LiDAR only sees one flat slice, and how a small tilt moves that slice
- How the lab kit turns a whole scan into one distance to your object

## Two ways to measure with a laser
A LiDAR (Light Detection And Ranging) sends out laser light and measures where it comes back from.

**Time of flight.** Measure how long a light pulse takes to go out and come back. Light travels about
3 x 10^8 m/s, so

    distance = (speed of light x round-trip time) / 2

An object 2 m away returns the pulse after about 13 nanoseconds. Many car and survey LiDARs work this way.

**Triangulation.** Send a laser dot out and watch it with a small light sensor placed a short distance `b`
(the *baseline*) beside the laser, behind a lens with focal length `f`. A near dot lands far from the centre of the
sensor, a far dot lands close to the centre. If the dot lands `x` away from the centre,

    distance ≈ f x b / x

The **YDLIDAR G4 on the JetHexa uses triangulation** (maker's datasheet). Because `x` gets small far away, a tiny error
in `x` makes a bigger distance error at long range: triangulation sensors get less precise with distance. Keep that
in mind for the depth camera too ([lesson 4](04_how_a_depth_camera_measures_distance.md) uses the same idea).

## A scan as data
The LiDAR spins. On this robot it turns about 12 times per second and gives 756 readings per turn, one about every
0.48 degrees, all the way round. Each reading is an **angle** and a **range**. The lab kit stores one scan as a
2 x 756 array:

| Row | Meaning | Units |
|---|---|---|
| 0 | angle: 0 = straight ahead, + = to the left | degrees, -180 to +180 |
| 1 | range: distance to whatever the beam hit | metres; 0 = no echo |

In one test scan on our robot the valid ranges ran from 0.34 m to 13.6 m. Readings of 0 mean nothing came back
(too far, too dark, too shiny at a steep angle, or open space).

## Only one slice
All 756 beams lie in **one flat plane**, at the height of the LiDAR: about 20.3 cm above the floor on our robot.
Anything entirely above or below that plane is invisible to the LiDAR, however big it is. In the example report the
LiDAR measured the cardboard box under the traffic light, not the light itself, because the light started 21.6 cm
above the floor.

If the robot tilts by an angle θ, the slice rises or falls by about `distance x tan θ`:

| Tilt | at 1 m | at 3 m | at 5 m |
|---|---|---|---|
| 1 degree | 1.7 cm | 5.2 cm | 8.7 cm |
| 3 degrees | 5.2 cm | 15.7 cm | 26.2 cm |

So a tilt that does nothing close by can make the slice miss a low object far away. That is one of the things the
lab lets you measure.

## From a scan to one distance (what the kit does)
The function `lidar_distance()` in [`lab/robot/measure.py`](../lab/robot/measure.py):
1. **Which direction?** You draw a box around your object on the colour picture. The direction of its centre column
   `cx` is `bearing = atan((320 - cx) / 470)` (320 = picture centre, 470 = the colour camera's focal length in pixels,
   measured on our robot).
2. **Look only there:** keep the beams within ±5 degrees of that bearing, and drop ranges under 5 cm.
3. **Ignore stray echoes:** sort the ranges; take the nearest group of **at least 3 beams within 15 cm of each other**.
   A single odd echo cannot make a group on its own.
4. **One number:** the median of that group. The median is not pulled around by one extreme value, unlike the mean.

## From the example data
In the example (eight distances, 3 to 14 ft, 30 s each), the LiDAR reading changed by only 0.1 to 1.1 cm over each
30 s recording, and it found the object at every distance. Its reading was 11.6 to 21.6 cm more than the tape
(Table 3 of the report): steady, but not equal to the tape. Lesson 5 discusses why.

## Check your understanding
1. A made-up triangulation sensor follows `distance (m) = 10 / x`, with `x` in millimetres on its light sensor.
   The sensor can misjudge `x` by 0.1 mm. How big is the distance error for an object at 1 m (`x = 10`), and at
   5 m (`x = 2`)? What does that say about precision at long range?
2. Your object is a 15 cm tall box on the floor. The LiDAR is 20 cm up. What does the LiDAR see?
3. Why does the kit look for a group of 3 beams instead of taking the single nearest beam?
4. The robot is tilted 2 degrees nose up. At 4 m, roughly how far has the LiDAR slice moved up?

## Try it (no robot needed)
In `example/`, after `zsh run_example.sh` has run once, change `LIDAR_HALF_DEG` in `scripts/fuse_compare.py` from 5 to
20 and run `.venv/bin/python scripts/fuse_compare.py data/sample_2026-11-02 my_try`. Compare `my_try/summary.csv` with
`results/summary.csv`. Did a wider window change the readings? Look at `results/fig_lidar_topdown.png` to explain why
or why not. Put the setting back afterwards (the tests check it).

Next: [4. How a depth camera measures distance](04_how_a_depth_camera_measures_distance.md)
