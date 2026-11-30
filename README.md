# 6-DOF Robotic Arm

I designed and assembled a 3D-printed arm with six servos, including a mirrored shoulder pair, on a NEMA-17 stepper base. I wrote the Python control tools and the Arduino Uno firmware. Python solves inverse kinematics for typed XYZ targets and streams joint commands over serial to an Arduino Uno, which drives the servos through a PCA9685 and the base through an A4988.

**Project by Vraj Patel · January to March 2026** · Write-up and 3D demo: [originalgoodusername.github.io/projects/robotic-arm/](https://originalgoodusername.github.io/projects/robotic-arm/)

![Blue arm holding a black object in its gripper, with electronics beside it](media/1000010278.jpg)

<!-- HERO SLOT: a 10-second GIF of the arm reaching a typed coordinate, side view, laptop in frame, saved as media/arm-reach.gif, would go above this photo. -->

## Features

- **Typed targets:** enter `x y z` in centimetres with an optional gripper pitch in degrees; the arm moves there if every joint stays in range, otherwise it reports why not.
- **Free wrist pitch:** leave the pitch out and the solver searches for one that keeps all joints within their limits.
- **3D slider control:** Reach, Height and Base yaw sliders with a live Matplotlib 3D model, optionally driving the real arm.
- **Two-pose calibration:** each joint's angle-to-servo mapping is fitted from two reference poses; the base is calibrated in steps per degree.
- **Smooth moves:** joint commands are interpolated over 40 steps, 20 ms apart.
- **Gamepad control:** direct joint and continuous base control from a gamepad.
- **Bench tools:** servo, stepper and I2C checks in Python and Arduino.

## Hardware

| Part | Role |
|---|---|
| 3D-printed arm | Structure, my design |
| 2 × Miuzei 20 kg high-torque metal-gear digital servos | Mirrored shoulder pair at the base of the arm |
| 4 × MG996R | Elbow, wrist pitch, gripper orientation and gripper opening | <!-- src: RoboticArm/6-DOF robotic arm.txt -->
| NEMA-17 stepper + A4988 driver | Base rotation (STEP on D3, DIR on D4) |
| PCA9685 16-channel PWM driver | Servo signals, I2C address 0x40 (SDA A4, SCL A5) |
| Arduino Uno | Serial command receiver |

I started with MG996R servos at the shoulder. The Miuzei pair now carries the arm's weight on a metal servo horn. The NEMA-17 stepper turns the base.

## Architecture

```mermaid
flowchart LR
    U[Typed target or sliders] --> K[Inverse kinematics]
    K --> C[calibration.json mapping]
    C --> I[Interpolation, 40 steps]
    I -->|serial 115200: ch,angle / STEP:n / ROT:d| A[Arduino Uno]
    A -->|I2C| P[PCA9685] --> S[6 servos]
    A --> D[A4988] --> B[NEMA-17 base]
```

The servo channels are wired in reverse order, so every script maps logical servo numbers to physical PCA9685 channels (`CHANNEL_MAP`). The shoulder partner always receives `180 − value`. There is no position feedback: the base tracks commanded steps.

## Source guide

| File | Purpose |
| --- | --- |
| [arm.py](arm.py) | Calls `kinematics`, applies calibration, interpolates joint commands and sends servo angles and base steps. `--sim` prints commands instead. |
| [control3d.py](control3d.py) | Matplotlib reach, height and base-yaw controls with a 3D plot; `--live` drives the arm. |
| [calibrate.py](calibrate.py) | Records two reference poses per joint plus base steps per degree. |
| [gamepad_arm.py](gamepad_arm.py) | Manual servo and continuous base control using Logitech Dual Action mappings. |
| [calibration.json](calibration.json) | Joint mappings and base calibration values from this build. |
| [robot_arm_control/robot_arm_control.ino](robot_arm_control/robot_arm_control.ino) | Arduino Uno firmware: `ch,angle`, `STEP:n` and `ROT:d` over serial, non-blocking stepping. |
| [tools/bench/](tools/bench/) | Manual servo, stepper and I2C checks in Python and Arduino sketches. |

The bench folder includes servo centring and sweep scripts, separate servo and stepper gamepad tools, an I2C scanner plus standalone PCA9685 and A4988 sketches. `servo_serial` accepts `channel,angle`; `stepper_serial` accepts a signed step count or a `dNNN` pulse delay. The stepper gamepad tool sends `ROT:direction` commands.

## Setup and build

1. Install the Python packages listed in [requirements.txt](requirements.txt) with `python -m pip install -r requirements.txt` (pyserial, pygame, Matplotlib, NumPy).
2. The PCA9685 sketches use Wire and the Adafruit PWM Servo Driver library. Install the Adafruit library in the Arduino IDE and upload `robot_arm_control/robot_arm_control.ino` to the Uno. Serial runs at 115200 baud, one command per line.
3. Set the port: the main scripts use `COM14`; `test_sweep.py` uses `COM13`.
4. Run `python calibrate.py` once; `arm.py` and `calibrate.py` read `calibration.json` from the working directory.
5. Run `python gamepad_arm.py` for manual control. With the separate `kinematics` module installed, run `python arm.py` (or `python arm.py --sim` without hardware) and type a target such as `25 10 20`.

The port settings, channel map, pulse limits and calibration values match this arm. The Uno resets when a script connects, which centres every servo at 90 degrees. The gamepad and calibration tools also centre the servos at startup. Support the arm and check clearance before connecting.

## Status

- Python control, calibration, gamepad and bench tools: published.
- Arduino Uno firmware: published (November 2026).
- The `kinematics` module that `arm.py` and `control3d.py` import is not in this repository yet, so those two scripts will not run from a fresh clone. Calibration, gamepad control and the bench tools do not need it.

![Arm, electronics and gamepad beside a laptop showing the 3D arm plot](media/1000010285.jpg)

![Matplotlib arm view with Reach, Height and Base yaw sliders](media/RoboticArmSoftware.png)
