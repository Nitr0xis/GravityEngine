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

import sys
import os
import time
import pygame
from math import fabs, sqrt, log10
import random
import csv

from core import state
from typing import Optional
from rendering.temp_text import TempText
from rendering.config_panel import ConfigPanel
from physics.circle import Circle
from physics.time_model import launch_velocity
from physics.diagnostics import compute_diagnostics
from core.logger import Logger


class ActionManager:
    """
    Static class for handling user actions and input events.
    
    All methods are static as they operate on the global engine instance
    and don't require their own state.
    """
    @staticmethod
    def toggle_pause():
        """Toggle simulation pause state."""
        if state.engine.is_paused:
            state.engine.unpause()
        else:
            state.engine.pause()
        Logger.info(f"Simulation paused: {state.engine.is_paused}")

    @staticmethod
    def toggle_gravitational_grid():
        state.engine.gravitational_grid_enabled = not state.engine.gravitational_grid_enabled
        label = "enabled" if state.engine.gravitational_grid_enabled else "disabled"
        TempText(
            f"Grille gravitationnelle {label}",
            1.5,
            (20, state.engine.screen.get_height() - 2 * (state.engine.txt_gap + state.engine.txt_size)),
        )
        Logger.info(f"Gravitational grid: {state.engine.gravitational_grid_enabled}")

    @staticmethod
    def toggle_random_mode():
        """Toggle random velocity mode for new bodies."""
        state.engine.random_mode = not state.engine.random_mode
        Logger.info(f"Random mode: {state.engine.random_mode}")

    @staticmethod
    def toggle_reversed_gravity():
        """Toggle reversed gravity mode (repulsion instead of attraction)."""
        state.engine.reversed_gravity = not state.engine.reversed_gravity
        Logger.info(f"Reversed gravity: {state.engine.reversed_gravity}")

    @staticmethod
    def toggle_vectors_printed():
        """Toggle display of velocity and force vectors."""
        state.engine.vectors_printed = not state.engine.vectors_printed
        Logger.info(f"Vectors printed: {state.engine.vectors_printed}")

    @staticmethod
    def quit_engine(text: Optional[str] = None):
        """
        Quit the simulation and exit the program.
        
        Args:
            text: Exit message (not currently displayed)
        """
        if text is None:
            text = f"{60 * "="}\nSee you soon! Project available on https://github.com/Nitr0xis/GravityEngine/\n{60 * "="}"

        Logger.info("Quitting engine")
        pygame.quit()
        sys.exit(text)

    @staticmethod
    def delete_selected_circle():
        """Delete the currently selected body from the simulation."""
        deleted = None
        if state.engine.simulation_history.initial_time is None:
            state.engine.establish_history_baseline()
        for circle in state.circles:
            if circle.is_selected:
                deleted = circle
                state.circles.remove(circle)
                break
        if deleted is not None:
            deleted.alive = False
            state.engine.capture_history(force=True)
            Logger.info(f"Deleted selected circle : ID={deleted.number}")

    @staticmethod
    def _new_circle_at(world_x, world_y):
        """Create a body at a world position; in focus mode it is born comoving with the view."""
        circle = Circle(world_x, world_y,
                        state.engine.default_density,
                        mass=state.engine.minimum_mass)
        if state.engine.body_frame_active:
            focused = state.engine._find_focused()
            if focused is not None:
                circle.vx = circle.prev_vx = focused.vx
                circle.vy = circle.prev_vy = focused.vy
                circle.speed = sqrt(circle.vx ** 2 + circle.vy ** 2)
        return circle

    @staticmethod
    def handle_mouse_button_down(event: pygame.event):
        """Handle mouse button press with camera transformation."""
        # Don't handle circle creation if in info mode
        if state.engine.show_help:
            return

        # Don't handle circle creation if config panel is open
        if state.engine.config_panel is not None and state.engine.config_panel.visible:
            return

        # Don't start pan/creation when clicking a visible HUD button
        mouse_pos = pygame.mouse.get_pos()
        for button in state.engine.buttons:
            if button.is_visible() and button.rect.collidepoint(mouse_pos):
                return

        # Right click to pan
        if event.button == 3:  # Right click
            if state.engine.body_frame_active:
                state.engine.exit_body_frame()
                Logger.info("Camera focus broken by manual pan")
            mx, my = pygame.mouse.get_pos()
            state.engine.camera.start_pan(mx, my)
            return

        # Left click for selection/creation
        if event.button == 1:  # Left click
            if state.engine.measurement_mode:
                world = state.engine.screen_to_world(*pygame.mouse.get_pos())
                if len(state.engine.measurement_points) >= 3:
                    state.engine.measurement_points.clear()
                state.engine.measurement_points.append(world)
                return
            state.engine.circle_collided = None
            state.engine.can_create_circle = False
            state.engine.mouse_down = True
            state.engine.mouse_down_start_time = time.time()
            state.engine.body_launch_start = None
            state.engine.body_launch_screen = None
            state.engine.body_aiming = False
            
            # Convert screen position to world coordinates
            screen_position = getattr(event, "pos", None)
            if screen_position is None:
                screen_position = pygame.mouse.get_pos()
            screen_x, screen_y = screen_position
            world_x, world_y = state.engine.screen_to_world(screen_x, screen_y)
            state.engine.body_launch_start = (world_x, world_y)
            state.engine.body_launch_screen = (screen_x, screen_y)
            
            if len(state.circles) > 0:
                alpha = state.engine.current_alpha

                # Check collision with bodies (visual positions)
                for circle in state.circles:
                    # Interpolated visual position (world)
                    visual_world_x = circle.prev_x + (circle.x - circle.prev_x) * alpha
                    visual_world_y = circle.prev_y + (circle.y - circle.prev_y) * alpha

                    # Distance in world coordinates
                    dx = fabs(world_x - visual_world_x)
                    dy = fabs(world_y - visual_world_y)
                    dist = sqrt(dx**2 + dy**2)

                    # Check if click is within the radius
                    if dist <= circle.radius:
                        state.engine.circle_collided = circle.number
                        for c in state.circles:
                            if c != circle:
                                c.is_selected = False
                        break

                # Selection handling
                if state.engine.circle_collided is not None:
                    for circle in state.circles:
                        if circle.number == state.engine.circle_collided:
                            circle.switch_selection()
                            break
                    state.engine.advance_tutorial_to(2)
                elif state.engine.circle_selected:
                    for circle in state.circles:
                        circle.is_selected = False
                else:
                    state.engine.can_create_circle = True

                if state.engine.can_create_circle:
                    state.engine.temp_circle = ActionManager._new_circle_at(world_x, world_y)
                    state.engine.can_create_circle = False
            else:
                state.engine.temp_circle = ActionManager._new_circle_at(world_x, world_y)

        # Handle mouse wheel for zoom.
        if event.button == 4:  # Scroll up
            anchor = (state.engine.screen.get_width() / 2, state.engine.screen.get_height() / 2) \
                if state.engine.focused_circle_number is not None else pygame.mouse.get_pos()
            state.engine.camera.zoom_anchored(zoom_in=True, anchor_screen_pos=anchor)
        elif event.button == 5:  # Scroll down
            anchor = (state.engine.screen.get_width() / 2, state.engine.screen.get_height() / 2) \
                if state.engine.focused_circle_number is not None else pygame.mouse.get_pos()
            state.engine.camera.zoom_anchored(zoom_in=False, anchor_screen_pos=anchor)

    @staticmethod
    def handle_mouse_button_up(event: pygame.event):
        """
        Handle mouse button release events.
        
        Finalizes body creation by adding the temporary body to the simulation.
        
        Args:
            event: Pygame mouse button event
        """
        # Don't handle circle creation if in info mode
        if state.engine.show_help:
            return

        # End pan handling
        if event.button == 3:  # Right click
            state.engine.camera.end_pan()
            return
        
        # End of body creation
        if event.button == 1:  # Left click
            state.engine.mouse_down = False
            state.engine.mouse_down_start_time = None
            if state.engine.temp_circle is not None:
                screen_position = getattr(event, "pos", None)
                if screen_position is None:
                    screen_position = pygame.mouse.get_pos()
                screen_x, screen_y = screen_position
                world_x, world_y = state.engine.screen_to_world(screen_x, screen_y)
                launch_start = getattr(state.engine, "body_launch_start", None)
                if state.engine.exact_launch_enabled:
                    state.engine.temp_circle.vx = state.engine.exact_launch_vx
                    state.engine.temp_circle.vy = state.engine.exact_launch_vy
                    state.engine.temp_circle.speed = sqrt(
                        state.engine.temp_circle.vx ** 2
                        + state.engine.temp_circle.vy ** 2
                    )
                    state.engine.temp_circle.prev_vx = state.engine.temp_circle.vx
                    state.engine.temp_circle.prev_vy = state.engine.temp_circle.vy
                elif launch_start is not None:
                    dvx, dvy = launch_velocity(
                        world_x - launch_start[0],
                        world_y - launch_start[1],
                        state.engine.time_acceleration,
                        getattr(state.engine, "launch_velocity_scale", 1.0),
                    )
                    state.engine.temp_circle.vx += dvx
                    state.engine.temp_circle.vy += dvy
                    state.engine.temp_circle.speed = sqrt(
                        state.engine.temp_circle.vx ** 2
                        + state.engine.temp_circle.vy ** 2
                    )
                    state.engine.temp_circle.prev_vx = state.engine.temp_circle.vx
                    state.engine.temp_circle.prev_vy = state.engine.temp_circle.vy
                if state.engine.simulation_history.initial_time is None:
                    state.engine.establish_history_baseline()
                state.circles.append(state.engine.temp_circle)
                state.engine.capture_history(force=True)
                state.engine.advance_tutorial_to(1)
                state.engine.temp_circle = None
                state.engine.body_launch_start = None
                state.engine.body_launch_screen = None
                state.engine.body_aiming = False

    @staticmethod
    def zoom_in():
        """Zoom in centered on screen center."""
        screen_center = (state.engine.screen.get_width() / 2, state.engine.screen.get_height() / 2)
        state.engine.camera.zoom_anchored(zoom_in=True, anchor_screen_pos=screen_center)

    @staticmethod
    def zoom_out():
        """Zoom out centered on screen center."""
        screen_center = (state.engine.screen.get_width() / 2, state.engine.screen.get_height() / 2)
        state.engine.camera.zoom_anchored(zoom_in=False, anchor_screen_pos=screen_center)

    @staticmethod
    def export_csv():
        """Export all body state and derived scalar data to a timestamped CSV."""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        state.engine.fm.create_folder("exports")
        path = os.path.join(
            state.engine.fm.user_data_path("exports"),
            f"gravityengine_{timestamp}.csv",
        )
        try:
            with open(path, "w", newline="", encoding="utf-8") as output:
                writer = csv.writer(output)
                writer.writerow([
                    "time_s", "id", "name", "x_m", "y_m", "vx_m_s", "vy_m_s",
                    "mass_kg", "radius_m", "density_kg_m3",
                    "energy_total_j", "momentum_x_kg_m_s", "momentum_y_kg_m_s",
                    "angular_momentum_kg_m2_s",
                ])
                diagnostics = compute_diagnostics(
                    state.circles,
                    state.engine.gravity,
                    state.engine.gravitational_softening,
                )
                for circle in state.circles:
                    writer.writerow([
                        state.engine.net_simulation_time(),
                        circle.number,
                        getattr(circle, "name", f"Body {circle.number}"),
                        circle.x, circle.y, circle.vx, circle.vy,
                        circle.mass, circle.radius, circle.density,
                        diagnostics["total"],
                        float(diagnostics["momentum"][0]),
                        float(diagnostics["momentum"][1]),
                        diagnostics["angular_momentum"],
                    ])
            Logger.info(f"Data exported: {path}")
            TempText("CSV exported", 2.0,
                     (20, state.engine.screen.get_height() - 2 * (
                         state.engine.txt_gap + state.engine.txt_size
                     )))
        except (OSError, csv.Error) as error:
            Logger.error(f"CSV export failed: {error}")
            TempText("CSV export failed", 2.0,
                     (20, state.engine.screen.get_height() - 2 * (
                         state.engine.txt_gap + state.engine.txt_size
                     )))

    @staticmethod
    def reset_camera():
        """Reset camera to default position and zoom."""
        if state.engine.body_frame_active:
            state.engine.focus_ox = 0.0
            state.engine.focus_oy = 0.0
            state.engine.body_frame_active = False
            state.engine.focused_circle_number = None
        state.engine.camera.reset()
        TempText("Camera reset",
                1.5,
                (int((state.engine.screen.get_width() / 2) - (state.engine.font.size("Camera reset")[0] / 2)),
                state.engine.info_y - state.engine.txt_gap - state.engine.txt_size),
                line=1
                )
        Logger.info("Camera reset")

    @staticmethod
    def pan_camera(dx, dy):
        """Pan camera by offset."""
        if state.engine.body_frame_active:
            state.engine.exit_body_frame()
            Logger.info("Camera focus broken by manual pan")
        state.engine.camera.cam_x += dx
        state.engine.camera.cam_y += dy

    @staticmethod
    def save_screenshot(path: Optional[str] = None):
        """
        Save a screenshot of the current screen.

        Args:
            path (Optional[str]): file path ending with .png
        """
        from core.logger import Logger
        
        surf = state.engine.screen.copy()
        state.engine.last_screenshot_surface = surf
        state.engine.fm.create_folder("screenshots")
        if path is None:
            file_name = f"screenshot_{int(time.time())}.png"
            full_path = os.path.join(state.engine.screenshots_folder_path, file_name)
        else:
            full_path = path
        try:
            pygame.image.save(surf, full_path)
            shown = os.path.basename(full_path)
            TempText(
                text=f"Screenshot saved : {shown}",
                duration=3.0,
                dest=(
                    20,
                    state.engine.screen.get_height() - 2 * (state.engine.txt_gap + state.engine.txt_size),
                ),
            )
            Logger.info(f"Screenshot saved: {shown}")
        except (pygame.error, OSError, ValueError, TypeError) as e:
            TempText(
                text=f"Capture failed: {e}",
                duration=3.0,
                dest=(
                    20,
                    state.engine.screen.get_height() - 2 * (state.engine.txt_gap + state.engine.txt_size),
                ),
            )
            Logger.exception(f"Screenshot failed: {e}")

    @staticmethod
    def open_config_panel():
        """Open/close the configuration panel."""
        if not hasattr(state.engine, 'config_panel') or state.engine.config_panel is None:
            state.engine.config_panel = ConfigPanel(state.engine, state.engine.screen, state.engine.used_font)
        
        state.engine.config_panel.toggle()

    @staticmethod
    def toggle_focus_selected():
        """Toggle camera focus on the currently selected body."""
   
        if state.engine.body_frame_active:
            state.engine.exit_body_frame()
            TempText("Camera focus disabled", 1.5,
                    (20, state.engine.screen.get_height() - 2 * (state.engine.txt_gap + state.engine.txt_size)))
            Logger.info("Camera focus disabled")
            return

        selected = None
        for circle in state.circles:
            if circle.is_selected:
                selected = circle
                break

        if selected is None:
            TempText("No body is selected", 1.5,
                    (20, state.engine.screen.get_height() - 2 * (state.engine.txt_gap + state.engine.txt_size)))
            return

        state.engine.enter_body_frame(selected)
        TempText(f"Camera focus enabled on body {selected.number}", 1.5,
                (20, state.engine.screen.get_height() - 2 * (state.engine.txt_gap + state.engine.txt_size)))
        Logger.info(f"Camera focus enabled on body {selected.number}")

    @staticmethod
    def generate_environment(count: int = 50, temptext: bool = False):
        """
        Generate a random environment with multiple bodies.
        
        Bodies are spawned across the visible world area,
        with masses proportional to the camera zoom level.

        Args:
            count: Ignored parameter, kept for compatibility.
        """
        count = int(state.engine.random_environment_number)
        if state.engine.simulation_history.initial_time is None:
            state.engine.establish_history_baseline()
        
        # ===== CALCULATE VISIBLE WORLD AREA =====
        # Top-left corner of the screen in world coordinates
        world_x_min, world_y_min = state.engine.screen_to_world(0, 0)
        
        # Bottom-right corner of the screen in world coordinates
        world_x_max, world_y_max = state.engine.screen_to_world(
            state.engine.screen.get_width(),
            state.engine.screen.get_height()
        )
        
        # ===== CALCULATE MASS RANGE BASED ON ZOOM =====
        # The more you zoom out, the more massive the bodies must be to remain visible
        zoom_factor = state.engine.camera.scale  # 1.0 = normal, 0.1 = very zoomed out
        
        # Adjust the mass range inversely to the zoom
        # Zoom 1.0 -> normal mass
        # Zoom 0.1 -> mass ×10
        # Zoom 10.0 -> mass /10
        mass_multiplier = 1.0 / zoom_factor ** 2
        
        min_mass = state.engine.minimum_mass * mass_multiplier
        max_mass = state.engine.random_mass_field * mass_multiplier
        
        # ===== GENERATE BODIES =====
        for _ in range(count):
            # Random position in the visible world space
            rng = getattr(state.engine, "random_generator", random)
            world_x = rng.uniform(world_x_min, world_x_max)
            world_y = rng.uniform(world_y_min, world_y_max)
            
            # Random mass adapted to the zoom
            # Masse selon distribution logarithmique
            log_min = log10(min_mass)
            log_max = log10(max_mass)
            log_mass = rng.uniform(log_min, log_max)
            mass = 10 ** log_mass
            
            new = Circle(
                x=world_x,
                y=world_y,
                density=state.engine.default_density,
                mass=mass
            )
            state.circles.append(new)
        state.engine.capture_history(force=True)
        
        # ===== USER FEEDBACK =====
        if temptext:
            TempText(
                f"Generated {count} bodies (zoom: {zoom_factor:.2e}x)",
                2.0,
                (int((state.engine.screen.get_width() / 2) - 200),
                state.engine.info_y - state.engine.txt_gap - state.engine.txt_size),
                line=2
            )
        Logger.info(f"Generated {count} bodies (zoom: {zoom_factor:.2e}x)")
