# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

"""Gravitational field and potential sampled on a regular 2D grid."""

import numpy as np


def sample_field(circles, x_values, y_values, G: float, softening: float = 0.0):
    x_values = np.asarray(x_values, dtype=float)
    y_values = np.asarray(y_values, dtype=float)
    xx, yy = np.meshgrid(x_values, y_values)
    gx = np.zeros_like(xx)
    gy = np.zeros_like(yy)
    potential = np.zeros_like(xx)
    eps2 = float(softening) ** 2
    for body in circles:
        dx = float(body.x) - xx
        dy = float(body.y) - yy
        distance2 = dx * dx + dy * dy + eps2
        distance = np.sqrt(distance2)
        safe = np.maximum(distance2 * distance, np.finfo(float).tiny)
        factor = G * float(body.mass)
        gx += factor * dx / safe
        gy += factor * dy / safe
        potential -= factor / np.maximum(distance, np.finfo(float).tiny)
    return gx, gy, potential, np.hypot(gx, gy)
