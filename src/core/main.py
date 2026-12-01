# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# Contact: nils.dontot.pro@gmail.com
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.

"""
Gravity Engine 3.12 — Helpful Boxes Edition
Real-time N-body gravitational simulator by Nils DONTOT (Nitr0xis)
Copyright (c) 2026 Nils DONTOT

--- Project Information ---
Email: nils.dontot.pro@gmail.com
GitHub account: https://github.com/Nitr0xis/
GitHub repository: https://github.com/Nitr0xis/GravityEngine/
License: GPL-3.0 (https://www.gnu.org/licenses/gpl-3.0)
README: https://github.com/Nitr0xis/GravityEngine/blob/main/README.md

--- Dependencies ---
Pygame: https://www.pygame.org/
Atlas - File management module:
    Email: nils.dontot.pro@gmail.com
    GitHub account: https://github.com/Nitr0xis/
    GitHub repository: https://github.com/Nitr0xis/Atlas/
    License: MIT (https://opensource.org/licenses/MIT)
    README: https://github.com/Nitr0xis/Atlas/blob/main/README.md

CONTROLS:
    H/I : Display the help overlay
    A/E : Zoom in/out
    Arrow keys : Pan the camera
    Space : Pause/resume the simulation
    V : Toggle velocity and force vectors
    R : Toggle random velocity mode
    G : Toggle reversed gravity
    P : Generate a random environment
    T : Reset the camera
    F : Focus on the selected body
    Delete/Backspace : Delete the selected body
    Escape : Exit or close the configuration panel
    Left click : Select a body or create one in empty space
    Left-click and hold : Increase the size of a new body
    Right-click and drag : Pan the camera
    Mouse wheel : Zoom in/out
    B : Toggle the gravitational lensing grid
    C : Open/close the configuration panel

PHYSICS:
    Newtonian gravity (F = G×m₁×m₂/r²), momentum conservation,
    fixed timestep, continuous collision detection and body fusion
"""


# Standard library imports
import os  # For file system operations
import time  # For time tracking and delays
import math
from typing import Optional  # For args typing

from math import *
import random

import pygame


# Import my own modules
from core import state
from core.i18n import translate as tr
from core.logger import Logger
from core.utils import Utils
from core.action_manager import ActionManager
from core.atlas import FileManager
from core.debugger import Debugger

from physics.collision_grid import build_collision_grid
from physics.forces_manager import compute_forces
from physics.calibration import calibrate_force_threshold
from physics.circle import Circle
from physics.diagnostics import compute_diagnostics
from physics.units import G_SI
from physics.history import SimulationHistory
from physics.prediction import predict_test_body
from physics.kepler import kepler_ellipse
from physics.orbital_elements import orbital_elements
from physics.scenario_io import PEDAGOGICAL_SCENARIOS
from rendering.field_overlay import draw_field_overlay
from physics.time_model import (
    format_sim_duration,
    is_aiming_launch,
    launch_velocity,
    real_seconds_per_step,
)

from rendering.color import Display
from rendering.camera import Camera
from rendering.temp_text import TempText
from rendering.config_panel import ConfigPanel
from rendering.gravitational_grid import draw_gravitational_grid
from rendering.ui_widgets import Button


# Global reference expected by Circle, TempText, ActionManager, Utils, etc.
engine: Optional["Engine"] = None


def _clip_segment_to_screen(start, end, width, height):
    """Clip a projected line segment before converting it to Pygame integers."""
    x0, y0 = map(float, start)
    x1, y1 = map(float, end)
    if not all(math.isfinite(value) for value in (x0, y0, x1, y1)):
        return None

    xmax, ymax = width - 1, height - 1

    def outcode(x, y):
        return (
            (1 if x < 0 else 0)
            | (2 if x > xmax else 0)
            | (4 if y < 0 else 0)
            | (8 if y > ymax else 0)
        )

    def interpolate(first, second, t):
        magnitude = max(abs(first), abs(second), 1.0)
        return ((first / magnitude) * (1.0 - t)
                + (second / magnitude) * t) * magnitude

    for _ in range(8):
        code0, code1 = outcode(x0, y0), outcode(x1, y1)
        if not (code0 | code1):
            return (
                (int(round(x0)), int(round(y0))),
                (int(round(x1)), int(round(y1))),
            )
        if code0 & code1:
            return None

        code = code0 or code1
        if code & 8:
            boundary = ymax
            magnitude = max(abs(y0), abs(y1), abs(boundary), 1.0)
            denominator = y1 / magnitude - y0 / magnitude
            if denominator == 0:
                return None
            t = (boundary / magnitude - y0 / magnitude) / denominator
            x = interpolate(x0, x1, t)
            y = boundary
        elif code & 4:
            boundary = 0
            magnitude = max(abs(y0), abs(y1), 1.0)
            denominator = y1 / magnitude - y0 / magnitude
            if denominator == 0:
                return None
            t = -y0 / magnitude / denominator
            x = interpolate(x0, x1, t)
            y = boundary
        elif code & 2:
            boundary = xmax
            magnitude = max(abs(x0), abs(x1), abs(boundary), 1.0)
            denominator = x1 / magnitude - x0 / magnitude
            if denominator == 0:
                return None
            t = (boundary / magnitude - x0 / magnitude) / denominator
            x = boundary
            y = interpolate(y0, y1, t)
        else:
            boundary = 0
            magnitude = max(abs(x0), abs(x1), 1.0)
            denominator = x1 / magnitude - x0 / magnitude
            if denominator == 0:
                return None
            t = -x0 / magnitude / denominator
            x = boundary
            y = interpolate(y0, y1, t)

        if not 0 <= t <= 1 or not math.isfinite(x) or not math.isfinite(y):
            return None
        if code == code0:
            x0, y0 = x, y
        else:
            x1, y1 = x, y
    return None


"""
TODO:
   - redo the key bindings using the ctrl key
   - add collision epsilon
   - add a color field which shows the attract field of the selected body
   - mass transfer on collision without fusion
   - add scenarios in JSON
   - add a CSV export method

For my NSI projects:
    - advanced data system with curves (choice between pygame and tkinter) [using matplotlib + tkinter in the same window]

Ideas:
    -=-=-=-=-
"""


# ==================================================================================
# ==================================================================================


