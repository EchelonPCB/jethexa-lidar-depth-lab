# Instructor notes

## What the course contains
| Part | For | Robot needed |
|---|---|---|
| `docs/01`–`05` | background: safety, connection, LiDAR, depth camera, fusion and tilt; each ends with questions and a "try it" | no |
| `example/` | a finished report with its data (sample in the repository, full data as a separate 83 MB download) and scripts | no |
| `lab/` | the kit students use to record and analyse their own data, with a data sheet and a report template | yes |

A possible flow: one session on docs 01–05 and the example (laptops only), one or more sessions recording with the
robot, then analysis and the report at home (step 4 of the kit works without the robot once the data is copied).

## Before the first class (per robot)
1. Charge the battery. Confirm the robot boots into the vendor's normal start-up (`systemctl is-active jethexa_bringup`
   on the robot prints `active` about 2 minutes after power-on).
2. Decide how students connect (robot Wi-Fi or cable) and give them the address and the robot's password for the
   one-time `ssh-copy-id` ([docs/02](02_connecting_to_the_robot.md)).
3. Run the kit once yourself: steps 1–5 in [`lab/README.md`](../lab/README.md), one 30 s recording, step 4 on a laptop.
4. **Do the IMU direction check (book test) once per robot** (end of `lab/README.md`). The authors checked the IMU tilt
   readings on the dashboard of their robot; another robot or software image could be mounted or set up differently.
   If a sign is backwards on yours, flip it in `imu_tilt()` in `lab/robot/measure.py` for the whole class.
5. Check free disk space on the robot (`df -h ~`). A 30 s recording is about 20–30 MB.
6. **One dashboard per robot.** It holds the colour camera open; teams sharing a robot share one dashboard (step 2 is
   safe to re-run: it does not start a second one).

## What the kit assumes about the robot
Tested on one JetHexa: Jetson Nano 4 GB, Ubuntu 18.04 (L4T R32.7.4), ROS Melodic, the vendor's image with the
`jethexa_bringup` service, the vendor package `jethexa_peripherals` (its `lidar.launch` starts the LiDAR driver) and
the `/start_imu` service. The vendor's start-up keeps the LiDAR and the IMU off; `lab/robot/sensors.sh` switches them
on **on top of** the start-up (the new LiDAR driver replaces the start-up's idle one by name) and never stops a vendor
service. Robots with a different software image may need changes in `sensors.sh` and the topic names in
`dashboard.py`.

Nothing in the kit publishes to the walking controller or the servos (`dashboard.py` only subscribes).

## Known issues and recoveries
| Symptom | Cause | Recovery |
|---|---|---|
| colour picture frozen or blank | colour camera jammed after many open/close cycles | power the robot off and on, wait 2 min, start from step 1 |
| no LiDAR after step 5 | step 5 stops the LiDAR; the start-up does not restart it | step 1 again, or restart the robot |
| wrong dates in folder names | the robot has no clock battery | use labels; date on the data sheet |
| LiDAR reading jumps to something beside the object | the search direction comes from the box position | centre the object in the picture, redraw the box |

## About the example data
Recorded on 2 November 2026 by the project team with an earlier recording program (part of a traffic-light project on
the same robot). For this course, each run's `run.json` was reduced to the fields the analysis needs; that program's
settings and its own per-frame log were left out. The scan, depth and colour files are byte-for-byte the recorded
ones. The sample keeps every 10th set (8.7 MB); the full data is `jethexa_lidar_depth_sweep_2026-11-02_full.zip`
(83 MB, SHA-256 in `example/get_full_data.sh`).

The example report was revised for publication on 12/14/26 (LiDAR measuring principle corrected, consistent wording
about the object boxes, Appendix A and references updated); see its Appendix B and [`example/README.md`](../example/README.md),
which also lists how the report's depth rule differs from the kit's.

## Tests
`example/tests/test_example.py` (21 tests; the Table 3 check runs only with the full data) and
`lab/tests/test_kit.py` (28 tests, made-up data, no robot). Both need only numpy, matplotlib and pillow. A GitHub
Actions workflow runs both on every push.

## Authors
Bartek Broclawik, Seth Guzman and Jacob Schatteman.

## Use of AI
The analysis scripts, the kit, the course text and the example report were written with an AI assistant (Anthropic
Claude) and checked against the recorded data; every number in the example comes from the scripts. The report's
Appendix B describes this in detail. Students should state their own use of AI in their reports (see the report
template's cover page).
