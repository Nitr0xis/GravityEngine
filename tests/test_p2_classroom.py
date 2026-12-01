# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

import io
import math
import os
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from physics.analysis import fit_kepler_third_law, swept_area_relative_error
from physics.field import sample_field
from physics.history import SimulationHistory
from physics.prediction import predict_test_body
from physics.scenario_io import dump_document, load_document, make_document


def test_scenario_round_trip_and_schema_validation():
    original = make_document(
        "Orbit",
        [{"name": "Probe", "x": 1.0, "y": 2.0, "vx": 3.0, "vy": 4.0,
          "mass": 5.0, "density": 6.0, "is_fixed": True,
          "color": [10, 20, 30]}],
        parameters={"time_acceleration": 2.0, "collision_model": "rebound"},
        seed=42,
    )
    stream = io.StringIO()
    dump_document(original, stream)
    stream.seek(0)
    assert load_document(stream) == original

    original["parameters"]["unknown_setting"] = 1
    with pytest.raises(ValueError, match="Unknown scenario parameter"):
        dump_document(original, io.StringIO())


def test_scenario_file_round_trip_preserves_body_properties(tmp_path):
    from core import scenario_manager, state
    from physics.circle import Circle
    from rendering.color import Color

    original_bodies = state.circles[:]
    original_engine = state.engine
    state.circles.clear()
    state.engine = SimpleNamespace(
        circle_number=0, screen_mode="dark", txt_gap=4, txt_size=16,
    )
    body = Circle(1.0, 2.0, 3.0, 4.0)
    body.name = "Probe"
    body.vx, body.vy = 5.0, 6.0
    body.is_fixed = True
    body.color = Color(11, 22, 33)
    state.circles.append(body)
    engine = SimpleNamespace(
        active_scenario={}, random_seed=42, time_acceleration=2.0, dt_sim=0.1,
        reversed_gravity=False, gravitational_softening=0.0, gravity=1.0,
        fusions=True, collision_model="fusion", collision_restitution=0.5,
        accelerated_ccd=False, barnes_hut_theta=0.5, adaptive_substeps=False,
        adaptive_substeps_max_extra=0.0, block_timesteps_enabled=False,
        default_density=3.0, random_mode=False, simulation_time=0.0,
        exact_launch_enabled=False, exact_launch_vx=0.0, exact_launch_vy=0.0,
        diagnostics_initial_energy=None, diagnostics_data={},
        establish_history_baseline=lambda: None,
        set_random_seed=lambda seed: setattr(state.engine, "random_seed", seed),
    )
    path = tmp_path / "roundtrip.json"
    try:
        scenario_manager.save_current(engine, str(path))
        state.circles.clear()
        document = scenario_manager.load_saved(engine, str(path))

        restored = state.circles[0]
        assert document["seed"] == 42
        assert restored.name == "Probe"
        assert (restored.x, restored.y, restored.vx, restored.vy) == (1, 2, 5, 6)
        assert restored.mass == 4.0
        assert restored.is_fixed
        assert restored.color.rgb == (11, 22, 33)
    finally:
        state.circles[:] = original_bodies
        state.engine = original_engine


def test_history_restores_body_state_and_branch():
    body = SimpleNamespace(
        x=1.0, y=2.0, vx=3.0, vy=4.0, ax=0.0, ay=0.0, mass=5.0,
        radius=1.0, density=2.0, is_fixed=False, name="Probe",
        color=(1, 2, 3), basic_mass=5.0, inertia=2.5,
        prev_x=1.0, prev_y=2.0, prev_vx=3.0, prev_vy=4.0,
        pos=(1.0, 2.0), speed=5.0, suicide=False, alive=True,
        _interpolated_cache={"alpha": -1.0},
    )
    bodies = [body]
    history = SimulationHistory(capacity=4)
    history.capture(bodies, 0.0)
    body.x = 9.0
    history.capture(bodies, 1.0)

    assert history.restore(bodies, -1) == 0.0
    assert body.x == 1.0
    assert history.can_redo
    assert history.restore(bodies, 1) == 1.0
    assert body.x == 9.0
    assert history.seek(bodies, 0.4) == 0.0
    assert body.x == 1.0


def test_field_sampling_and_test_body_prediction():
    body = SimpleNamespace(x=0.0, y=0.0, mass=10.0)
    gx, gy, potential, strength = sample_field(
        [body], [1.0], [0.0], G=1.0
    )
    assert gx[0, 0] == pytest.approx(-10.0)
    assert gy[0, 0] == pytest.approx(0.0)
    assert potential[0, 0] == pytest.approx(-10.0)
    assert strength[0, 0] == pytest.approx(10.0)
    trajectory = predict_test_body(
        (1.0, 0.0), (0.0, 0.0), [body], 1.0, 0.01, 2
    )
    assert len(trajectory) == 3
    assert trajectory[-1][0] < trajectory[0][0]


def test_classroom_analysis_helpers():
    axes = [1.0, 2.0, 3.0]
    periods = [math.sqrt(axis ** 3) for axis in axes]
    fit = fit_kepler_third_law(axes, periods)
    assert fit["slope"] == pytest.approx(1.0, rel=1e-10)
    assert fit["r_squared"] == pytest.approx(1.0)
    assert swept_area_relative_error((1, 0), (0, 1), (-1, 0)) == 0.0


def test_inspector_keeps_body_geometry_consistent():
    from rendering.config_panel import ConfigPanel

    history = SimpleNamespace(initial_time=None)
    engine = SimpleNamespace(
        is_paused=True, simulation_history=history,
        establish_history_baseline=lambda: setattr(history, "initial_time", 0.0),
        capture_history=lambda force=False: None,
    )
    panel = SimpleNamespace(engine=engine)
    body = SimpleNamespace(
        mass=8.0, basic_mass=8.0, density=2.0, radius=1.0,
        inertia=4.0, surface=4.0 * math.pi, volume=4.0 * math.pi / 3.0,
        prev_radius=1.0, x=0.0, y=0.0, vx=0.0, vy=0.0,
        prev_x=0.0, prev_y=0.0, prev_vx=0.0, prev_vy=0.0,
        speed=0.0, pos=(0.0, 0.0), _interpolated_cache={"alpha": -1.0},
    )
    ConfigPanel._edit_body(panel, body, "mass", 16.0)
    assert body.mass == body.basic_mass == 16.0
    assert body.radius == pytest.approx((3.0 * 16.0 / (8.0 * math.pi)) ** (1 / 3))
    assert body.volume == pytest.approx(16.0 / 2.0)
    assert body.inertia == pytest.approx(0.5 * body.mass * body.radius ** 2)


def test_exact_launch_velocity_input_accepts_finite_components():
    from rendering.config_panel import ConfigPanel

    panel = SimpleNamespace(engine=SimpleNamespace(exact_launch_vx=0.0))
    widget = SimpleNamespace(value="-12.5", error="")
    ConfigPanel._submit_exact_velocity(panel, widget, "vx", "-12.5")
    assert panel.engine.exact_launch_vx == -12.5
    assert widget.value == ""
    ConfigPanel._submit_exact_velocity(panel, widget, "vx", "nan")
    assert "finite" in widget.error


