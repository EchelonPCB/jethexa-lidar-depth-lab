# Measuring Distance Two Ways: LiDAR and Depth Camera on a Walking Robot

A hands-on robotics lab for sophomore and junior college students. You point two very different distance sensors on a
six-legged robot (the Hiwonder JetHexa) at the same object, measure it with a tape, record both sensors at the
distances and tilts you choose, and find out where they agree, where they disagree, and why. Then you combine
("fuse") them into one reading and write it up as a lab report.

**Nothing in this lab makes the robot move.** The programs only listen to the sensors.

## What you will learn
- How a LiDAR and an infrared depth camera measure distance, and the limits that follow from how they work
- How sensor data looks in practice (scans as angle/range arrays, depth pictures in millimetres) and how to get one
  trustworthy number out of it
- The difference between noise and bias, and what fusion and calibration can each fix
- How tilt affects each sensor, measured with the robot's IMU
- How to run a repeatable measurement, keep a data sheet, and report results you can back with data

## What you need
- **Background:** basic Python and command line, trigonometry, introductory physics.
- **Laptop:** macOS or Linux (Windows: WSL) with Python 3 and zsh (macOS has it; on Linux install `zsh`).
- **For the lab part:** a Hiwonder JetHexa with its vendor software, a tape measure, an object at least 30 cm tall and
  20 cm wide (a cardboard box works), about 5 m of clear floor, and a few books or blocks as shims for tilt tests.

## Course map
| Step | Read / do | Robot |
|---|---|---|
| 1 | [Safety and the robot](docs/01_safety_and_the_robot.md) | no |
| 2 | [Connecting to the robot](docs/02_connecting_to_the_robot.md) | yes (once) |
| 3 | [How a LiDAR measures distance](docs/03_how_lidar_measures_distance.md) | no |
| 4 | [How a depth camera measures distance](docs/04_how_a_depth_camera_measures_distance.md) | no |
| 5 | [Combining two sensors](docs/05_combining_two_sensors.md) | no |
| 6 | [Worked example](example/README.md): a finished report, its data and scripts; rebuild it yourself | no |
| 7 | [The lab](lab/README.md): record and analyse your own data | yes |
| 8 | [Report template](lab/REPORT_TEMPLATE.md) and [data sheet](lab/DATA_SHEET.md) | no |

Instructors: start with [docs/instructor_notes.md](docs/instructor_notes.md).

## Quick start
Without a robot, rebuild the example's tables and figures from the recorded data:
```bash
cd example && zsh run_example.sh
```
With a robot (after [docs/02](docs/02_connecting_to_the_robot.md)), from the `lab/` folder:
```bash
zsh 1_start_sensors.sh
```
then follow the steps printed at the end of each script, or [lab/README.md](lab/README.md).

## Repository layout
```
docs/       lessons 01-05 and instructor notes
example/    worked example: report (PDF), analysis scripts, data sample, tests
lab/        the student kit: numbered step scripts (laptop), robot/ (runs on the robot), analysis/, tests/,
            DATA_SHEET.md, REPORT_TEMPLATE.md
```

## Data and size
The repository stays small: about 11 MB of files (a fresh clone is about 21 MB on disk, including git's own copy).
The example ships with every 10th recorded set (8.7 MB) and a 1.9 MB report; the full
recording (83 MB) is a separate download ([example/get_full_data.sh](example/get_full_data.sh)). Your own recordings
go into `lab/my_data/`, which git ignores; a 30 s recording is about 20-30 MB.

## Tests
```bash
cd example && .venv/bin/python tests/test_example.py
```
```bash
cd lab && .venv/bin/python tests/test_kit.py
```
(`run_example.sh` and the lab's step 4 create the `.venv` folders.)

## Authors
Bartek Broclawik, Seth Guzman and Jacob Schatteman.

## Use of AI
The scripts, the kit, these lessons and the example report were written with the help of an AI assistant
(Anthropic Claude) and checked against the recorded data; see the example report's Appendix B.

## License
Code: MIT ([LICENSE](LICENSE)). Lessons, report, figures and data: CC BY 4.0 ([CONTENT_LICENSE.md](CONTENT_LICENSE.md)).
Hiwonder, JetHexa and YDLIDAR are names of their respective owners; this course is not affiliated with them.
