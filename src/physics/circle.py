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

from core import state
import pygame
import warnings
import random
import math
from math import *
from typing import Optional
from rendering.color import Display
from core.utils import Utils
from core.i18n import translate
from core.logger import Logger
from physics.orbital_elements import orbital_elements

try:
    from math import cbrt
except ImportError:
    def cbrt(x: float) -> float:
        if x >= 0:
            return x ** (1.0 / 3.0)
        return -((-x) ** (1.0 / 3.0))


class Circle:
    """
    Represents a celestial body in the gravity simulation.
    
    Each Circle object has physical properties (mass, radius, position, velocity)
    and can interact with other bodies through gravitational forces.
    """
    def __init__(self, x, y, density, mass, body_type: str = "celestial"):
        """
        Initialize a new celestial body.
        
        Args:
            x: Initial x-coordinate position
            y: Initial y-coordinate position
            density: Density of the body (mass per unit volume)
            mass: Mass of the body (determines size and gravitational influence)
        """
        super().__init__()

        # Position tracking
        self.pos = None  # Tuple (x, y) for position
        self.full_selected_mode = False  # Selection display mode flag

        # Assign unique identifier
        state.engine.circle_number += 1
        self.number: int = state.engine.circle_number
        self.name: str = f"Body {self.number}"

        # Position coordinates (converted to float for precision)
        self.x = float(x)
        self.y = float(y)

        # Mass properties
        self.basic_mass = mass  # Original mass (before fusion)
        self.mass = self.basic_mass  # Current mass (may change after fusion)
        self.spin_angular_velocity: float = 0.0

        # Density property (mass per unit volume, kg/m^3)
        self.density = float(density)
        self.body_type = body_type
        self.is_fixed = False

        # Radius calculation from mass and density
        # Volume = mass / density
        # Volume = (4/3) * π * r³
        # Therefore: r = ((3 * mass) / (4 * π * density))^(1/3)
        if self.density > 0:
            volume = self.mass / self.density
            self.radius = cbrt((3 * volume) / (4 * pi))
        else:
            # Fallback to default calculation if density is invalid
            self.radius = cbrt(self.mass)

        self.inertia = 0.5 * self.mass * self.radius * self.radius

        # Geometric properties
        self.surface = 4 * self.radius ** 2 * pi  # Surface area of sphere
        self.volume = 4 / 3 * pi * self.radius ** 3  # Volume of sphere

        # Rendering properties
        self.rect = None  # Pygame rectangle for collision detection

        # Color based on screen mode
        if state.engine.screen_mode == "dark":
            self.color = Display.WHITE
        elif state.engine.screen_mode == "light":
            self.color = Display.BLACK

        # Selection state
        self.is_selected = False
        self.alive = True

        # Velocity components (meters per second)
        self.vx = 0.0  # Horizontal velocity, m/s
        self.vy = 0.0  # Vertical velocity, m/s

        self.ax = 0.0  # Horizontal acceleration, m/s²
        self.ay = 0.0  # Vertical acceleration, m/s²

        # Speed magnitude (total velocity)
        self.speed = sqrt(self.vx ** 2 + self.vy ** 2)  # m/s

        # Lifecycle flags
        self.suicide: bool = False  # Flag for removal after fusion

        # Previous positions for interpolation (rendering with time accumulator)
        # These store the position from the previous physics step
        # Used in draw_interpolated() to smooth rendering between physics updates
        # ==================== INTERPOLATION STATE ====================
        # Previous position
        self.prev_x = float(x)
        self.prev_y = float(y)
        
        # Previous velocities
        self.prev_vx = 0.0
        self.prev_vy = 0.0
        
        # Previous forces
        self.prev_force = [0.0, 0.0]
        
        # Previous radius
        self.prev_radius = self.radius

        # Cache for interpolated values (for recalculation avoidance)
        self._interpolated_cache = {
            'x': self.x,
            'y': self.y,
            'vx': 0.0,
            'vy': 0.0,
            'fx': 0.0,
            'fy': 0.0,
            'radius': self.radius,
            'alpha': -1.0  # -1 = invalid
        }

        # Age tracking
        self.is_born = False  # Whether body has been initialized in simulation
        self.birth_time = None  # Timestamp when body was created
        self.age = 0  # Age in simulation time
        self.simulation_time_in_pause = 0  # Time spent in paused state

        # UI positioning
        self.info_y: int = 7 * state.engine.txt_gap + 5 * state.engine.txt_size  # Y position for info display

        # Vector visualization properties
        self.vector_width = 1  # Line width for velocity vectors
        self.global_speed_vector_scale = 5e3  # in px/m/s
        self.force_vector_scale = 1.5e2  # in px/N

        # Vector colors
        self.GSV_color = Display.RED  # Global Speed Vector (total velocity)
        self.CSV_x_color = Display.GREEN  # Cardinal Speed Vector X component
        self.CSV_y_color = Display.YELLOW  # Cardinal Speed Vector Y component

        # Force tracking
        self.attract_forces: list[tuple[float, float]] = []  # List of force vectors from other bodies
        self.force: list[float] = [0.0, 0.0]  # Net force vector (x, y), in pixel variants
        self.printed_force: list[float] = [0.0, 0.0]  # Force for display (scaled to real units [Newtons])

    def schwarzschild_radius(self) -> float:
        """Return the Schwarzschild radius for this body's mass."""
        from physics.units import C_SI
        return 2.0 * state.engine.G * self.mass / (C_SI * C_SI)

    def kinetic_energy(self):
        """
        Calculate kinetic energy of the body.
        
        Formula: E = 0.5 * m * v²
        
        Returns:
            Kinetic energy in joules
        """
        return 0.5 * self.mass * (self.speed ** 2)

    def switch_selection(self):
        """Toggle selection state of the body."""
        self.is_selected = not self.is_selected

    def get_nearest(self) -> Optional[tuple[int, float]]:
        """
        Find the nearest body to this one.
        
        Calculates distance to all other bodies and returns the closest one.
        
        Returns:
            Tuple of (nearest_body_id, distance) or None if no other bodies exist
        """
        numbers = []
        distances = []

        # Calculate distance to all other bodies
        for other in state.circles:
            if other is not self:
                numbers.append(other.number)
                # Euclidean distance: sqrt((x2-x1)² + (y2-y1)²)
                distances.append(sqrt((self.y - other.y) ** 2 + (self.x - other.x) ** 2))

        # Return nearest body info if any exist
        if len(distances) != 0:
            min_distance = min(distances)
            nearest_index = distances.index(min_distance)
            return numbers[nearest_index], min_distance
        else:
            return None

    def print_global_speed_vector(self, in_terminal: bool = False, alpha: float = 1.0):
        """
        Print Global Speed Vector (total velocity vector) with camera transformation.
        
        Draws a line from the body's center showing the direction and magnitude
        of its total velocity. Its length is independent of time acceleration.

        Uses interpolated position AND velocity for smooth vector rendering.
        
        Args:
            in_terminal: If True, also print vector info to console
            alpha: Interpolation factor for smooth rendering (0 to 1)
        """
        # ===== GET INTERPOLATED STATE =====
        istate = self.get_interpolated_state(alpha)
        
        world_x = istate['x']
        world_y = istate['y']
        render_vx = istate['vx']
        render_vy = istate['vy']
        
        # ===== CONVERT TO SCREEN COORDINATES =====
        screen_x1, screen_y1 = state.engine.world_to_screen(world_x, world_y)
        
        # Calculate the end position of the vector in world coordinates
         
        effective_scale = self.global_speed_vector_scale
        world_x2 = world_x + render_vx * effective_scale
        world_y2 = world_y + render_vy * effective_scale

        # Convert to screen coordinates
        screen_x2, screen_y2 = state.engine.world_to_screen(world_x2, world_y2)

        if in_terminal:
            speed_magnitude = sqrt(render_vx ** 2 + render_vy ** 2)
            print(f"N{self.number} Vector at alpha={alpha:.3f}:")
            print(f"  World position: ({world_x:.1f}, {world_y:.1f})")
            print(f"  Screen position: ({screen_x1:.1f}, {screen_y1:.1f})")
            print(f"  Velocity: ({render_vx:.2f}, {render_vy:.2f}) m/s")

        # ===== DRAW VELOCITY VECTOR =====
        Utils.draw_line(self.GSV_color, (screen_x1, screen_y1), (screen_x2, screen_y2), self.vector_width)

        if state.engine.cardinal_vectors:
            self.print_cardinal_speed_vectors(in_terminal, alpha)

    def print_force_vector(self, in_terminal: bool = False, alpha: float = 1.0):
        """
        Print the force vector (net gravitational force).
        
        Draws a line showing the direction and magnitude of the net force
        acting on the body from all other bodies.

        Uses interpolated position AND force for smooth vector rendering.
        Works with camera transformation.
        
        Args:
            in_terminal: If True, also print vector info to console
            alpha: Interpolation factor for smooth rendering (0 to 1)
        """
        # ===== GET INTERPOLATED STATE =====
        istate = self.get_interpolated_state(alpha)
        
        world_x = istate['x']
        world_y = istate['y']
        render_fx = istate['fx']  # <- Interpolated Force
        render_fy = istate['fy']  # <- Interpolated Force

        # ===== CALCULATE FORCE MAGNITUDE =====
        force_magnitude = sqrt(self.force[0] ** 2 + self.force[1] ** 2)
        
        # Early exit if no force
        if force_magnitude < 1e-10:
            return
        
        # ===== CALCULATE UNIT VECTOR (DIRECTION) =====
        unit_x = render_fx / force_magnitude
        unit_y = render_fy / force_magnitude
        
        # ===== SCALE VECTOR FOR VISIBILITY =====
        # Use logarithmic scaling for very large/small forces
        # This compresses the range while preserving direction
        
        # Logarithmic scaling: log10(force) gives better visibility
        # Add 1 to avoid log(0), multiply by scale factors
        visual_length = log10(force_magnitude + 1) * state.engine.vector_scale * self.force_vector_scale
        
        # ===== CALCULATE END POINT IN WORLD COORDINATES =====
        vector_x = unit_x * visual_length
        vector_y = unit_y * visual_length
        world_end_x = world_x + vector_x
        world_end_y = world_y + vector_y
        
        # ===== CONVERT TO SCREEN COORDINATES =====
        screen_x1, screen_y1 = state.engine.world_to_screen(world_x, world_y)
        screen_x2, screen_y2 = state.engine.world_to_screen(world_end_x, world_end_y)

        if in_terminal:
            angle_deg = atan2(render_fy, render_fx) * 180 / pi
            print(f"N{self.number} Force at alpha={alpha:.3f}:")
            print(f"  World position: ({world_x:.1f}, {world_y:.1f})")
            print(f"  Screen position: ({screen_x1:.1f}, {screen_y1:.1f})")
            print(f"  Force: ({render_fx:.2e}, {render_fy:.2e}) N")
            print(f"  Magnitude: {force_magnitude:.2e} N")
            print(f"  Angle: {angle_deg:.1f}°")
            print(f"  Visual length: {visual_length:.1f} px")
        
        # ===== DRAW FORCE VECTOR =====
        Utils.draw_line(Display.SP_BLUE, (screen_x1, screen_y1), (screen_x2, screen_y2))

    def print_cardinal_speed_vectors(self, in_terminal: bool = False, alpha: float = 1.0):
        """
        Print Cardinal Speed Vectors (X and Y components separately).
        
        Draws two lines showing horizontal (X) and vertical (Y) velocity
        components independently. X component in green, Y component in yellow.

        Uses interpolated position and velocity.
        Works with camera transformation.
        
        Args:
            in_terminal: If True, also print vector info to console
            alpha: Interpolation factor for smooth rendering (0 to 1)
        """
        # ===== GET INTERPOLATED STATE =====
        istate = self.get_interpolated_state(alpha)
        
        world_x = istate['x']
        world_y = istate['y']
        render_vx = istate['vx']
        render_vy = istate['vy']

        # ===== CALCULATE VECTOR ENDPOINTS IN WORLD COORDINATES =====
        effective_scale = self.global_speed_vector_scale

        # X component (horizontal)
        world_x1 = world_x
        world_x2 = world_x + render_vx * effective_scale
        
        # Y component (vertical)
        world_y1 = world_y
        world_y2 = world_y + render_vy * effective_scale
        
        # ===== CONVERT TO SCREEN COORDINATES =====
        # For X component (horizontal line)
        screen_x1, screen_y1 = state.engine.world_to_screen(world_x1, world_y)
        screen_x2, screen_y2 = state.engine.world_to_screen(world_x2, world_y)
        
        # For Y component (vertical line)
        screen_x3, screen_y3 = state.engine.world_to_screen(world_x, world_y1)
        screen_x4, screen_y4 = state.engine.world_to_screen(world_x, world_y2)

        if in_terminal:
            print(f"N{self.number} Cardinal vectors at alpha={alpha:.3f}:")
            print(f"  World position: ({world_x:.1f}, {world_y:.1f})")
            print(f"  Screen position: ({screen_x1:.1f}, {screen_y1:.1f})")
            print(f"  Vx: {render_vx:.2f} m/s")
            print(f"  Vy: {render_vy:.2f} m/s")

        # ===== DRAW X COMPONENT (GREEN HORIZONTAL LINE) =====
        Utils.draw_line(self.CSV_x_color, (screen_x1, screen_y1), (screen_x2, screen_y2), self.vector_width)
        
        # ===== DRAW Y COMPONENT (YELLOW VERTICAL LINE) =====
        Utils.draw_line(self.CSV_y_color, (screen_x3, screen_y3), (screen_x4, screen_y4), self.vector_width)

    def print_info(self, y: int):
        """
        Display detailed information panel for the selected body.
        
        Shows physical properties, position, velocity, forces, and relationships
        to other bodies.
        
        Args:
            y: Y-coordinate for the info panel top position
        """
        rows = [(f"Name : {translate(self.name)}", 0)]
        age_years = self.age / 31_557_600
        if age_years < 2:
            text = f"Age : {round(age_years * 1000) / 1000} Earth year"
        else:
            text = f"Age : {round(age_years * 1000) / 1000} Earth years"
        rows.append((text, 2))
        rows.extend((
            (f"Mass : {self.mass:.2e} kg ({self.mass / 5.972e24:.2e} EM)", 3),
            (f"Radius : {self.radius:.3e} m", 4),
            (f"Volume : {self.volume:.2e} m³", 5),
            (f"Density : {self.density:.2e} kg/m³", 6),
            (f"Kinetic energy : {self.kinetic_energy():.2e} J", 8),
        ))

        force_magnitude = sqrt(
            self.printed_force[0] ** 2 + self.printed_force[1] ** 2
        )
        rows.extend((
            (f"Force applied : {force_magnitude:.2e} N", 9),
            (f"Velocity : {self.speed:.2e} m/s", 10),
            (f"Coordinates : {int(self.x) / 1000}; {int(self.y) / 1000}", 11),
        ))

        reference = max(
            (circle for circle in state.circles if circle is not self),
            key=lambda circle: circle.mass,
            default=None,
        )
        if reference is not None:
            elements = orbital_elements(
                self, reference,
                state.engine.G * (self.mass + reference.mass),
            )
            if math.isfinite(elements["semi_major_axis"]):
                text = (
                    f"Orbit : e={elements['eccentricity']:.3e}, "
                    f"a={elements['semi_major_axis']:.3e} m "
                    f"({elements['class']})"
                )
            else:
                text = f"Orbit : e={elements['eccentricity']:.3e} ({elements['class']})"
            rows.append((text, 12))

        nearest_tuple = self.get_nearest()
        if nearest_tuple is not None:
            text = f"Nearest body : n°{nearest_tuple[0]} → {round(nearest_tuple[1]):.2e} m"
        else:
            text = "Nearest body : None"
        rows.extend(((text, 13), (f"ID : {self.number}", 1)))

        engine = state.engine
        line_step = engine.txt_gap + engine.txt_size
        name_top = max(
            0,
            min(
                y - 20,
                engine.screen.get_height() - max(engine.font.get_linesize(), 1),
            ),
        )
        separator_gap = int(
            8 * engine.scale_coefficient + engine.txt_size / 2 + 4
        )
        separator_rect = pygame.Rect(
            20, max(0, name_top - separator_gap), 340, 5
        )
        offset = Utils.find_text_block_offset(
            rows, 20, y - 20, (separator_rect,)
        )

        def write_info(text, line):
            return Utils.write_screen(
                text, (20, y - 20 + offset), Display.BLUE, line,
                avoid_overlaps=False,
            )

        name_rect = write_info(rows[0][0], rows[0][1])
        if name_rect is not None:
            separator_y = max(0, name_rect.top - separator_gap)
            pygame.draw.rect(
                state.engine.screen,
                Display.BLUE,
                (name_rect.left, separator_y, 340, 5),
            )

        for text, line in rows[1:]:
            write_info(text, line)

    def prepare_name_label(self, screen, alpha: float = 1.0):
        """Return the rendered name and its preferred on-screen rectangle."""
        if not self.name or self.name == f"Body {self.number}":
            return None

        engine = state.engine
        position = self.get_interpolated_state(alpha)
        screen_x, screen_y = engine.world_to_screen(position["x"], position["y"])
        screen_radius = position["radius"] * engine.camera.scale
        if not all(math.isfinite(value) for value in (
            screen_x, screen_y, screen_radius,
        )):
            return None
        name = translate(self.name)
        if engine.font.size(name)[0] > screen.get_width():
            while name and engine.font.size(name + "...")[0] > screen.get_width():
                name = name[:-1]
            name += "..."
        label = engine.font.render(name, True, (
            Display.WHITE if engine.screen_mode == "dark" else Display.BLACK
        ))
        x = max(
            0,
            min(
                round(screen_x - label.get_width() / 2),
                screen.get_width() - label.get_width(),
            ),
        )
        max_y = max(0, screen.get_rect().height - label.get_height())
        y = max(
            0,
            min(
                round(screen_y - screen_radius - label.get_height() - 4),
                max_y,
            ),
        )
        return label, label.get_rect(topleft=(x, y))

    def draw_name_label(
        self, screen, alpha: float = 1.0, allow_reposition: bool = False,
        avoid_rects=(), prepared=None,
    ) -> None:
        """Draw a translated name, optionally moving it around smaller bodies."""
        prepared = prepared or self.prepare_name_label(screen, alpha)
        if prepared is None:
            return
        label, preferred_rect = prepared
        half_width = label.get_width() // 2 + 4
        line_height = label.get_height() + 4
        offsets = (
            (0, 0), (half_width, 0), (-half_width, 0),
            (0, -line_height), (half_width, -line_height),
            (-half_width, -line_height), (0, line_height),
            (half_width, line_height), (-half_width, line_height),
            (2 * half_width, 0), (-2 * half_width, 0),
        )
        screen_rect = screen.get_rect()
        candidate_offsets = offsets if allow_reposition else ((0, 0),)
        candidates = [
            preferred_rect.move(offset_x, offset_y).clamp(screen_rect)
            for offset_x, offset_y in candidate_offsets
        ]

        for label_rect in candidates:
            if any(label_rect.colliderect(rect) for rect in avoid_rects):
                continue
            if Utils.reserve_text_rect(label_rect):
                screen.blit(label, label_rect)
                return

    def reset_force_list(self):
        """Clear the list of gravitational forces from other bodies."""
        self.attract_forces = []

    def get_interpolated_state(self, alpha):
        """
        Calculate interpolated state for smooth rendering.
        
        Uses linear interpolation (PRECISE mode) for all properties.
        Results are cached to avoid recalculation within the same frame.
        
        Args:
            alpha: Interpolation factor (0.0 to 1.0)
                0.0 = exactly at previous physics state
                1.0 = exactly at current physics state
        
        Returns:
            dict: Interpolated state with keys:
                'x', 'y', 'vx', 'vy', 'fx', 'fy'
        """
        # Check cache validity
        if abs(self._interpolated_cache['alpha'] - alpha) < 1e-6:
            # Cache is valid for this alpha, return it
            return self._interpolated_cache
        
        # Calculate interpolated state (linear interpolation)
        istate = {
            # Position interpolation
            'x': self.prev_x + (self.x - self.prev_x) * alpha,
            'y': self.prev_y + (self.y - self.prev_y) * alpha,
            
            # Velocity interpolation
            'vx': self.prev_vx + (self.vx - self.prev_vx) * alpha,
            'vy': self.prev_vy + (self.vy - self.prev_vy) * alpha,
            
            # Force interpolation
            'fx': self.prev_force[0] + (self.force[0] - self.prev_force[0]) * alpha,
            'fy': self.prev_force[1] + (self.force[1] - self.prev_force[1]) * alpha,
            
            # Radius interpolation
            'radius': self.prev_radius + (self.radius - self.prev_radius) * alpha,

            # Store alpha for cache validation
            'alpha': alpha
        }
        
        # Update cache
        self._interpolated_cache = istate
        
        return istate

    def attract(self, other) -> tuple[float, float]:
        """
        Calculate gravitational attraction force with another body.
        
        Uses Newton's law of universal gravitation:
        F = G * (m1 * m2) / r²
        
        Args:
            other: The other Circle object to calculate attraction with
        
        Returns:
            Tuple (fx, fy) representing force components in x and y directions
        """
        # Calculate distance components
        dx = other.x - float(self.x)
        dy = other.y - float(self.y)

        eps = float(getattr(state.engine, "gravitational_softening", 0.0))
        distance2 = dx * dx + dy * dy + eps * eps
        distance_soft = sqrt(distance2)
        inv_r3 = 1.0 / (distance_soft * distance2)
        force_scale = state.engine.gravity * self.mass * other.mass * inv_r3
        fx = force_scale * dx
        fy = force_scale * dy

        # Apply reversed gravity if enabled (repulsion instead of attraction)
        if state.engine.reversed_gravity:
            fx *= -1
            fy *= -1

        return fx, fy

    def physics_update(self, dt):
        """
        Physics update with fixed timestep.
        
        CRITICAL: Save previous state BEFORE any modifications
        for interpolation in rendering.
        
        Args:
            dt: Fixed physics timestep (always engine.physics_timestep)
        """
        # ===== SAVE PREVIOUS STATE FOR INTERPOLATION =====
        # This MUST be done BEFORE any state changes
        self.prev_x = self.x
        self.prev_y = self.y
        self.prev_vx = self.vx
        self.prev_vy = self.vy
        self.prev_force = self.force.copy()  # .copy() important!
        self.prev_radius = self.radius
        
        # Invalidate interpolation cache
        self._interpolated_cache['alpha'] = -1.0
        
        # ===== CALCULATE NET FORCE =====
        # Calculate net force from all gravitational interactions
        self.force = [0.0, 0.0]
        for f in self.attract_forces:
            self.force[0] += f[0]
            self.force[1] += f[1]
        
        # ===== UPDATE PHYSICS =====
        self.ax = self.force[0] / self.mass  # m/s²
        self.ay = self.force[1] / self.mass

        dt_sim = dt
        if not all(isfinite(value) for value in (self.x, self.y, self.vx, self.vy)):
            state.engine.is_paused = True
            Logger.error("Non-finite body state detected; simulation paused.")
            return
        if self.is_fixed:
            self.vx = self.vy = 0.0
            self.speed = 0.0
            self.pos = (self.x, self.y)
            return
        self.vx += self.ax * dt_sim  # m/s += m/s² × s
        self.vy += self.ay * dt_sim
        
        # Update position based on velocity
        self.x += self.vx * dt_sim  # m/s × s = m
        self.y += self.vy * dt_sim  # m/s × s = m

        # Calculate speed magnitude
        self.speed = sqrt(self.vx ** 2 + self.vy ** 2)  # m/s
        
        # Calculate force for display (converted to real-world units)
        self.printed_force = [0.0, 0.0]
        for f in self.attract_forces:
            self.printed_force[0] += f[0] / state.engine.gravity * state.engine.G
            self.printed_force[1] += f[1] / state.engine.gravity * state.engine.G
        
        # ===== INITIALIZATION =====
        # Initialize body on first update
        if not self.is_born and self.alive:
            self.birth_time = state.engine.net_simulation_time()
            
            # Apply random initial velocity if random mode enabled
            if state.engine.random_mode:
                # Total energy = energy per kg × mass
                total_energy = state.engine.random_energy_per_kg * self.mass

                # Maximum velocity based on E = 0.5 * m * v²
                max_velocity = sqrt(2 * total_energy / self.mass)
                
                rng = getattr(state.engine, "random_generator", random)
                self.vx = rng.uniform(-max_velocity, max_velocity)
                self.vy = rng.uniform(-max_velocity, max_velocity)
            
            self.is_born = True
        
        # Update age (time since birth, excluding pause time)
        if self.birth_time is not None:
            self.age = state.engine.net_simulation_time() - self.birth_time
        
        # ===== UPDATE GEOMETRIC PROPERTIES =====
        self.surface = 4 * self.radius ** 2 * pi
        self.volume = 4 / 3 * pi * self.radius ** 3
        
        # Deselect if body is removed from simulation
        if not self.alive:
            self.is_selected = False
        
        # Update position tuple
        self.pos = (self.x, self.y)

    def draw_interpolated(self, screen, alpha, interpolate_radius: bool = True):
        """
        Draw body with interpolated position for smooth rendering.
        
        Uses linear interpolation between previous and current states
        for all visual properties (position, radius).
        
        Args:
            interpolate_radius: If radius must be interpolated or not
            screen: Pygame screen surface
            alpha: Interpolation factor (0 = previous state, 1 = current state)
        """
        # Interpolate position between previous and current
        # This makes movement appear smooth even with fixed physics timestep
        # ===== GET INTERPOLATED STATE =====
        istate = self.get_interpolated_state(alpha)

        world_x = istate['x']
        world_y = istate['y']
        world_radius = istate['radius']

        screen_x, screen_y = state.engine.world_to_screen(world_x, world_y)

        if interpolate_radius:
            screen_radius = world_radius * state.engine.camera.scale
        else:
            screen_radius = self.radius * state.engine.camera.scale

        sw, sh = screen.get_width(), screen.get_height()
        diagonal = sqrt(sw ** 2 + sh ** 2)

        # ===== GEOMETRIC RECTIFICATION THRESHOLD =====
        # Beyond this radius, the deviation between the real arc and a straight
        # line is less than 1 pixel across the whole screen diagonal: curvature
        # is visually indistinguishable. Switch to a simplified rendering
        # (plane/line) rather than trying to draw a circle whose radius
        # exceeds the capabilities of pygame.draw.circle anyway.
        straight_line_threshold = (diagonal ** 2) / 8.0

        if screen_radius > straight_line_threshold:
            self._draw_as_flat_surface(screen, screen_x, screen_y, screen_radius)
            return
        visible_radius = max(1, int(screen_radius))
        
        # ===== SECURITY CHECKS =====
        if not isinstance(world_x, (int, float)):
            world_x = self.x
            warnings.warn(f"WARNING: Circle {self.number} had invalid x coordinate")
        
        if not isinstance(world_y, (int, float)):
            world_y = self.y
            warnings.warn(f"WARNING: Circle {self.number} had invalid y coordinate")
        
        if interpolate_radius:
            if not isinstance(world_radius, (int, float)):
                world_radius = self.radius
                warnings.warn(f"WARNING: Circle {self.number} had invalid radius")
        # ===========================
        
        # ===== CULLING (OPTIMIZATION) =====
        # Do not draw if out of screen (with margin)
        margin = visible_radius + 10
        if (screen_x < -margin or screen_x > screen.get_width() + margin or
            screen_y < -margin or screen_y > screen.get_height() + margin):
            return  # Out of screen, don't draw
            
        # ===== SELECTION HIGHLIGHTING =====
        if self.full_selected_mode:
            if self.is_selected:
                self.color = Display.DUCKY_GREEN
            else:
                if state.engine.screen_mode == "dark":
                    self.color = Display.WHITE
                elif state.engine.screen_mode == "light":
                    self.color = Display.BLACK
        else:
            if self.is_selected:
                if visible_radius <= 4:
                    pygame.draw.circle(screen, Display.DUCKY_GREEN, 
                                    (int(screen_x), int(screen_y)),
                                    visible_radius + 2)
                elif visible_radius <= 20:
                    pygame.draw.circle(screen, Display.DUCKY_GREEN, 
                                    (int(screen_x), int(screen_y)),
                                    visible_radius + visible_radius // 4 + 1)
                else:
                    pygame.draw.circle(screen, Display.DUCKY_GREEN, 
                                    (int(screen_x), int(screen_y)),
                                    visible_radius + 5)
        
        # ===== DRAW SHADOW/OUTLINE =====
        if not self.is_selected:
            if visible_radius <= 4:
                pygame.draw.circle(screen, Display.DARK_GREY, 
                                (int(screen_x), int(screen_y)), 
                                visible_radius + 1)
            elif visible_radius <= 20:
                pygame.draw.circle(screen, Display.DARK_GREY, 
                                (int(screen_x), int(screen_y)),
                                visible_radius + visible_radius // 5)
            else:
                pygame.draw.circle(screen, Display.DARK_GREY, 
                                (int(screen_x), int(screen_y)), 
                                visible_radius + 3)
        
        # ===== DRAW MAIN BODY CIRCLE =====
        self.rect = pygame.draw.circle(screen, self.color, 
                                    (int(screen_x), int(screen_y)), 
                                    visible_radius)

    def _draw_as_flat_surface(self, screen, cx, cy, radius):
        """
        Simplified rendering for extreme apparent radius: the body's edge
        at this scale is indistinguishable from a straight line. Faithfully
        reproduces the same color/selection/shadow logic as draw_interpolated,
        replacing each circle with a half-plane at equivalent distance
        from the center.
        """
        sw, sh = screen.get_width(), screen.get_height()

        screen_center_x, screen_center_y = sw / 2, sh / 2
        dx = screen_center_x - cx
        dy = screen_center_y - cy
        dist = sqrt(dx * dx + dy * dy)

        # Threshold in pixels: below this, the direction has no more stable
        # visual sense (body almost centered on the screen) — avoids erratic
        # sign due to floating-point noise.
        STABLE_DIRECTION_THRESHOLD = 2.0

        if dist < STABLE_DIRECTION_THRESHOLD:
            ux, uy = 0.0, 0.0
        else:
            ux, uy = dx / dist, dy / dist

        # ===== SELECTION HIGHLIGHTING (same logic as draw_interpolated) =====
        if self.full_selected_mode:
            if self.is_selected:
                self.color = Display.DUCKY_GREEN
            else:
                if state.engine.screen_mode == "dark":
                    self.color = Display.WHITE
                elif state.engine.screen_mode == "light":
                    self.color = Display.BLACK
        else:
            if self.is_selected:
                if radius <= 4:
                    offset = 2
                elif radius <= 20:
                    offset = radius // 4 + 1
                else:
                    offset = 5
                self._draw_flat_offset(screen, cx, cy, ux, uy, radius + offset, Display.DUCKY_GREEN)

        # ===== DRAW SHADOW/OUTLINE (same logic as draw_interpolated) =====
        if not self.is_selected:
            if radius <= 4:
                offset = 1
            elif radius <= 20:
                offset = radius // 5
            else:
                offset = 3
            self._draw_flat_offset(screen, cx, cy, ux, uy, radius + offset, Display.DARK_GREY)

        # ===== DRAW MAIN BODY (above, at true radius) =====
        self._draw_flat_offset(screen, cx, cy, ux, uy, radius, self._current_body_color())

        self.rect = screen.get_rect()


    def _draw_flat_offset(self, screen, cx, cy, ux, uy, threshold, color):
        """
        Draws the INTERIOR half-plane of the body: the area between the body's
        center and the tangent line at distance `threshold`, in the direction
        (ux, uy). The fill must extend TOWARD the center of the body
        (direction -ux), not the opposite — the interior of a sphere is on
        its center's side, not the screen's.
        """
        if ux == 0.0 and uy == 0.0:
            # Indefinite direction (body nearly centered on the screen, dist near
            # zero): at this scale, the whole screen is inside the body,
            # so fill it, rather than risking a degenerate polygon
            # that would draw nothing.
            fill_color = color.rgb if hasattr(color, "rgb") else color
            screen.fill(fill_color)
            return

        sw, sh = screen.get_width(), screen.get_height()
        edge_x = cx + ux * threshold
        edge_y = cy + uy * threshold

        perp_x, perp_y = -uy, ux
        extent = 2 * sqrt(sw ** 2 + sh ** 2)

        p1 = (edge_x + perp_x * extent, edge_y + perp_y * extent)
        p2 = (edge_x - perp_x * extent, edge_y - perp_y * extent)
        p3 = (p2[0] - ux * extent, p2[1] - uy * extent)
        p4 = (p1[0] - ux * extent, p1[1] - uy * extent)

        pygame.draw.polygon(screen, color, [p1, p2, p3, p4])


    def _current_body_color(self):
        """Main body color (handles case where full_selected_mode was already applied upstream)."""
        return self.color

    def _color_tuple(self):
        """Normalize self.color (Color object or tuple) to RGB tuple for pygame."""
        return self.color.rgb if hasattr(self.color, "rgb") else self.color

    def _will_collide_continuous(self, other, dt_sim: float) -> bool:
        """
        Continuous collision detection (CCD) over one time step.

        Approximations:
        - Relative velocity is assumed constant during the step.
        - Radius is assumed constant during the step.
        """
        # Relative position at the start of the step
        dx = other.x - self.x
        dy = other.y - self.y

        # Collision radius (sum of radii)
        R = self.radius + other.radius

        # If already overlapping, we're colliding
        if dx * dx + dy * dy <= R * R:
            return True

        # Relative displacement over dt_sim
        dvx = (other.vx - self.vx) * dt_sim
        dvy = (other.vy - self.vy) * dt_sim

        # Quadratic in parameter t ∈ [0,1]: |p + v t| = R
        a = dvx * dvx + dvy * dvy
        if a < 1e-20:
            # No meaningful relative motion
            return False

        b = 2.0 * (dx * dvx + dy * dvy)
        c = dx * dx + dy * dy - R * R

        disc = b * b - 4.0 * a * c
        if disc < 0.0:
            return False

        sqrt_disc = sqrt(disc)
        t1 = (-b - sqrt_disc) / (2.0 * a)
        t2 = (-b + sqrt_disc) / (2.0 * a)

        # Collide if one of the roots falls in [0,1]
        return (0.0 <= t1 <= 1.0) or (0.0 <= t2 <= 1.0)

    def _will_collide_accelerated(self, other, dt_sim: float) -> bool:
        """Quadratic trajectory test using relative acceleration."""
        dx = other.x - self.x
        dy = other.y - self.y
        R = self.radius + other.radius
        if dx * dx + dy * dy <= R * R:
            return True

        dvx = (other.vx - self.vx) * dt_sim
        dvy = (other.vy - self.vy) * dt_sim
        dax = 0.5 * (other.ax - self.ax) * dt_sim * dt_sim
        day = 0.5 * (other.ay - self.ay) * dt_sim * dt_sim

        samples = 16
        for i in range(samples + 1):
            t = i / samples
            sx = dx + dvx * t + dax * t * t
            sy = dy + dvy * t + day * t * t
            if sx * sx + sy * sy <= R * R:
                return True
        return False

    def update_fusion(self, other, dt_sim: float):
        """
        Check and perform fusion when bodies overlap now or cross during this step.
        """
        if self.suicide or other.suicide:
            return
        model = getattr(state.engine, "collision_model", "fusion")
        restitution = float(getattr(state.engine, "collision_restitution", 0.5))

        dx_real = other.x - self.x
        dy_real = other.y - self.y
        distance_real = sqrt(dx_real**2 + dy_real**2)
        physical_collision = distance_real <= (self.radius + other.radius)
        if not physical_collision:
            if getattr(state.engine, "accelerated_ccd", False):
                physical_collision = self._will_collide_accelerated(other, dt_sim)
            else:
                physical_collision = self._will_collide_continuous(other, dt_sim)
        if not physical_collision:
            return

        if model == "rebound" or not state.engine.fusions:
            distance = max(distance_real, 1e-12)
            nx = dx_real / distance
            ny = dy_real / distance
            dvx = self.vx - other.vx
            dvy = self.vy - other.vy
            normal_speed = dvx * nx + dvy * ny
            if normal_speed <= 0.0:
                return
            inverse_m1 = 1.0 / max(self.mass, 1e-300)
            inverse_m2 = 1.0 / max(other.mass, 1e-300)
            impulse = -(1.0 + restitution) * normal_speed / (inverse_m1 + inverse_m2)
            self.vx += impulse * nx * inverse_m1
            self.vy += impulse * ny * inverse_m1
            other.vx -= impulse * nx * inverse_m2
            other.vy -= impulse * ny * inverse_m2
            self.speed = sqrt(self.vx ** 2 + self.vy ** 2)
            other.speed = sqrt(other.vx ** 2 + other.vy ** 2)
            return

        if self.mass < other.mass:
            return  # Only the heavier body can absorb
        if self.mass == other.mass and getattr(self, "number", 0) < getattr(other, "number", 0):
            return

        if physical_collision:
            self.fusion(other)

    def fusion(self, other):
        """
        Merge two bodies, conserving momentum and mass.
        
        The larger body absorbs the smaller one. Position and velocity
        are calculated using center of mass and momentum conservation.
        
        IMPORTANT: Saves radius BEFORE fusion for smooth interpolation.
        
        Args:
            other: The other Circle object to merge with (will be destroyed)
        """
        # ===== SAVE CURRENT RADIUS BEFORE FUSION =====
        # This ensures smooth interpolation when radius suddenly increases
        self.prev_radius = self.radius

        m_self, m_other = self.mass, other.mass
        d_self, d_other = self.density, other.density
        old_x, old_y = self.x, self.y
        old_vx, old_vy = self.vx, self.vy
        other_x, other_y = other.x, other.y
        other_vx, other_vy = other.vx, other.vy
        old_spin = getattr(self, "spin_angular_velocity", 0.0)
        other_spin = getattr(other, "spin_angular_velocity", 0.0)
        old_inertia = getattr(self, "inertia", 0.5 * m_self * self.radius ** 2)
        other_inertia = getattr(other, "inertia", 0.5 * m_other * other.radius ** 2)
        total_angular_momentum = (
            m_self * (old_x * old_vy - old_y * old_vx)
            + m_other * (other_x * other_vy - other_y * other_vx)
            + old_inertia * old_spin
            + other_inertia * other_spin
        )

        # ===== CALCULATE TOTAL MASS =====
        total_mass = m_self + m_other
        
        # ===== CALCULATE NEW POSITION (CENTER OF MASS) =====
        # COM = (m1*r1 + m2*r2) / (m1 + m2)
        self.x = (self.x * m_self + other.x * m_other) / total_mass
        self.y = (self.y * m_self + other.y * m_other) / total_mass

        # ===== CALCULATE NEW VELOCITY (MOMENTUM CONSERVATION) =====
        # p = m*v, so v_new = (p1 + p2) / (m1 + m2)
        self.vx = (self.vx * m_self + other.vx * m_other) / total_mass
        self.vy = (self.vy * m_self + other.vy * m_other) / total_mass

        # ===== UPDATE MASS =====
        self.mass = total_mass

        # ===== DENSITY (volume additive: V_fus = V1 + V2) =====
        if d_self > 0 and d_other > 0:
            self.density = total_mass / (m_self / d_self + m_other / d_other)
        elif d_other > 0:
            self.density = d_other
        elif d_self > 0:
            self.density = d_self

        # ===== RECALCULATE RADIUS FROM NEW MASS (using density) =====
        if self.density > 0:
            volume = self.mass / self.density
            self.radius = ((3 * volume) / (4 * pi)) ** (1 / 3)
        else:
            # Fallback to default calculation if density is invalid
            self.radius = self.mass ** (1 / 3)

        self.inertia = 0.5 * self.mass * self.radius ** 2
        orbital_after_fusion = self.mass * (self.x * self.vy - self.y * self.vx)
        spin_momentum = total_angular_momentum - orbital_after_fusion
        self.spin_angular_velocity = spin_momentum / max(self.inertia, 1e-300)
        
        # Note: prev_radius is already saved, so interpolation will smoothly
        # transition from old radius to new radius over next few frames

        # ===== MARK OTHER BODY FOR REMOVAL =====
        other.alive = False
        other.suicide = True

        # ===== INVALIDATE INTERPOLATION CACHE =====
        self._interpolated_cache['alpha'] = -1.0

        #Logger.info(f"Circle {self.number} fused with circle {other.number}")

    def is_colliding_with(self, other) -> bool:
        """
        Check if this body is colliding with another body.
        
        Collision is detected when the distance between centers is less than
        the sum of their radii (bodies are overlapping).
        
        Args:
            other: The other Circle object to check collision with
        
        Returns:
            True if bodies are colliding, False otherwise
        """
        # Calculate distance between centers
        dx = other.x - self.x
        dy = other.y - self.y
        distance = sqrt((dx ** 2) + (dy ** 2))

        # Collision if distance < sum of radii
        return distance < self.radius + other.radius
