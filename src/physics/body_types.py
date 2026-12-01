# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

"""Default physical properties for common body types."""

BODY_TYPES = {
    "star": {"density": 1408.0, "color": (255, 210, 90)},
    "planet": {"density": 5514.0, "color": (90, 180, 255)},
    "moon": {"density": 3344.0, "color": (190, 190, 190)},
    "asteroid": {"density": 3000.0, "color": (150, 120, 90)},
    "black_hole": {"density": 1e18, "color": (20, 20, 25)},
}


def default_density(body_type: str) -> float:
    return BODY_TYPES.get(body_type, BODY_TYPES["planet"])["density"]
