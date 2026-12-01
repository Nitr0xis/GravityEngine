# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

"""Real-time / simulated-time mapping and slingshot velocity conversion."""

from math import hypot

DAY_SI = 86400.0
YEAR_SI = 365.25 * DAY_SI
LAUNCH_AIM_PIXELS = 10.0


def real_seconds_per_step(dt_sim: float, playback_speed: float) -> float:
    """Wall-clock duration of one physics step at the given playback speed."""
    speed = abs(playback_speed)
    if speed <= 1e-30:
        return abs(dt_sim)
    return abs(dt_sim) / speed


def format_sim_duration(seconds: float) -> str:
    """Human-readable simulated duration for HUD labels such as '1 s = 3.2 d'."""
    magnitude = abs(seconds)
    sign = "-" if seconds < 0 else ""
    if magnitude < 60.0:
        return f"{sign}{magnitude:.2f} s"
    if magnitude < 3600.0:
        return f"{sign}{magnitude / 60.0:.2f} min"
    if magnitude < DAY_SI:
        return f"{sign}{magnitude / 3600.0:.2f} h"
    if magnitude < YEAR_SI:
        return f"{sign}{magnitude / DAY_SI:.2f} d"
    return f"{sign}{magnitude / YEAR_SI:.2f} yr"


def launch_velocity(
    dx_world: float,
    dy_world: float,
    playback_speed: float,
    scale: float = 1.0,
) -> tuple[float, float]:
    """Convert a world-space drag into SI velocity.

    At scale=1 the arrow is the displacement covered in one real second of
    playback, so v = Δr / playback_speed. This keeps the thrown speed
    independent of zoom and of the simulated step size.
    """
    speed = playback_speed if abs(playback_speed) > 1e-30 else 1.0
    factor = scale / speed
    return dx_world * factor, dy_world * factor


def is_aiming_launch(dx_pixels: float, dy_pixels: float, threshold: float = LAUNCH_AIM_PIXELS) -> bool:
    return hypot(dx_pixels, dy_pixels) >= threshold
