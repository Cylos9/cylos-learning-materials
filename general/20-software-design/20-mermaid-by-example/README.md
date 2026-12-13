# Mermaid by example

How to write Mermaid diagrams: sample code next to the exact diagram it draws, for every diagram type used to document the system (flowchart, component, container, deployment, sequence, class, state).

## Files

- `deck.html`: the built deck. Open it in a browser. Arrow keys move, N shows notes, T shows the slide list.
- `mermaid.code-snippets`: VS Code snippets. Copy it into a repo's `.vscode/` folder, then type `mflow`, `mcomp`, `mcont`, `mdep`, `mseq`, `mclass` or `mstate` in a Markdown file and press Tab.
- `samples/`: every sample from the deck as a `.mmd` file, ready to copy.
- `source/`: `build.py`, the Mermaid theme (`mermaid-config.json`) and the rendered SVGs in `rendered/`.

## Rebuilding

1. Render each sample with mermaid-cli: `mmdc -c source/mermaid-config.json -b white -I mm-NAME -i samples/NAME.mmd -o source/rendered/NAME.svg`.
2. Run `python3 source/build.py`. It reuses the deck chrome from `../10-uml-editor-tools/deck.html` and writes `deck.html`.

The diagrams were rendered with Mermaid 12.4.1. GitHub and VS Code use their own Mermaid version and theme, so diagrams there look a little different.
