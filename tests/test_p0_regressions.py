# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import sys
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pygame

from core import state
from physics.circle import Circle
from physics.forces_manager import compute_forces_vectorized


def _setup_engine():
    pygame.init()
    state.engine = SimpleNamespace(
        circle_number=0,
        circles=[],
        screen_mode="dark",
        fusions=True,
        reversed_gravity=False,
        gravity=1.0,
        gravitational_softening=0.0,
        time_acceleration=1.0,
        random_mode=False,
        is_paused=False,
        txt_gap=10,
        txt_size=20,
        net_simulation_time=lambda: 0.0,
    )


def test_equal_mass_fusion_preserves_mass_momentum_and_volume():
    _setup_engine()
    a = Circle(0.0, 0.0, 1000.0, 10.0)
    b = Circle(0.0, 0.0, 1000.0, 10.0)
    a.number = 2
    b.number = 1
    a.vx = 3.0
    b.vx = -1.0

    a.update_fusion(b, 0.01)

    assert a.mass == 20.0
    assert abs(a.vx - 1.0) < 1e-12
    assert abs(a.density - 1000.0) < 1e-12
    volume_before = (4.0 / 3.0) * 3.141592653589793 * (a.radius ** 3)
    # Reset radius by direct equality against total mass and density.
    expected_volume = 2 * (10.0 / 1000.0)
    assert abs(volume_before - expected_volume) < 1e-12
    assert b.suicide
    assert not b.alive


def test_different_density_fusion_uses_additive_volume():
    _setup_engine()
    a = Circle(0.0, 0.0, 100.0, 100.0)
    b = Circle(0.0, 0.0, 400.0, 100.0)
    a.number = 1
    b.number = 2
    a.fusion(b)

    v1 = 100.0 / 100.0
    v2 = 100.0 / 400.0
    assert abs(a.density - 200.0 / (v1 + v2)) < 1e-12
    assert abs(a.mass / a.density - (v1 + v2)) < 1e-12


def test_overlap_force_is_finite_with_softening():
    _setup_engine()
    state.engine.gravitational_softening = 1.0
    a = Circle(0.0, 0.0, 1000.0, 10.0)
    b = Circle(0.5, 0.0, 1000.0, 10.0)
    force = a.attract(b)
    assert all(abs(component) < 100.0 for component in force)
    assert abs(force[0]) > 0.0


def test_vectorized_overlap_force_is_finite_and_symmetric():
    _setup_engine()
    state.engine.gravitational_softening = 1.0
    a = Circle(0.0, 0.0, 1000.0, 10.0)
    b = Circle(0.5, 0.0, 1000.0, 10.0)

    compute_forces_vectorized([a, b], 1.0, False)
    fa = a.attract_forces[0]
    fb = b.attract_forces[0]
    assert abs(fa[0] + fb[0]) < 1e-12
    assert abs(fa[1] + fb[1]) < 1e-12
