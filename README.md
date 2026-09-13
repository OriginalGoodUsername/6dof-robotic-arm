# 6-DOF Robotic Arm

A 3D-printed arm controlled from Python through an Arduino, with Cartesian target entry, servo calibration, and gamepad control.

## Repository status

This is a partial source release. The local folder contains the control and calibration tools, but `kinematics.py` and the matching servo/stepper firmware are missing. The Cartesian controller and simulator will not run until those files are added. The firmware found in the original arm folder was a quadruped servo/DC-motor tester, so it is not included as arm firmware.

## Project work

- Analytical inverse kinematics with a gripper-pitch search, joint limits, and table-collision rejection.
- Two-pose linear calibration from joint angles to servo commands, with interpolation between poses.
- Matplotlib slider control with a 40 ms update timer, separate from input events. This is a nominal 25 Hz timer, not a measured rendering benchmark.
- Six servos through a PCA9685 and a NEMA-17 base stepper through an A4988.

The kinematics description comes from the build notes; its implementation is not in this source release.

## Files

| File | Purpose | Dependency still needed |
| --- | --- | --- |
| `arm.py` | Cartesian targets, calibration, and interpolated serial commands | `kinematics.py`; matching Arduino firmware for hardware use |
| `control3d.py` | Matplotlib reach, height, and base-yaw sliders | `kinematics.py`; `arm.py` for live control |
| `calibrate.py` | Two reference poses per joint; base steps per degree | Matching Arduino firmware |
| `gamepad_arm.py` | Manual servo and base control with a Logitech gamepad | Matching Arduino firmware |
| `calibration.json` | Calibration values from this build | Recalibrate for any other arm |

## Setup notes

Install Python dependencies with `python -m pip install -r requirements.txt`. These scripts use `COM14` at 115200 baud; set the port to match the connected Arduino. The expected serial commands are `channel,angle`, `STEP:count`, and `ROT:direction`, each terminated by a newline. No matching combined firmware is provided yet.

The shoulder servos form a mirrored pair, and `CHANNEL_MAP` reflects reversed physical wiring. Check both against the hardware before moving a joint. The gamepad script centres the servos when it starts; support the arm and check mechanical clearance first.

## Validation and remaining files

The published Python files were checked for syntax, and comment edits were checked against the original executable code. Hardware was not run during repository preparation.

Still to add: `kinematics.py`, matching Arduino firmware, any separate viewer, CAD files, and a short hardware demonstration. The original README's references to `visualize.py` and a zero-error IK test are not runnable from the available files.
