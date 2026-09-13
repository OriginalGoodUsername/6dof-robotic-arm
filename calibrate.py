#!/usr/bin/env python3
"""
Calibration tool — maps IK joint angles (degrees) to your real servo values.

For each joint you jog the servo to two reference poses:
    0 deg   = the link is IN LINE with the previous link (or horizontal for the
              shoulder)
    90 deg  = the link is PERPENDICULAR to the previous link (or vertical up)
From those two points it builds a linear map:  servo = m * joint_deg + b
and saves everything to  calibration.json  for arm.py / IK control to use.

The base (stepper) is calibrated separately as steps-per-degree.

Run: python calibrate.py with the Serial Monitor closed.
Requires matching servo/stepper firmware, which is not included here.
"""

import serial
import serial.tools.list_ports
import time
import json
import sys

SERIAL_PORT = "COM14"
BAUD_RATE   = 115200

# logical servo -> physical PCA9685 channel (reversed wiring)
CHANNEL_MAP = {0: 5, 1: 4, 2: 3, 3: 2, 4: 1, 5: 0}

# Which servo drives each kinematic joint
JOINT_SERVO = {"shoulder": 4, "elbow": 3, "wrist": 2}
SHOULDER_INVERSE_PARTNER = 5   # servo 5 mirrors servo 4

# Each joint: two reference poses as (description, signed_angle_deg).
# Signs match the IK convention: shoulder + is UP; elbow/wrist fold NEGATIVE
# (forearm/gripper curl AWAY from you and downward — the reaching direction).
REFS = {
    "shoulder": [("L1 HORIZONTAL, pointing straight out", 0.0),
                 ("L1 VERTICAL, pointing straight up", 90.0)],
    "elbow":    [("L2 IN LINE with L1 (arm straight)", 0.0),
                 ("L2 bent 90 deg, forearm pointing AWAY from you / DOWN", -90.0)],
    "wrist":    [("L3 IN LINE with L2 (gripper straight)", 0.0),
                 ("L3 bent 90 deg, gripper pointing AWAY from you / DOWN", -90.0)],
}


def connect():
    print("Ports:", ", ".join(p.device for p in serial.tools.list_ports.comports()))
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    except serial.SerialException as e:
        print(f"Could not open {SERIAL_PORT}: {e}")
        print("Close the Serial Monitor / other scripts, or fix SERIAL_PORT.")
        sys.exit(1)
    time.sleep(2)
    while ser.in_waiting:
        ser.readline()
    print(f"Connected to {SERIAL_PORT}\n")
    return ser


def send_servo(ser, logical, angle):
    angle = int(max(0, min(180, angle)))
    ch = CHANNEL_MAP.get(logical, logical)
    ser.write(f"{ch},{angle}\n".encode())


def apply_joint(ser, joint, servo_value):
    """Drive the servo(s) for a joint to a raw servo value."""
    send_servo(ser, JOINT_SERVO[joint], servo_value)
    if joint == "shoulder":
        send_servo(ser, SHOULDER_INVERSE_PARTNER, 180 - servo_value)  # mirror


def jog_to(ser, joint, description):
    """Interactively jog one joint's servo until the user says it's set.
    Returns the final raw servo value."""
    val = 90
    apply_joint(ser, joint, val)
    print(f"\n>>> Set the {joint.upper()} so that:  {description}")
    print("    Commands:  <number> set 0-180   |   +N / -N nudge   |   done")
    while True:
        cmd = input(f"    {joint} servo=[{val}] > ").strip().lower()
        if cmd == "done":
            return val
        if cmd.startswith("+"):
            val += int(cmd[1:] or 1)
        elif cmd.startswith("-"):
            val -= int(cmd[1:] or 1)
        else:
            try:
                val = int(cmd)
            except ValueError:
                print("    enter a number, +N, -N, or 'done'")
                continue
        val = max(0, min(180, val))
        apply_joint(ser, joint, val)


def calibrate_servo_joint(ser, joint):
    (desc_a, angle_a), (desc_b, angle_b) = REFS[joint]
    servo_a = jog_to(ser, joint, desc_a)
    servo_b = jog_to(ser, joint, desc_b)

    if servo_a == servo_b or angle_a == angle_b:
        print("  !! same value for both poses — recalibrate this joint later.")
        m, b = 1.0, servo_a
    else:
        # servo = m * angle + b, fit through the two (angle, servo) points
        m = (servo_b - servo_a) / (angle_b - angle_a)
        b = servo_a - m * angle_a
    print(f"  {joint}: servo = {m:.3f} * angle + {b:.1f}  "
          f"({angle_a:.0f}deg->{servo_a}, {angle_b:.0f}deg->{servo_b})")
    return {"servo": JOINT_SERVO[joint], "m": m, "b": b,
            "inverse_partner": SHOULDER_INVERSE_PARTNER if joint == "shoulder" else None}


def calibrate_base(ser):
    print("\n>>> BASE (stepper) — we'll measure steps per degree.")
    print("    Mark the base's current spot as 0 degrees.")
    input("    Press Enter when ready...")
    total = 0
    chunk = 20
    print("    Rotating in chunks. Type Enter to send another chunk,")
    print("    'b' to go back a chunk, or 'done' when the base has turned EXACTLY 90 deg.")
    while True:
        cmd = input(f"    steps so far = {total} > ").strip().lower()
        if cmd == "done":
            break
        if cmd == "b":
            ser.write(f"STEP:{-chunk}\n".encode()); total -= chunk
        else:
            ser.write(f"STEP:{chunk}\n".encode()); total += chunk
        time.sleep(0.3)
    steps_per_deg = total / 90.0 if total else 1.0
    print(f"  base: {steps_per_deg:.3f} steps per degree  ({total} steps for 90 deg)")
    return {"steps_per_deg": steps_per_deg}


def main():
    ser = connect()

    print("=== ARM CALIBRATION ===")
    print("Center everything first so nothing is jammed.")
    for logical in range(6):
        send_servo(ser, logical, 90)
    time.sleep(1)

    cal = {}
    for joint in ("shoulder", "elbow", "wrist"):
        cal[joint] = calibrate_servo_joint(ser, joint)

    cal["base"] = calibrate_base(ser)

    with open("calibration.json", "w") as f:
        json.dump(cal, f, indent=2)

    print("\nSaved calibration.json:")
    print(json.dumps(cal, indent=2))
    print("\nDone. arm.py will use this to drive the arm from IK targets.")
    ser.close()


if __name__ == "__main__":
    main()
