# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

"""Versioned educational scenarios and JSON persistence."""

import json
import math

from physics.units import G_SI

SCENARIO_VERSION = 1
SCENARIO_PARAMETER_KEYS = {
    "time_acceleration", "dt_sim", "reversed_gravity",
    "gravitational_softening", "gravity", "fusions", "collision_model",
    "collision_restitution", "accelerated_ccd", "barnes_hut_theta",
    "adaptive_substeps", "adaptive_substeps_max_extra",
    "block_timesteps_enabled", "default_density", "random_mode",
    "exact_launch_enabled", "exact_launch_vx", "exact_launch_vy",
}


def _body(name, x, y, mass, vx=0.0, vy=0.0, density=5514.0, is_fixed=False):
    return {
        "name": name, "x": x, "y": y, "mass": mass,
        "vx": vx, "vy": vy, "density": density, "is_fixed": is_fixed,
    }


def _circular_speed(mass, radius):
    return math.sqrt(G_SI * mass / radius)


def _scenario(title, goal, theory, bodies, level="Lycée", dt_sim=1000.0,
              parameters=None):
    scenario_parameters = {
        "gravity": G_SI,
        "dt_sim": dt_sim,
        "time_acceleration": dt_sim * 120.0,
        "reversed_gravity": False,
        "gravitational_softening": 0.0,
        "fusions": True,
        "collision_model": "rebound",
        "collision_restitution": 0.5,
        "accelerated_ccd": False,
        "barnes_hut_theta": 0.5,
        "adaptive_substeps": False,
        "adaptive_substeps_max_extra": 0.0,
        "block_timesteps_enabled": False,
        "default_density": 5514.0,
        "random_mode": False,
        "exact_launch_enabled": False,
        "exact_launch_vx": 0.0,
        "exact_launch_vy": 0.0,
    }
    scenario_parameters.update(parameters or {})
    return {
        "title": title,
        "description": goal,
        "level": level,
        "objectives": [goal],
        "theory": theory,
        "units": "SI",
        "seed": 0,
        "parameters": scenario_parameters,
        "bodies": bodies,
    }


