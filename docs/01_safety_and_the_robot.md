# 1. Safety and the robot

## What you will learn
- What is on the Hiwonder JetHexa and which parts this lab uses
- The safety rules for working next to a robot that can walk
- The few robot habits that will otherwise cost you a lab session

## The robot
The JetHexa is a six-legged walking robot. Its computer is an NVIDIA Jetson Nano (4 GB) running Ubuntu 18.04 and
ROS 1 Melodic (ROS = Robot Operating System: programs called *nodes* exchange messages on named *topics*).

| Part | What it gives | Topic (ROS) | Used in this lab |
|---|---|---|---|
| LiDAR (YDLIDAR G4) | 756 distances per turn, about 12 turns per second, in one flat slice about 20 cm above the floor | `/scan` | yes |
| Depth camera | a picture whose pixels are distances, about 30 per second | `/camera/depth_registered/image_raw` | yes |
| Colour camera | a normal 640 x 480 colour picture, lined up with the depth picture | (shown on the dashboard) | yes, to draw the box |
| IMU (tilt sensor) | the robot's orientation, about 50 per second | `/imu/filtered` | yes, for tilt |
| 18 servos (legs) | walking | | **no** |

When the robot is switched on it starts its own programs (a system service called `jethexa_bringup`). They own the
servos and the cameras. The lab kit runs **on top of** them and never replaces them.

## Safety rules
1. **Nothing in this lab makes the robot move.** The lab programs only listen to sensors. Do not run any other robot
   program (apps, demos, phone control, course walking scripts) while you do this lab.
2. **Know where the power switch is** and keep it within reach. Switching the robot off is always a safe stop.
3. Place the robot on the floor on its legs, on a clear area, before you switch it on. Do not hold it by the legs.
4. Battery: start with a charged battery (above about 11 V) and charge it between sessions. The kit does not show
   the battery voltage; ask your instructor how to check it on your robot.
5. LiDAR: it uses a laser. Follow the maker's safety notes and do not look into it from close up.
6. Do not change the robot's network or Wi-Fi settings, and do not delete or edit the robot's own files. The kit
   copies its programs into its own folder on the robot (`~/HiwonderSpider/lidar_depth_assignment/`).
7. Passwords are typed only by you, in your own terminal. Never put a password into a script or a file.

## Robot habits worth knowing
- **Wait about 2 minutes after switching on** before step 1: the robot's own start-up must finish first.
- **Start the dashboard once per power-on.** It keeps the colour camera open. Opening and closing the colour camera
  many times can jam it (the picture freezes or stays blank). The fix is to switch the robot off and on again.
- **The robot's clock is wrong after every power-on** (it has no clock battery). Folder names that contain a date
  from the robot are therefore wrong. Use your own labels; the date of your test goes on your data sheet.
- **Disk space on the robot is limited.** A 30 s recording takes about 20 to 30 MB. Delete recordings on the robot
  after they have been copied to your laptop (step 4 of the lab).
- After step 5 (stop) the LiDAR stays off until the robot restarts. That is how the robot's own start-up behaves:
  it keeps the LiDAR switched off until something asks for it.

## Check your understanding
1. Which part of the robot does this lab never use, and why does that matter for safety?
2. Why should the dashboard be started only once per power-on?
3. Your recording folder is called `run_20230302_211316_...`. Was it recorded on 2 March 2023? How do you find the real date?

Next: [2. Connecting to the robot](02_connecting_to_the_robot.md)
