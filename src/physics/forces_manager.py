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

import numpy as np
from physics.quadtree import build_quadtree
from core import state


def compute_forces(circles, G, reversed_gravity, n_threshold, method_state,
                    hysteresis=100, barnes_hut_theta=0.5, force_barnes_hut=False):
    n = len(circles)
    if n == 0:
        return
    if n == 1:
        circles[0].attract_forces.clear()
        circles[0].attract_forces.append((0.0, 0.0))
        return

    if force_barnes_hut:
        use_bh = True
    elif method_state['last'] == 'numpy':
        use_bh = n > n_threshold + hysteresis
    else:
        use_bh = n > n_threshold - hysteresis

    method_state['last'] = 'barnes_hut' if use_bh else 'numpy'

    if use_bh:
        tree = build_quadtree(circles)
        for circle in circles:
            circle.attract_forces.clear()
            fx, fy = tree.compute_force(circle, barnes_hut_theta, G, reversed_gravity)
            circle.attract_forces.append((fx, fy))
    else:
        compute_forces_vectorized(circles, G, reversed_gravity)


def compute_forces_vectorized(circles, G, reversed_gravity):
    """
    Calculates gravitational forces for all bodies using O(n²) vectorized operations.
    Directly fills each circle's attract_forces list.
    """
    n = len(circles)
    if n == 0:
        return
    if n == 1:
        circles[0].attract_forces.clear()
        circles[0].attract_forces.append((0.0, 0.0))
        return

    x = np.array([c.x for c in circles], dtype=float)
    y = np.array([c.y for c in circles], dtype=float)
    mass = np.array([c.mass for c in circles], dtype=float)

    i_idx, j_idx = np.triu_indices(n, k=1)
    dx = x[j_idx] - x[i_idx]
    dy = y[j_idx] - y[i_idx]
    eps = float(getattr(state.engine, "gravitational_softening", 0.0))
    dist2 = dx * dx + dy * dy + eps * eps
    dist = np.sqrt(dist2)
    inv_r3 = 1.0 / (dist * dist2)
    sign = -1.0 if reversed_gravity else 1.0
    force_scale = sign * G * mass[i_idx] * mass[j_idx] * inv_r3
    fx_ij = force_scale * dx
    fy_ij = force_scale * dy

    fx_total = np.zeros(n, dtype=float)
    fy_total = np.zeros(n, dtype=float)
    np.add.at(fx_total, i_idx, fx_ij)
    np.add.at(fy_total, i_idx, fy_ij)
    np.add.at(fx_total, j_idx, -fx_ij)
    np.add.at(fy_total, j_idx, -fy_ij)

    for i, circle in enumerate(circles):
        circle.attract_forces.clear()
        circle.attract_forces.append((float(fx_total[i]), float(fy_total[i])))
        