def _solar_system_bodies(jupiter_phase=3.6, include_comets=False):
    sun_mass = 1.98847e30
    bodies = [
        _body("Sun", 0, 0, sun_mass, density=1408, is_fixed=False),
    ]
    primary_data = (
        ("Mercury", 5.791e10, 3.3011e23, 5427, 0.0),
        ("Venus", 1.0821e11, 4.8675e24, 5243, 0.9),
        ("Earth", 1.496e11, 5.9722e24, 5514, 1.8),
        ("Mars", 2.279e11, 6.4171e23, 3933, 2.7),
        ("Jupiter", 7.785e11, 1.8982e27, 1326, jupiter_phase),
        ("Saturn", 1.434e12, 5.6834e26, 687, 4.5),
        ("Uranus", 2.871e12, 8.6810e25, 1271, 5.4),
        ("Neptune", 4.495e12, 1.02413e26, 1638, 6.1),
    )
    orbiting_bodies = {"Sun": bodies[0]}
    for name, distance, mass, density, phase in primary_data:
        speed = _circular_speed(sun_mass, distance)
        body = _body(
            name,
            distance * math.cos(phase),
            distance * math.sin(phase),
            mass,
            vx=-speed * math.sin(phase),
            vy=speed * math.cos(phase),
            density=density,
        )
        bodies.append(body)
        orbiting_bodies[name] = body

    dwarf_data = (
        ("Ceres", 4.14e11, 9.3835e20, 2162, 0.35),
        ("Pluto", 5.906e12, 1.303e22, 1854, 2.1),
        ("Haumea", 6.45e12, 4.006e21, 1885, 4.0),
        ("Makemake", 6.85e12, 3.1e21, 1700, 0.8),
        ("Eris", 1.016e13, 1.6466e22, 2520, 5.2),
    )
    for name, distance, mass, density, phase in dwarf_data:
        speed = _circular_speed(sun_mass, distance)
        body = _body(
            name,
            distance * math.cos(phase),
            distance * math.sin(phase),
            mass,
            vx=-speed * math.sin(phase),
            vy=speed * math.cos(phase),
            density=density,
        )
        bodies.append(body)
        orbiting_bodies[name] = body

    satellite_data = (
        ("Moon", "Earth", 3.844e8, 7.342e22, 3344, 0.6),
        ("Phobos", "Mars", 9.376e6, 1.0659e16, 1862, 2.2),
        ("Deimos", "Mars", 2.346e7, 1.4762e15, 1471, 4.7),
        ("Io", "Jupiter", 4.217e8, 8.9319e22, 3528, 0.4),
        ("Europa", "Jupiter", 6.711e8, 4.8e22, 3013, 1.8),
        ("Ganymede", "Jupiter", 1.0704e9, 1.4819e23, 1942, 3.2),
        ("Callisto", "Jupiter", 1.8827e9, 1.0759e23, 1834, 5.0),
        ("Amalthea", "Jupiter", 1.814e8, 2.08e18, 857, 5.8),
        ("Mimas", "Saturn", 1.855e8, 3.75e19, 1150, 0.3),
        ("Enceladus", "Saturn", 2.38e8, 1.08e20, 1609, 1.3),
        ("Tethys", "Saturn", 2.946e8, 6.174e20, 984, 2.3),
        ("Dione", "Saturn", 3.774e8, 1.095e21, 1478, 3.3),
        ("Rhea", "Saturn", 5.27e8, 2.306e21, 1236, 4.3),
        ("Titan", "Saturn", 1.22187e9, 1.3452e23, 1880, 5.3),
        ("Hyperion", "Saturn", 1.481e9, 5.6e18, 544, 0.8),
        ("Iapetus", "Saturn", 3.561e9, 1.806e21, 1088, 1.9),
        ("Phoebe", "Saturn", 1.295e10, 8.292e18, 1634, 2.9),
        ("Miranda", "Uranus", 1.299e8, 6.59e19, 1200, 0.6),
        ("Ariel", "Uranus", 1.91e8, 1.353e21, 1592, 1.8),
        ("Umbriel", "Uranus", 2.66e8, 1.172e21, 1390, 3.0),
        ("Titania", "Uranus", 4.36e8, 3.527e21, 1711, 4.2),
        ("Oberon", "Uranus", 5.84e8, 3.014e21, 1630, 5.4),
        ("Triton", "Neptune", 3.5476e8, 2.14e22, 2061, 0.7),
        ("Proteus", "Neptune", 1.176e8, 4.4e19, 1300, 2.7),
        ("Nereid", "Neptune", 5.5134e9, 3.1e19, 1500, 4.7),
        ("Charon", "Pluto", 1.9596e7, 1.586e21, 1700, 0.5),
        ("Styx", "Pluto", 4.2656e7, 7.5e15, 1500, 2.0),
        ("Nix", "Pluto", 4.8694e7, 4.5e16, 1500, 3.5),
        ("Kerberos", "Pluto", 5.7783e7, 1.65e16, 1500, 4.8),
        ("Hydra", "Pluto", 6.4738e7, 4.8e16, 1500, 5.8),
        ("Hi'iaka", "Haumea", 4.98e7, 1.79e19, 1000, 0.9),
        ("Namaka", "Haumea", 2.5657e7, 1.79e18, 1000, 3.8),
        ("Dysnomia", "Eris", 3.735e7, 8.2e19, 1500, 2.4),
        ("MK2", "Makemake", 2.1e7, 5e18, 1000, 4.5),
    )
    for name, parent_name, distance, mass, density, phase in satellite_data:
        parent = orbiting_bodies[parent_name]
        relative_speed = _circular_speed(parent["mass"], distance)
        body = _body(
            name,
            parent["x"] + distance * math.cos(phase),
            parent["y"] + distance * math.sin(phase),
            mass,
            vx=parent["vx"] - relative_speed * math.sin(phase),
            vy=parent["vy"] + relative_speed * math.cos(phase),
            density=density,
        )
        bodies.append(body)
        orbiting_bodies[name] = body

    asteroid_data = (
        ("Vesta", 3.53e11, 2.5908e20, 3456, 2.0),
        ("Pallas", 4.14e11, 2.04e20, 2900, 4.2),
        ("Hygiea", 4.70e11, 8.32e19, 1944, 0.9),
        ("Eros", 1.78e11, 6.687e15, 2670, 5.0),
        ("Psyche", 4.37e11, 2.29e19, 3980, 3.0),
        ("Davida", 4.75e11, 3.84e19, 2100, 5.8),
        ("Interamnia", 4.60e11, 3.90e19, 1980, 1.5),
    )
    for name, distance, mass, density, phase in asteroid_data:
        speed = _circular_speed(sun_mass, distance)
        bodies.append(_body(
            name,
            distance * math.cos(phase),
            distance * math.sin(phase),
            mass,
            vx=-speed * math.sin(phase),
            vy=speed * math.cos(phase),
            density=density,
        ))

    if include_comets:
        # JPL SBDB elements (q, e, node, perihelion argument), retrieved
        # 2026-11-30: https://ssd-api.jpl.nasa.gov/doc/sbdb.html
        # Inclination is ignored in this 2-D model; the common 1e13 kg mass
        # is illustrative, not a measured value.
        comet_data = (
            ("1P/Halley", 0.5748638314, 0.9679359957, 59.0989472, 112.2414315),
            ("2P/Encke", 0.3393075965, 0.8470390274, 334.0134133, 187.2815336),
            ("9P/Tempel 1", 1.5425421557, 0.5096959543, 68.7531153, 179.1979247),
            ("19P/Borrelly", 1.3060620653, 0.6379051675, 74.2981033, 351.8632568),
            ("46P/Wirtanen", 1.0553553845, 0.6587550055, 82.1576339, 356.3410719),
            ("55P/Tempel-Tuttle", 0.9764279155, 0.9055527210, 235.2709891, 172.5002737),
            ("67P/Churyumov-Gerasimenko", 1.2432656407, 0.6409081309, 50.1355738, 12.7982497),
            ("81P/Wild 2", 1.5958560731, 0.5373989074, 136.1102209, 41.7252309),
            ("103P/Hartley 2", 1.0649473690, 0.6935978574, 219.7421743, 181.3218438),
            ("109P/Swift-Tuttle", 0.9595161551, 0.9632257550, 139.3811921, 152.9821676),
        )
        astronomical_unit = 1.496e11
        for name, q_au, eccentricity, node, perihelion_arg in comet_data:
            perihelion = q_au * astronomical_unit
            longitude = math.radians(node + perihelion_arg)
            cos_longitude, sin_longitude = (
                math.cos(longitude), math.sin(longitude)
            )
            speed = math.sqrt(
                G_SI * sun_mass * (1 + eccentricity) / perihelion
            )
            bodies.append(_body(
                name,
                perihelion * cos_longitude,
                perihelion * sin_longitude,
                1e13,
                vx=-speed * sin_longitude,
                vy=speed * cos_longitude,
                density=500,
            ))
    return bodies


