# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

"""Scenario persistence and preset loading for the interactive engine."""

import os

from core import state
from physics.circle import Circle
from physics.scenario_io import (
    PEDAGOGICAL_SCENARIOS,
    dump_document,
    load_document,
    make_document,
)
from rendering.color import Color


def _fit_scenario_view(engine):
    if not state.circles or not hasattr(engine, "camera"):
        return
    if getattr(engine, "body_frame_active", False):
        engine.exit_body_frame()
    left = min(body.x - body.radius for body in state.circles)
    right = max(body.x + body.radius for body in state.circles)
    top = min(body.y - body.radius for body in state.circles)
    bottom = max(body.y + body.radius for body in state.circles)
    width = max(right - left, 1.0)
    height = max(bottom - top, 1.0)
    screen_width, screen_height = engine.screen.get_size()
    scale = min(0.8 * screen_width / width, 0.8 * screen_height / height)
    engine.camera.scale = max(
        engine.camera.min_scale, min(engine.camera.max_scale, scale)
    )
    engine.camera.center_on(
        (left + right) / 2, (top + bottom) / 2, screen_width, screen_height
    )
    engine.circle_selected = False
    engine.focused_circle_number = None
    engine.focus_ox = engine.focus_oy = 0.0
    engine.body_frame_active = False


def load_preset(engine, index: int):
    scenario = PEDAGOGICAL_SCENARIOS[index % len(PEDAGOGICAL_SCENARIOS)]
    state.circles.clear()
    engine.set_random_seed(scenario.get("seed", 0))
    for data in scenario["bodies"]:
        body = Circle(
            data["x"], data["y"], data["density"], data["mass"],
        )
        body.name = data["name"]
        body.vx = body.prev_vx = data["vx"]
        body.vy = body.prev_vy = data["vy"]
        body.speed = (body.vx * body.vx + body.vy * body.vy) ** 0.5
        body.is_fixed = data.get("is_fixed", False)
        if "color" in data:
            body.color = Color(*data["color"])
        state.circles.append(body)
    for key, value in scenario.get("parameters", {}).items():
        if hasattr(engine, key):
            setattr(engine, key, value)
    engine.simulation_time = 0.0
    engine.diagnostics_initial_energy = None
    engine.diagnostics_data = {}
    engine.active_scenario = scenario
    _fit_scenario_view(engine)
    engine.establish_history_baseline()
    return scenario


def save_current(engine, path: str):
    bodies = [
        {
            "name": getattr(body, "name", f"Body {body.number}"),
            "x": body.x, "y": body.y, "vx": body.vx, "vy": body.vy,
            "mass": body.mass, "density": body.density,
            "is_fixed": body.is_fixed,
            "color": list(getattr(body.color, "rgb", body.color)),
        }
        for body in state.circles
    ]
    scenario = getattr(engine, "active_scenario", {})
    metadata = scenario
    document = make_document(
        title=metadata.get("title", "My GravityEngine scenario"),
        bodies=bodies,
        parameters={
            key: getattr(engine, key)
            for key in (
                "time_acceleration", "dt_sim", "reversed_gravity",
                "gravitational_softening", "gravity", "fusions",
                "collision_model", "collision_restitution", "accelerated_ccd",
                "barnes_hut_theta", "adaptive_substeps",
                "adaptive_substeps_max_extra", "block_timesteps_enabled",
                "default_density", "random_mode", "exact_launch_enabled",
                "exact_launch_vx", "exact_launch_vy",
            )
        },
        seed=engine.random_seed,
        level=metadata.get("level", "Lycée"),
        description=metadata.get("description", ""),
        objectives=metadata.get("objectives", []),
        theory=metadata.get("theory", ""),
    )
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as file_obj:
        dump_document(document, file_obj)
    return path


def load_saved(engine, path: str):
    with open(path, "r", encoding="utf-8") as file_obj:
        document = load_document(file_obj)
    state.circles.clear()
    for data in document["bodies"]:
        body = Circle(data["x"], data["y"], data["density"], data["mass"])
        body.name = data["name"]
        body.vx = body.prev_vx = data["vx"]
        body.vy = body.prev_vy = data["vy"]
        body.speed = (body.vx * body.vx + body.vy * body.vy) ** 0.5
        body.is_fixed = data.get("is_fixed", False)
        if "color" in data:
            body.color = Color(*data["color"])
        state.circles.append(body)
    engine.set_random_seed(document["seed"])
    for key, value in document["parameters"].items():
        if hasattr(engine, key):
            setattr(engine, key, value)
    engine.simulation_time = 0.0
    engine.diagnostics_initial_energy = None
    engine.diagnostics_data = {}
    engine.active_scenario = document["metadata"]
    _fit_scenario_view(engine)
    engine.establish_history_baseline()
    return document
