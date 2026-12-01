# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

"""Vectorized conservation diagnostics."""

import numpy as np


def compute_diagnostics(circles, G: float, softening: float = 0.0) -> dict:
    n = len(circles)
    if n == 0:
        return {
            "kinetic": 0.0, "potential": 0.0, "total": 0.0,
            "momentum": np.zeros(2), "angular_momentum": 0.0,
            "center_of_mass": np.zeros(2), "mass": 0.0,
        }

    x = np.array([float(c.x) for c in circles], dtype=float)
    y = np.array([float(c.y) for c in circles], dtype=float)
    vx = np.array([float(c.vx) for c in circles], dtype=float)
    vy = np.array([float(c.vy) for c in circles], dtype=float)
    mass = np.array([float(c.mass) for c in circles], dtype=float)

    kinetic = 0.5 * np.sum(mass * (vx * vx + vy * vy))
    dx = x[:, None] - x[None, :]
    dy = y[:, None] - y[None, :]
    distance = np.sqrt(dx * dx + dy * dy + softening * softening)
    upper = np.triu_indices(n, k=1)
    potential = -G * np.sum(
        (mass[:, None] * mass[None, :])[upper] / distance[upper]
    )

    total_mass = float(np.sum(mass))
    com = np.array([
        np.sum(mass * x) / total_mass,
        np.sum(mass * y) / total_mass,
    ])
    return {
        "kinetic": float(kinetic),
        "potential": float(potential),
        "total": float(kinetic + potential),
        "momentum": np.array([np.sum(mass * vx), np.sum(mass * vy)]),
        "angular_momentum": float(np.sum(mass * (x * vy - y * vx))),
        "center_of_mass": com,
        "mass": total_mass,
    }