def _voyager_jupiter_transfer_bodies():
    sun_mass = 1.98847e30
    earth_orbit = 1.496e11
    jupiter_orbit = 7.785e11
    transfer_semi_major_axis = (earth_orbit + jupiter_orbit) / 2
    transfer_time = math.pi * math.sqrt(
        transfer_semi_major_axis ** 3 / (G_SI * sun_mass)
    )
    jupiter_phase = (
        1.8 + math.pi
        - math.sqrt(G_SI * sun_mass / jupiter_orbit ** 3) * transfer_time
    )
    bodies = _solar_system_bodies(jupiter_phase)
    earth = next(body for body in bodies if body["name"] == "Earth")
    earth_orbit_radius = math.hypot(earth["x"], earth["y"])
    earth_phase = math.atan2(earth["y"], earth["x"])
    # Calibrated to the simplified circular-orbit model and Jupiter flyby.
    departure_v_infinity = 8_720.0
    departure_radius = 5.0e8
    hyperbola_eccentricity = (
        1 + departure_radius * departure_v_infinity ** 2
        / (G_SI * earth["mass"])
    )
    departure_turn_angle = 2 * math.asin(1 / hyperbola_eccentricity)
    departure_heading_offset = -0.13  # Avoid a near-radial, high-deflection flyby.
    departure_phase = (
        earth_phase + departure_turn_angle / 2 + departure_heading_offset
    )
    radial_x, radial_y = math.cos(departure_phase), math.sin(departure_phase)
    tangent_x, tangent_y = -radial_y, radial_x
    departure_speed = math.sqrt(
        departure_v_infinity ** 2
        + 2 * G_SI * earth["mass"] / departure_radius
    )
    bodies.append(_body(
        "Voyager 1",
        earth["x"] + radial_x * departure_radius,
        earth["y"] + radial_y * departure_radius,
        720,
        vx=earth["vx"] + tangent_x * departure_speed,
        vy=earth["vy"] + tangent_y * departure_speed,
        density=1000,
    ))
    return bodies