def test_splash_screen_renders_modern_scene_for_configured_duration(
    monkeypatch,
):
    import os
    import pygame
    from core import state
    from core.main import Engine
    from core.logger import Logger

    pygame.font.init()
    screen = pygame.Surface((800, 600))
    engine = object.__new__(Engine)
    engine.splash_screen_enabled = True
    engine.splash_screen_duration = 3.0
    engine.splash_screen_font = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "assets", "fonts", "main_font.ttf")
    )
    engine.screen = screen
    engine.author_first_name = "Nils"
    engine.author_last_name = "DONTOT"
    engine.project_version = "3.13.0"
    engine.project_description = "Explore the mechanics of the cosmos."
    engine.FPS_TARGET = 60
    previous_engine = state.engine
    state.engine = engine
    timestamps = iter((0.0, 0.1, 2.9, 3.0))
    frames = []
    monkeypatch.setattr("core.main.time.perf_counter", lambda: next(timestamps))
    monkeypatch.setattr("core.main.Logger.info", lambda message: None)
    monkeypatch.setattr(
        pygame.time, "Clock", lambda: SimpleNamespace(tick=lambda fps: None)
    )
    monkeypatch.setattr(pygame.event, "get", lambda: [])
    monkeypatch.setattr(
        pygame.display, "flip", lambda: frames.append(screen.copy())
    )
    try:
        engine.show_splash_screen()

        assert len(frames) == 3
        assert pygame.image.tostring(frames[0], "RGB") != pygame.image.tostring(
            frames[-1], "RGB"
        )
    finally:
        state.engine = previous_engine


def test_body_launch_uses_mouse_event_positions(monkeypatch):
    import pygame
    from core import state
    from core.action_manager import ActionManager

    pygame.init()
    body = SimpleNamespace(
        vx=0.0, vy=0.0, speed=0.0, prev_vx=0.0, prev_vy=0.0,
    )
    created_at = []
    engine = SimpleNamespace(
        show_help=False, config_panel=None, buttons=[],
        measurement_mode=False, mouse_down=False, mouse_down_start_time=None,
        body_launch_start=None, body_launch_screen=None, body_aiming=False,
        circle_collided=None, can_create_circle=True, circle_selected=False,
        current_alpha=1.0, temp_circle=None, screen_to_world=lambda x, y: (2*x, 2*y),
        exact_launch_enabled=False, time_acceleration=10.0,
        launch_velocity_scale=1.0,
        simulation_history=SimpleNamespace(initial_time=0.0),
        capture_history=lambda force=False: None,
        advance_tutorial_to=lambda step: None,
    )
    previous_engine, previous_circles = state.engine, state.circles[:]
    state.engine = engine
    state.circles.clear()
    monkeypatch.setattr(
        ActionManager, "_new_circle_at",
        staticmethod(lambda x, y: (created_at.append((x, y)), body)[1]),
    )
    monkeypatch.setattr(pygame.mouse, "get_pos", lambda: (500, 500))
    try:
        ActionManager.handle_mouse_button_down(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN, button=1, pos=(10, 20)
            )
        )
        ActionManager.handle_mouse_button_up(
            pygame.event.Event(
                pygame.MOUSEBUTTONUP, button=1, pos=(40, 70)
            )
        )

        assert created_at == [(20, 40)]
        assert (body.vx, body.vy) == pytest.approx((6.0, 10.0))
        assert state.circles == [body]
    finally:
        state.engine = previous_engine
        state.circles[:] = previous_circles


def test_body_growth_collision_does_not_cancel_launch_drag():
    from core.main import Engine

    circle = SimpleNamespace(
        radius=12.0, prev_radius=10.0, density=2.0, mass=1.0,
        _interpolated_cache={"alpha": 0.5},
    )
    engine = object.__new__(Engine)
    engine.temp_circle = circle
    engine.collision_detected = True
    engine.body_aiming = False

    engine._handle_temporary_circle_collision()

    assert engine.temp_circle is circle
    assert circle.radius == 10.0
    assert circle.mass == pytest.approx(2.0 * (4 / 3) * math.pi * 10.0 ** 3)
    assert circle._interpolated_cache["alpha"] == -1.0


def test_interface_translations_cover_hud_and_every_preset():
    from core.i18n import _FR, translate
    from physics.scenario_io import PEDAGOGICAL_SCENARIOS

    for english, french in _FR.items():
        assert translate(english, "fr") == french, english
        if english != french:
            assert translate(french, "en") == english, french

    titles_fr = [
        translate(scenario["title"], "fr")
        for scenario in PEDAGOGICAL_SCENARIOS
    ]
    titles_en = [
        translate(scenario["title"], "en")
        for scenario in PEDAGOGICAL_SCENARIOS
    ]
    assert len(titles_fr) == len(titles_en) == 15
    assert all(title != scenario["title"] for title, scenario in zip(titles_en, PEDAGOGICAL_SCENARIOS))
    assert all(
        translate(scenario["description"], "fr") == scenario["description"]
        and translate(scenario["description"], "en") != scenario["description"]
        for scenario in PEDAGOGICAL_SCENARIOS
    )
    assert translate("French", "fr") == "Français"
    assert translate("English", "fr") == "Anglais"
    assert translate("French", "en") == "French"
    assert translate("English", "en") == "English"
    assert translate(
        "Click a scenario to load it:", "fr"
    ) == "Cliquez sur un scénario pour le charger :"
    assert translate("Number of bodies : 3", "fr") == "Nombre de corps : 3"
    assert translate("Number of bodies : 3", "en") == "Number of bodies : 3"
    assert translate("4 bodies", "fr") == "4 corps"
    assert translate("4 corps", "en") == "4 bodies"
    assert translate("+3 steps", "fr") == "+3 pas"
    assert translate("+3 pas", "en") == "+3 steps"
    assert translate("Camera reset", "fr") == "Caméra réinitialisée"
    assert translate("Configuration loaded", "fr") == "Configuration chargée"
    assert translate("Simulation age : 1 Earth year", "fr") == "Âge de la simulation : 1 année terrestre"
    assert translate("Âge de la simulation : 1 année terrestre", "en") == "Simulation age : 1 Earth year"
    assert translate("Body n°4 does not exist", "fr") == "Le corps n°4 n'existe pas"
    assert translate("Le corps n°4 n'existe pas", "en") == "Body n°4 does not exist"
    assert translate(
        PEDAGOGICAL_SCENARIOS[0]["description"], "en"
    ) == "Measure g near a celestial body."
    assert translate(
        PEDAGOGICAL_SCENARIOS[5]["description"], "en"
    ) == "Inject a probe into a 12,000 km orbit."


def test_scenario_presets_have_isolated_physics_settings_and_calibrated_orbits():
    from physics.orbital_elements import orbital_elements
    from physics.scenario_io import G_SI, PEDAGOGICAL_SCENARIOS

    for scenario in PEDAGOGICAL_SCENARIOS:
        settings = scenario["parameters"]
        assert settings["gravity"] == pytest.approx(G_SI)
        expected_acceleration_factor = (
            720.0
            if scenario["title"] == "Assistance gravitationnelle"
            else 120.0
        )
        assert (
            settings["time_acceleration"] / settings["dt_sim"]
            == expected_acceleration_factor
        )
        assert settings["reversed_gravity"] is (
            scenario["title"] == "Gravité répulsive"
        )
        if scenario["title"] == "Système solaire complet":
            assert settings["collision_model"] == "fusion"
            assert settings["fusions"] is True
        else:
            assert settings["collision_model"] == "rebound"

    two_body = PEDAGOGICAL_SCENARIOS[1]["bodies"]
    elements = orbital_elements(
        SimpleNamespace(**two_body[0]),
        SimpleNamespace(**two_body[1]),
        G_SI * sum(body["mass"] for body in two_body),
    )
    assert elements["eccentricity"] == pytest.approx(0.0, abs=1e-12)

    hohmann = PEDAGOGICAL_SCENARIOS[5]["bodies"]
    elements = orbital_elements(
        SimpleNamespace(**hohmann[1]),
        SimpleNamespace(**hohmann[0]),
        G_SI * sum(body["mass"] for body in hohmann),
    )
    assert elements["periapsis"] == pytest.approx(7e6, rel=1e-6)
    assert elements["apoapsis"] == pytest.approx(1.2e7, rel=1e-6)

    lagrange = PEDAGOGICAL_SCENARIOS[7]["bodies"]
    total_mass = sum(body["mass"] for body in lagrange[:2])
    separation = math.hypot(
        lagrange[1]["x"] - lagrange[0]["x"],
        lagrange[1]["y"] - lagrange[0]["y"],
    )
    omega = math.sqrt(G_SI * total_mass / separation ** 3)
    probe = lagrange[2]
    assert probe["vx"] == pytest.approx(-omega * probe["y"])
    assert probe["vy"] == pytest.approx(omega * probe["x"])

    tidal_bodies = PEDAGOGICAL_SCENARIOS[12]["bodies"]
    assert tidal_bodies[0]["is_fixed"]
    assert all(not body["is_fixed"] for body in tidal_bodies[1:])

    for scenario in PEDAGOGICAL_SCENARIOS:
        for body in scenario["bodies"]:
            if body["name"].startswith(("Sonde", "Lune test")):
                assert body["mass"] >= 1e18, scenario["title"]

    for scenario in PEDAGOGICAL_SCENARIOS:
        for index, body in enumerate(scenario["bodies"]):
            radius = (3 * body["mass"] / (4 * math.pi * body["density"])) ** (1 / 3)
            for other in scenario["bodies"][index + 1:]:
                other_radius = (
                    3 * other["mass"] / (4 * math.pi * other["density"])
                ) ** (1 / 3)
                distance = math.hypot(body["x"] - other["x"], body["y"] - other["y"])
                assert distance > radius + other_radius, scenario["title"]


