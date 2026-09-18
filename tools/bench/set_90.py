#!/usr/bin/env python3
"""
Send 90-degree commands to servo channels 0 through 5.

The bench mapping uses channels 4 and 5 as an inverse pair, centered at 90.
Serial format: channel,angle followed by a newline.
"""

import serial
import time
import sys

SERIAL_PORT = "COM14"   # change to your Arduino's port
BAUD_RATE   = 115200
HOME_ANGLE  = 90


def send(ser, channel, angle):
    ser.write(f"{channel},{int(angle)}\n".encode())
    time.sleep(0.05)


def main():
    print(f"Connecting to {SERIAL_PORT}...")
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
    except serial.SerialException as e:
        print(f"Connection failed: {e}")
        print("Close the Serial Monitor / other scripts and check the COM port.")
        sys.exit(1)

    print("Connected. Waiting for Arduino to initialize...")
    time.sleep(2)
    while ser.in_waiting:
        ser.readline()

    print(f"\nSetting all servos to {HOME_ANGLE} degrees...")
    for channel in range(6):
        send(ser, channel, HOME_ANGLE)
        label = ""
        if channel == 4:
            label = "  (inverse pair A)"
        elif channel == 5:
            label = "  (inverse pair B — centered with 4)"
        print(f"  channel {channel} -> {HOME_ANGLE}{label}")

    time.sleep(0.5)
    print("\nDone — all servos centered at 90. Servos 4 & 5 balanced.")
    ser.close()


if __name__ == "__main__":
    main()
