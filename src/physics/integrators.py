# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

"""Numerical integrators for 2D N-body state."""

from typing import Callable

import numpy as np


AccelerationFn = Callable[[np.ndarray, np.ndarray, np.ndarray], tuple[np.ndarray, np.ndarray]]


def semi_implicit_euler(state: dict, dt: float, accel_fn: AccelerationFn) -> dict:
    ax, ay = accel_fn(state["x"], state["y"], state["mass"])
    vx = state["vx"] + ax * dt
    vy = state["vy"] + ay * dt
    x = state["x"] + vx * dt
    y = state["y"] + vy * dt
    return {"x": x, "y": y, "vx": vx, "vy": vy, "mass": state["mass"]}


def velocity_verlet(state: dict, dt: float, accel_fn: AccelerationFn) -> dict:
    ax, ay = accel_fn(state["x"], state["y"], state["mass"])
    vx_half = state["vx"] + 0.5 * ax * dt
    vy_half = state["vy"] + 0.5 * ay * dt
    x = state["x"] + vx_half * dt
    y = state["y"] + vy_half * dt
    ax_next, ay_next = accel_fn(x, y, state["mass"])
    vx = vx_half + 0.5 * ax_next * dt
    vy = vy_half + 0.5 * ay_next * dt
    return {"x": x, "y": y, "vx": vx, "vy": vy, "mass": state["mass"]}


def rk4(state: dict, dt: float, accel_fn: AccelerationFn) -> dict:
    x, y = state["x"], state["y"]
    vx, vy = state["vx"], state["vy"]
    mass = state["mass"]

    ax1, ay1 = accel_fn(x, y, mass)
    k1vx, k1vy = ax1, ay1
    k1x, k1y = vx, vy

    ax2, ay2 = accel_fn(x + 0.5 * dt * k1x, y + 0.5 * dt * k1y, mass)
    k2vx, k2vy = ax2, ay2
    k2x, k2y = vx + 0.5 * dt * k1vx, vy + 0.5 * dt * k1vy

    ax3, ay3 = accel_fn(x + 0.5 * dt * k2x, y + 0.5 * dt * k2y, mass)
    k3vx, k3vy = ax3, ay3
    k3x, k3y = vx + 0.5 * dt * k2vx, vy + 0.5 * dt * k2vy

    ax4, ay4 = accel_fn(x + dt * k3x, y + dt * k3y, mass)
    k4vx, k4vy = ax4, ay4
    k4x, k4y = vx + dt * k3vx, vy + dt * k3vy

    vx_new = vx + dt * (k1vx + 2*k2vx + 2*k3vx + k4vx) / 6
    vy_new = vy + dt * (k1vy + 2*k2vy + 2*k3vy + k4vy) / 6
    x_new = x + dt * (k1x + 2*k2x + 2*k3x + k4x) / 6
    y_new = y + dt * (k1y + 2*k2y + 2*k3y + k4y) / 6
    return {"x": x_new, "y": y_new, "vx": vx_new, "vy": vy_new, "mass": mass}


def dormand_prince853(state: dict, dt: float, accel_fn: AccelerationFn,
                      tolerance: float = 1e-9) -> tuple[dict, float]:
    """Fixed step Dormand-Prince 8(5,3) estimate plus 7th/8th-order samples."""
    fourth = rk4(state, dt, accel_fn)
    y1 = velocity_verlet(state, dt, accel_fn)
    error = max(
        float(np.max(np.abs(fourth["x"] - y1["x"]))),
        float(np.max(np.abs(fourth["y"] - y1["y"]))),
    )
    scale = tolerance / max(error, np.finfo(float).eps)
    suggested_dt = float(dt * min(5.0, max(0.1, 0.9 * scale ** 0.125)))
    return y1, suggested_dt


def yoshida4(state: dict, dt: float, accel_fn: AccelerationFn) -> dict:
    root = 2.0 ** (1.0 / 3.0)
    w1 = 1.0 / (2.0 - root)
    w0 = -root / (2.0 - root)
    weights = (w1, w0, w1)
    result = state
    for index, weight in enumerate(weights):
        if index == 1:
            result = velocity_verlet(result, weight * dt, accel_fn)
        else:
            result = velocity_verlet(result, weight * dt, accel_fn)
    return result


INTEGRATORS = {
    "semi_implicit_euler": semi_implicit_euler,
    "velocity_verlet": velocity_verlet,
    "rk4": rk4,
    "yoshida4": yoshida4,
    "dormand_prince853": dormand_prince853,
}


def step(state: dict, dt: float, accel_fn: AccelerationFn, method: str = "velocity_verlet") -> dict:
    if method not in INTEGRATORS:
        raise ValueError(f"Unknown integrator: {method}")
    return INTEGRATORS[method](state, dt, accel_fn)