PEDAGOGICAL_SCENARIOS = [
    _scenario("Chute libre", "Mesurer g à proximité d'un astre.", "g = GM/R²", [
        _body("Astre", 0, 0, 5.972e24, density=5514, is_fixed=True),
        _body("Sonde", 1.0e7, 0, 1e20, density=1000),
    ], dt_sim=1.0),
    _scenario("Problème à deux corps", "Observer le barycentre et la masse réduite.", "μ = m₁m₂/(m₁+m₂)", [
        _body("Corps A", -4e6, 0, 6e20, vy=-_circular_speed(1e21, 1e7) * 0.4),
        _body("Corps B", 6e6, 0, 4e20, vy=_circular_speed(1e21, 1e7) * 0.6),
    ], dt_sim=100.0),
    _scenario("Orbite et libération", "Comparer vitesse circulaire et vitesse de libération.", "v_c = √(GM/r), v_e = √(2GM/r)", [
        _body("Planète", 0, 0, 5.972e24, is_fixed=True),
        _body("Sonde circulaire", 4.2e7, 0, 1e20,
              vy=_circular_speed(5.972e24, 4.2e7), density=1000),
        _body("Sonde de libération", -4.2e7, 0, 1e20,
              vy=-math.sqrt(2) * _circular_speed(5.972e24, 4.2e7), density=1000),
    ], dt_sim=50.0),
    _scenario("Lois de Kepler", "Comparer périodes et demi-grands axes.", "T² ∝ a³", [
        _body("Étoile", 0, 0, 1.989e30, density=1408, is_fixed=True),
        _body("Planète interne", 1.496e11, 0, 1e20,
              vy=_circular_speed(1.989e30, 1.496e11)),
        _body("Planète externe", 2.279e11, 0, 1e20,
              vy=_circular_speed(1.989e30, 2.279e11)),
    ], "Lycée / Prépa", dt_sim=1000.0),
    _scenario("Équation vis-viva", "Tester la vitesse à différents points de l'orbite.", "v² = GM(2/r − 1/a)", [
        _body("Astre central", 0, 0, 1e25, is_fixed=True),
        _body("Sonde", 2e7, 0, 1e20,
              vy=1.0954451150103322 * _circular_speed(1e25, 2e7)),
    ], dt_sim=100.0),
    _scenario("Transfert de Hohmann", "Injecter une sonde vers une orbite de 12 000 km.", "Δv et durée de transfert de Hohmann", [
        _body("Planète", 0, 0, 5.972e24, is_fixed=True),
        _body("Sonde", 7e6, 0, 1e20, vy=math.sqrt(
            G_SI * (5.972e24 + 1e20)
            * (2 / 7e6 - 1 / ((7e6 + 1.2e7) / 2))
        ), density=1000),
    ], dt_sim=5.0),
    _scenario(
        "Assistance gravitationnelle",
        "Trajectoire simplifiée de type Voyager 1 : départ de la sphère d'influence terrestre avec une impulsion initiale, puis survol non frontal de Jupiter.",
        "Transfert Terre-Jupiter simplifié; la vitesse initiale représente la propulsion de départ et son orientation est réglée pour une assistance gravitationnelle sans demi-tour brutal.",
        _voyager_jupiter_transfer_bodies(),
        "Lycée / Prépa",
        dt_sim=1000.0,
        parameters={"time_acceleration": 720_000.0},
    ),
    _scenario("Points de Lagrange", "Explorer les équilibres du problème restreint.", "L₄/L₅ stables si μ₂/μ₁ < 0,03852", [
        _body("Masse primaire", -1e9 * 1e22 / 1.01e24, 0, 1e24,
              vy=-_circular_speed(1.01e24, 1e9) * 1e22 / 1.01e24),
        _body("Masse secondaire", 1e9 * 1e24 / 1.01e24, 0, 1e22,
              vy=_circular_speed(1.01e24, 1e9) * 1e24 / 1.01e24),
        _body(
            "Sonde L4",
            -1e9 * 1e22 / 1.01e24 + 5e8,
            math.sqrt(3) * 5e8,
            1e18,
            vx=-math.sqrt(G_SI * 1.01e24 / 1e9 ** 3) * math.sqrt(3) * 5e8,
            vy=math.sqrt(G_SI * 1.01e24 / 1e9 ** 3)
               * (-1e9 * 1e22 / 1.01e24 + 5e8),
            density=1000,
        ),
    ], "Prépa", dt_sim=5.0),
    _scenario("Sphère de Hill", "Étudier l'influence gravitationnelle d'un satellite.", "r_H ≈ a(m/3M)^(1/3)", [
        _body("Étoile", 0, 0, 1.989e30, is_fixed=True),
        _body("Planète", 1.496e11, 0, 5.972e24,
              vy=_circular_speed(1.989e30, 1.496e11)),
        _body("Lune test", 1.496e11, 4e8, 1e20,
              vx=-_circular_speed(5.972e24, 4e8),
              vy=_circular_speed(1.989e30, 1.496e11), density=1000),
    ], dt_sim=100.0),
    _scenario("Trois corps", "Comparer trajectoires proches et sensibilité initiale.", "Problème des trois corps et chaos", [
        _body("Corps A", -1e7, -1e7 / math.sqrt(3), 1e20,
              vx=math.sqrt(3 * G_SI * 1e20 / (2e7) ** 3) * 1e7 / math.sqrt(3),
              vy=-math.sqrt(3 * G_SI * 1e20 / (2e7) ** 3) * 1e7),
        _body("Corps B", 1e7, -1e7 / math.sqrt(3), 1e20,
              vx=math.sqrt(3 * G_SI * 1e20 / (2e7) ** 3) * 1e7 / math.sqrt(3),
              vy=math.sqrt(3 * G_SI * 1e20 / (2e7) ** 3) * 1e7),
        _body("Corps C", 0, 2e7 / math.sqrt(3), 1e20,
              vx=-math.sqrt(3 * G_SI * 1e20 / (2e7) ** 3) * 2e7 / math.sqrt(3)),
    ], dt_sim=500.0),
    _scenario("Binaire et exoplanète", "Observer le mouvement d'une étoile autour du barycentre.", "Conservation du barycentre dans un système binaire", [
        _body("Étoile", -1e8, 0, 1e30, vy=-_circular_speed(1.01e30, 1.01e10) / 101),
        _body("Compagnon", 1e10, 0, 1e28,
              vy=_circular_speed(1.01e30, 1.01e10) * 100 / 101),
        _body("Planète", 0, 1e11, 1e24,
              vx=-_circular_speed(1e30, 1e11)),
    ], dt_sim=500.0),
    _scenario("Système solaire simplifié", "Explorer des orbites planétaires à échelle réelle.", "Kepler et gravitation universelle", [
        _body("Soleil", 0, 0, 1.989e30, density=1408, is_fixed=True),
        _body("Terre", 1.496e11, 0, 5.972e24,
              vy=_circular_speed(1.989e30, 1.496e11)),
        _body("Mars", 2.279e11, 0, 6.39e23,
              vy=_circular_speed(1.989e30, 2.279e11)),
    ], dt_sim=1000.0),
    _scenario("Force de marée", "Comparer le champ gravitationnel en deux points voisins.", "Δg ≈ 2GMr/R³", [
        _body("Astre", 0, 0, 5.972e24, is_fixed=True),
        _body("Point A", 1e7, 0, 1e18, density=1000),
        _body("Point B", 1.05e7, 0, 1e18, density=1000),
    ], dt_sim=1.0),
    _scenario("Gravité répulsive", "Comparer attraction newtonienne et répulsion.", "F = ±GMm/r²", [
        _body("Masse A", -1e7, 0, 1e20),
        _body("Masse B", 1e7, 0, 1e20),
    ], dt_sim=1000.0, parameters={"reversed_gravity": True}),
    _scenario(
        "Système solaire complet",
        "Explorer le Soleil, les planètes, leurs lunes, des astéroïdes et dix comètes connues.",
        "Gravitation newtonienne et lois de Kepler",
        _solar_system_bodies(include_comets=True),
        "Lycée / Prépa",
        dt_sim=1000.0,
        parameters={"fusions": True, "collision_model": "fusion"},
    ),
]