def test_complete_solar_system_includes_comets_and_enables_fusion():
    from physics.scenario_io import G_SI, PEDAGOGICAL_SCENARIOS

    scenario = PEDAGOGICAL_SCENARIOS[-1]
    assert scenario["title"] == "Système solaire complet"
    assert len(scenario["bodies"]) == 65
    assert scenario["parameters"]["fusions"] is True
    assert scenario["parameters"]["collision_model"] == "fusion"
    sun = scenario["bodies"][0]
    assert sun["name"] == "Sun"
    assert sun["is_fixed"]
    planets = scenario["bodies"][1:9]
    assert {planet["name"] for planet in planets} == {
        "Mercury", "Venus", "Earth", "Mars",
        "Jupiter", "Saturn", "Uranus", "Neptune",
    }
    for planet in planets:
        distance = math.hypot(planet["x"], planet["y"])
        speed = math.hypot(planet["vx"], planet["vy"])
        assert speed == pytest.approx(math.sqrt(G_SI * sun["mass"] / distance))
        assert distance > 0

    comets = [
        body for body in scenario["bodies"]
        if "/" in body["name"]
    ]
    assert len(comets) == 10
    assert {body["name"] for body in comets} == {
        "1P/Halley",
        "2P/Encke",
        "9P/Tempel 1",
        "19P/Borrelly",
        "46P/Wirtanen",
        "55P/Tempel-Tuttle",
        "67P/Churyumov-Gerasimenko",
        "81P/Wild 2",
        "103P/Hartley 2",
        "109P/Swift-Tuttle",
    }
    for comet in comets:
        distance = math.hypot(comet["x"], comet["y"])
        speed = math.hypot(comet["vx"], comet["vy"])
        specific_energy = speed**2 / 2 - G_SI * sun["mass"] / distance
        assert specific_energy < 0
        assert speed > math.sqrt(G_SI * sun["mass"] / distance)

    earth, moon = (
        next(body for body in scenario["bodies"] if body["name"] == name)
        for name in ("Earth", "Moon")
    )
    earth_moon_distance = math.hypot(
        moon["x"] - earth["x"], moon["y"] - earth["y"]
    )
    relative_speed = math.hypot(
        moon["vx"] - earth["vx"], moon["vy"] - earth["vy"]
    )
    assert earth_moon_distance == pytest.approx(3.844e8)
    assert relative_speed == pytest.approx(math.sqrt(G_SI * earth["mass"] / 3.844e8))
    names = {body["name"] for body in scenario["bodies"]}
    assert {"Ceres", "Pluto", "Haumea", "Makemake", "Eris"} <= names
    assert {"Phobos", "Deimos", "Io", "Europa", "Ganymede", "Titan", "Triton"} <= names
    assert {"Vesta", "Pallas", "Hygiea", "Psyche"} <= names


def test_analytic_orbit_reference_prefers_bound_moon_parent():
    from core import main, state
    from physics.scenario_io import G_SI

    star = SimpleNamespace(
        name="Sun", mass=1.989e30, x=0.0, y=0.0, vx=0.0, vy=0.0
    )
    earth_orbit = 1.496e11
    earth_mass = 5.972e24
    earth_speed = math.sqrt(G_SI * star.mass / earth_orbit)
    planet = SimpleNamespace(
        name="Earth", mass=earth_mass, x=earth_orbit, y=0.0,
        vx=0.0, vy=earth_speed,
    )
    moon_distance = 3.844e8
    moon_speed = math.sqrt(G_SI * earth_mass / moon_distance)
    moon = SimpleNamespace(
        name="Moon", mass=7.342e22,
        x=earth_orbit + moon_distance, y=0.0,
        vx=0.0, vy=earth_speed + moon_speed,
    )
    outside_hill = 2.0e9
    outer_probe = SimpleNamespace(
        name="Probe", mass=1e10,
        x=earth_orbit + outside_hill, y=0.0,
        vx=0.0,
        vy=earth_speed + math.sqrt(G_SI * earth_mass / outside_hill),
    )
    previous_circles = state.circles[:]
    state.circles[:] = [star, planet, moon, outer_probe]
    engine = SimpleNamespace(G=G_SI)
    try:
        assert main.Engine._select_orbital_reference(engine, moon) is planet
        assert main.Engine._select_orbital_reference(engine, planet) is star
        assert main.Engine._select_orbital_reference(engine, outer_probe) is star
    finally:
        state.circles[:] = previous_circles


def test_named_body_labels_are_reserved_by_mass_then_body_number(monkeypatch):
    from core import state
    from core.main import Engine

    drawn = []
    bodies = []
    for name, number, mass, x in (
        ("Light", 3, 1.0, 200),
        ("Heavy", 2, 100.0, 0),
        ("Medium", 1, 10.0, 100),
    ):
        body = SimpleNamespace(
            name=name, number=number, mass=mass,
            prepare_name_label=lambda screen, alpha: (None, None),
            get_interpolated_state=lambda alpha, x=x: {
                "x": x, "y": 0, "radius": 1,
            },
        )
        body.draw_name_label = (
            lambda screen, alpha, allow_reposition=False, avoid_rects=(),
            prepared=None, name=name:
            drawn.append((name, allow_reposition))
        )
        bodies.append(body)
    monkeypatch.setattr(state, "circles", bodies)
    engine = object.__new__(Engine)
    engine.screen = object()
    engine.camera = SimpleNamespace(scale=1.0)
    engine.world_to_screen = lambda x, y: (x, y)

    engine._draw_body_name_labels(0.5)

    assert drawn == [
        ("Heavy", False), ("Medium", False), ("Light", False),
    ]


def test_selected_body_information_includes_localized_name(monkeypatch):
    import pygame
    from core import state
    from core.utils import Utils
    from physics.circle import Circle

    captured = []
    pygame.font.init()
    monkeypatch.setattr(Utils, "write_screen", staticmethod(
        lambda text, *args, **kwargs: captured.append(text)
    ))
    monkeypatch.setattr(pygame.draw, "rect", lambda *args, **kwargs: None)
    previous_engine = state.engine
    state.engine = SimpleNamespace(
        screen=pygame.Surface((640, 720)), G=1.0, language="fr",
        font=pygame.font.Font(None, 16), txt_gap=2, txt_size=16,
        scale_coefficient=1.0,
    )
    body = SimpleNamespace(
        number=1, name="Earth", age=0.0, mass=1.0, radius=1.0,
        volume=1.0, density=1.0, kinetic_energy=lambda: 0.0,
        printed_force=(0.0, 0.0), speed=0.0, x=0.0, y=0.0,
        get_nearest=lambda: None,
    )
    previous_circles = state.circles[:]
    state.circles.clear()
    try:
        Circle.print_info(body, 100)
        assert "Name : Terre" in captured
        assert captured[-1] == "ID : 1"
    finally:
        state.engine = previous_engine
        state.circles[:] = previous_circles


