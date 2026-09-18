#!/usr/bin/env python3
"""
Servo-only gamepad controller for Logitech Dual Action (4 axes, 12 buttons).

Controls:
  Servo 0 (Gripper)    : A / B buttons        (open / close)
  Servo 1 (Wrist)      : X / Y buttons        (two directions)
  Servo 2 (Grip leg)   : LEFT  joystick up/down
  Servo 3 (Second leg) : RIGHT joystick up/down
  Servo 4 & 5 (1st leg): LEFT / RIGHT trigger (buttons on this controller)
  Start button         : print positions
  Back  button         : quit

NOTE: On the Logitech Dual Action, press the MODE button so the analog LED is
ON to enable analog stick values.

Button/axis numbers can differ per controller. If a button does the wrong
thing, watch the "button N pressed" debug line and change the constants below.
"""

import os
os.environ["SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS"] = "1"

import pygame
import serial
import serial.tools.list_ports
import time
import sys

SERIAL_PORT = "COM14"   # must match your Arduino's port (see list at startup)
BAUD_RATE   = 115200

STEP_SIZE   = 2
DEADZONE    = 0.30   # raised to ignore stick drift / jitter near center
LOOP_HZ     = 30
DEBUG       = True

# Servo channels (logical names)
GRIPPER, WRIST, GRIP_LEG, SEC_LEG, LIFT_A, LIFT_B = 0, 1, 2, 3, 4, 5

# Physical wiring remap: logical servo -> actual PCA9685 channel
# Your servos are wired in reverse, so logical 0 drives physical channel 5, etc.
# If the tester shows a different order, just edit this map.
CHANNEL_MAP = {0: 5, 1: 4, 2: 3, 3: 2, 4: 1, 5: 0}

# Logitech Dual Action button numbers (standard). Edit if yours differ.
BTN_X = 0    # square  -> wrist one way
BTN_A = 1    # cross   -> gripper open
BTN_B = 2    # circle  -> gripper close
BTN_Y = 3    # triangle-> wrist other way
BTN_LT = 6   # L2 trigger -> lift up
BTN_RT = 7   # R2 trigger -> lift down
BTN_BACK  = 8
BTN_START = 9

# Axes
AXIS_LEFT_Y  = 1   # left  stick up/down
AXIS_RIGHT_Y = 3   # right stick up/down

# Invert a stick's direction (set to -1 to flip up/down, 1 for normal)
INVERT_LEFT_Y  = 1
INVERT_RIGHT_Y = -1   # right stick reversed: up is down, down is up


def list_ports():
    print("Available COM ports:")
    ports = list(serial.tools.list_ports.comports())
    if not ports:
        print("  (none found — is the Arduino plugged in?)")
    for p in ports:
        print(f"  {p.device} - {p.description}")
    print()


class ServoController:
    def __init__(self):
        self.angles = {i: 90 for i in range(6)}
        list_ports()

        try:
            self.ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
            print(f"Connected to {SERIAL_PORT}")
            time.sleep(2)
            while self.ser.in_waiting:
                print("  Arduino says:", self.ser.readline().decode(errors="ignore").strip())
        except serial.SerialException as e:
            print(f"\n*** Could not open {SERIAL_PORT}: {e}")
            print("*** Set SERIAL_PORT to one of the ports listed above.")
            sys.exit(1)

        pygame.init()
        pygame.display.set_mode((420, 160))
        pygame.display.set_caption("Servo Gamepad Control")

        if pygame.joystick.get_count() == 0:
            print("*** No gamepad detected.")
            sys.exit(1)

        self.js = pygame.joystick.Joystick(0)
        self.js.init()
        print(f"Gamepad: {self.js.get_name()}  (axes {self.js.get_numaxes()}, buttons {self.js.get_numbuttons()})")

        self.home()

    def home(self):
        """Drive every servo to 90 so the 4/5 inverse pair starts centered."""
        print("Homing all servos to 90...")
        for servo in range(6):
            channel = CHANNEL_MAP.get(servo, servo)
            self.ser.write(f"{channel},90\n".encode())
            self.angles[servo] = 90
            time.sleep(0.05)
        time.sleep(0.5)

    def send(self, servo, angle):
        angle = int(max(0, min(180, angle)))
        if angle == self.angles[servo]:
            return
        channel = CHANNEL_MAP.get(servo, servo)   # remap to physical channel
        self.ser.write(f"{channel},{angle}\n".encode())
        self.angles[servo] = angle
        if DEBUG:
            print(f"  -> servo {servo} (ch {channel}) = {angle}")

    def move(self, servo, delta):
        self.send(servo, self.angles[servo] + delta)

    def axis(self, n):
        try:
            return self.js.get_axis(n)
        except Exception:
            return 0.0

    def button(self, n):
        try:
            return self.js.get_button(n)
        except Exception:
            return False

    def update(self):
        # Servo 2 (Gripper leg) - LEFT stick up/down
        ly = self.axis(AXIS_LEFT_Y) * INVERT_LEFT_Y
        if abs(ly) > DEADZONE:
            self.move(GRIP_LEG, int(ly * STEP_SIZE))

        # Servo 3 (Second leg) - RIGHT stick up/down (reversed)
        ry = self.axis(AXIS_RIGHT_Y) * INVERT_RIGHT_Y
        if abs(ry) > DEADZONE:
            self.move(SEC_LEG, int(ry * STEP_SIZE))

        # Servo 0 (Gripper) - A / B buttons
        if self.button(BTN_A):
            self.move(GRIPPER,  STEP_SIZE)
        elif self.button(BTN_B):
            self.move(GRIPPER, -STEP_SIZE)

        # Servo 1 (Wrist) - X / Y buttons
        if self.button(BTN_X):
            self.move(WRIST,  STEP_SIZE)
        elif self.button(BTN_Y):
            self.move(WRIST, -STEP_SIZE)

        # Servo 4 & 5 (First leg) - L / R triggers (inverse pair)
        if self.button(BTN_LT):
            self.move(LIFT_A,  STEP_SIZE)
            self.move(LIFT_B, -STEP_SIZE)
        elif self.button(BTN_RT):
            self.move(LIFT_A, -STEP_SIZE)
            self.move(LIFT_B,  STEP_SIZE)

    def status(self):
        labels = ["Gripper", "Wrist", "Gripper Leg", "Second Leg", "Lift A", "Lift B"]
        print("\n--- positions ---")
        for i, l in enumerate(labels):
            print(f"  {i} {l:12s}: {self.angles[i]}")
        print()

    def run(self):
        print("\nControls: A/B=Gripper, X/Y=Wrist, LStick=Servo2, RStick=Servo3,")
        print("          L/R trigger=Servo4+5, Start=status, Back=quit")
        print("(If a button is wrong, note the 'button N pressed' number and edit the constants.)\n")
        clock = pygame.time.Clock()
        running = True
        try:
            while running:
                for e in pygame.event.get():
                    if e.type == pygame.QUIT:
                        running = False
                    elif e.type == pygame.JOYBUTTONDOWN:
                        if DEBUG:
                            print(f"  [button {e.button} pressed]")
                        if e.button == BTN_START:
                            self.status()
                        elif e.button == BTN_BACK:
                            running = False
                self.update()
                clock.tick(LOOP_HZ)
        except KeyboardInterrupt:
            pass
        finally:
            self.ser.close()
            pygame.quit()


if __name__ == "__main__":
    ServoController().run()
