# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import sys
import math
import pygame

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import numpy as np
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

from core import state
from physics.circle import Circle
from physics.forces_manager import compute_forces_vectorized
from physics.integrators import step
from physics.time_model import (
    format_sim_duration,
    launch_velocity,
    real_seconds_per_step,
)
from physics.units import (
    AU, SOLAR_MASS, YEAR_SI, convert,
)
from physics.diagnostics import compute_diagnostics
from physics.orbital_elements import orbital_elements
from physics.circle import Circle
from physics.block_timesteps import choose_block_steps
from core import state
from types import SimpleNamespace


def _setup_engine():
    pygame.init()
    state.engine = SimpleNamespace(
        circle_number=0,
        circles=[],
        screen_mode="dark",
        fusions=True,
        reversed_gravity=False,
        gravity=1.0,
        G=1.0,
        gravitational_softening=0.0,
        time_acceleration=1.0,
        random_mode=False,
        is_paused=False,
        txt_gap=10,
        txt_size=20,
        net_simulation_time=lambda: 0.0,
    )


def kepler_acceleration(x, y, mass):
    r2 = x * x + y * y
    r3 = r2 * np.sqrt(r2)
    return -x / r3, -y / r3


def test_velocity_verlet_kepler_energy_over_100_periods():
    eccentricity = 0.5
    state = {
        "x": np.array([0.5]),
        "y": np.array([0.0]),
        "vx": np.array([0.0]),
        "vy": np.array([np.sqrt((1.0 + eccentricity) / (1.0 - eccentricity))]),
        "mass": np.array([1.0]),
    }
    period = 2.0 * np.pi
    dt = period / 800.0
    initial_radius = float(np.hypot(state["x"][0], state["y"][0]))
    initial_v2 = float(state["vx"][0] ** 2 + state["vy"][0] ** 2)
    initial_energy = 0.5 * initial_v2 - 1.0 / initial_radius

    for _ in range(800 * 100):
        state = step(state, dt, kepler_acceleration, "velocity_verlet")

    final_radius = float(np.hypot(state["x"][0], state["y"][0]))
    final_v2 = float(state["vx"][0] ** 2 + state["vy"][0] ** 2)
    final_energy = 0.5 * final_v2 - 1.0 / final_radius
    drift = abs((final_energy - initial_energy) / initial_energy)
    assert drift < 1e-4


def test_yoshida4_kepler_energy_over_20_periods():
    state = {
        "x": np.array([0.5]),
        "y": np.array([0.0]),
        "vx": np.array([0.0]),
        "vy": np.array([np.sqrt(3.0)]),
        "mass": np.array([1.0]),
    }
    period = 2.0 * np.pi
    dt = period / 200.0
    initial_energy = 0.5 * float(state["vy"][0] ** 2) - 2.0

    for _ in range(200 * 20):
        state = step(state, dt, kepler_acceleration, "yoshida4")

    radius = float(np.hypot(state["x"][0], state["y"][0]))
    v2 = float(state["vx"][0] ** 2 + state["vy"][0] ** 2)
    final_energy = 0.5 * v2 - 1.0 / radius
    assert abs((final_energy - initial_energy) / initial_energy) < 1e-9


def test_unit_round_trip_is_exact_to_roundoff():
    for quantity, value in (
        ("length", 1.0),
        ("mass", 1.0),
        ("time", 1.0),
    ):
        astronomical = convert(value, "SI", "astronomical", quantity)
        restored = convert(astronomical, "astronomical", "SI", quantity)
        assert abs(restored - value) <= 1e-15

    assert AU == 1.495978707e11
    assert SOLAR_MASS == 1.98847e30
    assert YEAR_SI == 365.25 * 86400.0


def test_circular_orbit_elements():
    mu = 1.0
    radius = 10.0
    body = SimpleNamespace(x=radius, y=0.0, vx=0.0, vy=math.sqrt(mu / radius))
    reference = SimpleNamespace(x=0.0, y=0.0, vx=0.0, vy=0.0)

    elements = orbital_elements(body, reference, mu)
    assert abs(elements["eccentricity"]) < 1e-12
    assert abs(elements["semi_major_axis"] - radius) < 1e-12
    assert abs(elements["periapsis"] - radius) < 1e-12
    assert elements["class"] == "elliptic"


