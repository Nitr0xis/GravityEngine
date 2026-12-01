# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

"""Bounded snapshots for pause-step, rewind, redo and reset operations."""

from collections import deque


BODY_FIELDS = (
    "x", "y", "vx", "vy", "ax", "ay", "mass", "radius", "density",
    "spin_angular_velocity", "is_born", "birth_time", "age", "is_fixed",
    "name", "color", "basic_mass", "inertia", "surface", "volume",
)


class SimulationHistory:
    def __init__(self, capacity: int = 240):
        self._states = deque(maxlen=capacity)
        self._cursor = -1

    def capture(self, circles, simulation_time: float):
        snapshot = {
            "time": float(simulation_time),
            "bodies": [
                (body, {name: getattr(body, name) for name in BODY_FIELDS if hasattr(body, name)})
                for body in circles
            ],
        }
        while len(self._states) > self._cursor + 1:
            self._states.pop()
        self._states.append(snapshot)
        self._cursor = len(self._states) - 1

    def restore(self, circles, direction: int):
        next_cursor = self._cursor + direction
        if next_cursor < 0 or next_cursor >= len(self._states):
            return None
        self._cursor = next_cursor
        return self._restore_snapshot(circles, self._states[self._cursor])

    def seek(self, circles, target_time: float):
        if not self._states:
            return None
        self._cursor = min(
            range(len(self._states)),
            key=lambda index: abs(self._states[index]["time"] - target_time),
        )
        return self._restore_snapshot(circles, self._states[self._cursor])

    @staticmethod
    def _restore_snapshot(circles, snapshot):
        circles[:] = [body for body, _ in snapshot["bodies"]]
        for body, values in snapshot["bodies"]:
            for name, value in values.items():
                setattr(body, name, value)
            body.prev_x, body.prev_y = body.x, body.y
            body.prev_vx, body.prev_vy = body.vx, body.vy
            body.prev_radius = body.radius
            body.speed = (body.vx * body.vx + body.vy * body.vy) ** 0.5
            body.pos = (body.x, body.y)
            body.suicide = False
            body.alive = True
            body._interpolated_cache["alpha"] = -1.0
        return snapshot["time"]

    def clear(self):
        self._states.clear()
        self._cursor = -1

    @property
    def can_rewind(self):
        return self._cursor > 0

    @property
    def can_redo(self):
        return 0 <= self._cursor < len(self._states) - 1

    @property
    def initial_time(self):
        return self._states[0]["time"] if self._states else None
