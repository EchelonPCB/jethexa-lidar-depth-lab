# 2. Connecting to the robot

## What you will learn
- How your laptop talks to the robot (ssh)
- How to set up a key so the lab scripts can log in without a password
- How to check the connection before a lab session

The lab scripts run on your laptop (macOS or Linux; on Windows use WSL) and send commands to the robot with **ssh**
(secure shell). Every script calls the robot by one short name, set in [`lab/config.sh`](../lab/config.sh):
`ROBOT=spider`. You make that name work once, below.

## Step 1: a network path
Pick one:
- **The robot's own Wi-Fi.** The JetHexa starts its own access point. Join it from your laptop; the robot is then
  at `192.168.149.1` and the user name is `hiwonder`. Expect no internet on your laptop while it is on this network
  Set up the lab's Python packages once while you are still online, from the `lab/` folder:
  `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
- **An Ethernet cable** between the robot and your laptop (a USB-to-Ethernet adapter is fine). Your instructor gives
  you the robot's address on the cable.

Check that the robot answers (replace the address if yours differs):
```bash
ping -c 2 192.168.149.1
```

## Step 2: a key, so no password is needed
The scripts cannot type a password, so they log in with a key. Do this once per laptop:
```bash
ls ~/.ssh/id_ed25519.pub || ssh-keygen -t ed25519
```
```bash
ssh-copy-id -i ~/.ssh/id_ed25519.pub hiwonder@192.168.149.1
```
`ssh-copy-id` asks for the robot's password **once**; you type it yourself (ask your instructor for it).

## Step 3: the short name `spider`
Add these lines to the file `~/.ssh/config` on your laptop (create the file if it does not exist):
```
Host spider
  HostName 192.168.149.1
  User hiwonder
  IdentityFile ~/.ssh/id_ed25519
  ServerAliveInterval 15
  ServerAliveCountMax 3
```
If the address contains a `%` (for example an IPv6 link-local address on a cable such as `fe80::...%en6`), write it
as `%%` in this file.

## Step 4: test it
```bash
ssh -o BatchMode=yes -o ConnectTimeout=8 spider 'hostname; uptime'
```
It must print the robot's name and how long it has been on, **without asking for a password**. If it asks for a
password, step 2 did not work. If you prefer another name than `spider`, use it in `~/.ssh/config` and either change
`ROBOT` in `lab/config.sh` or start each step as `ROBOT=<your name> zsh 1_start_sensors.sh`.

## Common problems
| Message | Meaning | What to do |
|---|---|---|
| `No route to host` / timeout | no network path | check the Wi-Fi network or cable; `ping` again |
| `Permission denied (publickey,password)` | key not accepted | repeat step 2 |
| `Host key verification failed` | the robot (or its address) is new to your laptop | make sure it is the right robot, then `ssh -o StrictHostKeyChecking=accept-new spider true` |
| `percent_expand: failed` | a single `%` in `HostName` | write `%%` |

## Check your understanding
1. Why do the lab scripts need key login rather than a password?
2. Which file decides which robot the scripts talk to?

Next: [3. How a LiDAR measures distance](03_how_lidar_measures_distance.md)