def test_named_body_label_is_translated_and_omits_default_names(monkeypatch):
    import pygame
    from core import state
    from core.utils import Utils
    from physics.circle import Circle

    pygame.font.init()

    class Screen:
        def __init__(self):
            self.drawn = []

        def get_width(self):
            return 320

        def get_rect(self):
            return pygame.Rect(0, 0, 320, 240)

        def blit(self, surface, rect):
            self.drawn.append((surface, rect))

    screen = Screen()
    engine = SimpleNamespace(
        font=pygame.font.Font(None, 16), camera=SimpleNamespace(scale=1.0),
        screen_mode="dark", world_to_screen=lambda x, y: (100, 100),
        language="en",
    )
    monkeypatch.setattr(state, "engine", engine)
    monkeypatch.setattr(Utils, "reserve_text_rect", lambda rect: True)
    body = object.__new__(Circle)
    body.number = 1
    body.name = "Earth"
    body.get_interpolated_state = lambda alpha: {
        "x": 1.0, "y": 2.0, "radius": 4.0,
    }

    body.draw_name_label(screen)
    assert len(screen.drawn) == 1
    assert screen.drawn[0][0].get_width() == engine.font.size("Earth")[0]
    body.name = "Body 1"
    body.draw_name_label(screen)
    assert len(screen.drawn) == 1


def test_named_body_label_clamps_extreme_screen_coordinates(monkeypatch):
    import pygame
    from core import state
    from physics.circle import Circle

    pygame.font.init()

    class Screen:
        def get_width(self):
            return 320

        def get_height(self):
            return 240

        def get_rect(self):
            return pygame.Rect(0, 0, self.get_width(), self.get_height())

    screen = Screen()
    engine = SimpleNamespace(
        font=pygame.font.Font(None, 16), camera=SimpleNamespace(scale=1.0),
        screen_mode="dark", world_to_screen=lambda x, y: (1e100, 1e100),
        language="en",
    )
    monkeypatch.setattr(state, "engine", engine)
    body = object.__new__(Circle)
    body.number = 1
    body.name = "Earth"
    body.get_interpolated_state = lambda alpha: {
        "x": 1.0, "y": 2.0, "radius": 4.0,
    }

    label, rect = body.prepare_name_label(screen)

    assert label.get_width() <= screen.get_width()
    assert rect.left == screen.get_width() - label.get_width()
    assert rect.bottom == screen.get_height()


def test_named_body_label_ignores_non_finite_screen_coordinates(monkeypatch):
    import pygame
    from core import state
    from physics.circle import Circle

    pygame.font.init()
    engine = SimpleNamespace(
        font=pygame.font.Font(None, 16), camera=SimpleNamespace(scale=1.0),
        screen_mode="dark", world_to_screen=lambda x, y: (0.0, float("inf")),
        language="en",
    )
    monkeypatch.setattr(state, "engine", engine)
    body = object.__new__(Circle)
    body.number = 1
    body.name = "Earth"
    body.get_interpolated_state = lambda alpha: {
        "x": 1.0, "y": 2.0, "radius": 4.0,
    }

    assert body.prepare_name_label(SimpleNamespace(get_width=lambda: 320)) is None


def test_named_body_label_yields_to_reserved_hud_text(monkeypatch):
    import pygame
    from core import state
    from core.utils import Utils
    from physics.circle import Circle

    pygame.font.init()

    class Screen:
        def __init__(self):
            self.drawn = []

        def get_width(self):
            return 320

        def get_rect(self):
            return pygame.Rect(0, 0, 320, 240)

        def blit(self, surface, rect):
            self.drawn.append((surface, rect))

    screen = Screen()
    font = pygame.font.Font(None, 16)
    monkeypatch.setattr(state, "engine", SimpleNamespace(
        font=font, camera=SimpleNamespace(scale=1.0), screen_mode="dark",
        world_to_screen=lambda x, y: (100, 100), language="en",
    ))
    body = object.__new__(Circle)
    body.number = 1
    body.name = "Earth"
    body.mass = 1.0
    body.get_interpolated_state = lambda alpha: {
        "x": 1.0, "y": 2.0, "radius": 4.0,
    }

    label_width, label_height = font.size("Earth")
    label_rect = pygame.Rect(
        round(100 - label_width / 2),
        round(100 - 4 - label_height - 4),
        label_width,
        label_height,
    )
    Utils.begin_text_frame()
    try:
        assert Utils.reserve_text_rect(label_rect)
        body.draw_name_label(screen)
        assert screen.drawn == []
    finally:
        Utils.begin_text_frame()


def test_nearby_body_names_are_repositioned_by_mass_priority(monkeypatch):
    import pygame
    from core import state
    from core.main import Engine
    from core.utils import Utils
    from physics.circle import Circle

    pygame.font.init()

    class Screen:
        def __init__(self):
            self.drawn = []

        def get_width(self):
            return 320

        def get_rect(self):
            return pygame.Rect(0, 0, 320, 240)

        def blit(self, surface, rect):
            self.drawn.append((surface, rect.copy()))

    screen = Screen()
    engine_state = SimpleNamespace(
        font=pygame.font.Font(None, 16), camera=SimpleNamespace(scale=1.0),
        screen_mode="dark", world_to_screen=lambda x, y: (x, y),
        language="en", screen=screen,
    )
    monkeypatch.setattr(state, "engine", engine_state)

    bodies = []
    for number, name, mass, x in (
        (1, "Jupiter", 100.0, 100),
        (2, "Io", 1.0, 102),
    ):
        body = object.__new__(Circle)
        body.number = number
        body.name = name
        body.mass = mass
        body.get_interpolated_state = lambda alpha, x=x: {
            "x": x, "y": 100, "radius": 4.0,
        }
        bodies.append(body)

    monkeypatch.setattr(state, "circles", bodies)
    engine = object.__new__(Engine)
    engine.screen = screen
    engine.camera = SimpleNamespace(scale=1.0)
    engine.world_to_screen = lambda x, y: (x, y)
    Utils.begin_text_frame()
    try:
        engine._draw_body_name_labels(1.0)
    finally:
        Utils.begin_text_frame()

    assert len(screen.drawn) == 2
    jupiter_rect = next(
        rect for surface, rect in screen.drawn
        if surface.get_width() == engine_state.font.size("Jupiter")[0]
    )
    io_rect = next(
        rect for surface, rect in screen.drawn
        if surface.get_width() == engine_state.font.size("Io")[0]
    )
    io_default_x = round(102 - engine_state.font.size("Io")[0] / 2)
    io_default_y = round(
        100 - 4 - engine_state.font.size("Io")[1] - 4
    )
    assert io_rect.topleft == (io_default_x, io_default_y)
    assert jupiter_rect.topleft != (
        round(100 - engine_state.font.size("Jupiter")[0] / 2),
        round(100 - 4 - engine_state.font.size("Jupiter")[1] - 4),
    )
    assert not jupiter_rect.colliderect(io_rect)


