# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

"""Analytical two-body Kepler orbit geometry."""

import math

from physics.orbital_elements import orbital_elements


def kepler_ellipse(body, reference, mu: float, samples: int = 240):
    elements = orbital_elements(body, reference, mu)
    a = elements["semi_major_axis"]
    e = elements["eccentricity"]
    if elements["class"] != "elliptic" or not math.isfinite(a) or e >= 1.0:
        return [], math.inf

    rx, ry = body.x - reference.x, body.y - reference.y
    vx, vy = body.vx - reference.vx, body.vy - reference.vy
    r = math.hypot(rx, ry)
    evx = ((vx * vx + vy * vy - mu / r) * rx - (rx * vx + ry * vy) * vx) / mu
    evy = ((vx * vx + vy * vy - mu / r) * ry - (rx * vx + ry * vy) * vy) / mu
    if e < 1e-14:
        px, py = 1.0, 0.0
    else:
        px, py = evx / e, evy / e
    qx, qy = -py, px
    points = []
    for index in range(samples + 1):
        anomaly = 2.0 * math.pi * index / samples
        x = a * (math.cos(anomaly) - e) * px
        x += a * math.sqrt(max(0.0, 1.0 - e * e)) * math.sin(anomaly) * qx
        y = a * (math.cos(anomaly) - e) * py
        y += a * math.sqrt(max(0.0, 1.0 - e * e)) * math.sin(anomaly) * qy
        points.append((reference.x + x, reference.y + y))

    distance_error = min(math.hypot(body.x - x, body.y - y) for x, y in points)
    return points, distance_error
