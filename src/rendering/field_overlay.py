# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

"""Low-resolution, cached gravitational-field heatmap overlay."""

import numpy as np
import pygame

from physics.field import sample_field


def draw_field_overlay(screen, engine, bodies):
    now = pygame.time.get_ticks()
    signature = tuple(
        (id(body), round(body.mass, 3))
        for body in bodies
    ) + (round(engine.camera.scale, 8), round(engine.camera.cam_x, 3),
         round(engine.camera.cam_y, 3))
    cache = getattr(engine, "_field_cache", None)
    if cache is None or now - cache["time"] >= 500 or signature != cache["signature"]:
        width, height = screen.get_size()
        top_left = engine.screen_to_world(0, 0)
        bottom_right = engine.screen_to_world(width, height)
        xs = np.linspace(top_left[0], bottom_right[0], 80)
        ys = np.linspace(top_left[1], bottom_right[1], 48)
        _, _, potential, strength = sample_field(
            bodies, xs, ys, engine.gravity, engine.gravitational_softening
        )
        if engine.field_map_quantity == "potential":
            values = potential
        else:
            values = np.log10(np.maximum(strength, np.finfo(float).tiny))
        low, high = float(np.min(values)), float(np.max(values))
        normalized = (values - low) / max(high - low, 1e-12)
        colors = np.zeros((*normalized.shape, 3), dtype=np.uint8)
        colors[..., 0] = np.clip(30 + normalized * 210, 0, 255)
        colors[..., 1] = np.clip(30 + (1.0 - abs(normalized - 0.5) * 2) * 120, 0, 255)
        colors[..., 2] = np.clip(220 - normalized * 170, 0, 255)
        texture = pygame.surfarray.make_surface(colors.transpose(1, 0, 2))
        cache = {
            "time": now,
            "signature": signature,
            "surface": pygame.transform.smoothscale(texture, screen.get_size()),
        }
        engine._field_cache = cache

    cache["surface"].set_alpha(85)
    screen.blit(cache["surface"], (0, 0))