def test_body_name_is_not_repositioned_for_text_overlap_alone(monkeypatch):
    import pygame
    from core import state
    from core.main import Engine
    from core.utils import Utils
    from physics.circle import Circle

    pygame.font.init()

    class Screen:
        def __init__(self):
            self.drawn = []

        def get_width(self):
            return 320

        def get_rect(self):
            return pygame.Rect(0, 0, 320, 240)

        def blit(self, surface, rect):
            self.drawn.append((surface, rect.copy()))

    screen = Screen()
    font = pygame.font.Font(None, 16)
    monkeypatch.setattr(state, "engine", SimpleNamespace(
        font=font, camera=SimpleNamespace(scale=1.0), screen_mode="dark",
        world_to_screen=lambda x, y: (x, y), language="en", screen=screen,
    ))

    bodies = []
    for number, name, mass, x in (
        (1, "Jupiter", 100.0, 100),
        (2, "Io", 1.0, 112),
    ):
        body = object.__new__(Circle)
        body.number = number
        body.name = name
        body.mass = mass
        body.get_interpolated_state = lambda alpha, x=x: {
            "x": x, "y": 100, "radius": 1.0,
        }
        bodies.append(body)

    monkeypatch.setattr(state, "circles", bodies)
    engine = object.__new__(Engine)
    engine.screen = screen
    engine.camera = SimpleNamespace(scale=1.0)
    engine.world_to_screen = lambda x, y: (x, y)
    Utils.begin_text_frame()
    try:
        engine._draw_body_name_labels(1.0)
    finally:
        Utils.begin_text_frame()

    assert len(screen.drawn) == 1
    assert screen.drawn[0][0].get_width() == font.size("Jupiter")[0]


def test_gravity_assist_scenario_uses_full_solar_system_and_departure_impulse():
    from physics.scenario_io import G_SI, PEDAGOGICAL_SCENARIOS

    scenario = PEDAGOGICAL_SCENARIOS[6]
    assert len(scenario["bodies"]) == 56
    bodies = {body["name"]: body for body in scenario["bodies"]}
    sun = bodies["Sun"]
    earth = bodies["Earth"]
    jupiter = bodies["Jupiter"]
    voyager = bodies["Voyager 1"]
    assert sun["is_fixed"]
    assert not earth["is_fixed"] and not jupiter["is_fixed"]
    assert scenario["parameters"]["time_acceleration"] == 720_000
    assert scenario["parameters"]["dt_sim"] == 1000
    assert "propulsion" in scenario["theory"]

    earth_radius = math.hypot(earth["x"], earth["y"])
    jupiter_radius = math.hypot(jupiter["x"], jupiter["y"])
    transfer_a = (earth_radius + jupiter_radius) / 2
    transfer_time = math.pi * math.sqrt(
        transfer_a ** 3 / (G_SI * sun["mass"])
    )
    earth_phase = math.atan2(earth["y"], earth["x"])
    jupiter_phase = math.atan2(jupiter["y"], jupiter["x"])
    jupiter_omega = math.sqrt(
        G_SI * sun["mass"] / jupiter_radius ** 3
    )
    arrival_phase_error = (
        jupiter_phase + jupiter_omega * transfer_time
        - (earth_phase + math.pi)
    )
    assert math.sin(arrival_phase_error) == pytest.approx(0.0, abs=1e-12)
    assert math.cos(arrival_phase_error) == pytest.approx(1.0, abs=1e-12)

    departure_radius = math.hypot(
        voyager["x"] - earth["x"], voyager["y"] - earth["y"]
    )
    assert departure_radius == pytest.approx(5.0e8)
    departure_v_infinity = 8_720.0
    expected_departure_speed = math.sqrt(
        departure_v_infinity ** 2
        + 2 * G_SI * earth["mass"] / departure_radius
    )
    relative_speed = math.hypot(
        voyager["vx"] - earth["vx"],
        voyager["vy"] - earth["vy"],
    )
    assert relative_speed == pytest.approx(expected_departure_speed)


def test_gravity_assist_trajectory_reaches_jupiter_with_game_integrator(monkeypatch):
    from core import state
    from physics.forces_manager import compute_forces_vectorized
    from physics.scenario_io import G_SI, PEDAGOGICAL_SCENARIOS

    scenario = PEDAGOGICAL_SCENARIOS[6]
    bodies = [
        SimpleNamespace(**body, attract_forces=[])
        for body in scenario["bodies"]
    ]
    monkeypatch.setattr(
        state, "engine", SimpleNamespace(gravitational_softening=0.0)
    )
    sun = next(body for body in bodies if body.name == "Sun")
    jupiter = next(body for body in bodies if body.name == "Jupiter")
    voyager = next(body for body in bodies if body.name == "Voyager 1")
    dt_sim = scenario["parameters"]["dt_sim"]
    encounter_radius = 2.0e10
    closest_approach = float("inf")
    incoming_velocity = outgoing_velocity = None
    incoming_solar_speed = outgoing_solar_speed = None

    for _ in range(110_000):
        compute_forces_vectorized(bodies, G_SI, False)
        for body in bodies:
            if body.is_fixed:
                continue
            fx, fy = body.attract_forces[0]
            body.vx += fx / body.mass * dt_sim
            body.vy += fy / body.mass * dt_sim
            body.x += body.vx * dt_sim
            body.y += body.vy * dt_sim
        jupiter_distance = math.hypot(
            voyager.x - jupiter.x, voyager.y - jupiter.y
        )
        closest_approach = min(closest_approach, jupiter_distance)
        if jupiter_distance <= encounter_radius and incoming_velocity is None:
            incoming_velocity = (
                voyager.vx - jupiter.vx, voyager.vy - jupiter.vy
            )
            incoming_solar_speed = math.hypot(
                voyager.vx - sun.vx, voyager.vy - sun.vy
            )
        elif (
            incoming_velocity is not None
            and jupiter_distance > encounter_radius
            and outgoing_velocity is None
        ):
            outgoing_velocity = (
                voyager.vx - jupiter.vx, voyager.vy - jupiter.vy
            )
            outgoing_solar_speed = math.hypot(
                voyager.vx - sun.vx, voyager.vy - sun.vy
            )
            break

    assert incoming_velocity is not None
    assert outgoing_velocity is not None
    turn_angle = math.degrees(math.acos(
        max(
            -1.0,
            min(
                1.0,
                (
                    incoming_velocity[0] * outgoing_velocity[0]
                    + incoming_velocity[1] * outgoing_velocity[1]
                )
                / (
                    math.hypot(*incoming_velocity)
                    * math.hypot(*outgoing_velocity)
                ),
            ),
        )
    ))
    assert 4.0e9 < closest_approach < 8.0e9
    assert 35.0 < turn_angle < 55.0
    assert outgoing_solar_speed > incoming_solar_speed


def test_tidal_scenario_observation_bodies_can_move(monkeypatch):
    from core import state
    from physics.forces_manager import compute_forces_vectorized
    from physics.scenario_io import G_SI, PEDAGOGICAL_SCENARIOS

    scenario = PEDAGOGICAL_SCENARIOS[12]
    bodies = [
        SimpleNamespace(
            x=data["x"], y=data["y"], vx=data["vx"], vy=data["vy"],
            mass=data["mass"], is_fixed=data["is_fixed"],
            attract_forces=[],
        )
        for data in scenario["bodies"]
    ]
    monkeypatch.setattr(state, "engine", SimpleNamespace(gravitational_softening=0.0))
    initial_positions = [(body.x, body.y) for body in bodies]
    compute_forces_vectorized(bodies, G_SI, False)
    for body in bodies:
        if not body.is_fixed:
            fx, fy = body.attract_forces[0]
            body.vx += fx / body.mass * 10
            body.vy += fy / body.mass * 10
            body.x += body.vx * 10
            body.y += body.vy * 10

    assert bodies[0].is_fixed
    assert all(
        (body.x, body.y) != initial
        for body, initial in zip(bodies[1:], initial_positions[1:])
    )