def _p1_engine():
    pygame.init()
    state.engine = SimpleNamespace(
        circle_number=0,
        screen_mode="dark",
        txt_gap=10,
        txt_size=20,
        fusions=True,
        collision_model="fusion",
        collision_restitution=0.5,
        accelerated_ccd=False,
        gravitational_softening=0.0,
        reversed_gravity=False,
        gravity=1.0,
        G=1.0,
        time_acceleration=1.0,
        random_mode=False,
        is_paused=False,
        random_seed=123,
        random_generator=__import__("random").Random(123),
    )


def test_rebound_collision_conserves_momentum():
    _p1_engine()
    state.engine.collision_model = "rebound"
    a = Circle(0.0, 0.0, 1000.0, 10.0)
    b = Circle(0.1, 0.0, 1000.0, 10.0)
    a.number = 1
    b.number = 2
    a.vx = 1.0
    b.vx = -1.0
    px = a.mass * a.vx + b.mass * b.vx
    a.update_fusion(b, 0.01)
    px_after = a.mass * a.vx + b.mass * b.vx
    assert abs(px_after - px) < 1e-12
    assert a.vx <= 0.0
    assert b.vx >= 0.0


def test_fusion_conserves_total_angular_momentum():
    _p1_engine()
    a = Circle(1.0, 0.0, 1000.0, 10.0)
    b = Circle(-1.0, 0.0, 1000.0, 10.0)
    a.number = 2
    b.number = 1
    a.vy = 1.0
    b.vy = -1.0
    a.spin_angular_velocity = 2.0
    b.spin_angular_velocity = -2.0
    before = (
        a.mass * (a.x * a.vy - a.y * a.vx)
        + b.mass * (b.x * b.vy - b.y * b.vx)
        + a.inertia * a.spin_angular_velocity
        + b.inertia * b.spin_angular_velocity
    )
    a.fusion(b)
    after = (
        a.mass * (a.x * a.vy - a.y * a.vx)
        + a.inertia * a.spin_angular_velocity
    )
    assert abs(after - before) < 1e-12


def test_power_of_two_block_timesteps():
    steps = choose_block_steps([1.0, 0.01, 100.0], [1.0, 1.0, 1.0], 0.00833, 0.05)
    assert all(step > 0.0 for step in steps)
    assert all(step <= 0.00833 for step in steps)
    assert all(abs(math.log2(0.00833 / step) - round(math.log2(0.00833 / step))) < 1e-12
               for step in steps)


def test_launch_velocity_matches_one_real_second_of_playback():
    vx, vy = launch_velocity(2.0e4, 0.0, playback_speed=2.0e4, scale=1.0)
    assert abs(vx - 1.0) < 1e-12
    assert abs(vy) < 1e-12

    vx, vy = launch_velocity(100.0, -50.0, playback_speed=50.0, scale=2.0)
    assert abs(vx - 4.0) < 1e-12
    assert abs(vy - (-2.0)) < 1e-12


def test_physics_update_uses_dt_sim_not_playback_speed():
    _setup_engine()
    state.engine.time_acceleration = 2.0e4
    body = Circle(0.0, 0.0, 1000.0, 10.0)
    body.vx = 3.0
    body.vy = 0.0
    body.attract_forces = [(0.0, 0.0)]
    body.physics_update(0.5)
    assert abs(body.x - 1.5) < 1e-12
    assert abs(body.y) < 1e-12


def test_newton_third_law_on_vectorized_forces():
    _setup_engine()
    bodies = [
        Circle(0.0, 0.0, 1000.0, 10.0),
        Circle(4.0, 0.0, 1000.0, 3.0),
        Circle(-2.0, 5.0, 1000.0, 7.0),
    ]
    compute_forces_vectorized(bodies, 1.0, False)
    net_x = 0.0
    net_y = 0.0
    max_force = 0.0
    for body in bodies:
        fx, fy = body.attract_forces[0]
        net_x += fx
        net_y += fy
        max_force = max(max_force, abs(fx), abs(fy))
    assert abs(net_x) < 1e-12 * max(1.0, max_force)
    assert abs(net_y) < 1e-12 * max(1.0, max_force)


def test_playback_label_uses_days_for_default_acceleration():
    assert format_sim_duration(2.0e4).endswith(" h")
    assert format_sim_duration(3.2 * 86400.0).endswith(" d")
    assert abs(real_seconds_per_step(166.66666666666666, 2.0e4) - (1.0 / 120.0)) < 1e-12