# -----------------
# class Engine
# -----------------
class Engine:
    def __init__(self):
        """
        Initialize the Gravity Engine simulation.
        
        Controls:
            - Space -> pause/unpause
            - Mouse wheel (optional) -> create the smallest bodies possible
            - V -> toggle velocity vectors
            - R -> toggle random_mode
            - G -> toggle reversed gravity
            - Left/Right/Wheel click -> hold to create bodies
                                    -> select/deselect body
            - Delete -> Delete selected body
        """

        t_start = time.perf_counter()

        # ==================== FILE MANAGER ====================    
        self.fm = FileManager(
            project_name="GravityEngine",
            dev_data_folder="user_data",
            use_documents=True
        )
        
        # Create necessary folders
        self.screenshots_folder_path = self.fm.create_folder('screenshots')
        self.saves_folder_path = self.fm.create_folder('saves')
        self.logs_folder_path = self.fm.create_folder('logs')
        Logger.setup(self.logs_folder_path)

        # ==================== SPLASH SCREEN SETTINGS ====================
        self.splash_screen_font = self.fm.resource_path('assets/fonts/main_font.ttf')
        self.splash_screen_enabled = True  # Enable/disable splash screen
        self.splash_screen_duration = 5.0
        self.author_first_name = "Nils"  # Your first name
        self.author_last_name = "DONTOT"  # Your last name
        self.project_version = "3.13.0"
        self.project_description = "Explore the mechanics of the cosmos."
        
        # ==================== DISPLAY SETTINGS ====================
        self.screen_size_mode: Optional[str] = "FULLSCREEN"  # Between "FULLSCREEN" (Recommended), "FULLWINDOW" or None (if None, modify screen_size)
        self.screen_mode: str = "dark"  # "dark" or "light"
        self.language = "en"
        
        WIDTH: int = 0  # Modify only if you chose None for self.screen_size_mode
        HEIGHT: int = 0
        
        # Initialize screen
        self.info = pygame.display.Info()
        screen_size: tuple[int, int] = (self.info.current_w, self.info.current_h)
        available_screen_modes: list[tuple[int, int]] = pygame.display.list_modes()
        
        match self.screen_size_mode:
            case "FULLWINDOW":
                self.screen = pygame.display.set_mode(available_screen_modes[0], pygame.NOFRAME)
            case "FULLSCREEN":
                self.screen = pygame.display.set_mode(available_screen_modes[0], pygame.FULLSCREEN)
            case _:
                self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        
        pygame.display.set_caption(f'Gravity Engine {self.project_version} by {self.author_first_name} {self.author_last_name}')

        # ==================== "STATE" VARIABLE ====================

        global engine
        state.engine = self

        # ==================== TIMESTEP SETTINGS ====================
        # FPS number targeted
        self.FPS_TARGET = 120
        
        # Simulated seconds advanced by one physics step. Independent of
        # display FPS and of playback speed (PHY-02).
        self.dt_sim = (1.0 / 120.0) * 2e4
        # Wall-clock interval corresponding to dt_sim at the default playback.
        self.physics_timestep = 1.0 / 120.0
        
        # Time accumulator - accumulates real time until we can do a physics step
        self.time_accumulator = 0.0
        
        # Max accumulated time (prevents "spiral of death")
        # If accumulator > max_accumulation, clamp it to prevent infinite loop
        self.max_accumulation = 0.25  # 250 ms max (30 physics steps)
        
        # Previous frame time for delta calculation
        self.previous_time = time.time()

        # ==================== CONFIGURATION PANEL ====================
        self.config_panel: ConfigPanel | None = None  # Will be created on first open

        # ==================== SIMULATION SETTINGS ====================
        self.FPS_TARGET = 120
        self.time_acceleration = 2e4  # Simulated seconds per real second (playback)
        self.growing_speed = 0.1   # Body growth speed when creating
        
        # ==================== UI SETTINGS ====================
        self.scale_coefficient = self.screen.get_height() / 1200

        self.used_font = self.fm.resource_path('assets/fonts/main_font.ttf')
        self.txt_size: int = int(30 * self.scale_coefficient)
        self.txt_gap: int = int(15 * self.scale_coefficient)
        self.font = pygame.font.Font(self.used_font, self.txt_size)
        self.info_y: int = 20
        
        # Temporary texts
        self.temp_texts: list[TempText] = []
        
        scale = state.engine.scale_coefficient
        _focus_button_w = int(140 * scale)
        _focus_button_h = int(32 * scale)
        self.focus_button = Button(
            x=(self.screen.get_width() - _focus_button_w) // 2,
            y=(self.screen.get_height() - _focus_button_h - 2 * self.txt_gap - self.txt_size),
            w=_focus_button_w,
            h=_focus_button_h,
            text="Focus", font=self.font,
            cb=ActionManager.toggle_focus_selected,
            visible_if=lambda: self.circle_selected,
        )
   

        self.buttons: list[Button] = [
            self.focus_button
        ]

        # ==================== DEBUG SETTINGS ====================
        self.debug_mode = False
        
        # ==================== PHYSICS SETTINGS ====================
        self.G = G_SI
        self.default_gravity = self.G
        self.gravity: float = self.default_gravity
        self.fusions = True
        self.collision_model: str = "fusion"
        self.collision_restitution: float = 0.5
        self.accelerated_ccd: bool = False

        self.minimum_mass = 1e3  # in kg
        
        # Default density for new bodies (mass per unit volume)
        # This determines how large a body will be for a given mass
        self.default_density = 5.514e3  # 1000 <=> 1000 kg/m^3, by default on 5.514 (Earth density)
        self.use_interpolation = False
        self.barnes_hut_theta = 0.5  # 0 = exact (brute force), higher = faster/less accurate

        self.force_method_n_threshold: int = 800
           
        # ==================== VISUALIZATION SETTINGS ====================
        self.vectors_printed = False
        self.force_vectors = True
        self.cardinal_vectors = False
        self.vectors_in_front = True
        self.vector_scale = 1
        self.show_body_names = True

        # Background grid (gravitational lensing effect, infinite, camera-sensitive)
        self.gravitational_grid_enabled: bool = False
        self.grid_lens_amount: float = 3.5  # deformation intensity (0 = no effect)
        self.grid_target_spacing_px: float = 120.0  # target on-screen spacing (px)
        self.grid_max_lines: int = 64
 
        self.grid_subdivide_px: float = 96.0  # au-delà, sous-grille 1/5 du pas majeur
        self.grid_lens_softening_world: float = 0.0  # 0 = auto (rayon + fraction de la vue)
        # When enabled, each fixed physics step can be subdivided into
        # additional substeps based on bodies' speeds and radii.
        # This helps avoid fast bodies tunnelling through others.
        self.adaptive_substeps: bool = False
        # Max extra substeps per base step (0 = disabled, 1 = up to 2x, etc.)
        self.adaptive_substeps_max_extra: float = 0.0
        self.adaptive_timestep_eta: float = 0.05
        self.block_timesteps_enabled: bool = False
        self.gravitational_softening: float = 0.0
        self.launch_velocity_scale: float = 1.0
        self.exact_launch_enabled = False
        self.exact_launch_vx = 0.0
        self.exact_launch_vy = 0.0
        self.body_launch_start = None
        self.body_launch_screen = None
        self.body_aiming = False
        self.splash_screen_enabled: bool = True
        self.integrator_name: str = "semi_implicit_euler"
        self.random_seed: int = 0
        self.random_generator = random.Random(self.random_seed)
        self.diagnostics_counter: int = 0
        self.diagnostics_interval: int = 120
        self.diagnostics_data: dict = {}
        self.diagnostics_initial_energy: float | None = None
        self.numerical_reliability = None
        self.simulation_history = SimulationHistory(capacity=240)
        self.history_interval = 30
        self.history_step_count = 0
        self.graph_visible = False
        self.graph_history = []
        self.teacher_mode = False
        self.tutorial_enabled = False
        self.tutorial_step = 0
        self.measurement_mode = False
        self.measurement_points = []
        self.field_overlay_enabled = False
        self.field_map_quantity = "strength"
        self.prediction_enabled = False
        self.prediction_cache = []
        self.prediction_last_update = 0.0
        self.analytic_orbit_enabled = False
        self.vector_mode = "logarithmic"
        self.scenario_index = 0
        self.active_scenario = {}
        self.is_replaying = False

        # ==================== RENDERING STATE ====================
        self.current_alpha = 1.0  # Current interpolation alpha (for selection)
        
        # ==================== RANDOM GENERATION SETTINGS ====================
        self.random_mode = False
        
        # Define max random energy in Joules
        self.random_energy_per_kg = 1e-8  # J/kg

        # in kg, random beteween self.minimum_mass and value
        self.random_mass_field = 1e7  # (for camera.scale = 1.0)

        self.random_environment_number: int = 20
        
        # ==================== AUDIO SETTINGS ====================
        self.music = False
        self.music_volume = 1
        
        # ==================== SIMULATION STATE ====================
        self.is_paused = False
        self.reversed_gravity = False
        
        # Performance tracking
        self.displayed_FPS = self.FPS_TARGET
        self.frequency = self.FPS_TARGET
        self.latency = None
        self.save_time_1 = 0
        self.save_time_2 = 0
        self._fps_display_accumulator = 0.0

        # ==================== SIMULATION TIME ====================
        # time tracking
        self.simulation_time = 0.0  # Actual simulation time calculated (in seconds)
        self.simulation_time_in_pause = 0.0  # Wall-clock seconds spent paused (statistics)
        self._pause_wall_clock_start: Optional[float] = None

        # ==================== VISUAL COLLISION HANDLING ====================
        self.skip_prev_update = False  # Flag to prevent updating prev_x/prev_y

        # ===== CALIBRATION FORCE METHOD (NumPy vs Barnes-Hut) =====
        Logger.info("Calibrating force computation method...")
        t_calib_start = time.perf_counter()
        self.force_method_n_threshold = calibrate_force_threshold(self.gravity)
        self.force_method_state = {'last': 'numpy'}
        Logger.info(
            f"Calibration done in {(time.perf_counter() - t_calib_start)*1000:.0f}ms "
            f"-> threshold = {self.force_method_n_threshold}"
        )
        
        # ==================== BODY MANAGEMENT ====================
        self.circle_number = 0
        self.circle_selected = False

        # ==================== CAMERA ====================
        self.camera_basic_scale = 1.0
        self.camera_scale_factor = 1.1  # 1.1 or exp(0.05)
        self.camera = Camera(
                            x=0.0,
                            y=0.0,
                            scale=self.camera_basic_scale,
                            scale_step=self.camera_scale_factor
                        )
        self.camera_speed = 10

        self.focused_circle_number: Optional[int] = None
        self.body_frame_active = False
        self.focus_ox = 0.0
        self.focus_oy = 0.0

        # ==================== INPUT HANDLING ====================
        self.inputs: dict = {}
        self.INPUT_MAP = {}
        self.MOUSEBUTTON_MAP = {}
        self.show_help = False
        
        # Mouse interaction state
        self.mouse_down = False
        self.mouse_down_start_time = None  # Timestamp when mouse button was pressed
        self.can_create_circle = True
        self.circle_collided = False
        self.collision_detected = False
        self.temp_circle: Circle

        Logger.info(f"Engine initialized in {(time.perf_counter() - t_start)*1000:.0f}ms")

    # ==================== UI HELPERS ====================
    def notify(self, text: str, duration: float = 2.0, line: int = 0) -> None:
        """
        Display a small temporary message at the bottom of the screen.
        Used by the configuration panel to confirm actions.
        """
        y = self.screen.get_height() - (line + 2) * (self.txt_gap + self.txt_size)
        TempText(
            text=text,
            duration=duration,
            dest=(20, y)
        )
        Logger.info(f"Temporary message displayed: {text}")

    # ==================== CAMERA PROPERTIES (for UI) ====================
    @property
    def camera_zoom(self) -> float:
        """
        Zoom de la caméra exposé au panneau de configuration.
        
        Utilise directement le facteur de zoom interne de la caméra.
        """
        return self.camera.scale

    @camera_zoom.setter
    def camera_zoom(self, value: float) -> None:
        """
        Update the camera zoom from the UI.
        
        Value is automatically clamped between min_scale and max_scale.
        """
        if not hasattr(self, "camera"):
            return
        # Clamp to the camera allowed range
        value = max(self.camera.min_scale, min(value, self.camera.max_scale))
        self.camera.scale = value

    def _find_focused(self):
        n = self.focused_circle_number
        if n is None:
            return None
        for circle in state.circles:
            if circle.number == n:
                return circle
        return None

    def _handle_temporary_circle_collision(self) -> None:
        circle = self.temp_circle
        if not self.collision_detected or self.body_aiming or circle is None:
            return

        circle.radius = circle.prev_radius
        if circle.density > 0:
            volume = (4 / 3) * pi * circle.radius ** 3
            circle.mass = circle.density * volume
        else:
            circle.mass = circle.radius ** 3
        circle._interpolated_cache["alpha"] = -1.0

    def world_to_screen(self, wx, wy):
        """Screen projection with optional focus offset. Camera math stays vanilla."""
        return self.camera.world_to_screen(wx - self.focus_ox, wy - self.focus_oy)

    def screen_to_world(self, sx, sy):
        """Inverse projection; returns true world coordinates even in focus mode."""
        wx, wy = self.camera.screen_to_world(sx, sy)
        return wx + self.focus_ox, wy + self.focus_oy

    def enter_body_frame(self, body) -> None:
        """Follow `body` via a display offset. Physics coordinates are unchanged."""
        if self.body_frame_active:
            self.exit_body_frame()
        self.body_frame_active = True
        self.focused_circle_number = body.number
        self.focus_ox = float(body.x)
        self.focus_oy = float(body.y)
        self.camera.cam_x = self.screen.get_width() / 2
        self.camera.cam_y = self.screen.get_height() / 2

    def exit_body_frame(self) -> None:
        """Drop the display offset and bake it into the camera so the view does not jump."""
        if not self.body_frame_active:
            self.focused_circle_number = None
            return
        self.camera.cam_x -= self.focus_ox * self.camera.scale
        self.camera.cam_y -= self.focus_oy * self.camera.scale
        self.focus_ox = 0.0
        self.focus_oy = 0.0
        self.body_frame_active = False
        self.focused_circle_number = None

    def _sync_body_frame(self, alpha: float) -> None:
        """Update the display origin to the focused body's interpolated position."""
        if not self.body_frame_active:
            return
        body = self._find_focused()
        if body is None or not body.is_selected:
            self.exit_body_frame()
            return
        istate = body.get_interpolated_state(alpha)
        self.focus_ox = istate["x"]
        self.focus_oy = istate["y"]

    def handle_input(self, event: pygame.event.Event = None) -> None:
        """
        Handle keyboard input events.
        
        Records key press and release events in the inputs dictionary.
        
        Args:
            event: Pygame event object containing input information
        """
        if event.type is pygame.KEYDOWN:
            self.inputs[event.key] = True
        elif event.type is pygame.KEYUP:
            self.inputs[event.key] = False

    def _text_input_active(self) -> bool:
        panel = self.config_panel
        return bool(
            panel is not None and panel.visible and panel.has_keyboard_focus
        )

    """def _cull_visible(self, alpha):
        cam = self.camera
        sw, sh = self.screen.get_width(), self.screen.get_height()
        visible = []

        for circle in state.circles:
            istate = circle.get_interpolated_state(alpha)
            sx, sy = self.world_to_screen(istate['x'], istate['y'])
            r = istate['radius'] * cam.scale

            # Frustum culling (inclusive of radius)
            if sx + r < 0 or sx - r > sw or sy + r < 0 or sy - r > sh:
                continue
            visible.append((circle, sx, sy, r))

        # Occlusion testing is computationally expensive; only trigger
        # if enough bodies are visible for the cost to be worthwhile.
        if len(visible) > 50:
            visible = self._occlusion_cull(visible)

        return [v[0] for v in visible]

    def _occlusion_cull(self, visible):
        from collections import defaultdict

        visible.sort(key=lambda v: v[3], reverse=True)  # largest radius first
        max_r = visible[0][3] if visible else 1.0
        cell_size = max(2 * max_r, 1.0)

        grid = defaultdict(list)
        kept = []

        for circle, sx, sy, r in visible:
            cell = (int(sx // cell_size), int(sy // cell_size))
            occluded = False
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for osx, osy, orad in grid.get((cell[0] + dx, cell[1] + dy), ()):
                        if ((sx - osx) ** 2 + (sy - osy) ** 2) ** 0.5 + r <= orad:
                            occluded = True
                            break
                    if occluded:
                        break
                if occluded:
                    break
            if not occluded:
                kept.append((circle, sx, sy, r))
                grid[cell].append((sx, sy, r))

        return kept"""

    def pause(self):
        """
        Pause the simulation.
        
        Stops physics updates while keeping the display active.
        Records the pause start time for accurate time tracking.
        """
        if not self.is_paused:
            self._pause_wall_clock_start = time.time()
        self.is_paused = True

    def unpause(self):
        """
        Resume the simulation.
        
        Updates time tracking for all bodies and the engine to account for
        the time spent in pause state. This ensures age calculations remain accurate.
        """
        if self._pause_wall_clock_start is not None:
            self.simulation_time_in_pause += time.time() - self._pause_wall_clock_start
            self._pause_wall_clock_start = None
        self.is_paused = False

    def net_simulation_time(self) -> float:
        """
        Return simulation time (based on physics steps executed, not real time).
        
        This ensures the simulation clock advances at the same rate as physics.
        """
        return self.simulation_time

    def set_random_seed(self, seed: int) -> None:
        """Reset the project-local random generator for deterministic runs."""
        self.random_seed = int(seed)
        self.random_generator = random.Random(self.random_seed)

    def brut_age(self) -> float:
        """
        Return total elapsed time since simulation start.
        
        Includes time spent in pause state.
        
        Returns:
            Total elapsed time in seconds
        """
        age = time.time() - self.beginning_time
        return age

    def select_circle(self, number: int) -> None:
        """
        Select a body by its unique number.
        
        Searches for a body with the given number and selects it.
        If not found, displays an error message.
        
        Args:
            number: The unique identifier of the body to select
        """
        selected = next(
            (circle for circle in state.circles if circle.number == number),
            None,
        )
        if selected is not None:
            for circle in state.circles:
                circle.is_selected = circle is selected
            self.circle_selected = True
            self.enter_body_frame(selected)
            return None
        # Display error message if body not found
        TempText(f"Body n°{number} does not exist", 3)

    def print_global_info(self, y):
        """
        Display global simulation information on screen.
        
        Shows statistics about the simulation including:
        - Body count and total mass
        - Heaviest and oldest bodies
        - Simulation age and time factor
        - Current settings (gravity, vectors, random mode)
        - Performance metrics (FPS)
        
        Args:
            y: Y-coordinate for the top of the info panel
        """
        def write_info(text, dest, color, line=0):
            return Utils.write_screen(
                text, dest, color, line, avoid_overlaps=False
            )

        body_count_text = f"Number of bodies : {len(state.circles)}"
        total_mass_text = (
            f"Total mass : {Utils.mass_sum():.2e} kg "
            f"({Utils.mass_sum() / 5.972e24:.2e} EM)"
        )
        # Display heaviest body information
        heaviest_tuple = Utils.heaviest()
        if heaviest_tuple is not None:
            heaviest_text = (
                f"Heaviest body : n°{heaviest_tuple[0]} "
                f"→ {heaviest_tuple[1]:.2e} kg"
            )
        else:
            heaviest_text = "Heaviest body : None"

        oldest_tuple = Utils.oldest()
        if oldest_tuple is not None:
            oldest_age_years = oldest_tuple[1] / 31_557_600
            year_label = "Earth year" if oldest_age_years < 2 else "Earth years"
            oldest_text = (
                f"Oldest body : n°{oldest_tuple[0]} → "
                f"{int(oldest_age_years * 1000) / 1000} {year_label}"
            )
        else:
            oldest_text = "Oldest body : None"

        left_info_rows = [
            (body_count_text, 0),
            (total_mass_text, 1),
            (heaviest_text, 2),
            (oldest_text, 3),
        ]
        left_info_offset = Utils.find_text_block_offset(
            left_info_rows, 20, y
        )

        # Show delete instruction when a body is selected
        if self.circle_selected and len(state.circles) > 0:
            write_info(f"Delete : Delete key", (
                int((self.screen.get_width() / 2) - (self.font.size("Delete : Delete key")[0] / 2)),
                y), Display.BLUE, 0)

        text = "Hold H or I to display the help box"
        write_info(text, (self.screen.get_width() - 20 - (self.font.size(text)[0]), y), (150, 0, 0), 0)

        text = "Press C to show the config menu"
        write_info(text, (self.screen.get_width() - 20 - (self.font.size(text)[0]), y), (150, 0, 0), 1)

        text = f"1 s = {format_sim_duration(self.time_acceleration)}"
        write_info(text, (self.screen.get_width() - 20 - (self.font.size(text)[0]),
                          self.screen.get_height() - 20 - 2 * self.txt_size - self.txt_gap), Display.BLUE, 0)

        # Display camera zoom (bottom right)
        text = f"Camera zoom : ×{self.camera.scale:.2e}"
        write_info(text, (self.screen.get_width() - 20 - (self.font.size(text)[0]),
                          self.screen.get_height() - 20 - 3 * self.txt_size - 2 * self.txt_gap), Display.BLUE, 0)

        # Display pause status (bottom right)
        if self.is_paused:
            text = f"Pause : Enabled"
        else:
            text = f"Pause : Disabled"
        write_info(text, (self.screen.get_width() - 20 - (self.font.size(text)[0]),
                          self.screen.get_height() - 20 - self.txt_size), Display.BLUE, 0)

        # Display body count (top left)
        write_info(
            body_count_text, (20, y + left_info_offset), Display.BLUE, 0
        )

        # Display total mass (top left)
        write_info(
            total_mass_text, (20, y + left_info_offset), Display.BLUE, 1
        )
        write_info(
            heaviest_text, (20, y + left_info_offset), Display.BLUE, 2
        )
        write_info(
            oldest_text, (20, y + left_info_offset), Display.BLUE, 3
        )

        # Display simulation age (bottom left)
        sim_age_years = self.net_simulation_time() / 31_557_600
        if sim_age_years < 2:
            text = f"Simulation age : {int(sim_age_years * 1000) / 1000} Earth year"
            write_info(text, (20, self.screen.get_height() - 20 - state.engine.txt_size), Display.BLUE, 0)
        else:
            text = f"Simulation age : {int(sim_age_years * 1000) / 1000} Earth years"
            write_info(text, (20, self.screen.get_height() - 20 - state.engine.txt_size), Display.BLUE, 0)

        # Display FPS (bottom center)
        text = f"FPS : {round(self.displayed_FPS)}"
        write_info(text, (int((self.screen.get_width() / 2) - (self.font.size(text)[0] / 2)),
                          int(self.screen.get_height() - 20 - state.engine.txt_size)), Display.BLUE, 0)

    def show_help_overlay(self):
        """
        Display help overlay with all keyboard and mouse controls.
        
        Shows a semi-transparent overlay with comprehensive control information.
        Can be toggled on/off with H or I key.
        
        Uses Utils.write_screen() for consistent text rendering with smaller font size.
        """
        # Create semi-transparent overlay
        self.screen.fill((20, 20, 20, 200))
        
        # ===== SAVE CURRENT FONT AND CREATE SMALLER FONT =====
        original_font = self.font
        original_txt_size = self.txt_size
        original_txt_gap = self.txt_gap
        
        self.txt_size = int(16 * self.scale_coefficient)  # Smaller text for help overlay
        self.txt_gap = int(self.scale_coefficient / 4)  # Compact help overlay spacing
        self.font = pygame.font.Font(self.used_font, self.txt_size)
        
        # Key position calculations for displaying the help panel:
        center_x = self.screen.get_width() // 2      # Horizontal center of the screen (for centering the panel)
        left_margin = center_x - 350                 # Left margin of the help panel (visual panel width)
        key_col_x = center_x - 330                   # Column position for shortcuts/keys
        sep_col_x = center_x - 50                    # Separator column position (visual, vertical line)
        desc_col_x = center_x - 0                    # Description column position for shortcuts
        start_y = 80                                 # Initial vertical position (panel title at the top)
        
        # ===== TITLE =====
        title = "GRAVITY ENGINE - CONTROLS GUIDE"
        title_font = pygame.font.Font(self.used_font, 32)
        title_width = title_font.size(tr(title))[0]
        Utils.write_screen(
            title,
            (center_x - title_width // 2, start_y - title_font.get_linesize() // 2),
            Display.DUCKY_GREEN,
            font=title_font,
        )
        
        # Draw separator line
        pygame.draw.rect(self.screen, Display.BLUE, 
                        (center_x - 300, start_y + 35, 600, 3))
        
        # ===== CONTROLS SECTIONS =====
        sections = [
            {
                "title": "MOUSE CONTROLS",
                "controls": [
                    ("Left Click", "Select body / Create body (on empty space)"),
                    ("Left Hold / Drag", "Size a new body and aim its initial velocity"),
                    ("Right Click + Drag", "Pan camera view"),
                    ("Mouse Wheel ↑", "Zoom in (centered on cursor)"),
                    ("Mouse Wheel ↓", "Zoom out (centered on cursor)"),
                ]
            },
            {
                "title": "KEYBOARD CONTROLS",
                "controls": [
                    ("T", "Reset camera to default position and zoom"),
                    ("A", "Zoom in (screen-centered)"),
                    ("E", "Zoom out (screen-centered)"),
                    ("↑ ← ↓ →", "Pan camera with arrow keys"),
                    ("", ""),
                    ("Space", "Pause / Unpause simulation"),
                    ("F", "Toggle focus on a selected body"),
                    ("V", "Toggle vectors display (red: velocity vectors, blue: force vectors)"),
                    ("B", "Toggle gravitational lensing grid (infinite background)"),
                    ("R", "Toggle random velocity mode (mass-proportional)"),
                    ("G", "Toggle reversed gravity (repulsion)"),
                    ("P", f"Generate random environment ({self.random_environment_number} bodies, zoom-adaptive)"),
                    ("S", "Take a screenshot"), ("", f"Saved in {self.screenshots_folder_path}"),
                    ("X", "Export body state to timestamped CSV"),
                    ("M", "Toggle distance and angle measurement"),
                    ("F1", "Advance or dismiss the first-run tutorial"),
                    ("F2", "Toggle energy diagnostics graph"),
                    ("F3", "Toggle gravitational-field heatmap"),
                    ("F4 / F5", "Toggle trajectory prediction / Kepler ellipse"),
                    ("Ctrl+Z / Ctrl+Y", "Undo / redo a saved simulation state"),
                    (", / .", "Rewind / advance one step while paused"),
                    ("Home", "Reset to the oldest retained simulation state"),
                    ("Delete/Backspace", "Delete selected body"),
                    ("H / I", "Toggle this help overlay"),
                    ("C", "Toggle the config panel"),
                    ("Escape/Alt+F4", "Exit program"),
                ]
            },
        ]
        
        # Starting Y position and line counter
        base_y = start_y + 60
        current_line = 0
        line_spacing = self.font.get_linesize() + max(
            1, round(self.scale_coefficient)
        )
        
        # Render each section
        for section in sections:
            # Section title
            Utils.write_screen(
                section["title"],
                (left_margin, base_y + current_line * line_spacing),
                Display.BLUE,
            )
            current_line += 1
            
            # Section controls
            for key, description in section["controls"]:
                y_pos = base_y + current_line * line_spacing
                current_line += 1
                if (key, description) == ("", ""):
                    continue
                
                # Key (green, left column)
                Utils.write_screen(key, (key_col_x, y_pos), Display.DUCKY_GREEN)
                
                # Separator arrow (grey)
                Utils.write_screen("→", (sep_col_x, y_pos), Display.DARK_GREY)
                
                # Description (white, right column)
                Utils.write_screen(description, (desc_col_x, y_pos), Display.WHITE)
            
            # Spacing between sections
            current_line += 1
        
        # ===== FOOTER =====
        footer_y = self.screen.get_height() - 100
        footer_font = pygame.font.Font(
            self.used_font, int(20 * self.scale_coefficient)
        )
        footer_line_spacing = footer_font.get_linesize() + max(
            1, round(self.scale_coefficient)
        )
        
        # Version and author (centered, grey)
        footer_text = f"Gravity Engine v{self.project_version} by {self.author_first_name} {self.author_last_name}"
        footer_x = center_x - footer_font.size(footer_text)[0] // 2
        Utils.write_screen(
            footer_text, (footer_x, footer_y), Display.DARK_GREY,
            font=footer_font,
        )
        
        # Close instruction (centered, blue)
        close_text = "Release H or I to close"
        close_x = center_x - footer_font.size(close_text)[0] // 2
        Utils.write_screen(
            close_text,
            (close_x, footer_y + footer_line_spacing),
            Display.BLUE,
            font=footer_font,
        )
        
        # ===== RESTORE ORIGINAL FONT SETTINGS =====
        self.font = original_font
        self.txt_size = original_txt_size
        self.txt_gap = original_txt_gap

    def get_frequency(self) -> float:
        """
        Calculate and return current frame frequency (FPS).
        
        Frequency is the inverse of latency (time between frames).
        
        Returns:
            Current frame frequency in Hz (frames per second)
        """
        frequency = 1 / self.get_latency()
        self.save_time_1 = time.time()
        return frequency

    def get_latency(self) -> float:
        """
        Calculate and return latency since last frame.
        
        Measures the time elapsed since the last call to this method.
        Updates internal timestamp for next calculation.
        
        Returns:
            Latency in seconds (time between frames)
        """
        latency = time.time() - self.save_time_2
        self.save_time_2 = time.time()
        return latency

    def handle_music(self, loop: int = 0, start: float = 0, fade_ms: int = 0):
        """
        Handle background music playback.
        
        Automatically loads and plays music files when music is enabled and
        no music is currently playing. Queues multiple tracks for continuous playback.
        
        Args:
            loop: Number of times to loop (-1 for infinite)
            start: Starting position in seconds
            fade_ms: Fade-in duration in milliseconds
        """
        if not pygame.mixer.music.get_busy() and self.music:
            try:
                mus_dir = self.fm.resource_path("assets/musics")
                m1 = os.path.join(mus_dir, "music1.mp3")
                m2 = os.path.join(mus_dir, "music2.mp3")
                m3 = os.path.join(mus_dir, "music3.mp3")
                pygame.mixer.music.load(m1)
                pygame.mixer.music.queue(m2)
                pygame.mixer.music.queue(m3)
                pygame.mixer.music.play(loop, start, fade_ms)
            except (FileNotFoundError, OSError, pygame.error, AttributeError):
                Logger.error(f"Music files not found in {mus_dir}")
    
    # Physics update loop
    def physics_step(self, dt):
        # physics_step: Perform a single physics step using a fixed timestep.
        #
        # This function advances the simulation by one fixed time interval (dt),
        # ensuring deterministic results regardless of the rendering framerate.
        # Operations performed in this step include:
        #   1. Removing any bodies marked for deletion ("suicide").
        #   2. Computing gravitational forces using a Barnes-Hut quadtree
        #      for efficient N-body interactions (O(n log n) on average).
        #   3. Handling body fusions (collisions), using a spatial hash grid
        #      as a broad-phase filter to efficiently detect nearby pairs.
        #   4. Updating the physics state of each remaining body.
        # The method assumes dt is fixed (self.physics_timestep) and that state.circles
        # contains all current celestial bodies. Time acceleration is accounted for
        # in force and collision calculations.
        #
        # Args:
        #     dt: Fixed timestep duration (usually self.physics_timestep)

        dt_sim = dt

        # Remove bodies marked for deletion
        circles_to_remove = [circle for circle in state.circles if circle.suicide]
        for circle in circles_to_remove:
            circle.alive = False
            state.circles.remove(circle)

        # If there are bodies, compute forces and fusions
        if len(state.circles) > 0:
            compute_forces(
                state.circles, self.gravity, self.reversed_gravity,
                n_threshold=self.force_method_n_threshold,
                method_state=self.force_method_state,
                hysteresis=100,
                barnes_hut_theta=self.barnes_hut_theta
            )

            grid = build_collision_grid(state.circles, dt_sim)

            for circle in state.circles:
                for other_circle in grid.candidates_near(circle, dt_sim):
                    if circle is not other_circle:
                        circle.update_fusion(other_circle, dt_sim)

        # Preserve the established semi-implicit Euler path. Alternate
        # integrators remain available in physics/integrators.py for headless use.
        for circle in state.circles:
            circle.physics_update(dt)

        self.simulation_time += dt_sim
        self.diagnostics_counter += 1
        if self.diagnostics_counter >= self.diagnostics_interval:
            self.diagnostics_counter = 0
            self.diagnostics_data = compute_diagnostics(
                state.circles, self.gravity, self.gravitational_softening
            )
            if self.diagnostics_initial_energy is None:
                self.diagnostics_initial_energy = self.diagnostics_data["total"]
            if self.diagnostics_data:
                self.graph_history.append((
                    self.simulation_time,
                    self.diagnostics_data["kinetic"],
                    self.diagnostics_data["potential"],
                    self.diagnostics_data["total"],
                    self.diagnostics_data["angular_momentum"],
                ))
                del self.graph_history[:-600]
                self._update_numerical_reliability()

        self.history_step_count += 1
        if self.history_step_count >= self.history_interval:
            self.history_step_count = 0
            self.simulation_history.capture(state.circles, self.simulation_time)

    def _update_numerical_reliability(self):
            if self.diagnostics_initial_energy is None or len(state.circles) < 2:
                self.numerical_reliability = None
                return
            drift = abs(
                self.diagnostics_data["total"] - self.diagnostics_initial_energy
            ) / max(abs(self.diagnostics_initial_energy), 1e-30)
            minimum_period = float("inf")
            for index, first in enumerate(state.circles):
                for second in state.circles[index + 1:]:
                    mu = self.gravity * (first.mass + second.mass)
                    if mu > 0:
                        period = orbital_elements(first, second, mu)["period"]
                        if isfinite(period) and period > 0:
                            minimum_period = min(minimum_period, period)
            ratio = (
                self.dt_sim / minimum_period
                if isfinite(minimum_period) else float("inf")
            )
            if drift <= 1e-3 and ratio <= 0.01:
                level = "green"
            elif drift <= 5e-2 and ratio <= 0.05:
                level = "orange"
            else:
                level = "red"
            self.numerical_reliability = (level, drift, ratio)

    def capture_history(self, force: bool = False):
        if force:
            self.simulation_history.capture(state.circles, self.simulation_time)

    def establish_history_baseline(self):
        self.simulation_history.clear()
        self.simulation_history.capture(state.circles, self.simulation_time)

    def restore_history(self, direction: int):
        restored_time = self.simulation_history.restore(state.circles, direction)
        if restored_time is not None:
            self.simulation_time = restored_time
            self.diagnostics_initial_energy = None
            self.diagnostics_data = {}
            self.numerical_reliability = None

    def seek_history(self, target_time: float):
        if not self.is_paused or not isfinite(target_time):
            return False
        restored_time = self.simulation_history.seek(state.circles, target_time)
        if restored_time is None:
            return False
        self.simulation_time = restored_time
        self.diagnostics_initial_energy = None
        self.diagnostics_data = {}
        self.numerical_reliability = None
        return True

    def step_once(self):
        if not self.is_paused:
            return
        self.physics_step_with_substeps(self.dt_sim)
        self.simulation_history.capture(state.circles, self.simulation_time)

    def reset_simulation(self):
        initial_time = self.simulation_history.initial_time
        while self.simulation_history.can_rewind:
            initial_time = self.simulation_history.restore(state.circles, -1)
        if initial_time is not None:
            self.simulation_time = initial_time
            self.diagnostics_initial_energy = None
            self.diagnostics_data = {}
            self.numerical_reliability = None

    def clear_simulation(self):
        if self.body_frame_active:
            self.exit_body_frame()
        self.camera.end_pan()
        state.circles.clear()
        self.circle_selected = False
        self.focused_circle_number = None
        self.focus_ox = 0.0
        self.focus_oy = 0.0
        self.temp_circle = None
        self.mouse_down = False
        self.mouse_down_start_time = None
        self.can_create_circle = True
        self.circle_collided = False
        self.collision_detected = False
        self.body_launch_start = None
        self.body_launch_screen = None
        self.body_aiming = False
        self.time_accumulator = 0.0
        self.simulation_time = 0.0
        self.diagnostics_counter = 0
        self.diagnostics_data = {}
        self.diagnostics_initial_energy = None
        self.numerical_reliability = None
        self.graph_history.clear()
        self.history_step_count = 0
        self.prediction_cache.clear()
        self.prediction_last_update = 0.0
        self.measurement_points.clear()
        self.active_scenario = {}
        self.scenario_index = None
        self._field_cache = None
        self.establish_history_baseline()
        Logger.info("Simulation cleared")

    def _load_default_scenario(self):
        from core.scenario_manager import load_preset

        scenario_index = next(
            index
            for index, scenario in enumerate(PEDAGOGICAL_SCENARIOS)
            if scenario["title"] == "Système solaire complet"
        )
        scenario = load_preset(self, scenario_index)
        self.scenario_index = scenario_index
        Logger.info(f"Loaded default scenario: {scenario['title']}")

    def physics_step_with_substeps(self, dt: float) -> None:
        """
        Execute a physics step, optionally subdivided into adaptive substeps.

        - If self.adaptive_substeps is False or max extra is 0,
          a single physics_step(dt) is executed.
        - Otherwise, we estimate how many substeps are needed to
          limit displacement relative to radius.
        """
        if not self.adaptive_substeps or self.adaptive_substeps_max_extra <= 0.0:
            self.physics_step(dt)
            return

        # Estimate the worst displacement / radius ratio
        max_ratio = 0.0
        minimum_pair_dt_ratio = float("inf")
        if len(state.circles) > 0:
            for c in state.circles:
                if c.radius <= 0:
                    continue
                # Speed already computed (m/s) or recomputed if missing
                speed = getattr(c, "speed", sqrt(c.vx ** 2 + c.vy ** 2))
                # Displacement over the simulated step
                disp = speed * dt
                ratio = disp / c.radius if c.radius > 0 else 0.0
                if ratio > max_ratio:
                    max_ratio = ratio
                acceleration = sqrt(c.ax * c.ax + c.ay * c.ay)
                if acceleration > 1e-30:
                    free_fall_dt = sqrt(max(c.radius, 1e-12) / acceleration)
                    minimum_pair_dt_ratio = min(
                        minimum_pair_dt_ratio,
                        free_fall_dt / (dt * self.time_acceleration),
                    )
            for i, c in enumerate(state.circles):
                for other in state.circles[i + 1:]:
                    relative_speed = sqrt(
                        (c.vx - other.vx) ** 2 + (c.vy - other.vy) ** 2
                    )
                    if relative_speed > 1e-30:
                        distance = sqrt((c.x - other.x) ** 2 + (c.y - other.y) ** 2)
                        crossing_dt = distance / relative_speed
                        minimum_pair_dt_ratio = min(
                            minimum_pair_dt_ratio,
                            crossing_dt / (dt * self.time_acceleration),
                        )

        # Threshold: target max displacement ≈ 0.5 radius per substep
        threshold = 0.5
        if max_ratio <= 0.0:
            substeps = 1
        else:
            required = ceil(max_ratio / threshold)
            max_allowed = 1 + int(self.adaptive_substeps_max_extra)
            substeps = max(1, min(required, max_allowed))
        if minimum_pair_dt_ratio != float("inf"):
            eta_required = ceil(
                1.0 / max(
                    minimum_pair_dt_ratio * self.adaptive_timestep_eta,
                    1e-6,
                )
            )
            max_allowed = 1 + int(self.adaptive_substeps_max_extra)
            substeps = max(substeps, min(eta_required, max_allowed))

        sub_dt = dt / substeps
        for _ in range(substeps):
            self.physics_step(sub_dt)
    
    def render(self, alpha):
        """
        Render the current frame with interpolation for smooth display.
        
        Uses interpolation between previous and current physics states
        to ensure smooth rendering even when physics runs at fixed timestep.
        
        Args:
            alpha: Interpolation factor (0 to 1) between physics states
                0 = exactly at previous state
                1 = exactly at current state
        """
        t_render_start = time.perf_counter()
        Utils.begin_text_frame()

        if self.use_interpolation and self._check_visual_collisions(alpha):
            # Visual collision detected!
        
            # STEP 1: Save the current VISUAL positions
            for circle in state.circles:
                # Position where the body is CURRENTLY visually displayed
                visual_x = circle.prev_x + (circle.x - circle.prev_x) * alpha
                visual_y = circle.prev_y + (circle.y - circle.prev_y) * alpha
                
                # Temporarily store
                circle._visual_x = visual_x
                circle._visual_y = visual_y
            
            self.skip_prev_update = True

            # STEP 2: Perform the physics calculation
            if self.time_accumulator > 0:
                leftover_sim = self.time_accumulator * self.time_acceleration
                self.physics_step(leftover_sim)
                self.time_accumulator = 0
            
            self.skip_prev_update = False
            
            # STEP 3: Use the visual positions as new "prev"
            for circle in state.circles:
                if hasattr(circle, '_visual_x'):
                    circle.prev_x = circle._visual_x
                    circle.prev_y = circle._visual_y
                    # Clean up
                    delattr(circle, '_visual_x')
                    delattr(circle, '_visual_y')
        
            # STEP 4: Reset alpha to 0 (start again from the saved visual position)
            alpha = 0

        self._sync_body_frame(alpha)

        if self.field_overlay_enabled:
            draw_field_overlay(self.screen, self, state.circles)

        draw_gravitational_grid(self.screen, self, alpha, state.circles)

        # Render vectors if enabled
        if self.vectors_in_front:
            # Bodies first, then vectors on top
            for circle in state.circles:
                circle.draw_interpolated(self.screen, alpha)
            if self.vectors_printed:
                for circle in state.circles:
                    circle.print_global_speed_vector(False, alpha)
                    if self.force_vectors:
                        circle.print_force_vector(False, alpha)
                    
        else:
            # Vectors first, then bodies on top
            if self.vectors_printed:
                for circle in state.circles:
                    circle.print_global_speed_vector(False ,alpha)
                    if self.force_vectors:
                        circle.print_force_vector(False, alpha)
                    
            for circle in state.circles:
                circle.draw_interpolated(self.screen, alpha)

        # Draw temporary body being created
        if self.temp_circle:
            self.temp_circle.draw_interpolated(self.screen, alpha, interpolate_radius=False)
            launch_start = getattr(self, "body_launch_start", None)
            if launch_start is not None:
                if self.exact_launch_enabled:
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    label = (
                        f"v0=({self.exact_launch_vx:.3e}, "
                        f"{self.exact_launch_vy:.3e}) m/s"
                    )
                else:
                    start_x, start_y = self.world_to_screen(*launch_start)
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    pygame.draw.line(
                        self.screen, Display.GREEN.rgb,
                        (int(start_x), int(start_y)),
                        (mouse_x, mouse_y),
                        max(1, int(2 * self.scale_coefficient)),
                    )
                    world_x, world_y = self.screen_to_world(mouse_x, mouse_y)
                    vx, vy = launch_velocity(
                        world_x - launch_start[0],
                        world_y - launch_start[1],
                        self.time_acceleration,
                        self.launch_velocity_scale,
                    )
                    label = f"{sqrt(vx * vx + vy * vy):.3e} m/s"
                Utils.write_screen(
                    label,
                    (mouse_x + 12, mouse_y - 12),
                    Display.GREEN,
                    0,
                )

        self._draw_measurement()
        if self.prediction_enabled:
            self._draw_prediction()
        if self.analytic_orbit_enabled and not self.teacher_mode:
            self._draw_analytic_orbit()
        if self.graph_visible and not self.teacher_mode:
            self._draw_diagnostics_graph()
        if self.tutorial_enabled and self.tutorial_step < 3 and not self.teacher_mode:
            self._draw_tutorial()
        
        # Display UI information
        if not self.show_help:
            self.print_global_info(self.info_y)
            if not self.teacher_mode:
                for circle in state.circles:
                    if circle.is_selected:
                        circle.print_info(circle.info_y)
        else:
            self.show_help_overlay()

        if self.show_body_names:
            self._draw_body_name_labels(alpha)

        for button in self.buttons:
            button.draw(self.screen)
            
        if self.debug_mode:
            t_render_total = time.perf_counter() - t_render_start
            Logger.info(f"render: {t_render_total*1000:.2f}ms")
            print(f"render: {t_render_total*1000:.2f}ms")

    def _draw_measurement(self):
        if not self.measurement_mode:
            return
        if not self.measurement_points:
            return
        start = self.measurement_points[0]
        cursor = self.screen_to_world(*pygame.mouse.get_pos())
        end = self.measurement_points[1] if len(self.measurement_points) > 1 else cursor
        start_screen = self.world_to_screen(*start)
        end_screen = self.world_to_screen(*end)
        pygame.draw.line(
            self.screen, Display.YELLOW.rgb,
            tuple(map(int, start_screen)), tuple(map(int, end_screen)), 2
        )
        distance = sqrt((end[0] - start[0]) ** 2 + (end[1] - start[1]) ** 2)
        midpoint = (
            int((start_screen[0] + end_screen[0]) / 2),
            int((start_screen[1] + end_screen[1]) / 2),
        )
        Utils.write_screen(f"{distance:.4e} m", midpoint, Display.YELLOW, 0)
        if len(self.measurement_points) >= 2:
            vertex = self.measurement_points[1]
            third = self.measurement_points[2] if len(self.measurement_points) == 3 else cursor
            vertex_screen = self.world_to_screen(*vertex)
            third_screen = self.world_to_screen(*third)
            pygame.draw.line(
                self.screen, Display.YELLOW.rgb,
                tuple(map(int, vertex_screen)), tuple(map(int, third_screen)), 2
            )
            first_vector = (start[0] - vertex[0], start[1] - vertex[1])
            second_vector = (third[0] - vertex[0], third[1] - vertex[1])
            first_length = sqrt(first_vector[0] ** 2 + first_vector[1] ** 2)
            second_length = sqrt(second_vector[0] ** 2 + second_vector[1] ** 2)
            if first_length > 0 and second_length > 0:
                cosine = (
                    first_vector[0] * second_vector[0]
                    + first_vector[1] * second_vector[1]
                ) / (first_length * second_length)
                angle = acos(max(-1.0, min(1.0, cosine))) * 180.0 / pi
                Utils.write_screen(
                    f"{angle:.2f}°",
                    (int(vertex_screen[0] + 8), int(vertex_screen[1] - 8)),
                    Display.YELLOW, 1,
                )

    def _selected_body(self):
        return next((body for body in state.circles if body.is_selected), None)

    def _draw_body_name_labels(self, alpha):
        named_bodies = (
            body for body in state.circles
            if body.name and body.name != f"Body {body.number}"
        )
        prepared_bodies = [
            (body, body.prepare_name_label(self.screen, alpha))
            for body in named_bodies
        ]
        prepared_bodies = [
            (body, prepared)
            for body, prepared in prepared_bodies
            if prepared is not None
        ]
        prepared_bodies.sort(key=lambda item: (-item[0].mass, item[0].number))
        for body, prepared in prepared_bodies:
            body_position = body.get_interpolated_state(alpha)
            body_x, body_y = self.world_to_screen(
                body_position["x"], body_position["y"]
            )
            body_radius = body_position["radius"] * self.camera.scale
            overlaps_smaller_body = False
            avoid_rects = []
            for smaller, smaller_label in prepared_bodies:
                if smaller.mass >= body.mass:
                    continue
                smaller_position = smaller.get_interpolated_state(alpha)
                smaller_x, smaller_y = self.world_to_screen(
                    smaller_position["x"], smaller_position["y"]
                )
                smaller_radius = (
                    smaller_position["radius"] * self.camera.scale
                )
                if math.hypot(body_x - smaller_x, body_y - smaller_y) < (
                    body_radius + smaller_radius
                ):
                    overlaps_smaller_body = True
                    avoid_rects.append(smaller_label[1])
            body.draw_name_label(
                self.screen,
                alpha,
                allow_reposition=overlaps_smaller_body,
                avoid_rects=avoid_rects,
                prepared=prepared,
            )

    def _draw_prediction(self):
        body = self._selected_body()
        if body is None:
            return
        now = time.monotonic()
        if now - self.prediction_last_update >= 0.1:
            sources = [other for other in state.circles if other is not body]
            self.prediction_cache = predict_test_body(
                (body.x, body.y), (body.vx, body.vy), sources,
                self.gravity, self.dt_sim, 100, self.gravitational_softening,
            )
            self.prediction_last_update = now
        points = [
            tuple(map(int, self.world_to_screen(x, y)))
            for x, y in self.prediction_cache
        ]
        if len(points) > 1:
            pygame.draw.lines(self.screen, Display.GREEN.rgb, False, points, 1)

    def _draw_analytic_orbit(self):
        body = self._selected_body()
        if body is None:
            return
        reference = self._select_orbital_reference(body)
        if reference is None:
            return
        points, _ = kepler_ellipse(
            body, reference, self.G * (body.mass + reference.mass)
        )
        if len(points) > 2:
            previous = points[-1]
            for current in points:
                segment = _clip_segment_to_screen(
                    self.world_to_screen(*previous),
                    self.world_to_screen(*current),
                    self.screen.get_width(),
                    self.screen.get_height(),
                )
                if segment is not None:
                    pygame.draw.line(
                        self.screen, Display.GREEN.rgb,
                        segment[0], segment[1], 1,
                    )
                previous = current
            reference_name = getattr(reference, "name", None) or (
                f"Body {getattr(reference, 'number', '?')}"
            )
            Utils.write_screen(
                f"{tr('Osculating orbit around')} {tr(reference_name)}",
                (20, self.info_y + self.txt_size),
                Display.GREEN,
                0,
            )

    def _select_orbital_reference(self, body):
        """Prefer a bound local parent when the orbit fits inside its Hill sphere."""
        candidates = sorted(
            (other for other in state.circles if other is not body),
            key=lambda other: other.mass,
            reverse=True,
        )
        if not candidates:
            return None

        fallback = candidates[0]
        local_references = []
        body_mass = float(body.mass)
        for candidate in candidates:
            candidate_mass = float(candidate.mass)
            if candidate_mass <= body_mass or candidate_mass <= 0.0:
                continue
            host = next(
                (
                    other for other in candidates
                    if other is not candidate and other.mass > candidate_mass
                ),
                None,
            )
            if host is None or host.mass <= 0.0:
                continue

            host_orbit = orbital_elements(
                candidate,
                host,
                self.G * (candidate_mass + host.mass),
            )
            semimajor_axis = host_orbit["semi_major_axis"]
            if (
                host_orbit["class"] != "elliptic"
                or not math.isfinite(semimajor_axis)
                or semimajor_axis <= 0.0
            ):
                continue

            hill_radius = semimajor_axis * (
                candidate_mass / (3.0 * host.mass)
            ) ** (1.0 / 3.0)
            relative_orbit = orbital_elements(
                body,
                candidate,
                self.G * (float(body.mass) + candidate_mass),
            )
            apoapsis = relative_orbit["apoapsis"]
            if (
                relative_orbit["class"] == "elliptic"
                and math.isfinite(apoapsis)
                and apoapsis < hill_radius
            ):
                local_references.append((hill_radius, candidate))

        if local_references:
            return min(local_references, key=lambda item: item[0])[1]
        return fallback

    def _diagnostics_graph_rect(self):
        width, height = 460, 190
        screen_height = self.screen.get_height()
        hud_top = (
            screen_height - 20 - 3 * self.txt_size - 2 * self.txt_gap
        )
        bottom_margin = int(12 * self.scale_coefficient)
        return pygame.Rect(
            self.screen.get_width() - width - 20,
            hud_top - bottom_margin - height,
            width,
            height,
        )

    def _draw_diagnostics_graph(self):
        width, height = 460, 190
        visible_point_count = 20
        rect = self._diagnostics_graph_rect()
        panel = pygame.Surface(rect.size, pygame.SRCALPHA)
        panel.fill((18, 20, 28, 220))
        pygame.draw.rect(panel, Display.BLUE.rgb, panel.get_rect(), 1)
        if len(self.graph_history) > 1:
            visible_history = self.graph_history[-visible_point_count:]
            fields = (
                (1, Display.RED),
                (2, Display.BLUE),
                (3, Display.GREEN),
            )
            for column, color in fields:
                values = [row[column] for row in visible_history]
                low, high = min(values), max(values)
                span = max(high - low, abs(high) * 1e-12, 1e-30)
                points = [
                    (
                        int(index * (width - 30) / (visible_point_count - 1)) + 15,
                        int(height - 25 - (value - low) / span * (height - 55)),
                    )
                    for index, value in enumerate(values)
                ]
                if len(points) > 1:
                    pygame.draw.lines(panel, color.rgb, False, points, 2)
        legend_text = tr("Energy: K red / U blue / E green")
        legend_font = self.font
        legend = legend_font.render(legend_text, True, Display.WHITE.rgb)
        margin = max(1, int(10 * self.scale_coefficient))
        max_legend_width = self.screen.get_width() - 2 * margin
        font_size = self.txt_size
        while legend.get_width() > max_legend_width and font_size > 1:
            font_size -= 1
            legend_font = pygame.font.Font(self.used_font, font_size)
            legend = legend_font.render(
                legend_text, True, Display.WHITE.rgb
            )
        self.screen.blit(panel, rect.topleft)
        legend_y = (
            rect.y - legend.get_height() - int(4 * self.scale_coefficient)
        )
        legend_x = min(
            rect.x + margin,
            self.screen.get_width() - margin - legend.get_width(),
        )
        self.screen.blit(legend, (max(margin, legend_x), legend_y))

    def _draw_tutorial(self):
        messages = (
            "Tutorial 1/3: click empty space to create a body.",
            "Tutorial 2/3: drag from the body to set its initial velocity.",
            "Tutorial 3/3: select a body to inspect its orbit and energy.",
        )
        message = messages[min(self.tutorial_step, 2)] + "  F1: next"
        text_width = self.font.size(tr(message))[0]
        rect = Utils.write_screen(
            message,
            ((self.screen.get_width() - text_width) // 2, 12),
            Display.WHITE,
        )
        if rect is not None:
            pygame.draw.rect(self.screen, (30, 45, 70), rect.inflate(20, 12), 2)

    def advance_tutorial(self):
        self.tutorial_step += 1
        if self.tutorial_step >= 3:
            self.tutorial_enabled = False

    def advance_tutorial_to(self, step: int):
        if self.tutorial_enabled:
            self.tutorial_step = max(self.tutorial_step, step)
            if self.tutorial_step >= 3:
                self.tutorial_enabled = False

    def _toggle_measurement(self):
        self.measurement_mode = not self.measurement_mode
        self.measurement_points.clear()

    def _check_visual_collisions(self, alpha):
        """Check if any bodies collide at interpolated positions."""
        for i, circle in enumerate(state.circles):
            if circle.suicide:
                continue
            
            # Position interpolée
            x1 = circle.prev_x + (circle.x - circle.prev_x) * alpha
            y1 = circle.prev_y + (circle.y - circle.prev_y) * alpha
            
            for other in state.circles[i+1:]:
                if other.suicide:
                    continue
                
                # Position interpolée de l'autre
                x2 = other.prev_x + (other.x - other.prev_x) * alpha
                y2 = other.prev_y + (other.y - other.prev_y) * alpha
                
                # Distance
                dx = x2 - x1
                dy = y2 - y1
                dist = sqrt(dx*dx + dy*dy)
                
                # Collision ?
                if dist <= circle.radius + other.radius:
                    return True
        
        return False

    def show_splash_screen(self):
        """Show the animated three-second GravityEngine splash screen."""
        if not self.splash_screen_enabled:
            return

        Logger.info("Showing splash screen")
        clock = pygame.time.Clock()
        screen_width, screen_height = self.screen.get_size()
        scale = max(0.55, min(1.25, screen_height / 900))
        background = pygame.Surface((screen_width, screen_height))

        top_color = (5, 12, 24)
        bottom_color = (9, 25, 42)
        for y in range(screen_height):
            ratio = y / max(screen_height - 1, 1)
            color = tuple(
                round(start + (end - start) * ratio)
                for start, end in zip(top_color, bottom_color)
            )
            pygame.draw.line(background, color, (0, y), (screen_width, y))

        grid_color = (13, 35, 54)
        grid_spacing = max(48, int(72 * scale))
        for x in range(0, screen_width, grid_spacing):
            pygame.draw.line(background, grid_color, (x, 0), (x, screen_height), 1)
        for y in range(0, screen_height, grid_spacing):
            pygame.draw.line(background, grid_color, (0, y), (screen_width, y), 1)

        system_x = int(screen_width * 0.76)
        system_y = int(screen_height * 0.51)
        max_orbit_radius = min(screen_width * 0.25, screen_height * 0.35)
        glow = pygame.Surface((screen_width, screen_height), pygame.SRCALPHA)
        glow_radius = int(max_orbit_radius * 0.72)
        for index in range(12, 0, -1):
            radius = glow_radius * index // 12
            pygame.draw.circle(
                glow, (24, 126, 190, 2 + (12 - index)),
                (system_x, system_y), radius,
            )
        background.blit(glow, (0, 0))

        generator = random.Random(2026)
        star_count = min(180, max(40, screen_width * screen_height // 16_000))
        stars = [
            (
                generator.randrange(screen_width),
                generator.randrange(screen_height),
                generator.choice((1, 1, 1, 2)),
                generator.random() * 2 * pi,
                generator.uniform(0.6, 1.8),
            )
            for _ in range(star_count)
        ]

        kicker_font = pygame.font.Font(
            self.splash_screen_font, max(12, int(16 * scale))
        )
        title_font = pygame.font.Font(
            self.splash_screen_font, max(36, int(76 * scale))
        )
        body_font = pygame.font.Font(
            self.splash_screen_font, max(14, int(20 * scale))
        )
        footer_font = pygame.font.Font(
            self.splash_screen_font, max(11, int(14 * scale))
        )
        kicker_surface = kicker_font.render(
            tr("N-BODY GRAVITY SIMULATOR"), True, (89, 205, 235)
        )
        title_gravity = title_font.render("Gravity", True, (236, 245, 250))
        title_engine = title_font.render("Engine", True, (86, 199, 236))
        tagline_surface = body_font.render(
            tr(self.project_description), True, (164, 187, 203)
        )
        author_surface = footer_font.render(
            f"(c) 2026  {self.author_first_name} {self.author_last_name}",
            True, (111, 139, 158),
        )
        version_surface = footer_font.render(
            f"VERSION {self.project_version}", True, (148, 181, 198)
        )

        margin_x = int(screen_width * 0.085)
        title_y = int(screen_height * 0.32)
        title_gap = max(2, int(4 * scale))
        orbit_color = (30, 75, 99)
        planets = (
            (0.25, 1.0, 3.0, (106, 207, 238), False),
            (0.43, -0.62, 4.0, (237, 177, 108), False),
            (0.64, 0.38, 6.0, (113, 158, 204), False),
            (0.84, -0.24, 8.0, (222, 177, 114), True),
        )
        fade_surface = pygame.Surface((screen_width, screen_height))
        start_time = time.perf_counter()
        running = True
        while running:
            elapsed = time.perf_counter() - start_time
            if elapsed >= self.splash_screen_duration:
                break

            self.screen.blit(background, (0, 0))
            for x, y, radius, phase, twinkle_speed in stars:
                brightness = 0.55 + 0.45 * sin(
                    elapsed * twinkle_speed + phase
                )
                shade = int(105 + 130 * brightness)
                pygame.draw.circle(
                    self.screen, (shade - 15, shade, min(255, shade + 12)),
                    (x, y), radius,
                )

            for orbit_fraction in (0.28, 0.48, 0.69, 0.9):
                orbit_radius = max(8, int(max_orbit_radius * orbit_fraction))
                orbit_rect = pygame.Rect(
                    system_x - orbit_radius,
                    system_y - int(orbit_radius * 0.58),
                    orbit_radius * 2,
                    int(orbit_radius * 1.16),
                )
                pygame.draw.ellipse(self.screen, orbit_color, orbit_rect, 1)

            pygame.draw.circle(
                self.screen, (16, 75, 109), (system_x, system_y),
                max(16, int(36 * scale)),
            )
            pygame.draw.circle(
                self.screen, (68, 190, 226), (system_x, system_y),
                max(9, int(19 * scale)),
            )
            pygame.draw.circle(
                self.screen, (225, 249, 255), (system_x, system_y),
                max(4, int(8 * scale)),
            )

            for fraction, angular_speed, planet_size, color, has_ring in planets:
                orbit_radius = max_orbit_radius * fraction
                angle = elapsed * angular_speed + fraction * 2.4
                planet_x = int(system_x + orbit_radius * cos(angle))
                planet_y = int(system_y + orbit_radius * 0.58 * sin(angle))
                size = max(3, int(planet_size * scale))
                if has_ring:
                    ring_rect = pygame.Rect(
                        planet_x - size * 2, planet_y - size // 2,
                        size * 4, size,
                    )
                    pygame.draw.ellipse(
                        self.screen, (179, 146, 104), ring_rect, 1
                    )
                pygame.draw.circle(self.screen, color, (planet_x, planet_y), size)
                pygame.draw.circle(
                    self.screen, (235, 244, 249),
                    (planet_x - max(1, size // 3),
                     planet_y - max(1, size // 3)),
                    max(1, size // 4),
                )

            kicker_rect = kicker_surface.get_rect(
                topleft=(margin_x, title_y - kicker_surface.get_height() - 18)
            )
            self.screen.blit(kicker_surface, kicker_rect)
            gravity_rect = title_gravity.get_rect(topleft=(margin_x, title_y))
            self.screen.blit(title_gravity, gravity_rect)
            engine_rect = title_engine.get_rect(
                topleft=(margin_x, gravity_rect.bottom - title_gap)
            )
            self.screen.blit(title_engine, engine_rect)

            accent_y = engine_rect.bottom + int(22 * scale)
            pygame.draw.line(
                self.screen, (70, 195, 230),
                (margin_x, accent_y), (margin_x + int(54 * scale), accent_y),
                max(2, int(3 * scale)),
            )
            tagline_rect = tagline_surface.get_rect(
                topleft=(margin_x, accent_y + int(22 * scale))
            )
            self.screen.blit(tagline_surface, tagline_rect)

            footer_y = screen_height - int(44 * scale)
            self.screen.blit(author_surface, (margin_x, footer_y))
            version_rect = version_surface.get_rect(
                bottomright=(
                    screen_width - margin_x,
                    footer_y + author_surface.get_height(),
                )
            )
            self.screen.blit(version_surface, version_rect)

            progress_width = int(screen_width * 0.18)
            progress_x = (screen_width - progress_width) // 2
            progress_y = screen_height - max(8, int(14 * scale))
            pygame.draw.line(
                self.screen, (24, 53, 70),
                (progress_x, progress_y),
                (progress_x + progress_width, progress_y), 2,
            )
            progress = min(
                1.0, elapsed / max(self.splash_screen_duration, 1e-6)
            )
            pygame.draw.line(
                self.screen, (70, 195, 230),
                (progress_x, progress_y),
                (progress_x + int(progress_width * progress), progress_y), 2,
            )

            fade_alpha = 0
            if elapsed < 0.35:
                fade_alpha = int(255 * (1 - elapsed / 0.35))
            elif elapsed > self.splash_screen_duration - 0.35:
                fade_alpha = int(
                    255 * (
                        elapsed - (self.splash_screen_duration - 0.35)
                    ) / 0.35
                )
            if fade_alpha > 0:
                fade_surface.fill((0, 0, 0))
                fade_surface.set_alpha(min(255, fade_alpha))
                self.screen.blit(fade_surface, (0, 0))

            pygame.display.flip()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    ActionManager.quit_engine()
                if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                    running = False
                    break
            clock.tick(self.FPS_TARGET)

        self.screen.fill((5, 12, 24))
        pygame.display.flip()

    def run(self):
        """
        Launch the main simulation loop.
        
        This is the core game loop that handles:
        - Event processing (keyboard, mouse, window events)
        - Physics simulation (gravitational forces, collisions, fusion)
        - Rendering (bodies, vectors, UI)
        - State management (pause, selection, body creation)
        
        The loop runs at the target FPS and continues until the window is closed.
        """
        # ==================== MINIMUM DEBUG ====================
        Debugger.default_debug()

        # Show splash screen at startup
        self.show_splash_screen()
        
        # Initialize music volume
        pygame.mixer.music.set_volume(self.music_volume)

        # Load the default classroom scenario.
        self._load_default_scenario()

        # Initialize mouse interaction state
        self.temp_circle = None
        self.mouse_down = False
        self.mouse_down_start_time = None

        # Create clock for FPS control
        clock = pygame.time.Clock()

        # Initialize selection state
        self.circle_selected = False

        # Map keyboard keys to actions
        self.KEY_MAP = {
            pygame.K_SPACE: ActionManager.toggle_pause,
            pygame.K_v: ActionManager.toggle_vectors_printed,
            pygame.K_b: ActionManager.toggle_gravitational_grid,
            pygame.K_r: ActionManager.toggle_random_mode,
            pygame.K_g: ActionManager.toggle_reversed_gravity,
            pygame.K_p: ActionManager.generate_environment,
            pygame.K_DELETE: ActionManager.delete_selected_circle,
            pygame.K_BACKSPACE: ActionManager.delete_selected_circle,
            pygame.K_ESCAPE: ActionManager.quit_engine,
            # ===== CAMERA =====
            pygame.K_a: ActionManager.zoom_in,      # A to zoom in
            pygame.K_e: ActionManager.zoom_out,    # E to zoom out
            pygame.K_t: ActionManager.reset_camera,    # T to reset
            pygame.K_f: ActionManager.toggle_focus_selected,    # F to focus/unfocus a circle
            # ===== CONFIGURATION PANEL =====
            pygame.K_c: lambda: ActionManager.open_config_panel(),
            # Arrows to move
            pygame.K_LEFT: lambda: ActionManager.pan_camera(self.camera_speed, 0),
            pygame.K_RIGHT: lambda: ActionManager.pan_camera(-self.camera_speed, 0),
            pygame.K_UP: lambda: ActionManager.pan_camera(0, self.camera_speed),
            pygame.K_DOWN: lambda: ActionManager.pan_camera(0, -self.camera_speed),
            # Take screenshots
            pygame.K_s: ActionManager.save_screenshot,
            pygame.K_x: ActionManager.export_csv,
            pygame.K_m: self._toggle_measurement,
            pygame.K_F1: self.advance_tutorial,
            pygame.K_F2: lambda: setattr(self, "graph_visible", not self.graph_visible),
            pygame.K_F3: lambda: setattr(self, "field_overlay_enabled", not self.field_overlay_enabled),
            pygame.K_F4: lambda: setattr(self, "prediction_enabled", not self.prediction_enabled),
            pygame.K_F5: lambda: setattr(self, "analytic_orbit_enabled", not self.analytic_orbit_enabled),
            pygame.K_COMMA: lambda: self.restore_history(-1),
            pygame.K_PERIOD: self.step_once,
            pygame.K_HOME: self.reset_simulation,
        }
        
        # Map mouse events to actions
        self.MOUSEBUTTON_MAP = {
            pygame.MOUSEBUTTONDOWN: ActionManager.handle_mouse_button_down,
            pygame.MOUSEBUTTONUP: ActionManager.handle_mouse_button_up,
        }

        self.beginning_time = time.time()

        running = True

        # Initialize time tracking
        self.previous_time = time.time()
        self.time_accumulator = 0.0

        Logger.info("Main loop initialized")

        # ======== MAIN LOOP ========
        while running:
            # ===== TIMING =====
            current_time = time.time()
            frame_time = current_time - self.previous_time
            self.previous_time = current_time
            
            # Update performance metrics (for display)
            self.frequency = 1.0 / frame_time if frame_time > 0 else self.FPS_TARGET
            self.latency = frame_time
            
            self._fps_display_accumulator += frame_time
            if self._fps_display_accumulator >= 0.2:
                self._fps_display_accumulator = 0.0
                if self.frequency < self.FPS_TARGET + 20:
                    self.displayed_FPS = self.frequency
                else:
                    self.displayed_FPS = float(self.FPS_TARGET)
            
            # Add to accumulator (only if not paused)
            if not self.is_paused:
                self.time_accumulator += frame_time
            
            # Limit accumulator to prevent spiral of death
            if self.time_accumulator > self.max_accumulation:
                self.time_accumulator = self.max_accumulation

            # ===== UPDATE KEYS MAP =====
            if state.engine.config_panel is None or not state.engine.config_panel.visible:
                self.KEY_MAP[pygame.K_ESCAPE] = ActionManager.quit_engine
            else:
                self.KEY_MAP[pygame.K_ESCAPE] = state.engine.config_panel.toggle
            
            # ===== EVENT HANDLING =====
            events_list = []
            panel = self.config_panel
            for event in pygame.event.get():
                self.handle_input(event)
                events_list.append(event)
                if event.type == pygame.QUIT:
                    ActionManager.quit_engine()
                elif event.type in self.MOUSEBUTTON_MAP:
                    if (
                        panel is not None
                        and panel.captures_mouse_position(event.pos)
                    ):
                        continue
                    action = self.MOUSEBUTTON_MAP.get(event.type)
                    if action:
                        action(event)
                elif event.type == pygame.KEYDOWN:
                    if not self._text_input_active():
                        if event.mod & pygame.KMOD_CTRL and event.key == pygame.K_z:
                            self.restore_history(-1)
                            continue
                        if event.mod & pygame.KMOD_CTRL and event.key == pygame.K_y:
                            self.restore_history(1)
                            continue
                        action = self.KEY_MAP.get(event.key)
                        if action:
                            action()

            # ===== UPDATE CONFIG PANEL =====
            if hasattr(self, 'config_panel') and self.config_panel:
                self.config_panel.update(events_list)

            # ===== CHECK HELP KEYS (HOLD TO DISPLAY) =====
            keys = pygame.key.get_pressed()
            self.show_help = (
                not self._text_input_active()
                and (keys[pygame.K_h] or keys[pygame.K_i])
            )

            # ===== PAN CAMERA =====
            if state.engine.camera.is_panning:
                mx, my = pygame.mouse.get_pos()
                state.engine.camera.update_pan(mx, my)
            
            # ===== SELECTION MANAGEMENT =====
            # Ensure only one body is selected at a time
            if len(state.circles) == 0:
                self.circle_selected = False
            for circle in state.circles:
                if circle.is_selected:
                    self.circle_selected = True
                    for other in state.circles:
                        if circle != other:
                            other.is_selected = False
                    break
                else:
                    self.circle_selected = False

            # ===== HUD BUTTONS =====
            self.focus_button.text = "Unfocus" if self.focused_circle_number is not None else "Focus"
            for button in self.buttons:
                button.update(events_list)
            
            # ===== MOUSE HOLD BEHAVIOR (body creation) =====
            if self.mouse_down and self.temp_circle:
                mouse_x, mouse_y = pygame.mouse.get_pos()
                press = getattr(self, "body_launch_screen", None)
                if press is not None:
                    aiming = is_aiming_launch(mouse_x - press[0], mouse_y - press[1])
                    if aiming:
                        self.body_aiming = True
                else:
                    aiming = self.body_aiming

                if not self.body_aiming:
                    if self.mouse_down_start_time is not None:
                        time_held = time.time() - self.mouse_down_start_time
                    else:
                        time_held = 0
                        self.mouse_down_start_time = time.time()

                    self.temp_circle.prev_radius = self.temp_circle.radius
                    acceleration_factor = exp(time_held * 0.8)
                    screen_pixels_per_frame = self.growing_speed * 100 * frame_time * acceleration_factor
                    world_meters_per_frame = screen_pixels_per_frame / self.camera.scale
                    self.temp_circle.radius += world_meters_per_frame

                    if self.temp_circle.density > 0:
                        volume = (4 / 3) * pi * (self.temp_circle.radius ** 3)
                        self.temp_circle.mass = self.temp_circle.density * volume
                    else:
                        self.temp_circle.mass = self.temp_circle.radius ** 3

                    self.temp_circle._interpolated_cache['alpha'] = -1.0

                self.collision_detected = False
                for circle in state.circles:
                    if self.temp_circle.is_colliding_with(circle):
                        self.collision_detected = True
                        break

                if self.collision_detected:
                    self._handle_temporary_circle_collision()
            
            # ===== PHYSICS (fixed simulated dt, playback-independent trajectory) =====
            real_step = real_seconds_per_step(self.dt_sim, self.time_acceleration)
            if not self.is_paused:
                if self.time_accumulator > self.max_accumulation:
                    self.time_accumulator = self.max_accumulation

                physics_steps = 0
                max_steps_per_frame = 8

                while self.time_accumulator >= real_step:
                    if physics_steps >= max_steps_per_frame:
                        break

                    self.physics_step_with_substeps(self.dt_sim)
                    self.time_accumulator -= real_step
                    physics_steps += 1

                if physics_steps >= max_steps_per_frame:
                    self.time_accumulator = 0.0
            
            # ===== RENDERING =====
            if self.use_interpolation and real_step > 0.0:
                alpha = self.time_accumulator / real_step
            else:
                alpha = 1.0
            
            self.current_alpha = alpha
            
            # Clear screen
            if self.screen_mode == "dark":
                self.screen.fill(Display.BLACK)
            else:
                self.screen.fill(Display.WHITE)
            
            # Handle background music
            self.handle_music()
            
            # Render with interpolation
            self.render(alpha)

            # Update and filter expired temporary texts
            self.temp_texts = [text for text in self.temp_texts if text.update()]

            # ===== DRAW CONFIG PANEL (OVERLAY) =====
            if hasattr(self, 'config_panel') and self.config_panel:
                self.config_panel.draw()
            
            # Update display and maintain target FPS
            pygame.display.flip()
            clock.tick(self.FPS_TARGET)
        
        # Clean exit
        ActionManager.quit_engine()
    