# AGV emulator: simulated AGVs as a separate process

Simulated AGVs run in their own program (AgvEmu) and talk to the FMS over UDP with the same messages as real AGVs, so the FMS is tested as it really runs and the simulator can be designed on its own. Covers the shared protocol library, message header and types, sequence numbers, resends and timeouts, sim versus real config, the emulator's world and motion model, faults and network damage, time, and a test workflow.

## Files

- `deck.html`: the built deck. Open it in a browser. Arrow keys move, N shows notes, T shows the slide list.
- `design.md`: the design doc. Its two diagrams are Mermaid.
- `source/`: slide sources (`slides/`, `dia/`, `deck.css`, `deck.json`). Build with `tools/deck-build/build.py`; the slide and diagram scripts are `tools/deck-build/emu_slides.py` and `emu_figs.py`.

All values in the design (ports, periods, timeouts) are proposed starting values, not decisions.
