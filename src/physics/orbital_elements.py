# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

"""Two-body orbital elements relative to a chosen reference body."""

import math


def orbital_elements(body, reference, mu: float) -> dict:
    """Return semi-major axis and eccentricity for body relative to reference."""
    rx = body.x - reference.x
    ry = body.y - reference.y
    vx = body.vx - reference.vx
    vy = body.vy - reference.vy

    r = math.hypot(rx, ry)
    v2 = vx * vx + vy * vy
    if r == 0.0 or mu == 0.0:
        return {
            "energy": 0.0, "semi_major_axis": 0.0, "angular_momentum": 0.0,
            "eccentricity": 0.0, "periapsis": 0.0, "apoapsis": 0.0,
            "period": 0.0, "class": "undefined",
        }

    energy = 0.5 * v2 - mu / r
    h = rx * vy - ry * vx
    eccentricity_vector_x = ((v2 - mu / r) * rx - (rx * vx + ry * vy) * vx) / mu
    eccentricity_vector_y = ((v2 - mu / r) * ry - (rx * vx + ry * vy) * vy) / mu
    eccentricity = math.hypot(eccentricity_vector_x, eccentricity_vector_y)

    if abs(energy) < 1e-15:
        semi_major_axis = math.inf
        periapsis = h * h / (mu * max(1.0 - eccentricity, 1e-15))
        apoapsis = math.inf
        period = math.inf
        orbit_class = "parabolic"
    else:
        semi_major_axis = -mu / (2.0 * energy)
        if semi_major_axis < 0:
            periapsis = semi_major_axis * (1.0 - eccentricity)
            apoapsis = semi_major_axis * (1.0 + eccentricity)
            periapsis, apoapsis = apoapsis, periapsis
            period = math.inf
            orbit_class = "hyperbolic"
        else:
            periapsis = semi_major_axis * (1.0 - eccentricity)
            apoapsis = semi_major_axis * (1.0 + eccentricity)
            period = 2.0 * math.pi * math.sqrt(semi_major_axis ** 3 / mu)
            orbit_class = "elliptic"

    return {
        "energy": energy,
        "semi_major_axis": semi_major_axis,
        "angular_momentum": h,
        "eccentricity": eccentricity,
        "periapsis": periapsis,
        "apoapsis": apoapsis,
        "period": period,
        "class": orbit_class,
    }
