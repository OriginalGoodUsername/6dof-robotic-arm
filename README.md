# 6-DOF Robotic Arm

I designed and assembled this 3D-printed arm with six servos, including a mirrored shoulder pair, and a NEMA-17 stepper base. A PCA9685 drives the servos and an A4988 drives the stepper. Python communicates with the Arduino over serial.

The control tools cover typed Cartesian targets, a 3D slider view, gamepad input, and joint calibration. Two reference poses per joint define the angle-to-servo mapping; base calibration records steps per degree.

![Blue arm holding a black object in its gripper, with electronics beside it](media/1000010278.jpg)

![Arm, electronics and gamepad beside a laptop showing the 3D arm plot](media/1000010285.jpg)

![Matplotlib arm view with Reach, Height and Base yaw sliders](media/RoboticArmSoftware.png)

## Source guide

| File | Purpose |
| --- | --- |
| [arm.py](arm.py) | Calls `kinematics`, applies calibration, interpolates joint commands, and sends servo angles and base steps. |
| [control3d.py](control3d.py) | Matplotlib reach, height and base-yaw controls with a 3D plot and optional live serial output. |
| [calibrate.py](calibrate.py) | Records two reference poses per joint and base steps per degree. |
| [gamepad_arm.py](gamepad_arm.py) | Manual servo and continuous base control using Logitech Dual Action mappings. |
| [calibration.json](calibration.json) | Joint mappings and base calibration values from this build. |
| [tools/bench/](tools/bench/) | Manual servo, stepper and I2C checks in Python and Arduino sketches. |

The bench folder includes servo centering and sweep scripts, separate servo and stepper gamepad tools, an I2C scanner, and standalone PCA9685/A4988 sketches. `servo_serial` accepts `channel,angle`; `stepper_serial` accepts a signed step count or `dNNN` pulse delay. The stepper gamepad tool sends `ROT:direction` commands.

Python packages are listed in [requirements.txt](requirements.txt). The PCA9685 sketches use Wire and Adafruit PWM Servo Driver. Port constants, channel maps, pulse limits and calibration values reflect this arm. The main scripts use `COM14`; `test_sweep.py` uses `COM13`. `arm.py` and `calibrate.py` use `calibration.json` in the working directory. The gamepad and calibration tools center the servos at startup, so support the arm and check clearance before connecting.
