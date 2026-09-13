#!/usr/bin/env python3
"""
Reach, height, and base-yaw sliders for simulation or live arm control.

    python control3d.py           # simulation only
    python control3d.py --live    # also move the real servos + base

Plot artists are reused. A 40 ms timer handles changed targets separately
from slider events; actual redraw rate depends on the calculation and backend.
Requires the missing kinematics.py module.

Requires: matplotlib numpy   (+ pyserial for --live)
"""

import argparse
import math
import time
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
from matplotlib.widgets import Slider

import kinematics as k

SEND_INTERVAL = 0.06   # seconds between serial updates (throttle)


class Controller3D:
    def __init__(self, live=False):
        self.reach = 30.0
        self.height = 20.0
        self.base_deg = 0.0
        self.arm = None
        self._last_send = 0.0
        self._dirty = True

        if live:
            from arm import Arm
            self.arm = Arm(simulate=False)
            print("LIVE: sliders drive the real arm (servos + base).")

        self.fig = plt.figure(figsize=(9, 8))
        self.ax = self.fig.add_subplot(111, projection="3d")
        plt.subplots_adjust(left=0.05, right=0.95, bottom=0.26, top=0.97)

        reach = k.MAX_REACH
        # static scene, drawn once
        self.ax.plot([-reach, reach, reach, -reach, -reach],
                     [-reach, -reach, reach, reach, -reach],
                     [0, 0, 0, 0, 0], color="gray", alpha=0.3)
        self.ax.set_xlim(-reach, reach); self.ax.set_ylim(-reach, reach)
        self.ax.set_zlim(0, reach)
        self.ax.set_xlabel("X"); self.ax.set_ylabel("Y"); self.ax.set_zlabel("Z")

        # dynamic artists, created once, updated each tick
        (self.arm_line,) = self.ax.plot([], [], [], "-o", lw=4, ms=6, color="#1f77b4")
        (self.tip_dot,)  = self.ax.plot([], [], [], "o", ms=9, color="green")
        (self.target_dot,) = self.ax.plot([], [], [], "*", ms=16, color="green")

        # sliders
        ax_r = plt.axes([0.20, 0.15, 0.60, 0.03])
        ax_h = plt.axes([0.20, 0.10, 0.60, 0.03])
        ax_b = plt.axes([0.20, 0.05, 0.60, 0.03])
        self.s_reach = Slider(ax_r, "Reach",  5, reach, valinit=self.reach)
        self.s_height = Slider(ax_h, "Height", 0, reach, valinit=self.height)
        self.s_base = Slider(ax_b, "Base yaw", -120, 120, valinit=self.base_deg)
        for s in (self.s_reach, self.s_height, self.s_base):
            s.on_changed(self._on_change)

        self._timer = self.fig.canvas.new_timer(interval=40)   # ~25 FPS
        self._timer.add_callback(self._tick)
        self._timer.start()
        self._update()

    def _on_change(self, _):
        # Store targets for the next timer update.
        self.reach = self.s_reach.val
        self.height = self.s_height.val
        self.base_deg = self.s_base.val
        self._dirty = True

    def _tick(self):
        if self._dirty:
            self._dirty = False
            self._update()

    def _target_xyz(self):
        th = math.radians(self.base_deg)
        return self.reach * math.cos(th), self.reach * math.sin(th), self.height

    def _update(self):
        x, y, z = self._target_xyz()
        angles, ok, reason = k.inverse_kinematics(x, y, z)

        if angles is not None:
            fk = k.forward_kinematics(angles["base"], angles["shoulder"],
                                      angles["elbow"], angles["wrist"])
            order = ["base", "shoulder", "elbow", "wrist", "tip"]
            xs = [fk[p][0] for p in order]
            ys = [fk[p][1] for p in order]
            zs = [fk[p][2] for p in order]
            self.arm_line.set_data_3d(xs, ys, zs)
            self.arm_line.set_color("#1f77b4" if ok else "#d62728")
            self.tip_dot.set_data_3d([xs[-1]], [ys[-1]], [zs[-1]])

        self.target_dot.set_data_3d([x], [y], [z])
        self.target_dot.set_color("green" if ok else "red")
        status = reason if angles is not None else "no solution"
        self.ax.set_title(f"reach={self.reach:.0f}  height={self.height:.0f}  "
                          f"base={self.base_deg:.0f}   [{status}]")
        self.fig.canvas.draw_idle()

        if self.arm is not None and ok and (time.time() - self._last_send) > SEND_INTERVAL:
            self._last_send = time.time()
            self.arm.apply_target(x, y, z)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true", help="drive the real arm too")
    args = ap.parse_args()

    print("Reach = in/out.  Height = up/down.  Base yaw = rotate.  Drag plot to orbit.")
    if not args.live:
        print("(simulation only - run with --live to move the real arm)")
    Controller3D(live=args.live)
    plt.show()


if __name__ == "__main__":
    main()
