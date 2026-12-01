# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

"""Small numerical analysis helpers for classroom experiments."""

import numpy as np


def fit_kepler_third_law(semi_major_axes, periods):
    a = np.asarray(semi_major_axes, dtype=float)
    t = np.asarray(periods, dtype=float)
    if a.ndim != 1 or t.ndim != 1 or len(a) != len(t) or len(a) < 3:
        raise ValueError("At least three matching orbital measurements are required")
    if np.any(a <= 0) or np.any(t <= 0) or not np.all(np.isfinite(a)) or not np.all(np.isfinite(t)):
        raise ValueError("Orbital measurements must be finite and positive")
    x = a ** 3
    y = t ** 2
    coefficients, covariance = np.polyfit(x, y, 1, cov=True)
    predicted = np.polyval(coefficients, x)
    residuals = y - predicted
    uncertainty = float(np.sqrt(covariance[0, 0]))
    total_variance = np.sum((y - np.mean(y)) ** 2)
    r_squared = (
        1.0 - np.sum(residuals ** 2) / total_variance
        if total_variance > 0 else 1.0
    )
    return {
        "slope": float(coefficients[0]),
        "intercept": float(coefficients[1]),
        "slope_uncertainty": uncertainty,
        "residuals": residuals,
        "r_squared": float(r_squared),
    }


def swept_area_relative_error(r0, r1, r2):
    """Relative difference between adjacent signed triangle swept areas."""
    first = abs(0.5 * (r0[0] * r1[1] - r0[1] * r1[0]))
    second = abs(0.5 * (r1[0] * r2[1] - r1[1] * r2[0]))
    scale = max(first, second, 1e-300)
    return abs(first - second) / scale
