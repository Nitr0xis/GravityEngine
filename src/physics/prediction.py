# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

"""Forward prediction for a massless test body under a static N-body field."""

import math


def predict_test_body(position, velocity, sources, G: float, dt: float,
                      steps: int, softening: float = 0.0):
    x, y = map(float, position)
    vx, vy = map(float, velocity)
    result = [(x, y)]
    eps2 = softening * softening
    for _ in range(max(0, int(steps))):
        ax = ay = 0.0
        for source in sources:
            dx = float(source.x) - x
            dy = float(source.y) - y
            distance2 = dx * dx + dy * dy + eps2
            if distance2 <= 0.0:
                continue
            inverse_r3 = 1.0 / (distance2 * math.sqrt(distance2))
            ax += G * source.mass * dx * inverse_r3
            ay += G * source.mass * dy * inverse_r3
        vx += ax * dt
        vy += ay * dt
        x += vx * dt
        y += vy * dt
        result.append((x, y))
    return result
