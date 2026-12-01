# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

"""Power-of-two block timesteps for systems with disparate scales."""

import math


def choose_block_steps(accelerations, radii, base_dt: float, eta: float = 0.05) -> list[float]:
    if not accelerations:
        return [base_dt]

    steps = []
    for acceleration, radius in zip(accelerations, radii):
        free_fall = math.sqrt(max(radius, 1e-12) / max(abs(acceleration), 1e-30))
        estimate = max(base_dt / 256.0, eta * free_fall)
        exponent = max(0, math.ceil(-math.log2(estimate / base_dt)))
        steps.append(base_dt / (2 ** exponent))
    return steps
