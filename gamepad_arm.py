#!/usr/bin/env python3
"""
Gamepad control for six arm servos and a base stepper.
For Logitech Dual Action (D mode). Press MODE so the analog LED is ON.

Controls:
  A / B buttons     : Servo 0 (Gripper)  open / close
  X / Y buttons     : Servo 1 (Wrist)
  LEFT  stick U/D   : Servo 2 (Gripper leg)
  RIGHT stick U/D   : Servo 3 (Second leg)   [reversed]
  LT / RT triggers  : Servo 4 & 5 (First leg, inverse pair)
  L1 / R1 (or D-pad): Base rotation (smooth, continuous)
  Start             : print servo positions
  Back              : quit

Requires matching Arduino servo and ROT: stepper firmware, not included here.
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

STEP_SIZE   = 1.5    # max degrees moved per frame (at full stick / button)
LIFT_STEP   = 0.6    # smaller step for the paired shoulder servos
DEADZONE    = 0.30
LOOP_HZ     = 50     # higher rate = smoother, finer motion
DEBUG       = True

# Servo channels (logical names)
GRIPPER, WRIST, GRIP_LEG, SEC_LEG, LIFT_A, LIFT_B = 0, 1, 2, 3, 4, 5

# Physical wiring remap: logical servo -> actual PCA9685 channel (reversed)
CHANNEL_MAP = {0: 5, 1: 4, 2: 3, 3: 2, 4: 1, 5: 0}

# Logitech Dual Action buttons
BTN_X = 0
BTN_A = 1
BTN_B = 2
BTN_Y = 3
BTN_L1 = 4   # base rotate one way
BTN_R1 = 5   # base rotate other way
BTN_LT = 6   # lift up   (servo 4 & 5)
BTN_RT = 7   # lift down (servo 4 & 5)
BTN_BACK  = 8
BTN_START = 9

# Axes
AXIS_LEFT_Y  = 1
AXIS_RIGHT_Y = 3
INVERT_LEFT_Y  = 1
INVERT_RIGHT_Y = -1


def list_ports():
    print("Available COM ports:")
    for p in serial.tools.list_ports.comports():
        print(f"  {p.device} - {p.description}")
    print()


class ArmController:
    def __init__(self):
        self.pos = {i: 90.0 for i in range(6)}   # smooth float position
        self.angles = {i: 90 for i in range(6)}  # last integer sent (for dedup)
        self._rot = 0
        list_ports()

        try:
            self.ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
            print(f"Connected to {SERIAL_PORT}")
            time.sleep(2)
            while self.ser.in_waiting:
                print("  Arduino says:", self.ser.readline().decode(errors="ignore").strip())
        except serial.SerialException as e:
            print(f"\n*** Could not open {SERIAL_PORT}: {e}")
            print("*** Close the Serial Monitor / other scripts, or fix SERIAL_PORT.")
            sys.exit(1)

        pygame.init()
        pygame.display.set_mode((440, 180))
        pygame.display.set_caption("Robot Arm — Full Control")

        if pygame.joystick.get_count() == 0:
            print("*** No gamepad detected.")
            sys.exit(1)

        self.js = pygame.joystick.Joystick(0)
        self.js.init()
        print(f"Gamepad: {self.js.get_name()}  (axes {self.js.get_numaxes()}, buttons {self.js.get_numbuttons()})")

        self.home()

    def home(self):
        print("Homing all servos to 90...")
        for servo in range(6):
            channel = CHANNEL_MAP.get(servo, servo)
            self.ser.write(f"{channel},90\n".encode())
            self.pos[servo] = 90.0
            self.angles[servo] = 90
            time.sleep(0.05)
        time.sleep(0.5)

    # commands

    def move(self, servo, delta):
        """Accumulate a (possibly fractional) delta and only send when the
        rounded angle changes — gives smooth 1-degree-granular motion."""
        self.pos[servo] = max(0.0, min(180.0, self.pos[servo] + delta))
        angle = int(round(self.pos[servo]))
        if angle == self.angles[servo]:
            return
        channel = CHANNEL_MAP.get(servo, servo)
        self.ser.write(f"{channel},{angle}\n".encode())
        self.angles[servo] = angle
        if DEBUG:
            print(f"  -> servo {servo} (ch {channel}) = {angle}")

    def set_rotation(self, direction):
        """Base rotation — send ROT only when direction changes."""
        if direction == self._rot:
            return
        self._rot = direction
        self.ser.write(f"ROT:{direction}\n".encode())
        if DEBUG:
            print(f"  -> ROT:{direction}")

    # inputs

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

    def hat_x(self):
        try:
            return self.js.get_hat(0)[0]
        except Exception:
            return 0

    # main update

    def update(self):
        # Servo 2 — LEFT stick (proportional: push more = move faster)
        ly = self.axis(AXIS_LEFT_Y) * INVERT_LEFT_Y
        if abs(ly) > DEADZONE:
            self.move(GRIP_LEG, ly * STEP_SIZE)

        # Servo 3 — RIGHT stick (reversed)
        ry = self.axis(AXIS_RIGHT_Y) * INVERT_RIGHT_Y
        if abs(ry) > DEADZONE:
            self.move(SEC_LEG, ry * STEP_SIZE)

        # Servo 0 — Gripper (A/B)
        if self.button(BTN_A):
            self.move(GRIPPER,  STEP_SIZE)
        elif self.button(BTN_B):
            self.move(GRIPPER, -STEP_SIZE)

        # Servo 1 — Wrist (X/Y)
        if self.button(BTN_X):
            self.move(WRIST,  STEP_SIZE)
        elif self.button(BTN_Y):
            self.move(WRIST, -STEP_SIZE)

        # Servo 4 & 5 — First leg inverse pair (LT/RT), slower & gentler
        if self.button(BTN_LT):
            self.move(LIFT_A,  LIFT_STEP)
            self.move(LIFT_B, -LIFT_STEP)
        elif self.button(BTN_RT):
            self.move(LIFT_A, -LIFT_STEP)
            self.move(LIFT_B,  LIFT_STEP)

        # Base rotation — L1/R1 or D-pad
        hx = self.hat_x()
        if self.button(BTN_R1) or hx == 1:
            self.set_rotation(1)
        elif self.button(BTN_L1) or hx == -1:
            self.set_rotation(-1)
        else:
            self.set_rotation(0)

    def status(self):
        labels = ["Gripper", "Wrist", "Gripper Leg", "Second Leg", "Lift A", "Lift B"]
        print("\n--- positions ---")
        for i, l in enumerate(labels):
            print(f"  {i} {l:12s}: {self.angles[i]}")
        print()

    def run(self):
        print("\nA/B=Gripper  X/Y=Wrist  LStick=Servo2  RStick=Servo3")
        print("LT/RT=Servo4+5  L1/R1(or D-pad)=Base  Start=status  Back=quit\n")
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
            self.set_rotation(0)   # stop base on exit
            self.ser.close()
            pygame.quit()


if __name__ == "__main__":
    ArmController().run()
