# Simulation clock control: one clock for a simulation split into programs

How to pause, step, speed up, slow down, record and replay a simulation where the FMS (C#), the real AGV control software (C++, reused unchanged) and the AGV emulator are separate programs talking UDP. Covers how practitioners share a sim clock (ROS 2, Gazebo, CARLA, FMI, HLA, SIL Kit), real time vs scaled vs lockstep, the CLOCK message and its timelines (normal run, pause, lockstep, reset), clock seams in C++ and C# (`TimeProvider`), recording with a UDP relay to MCAP, playback vs re-simulation, determinism, and a staged plan.

## Files

- `deck.html`: the built deck. Open it in a browser. Arrow keys move, N shows notes, T shows the slide list.
- `design.md`: the research doc with sources. Its diagrams are Mermaid.
- `source/`: slide sources (`slides/`, `dia/`, `deck.css`, `deck.json`). Build with `tools/deck-build/build.py`; the slide and diagram scripts are `tools/deck-build/clock_slides.py` and `clock_figs.py`.

All values specific to this system (message fields, ports, stages) are proposals, not decisions.