def make_document(title, bodies, parameters=None, seed=0, level="Lycée",
                  description="", objectives=None, theory=""):
    return {
        "schema_version": SCENARIO_VERSION,
        "metadata": {
            "title": title,
            "description": description,
            "level": level,
            "objectives": list(objectives or []),
            "theory": theory,
        },
        "units": "SI",
        "seed": int(seed),
        "parameters": dict(parameters or {}),
        "bodies": list(bodies),
    }


def validate_document(document):
    if (
        not isinstance(document, dict)
        or type(document.get("schema_version")) is not int
        or document.get("schema_version") != SCENARIO_VERSION
    ):
        raise ValueError(f"Unsupported scenario schema; expected version {SCENARIO_VERSION}")
    expected_top_level = {
        "schema_version", "metadata", "units", "seed", "parameters", "bodies",
    }
    if set(document) != expected_top_level:
        raise ValueError("Scenario has missing or unknown top-level fields")
    metadata = document.get("metadata")
    bodies = document.get("bodies")
    if not isinstance(metadata, dict) or not isinstance(metadata.get("title"), str):
        raise ValueError("Scenario metadata.title must be a string")
    if not metadata["title"] or set(metadata) != {
        "title", "description", "level", "objectives", "theory",
    }:
        raise ValueError("Scenario metadata has a missing or unknown field")
    if any(
        not isinstance(metadata.get(key, default), str)
        for key, default in (("description", ""), ("level", "Lycée"), ("theory", ""))
    ):
        raise ValueError("Scenario metadata description, level and theory must be strings")
    if not isinstance(metadata.get("objectives", []), list) or any(
        not isinstance(item, str) for item in metadata.get("objectives", [])
    ):
        raise ValueError("Scenario metadata objectives must be a list of strings")
    if not isinstance(bodies, list):
        raise ValueError("Scenario bodies must be a list")
    required = ("name", "x", "y", "vx", "vy", "mass", "density")
    for index, body in enumerate(bodies):
        if not isinstance(body, dict) or any(key not in body for key in required):
            raise ValueError(f"Scenario body {index} is missing required fields")
        if set(body) - {*required, "is_fixed", "color"}:
            raise ValueError(f"Scenario body {index} has unknown fields")
        if not isinstance(body["name"], str):
            raise ValueError(f"Scenario body {index} name must be a string")
        if any(
            isinstance(body[key], bool)
            or not isinstance(body[key], (int, float))
            or not math.isfinite(body[key])
            for key in required[1:]
        ):
            raise ValueError(f"Scenario body {index} has non-numeric physical values")
        if body["mass"] <= 0 or body["density"] <= 0:
            raise ValueError(f"Scenario body {index} mass and density must be positive")
        if "is_fixed" in body and not isinstance(body["is_fixed"], bool):
            raise ValueError(f"Scenario body {index} is_fixed must be boolean")
        if "color" in body and (
            not isinstance(body["color"], list)
            or len(body["color"]) != 3
            or any(type(channel) is not int or not 0 <= channel <= 255
                   for channel in body["color"])
        ):
            raise ValueError(f"Scenario body {index} color must be an RGB array")
    if not isinstance(document.get("parameters", {}), dict):
        raise ValueError("Scenario parameters must be an object")
    if type(document.get("seed", 0)) is not int:
        raise ValueError("Scenario seed must be an integer")
    if document.get("units") != "SI":
        raise ValueError("Only SI scenario units are supported")
    for key, value in document.get("parameters", {}).items():
        if not isinstance(key, str) or not isinstance(value, (bool, int, float, str)):
            raise ValueError("Scenario parameters must contain scalar values")
        if key not in SCENARIO_PARAMETER_KEYS:
            raise ValueError(f"Unknown scenario parameter: {key}")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError(f"Scenario parameter {key} must be finite")
        if key in {
            "reversed_gravity", "fusions", "accelerated_ccd",
            "adaptive_substeps", "block_timesteps_enabled", "random_mode",
            "exact_launch_enabled",
        } and type(value) is not bool:
            raise ValueError(f"Scenario parameter {key} must be boolean")
        if key == "collision_model" and value not in ("fusion", "rebound"):
            raise ValueError("Scenario collision_model must be fusion or rebound")
        if key not in {
            "reversed_gravity", "fusions", "accelerated_ccd",
            "adaptive_substeps", "block_timesteps_enabled", "random_mode",
            "exact_launch_enabled",
            "collision_model",
        } and (isinstance(value, bool) or not isinstance(value, (int, float))):
            raise ValueError(f"Scenario parameter {key} must be numeric")
        if key in {
            "time_acceleration", "dt_sim", "gravity", "default_density",
        } and value <= 0:
            raise ValueError(f"Scenario parameter {key} must be positive")
        if key in {
            "gravitational_softening", "adaptive_substeps_max_extra",
            "barnes_hut_theta",
        } and value < 0:
            raise ValueError(f"Scenario parameter {key} must be non-negative")
        if key == "collision_restitution" and not 0 <= value <= 1:
            raise ValueError("Scenario collision_restitution must be between 0 and 1")
    return document


def dump_document(document, file_obj):
    validate_document(document)
    json.dump(document, file_obj, ensure_ascii=False, indent=2, allow_nan=False)


def load_document(file_obj):
    return validate_document(json.load(file_obj))
