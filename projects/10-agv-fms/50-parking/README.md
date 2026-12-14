# AGV parking locations

Where idle AGVs should wait: strategies, layout rules, how to spread idle AGVs at runtime, and what fleet managers do.

## Files

- `deck.html`: the built deck. Open it in a browser. Arrow keys move, N shows notes, T shows the slide list.
- `reference.md`: The reference doc, exported to Markdown.
- `research.md`: The original research report the doc was written from.
- `source/`: slide sources (`slides/`, `deck.css`, `deck.json`). Build with `tools/deck-build/build.py`.
- `sim/`: the Python simulation behind the section on idle AGVs at runtime (k-means against a target table).

The Markdown version leaves out the diagrams; each one is marked in the text.
