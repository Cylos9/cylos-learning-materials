<!-- diagram-design-profile
name: Cylos Swiss
slug: cylos-swiss
created: 2026-12-06
updated: 2026-12-06
notes: Cylos Design System, Swiss theme (light) and Runbook theme (dark column)
-->
# Style Guide

**The single source of truth for colors, typography, and tokens.** This skin maps the Cylos Design System onto Diagram Design's semantic roles. Light = the **Swiss** theme (white, black, one red accent, Inter Tight / Inter; diagrams use diagram-design's rounded corners since 2026-12-08). Dark = the **Runbook** theme, used ONLY for run manuals (terminal commands, setup, operating procedures).

Where this file and SKILL.md disagree on look (serif titles, warm paper, Geist faces, rounded boxes, tiny type), **this file wins**. SKILL.md's layout rules (connector rules, focal rule, complexity budget, remove test, 4px grid) still apply unchanged.

---

## Tokens

### Semantic roles

| Role | Purpose | Default (light) | Default (dark) |
|---|---|---|---|
| `paper` | Page background, default node fill | `#FFFFFF` (surface) | `#13171D` (surface) |
| `paper-2` | Diagram container bg, secondary fill, zone wash | `#F4F4F2` (surface-raised) | `#181D24` |
| `ink` | Primary text, node borders | `#111111` | `#E8EAED` |
| `ink-strong` | High-contrast text on accent fills | `#111111` | `#111111` |
| `muted` | Secondary text, ALL default arrows | `#3D3D3D` (ink-muted) | `#B8C0CA` |
| `soft` | Sublabels, zone labels, captions | `#6E6E6E` (ink-subtle) | `#9AA3AE` |
| `rule` | Hairline dividers | `#E2E2E0` (rule-soft) | `#232A33` |
| `rule-solid` | Section rules, baselines | `#111111` (rule) | `#2C333D` |
| `accent` | Focal / 1–2 max per diagram | `#C8241B` (red) | `#F5A524` (amber) |
| `accent-tint` | Fill for accent-bordered boxes | `rgba(200,36,27,0.08)` | `rgba(245,165,36,0.12)` |
| `link` | Second series ONLY when two things must be told apart (accent-2) | `#1F4E8C` | `#82B1E3` |

### Contrast contract

Light on `#FFFFFF`: `muted` 10.7:1, `soft` 5.1:1, `accent` 5.9:1, `link` 8.6:1. Dark on `#13171D`: all text roles clear 4.5:1. Every text token must keep clearing 4.5:1; arrows and borders 3:1.

### Inversion rule (light → dark)

Do not invert automatically. Dark is a different theme (Runbook): take every value from the dark column.

### Series palette (multi-series chart types only)

Cylos's system allows one accent plus `link` (accent-2). For charts that truly need more series, use greys: `#111111`, `#6E6E6E`, `#B5B5B3`, with `accent` on the focal series and `link` on the one contrasting series. No other hues.

---

## Typography

Sizes below are for the `slide-16x9` / `doc-wide` 1280×720 canvas. On a 1920×1080 slide multiply by 1.5. **Nothing below 13px; labels never below 15px.** Do not shrink type to fit: simplify, or use a wider canvas.

| Role | Family | Size | Weight | Usage |
|---|---|---|---|---|
| `title` | Inter Tight | 40px | 700 | Page H1, one line, sentence case, states the point |
| `node-name` | Inter | 20px | 600 | Human-readable node labels |
| `sublabel` | Inter | 15px | 400 | One-line description under a node name (`soft`) |
| `eyebrow` | Inter | 13px | 600, tracked 0.08em, uppercase | Zone labels, type tags, section number |
| `arrow-label` | Inter | 15px | 500 | Arrow annotations, sentence case, short |
| `callout` | Inter | 15px | 400 | Editorial asides (no italics serif) |
| `code` | JetBrains Mono | 15px | 400 | ONLY literal technical values: ports, endpoints, commands, type names |

Group/zone heading: Inter Tight 600, 24px (`heading`). Legend and footer: Inter 13px (`caption`), `soft`.

### Font stack

```html
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400&display=swap" rel="stylesheet">
```

