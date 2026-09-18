#!/usr/bin/env python3
"""
Test script: moves all 6 servos to 90 degrees one at a time.
Serial format matches Arduino: "servo,angle\n"
"""

import serial
import time
import sys

SERIAL_PORT = "COM14"  # Change to your Arduino's COM port
BAUD_RATE = 115200

SERVOS = [
    (0, "Gripper"),
    (1, "Wrist"),
    (2, "Gripper Leg (up/down)"),
    (3, "Second Leg (up/down)"),
    (4, "First Leg A (up/down)"),
    (5, "First Leg B (up/down, inverse of 4)"),      
]


def send_command(ser, servo, angle):
    command = f"{servo},{angle}\n"
    ser.write(command.encode())
    time.sleep(0.15)
    response = ""
    while ser.in_waiting:
        response += ser.readline().decode(errors="ignore").strip() + " "
    if response.strip():
        print(f"    Arduino: {response.strip()}")


def test_all_servos_to_90():
    print(f"Connecting to {SERIAL_PORT} at {BAUD_RATE} baud...")
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
    except serial.SerialException as e:
        print(f"Connection failed: {e}")
        print("Check that your Arduino is plugged in and SERIAL_PORT is correct.")
        sys.exit(1)

    print("Connected. Waiting for Arduino to initialize...")
    time.sleep(2)

    # Drain any startup messages
    while ser.in_waiting:
        ser.readline()

    print("\nMoving all servos to 90 degrees:\n")
    for servo_id, name in SERVOS:
        print(f"  Servo {servo_id} ({name}) -> 90°")
        send_command(ser, servo_id, 90)
        time.sleep(0.4)

    print("\nDone — all servos at 90 degrees.")
    ser.close()


if __name__ == "__main__":
    test_all_servos_to_90()