def test_scenario_body_names_are_available_in_both_languages():
    from core.i18n import translate

    names = {
        "Astre": "Celestial body",
        "Sonde": "Probe",
        "Corps A": "Body A",
        "Corps B": "Body B",
        "Corps C": "Body C",
        "Étoile": "Star",
        "Planète": "Planet",
        "Planète interne": "Inner planet",
        "Planète externe": "Outer planet",
        "Sonde circulaire": "Circular-orbit probe",
        "Sonde de libération": "Escape-velocity probe",
        "Astre central": "Central body",
        "Sonde L4": "L4 probe",
        "Masse primaire": "Primary mass",
        "Masse secondaire": "Secondary mass",
        "Lune test": "Test moon",
        "Compagnon": "Companion",
        "Soleil": "Sun",
        "Terre": "Earth",
        "Mars": "Mars",
        "Point A": "Test point A",
        "Point B": "Test point B",
        "Masse A": "Mass A",
        "Masse B": "Mass B",
    }

    for french, english in names.items():
        assert translate(french, "fr") == french
        assert translate(french, "en") == english
        assert translate(english, "fr") == french


def test_velocity_vector_lengths_do_not_depend_on_time_acceleration(monkeypatch):
    from core import state
    from core.utils import Utils
    from physics.circle import Circle

    circle = object.__new__(Circle)
    circle.global_speed_vector_scale = 5000.0
    circle.vector_width = 1
    circle.GSV_color = (255, 0, 0)
    circle.CSV_x_color = (0, 255, 0)
    circle.CSV_y_color = (255, 255, 0)
    circle.get_interpolated_state = lambda alpha: {
        "x": 10.0, "y": 20.0, "vx": 2.0, "vy": -3.0,
    }
    drawn_lines = []
    monkeypatch.setattr(
        Utils, "draw_line",
        staticmethod(lambda color, start, end, *args: drawn_lines.append(
            (color, start, end)
        )),
    )

    outputs = []
    for acceleration in (1.0, 1e6):
        monkeypatch.setattr(
            state, "engine",
            SimpleNamespace(
                time_acceleration=acceleration,
                cardinal_vectors=True,
                world_to_screen=lambda x, y: (x, y),
            ),
        )
        drawn_lines.clear()
        circle.print_global_speed_vector()
        outputs.append(list(drawn_lines))

    assert outputs[0] == outputs[1]
    assert len(outputs[0]) == 3


def test_loading_a_scenario_resets_settings_from_the_previous_one(monkeypatch):
    from core import scenario_manager, state
    from physics.scenario_io import PEDAGOGICAL_SCENARIOS

    reversed_index = next(
        index for index, scenario in enumerate(PEDAGOGICAL_SCENARIOS)
        if scenario["title"] == "Gravité répulsive"
    )

    class Body:
        def __init__(self, x, y, density, mass):
            self.x, self.y, self.density, self.mass = x, y, density, mass
            self.radius = 1.0

    engine = SimpleNamespace(
        **PEDAGOGICAL_SCENARIOS[reversed_index]["parameters"],
        random_seed=0,
        set_random_seed=lambda seed: None,
        establish_history_baseline=lambda: None,
    )
    previous_engine, previous_circles = state.engine, state.circles[:]
    state.engine = engine
    state.circles.clear()
    monkeypatch.setattr(scenario_manager, "Circle", Body)
    try:
        scenario_manager.load_preset(engine, reversed_index)
        assert engine.reversed_gravity is True
        scenario_manager.load_preset(engine, 0)
        assert engine.reversed_gravity is False
        assert engine.dt_sim == 1.0
        assert engine.time_acceleration == 120.0
    finally:
        state.engine = previous_engine
        state.circles[:] = previous_circles


def test_config_panel_builds_with_the_active_ui_scale(monkeypatch):
    import pygame
    from core import state
    from rendering import config_panel

    pygame.font.init()

    class DummyWidget:
        def __init__(self, *args, **kwargs):
            self.args = args
            self.kwargs = kwargs
            self.value = ""
            self.error = ""

    class Camera:
        min_scale = 0.1
        max_scale = 10.0
        scale = 1.0

    clear_calls = []
    engine = SimpleNamespace(
        scale_coefficient=1.0,
        random_seed=0,
        camera=Camera(),
        language="en",
        clear_simulation=lambda: clear_calls.append(True),
        _toggle_measurement=lambda: None,
        is_paused=True,
        restore_history=lambda direction: None,
        reset_simulation=lambda: None,
    )
    previous_engine, previous_circles = state.engine, state.circles[:]
    state.engine = engine
    state.circles.clear()
    monkeypatch.setattr(config_panel, "SectionTitle", DummyWidget)
    monkeypatch.setattr(config_panel, "Checkbox", DummyWidget)
    monkeypatch.setattr(config_panel, "Toggle", DummyWidget)
    monkeypatch.setattr(config_panel, "Slider", DummyWidget)
    monkeypatch.setattr(config_panel, "Button", DummyWidget)
    monkeypatch.setattr(config_panel, "TextInput", DummyWidget)

    panel = config_panel.ConfigPanel.__new__(config_panel.ConfigPanel)
    panel.engine = engine
    panel.widgets = []
    panel.px = panel.py = 0
    panel.pw, panel.ph = 650, 750
    panel.font_sm = pygame.font.Font(None, 16)
    panel.font_med = pygame.font.Font(None, 20)
    panel.scroll = 0
    panel.inspector_open = False
    panel._rebuild_pending = False
    panel._sec = lambda x, y, text: y + 20
    panel._checkbox = lambda x, y, *args: y + 30
    panel._toggle = lambda x, y, *args, **kwargs: y + 36
    panel._slider = lambda x, y, *args, **kwargs: y + 60
    try:
        panel._build()
        assert panel.widgets
        language_toggle = next(
            widget for widget in panel.widgets
            if len(widget.args) > 3 and widget.args[3] == "Language"
        )
        assert language_toggle.args[6:8] == ("French", "English")
        assert language_toggle.kwargs["value_a"] == "fr"
        assert language_toggle.kwargs["value_b"] == "en"
        language_toggle.args[8]("fr")
        assert engine.language == "fr"
        assert panel._rebuild_pending
        clear_button = next(
            widget for widget in panel.widgets
            if len(widget.args) > 4 and widget.args[4] == "Clear Simulation"
        )
        panel.inspector_open = True
        clear_button.args[6]()
        assert clear_calls == [True]
        assert not panel.inspector_open
        assert panel._rebuild_pending
    finally:
        state.engine = previous_engine
        state.circles[:] = previous_circles


