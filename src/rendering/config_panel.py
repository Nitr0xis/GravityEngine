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
Pygame Configuration Panel for Gravity Engine
==============================================

Overlay-style configuration panel with custom widgets.
Press C to open, ESC or click outside to close.

Author: Nils DONTOT
Version: 1.0.0
"""

import pygame
import json
import time

from core.logger import Logger
from core.i18n import set_language, translate as tr
from core.utils import Utils
from core import state
from physics.scenario_io import PEDAGOGICAL_SCENARIOS
from rendering.ui_widgets import (
    C, Widget, SectionTitle, Checkbox, Toggle, Slider, Button, TextInput
)


# ==================================================================================
# MAIN PANEL
# ==================================================================================

class ConfigPanel:
    def __init__(self, engine, screen, font_path):
        self.engine, self.screen = engine, screen
        self.font_big = pygame.font.Font(font_path, int(28 * state.engine.scale_coefficient))
        self.font_med = pygame.font.Font(font_path, int(20 * state.engine.scale_coefficient))
        self.font_sm = pygame.font.Font(font_path, int(16 * state.engine.scale_coefficient))
        
        self.visible = False
        self.widgets = []
        
        # Panel rect
        self.pw, self.ph = int(650 * state.engine.scale_coefficient), int(750 * state.engine.scale_coefficient)
        self.px = (screen.get_width() - self.pw) // 2
        self.py = (screen.get_height() - self.ph) // 2
        self.panel_rect = pygame.Rect(self.px, self.py, self.pw, self.ph)
        
        # Scroll
        self.scroll = 0
        self.max_scroll = 0
        self._hover_widget = None
        self._hover_since = None
        self._mouse_pressed = False
        self.body_number_input = None
        self.inspector_open = False
        self._rebuild_pending = False

        # Save
        self._build_param_keys = []
        
        self._build()
    
    def _build(self):
        self._clear_text_input_focus()
        self.widgets.clear()
        scale = state.engine.scale_coefficient
        # Space left at the top for the title and bar — must be synchronized with draw() below
        y_offset_top = int(70 * state.engine.scale_coefficient)
        x, y = self.px + 25, self.py + y_offset_top
        w = (self.pw - 50)

        # Keep the list of all parameters actually present in the panel, in order
        self._build_param_keys = []

        # === SIMULATION ===
        y = self._sec(x, y, "Simulation")
        y = self._slider(x, y, w, "Target FPS", "FPS_TARGET",
                         30, 240, False, "{:.0f} FPS",
                         "Sets the target frame rate for the simulation.")
        y = self._slider(x, y, w, "Time Acceleration", "time_acceleration",
                         1e0, 1e8, True, "{:.2e}x",
                         "Playback speed (simulated seconds per real second). Does not change the physics step size.")
        y = self._slider(x, y, w, "Physics Step (dt_sim)", "dt_sim",
                         1e-3, 1e4, True, "{:.2e} s",
                         "Simulated seconds advanced by each physics step. Smaller is more accurate.")

        # === PHYSICS ===
        y = self._sec(x, y, "Physics")
        y = self._checkbox(x, y, "Enable Reversed Gravity", "reversed_gravity",
                           "Reverses gravitational attraction into repulsion.")
        y = self._checkbox(x, y, "Enable Random Speed Mode", "random_mode",
                           "Gives newly created bodies a random velocity.")
        y = self._slider(x, y, w, "Bodies Density", "default_density",
                         1e0, 1e5, True, "{:.2e} kg/m³",
                         "Sets the density of newly created bodies.")
        y = self._checkbox(x, y, "Enable Body Fusions", "fusions",
                           "Allows bodies to absorb smaller bodies on collision.")
        y = self._toggle(x, y, w, "Collision Model", "collision_model",
                 "Fusion", "Rebound",
                 value_a="fusion", value_b="rebound",
                 help_text="Fuse colliding bodies or resolve them elastically.")
        y = self._slider(x, y, w, "Collision Restitution", "collision_restitution",
                 0.0, 1.0, False, "{:.2f}",
                 "Normal restitution coefficient for rebound collisions.")
        y = self._checkbox(x, y, "Accelerated CCD", "accelerated_ccd",
                           "Samples quadratic relative trajectories for close collision detection.")
        y = self._slider(x, y, w, "Barnes-Hut Theta", "barnes_hut_theta",
                 0.0, 1.5, False, "{:.2f}",
                 "Adjusts the accuracy and speed of the Barnes-Hut calculation.")
        y = self._slider(x, y, w, "Adaptive Timestep Eta", "adaptive_timestep_eta",
                 0.01, 0.5, False, "{:.2f}",
                 "Safety factor for acceleration and close-encounter timestep estimates.")
        y = self._checkbox(x, y, "Block Timesteps", "block_timesteps_enabled",
                           "Uses power-of-two timestep classes for hierarchical systems.")
        y = self._slider(x, y, w, "Plummer Softening", "gravitational_softening",
                 0.0, 1e9, True, "{:.2e} m",
                 "Adds a Plummer softening length to avoid singular forces.")
        y = self._slider(x, y, w, "Launch Velocity Scale", "launch_velocity_scale",
                 0.05, 20.0, False, "{:.2f}×",
                 "Slingshot multiplier. At 1× the arrow is the distance travelled in one real second.")
        y = self._checkbox(
            x, y, "Use exact launch velocity", "exact_launch_enabled",
            "Overrides drag aiming with the entered velocity for new bodies."
        )
        exact_gap = int(8 * state.engine.scale_coefficient)
        exact_input_width = (w - exact_gap) // 2
        for offset, label, axis in (
            (0, "Exact Vx (m/s)", "vx"),
            (exact_input_width + exact_gap, "Exact Vy (m/s)", "vy"),
        ):
            widget = TextInput(
                x + offset, y, exact_input_width, label, self.font_sm, None,
                help_text="Exact component used when exact launch velocity is enabled.",
                mode="number",
            )
            widget.on_submit = (
                lambda value, input_widget=widget, component=axis:
                    self._submit_exact_velocity(input_widget, component, value)
            )
            self.widgets.append(widget)
        y += 80 * state.engine.scale_coefficient
        y = self._slider(x, y, w, "Random-Generated Bodies Count", "random_environment_number",
                 1, 200, False, "{:.0f} bodies",
                 "Sets the number of bodies created when generating an environment.")
        self.widgets.append(Slider(
            x, y, w, "Random Seed", self.font_sm,
            0, 2147483647, self.engine.random_seed, False, "{:.0f}",
            self._on_random_seed,
            "Seed for reproducible random body generation.",
        ))
        self._build_param_keys.append("random_seed")
        y += 60 * state.engine.scale_coefficient

        # === VISUAL ===
        y = self._sec(x, y, "Visual")

        # = Camera Zoom Specifications =
        self.widgets.append(Slider(x, y, w, "Camera Zoom", self.font_sm,
                            self.engine.camera.min_scale, self.engine.camera.max_scale,
                            self.engine.camera.scale, True, "{:.2e}x",
                            self._on_zoom_slider,
                            "Adjusts the camera zoom level."))
        self._build_param_keys.append("camera_zoom")
        y += 60 * state.engine.scale_coefficient
        # = = = = = = = = = = = = = = =

        y = self._checkbox(x, y, "Show Vectors", "vectors_printed",
                           "Displays each body's velocity and force vectors.")
        y = self._checkbox(
            x, y, "Show Named Body Labels", "show_body_names",
            "Displays the names of named bodies above them."
        )
        y = self._slider(x, y, w, "Vector Scale", "vector_scale",
                         0.1, 10.0, False, "{:.1f}×",
                         "Adjusts the size of the displayed vectors.")
        y = self._checkbox(x, y, "Gravitational Lensing Grid", "gravitational_grid_enabled",
                           "Displays a grid that visualizes gravitational lensing.")
        y = self._slider(x, y, w, "Grid Lens Strength", "grid_lens_amount",
                         0.0, 10.0, False, "{:.1f}×",
                         "Adjusts the strength of the grid's deformation.")
        y = self._slider(x, y, w, "Grid Spacing (screen px)", "grid_target_spacing_px",
                         40.0, 160.0, False, "{:.0f} px",
                         "Adjusts the grid spacing in screen pixels.")
        y = self._checkbox(x, y, "Field Heatmap", "field_overlay_enabled",
                           "Shows a cached gravitational-strength heatmap (F3).")
        y = self._toggle(
            x, y, w, "Field map", "field_map_quantity",
            "Strength", "Potential", "strength", "potential",
            "Chooses gravitational-field magnitude or gravitational potential."
        )
        y = self._checkbox(x, y, "Diagnostics Graph", "graph_visible",
                           "Shows kinetic, potential and total energy history (F2).")
        y = self._checkbox(x, y, "Trajectory Prediction", "prediction_enabled",
                           "Predicts the selected body's path in a static field (F4).")
        y = self._checkbox(x, y, "Kepler Orbit Overlay", "analytic_orbit_enabled",
                           "Overlays the selected body's osculating two-body ellipse (F5).")
        y = self._checkbox(x, y, "Teacher Mode", "teacher_mode",
                           "Hides per-body information overlays.")
        # === UI ===
        y = self._sec(x, y, "UI")
        self.widgets.append(Toggle(
            x, y, w, "Language", self.font_sm, self.engine.language,
            "French", "English",
            self._set_interface_language,
            value_a="fr", value_b="en",
            help_text="Selects the interface language.",
        ))
        self._build_param_keys.append("language")
        y += 36 * scale
        y = self._toggle(x, y, w, "Screen mode", "screen_mode", "Light", "Dark", "light", "dark",
                         help_text="Chooses the light or dark interface theme.")
        """y = self._slider(x, y, w, "UI scale", "scale_coefficient", 0.5, 4.0, True, "{:.1f}×"); self._build_param_keys.append("scale_coefficient")"""

        # === BODY SELECTION ===
        y = self._sec(x, y, "Body Selection")
        select_button_w = int(95 * scale)
        input_gap = int(10 * scale)
        input_w = w - select_button_w - input_gap
        self.body_number_input = TextInput(
            x, y, input_w, "Body number", self.font_sm,
            self._select_body_by_number,
            "Enter a body number, then press Enter or click Select."
        )
        self.widgets.append(self.body_number_input)
        self.widgets.append(Button(
            x + input_w + input_gap, y + int(20 * scale),
            select_button_w, int(32 * scale), "Select", self.font_sm,
            self._submit_body_number,
            help_text="Selects the body with the entered number."
        ))
        y += 79 * scale

        # === CLASSROOM SCENARIOS ===
        y = self._sec(x, y, "Classroom Scenarios")
        self.widgets.append(SectionTitle(
            x, y, "Click a scenario to load it:", self.font_sm
        ))
        y += 30 * scale
        row_gap = int(8 * scale)
        row_width = w
        row_height = int(34 * scale)
        self.widgets.append(Button(
            x, y, row_width, row_height, tr("Clear Simulation"), self.font_sm,
            self._clear_simulation,
        ))
        y += row_height + row_gap
        for scenario_index, scenario in enumerate(PEDAGOGICAL_SCENARIOS):
            self.widgets.append(Button(
                x, y, row_width, row_height, scenario["title"], self.font_sm,
                lambda index=scenario_index: self._load_scenario(index),
                help_text=scenario["description"],
            ))
            y += row_height + row_gap

        row_width = (w - row_gap) // 2
        self.widgets.append(Button(
            x, y, row_width, row_height, "Open Scenario", self.font_sm,
            lambda: self._scenario_file_dialog(save=False),
            help_text="Loads and validates a JSON scenario."
        ))
        self.widgets.append(Button(
            x + row_width + row_gap, y, row_width, row_height, "Measure (M)",
            self.font_sm, self.engine._toggle_measurement,
            help_text="Click three points to measure distance and angle."
        ))
        y += row_height + int(12 * scale)

        self.widgets.append(Button(
            x, y, w, row_height, "Edit Selected Body", self.font_sm,
            self._toggle_inspector,
            help_text="Edit physical properties while the simulation is paused."
        ))
        y += row_height + row_gap
        if self.inspector_open:
            selected = next(
                (body for body in state.circles if body.is_selected), None
            )
            if selected is None:
                self.widgets.append(SectionTitle(
                    x, y, "Select a body to edit it.", self.font_sm
                ))
                y += 30 * scale
            elif not self.engine.is_paused:
                self.widgets.append(SectionTitle(
                    x, y, "Pause the simulation before editing.", self.font_sm
                ))
                y += 30 * scale
            else:
                self.widgets.append(Checkbox(
                    x, y, "Fixed / anchored", self.font_sm, selected.is_fixed,
                    lambda value, body=selected: self._set_fixed(body, value),
                    "Prevents the body from moving under gravity."
                ))
                y += 30 * scale
                inspector_fields = (
                    ("Name", "name", "text"),
                    ("X (m)", "x", "number"),
                    ("Y (m)", "y", "number"),
                    ("Vx (m/s)", "vx", "number"),
                    ("Vy (m/s)", "vy", "number"),
                    ("Mass (kg)", "mass", "number"),
                    ("Radius (m)", "radius", "number"),
                    ("Density (kg/m³)", "density", "number"),
                    ("Color (#RRGGBB)", "color", "text"),
                )
                for label, field, mode in inspector_fields:
                    input_widget = TextInput(
                        x, y, w, label, self.font_sm, None,
                        help_text=f"Enter a new {label.lower()} value.",
                        mode=mode,
                    )
                    if field == "name":
                        input_widget.value = tr(selected.name)
                    input_widget.on_submit = (
                        lambda value, widget=input_widget, body=selected, key=field:
                            self._submit_body_edit(widget, body, key, value)
                    )
                    self.widgets.append(input_widget)
                    y += 80 * scale

        y = self._sec(x, y, "History")
        self.widgets.append(Button(
            x, y, row_width, row_height, "Undo", self.font_sm,
            lambda: self.engine.restore_history(-1),
            help_text="Restores the previous saved simulation state."
        ))
        self.widgets.append(Button(
            x + row_width + row_gap, y, row_width, row_height, "Redo",
            self.font_sm, lambda: self.engine.restore_history(1),
            help_text="Restores the next state after undo."
        ))
        y += row_height + row_gap
        self.widgets.append(Button(
            x, y, w, row_height, "Reset to Initial State", self.font_sm,
            self.engine.reset_simulation,
            help_text="Rewinds the bounded simulation history to its first state."
        ))
        y += row_height + int(10 * scale)
        seek_input = TextInput(
            x, y, w, "Seek to simulation time (s)", self.font_sm, None,
            help_text="Enter a retained simulation time; pause before seeking.",
            mode="number",
        )
        seek_input.on_submit = (
            lambda value, widget=seek_input:
                self._submit_history_seek(widget, value)
        )
        self.widgets.append(seek_input)
        y += 80 * scale
   
        # === ADVANCED / CCD ===
        y = self._sec(x, y, "Advanced (Collisions)")
        y = self._checkbox(x, y, "Enable Adaptive Substeps", "adaptive_substeps",
                           "Splits physics steps into substeps to better handle fast-moving bodies.")
        y = self._slider(x, y, w, "Substep Precision (+N extra)", "adaptive_substeps_max_extra",
                         0.0, 8.0, False, "+{:.0f} steps",
                         "Sets the maximum number of additional adaptive substeps.")
        y = self._slider(x, y, w, "Force Method Threshold (n)", "force_method_n_threshold",
                 50, 2000, True, "{:.0f} bodies",
                 "Sets the body count threshold for using the Barnes-Hut method.")

        # === BUTTONS ===
        y += int(20 * state.engine.scale_coefficient)
        scale = state.engine.scale_coefficient
        gap = int(8 * scale)
        bw = (w - 3 * gap) // 4
        button_h = int(35 * scale)

        self.widgets.append(Button(
            x, y, bw, button_h, "Save", self.font_sm, self._save,
            help_text="Saves the current settings to the configuration file."
        ))
        self.widgets.append(Button(
            x + bw + gap, y, bw, button_h, "Load", self.font_sm, self._load,
            help_text="Loads the most recently saved settings."
        ))
        self.widgets.append(Button(
            x + 2 * (bw + gap), y, bw, button_h, "Export CSV", self.font_sm,
            self._export_csv,
            help_text="Exports current body positions and physical properties to CSV."
        ))
        self.widgets.append(Button(
            x + 3 * (bw + gap), y, bw, button_h, "Close", self.font_sm, self.toggle,
            help_text="Closes the configuration panel."
        ))

        margin = button_h + int(20 * scale)
        self.max_scroll = max(0, int(y + margin - (self.py + self.ph)))
        self.scroll = max(0, min(self.scroll, self.max_scroll))

    def _load_scenario(self, index):
        from core.scenario_manager import load_preset
        scenario = load_preset(self.engine, index)
        self.engine.scenario_index = index
        Logger.info(f"Loaded classroom scenario: {scenario['title']}")
        self._rebuild_pending = True

    def _clear_simulation(self):
        self.engine.clear_simulation()
        self.inspector_open = False
        self._rebuild_pending = True

    def _set_interface_language(self, language):
        set_language(self.engine, language)
        self._rebuild_pending = True

    def _toggle_inspector(self):
        self.inspector_open = not self.inspector_open
        self._rebuild_pending = True

    def _submit_exact_velocity(self, widget, component, value):
        try:
            import math
            velocity = float(value)
            if not math.isfinite(velocity):
                raise ValueError("Velocity must be finite.")
            setattr(
                self.engine,
                "exact_launch_" + component,
                velocity,
            )
            widget.value = ""
            widget.error = ""
        except (ValueError, OverflowError) as error:
            widget.error = str(error) or "Enter a finite number."

    def _submit_history_seek(self, widget, value):
        try:
            target_time = float(value)
            if not self.engine.seek_history(target_time):
                raise ValueError("Pause the simulation and retain snapshots first.")
            widget.value = ""
            widget.error = ""
        except (ValueError, OverflowError) as error:
            widget.error = str(error) or "Enter a valid simulation time."

    def _set_fixed(self, body, value):
        if not self.engine.is_paused:
            Logger.warning("Pause the simulation before editing a body.")
            self._rebuild_pending = True
            return
        if self.engine.simulation_history.initial_time is None:
            self.engine.establish_history_baseline()
        body.is_fixed = value
        self.engine.capture_history(force=True)

    def _submit_body_edit(self, widget, body, field, value):
        try:
            if field == "color":
                normalized = value.removeprefix("#")
                if len(normalized) != 6:
                    raise ValueError("Use a six-digit RGB color such as #AABBCC.")
                color = tuple(int(normalized[index:index + 2], 16)
                              for index in (0, 2, 4))
                from rendering.color import Color
                self._edit_body(body, field, Color(*color))
            else:
                self._edit_body(body, field, value if field == "name" else float(value))
            widget.value = ""
            widget.error = ""
        except (ValueError, OverflowError) as error:
            widget.error = str(error) or "Invalid value."

    def _edit_body(self, body, field, value):
        if not self.engine.is_paused:
            raise ValueError("Pause the simulation before editing.")
        if self.engine.simulation_history.initial_time is None:
            self.engine.establish_history_baseline()
        if field in ("mass", "radius", "density") and value <= 0:
            raise ValueError("Mass, radius, and density must be positive.")
        if field in ("x", "y", "vx", "vy", "mass", "radius", "density"):
            import math
            if not math.isfinite(value):
                raise ValueError("Value must be finite.")

        if field == "mass":
            body.mass = body.basic_mass = value
            body.radius = ((3.0 * body.mass) / (4.0 * math.pi * body.density)) ** (1.0 / 3.0)
        elif field == "density":
            body.density = value
            body.radius = ((3.0 * body.mass) / (4.0 * math.pi * body.density)) ** (1.0 / 3.0)
        elif field == "radius":
            body.radius = value
            body.density = body.mass / ((4.0 / 3.0) * math.pi * value ** 3)
        elif field in ("x", "y"):
            setattr(body, field, value)
            setattr(body, "prev_" + field, value)
        elif field in ("vx", "vy"):
            setattr(body, field, value)
            setattr(body, "prev_" + field, value)
            body.speed = (body.vx * body.vx + body.vy * body.vy) ** 0.5
        else:
            setattr(body, field, value)
        if field in ("mass", "radius", "density"):
            body.inertia = 0.5 * body.mass * body.radius ** 2
            body.surface = 4 * body.radius ** 2 * math.pi
            body.volume = (4.0 / 3.0) * math.pi * body.radius ** 3
            body.prev_radius = body.radius
        body.pos = (body.x, body.y)
        body._interpolated_cache["alpha"] = -1.0
        self.engine.capture_history(force=True)

    def _scenario_file_dialog(self, save):
        from tkinter import Tk, filedialog

        root = Tk()
        root.withdraw()
        try:
            if save:
                path = filedialog.asksaveasfilename(
                    defaultextension=".json",
                    filetypes=[(tr("GravityEngine scenarios"), "*.json")],
                    title=tr("Save GravityEngine scenario"),
                )
                if path:
                    from core.scenario_manager import save_current
                    save_current(self.engine, path)
                    Logger.info(f"Scenario saved: {path}")
            else:
                path = filedialog.askopenfilename(
                    filetypes=[(tr("GravityEngine scenarios"), "*.json")],
                    title=tr("Open GravityEngine scenario"),
                )
                if path:
                    from core.scenario_manager import load_saved
                    load_saved(self.engine, path)
                    Logger.info(f"Scenario loaded: {path}")
                    self._rebuild_pending = True
        finally:
            root.destroy()

    def _sec(self, x, y, txt):
        y += 12
        self.widgets.append(SectionTitle(x, y, txt, self.font_med))
        return y + 26 * state.engine.scale_coefficient

    def _checkbox(self, x, y, label, attr, help_text=""):
        self.widgets.append(Checkbox(x, y, label, self.font_sm,
                                     getattr(self.engine, attr),
                                     lambda v: setattr(self.engine, attr, v),
                                     help_text))
        self._build_param_keys.append(attr)
        return y + 30 * state.engine.scale_coefficient

    def _toggle(self, x, y, w, label, attr, label_a, label_b,
                value_a=False, value_b=True, help_text=""):
        self.widgets.append(Toggle(x, y, w, label, self.font_sm,
                                   getattr(self.engine, attr),
                                   label_a, label_b,
                                   lambda v: setattr(self.engine, attr, v),
                                   value_a, value_b, help_text))
        self._build_param_keys.append(attr)
        return y + 36 * state.engine.scale_coefficient

    def _slider(self, x, y, w, label, attr, mn, mx, log, fmt, help_text=""):
        self.widgets.append(Slider(x, y, w, label, self.font_sm, mn, mx,
                                   getattr(self.engine, attr), log, fmt,
                                   lambda v: setattr(self.engine, attr, v),
                                   help_text))
        self._build_param_keys.append(attr)
        return y + 60 * state.engine.scale_coefficient

    def _select_body_by_number(self, number_text: str) -> None:
        if self.body_number_input is None:
            return
        if not number_text:
            self.body_number_input.error = "Enter a body number."
            return
        number = int(number_text)
        if not any(circle.number == number for circle in state.circles):
            self.body_number_input.error = f"Body number {number} does not exist."
            return
        self.engine.select_circle(number)
        self.body_number_input.error = ""

    def _submit_body_number(self) -> None:
        if self.body_number_input is not None:
            self._select_body_by_number(self.body_number_input.value)

    @property
    def has_keyboard_focus(self) -> bool:
        return any(
            isinstance(widget, TextInput) and widget.focused
            for widget in self.widgets
        )

    def _clear_text_input_focus(self) -> None:
        for widget in self.widgets:
            if isinstance(widget, TextInput):
                widget._set_focus(False)

    def captures_mouse_position(self, position) -> bool:
        return self.visible and self.panel_rect.collidepoint(position)

    def _on_zoom_slider(self, v):
        screen_center = (state.engine.screen.get_width() // 2, state.engine.screen.get_height() // 2)
        state.engine.camera.set_scale_anchored(v, screen_center)

    def _on_random_seed(self, value):
        state.engine.set_random_seed(int(value))

    def _export_csv(self):
        from core.action_manager import ActionManager
        ActionManager.export_csv()

    def _save(self):
        # Only the parameters actually present in the panel are saved
        # We use self._build_param_keys, which is generated during the last _build
        param_keys = getattr(self, "_build_param_keys", [])
        cfg = {k: getattr(self.engine, k) for k in param_keys}
        payload = {
            "version": getattr(self.engine, "project_version", "unknown"),
            "config": cfg,
        }
        try:
            self.engine.fm.create_folder("saves")
            path = self.engine.fm.user_data_path("saves/config.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
            setattr(self.engine, "last_saved_config_payload", payload)
            Logger.info(f"Config saved: {path} info: {payload}")
            if hasattr(self.engine, "notify"):
                self.engine.notify("Config saved", duration=2.0)
        except Exception as e:
            Logger.error(f"Save failed: {e}")
    
    def _load(self):
        try:
            path = self.engine.fm.user_data_path("saves/config.json")
            with open(path, 'r') as f:
                raw = json.load(f)
            
            # Handle legacy format (no version) and new format
            if isinstance(raw, dict) and "config" in raw:
                saved_version = raw.get("version")
                cfg = raw.get("config", {})
            else:
                saved_version = None
                cfg = raw

            unknown_keys: list[str] = []
            for k, v in cfg.items():
                if hasattr(self.engine, k):
                    setattr(self.engine, k, v)
                else:
                    unknown_keys.append(k)

            self._rebuild_pending = True
            Logger.info(f"Config loaded: {path} info: {raw}")

            # On-screen messages
            if hasattr(self.engine, "notify"):
                if saved_version is not None and saved_version != getattr(self.engine, "project_version", None):
                    self.engine.notify(
                        f"Config v{saved_version} loaded (engine v{self.engine.project_version})",
                        duration=3.0,
                        line=0,
                    )
                else:
                    self.engine.notify("Configuration loaded", duration=2.0, line=0)

                if unknown_keys:
                    self.engine.notify(
                        f"Warning: {len(unknown_keys)} properties not applied (version mismatch?)",
                        duration=4.0,
                        line=1,
                    )
            Logger.info(f"Config loaded: {path}")
        except Exception as e:
            print(f"Load failed: {e}")
            Logger.exception(f"Config load failed: {e}")
            if hasattr(self.engine, "notify"):
                self.engine.notify(f"Config load failed: {e}", duration=4.0, line=1)
    
    def toggle(self):
        Logger.info(f"Config panel toggled: {self.visible}")
        self.visible = not self.visible
        if self.visible:
            self._build()  # Refresh values
        else:
            self._clear_text_input_focus()
            self._hover_widget = None
            self._hover_since = None
            self._mouse_pressed = False

    def _visible_help_widget(self, widget):
        if not widget.help_text or not widget.hovered:
            return False
        panel_top = self.py + int(70 * state.engine.scale_coefficient)
        widget_top = widget.rect.top - self.scroll
        widget_bottom = widget.rect.bottom - self.scroll
        return (
            self.panel_rect.collidepoint(pygame.mouse.get_pos())
            and widget_top >= panel_top
            and widget_bottom <= self.panel_rect.bottom
        )

    def _set_scroll(self, value):
        self.scroll = max(0, min(int(value), self.max_scroll))

    def update(self, events):
        if not self.visible:
            return

        self._set_scroll(self.scroll)
        
        for e in events:
            if e.type == pygame.MOUSEBUTTONDOWN:
                self._mouse_pressed = True
            elif e.type == pygame.MOUSEBUTTONUP:
                self._mouse_pressed = False

            # Scroll with mouse wheel when cursor is over the panel
            if e.type == pygame.MOUSEWHEEL:
                if self.panel_rect.collidepoint(pygame.mouse.get_pos()):
                    self._set_scroll(self.scroll - e.y * 20)
            # Scroll with keyboard arrows (global when panel is visible)
            elif e.type == pygame.KEYDOWN:
                if not self.has_keyboard_focus:
                    if e.key == pygame.K_UP:
                        self._set_scroll(self.scroll - 20)
                    elif e.key == pygame.K_DOWN:
                        self._set_scroll(self.scroll + 20)

        # Update widgets in the same coordinate space as rendering
        for w in self.widgets:
            original_y = w.rect.y
            hover_original_y = w.hover_rect.y
            try:
                w.rect.y -= self.scroll
                w.hover_rect.y -= self.scroll
                w.update(events)
            finally:
                w.rect.y = original_y
                w.hover_rect.y = hover_original_y

        if self._rebuild_pending:
            self._rebuild_pending = False
            self._build()

        if not self.visible:
            self._hover_widget = None
            self._hover_since = None
            self._mouse_pressed = False
            return

        hovered = next(
            (
                widget for widget in reversed(self.widgets)
                if self._visible_help_widget(widget)
            ),
            None,
        )
        if self._mouse_pressed or hovered is None:
            self._hover_widget = None
            self._hover_since = None
        elif hovered is not self._hover_widget:
            self._hover_widget = hovered
            self._hover_since = time.monotonic()

    def draw(self):
        if not self.visible:
            return
        
        # Overlay
        overlay = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        overlay.fill(C.OVERLAY)
        self.screen.blit(overlay, (0, 0))
        
        # Panel
        pygame.draw.rect(self.screen, C.PANEL, self.panel_rect, border_radius=10)
        pygame.draw.rect(self.screen, C.TRACK, self.panel_rect, 3, border_radius=10)
        
        # Title area
        title = self.font_big.render(tr("Configuration"), True, C.GREEN)
        title_y = self.py + int(20 * state.engine.scale_coefficient)
        self.screen.blit(title, (self.panel_rect.centerx - title.get_width()//2, title_y))
        
        # Line area
        line_y = self.py + int(60 * state.engine.scale_coefficient)
        pygame.draw.line(self.screen, C.TRACK, 
                        (self.px + 25, line_y),
                        (self.px + self.pw - 25, line_y), 2)

        # Define the scrollable area for widgets — we don't want them to overflow over the title or bar
        panel_top = self.py + int(70 * state.engine.scale_coefficient)
        panel_bottom = self.py + self.ph
        content_clip = pygame.Rect(
            self.px,
            panel_top,
            self.pw,
            panel_bottom - panel_top,
        )

        previous_clip = self.screen.get_clip()
        self.screen.set_clip(content_clip)
        try:
            for w in self.widgets:
                original_y = w.rect.y
                try:
                    w.rect.y -= self.scroll
                    if w.rect.colliderect(content_clip):
                        w.draw(self.screen)
                finally:
                    w.rect.y = original_y
        finally:
            self.screen.set_clip(previous_clip)

        if (
            self._hover_widget is not None
            and self._hover_since is not None
            and not self._mouse_pressed
            and time.monotonic() - self._hover_since >= 0.5
        ):
            self._draw_helpbox(self._hover_widget.help_text)

    def _draw_helpbox(self, text):
        scale = state.engine.scale_coefficient
        text = tr(text)
        padding = int(8 * scale)
        margin = int(6 * scale)
        max_width = min(
            int(300 * scale),
            self.screen.get_width() - 2 * (margin + padding),
        )
        if max_width <= 0:
            return
        lines = Utils._wrap_text(text, self.font_sm, max_width)
        line_height = self.font_sm.get_linesize()
        max_lines = max(
            (self.screen.get_height() - 2 * (margin + padding)) // line_height,
            1,
        )
        if len(lines) > max_lines:
            lines = lines[:max_lines]
            final_line = lines[-1]
            if self.font_sm.size("...")[0] > max_width:
                lines[-1] = ""
            else:
                while final_line and self.font_sm.size(final_line + "...")[0] > max_width:
                    final_line = final_line[:-1]
                lines[-1] = final_line + "..."
        rendered_lines = [self.font_sm.render(line, True, C.WHITE) for line in lines]
        content_width = max((line.get_width() for line in rendered_lines), default=0)
        box = pygame.Rect(
            0, 0,
            content_width + 2 * padding,
            len(rendered_lines) * line_height + 2 * padding
        )
        mx, my = pygame.mouse.get_pos()
        candidates = (
            (self.panel_rect.right + margin, my + int(18 * scale)),
            (self.panel_rect.left - box.width - margin, my + int(18 * scale)),
            (self.panel_rect.centerx - box.width // 2,
             self.panel_rect.top - box.height - margin),
            (self.panel_rect.centerx - box.width // 2,
             self.panel_rect.bottom + margin),
        )
        placed = False
        for candidate_x, candidate_y in candidates:
            candidate = pygame.Rect(candidate_x, candidate_y, box.width, box.height)
            candidate.clamp_ip(self.screen.get_rect().inflate(-2 * margin, -2 * margin))
            if candidate.colliderect(self.panel_rect):
                continue
            if not Utils.reserve_text_rect(candidate):
                continue
            box = candidate
            placed = True
            break
        if not placed:
            return

        pygame.draw.rect(self.screen, (0, 0, 0), box, border_radius=int(3 * scale))
        pygame.draw.rect(
            self.screen, (125, 125, 130), box, max(1, int(scale)),
            border_radius=int(3 * scale)
        )
        for index, line in enumerate(rendered_lines):
            self.screen.blit(
                line,
                (box.x + padding, box.y + padding + index * line_height)
            )
            