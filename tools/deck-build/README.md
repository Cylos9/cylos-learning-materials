# Deck build kit

Turns a topic's `source/` folder into one `deck.html`.

```
python3 build.py <topic>/source <topic>/deck.html
```

- `build.py`, `viewport-base.css`: the builder and the shared viewer (slide list, notes panel, keyboard and mouse controls).
- `VIEWER-SPEC.md`: how the viewer must behave. Read it before changing `build.py`.
- `*_slides*.py`, `*_figs.py`, `docdecks.py`, `diagrams.py`, `docdiagrams.py`, `parking_deck.py`, `csharp_notes.py`: scripts that wrote the slide and diagram sources.
- `dd.py`, `diagram_fix.py`, `floor.py`: diagram helpers.
- `parking_prio_live.svg`: the approved priority figure of the parking deck; `parking_deck.py` reuses it.
- `shot.js`, `notes_shot.js`, `srcdoc_test.js`: Playwright checks (screenshots, sandboxed viewer test).

The scripts were written for the working folders they were made in, so some paths inside them need changing before they run here.
