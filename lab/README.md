# Lab kit: LiDAR vs depth camera (Hiwonder JetHexa)

With this folder you switch on the robot's LiDAR and depth camera, point the robot at an object of your choice,
watch both sensors measure it live, record your own measurements at the distances and tilts you choose, and turn
them into tables and graphs for **your own lab report**. It contains no results: every number comes from your test.

**Nothing in this kit moves the robot.** The programs only listen to the sensors. Never run other robot programs at
the same time that could make it walk.

Before your first session read [../docs/01_safety_and_the_robot.md](../docs/01_safety_and_the_robot.md) and set up the
connection with [../docs/02_connecting_to_the_robot.md](../docs/02_connecting_to_the_robot.md). The background for the
numbers you will see is in docs 03 to 05.

## The scripts, in order
| Step | Run (from this folder, on the laptop) | What happens |
|---|---|---|
| 1 | `zsh 1_start_sensors.sh` | Copies the robot programs to the robot, switches the LiDAR on, checks LiDAR + depth camera send data |
| 2 | `zsh 2_open_dashboard.sh` | Starts the live dashboard on the robot and opens it in your browser (http://localhost:8010) |
| 3 | Record button on the dashboard, **or** `zsh 3_record.sh 6ft_level 1.829` (label, tape metres; optional: seconds, pitch, roll, note) | Saves 30 s of LiDAR scans, depth pictures, colour pictures and readings for one position |
| 4 | `zsh 4_collect_and_analyse.sh` | Copies all recordings to `my_data/`, makes `my_results/` (tables + graphs). Run it as often as you like |
| 5 | `zsh 5_stop.sh` | Stops the dashboard and the LiDAR |

Repeat step 3 for every position (move the robot, measure, record). Steps 1 and 2 are once per robot power-on.

## What you need
- The Hiwonder JetHexa, charged (above about 11 V), switched on and left about 2 minutes to finish starting up.
- A laptop (macOS or Linux) with Python 3, connected to the robot: Ethernet cable (ssh name `spider`) or the robot's
  Wi-Fi. If your ssh name is different, change `ROBOT` in `config.sh` (or run `ROBOT=<name> zsh 1_start_sensors.sh`).
  ssh must log in without a password (key login). The first run of step 4 installs numpy, matplotlib and pillow into `.venv/`.
- A tape measure (metric, or feet: the dashboard converts).
- An object that is **at least 30 cm tall from the floor up** (the LiDAR only sees a slice about 20 cm above the floor)
  and at least 20 cm wide, for example a cardboard box. Try a second, different object later (shiny, dark, thin ...).
- A clear straight floor area of about 5 m in front of the robot, nothing else near the line to the object.
- For tilt tests: flat shims (books, wooden blocks) and a level app on a phone to read the robot's angle.
- `DATA_SHEET.md` printed or open, to write down what you set up.

## Set up a position
1. Put the robot on the floor, standing, facing the object straight on.
2. Measure the distance with the tape **from the floor point straight under the camera lens to the front face of the
   object**. Use the same rule every time (it is written into every recording). Write it on the data sheet.
3. For a tilt: put a shim under the front or back legs (pitch) or one side (roll); read the angle with the phone
   on the robot's body; enter it (pitch + = nose up, roll + = left side up).
4. On the dashboard, drag a box around the **front face** of the object on the colour picture (not the wall behind).
   Check that both readings look sensible and steady before recording.
5. Record (30 s is a good length). Stand still and out of the camera's view. Do not touch the robot or the object.

## A test plan to start from
| Group | Positions |
|---|---|
| Level, distance | 0.5, 1, 1.5, 2, 2.5, 3, 4 m (or 2, 3, 4, 5, 6, 8, 10, 13 ft) |
| Nose up / down | 2 and 4 degrees at 1 m and 3 m |
| Roll | 3 degrees at 1 m and 3 m |
| Repeat | one level position recorded 3 times, moving the robot away and back (how repeatable is your set-up?) |
Give every recording a different label, e.g. `2m_level`, `3m_noseup4`, `1m_level_b`.

## What you get (my_results/)
- `summary.csv`: one line per recording: tape, tilt, both readings (median), each minus your tape, spread,
  how often each sensor saw the object, how often they agreed (within 10 cm), the fused (combined) reading.
- `all_sets.csv`: every saved moment (about 4 per second).
- `fig_reading_vs_tape.png`, `fig_error_vs_tape.png`: level recordings, each sensor against your tape.
- `fig_depth_minus_lidar.png`, `fig_seen_agree.png`: every recording, how far apart the sensors are and how often they agree.
- `fig_tilt.png`: if you recorded tilts.
- `runs/<recording>.png`: what the robot saw, your box, the LiDAR from above, both readings over time.
Raw data (scans, depth and colour pictures) stay in `my_data/` if you want to make your own graphs.
Use `REPORT_TEMPLATE.md` for the structure of your report.

## How the numbers are worked out (robot/measure.py)
- **LiDAR**: the beams within 5 degrees either side of the direction of your box; the nearest group of at least 3 beams within
  15 cm of each other; its middle value (median).
- **Depth camera**: the depth pixels inside exactly your box (the depth picture is half the size of the colour
  picture, so the box is halved). Pixels with no reading, closer than 0.3 m or farther than 8 m are ignored. The rest
  are sorted into 15 cm-deep slices; the slice with the MOST pixels (at least 20) is taken as your object, and the
  reading is its median. The biggest surface, not the nearest, so a cable or a neighbouring object poking into the
  edge of your box cannot steal the reading.
- **Agree**: within 10 cm. **Fused**: average if they agree, otherwise the nearer one (safer for a robot).
- These are settings at the top of `robot/measure.py`. You may change them for an experiment: then run step 4 again
  (it recalculates everything from the raw data) and say in your report what you changed.

## Things that catch people out
- **No LiDAR reading?** The object must cross the LiDAR's slice, about 20 cm above the floor; a tilt moves that slice
  up or down (1 degree is about 1.7 cm at 1 m, about 8.7 cm at 5 m). Low or high objects are invisible to it.
- **Depth reads the wall behind the object?** Thin or far objects cover few depth pixels; the depth camera gives
  nothing closer than about 0.3 m and gets coarse far away. Draw the box tightly on the object's face.
- **The colour picture freezes or goes blank** after the dashboard was started and stopped many times: the colour
  camera got jammed. Restart the robot (power switch), wait 2 minutes, start again from step 1. Start the dashboard
  only once per power-on; running step 2 again is safe (it does not restart a running dashboard).
- The direction the LiDAR is searched in comes from your box's position in the colour picture. If the LiDAR reading
  jumps to something beside the object, centre the object in the picture.
- The two sensors are a few centimetres apart on the robot and each measures from its own internal point, so they do
  not have to match your tape exactly; that is part of what you are measuring.
- The robot's clock resets at every power-on, so the dates in folder names are wrong; use your labels.
- Robot disk space is limited: a 30 s recording is about 20-30 MB. After step 4 has copied them, delete old
  recordings on the robot (`~/HiwonderSpider/lidar_depth_assignment/runs/`).
- After step 5 the LiDAR stays off until the robot restarts (that is how the robot's own start-up behaves).

## Files
```
README.md                  this file
DATA_SHEET.md              table to fill in during the test (set-up, positions, observations)
REPORT_TEMPLATE.md         sections and questions for your lab report
1_start_sensors.sh ... 5_stop.sh   the steps (laptop)
config.sh                  robot ssh name, folder on the robot, dashboard port
requirements.txt           Python packages for the analysis (installed by step 4)
robot/measure.py           how each distance is read and combined (used on the robot AND by the analysis)
robot/sensors.sh           switches the LiDAR on/off and checks the sensors (runs on the robot)
robot/dashboard.py         live dashboard + recorder (runs on the robot; only listens to the sensors)
robot/dashboard.html       the dashboard page
analysis/analyse.py        recordings -> tables and graphs (runs on the laptop)
tests/test_kit.py          checks the measuring rules and the analysis on made-up data (no robot needed)
my_data/, my_results/      created by step 4: your recordings and your results
```

## Tilt is measured by the robot's IMU
- The robot's start-up leaves its IMU (tilt sensor) switched off. Step 1 switches it on (`/start_imu`; it only sends readings, nothing moves).
- The dashboard shows **IMU tilt** live (pitch + = nose up, roll + = left side up) and saves it with every moment
  (`imu_pitch_deg`, `imu_roll_deg` in `readings.csv`; the medians in `run.json`).
- The analysis uses the IMU's tilt. It only falls back to the pitch/roll you typed if the IMU sent nothing
  (`tilt_from` column in `summary.csv` says which). A recording counts as "level" within 1 degree.
- **Check the directions once before you collect data**: with the dashboard open,
  put a book under the BACK legs → pitch should go **positive** (nose up); under the LEFT legs → roll should go **positive**.
  If a sign is backwards, flip it in `imu_tilt()` in `robot/measure.py`, then run `zsh 5_stop.sh` and steps 1-2 again.