def test_clear_simulation_resets_world_and_transient_state():
    from core import main, state

    class History:
        def __init__(self):
            self.cleared = False
            self.captured = False

        def clear(self):
            self.cleared = True

        def capture(self, circles, simulation_time):
            self.captured = not circles and simulation_time == 0.0

    old_circles = state.circles[:]
    state.circles[:] = [object()]
    history = History()
    engine = SimpleNamespace(
        body_frame_active=True,
        exit_body_frame=lambda: setattr(engine, "body_frame_active", False),
        camera=SimpleNamespace(end_pan=lambda: None),
        circle_selected=True,
        focused_circle_number=8,
        focus_ox=1.0,
        focus_oy=2.0,
        temp_circle=object(),
        mouse_down=True,
        mouse_down_start_time=1.0,
        can_create_circle=False,
        circle_collided=True,
        collision_detected=True,
        body_launch_start=(1.0, 2.0),
        body_launch_screen=(3, 4),
        body_aiming=True,
        time_accumulator=4.0,
        simulation_time=12.0,
        diagnostics_counter=5,
        diagnostics_data={"total": 1.0},
        diagnostics_initial_energy=1.0,
        numerical_reliability=("green", 0.0, 1.0),
        graph_history=[(1.0,)],
        history_step_count=3,
        prediction_cache=[(1.0, 2.0)],
        prediction_last_update=2.0,
        measurement_points=[(1.0, 2.0)],
        active_scenario={"title": "test"},
        scenario_index=2,
        simulation_history=history,
    )
    engine.establish_history_baseline = (
        lambda: main.Engine.establish_history_baseline(engine)
    )
    try:
        main.Engine.clear_simulation(engine)

        assert not state.circles
        assert not engine.body_frame_active
        assert not engine.circle_selected
        assert engine.focused_circle_number is None
        assert engine.focus_ox == engine.focus_oy == 0.0
        assert engine.temp_circle is None
        assert not engine.mouse_down
        assert engine.can_create_circle
        assert not engine.circle_collided
        assert not engine.collision_detected
        assert engine.body_launch_start is None
        assert engine.body_launch_screen is None
        assert not engine.body_aiming
        assert engine.time_accumulator == 0.0
        assert engine.simulation_time == 0.0
        assert engine.diagnostics_data == {}
        assert engine.diagnostics_initial_energy is None
        assert engine.numerical_reliability is None
        assert engine.graph_history == []
        assert engine.history_step_count == 0
        assert engine.prediction_cache == []
        assert engine.measurement_points == []
        assert engine.active_scenario == {}
        assert engine.scenario_index is None
        assert engine._field_cache is None
        assert history.cleared and history.captured
    finally:
        state.circles[:] = old_circles


def test_diagnostics_graph_stays_above_bottom_right_global_hud():
    import pygame
    from core.main import Engine

    class FakeFont:
        def render(self, text, antialias, color):
            surface = pygame.Surface((500, 10))
            surface.fill(color)
            return surface

    screen = pygame.Surface((1600, 900))
    engine = SimpleNamespace(
        screen=screen,
        txt_size=24,
        txt_gap=12,
        scale_coefficient=0.75,
        font=FakeFont(),
        graph_history=[],
    )

    graph = Engine._diagnostics_graph_rect(engine)
    camera_zoom_y = 900 - 20 - 3 * engine.txt_size - 2 * engine.txt_gap

    assert graph == pygame.Rect(1120, camera_zoom_y - 9 - 190, 460, 190)
    assert graph.bottom < camera_zoom_y

    engine._diagnostics_graph_rect = lambda: graph
    Engine._draw_diagnostics_graph(engine)
    legend_y = graph.y - 10 - int(4 * engine.scale_coefficient)
    legend_x = min(graph.x + 7, screen.get_width() - 7 - 500)
    assert legend_y < graph.y
    assert legend_x >= 0
    assert legend_x + 500 <= screen.get_width()
    assert screen.get_at((legend_x, legend_y))[:3] == (255, 255, 255)


def test_diagnostics_graph_scrolls_recent_samples_across_plot():
    import pygame
    from core.main import Engine

    class FakeFont:
        def render(self, text, antialias, color):
            return pygame.Surface((10, 10))

    engine = SimpleNamespace(
        screen=pygame.Surface((1600, 900)),
        txt_size=24,
        txt_gap=12,
        scale_coefficient=0.75,
        font=FakeFont(),
        graph_history=[
            (index, float(index), float(index), float(index), 0.0)
            for index in range(500)
        ],
    )
    graph = pygame.Rect(1120, 500, 460, 190)
    engine._diagnostics_graph_rect = lambda: graph
    drawn_lines = []
    original_lines = pygame.draw.lines
    pygame.draw.lines = lambda surface, color, closed, points, width: (
        drawn_lines.append((color, points))
    )
    try:
        Engine._draw_diagnostics_graph(engine)
    finally:
        pygame.draw.lines = original_lines

    assert len(drawn_lines) == 3
    points = drawn_lines[0][1]
    assert len(points) == 20
    assert points[0] == (15, 165)
    assert points[-1] == (445, 30)


def test_default_scenario_is_selected_by_its_title(monkeypatch):
    from core import main, scenario_manager
    from physics.scenario_io import PEDAGOGICAL_SCENARIOS

    expected_index = next(
        index for index, scenario in enumerate(PEDAGOGICAL_SCENARIOS)
        if scenario["title"] == "Système solaire complet"
    )
    loaded = []

    def load_preset(engine, index):
        loaded.append(index)
        return PEDAGOGICAL_SCENARIOS[index]

    monkeypatch.setattr(scenario_manager, "load_preset", load_preset)
    engine = SimpleNamespace(scenario_index=None)

    main.Engine._load_default_scenario(engine)

    assert loaded == [expected_index]
    assert engine.scenario_index == expected_index


def test_config_panel_text_inputs_capture_global_input_and_release_focus(monkeypatch):
    import pygame
    from core import main
    from rendering.config_panel import ConfigPanel
    from rendering.ui_widgets import TextInput

    field = object.__new__(TextInput)
    field.focused = True
    panel = object.__new__(ConfigPanel)
    panel.visible = True
    panel.widgets = [field]

    assert panel.has_keyboard_focus
    engine = SimpleNamespace(config_panel=panel)
    assert main.Engine._text_input_active(engine)

    monkeypatch.setattr(pygame.key, "stop_text_input", lambda: None)
    panel._clear_text_input_focus()
    assert not panel.has_keyboard_focus
    assert not main.Engine._text_input_active(engine)


def test_config_panel_captures_mouse_clicks_only_inside_visible_panel():
    import pygame
    from rendering.config_panel import ConfigPanel

    panel = object.__new__(ConfigPanel)
    panel.visible = True
    panel.panel_rect = pygame.Rect(10, 20, 100, 80)

    assert panel.captures_mouse_position((20, 30))
    assert not panel.captures_mouse_position((0, 0))
    panel.visible = False
    assert not panel.captures_mouse_position((20, 30))


def test_selected_body_info_rows_do_not_overlap(monkeypatch):
    import pygame
    from core import state
    from physics.circle import Circle
    from core.utils import Utils

    rows = []
    body = SimpleNamespace(
        number=1, name="Test body", age=0.0, mass=10.0, radius=1.0, volume=4.0,
        density=2.0, speed=3.0, printed_force=(0.0, 0.0),
        x=0.0, y=0.0, vx=0.0, vy=0.0,
        get_nearest=lambda: (2, 1.0),
        kinetic_energy=lambda: 45.0,
    )
    reference = SimpleNamespace(
        number=2, name="Other", mass=20.0, x=10.0, y=0.0, vx=0.0, vy=0.0,
    )
    old_engine, old_circles = state.engine, state.circles[:]
    pygame.font.init()
    state.engine = SimpleNamespace(
        G=1.0, screen=pygame.Surface((640, 720)),
        font=pygame.font.Font(None, 16), txt_gap=2, txt_size=16,
        scale_coefficient=1.0, language="en",
    )
    state.circles[:] = [body, reference]
    monkeypatch.setattr(pygame.draw, "rect", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        Utils, "write_screen",
        lambda text, dest, color, line=0, **kwargs: rows.append((text, line)),
    )
    try:
        Circle.print_info(body, 200)
        orbit_row = next(line for text, line in rows if text.startswith("Orbit :"))
        nearest_row = next(
            line for text, line in rows if text.startswith("Nearest body :")
        )
        assert nearest_row == orbit_row + 1
    finally:
        state.engine = old_engine
        state.circles[:] = old_circles


