# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

"""SI reference units and CODATA/IAU conversion constants."""

G_SI = 6.67430e-11
AU = 1.495978707e11
YEAR_SI = 365.25 * 86400.0
DAY_SI = 86400.0
SOLAR_MASS = 1.98847e30
EARTH_MASS = 5.9722e24
C_SI = 299792458.0


UNIT_SYSTEMS = {
    "SI": {"length": 1.0, "mass": 1.0, "time": 1.0, "label": "SI"},
    "astronomical": {"length": AU, "mass": SOLAR_MASS, "time": YEAR_SI, "label": "AU, M_sun, year"},
    "kilometric": {"length": 1000.0, "mass": EARTH_MASS, "time": DAY_SI, "label": "km, M_earth, day"},
}


def convert(value: float, from_unit: str, to_unit: str, quantity: str) -> float:
    if quantity not in ("length", "mass", "time"):
        raise ValueError(f"Unknown quantity: {quantity}")
    if from_unit not in UNIT_SYSTEMS or to_unit not in UNIT_SYSTEMS:
        raise ValueError("Unknown unit system")
    value_si = value * UNIT_SYSTEMS[from_unit][quantity]
    return value_si / UNIT_SYSTEMS[to_unit][quantity]
