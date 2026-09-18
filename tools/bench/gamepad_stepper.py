#!/usr/bin/env python3
"""
Stepper-only gamepad test (Logitech Dual Action, D mode).
Sends ROT:direction commands for continuous base rotation.

Controls:
  L1 button (4)  : rotate base one way   (hold to keep turning)
  R1 button (5)  : rotate base other way (hold to keep turning)
  D-pad Left/Right: same as L1/R1 (alternative)
  Back button (8): quit

Requires an Arduino receiver that handles ROT:direction commands.
"""

import os
os.environ["SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS"] = "1"

import pygame
import serial
import serial.tools.list_ports
import time
import sys

SERIAL_PORT   = "COM14"   # must match your Arduino's port (see list at startup)
BAUD_RATE     = 115200

STEPS_PER_TICK = 8    # unused by the ROT command path
LOOP_HZ        = 20   # gamepad polling rate limit
DEBUG          = True

# Logitech Dual Action button numbers
BTN_L1   = 4
BTN_R1   = 5
BTN_BACK = 8


def list_ports():
    print("Available COM ports:")
    ports = list(serial.tools.list_ports.comports())
    if not ports:
        print("  (none found — is the Arduino plugged in?)")
    for p in ports:
        print(f"  {p.device} - {p.description}")
    print()


class StepperTester:
    def __init__(self):
        self._rot = 0   # current rotation direction sent to the Arduino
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
        pygame.display.set_mode((420, 140))
        pygame.display.set_caption("Stepper Gamepad Test")

        if pygame.joystick.get_count() == 0:
            print("*** No gamepad detected.")
            sys.exit(1)

        self.js = pygame.joystick.Joystick(0)
        self.js.init()
        print(f"Gamepad: {self.js.get_name()}  (axes {self.js.get_numaxes()}, buttons {self.js.get_numbuttons()})")

    def set_rotation(self, direction):
        """Send ROT only when the direction changes (start/stop), not every frame."""
        if direction == self._rot:
            return
        self._rot = direction
        self.ser.write(f"ROT:{direction}\n".encode())
        if DEBUG:
            print(f"  -> ROT:{direction}")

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

    def run(self):
        print("\nControls: L1 / R1 (or D-pad L/R) = rotate base, Back = quit")
        print("(If the buttons are wrong, watch 'button N pressed' and edit BTN_L1/BTN_R1.)\n")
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
                        if e.button == BTN_BACK:
                            running = False

                hx = self.hat_x()

                if self.button(BTN_R1) or hx == 1:
                    self.set_rotation(1)
                elif self.button(BTN_L1) or hx == -1:
                    self.set_rotation(-1)
                else:
                    self.set_rotation(0)   # released -> stop

                clock.tick(LOOP_HZ)
        except KeyboardInterrupt:
            pass
        finally:
            self.set_rotation(0)   # make sure the base stops on exit
            self.ser.close()
            pygame.quit()


if __name__ == "__main__":
    StepperTester().run()
