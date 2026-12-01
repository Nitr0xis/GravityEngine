# GravityEngine

*N-body gravitational simulator built with Python and Pygame.*

**v3.13.0** — *Educational Edition*

**Author:** Nils DONTOT
**Repository:** [github.com/Nitr0xis/GravityEngine](https://github.com/Nitr0xis/GravityEngine)
**Contact:** nils.dontot.pro@gmail.com

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)
[![Pygame](https://img.shields.io/badge/pygame-2.0+-green.svg)](https://www.pygame.org/)
[![GitHub](https://img.shields.io/badge/GitHub-Nitr0xis-181717?logo=github)](https://github.com/Nitr0xis)

---

I am 15 years old and passionate about space and physics. In mid-2025, I decided to create a gravity simulator with Python. This is the result of my work. Feel free to submit pull requests if you identify potential improvements or optimization opportunities. I am constantly improving it, and I hope you like it.

---

## Table of Contents

- [Overview](#overview)
- [Current Features](#current-features)
- [Installation](#installation)
- [Building Executables](#building-executables)
- [Controls](#controls)
- [Configuration Panel](#configuration-panel)
- [Physics](#physics)
- [Architecture](#architecture)
- [Educational Use](#educational-use)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

GravityEngine is an interactive N-body gravitational simulation. Create celestial bodies, watch them orbit, collide, and merge under Newtonian gravity, in real time.

<p align="center"><img src="previews/preview_1.png" width="80%" alt="Multiple bodies with velocity/force vectors"></p>

Key features:

- Pygame configuration panel with real-time parameter adjustment
- Gravitational lensing grid (visual, Newtonian-inspired)
- Fixed simulated timestep, independent of render FPS and playback speed
- Optional interpolated rendering for smooth motion
- Zoom-adaptive body generation, complete camera system (pan/zoom/reset)
- Body-centered **focus mode** (visual reference frame, world coordinates unchanged)
- Select and focus a body by entering its number in the configuration panel
- Delayed, contextual help boxes for configuration controls
- Classroom presets, including a 2D Solar System with ten named comets
- Bounded undo/redo history, scrolling diagnostics graph, field heatmap and orbit tools
- Satellite-aware Kepler ellipses, using a local parent when the orbit fits within its Hill sphere
- Cross-platform file manager (dev + exe)
- Rotating file logger for crash diagnostics
- High-DPI-aware rendering and UI scaling

---

## Current Features

The configuration panel provides contextual help and direct body selection:

- Hover over a supported control for half a second to display a help box describing its action.
- Enter a body's number in the **Body Selection** section to select and focus it.
- Invalid or empty body numbers display an error below the input field.
- Fast-body collision checks account for movement during each physics step.
- The default startup preset is the complete Solar System scenario. Its comet orbits are simplified 2D projections, not ephemerides.

---

## Installation

**Prerequisites:** Python 3.13+, pip

```bash
python -m pip install .
```

**From source:**

```bash
git clone https://github.com/Nitr0xis/GravityEngine.git
cd GravityEngine
python src/run.py
```

**Pre-built binary (Windows):** download `GravityEngine.exe` from [Releases](https://github.com/Nitr0xis/GravityEngine/releases). No Python required.

**Virtual environment (recommended):**

```bash
python -m venv venv
venv\Scripts\activate      # Windows
source venv/bin/activate   # macOS/Linux
python -m pip install .
python src/run.py
```

---

## Building Executables

Install the application and build dependencies, then run `make.bat` from the repository root:

```bash
python -m pip install ".[build]"
```

Choose **[2] Build Release** for the distributable `dist\GravityEngine.exe`, or **[4] Clean + Build Release** for a fresh build. Option **[1]** creates the console-enabled development executable. The build scripts bundle `assets/` and use PyInstaller's one-file mode; users do not need Python installed to run the release executable.

The equivalent scripts are in `builders/`: `build_release.bat`, `build.bat`, and `clean.bat`. Asset paths are resolved through `sys._MEIPASS` in the packaged executable.

---

## Controls

### Camera

| Input              | Action                                                         |
| ------------------ | -------------------------------------------------------------- |
| Right click + drag | Pan                                                            |
| Mouse wheel        | Zoom in / out (cursor-centered; screen-centered in focus mode) |
| `A` / `E`      | Zoom in / out (screen-centered)                                |
| Arrow keys         | Pan                                                            |
| `T`              | Reset camera                                                   |
| `F`              | Toggle focus on the selected body                              |

### Bodies

| Input                    | Action                                                 |
| ------------------------ | ------------------------------------------------------ |
| Left click (empty space) | Create body                                            |
| Left click + hold        | Grow body exponentially                                |
| Drag after creating      | Aim the initial velocity; the panel controls its scale |
| Left click (on body)     | Select body                                            |
| `Del` / `Backspace`  | Delete selected body                                   |

<p align="center"><img src="previews/preview_2.png" width="80%" alt="Selected body orbiting a star"></p>

### Simulation

| Key                     | Action                                                        |
| ----------------------- | ------------------------------------------------------------- |
| `Space`               | Pause / resume                                                |
| `V`                   | Toggle velocity / force vectors                               |
| `B`                   | Toggle gravitational lensing grid                             |
| `G`                   | Toggle reversed gravity (repulsion)                           |
| `R`                   | Toggle random velocity mode                                   |
| `P`                   | Generate 20 random bodies (zoom-adaptive)                     |
| `S`                   | Save screenshot                                               |
| `X`                   | Export body state as timestamped CSV                          |
| `M`                   | Toggle the distance-and-angle measurement tool                |
| `F1`                  | Advance or dismiss the first-run tutorial                     |
| `F2` / `F3`         | Toggle energy diagnostics graph / gravitational-field heatmap |
| `F4` / `F5`         | Toggle test-body prediction / Kepler ellipse                  |
| `Ctrl+Z` / `Ctrl+Y` | Undo / redo retained simulation states                        |
| `,` / `.`           | Rewind / step forward while paused                            |
| `Home`                | Reset to the oldest retained state                            |
| `C`                   | Open / close configuration panel                              |
| `H` / `I` (hold)    | Display help overlay                                          |
| `Escape`              | Exit (or close config panel if open)                          |

---

## Configuration Panel

Press `C` to open. Parameters take effect immediately.

<p align="center"><img src="previews/preview_3.png" width="80%" alt="Configuration panel"></p>

**Simulation**

| Parameter                 | Range                          | Default  |
| ------------------------- | ------------------------------ | -------- |
| Target FPS                | 30–240                        | 120      |
| Time Acceleration         | 1–10⁸×                      | 2×10⁴  |
| Physics Step (`dt_sim`) | 10⁻³–10⁴ simulated seconds | 166.67 s |

**Physics**

| Parameter         | Type                 | Default     |
| ----------------- | -------------------- | ----------- |
| Reversed Gravity  | toggle               | off         |
| Random Speed Mode | toggle               | off         |
| Body Density      | 1–10⁵ kg/m³ (log) | 5514 kg/m³ |
| Enable Fusions    | toggle               | on          |
| Collision Model   | Fusion / Rebound     | Fusion      |

**Visual**

| Parameter          | Type                  | Default |
| ------------------ | --------------------- | ------- |
| Camera Zoom        | 10⁻¹¹–100× (log) | 1×     |
| Show Vectors       | toggle                | off     |
| Vector Scale       | 0.1–10×             | 1×     |
| Gravitational Grid | toggle                | off     |
| Grid Lens Strength | 0–10                 | 3.5     |
| Grid Spacing       | 40–160 px            | 120 px  |

**Body Selection**

Enter a body's number and press `Enter` or click `Select`. The body is selected and the camera focuses on it. If the number is empty or does not match an existing body, an error appears below the input field.

**Classroom Scenarios**

Choose English or French with the **Language** selector. Every built-in classroom scenario is listed as its own button in this panel; scroll within the panel to see them all. The full Solar System loads by default at startup. Use **Clear Simulation** to remove all bodies while retaining simulation settings. You can also open/save a versioned JSON scenario. The JSON format is described by [`docs/scenario.schema.json`](docs/scenario.schema.json); French experiment sheets are in [`docs/tp/FICHES_SCENARIOS.md`](docs/tp/FICHES_SCENARIOS.md). The selected-body inspector requires the simulation to be paused. Enable **Use exact launch velocity** and enter `Vx`/`Vy` in the panel to set a new body's initial velocity numerically instead of dragging.

**History**

| Parameter              | Type                               | Default       |
| ---------------------- | ---------------------------------- | ------------- |
| Undo / Redo            | Bounded retained simulation states | 240 snapshots |
| Reset to Initial State | Rewinds retained history           | —            |

**Advanced (Collisions):** Adaptive substeps are off by default; the maximum is configurable from 0 to 8 extra substeps. The force-method threshold controls when the engine switches between NumPy pairwise forces and Barnes–Hut.

**Persistence:** **Save** and **Load** store or restore settings in `saves/config.json`. Scenario files are separate versioned JSON documents. A configuration-version mismatch warns the user while applying compatible settings.

---

## Physics

<p align="center"><img src="previews/preview_4.png" width="80%" alt="Multiple bodies with velocity/force vectors"></p>

### Gravitational Force

```
F = G × m₁ × m₂ / r²      G = 6.6743 × 10⁻¹¹ N·m²/kg²
```

### Integration

The default integrator is semi-implicit Euler. At the default settings, each physics step advances 166.67 simulated seconds, while the corresponding real-time step is 1/120 s:

```
v(t+dt) = v(t) + (F/m) × dt
x(t+dt) = x(t) + v(t+dt) × dt
```

Physics stepping is decoupled from render FPS. An accumulator schedules steps, with at most eight physics steps processed per render frame; excess accumulated time is discarded when that limit is reached. Interpolation alpha `α = accumulator / real-time timestep` is used when interpolation is enabled.

### Interpolated Rendering

```
x_render = x_prev + (x - x_prev) × α
```

Applies to position, velocity, force, radius. Click detection uses interpolated positions, so selection targets what is visually on screen.

### Collision and Fusion

Collision detection checks body movement throughout each physics step, including fast bodies that cross between updates. In **Fusion** mode, the more massive body absorbs the smaller one and momentum is conserved:

```
v_merged = (m₁v₁ + m₂v₂) / (m₁ + m₂)
m_merged = m₁ + m₂
r_merged = (3 × m_merged / (4π × density))^(1/3)
```

Kinetic energy is not conserved — perfectly inelastic collision by design.

### Adaptive Substeps

When enabled, each base physics step can split into extra substeps based on displacement, acceleration and close-encounter estimates. Controlled by `adaptive_substeps_max_extra` (0 = no extra substeps; up to 8 extra).

---

## Architecture

Modular structure under `src/`, organized by responsibility. All modules share state via `core/state.py`.

```
src/
├── run.py                    # Entry point: pygame init, engine startup, crash handling
├── core/
│ ├── main.py                 # Main loop, physics dispatch, render orchestration
│ ├── state.py                # Shared globals: engine singleton + circles list
│ ├── action_manager.py       # Input event handlers (mouse, keyboard)
│ ├── atlas.py                # Cross-platform asset and user-data path resolution
│ ├── logger.py               # Rotating file logger
│ ├── i18n.py                 # English/French UI translations
│ ├── scenario_manager.py     # Scenario loading, saving and camera framing
│ ├── utils.py                # Rendering helpers, aggregation
│ └── debugger.py             # Path diagnostics + physics unit tests
├── physics/
│ ├── circle.py               # Body class: physics state, attraction, integration
│ ├── quadtree.py             # Barnes-Hut spatial tree
│ ├── collision_grid.py       # Spatial hash grid for fusion broad-phase
│ ├── forces_manager.py       # NumPy / Barnes-Hut dispatch
│ ├── calibration.py          # Automatic method-threshold calibration
│ ├── scenario_io.py          # Built-in presets and scenario JSON validation
│ ├── history.py              # Bounded simulation-state history
│ ├── diagnostics.py          # Energy and angular-momentum diagnostics
│ ├── prediction.py           # Test-body trajectory prediction
│ └── integrators.py          # Reusable numerical integration methods
├── rendering/
│ ├── camera.py               # World ↔ screen transforms, zoom, pan
│ ├── config_panel.py         # Overlay UI: sliders, checkboxes, buttons, scroll
│ ├── gravitational_grid.py   # Background grid with lensing deformation
│ ├── field_overlay.py        # Cached gravitational-field heatmap
│ ├── color.py                # Color class with arithmetic operators + palette
│ ├── temp_text.py            # Timed on-screen notifications
│ └── ui_widgets.py           # Base widgets (sliders, buttons, etc...)
└── tools/
  └── calibrate_threshold.py  # NumPy vs Barnes-Hut benchmarking
```

### Force Computation Strategy

`physics/forces_manager.py` dispatches between two algorithms based on body count, using a threshold calibrated once at startup (`physics/calibration.py`) against the running machine's actual performance:

- **n below threshold:** NumPy vectorized pairwise computation, O(n²) but low per-pair overhead
- **n above threshold:** Barnes-Hut quadtree approximation, O(n log n), theta-controlled accuracy/speed tradeoff

A hysteresis margin around the threshold prevents rapid switching when body count oscillates near the boundary (e.g., during fusion cascades).

### Collision Broad-Phase

`physics/collision_grid.py` partitions bodies into a spatial hash grid sized by the largest body's radius, so fusion checks only scan nearby cells instead of every pair.

### Shared State Pattern

```python
engine: Optional[Engine] = None
circles: list[Circle] = []
```

All modules import `state` and access `state.engine` / `state.circles` directly. Resolves circular imports (`Circle` needs engine settings, `Engine` holds `Circle` references) without dependency injection. `circles` is always mutated in place — reassignment breaks references held elsewhere. Use `state.circles.clear()`, `append()`, `remove()`.

### Coordinate System

`camera.screen_to_world` / `camera.world_to_screen` implement `screen = world × scale + offset`. Drawing and picking go through `engine.world_to_screen` / `engine.screen_to_world`, which apply an optional focus display offset (`focus_ox`, `focus_oy`) without changing physics coordinates.

### File Management

`Atlas` (`atlas.py`) handles dev/exe path differences transparently. Dev mode: user data in `user_data/` inside the project. Exe mode (PyInstaller): user data in `Documents/GravityEngine/`. Assets always resolved via `fm.resource_path()`. The Atlas module is MIT-licensed; GravityEngine itself is GPL-3.0-or-later.

### Logging

`Logger` (`logger.py`) is a static wrapper around `logging.Logger`, initialized once via `Logger.setup(engine.logs_folder_path)`. Rotating file handler, 1 MB per file, 3 backups. Use `Logger.exception()` inside `except` blocks to capture the traceback automatically.

---

## Educational Use

<p align="center"><img src="previews/preview_5.png" width="80%" alt="Multiple bodies with velocity/force vectors"></p>

GravityEngine demonstrates:

- Newton's law of universal gravitation (F = Gm₁m₂/r²)
- Momentum and mass conservation in inelastic collisions
- Fixed-step integration and playback/render decoupling
- Render/physics decoupling via linear interpolation
- World-to-screen coordinate transformation
- Gravitational lensing approximation (visual, Newtonian-inspired)
- N-body problem (classical, O(n²) per step, or quadtree method)
- Custom UI design with Python using Pygame
- **DPI-awareness:** HiDPI best practices for educational and presentation screens

---

## Troubleshooting

**Blurry graphics or UI:**
Check that "HiDPI" or scaling is enabled for your OS. If your display is scaled (e.g., 150%, 200%), all visuals should appear crisp. If not, update your video drivers or try latest Pygame version.

**Config panel not opening:** press `C`, not `Ctrl+C`. Check console/log for import errors.

**Font not found:** verify `assets/fonts/main_font.ttf` exists. Run `Debugger.default_debug()` to print path resolution.

**Simulation too fast / slow:** open config (`C`), adjust Time Acceleration (default 2×10⁴).

**Gravitational grid invisible:** check `grid_lens_amount > 0`. At extreme zoom-out, deformation may be sub-pixel — zoom in or increase lens strength.

**Grid line crossings at high lens strength:** reduce `grid_lens_amount` (cap 10).

**Poor performance with grid enabled:** reduce `grid_max_lines` (default 64) or increase `grid_target_spacing_px`.

**Screenshots not saving:** check `user_data/screenshots/` (dev) or `Documents/GravityEngine/screenshots/` (exe). Verify write permissions.

**Crash with no visible error (exe build):** check `user_data/logs/gravityengine.log` (or `Documents/GravityEngine/logs/` in exe mode) for the traceback.

---

## Roadmap

See [ROADMAP.md](ROADMAP.md) for complete history.

### Recently Completed

| Version | Feature                                                                                                      |
| ------- | ------------------------------------------------------------------------------------------------------------ |
| v3.13.0 | Educational Edition: satellite-aware Kepler ellipses, scrolling diagnostics, and classroom-focused scenarios |
| v3.12.0 | Contextual control help, body selection by number, improved fast-body collision detection                    |
| v3.11.0 | Native High-DPI rendering: sharp display and UI at any resolution                                            |
| v3.10.0 | Camera Focus mode (visual body-centered frame), HUD button visibility, two-way config toggle                 |
| v3.9.0  | Barnes-Hut + NumPy force dispatch, spatial hash collision grid, package reorganization                       |
| v3.8.0  | Rotating file logger                                                                                         |
| v3.7.0  | Gravitational lensing grid, code modularization                                                              |
| v3.5.0  | Configuration panel (Pygame overlay, save/load)                                                              |
| v3.3.0  | Interactive help overlay                                                                                     |
| v3.2.0  | Camera system rewrite, zoom-adaptive body generation                                                         |

### Current Focus

| Priority | Feature                                                     |
| -------- | ----------------------------------------------------------- |
| 1        | Complete live analysis and integrator comparison tools      |
| 2        | Full temporal controls and reproducible time-series exports |
| 3        | Performance profiling and large-system optimization         |
| 4        | Equipotential contours and field-line visualization         |

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

Quick version:

1. Fork and clone the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Test: `python src/run.py`
4. Commit: `git commit -m "feat: description"`
5. Open a pull request

Priority areas: complete live-analysis tools, numerical integrator comparisons, performance profiling and large-system optimization.

---

## License

**GNU General Public License v3.0**

Copyright (c) 2026 Nils DONTOT

Copyleft license: you may use, study, modify, and redistribute this software freely, including commercially. Any distributed modified version must remain licensed under GPL-3.0 and its source code must be made available to recipients.

Preservation of reasonable legal notices or author attributions, as permitted by Section 7(b), is required: if you modify this Program, or any covered work, and distribute a modified version, you must preserve reasonable attribution to the original author (Nils DONTOT) in any "About", credits screen, or README file of the resulting work.

See [LICENSE](LICENSE) — full terms at [gnu.org/licenses/gpl-3.0](https://www.gnu.org/licenses/gpl-3.0).

---

**Repository:** [github.com/Nitr0xis/GravityEngine](https://github.com/Nitr0xis/GravityEngine)
**Issues:** [github.com/Nitr0xis/GravityEngine/issues](https://github.com/Nitr0xis/GravityEngine/issues)

Made with ❤ by Nils DONTOT.

*Last updated: December 2026 — documentation synchronized with the current code*
