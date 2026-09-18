#!/usr/bin/env python3
"""
Sweep test: moves each servo back and forth (45 -> 135 -> 45) one at a time.
Servo 4 and 5 always move inverse of each other.
"""

import serial
import time
import sys

SERIAL_PORT = "COM13"   # Change to your Arduino's COM port
BAUD_RATE   = 115200

LOW  = 45
MID  = 90
HIGH = 135
STEP = 5       # degrees per step
DELAY = 0.04   # seconds between steps (lower = faster sweep)

SERVOS = [
    (0, "Gripper"),
    (1, "Wrist"),
    (2, "Gripper Leg"),
    (3, "Second Leg"),
    (4, "First Leg A + B (inverse pair)"),
]


def send(ser, servo, angle):
    ser.write(f"{servo},{int(angle)}\n".encode())
    time.sleep(0.02)


def sweep_servo(ser, servo_id, name):
    print(f"\nSweeping Servo {servo_id} ({name}): {LOW}° -> {HIGH}° -> {LOW}°")

    for angle in range(MID, HIGH + 1, STEP):
        send(ser, servo_id, angle)
        time.sleep(DELAY)

    for angle in range(HIGH, LOW - 1, -STEP):
        send(ser, servo_id, angle)
        time.sleep(DELAY)

    for angle in range(LOW, MID + 1, STEP):
        send(ser, servo_id, angle)
        time.sleep(DELAY)

    print(f"  Servo {servo_id} back to {MID}°")


def sweep_lift_pair(ser):
    """Servo 4 and 5 move together but inverse of each other."""
    name = "First Leg A + B (inverse pair)"
    print(f"\nSweeping Servo 4 & 5 ({name}):")
    print(f"  4: {MID}° -> {HIGH}°   |   5: {MID}° -> {LOW}°")

    for angle in range(MID, HIGH + 1, STEP):
        send(ser, 4, angle)
        send(ser, 5, MID - (angle - MID))   # inverse
        time.sleep(DELAY)

    print(f"  4: {HIGH}° -> {LOW}°   |   5: {LOW}° -> {HIGH}°")
    for angle in range(HIGH, LOW - 1, -STEP):
        send(ser, 4, angle)
        send(ser, 5, MID + (MID - angle))   # inverse
        time.sleep(DELAY)

    print(f"  Both back to {MID}°")
    for angle in range(LOW, MID + 1, STEP):
        send(ser, 4, angle)
        send(ser, 5, MID - (angle - MID))   # inverse
        time.sleep(DELAY)

    send(ser, 4, MID)
    send(ser, 5, MID)


def main():
    print(f"Connecting to {SERIAL_PORT}...")
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
    except serial.SerialException as e:
        print(f"Connection failed: {e}")
        sys.exit(1)

    print("Connected. Waiting for Arduino to initialize...")
    time.sleep(2)
    while ser.in_waiting:
        ser.readline()

    # Start all servos at centre
    print("\nCentring all servos to 90°...")
    for i in range(6):
        send(ser, i, MID)
    time.sleep(1)

    # Sweep each servo individually
    for servo_id, name in [(0, "Gripper"), (1, "Wrist"), (2, "Gripper Leg"), (3, "Second Leg")]:
        sweep_servo(ser, servo_id, name)
        time.sleep(0.5)

    # Sweep the lift pair together
    sweep_lift_pair(ser)
    time.sleep(0.5)

    print("\nAll sweeps complete. Returning all servos to 90°.")
    for i in range(6):
        send(ser, i, MID)

    ser.close()
    print("Done.")


if __name__ == "__main__":
    main()
