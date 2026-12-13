# Deck viewer spec (build.py)

Every deck is one HTML file made by `build.py <deck-dir> <out.html>`. This file lists the viewer's behaviour. Keep every rule true whenever the viewer changes. Last updated 2026-12-08.

## Layout
- Slides are drawn at 1920x1080 and scaled as a whole into the **slide area**: the window minus any open panel. Nothing is ever drawn over the slide area.
- **Slide list** (left): previews of every slide with their numbers. The current slide has a red outline. Click a preview to jump to it. T or the "Slides (T)" button shows or hides the list. It opens by default when the window is at least 1000px wide, and the open/closed choice is remembered.
- **Notes** (N or "Notes (N)"): on the right when the slide area is wide (ratio at least 1.25 and at least 900px wide), otherwise at the bottom.
- **Dividers**: you can drag the border of the slide list and of the notes. The slide rescales live. Sizes are remembered, and double-clicking a divider resets it.
- **Panel limits**: the slide area always stays at least MIN_W wide (the width of the top-right controls + 120px, and at least 480px) and at least 240px tall, so the Edit button and the controls always fit. The slide list is 140 to 640px wide, at most half the window and never more than leaves MIN_W. Side notes are at least 240px and never more than leaves MIN_W. Bottom notes are at least 120px and never more than leaves 240px of height. Only a window too small for the minimums themselves can break this.
- The notes text fills the whole notes panel (no fixed max width), so it reflows as the panel is resized in either layout.
- Previews scale to their box's real inner width, measured after padding and scrollbar, and update live with a ResizeObserver.
- Each panel has a × close button. It is 35% opaque, so it doesn't hide text, and fully opaque on hover or keyboard focus.

## Controls stay in the slide area
- `scale()` is the single place that lays out the page. It sets `deck.area = {L, W, H}` and places the controls (prev/next, counter, Slides and Notes buttons) at the top right of the slide area. It also places the Edit corner (hover zone and button) at the top left of the slide area, and the red progress bar across the top of the slide area.
- Any new control must be positioned in `scale()` from `deck.area`, never against the window.

## Input
- Keys: arrows, Space, PageUp/PageDown, Home/End to move between slides. N for notes, T for the slide list, E for edit mode. Keys are ignored while typing in an edited element.
- The mouse wheel moves between slides, except over the slide list or notes, which scroll instead.
  Mouse and touchpad are handled differently (Cylos chose this, 2026-12-08). A gesture starts after 180 ms
  without wheel events; its first event decides the kind. Mouse (deltaMode line/page, or >= 50 px in one event):
  every notch moves one slide at once with no lock, and a merged event worth n notches moves n slides (notch =
  smallest step seen, 100 px in Chrome/Edge). Touchpad (small deltas): the first event moves one slide and the
  rest of that swipe, inertia included, is ignored.
- Swiping moves between slides, except when it starts in a panel or on a divider.
- A URL hash `#n` opens slide n. Setting the hash is wrapped in try/catch, because the viewer runs as a sandboxed about:srcdoc page.

## Storage
- localStorage keys: `deck-notes-size`, `deck-thumbs-w`, `deck-thumbs`. Every read and write is in try/catch, and the deck works without storage.

## Edit mode
- E or the Edit corner makes slide text editable. A slide's preview is refreshed when you leave that slide, so it shows your edits.

## Print
- Panels, dividers and controls are hidden when printing.

## Notes markup
- Supported: `## heading`, `- bullet`, `**bold**`, `` `code` ``, and a blank line for a new paragraph. Numbered lists aren't supported, so write `- 1. ...`.

## Checks before publishing
- `node srcdoc_test.js deck.html` checks that the deck runs in a sandboxed iframe with no errors.
- `node shot.js deck.html outdir` takes screenshots and checks for content overflow.
- Test every panel combination (list open or closed, notes open or closed, wide and tall windows). Every control must be the top element at its centre (elementFromPoint).

## Updating old decks without touching content
- Rebuild with the current build.py, then swap in the live deck's `<main>` (the slides) and its deck CSS region, from `.frame { position: relative ...` up to `svg.fig {`. Keep its `<title>` and meta tags. The source folders of the older decks don't match the live decks exactly, so don't republish a plain rebuild without comparing it first.

## Diagrams
- Diagrams follow diagram-design with the Swiss colours. Rounded corners (nodes 9, zones 12 on slides). An 8px canvas margin so edge borders aren't clipped. Arrow labels beside their line with a 6 to 10px gap, never on it.
- New diagrams: tools/dd.py applies this on save, through diagram_fix.py. Existing decks: run `diagram_fix.py deck.html out.html` and check the report. Sequence-diagram labels that cross lifelines are fine.