def test_selected_body_info_block_shifts_down_as_a_unit(monkeypatch):
    import pygame
    from core import state
    from core.utils import Utils
    from physics.circle import Circle

    pygame.font.init()
    screen = pygame.Surface((640, 720))
    font = pygame.font.Font(None, 16)
    body = SimpleNamespace(
        number=1, name="Test body", age=0.0, mass=10.0, radius=1.0,
        volume=4.0, density=2.0, speed=3.0, printed_force=(0.0, 0.0),
        x=0.0, y=0.0, get_nearest=lambda: None,
        kinetic_energy=lambda: 45.0,
    )
    previous_engine, previous_circles = state.engine, state.circles[:]
    state.engine = SimpleNamespace(
        G=1.0, screen=screen, font=font, txt_gap=2, txt_size=16,
        scale_coefficient=1.0, language="en",
    )
    state.circles[:] = [body]
    drawn = []
    write_screen = Utils.write_screen

    def capture(text, *args, **kwargs):
        rect = write_screen(text, *args, **kwargs)
        drawn.append((text, rect))
        return rect

    monkeypatch.setattr(Utils, "write_screen", staticmethod(capture))
    separator_rects = []
    monkeypatch.setattr(
        pygame.draw, "rect",
        lambda surface, color, rect: separator_rects.append(rect),
    )
    try:
        Utils.begin_text_frame()
        blocker = pygame.Rect(20, 160, 340, 5)
        assert Utils.reserve_text_rect(blocker)
        Circle.print_info(body, 200)

        assert all(rect is not None for _, rect in drawn)
        block_offset = drawn[0][1].top - 180
        assert block_offset > 0
        assert separator_rects == [
            (20, 160 + block_offset, 340, 5)
        ]
        assert drawn[1][1].top == 180 + block_offset + 2 * 18
        assert all(not rect.colliderect(blocker) for _, rect in drawn)
        line_numbers = (
            ("Age :", 2), ("Mass :", 3), ("Radius :", 4),
            ("Volume :", 5), ("Density :", 6), ("Kinetic energy :", 8),
            ("Force applied :", 9), ("Velocity :", 10),
            ("Coordinates :", 11), ("Nearest body :", 13), ("ID :", 1),
        )
        for text, rect in drawn:
            line = next(
                (number for prefix, number in line_numbers
                 if text.startswith(prefix)),
                0,
            )
            assert rect.top == 180 + block_offset + line * 18
    finally:
        Utils.begin_text_frame()
        state.engine = previous_engine
        state.circles[:] = previous_circles


def test_global_left_hud_shifts_down_as_a_unit(monkeypatch):
    import pygame
    from core import state
    from core.main import Engine
    from core.utils import Utils

    pygame.font.init()
    screen = pygame.Surface((640, 480))
    font = pygame.font.Font(None, 16)
    engine = object.__new__(Engine)
    engine.screen = screen
    engine.font = font
    engine.txt_gap = 2
    engine.txt_size = 16
    engine.time_acceleration = 1.0
    engine.camera = SimpleNamespace(scale=1.0)
    engine.circle_selected = False
    engine.is_paused = False
    engine.displayed_FPS = 60
    engine.net_simulation_time = lambda: 0.0
    previous_engine, previous_circles = state.engine, state.circles[:]
    state.engine = engine
    state.circles.clear()
    written = []
    monkeypatch.setattr(
        Utils, "write_screen",
        lambda text, dest, color, line=0, **kwargs:
        written.append((text, dest, line)),
    )
    try:
        Utils.begin_text_frame()
        blocker = pygame.Rect(20, 20, 180, font.get_linesize())
        assert Utils.reserve_text_rect(blocker)
        Engine.print_global_info(engine, 20)

        left_rows = [
            item for item in written
            if item[0].startswith((
                "Number of bodies :", "Total mass :", "Heaviest body :",
                "Oldest body :",
            ))
        ]
        assert len(left_rows) == 4
        offset = left_rows[0][1][1] - 20
        assert offset > 0
        assert [row[2] for row in left_rows] == [0, 1, 2, 3]
        assert all(row[1][1] == 20 + offset for row in left_rows)
    finally:
        Utils.begin_text_frame()
        state.engine = previous_engine
        state.circles[:] = previous_circles


def test_shared_text_renderer_moves_overlapping_labels(monkeypatch):
    import pygame
    from core import state
    from core.utils import Utils

    pygame.font.init()
    screen = pygame.Surface((220, 100))
    font = pygame.font.Font(None, 18)
    previous_engine = state.engine
    state.engine = SimpleNamespace(
        screen=screen,
        font=font,
        txt_gap=2,
        txt_size=font.get_height(),
    )
    try:
        Utils.begin_text_frame()
        first = Utils.write_screen("First label", (10, 10))
        second = Utils.write_screen("Second label", (10, 10))
        third = Utils.write_screen("Third label", (10, 10))

        assert first is not None and second is not None and third is not None
        assert not first.colliderect(second)
        assert not first.colliderect(third)
        assert not second.colliderect(third)
        assert all(
            0 <= rect.left and rect.right <= screen.get_width()
            and 0 <= rect.top and rect.bottom <= screen.get_height()
            for rect in (first, second, third)
        )

        Utils.begin_text_frame()
        wrapped = Utils.write_screen(
            "A very long label that must wrap before it reaches the screen edge",
            (180, 10),
        )
        assert wrapped is not None
        assert wrapped.right <= screen.get_width()
        assert wrapped.bottom <= screen.get_height()
    finally:
        state.engine = previous_engine


def test_fixed_hud_text_does_not_shift_around_reserved_text(monkeypatch):
    import pygame
    from core import state
    from core.utils import Utils

    pygame.font.init()
    screen = pygame.Surface((220, 100))
    font = pygame.font.Font(None, 18)
    previous_engine = state.engine
    state.engine = SimpleNamespace(
        screen=screen,
        font=font,
        txt_gap=2,
        txt_size=font.get_height(),
    )
    try:
        Utils.begin_text_frame()
        obstruction = pygame.Rect(10, 10, 90, font.get_linesize())
        assert Utils.reserve_text_rect(obstruction)
        fixed = Utils.write_screen(
            "Global HUD line", (10, 10), avoid_overlaps=False
        )
        assert fixed is not None
        assert fixed.top == 10
        assert fixed.colliderect(obstruction)
    finally:
        Utils.begin_text_frame()
        state.engine = previous_engine


def test_analytic_orbit_segments_are_clipped_before_pygame_draw():
    import pygame
    from core.main import _clip_segment_to_screen

    pygame.init()
    screen = pygame.Surface((800, 600))
    cases = (
        ((-1e100, 300.0), (1e100, 300.0)),
        ((400.0, -1e100), (400.0, 1e100)),
        ((-1e100, -1e100), (-2e100, -2e100)),
        ((float("inf"), 10.0), (20.0, 30.0)),
    )
    clipped = [_clip_segment_to_screen(start, end, 800, 600) for start, end in cases]
    assert clipped[0] == ((0, 300), (799, 300))
    assert clipped[1] == ((400, 0), (400, 599))
    assert clipped[2] is None
    assert clipped[3] is None
    for segment in clipped:
        if segment is not None:
            pygame.draw.line(screen, (0, 255, 0), segment[0], segment[1], 1)


def test_reliability_indicator_uses_energy_drift_and_relative_step():
    from core import state
    from core.main import Engine

    original_bodies = state.circles[:]
    state.circles[:] = [
        SimpleNamespace(x=0.0, y=0.0, vx=0.0, vy=0.0, mass=1.0),
        SimpleNamespace(x=1.0, y=0.0, vx=0.0, vy=0.0, mass=1.0),
    ]
    engine = SimpleNamespace(
        diagnostics_initial_energy=-1.0, diagnostics_data={"total": -1.0001},
        gravity=1.0, dt_sim=0.001, numerical_reliability=None,
    )
    try:
        Engine._update_numerical_reliability(engine)
        assert engine.numerical_reliability[0] == "green"
        engine.dt_sim = 1.0
        Engine._update_numerical_reliability(engine)
        assert engine.numerical_reliability[0] == "red"
    finally:
        state.circles[:] = original_bodies
