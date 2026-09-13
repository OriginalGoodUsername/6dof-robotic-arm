#!/usr/bin/env python3
"""
arm.py — drive the real robotic arm from IK targets.

Takes a Cartesian target (x, y, z), solves inverse kinematics, applies the
per-joint calibration (calibration.json), and sends smooth servo + stepper
commands to the Arduino.

Usage:
    python arm.py                 # interactive: type "x y z [pitch]"
    python arm.py --sim           # no hardware; prints what it would send

Requires Arduino firmware accepting servo, STEP:, and ROT: commands.
The matching firmware and kinematics.py are not included in this release.
"""

import argparse
import json
import math
import sys
import time

import kinematics as k

SERIAL_PORT = "COM14"
BAUD_RATE   = 115200

# logical servo -> physical PCA9685 channel (reversed wiring)
CHANNEL_MAP = {0: 5, 1: 4, 2: 3, 3: 2, 4: 1, 5: 0}
JOINT_SERVO = {"shoulder": 4, "elbow": 3, "wrist": 2}
SHOULDER_PARTNER = 5

MOVE_STEPS = 40      # interpolation steps per move (higher = smoother)
MOVE_DELAY = 0.02    # seconds between interpolation steps

# Optional 180-degree target rotation. A large base swing can jam the arm;
# align the base physically and leave this disabled unless clearance is checked.
FLIP_REACH_180 = False


def load_calibration():
    try:
        with open("calibration.json") as f:
            cal = json.load(f)
        print("Loaded calibration.json")
        return cal, True
    except FileNotFoundError:
        print("!! calibration.json not found - using rough default mapping.")
        print("!! Run  python calibrate.py  for accurate motion.")
        # Uncalibrated fallback: servo = angle + 90, then clamped.
        default = {j: {"servo": s, "m": 1.0, "b": 90.0,
                       "inverse_partner": SHOULDER_PARTNER if j == "shoulder" else None}
                   for j, s in JOINT_SERVO.items()}
        default["base"] = {"steps_per_deg": 200.0 / 360.0}
        return default, False


class Arm:
    def __init__(self, simulate=False):
        self.sim = simulate
        self.cal, self.calibrated = load_calibration()
        self.base_angle = 0.0                     # tracked stepper position (deg)
        # Assumed initial joint angles; no position feedback.
        self.cur = {"base": 0.0, "shoulder": 90.0, "elbow": -90.0, "wrist": 0.0}
        self.ser = None
        if not simulate:
            self._connect()

    # serial

    def _connect(self):
        import serial
        import serial.tools.list_ports
        print("Ports:", ", ".join(p.device for p in serial.tools.list_ports.comports()))
        try:
            self.ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        except serial.SerialException as e:
            print(f"Could not open {SERIAL_PORT}: {e}")
            print("Close the Serial Monitor / other scripts, or fix SERIAL_PORT.")
            sys.exit(1)
        time.sleep(2)
        while self.ser.in_waiting:
            self.ser.readline()
        print(f"Connected to {SERIAL_PORT}")

    def _write(self, line):
        if self.sim:
            print("   [sim]", line.strip())
        else:
            self.ser.write(line.encode())

    def _send_servo(self, logical, value):
        value = int(max(0, min(180, value)))
        ch = CHANNEL_MAP.get(logical, logical)
        self._write(f"{ch},{value}\n")

    # angle -> servo

    def joint_to_servo(self, joint, angle_deg):
        c = self.cal[joint]
        return c["m"] * angle_deg + c["b"]

    def _apply_pose(self, angles):
        """Send the servo joints (shoulder/elbow/wrist) for a set of angles."""
        for joint in ("shoulder", "elbow", "wrist"):
            v = self.joint_to_servo(joint, angles[joint])
            self._send_servo(JOINT_SERVO[joint], v)
            if joint == "shoulder":
                self._send_servo(SHOULDER_PARTNER, 180 - v)   # inverse pair

    def _rotate_base_to(self, base_deg):
        delta_deg = base_deg - self.base_angle
        steps = int(round(delta_deg * self.cal["base"]["steps_per_deg"]))
        if steps != 0:
            self._write(f"STEP:{steps}\n")
            self.base_angle = base_deg

    # high level

    def home(self):
        print("Homing to a neutral pose...")
        self.move_to(25, 0, 20, gripper_pitch=0.0)

    def move_to(self, x, y, z, gripper_pitch=None, smooth=True):
        x, y = self._remap(x, y)
        angles, valid, reason = k.inverse_kinematics(x, y, z, gripper_pitch)
        if angles is None or not valid:
            print(f"  [X] cannot reach ({x}, {y}, {z}): {reason}")
            return False

        print(f"  [OK] ({x}, {y}, {z})  base={angles['base']:.0f} "
              f"shoulder={angles['shoulder']:.0f} elbow={angles['elbow']:.0f} "
              f"wrist={angles['wrist']:.0f}")

        if smooth:
            self._interpolate(angles)
        else:
            self._apply_pose(angles)
            self._rotate_base_to(angles["base"])

        self.cur = angles
        return True

    def _remap(self, x, y):
        """Map a world target to the arm's physical orientation."""
        if FLIP_REACH_180:
            return -x, -y
        return x, y

    def apply_target(self, x, y, z, gripper_pitch=None):
        """Solve IK and send immediately (no interpolation) — for live control
        from sliders/gamepad. Returns (angles, ok, reason)."""
        x, y = self._remap(x, y)
        angles, valid, reason = k.inverse_kinematics(x, y, z, gripper_pitch)
        if angles is None or not valid:
            return angles, False, reason
        self._apply_pose(angles)
        self._rotate_base_to(angles["base"])
        self.cur = angles
        return angles, True, reason

    def _interpolate(self, target):
        """Interpolate joint commands over MOVE_STEPS."""
        start = dict(self.cur)
        for i in range(1, MOVE_STEPS + 1):
            f = i / MOVE_STEPS
            mid = {j: start[j] + (target[j] - start[j]) * f
                   for j in ("base", "shoulder", "elbow", "wrist")}
            self._apply_pose(mid)
            self._rotate_base_to(mid["base"])
            if not self.sim:
                time.sleep(MOVE_DELAY)

    def close(self):
        if self.ser:
            self.ser.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", action="store_true", help="no hardware, print commands")
    args = ap.parse_args()

    arm = Arm(simulate=args.sim)

    print(f"\nReach up to ~{k.MAX_REACH:.0f} cm.  Type a target:  x y z [pitch]")
    print("pitch: 0 = gripper level, -90 = pointing down.  'q' to quit.\n")

    try:
        while True:
            raw = input("target > ").strip()
            if raw.lower() in ("q", "quit", "exit"):
                break
            try:
                vals = [float(v) for v in raw.split()]
                x, y, z = vals[0], vals[1], vals[2]
                pitch = vals[3] if len(vals) > 3 else None   # None = free wrist
            except (ValueError, IndexError):
                print("  enter: x y z   e.g.  25 10 20")
                continue
            arm.move_to(x, y, z, gripper_pitch=pitch)
    except KeyboardInterrupt:
        pass
    finally:
        arm.close()
        print("Done.")


if __name__ == "__main__":
    main()