CSS stacks: display `"Inter Tight", Inter, system-ui, sans-serif`; sans `Inter, system-ui, sans-serif`; mono `"JetBrains Mono", ui-monospace, monospace`. Runbook (dark) headings use `"Space Grotesk"` instead of Inter Tight.

### Font source

Font source: `web`

| Value | What ships | Network |
|---|---|---|
| `web` (default) | The Google Fonts `<link>` above | One stylesheet request to `fonts.googleapis.com` |
| `system` | No font `<link>`; stacks fall back to system faces | None |

Width budget: Inter averages ~0.56em per character at weight 400 and ~0.60em at 600; size boxes to the longest label plus 24px padding each side, rounded up to a multiple of 4.

---

## Stroke, radius, spacing

| Token | Value | Use |
|---|---|---|
| `stroke-node` | `2` | Node borders, `ink` |
| `stroke-focal` | `3` | Focal node border, `accent` |
| `stroke-arrow` | `3` | Every connector, `muted`, `fill="none"` |
| `stroke-arrow-focal` | `4` | The one highlighted path, `accent` |
| `arrowhead` | solid triangle ~4× line width | Marker `markerUnits="strokeWidth"`, width 4, height 4 |
| `radius` | `6` nodes, `8` zones, `2` tags (x1.5 on 1920 slides: 9 / 12 / 3) | Changed 2026-12-08 at Cylos's request to match diagram-design. Was 0 (square). Slide layout outside diagrams stays square. |
| `radius-dark` | `12` | Runbook containers only |
| `grid` | `4` | Every coord, size, and gap divisible by 4 |
| `node-min-height` | `88` | Name + sublabel at the sizes above |
| `node-gap` | `48` | Minimum gap between sibling nodes |

---

## Node type → treatment

| Type | Fill | Stroke |
|---|---|---|
| `focal` (1–2 max) | `accent-tint` | `accent` 3px |
| `backend` | `paper` | `ink` 2px |
| `store` | `paper-2` | `ink` 2px |
| `external` | `paper` | `soft` 2px |
| `input` | `paper` | `ink` 2px |
| `optional` | `paper` | `soft` 2px dashed `6,4` |
| `security` | none | `accent` 2px dashed `6,4` |

Zones: `paper-2` wash, no border (or a 1px `rule-solid` top rule), zone label as `eyebrow` in `soft` at the zone's top-left inside padding. Zones rounded at radius-lg (8, or 12 on slides); no shadows, no gradients.

---

## Customizing the skin

This profile is fixed by Cylos's design system. Change the design system first, then this file.

### Constraints (don't break these)

- One accent group per diagram (`accent`, red). `link` (blue) only when two things must be told apart.
- Pure white paper is correct for this brand (overrides the shipped "warm paper" rule).
- Two families plus mono for literal code only. No serif.
- Never: gradients, glows, neon, purple-blue palettes, emoji, decorative icons, shadows, coloured left-border cards.
- Keep a diagram on one canvas; Cylos dislikes diagrams split across slides. Simplify before splitting.
- Footer line under the diagram: `Source: <doc or link>` in `caption`.


## Diagram fixes (2026-12-08)
- Canvas margin: keep 8px between any stroke and the viewBox edge, or the outer half of an edge box's border gets clipped and looks thinner.
- Arrow label rules (Cylos, 2026-12-08), placed by dd.py `Diagram.on()` and checked by `check()` (save refuses a breach):
  - R1 A label belongs to one segment and is centred on that segment's open part (arrowhead excluded).
  - R2 Horizontal segment: label above the line. Vertical segment: label to the right.
  - R3 Fixed 8px gap between the line's edge and the label box, so labels never drift far from their line.
  - R4 Symmetric layouts mirror their labels (a mirrored pair may flip to below / left, e.g. pause|continue).
  - R5 No text touches another element: lines, arrowheads, boxes (8px clearance), other labels, free text, canvas edge.
  - No paper mask is drawn behind labels any more: R5 already keeps every line away, and masks showed as blocks on grey zones.
- /mnt/project-files/_build/decks/source/tools/diagram_fix.py applies all three fixes. dd.py runs it on save, and it can fix the diagrams in a built deck: diagram_fix.py in.html out.html.
