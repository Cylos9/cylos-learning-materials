#!/usr/bin/env python3
"""Build a frontend-slides single-file HTML deck from a folder of slide sections.

Usage: build.py <deck-dir> <out.html>
<deck-dir> holds deck.json (title, order), deck.css (slide styles, `section` = one slide),
slides/<id>.html (one <section> each, optional <aside> = speaker notes) and optional
dia/<id>.svg (diagram that replaces the first <svg> in that slide).
"""
import json, re, sys, html, pathlib

deck_dir = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2])
tools = pathlib.Path(__file__).parent
meta = json.loads((deck_dir / "deck.json").read_text())
deck_css = (deck_dir / "deck.css").read_text()
base_css = (tools / "viewport-base.css").read_text()

# The slide-level rule written for `section` applies to the inner frame of each slide.
deck_css = re.sub(r"(^|\n)section\{", r"\1.frame{", deck_css)

order = meta["order"]; total = len(order)
slides_html = []; notes = []
for i, sid in enumerate(order):
    src = (deck_dir / "slides" / f"{sid}.html").read_text().strip()
    m = re.match(r'<section([^>]*)>(.*)</section>\s*$', src, re.S)
    attrs, body = m.group(1), m.group(2)
    cls = re.search(r'class="([^"]*)"', attrs); cls = cls.group(1) if cls else ""
    # speaker notes
    n = re.search(r"<aside>(.*?)</aside>", body, re.S)
    note = n.group(1).strip() if n else ""
    body = re.sub(r"<aside>.*?</aside>", "", body, flags=re.S).strip()
    # diagram replacement
    dia = deck_dir / "dia" / f"{sid}.svg"
    if dia.exists():
        svg = dia.read_text().strip()
        style = re.search(r'<svg[^>]*?style="([^"]*)"', body)
        if style:
            svg = svg.replace("<svg ", f'<svg style="{style.group(1)}" ', 1)
        if "<svg" in body:
            body = re.sub(r"<svg.*?</svg>", lambda _m: svg, body, count=1, flags=re.S)
        else:
            body = re.sub(r"<img [^>]*>", lambda _m: svg, body, count=1)
    # renumber footers "n / N"
    body = re.sub(r"<span>\d+ / \d+</span>", f"<span>{i+1} / {total}</span>", body)
    # staggered entrance: tag top-level children (not the footer)
    k = 0
    def tag(mo):
        global k
        t, rest = mo.group(1), mo.group(2)
        if 'class="footer' in rest:
            return mo.group(0)
        k += 1
        if 'class="' in rest:
            rest = rest.replace('class="', f'class="reveal r{min(k,6)} ', 1)
        else:
            rest = f' class="reveal r{min(k,6)}"' + rest
        return f"<{t}{rest}>"
    k = 0
    # only top-level: walk the body tracking depth
    out_parts = []; depth = 0; pos = 0
    for mo in re.finditer(r"<(/?)([a-zA-Z0-9]+)([^>]*?)(/?)>", body):
        closing, name, rest, selfclose = mo.groups()
        void = name.lower() in ("br", "img", "hr", "input", "meta", "link") or selfclose
        out_parts.append(body[pos:mo.start()]); pos = mo.end()
        txt = mo.group(0)
        if not closing and depth == 0:
            if 'class="footer' not in rest:
                k += 1
                if 'class="' in rest:
                    rest2 = rest.replace('class="', f'class="reveal r{min(k,6)} ', 1)
                else:
                    rest2 = f' class="reveal r{min(k,6)}"' + rest
                txt = f"<{name}{rest2}{selfclose}>"
        if closing:
            depth -= 1
        elif not void:
            depth += 1
        out_parts.append(txt)
    out_parts.append(body[pos:]); body = "".join(out_parts)
    active = " active visible" if i == 0 else ""
    slides_html.append(
        f'<section class="slide{active}" id="s-{sid}" data-id="{sid}" aria-label="Slide {i+1}">\n'
        f'<div class="frame {cls}">\n{body}\n</div>\n'
        f'<aside class="notes">{html.escape(html.unescape(note)) if note else ""}</aside>\n</section>')

title = html.escape(meta["title"])
doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<!-- Fonts: Cylos Design System, Swiss theme (Inter Tight headings, Inter text, JetBrains Mono code) -->
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
/* ===========================================
   THEME: Cylos Design System, Swiss
   White surface, near-black ink, one red accent. Change colours here.
   =========================================== */
:root {{
  --stage-bg: #E9E9E6;      /* letterbox around the 16:9 stage */
  --slide-bg: #FFFFFF;
  --ease-out: cubic-bezier(0.16, 1, 0.3, 1);
  --dur: 0.55s;
}}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}

/* === FIXED 16:9 STAGE (frontend-slides viewport-base.css, unchanged) === */
{base_css}

/* ===========================================
   SLIDE LAYOUT
   Each slide = .slide (1920x1080, visibility switch) > .frame (padding + flex column).
   The rules below are the deck's shared layout classes.
   =========================================== */
.frame {{ position: relative; width: 1920px; height: 1080px; }}
{deck_css}
svg.fig {{ display: block; flex-shrink: 0; max-width: none; max-height: none; }}

/* ===========================================
   ENTRANCE ANIMATION
   Top-level blocks fade up in sequence when a slide becomes visible.
   =========================================== */
.reveal {{ opacity: 0; transform: translateY(24px);
  transition: opacity var(--dur) var(--ease-out), transform var(--dur) var(--ease-out); }}
.slide.visible .reveal {{ opacity: 1; transform: none; }}
.r1 {{ transition-delay: 0.04s; }} .r2 {{ transition-delay: 0.10s; }} .r3 {{ transition-delay: 0.18s; }}
.r4 {{ transition-delay: 0.26s; }} .r5 {{ transition-delay: 0.34s; }} .r6 {{ transition-delay: 0.42s; }}
@media print {{ .reveal {{ opacity: 1 !important; transform: none !important; }}
  .thumbs, .notes-panel, .notes-grip, .deck-controls, .progress, .edit-toggle, .edit-hotzone {{ display: none !important; }} }}

/* ===========================================
   SPEAKER NOTES
   Hidden in the slide; press N to show the current slide's notes in a panel.
   =========================================== */
.slide aside.notes {{ display: none; }}
/* Notes never cover the slide: when open, the slide shrinks into the space left over.
   Wide window: panel on the right. Tall or narrow window: panel at the bottom. */
.notes-panel {{ position: fixed; overflow-y: auto; display: none;
  background: #FFFFFF; padding: 20px 32px 56px;
  font: 400 16px/1.6 Inter, system-ui, sans-serif; color: #111111; z-index: 1100; }}
.notes-panel.open {{ display: block; }}
.notes-panel.side {{ top: 0; right: 0; bottom: 0; width: var(--notes-w, 34vw); border-left: 2px solid #111111; padding-top: 56px; }}
.notes-panel.bottom {{ left: 0; right: 0; bottom: 0; height: var(--notes-h, 45vh); border-top: 2px solid #111111; }}
.deck-stage {{ transition: transform 0.3s var(--ease-out); }}
body.resizing .deck-stage {{ transition: none; }}
/* Slide list (T): thumbnails on the left; the slide shrinks into the space beside it. */
.thumbs {{ position: fixed; left: 0; top: 0; bottom: 0; width: 224px; overflow-y: auto; display: none; z-index: 1050;
  background: #F4F4F2; border-right: 1px solid #D6D6D3; padding: 0 12px 24px 8px; }}
.thumbs.open {{ display: block; }}
.panel-head {{ position: sticky; top: 0; z-index: 2; display: flex; align-items: center; justify-content: space-between;
  gap: 8px; margin: 0 -12px 12px -8px; padding: 12px 8px 10px 10px; background: #F4F4F2;
  font: 600 13px/1 Inter, system-ui, sans-serif; letter-spacing: 0.08em; text-transform: uppercase; color: #6E6E6E; }}
.panel-head span {{ min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.panel-close {{ width: 30px; height: 30px; flex: none; border: 1px solid #B5B5B3; background: #FFFFFF; color: #3D3D3D;
  font: 400 22px/1 Inter, system-ui, sans-serif; cursor: pointer; padding: 0; }}
.panel-close {{ opacity: 0.35; transition: opacity 0.2s; }}
.panel-close:hover, .panel-close:focus-visible {{ opacity: 1; border-color: #111111; color: #111111; }}
.panel-close:focus-visible {{ outline: 2px solid #1F4E8C; outline-offset: 2px; }}
.np-close {{ position: sticky; top: 0; float: right; margin: -4px -12px 0 12px; z-index: 2; }}
.thumb {{ display: flex; gap: 8px; align-items: flex-start; width: 100%; margin: 0 0 12px; padding: 0; border: 0;
  background: none; cursor: pointer; font: 500 12px/1 Inter, system-ui, sans-serif; color: #6E6E6E; text-align: right; }}
.thumb-n {{ width: 18px; flex: none; padding-top: 2px; }}
.thumb-box {{ position: relative; display: block; text-align: left; flex: 1 1 auto; min-width: 0; aspect-ratio: 16 / 9; overflow: hidden; background: #FFFFFF;
  outline: 1px solid #D6D6D3; }}
.thumb-box .frame {{ position: absolute; left: 0; top: 0; transform: scale(var(--ts, 0.0916667)); transform-origin: 0 0; pointer-events: none; }}
.thumb-box .reveal {{ opacity: 1; transform: none; transition: none; }}
.thumb:hover .thumb-box {{ outline: 2px solid #6E6E6E; }}
.thumb.on {{ color: #C8241B; }}
.thumb.on .thumb-box {{ outline: 3px solid #C8241B; }}
.thumb:focus-visible {{ outline: none; }} .thumb:focus-visible .thumb-box {{ outline: 3px solid #1F4E8C; }}
body.resizing {{ user-select: none; }}
.notes-grip {{ position: fixed; z-index: 1150; display: none; touch-action: none; }}
.notes-grip.open {{ display: block; }}
.notes-grip.side {{ width: 12px; top: 0; bottom: 0; height: 100vh; cursor: col-resize; }}
.notes-grip.bottom {{ height: 12px; left: 0; right: 0; width: 100vw; cursor: row-resize; }}
.notes-grip::after {{ content: ''; position: absolute; background: #B5B5B3; }}
.notes-grip.side::after {{ left: 4px; top: 50%; width: 4px; height: 48px; margin-top: -24px; }}
.notes-grip.bottom::after {{ top: 4px; left: 50%; height: 4px; width: 48px; margin-left: -24px; }}
.notes-grip:hover::after, body.resizing .notes-grip::after {{ background: #C8241B; }}
.notes-panel .np-body {{ max-width: none; width: 100%; }}  /* notes text fills the panel as it is resized */
.notes-panel .np-head {{ display: block; font-weight: 600; font-size: 13px; letter-spacing: 0.08em;
  text-transform: uppercase; color: #C8241B; margin-bottom: 8px; }}
.notes-panel h4 {{ margin: 18px 0 4px; font: 600 17px/1.3 'Inter Tight', Inter, sans-serif; color: #111111; }}
.notes-panel p {{ margin: 0 0 10px; }}
.notes-panel ul {{ margin: 0 0 10px; padding-left: 20px; }}
.notes-panel li {{ margin: 0 0 6px; }}
.notes-panel code {{ font: 400 14px/1.4 'JetBrains Mono', Consolas, monospace; background: #F4F4F2; padding: 1px 4px; }}
.notes-panel strong {{ font-weight: 600; }}

/* ===========================================
   DECK CHROME (outside the stage): progress bar, counter, hints
   =========================================== */
.progress {{ position: fixed; left: 0; top: 0; height: 3px; background: #C8241B; z-index: 1000;
  transition: width 0.3s var(--ease-out); }}
.deck-controls {{ top: 14px; bottom: auto; left: auto; right: 16px; transform: none; display: flex; gap: 14px; align-items: center;
  font: 500 13px/1 Inter, system-ui, sans-serif; color: #3D3D3D; background: rgba(255,255,255,0.92);
  border: 1px solid #D6D6D3; padding: 8px 12px; opacity: 0; transition: opacity 0.3s; }}
body:hover .deck-controls, .deck-controls:focus-within {{ opacity: 1; }}
.deck-controls button {{ font: inherit; color: inherit; background: none; border: 1px solid #B5B5B3;
  padding: 4px 9px; cursor: pointer; }}
.deck-controls button:hover {{ border-color: #111111; color: #111111; }}

/* ===========================================
   INLINE EDITING (press E, or hover the top-left corner)
   =========================================== */
.edit-hotzone {{ position: fixed; top: 0; left: 0; width: 80px; height: 80px; z-index: 10000; cursor: pointer; }}
.edit-toggle {{ position: fixed; top: 16px; left: 16px; z-index: 10001; opacity: 0; pointer-events: none;
  transition: opacity 0.3s; font: 600 13px Inter, sans-serif; background: #FFFFFF; color: #111111;
  border: 1px solid #111111; padding: 8px 12px; cursor: pointer; }}
.edit-toggle.show, .edit-toggle.active {{ opacity: 1; pointer-events: auto; }}
.edit-toggle.active {{ background: #C8241B; border-color: #C8241B; color: #FFFFFF; }}
body.editing [contenteditable="true"] {{ outline: 1px dashed rgba(200,36,27,0.5); outline-offset: 4px; }}
</style>
</head>
<body>
<div class="deck-viewport">
<main class="deck-stage" id="deckStage">
{chr(10).join(slides_html)}
</main>
</div>

<div class="progress" id="progress"></div>
<nav class="thumbs" id="thumbs" aria-label="All slides"></nav>
<div class="notes-grip side" id="thumbsGrip" title="Drag to resize the slide list (double-click to reset)" role="separator" aria-label="Resize slide list"></div>
<div class="notes-panel" id="notesPanel" aria-live="polite"></div>
<div class="notes-grip" id="notesGrip" title="Drag to resize the notes (double-click to reset)" role="separator" aria-label="Resize speaker notes"></div>
<nav class="deck-controls" aria-label="Deck controls">
  <button id="prevBtn" aria-label="Previous slide">&larr;</button>
  <span id="counter">1 / {total}</span>
  <button id="nextBtn" aria-label="Next slide">&rarr;</button>
  <button id="thumbsBtn" aria-label="Show slide list">Slides (T)</button>
  <button id="notesBtn" aria-label="Show speaker notes">Notes (N)</button>
</nav>
<div class="edit-hotzone"></div>
<button class="edit-toggle" id="editToggle" title="Edit mode (E)">Edit</button>

<script>
/* ===========================================
   SLIDE PRESENTATION CONTROLLER
   Keys: arrows / Space / PageUp / PageDown / Home / End, N = notes, E = edit.
   Mouse wheel and swipe also move between slides. URL hash #n opens slide n.
   =========================================== */
class SlidePresentation {{
  constructor() {{
    this.slides = [...document.querySelectorAll('.slide')];
    this.stage = document.getElementById('deckStage');
    this.panel = document.getElementById('notesPanel');
    this.counter = document.getElementById('counter');
    this.progress = document.getElementById('progress');
    this.current = 0;
    this.setupThumbs(); this.setupStageScale(); this.setupKeys(); this.setupWheel(); this.setupTouch();
    document.getElementById('prevBtn').onclick = () => this.go(this.current - 1);
    document.getElementById('nextBtn').onclick = () => this.go(this.current + 1);
    document.getElementById('notesBtn').onclick = () => this.toggleNotes();
    const h = parseInt(location.hash.slice(1), 10);
    this.go(Number.isFinite(h) ? h - 1 : 0, true);
    window.addEventListener('hashchange', () => {{
      const n = parseInt(location.hash.slice(1), 10);
      if (Number.isFinite(n) && n - 1 !== this.current) this.go(n - 1, true);
    }});
  }}
  setupStageScale() {{
    const scale = () => {{
      /* Area for the slide = window minus the open notes panel (side if wide, bottom if not). */
      /* The slide area must always fit the Edit button plus the top-right controls (see VIEWER-SPEC.md). */
      const ctrEl = document.querySelector('.deck-controls');
      const MIN_W = Math.max(480, (ctrEl ? ctrEl.offsetWidth : 360) + 120), MIN_H = 240;
      const tw = Math.round(Math.min(Math.max(this.thumbsW || 224, 140), Math.max(140, Math.min(640, innerWidth * 0.5, innerWidth - MIN_W))));
      this.thumbs.style.width = tw + 'px';
      const tg = this.thumbsGrip; tg.classList.toggle('open', !!this.thumbsOpen); tg.style.left = (tw - 6) + 'px';
      const L = this.thumbsOpen ? tw : 0;
      if (this.fitThumbs) this.fitThumbs();
      let W = innerWidth - L, H = innerHeight;
      const open = this.panel.classList.contains('open');
      const side = W / innerHeight >= 1.25 && W >= 900;
      this.panel.classList.toggle('side', side); this.panel.classList.toggle('bottom', !side);
      /* Panel size: dragged size if any (remembered), else a default. Clamped so both stay usable. */
      const cl = (v, lo, hi) => Math.min(Math.max(v, lo), hi);
      const nw = cl(this.notesW || Math.min(Math.max(innerWidth * 0.34, 340), 620), 240, Math.max(240, W - MIN_W));
      const nh = cl(this.notesH || innerHeight * 0.45, 120, Math.max(120, innerHeight - MIN_H));
      if (open && side) W = W - Math.round(nw);
      if (open && !side) H = innerHeight - Math.round(nh);
      const g = this.grip;
      g.classList.toggle('open', open); g.classList.toggle('side', side); g.classList.toggle('bottom', !side);
      g.style.left = side ? (L + W - 6) + 'px' : L + 'px'; g.style.top = side ? '0' : (H - 6) + 'px';
      this.panel.style.left = side ? '' : L + 'px'; g.style.width = side ? '' : (innerWidth - L) + 'px';
      this.panel.style.setProperty('--notes-w', (innerWidth - L - W) + 'px');
      this.panel.style.setProperty('--notes-h', (innerHeight - H) + 'px');
      const f = Math.min(W / 1920, H / 1080);
      const x = L + (W - 1920 * f) / 2, y = (H - 1080 * f) / 2;
      this.stage.style.transform = `translate(${{x}}px, ${{y}}px) scale(${{f}})`;
      /* Keep every control inside the slide area, never under a panel. */
      this.area = {{ L, W, H }};
      const ctr = document.querySelector('.deck-controls');
      if (ctr) ctr.style.right = (innerWidth - L - W + 16) + 'px';
      const et = document.getElementById('editToggle'), hz = document.querySelector('.edit-hotzone');
      if (et) et.style.left = (L + 16) + 'px';
      if (hz) hz.style.left = L + 'px';
      this.progress.style.left = L + 'px';
      this.progress.style.width = (W * (this.current + 1) / this.slides.length) + 'px';
    }};
    this.rescale = scale;
    /* Draggable divider between slide and notes. */
    this.grip = document.getElementById('notesGrip');
    try {{ const m = JSON.parse(localStorage.getItem('deck-notes-size') || '{{}}'); this.notesW = m.w; this.notesH = m.h; }} catch (e) {{}}
    this.grip.addEventListener('pointerdown', (e) => {{
      e.preventDefault(); this.grip.setPointerCapture(e.pointerId); document.body.classList.add('resizing');
      const move = (ev) => {{
        if (this.grip.classList.contains('side')) this.notesW = innerWidth - ev.clientX;
        else this.notesH = innerHeight - ev.clientY;
        scale();
      }};
      const up = () => {{
        this.grip.removeEventListener('pointermove', move); this.grip.removeEventListener('pointerup', up);
        document.body.classList.remove('resizing');
        try {{ localStorage.setItem('deck-notes-size', JSON.stringify({{ w: this.notesW, h: this.notesH }})); }} catch (e) {{}}
      }};
      this.grip.addEventListener('pointermove', move); this.grip.addEventListener('pointerup', up);
    }});
    this.grip.addEventListener('dblclick', () => {{ this.notesW = this.notesH = undefined; scale();
      try {{ localStorage.removeItem('deck-notes-size'); }} catch (e) {{}} }});
    /* Draggable border of the slide list. */
    this.thumbsGrip = document.getElementById('thumbsGrip');
    try {{ const t = parseFloat(localStorage.getItem('deck-thumbs-w')); if (t) this.thumbsW = t; }} catch (e) {{}}
    this.thumbsGrip.addEventListener('pointerdown', (e) => {{
      e.preventDefault(); this.thumbsGrip.setPointerCapture(e.pointerId); document.body.classList.add('resizing');
      const move = (ev) => {{ this.thumbsW = ev.clientX; scale(); }};
      const up = () => {{
        this.thumbsGrip.removeEventListener('pointermove', move); this.thumbsGrip.removeEventListener('pointerup', up);
        document.body.classList.remove('resizing');
        try {{ localStorage.setItem('deck-thumbs-w', String(this.thumbsW)); }} catch (e) {{}}
        this.thumbItems[this.current].scrollIntoView({{ block: 'nearest' }});
      }};
      this.thumbsGrip.addEventListener('pointermove', move); this.thumbsGrip.addEventListener('pointerup', up);
    }});
    this.thumbsGrip.addEventListener('dblclick', () => {{ this.thumbsW = undefined; scale();
      try {{ localStorage.removeItem('deck-thumbs-w'); }} catch (e) {{}} }});
    scale(); addEventListener('resize', scale);
  }}
  setupThumbs() {{
    /* PowerPoint-style slide list on the left: live mini copies of each slide. T toggles it. */
    this.thumbs = document.getElementById('thumbs');
    const th = document.createElement('div'); th.className = 'panel-head';
    const tl = document.createElement('span'); tl.textContent = 'Slides';
    const tx = document.createElement('button'); tx.type = 'button'; tx.className = 'panel-close';
    tx.title = 'Close the slide list (T)'; tx.setAttribute('aria-label', 'Close the slide list'); tx.textContent = '\u00D7';
    tx.onclick = () => this.toggleThumbs();
    th.append(tl, tx); this.thumbs.append(th);
    this.thumbItems = this.slides.map((s, k) => {{
      const b = document.createElement('button'); b.className = 'thumb'; b.type = 'button';
      b.setAttribute('aria-label', 'Go to slide ' + (k + 1));
      const n = document.createElement('span'); n.className = 'thumb-n'; n.textContent = k + 1;
      const box = document.createElement('span'); box.className = 'thumb-box';
      b.append(n, box); b.onclick = () => {{ this.go(k); b.blur(); }};
      this.thumbs.append(b); return b;
    }});
    this.slides.forEach((s, k) => this.fillThumb(k));
    let pref = null; try {{ pref = localStorage.getItem('deck-thumbs'); }} catch (e) {{}}
    this.thumbsOpen = pref ? pref === '1' : innerWidth >= 1000;
    this.thumbs.classList.toggle('open', this.thumbsOpen); document.body.classList.toggle('thumbs-open', this.thumbsOpen);
    document.getElementById('thumbsBtn').onclick = () => this.toggleThumbs();
    /* Preview scale follows the real box width (after padding and any scrollbar), live while resizing. */
    const fit = () => {{ const bw = this.thumbItems[0].querySelector('.thumb-box').clientWidth;
      if (bw) this.thumbs.style.setProperty('--ts', (bw / 1920).toFixed(5)); }};
    this.fitThumbs = fit;
    try {{ new ResizeObserver(fit).observe(this.thumbs); }} catch (e) {{ addEventListener('resize', fit); }}
  }}
  fillThumb(k) {{
    const box = this.thumbItems[k].querySelector('.thumb-box');
    const f = this.slides[k].querySelector('.frame').cloneNode(true);
    f.querySelectorAll('[contenteditable]').forEach((el) => el.removeAttribute('contenteditable'));
    f.querySelectorAll('[id]').forEach((el) => {{ if (el.tagName !== 'marker') el.removeAttribute('id'); }});
    f.setAttribute('aria-hidden', 'true');
    box.replaceChildren(f);
  }}
  toggleThumbs() {{
    this.thumbsOpen = !this.thumbsOpen; this.thumbs.classList.toggle('open', this.thumbsOpen); document.body.classList.toggle('thumbs-open', this.thumbsOpen);
    try {{ localStorage.setItem('deck-thumbs', this.thumbsOpen ? '1' : '0'); }} catch (e) {{}}
    this.rescale();
    if (this.thumbsOpen) this.thumbItems[this.current].scrollIntoView({{ block: 'nearest' }});
  }}
  editing() {{ return document.body.classList.contains('editing'); }}
  setupKeys() {{
    document.addEventListener('keydown', (e) => {{
      if (e.target.isContentEditable) return;
      if (['ArrowRight', 'ArrowDown', 'PageDown', ' '].includes(e.key)) {{ e.preventDefault(); this.go(this.current + 1); }}
      else if (['ArrowLeft', 'ArrowUp', 'PageUp'].includes(e.key)) {{ e.preventDefault(); this.go(this.current - 1); }}
      else if (e.key === 'Home') this.go(0);
      else if (e.key === 'End') this.go(this.slides.length - 1);
      else if (e.key === 'n' || e.key === 'N') this.toggleNotes();
      else if (e.key === 't' || e.key === 'T') this.toggleThumbs();
    }});
  }}
  setupWheel() {{
    /* Mouse wheel vs touchpad (VIEWER-SPEC.md, Input):
       - A gesture starts after 180 ms without wheel events. Its first event decides its kind.
       - Mouse (whole steps: line/page deltaMode, or >= 50 px in one event): every notch moves one slide at once,
         no lock, so spinning faster moves faster, like clicking the arrows. A merged event worth n notches moves n.
         notch = the smallest step seen so far (100 px in Chrome/Edge, less when the page is zoomed).
       - Touchpad (many small deltas): the first event moves one slide; the rest of that swipe, including inertia,
         is ignored. */
    let lastEvt = 0, kind = null, notch = 100;
    addEventListener('wheel', (e) => {{
      if (this.panel.contains(e.target) || this.thumbs.contains(e.target)) return;
      const k = e.deltaMode === 1 ? 33 : (e.deltaMode === 2 ? 100 : 1);
      const d = (Math.abs(e.deltaY) >= Math.abs(e.deltaX) ? e.deltaY : e.deltaX) * k;
      const a = Math.abs(d);
      if (a < 1) return;
      const now = performance.now(), newGesture = now - lastEvt > 180;
      lastEvt = now;
      if (newGesture) kind = (e.deltaMode !== 0 || a >= 50) ? 'mouse' : 'pad';
      const dir = d > 0 ? 1 : -1;
      if (kind === 'mouse') {{
        if (a >= 50) notch = Math.min(notch, a);
        this.go(this.current + dir * Math.max(1, Math.round(a / notch)));
      }} else if (newGesture) {{
        this.go(this.current + dir);
      }}
    }}, {{ passive: true }});
  }}
  setupTouch() {{
    let x0 = null;
    addEventListener('touchstart', (e) => {{
      /* Swipes inside the slide list, notes or dividers scroll those, not the deck. */
      if (e.target.closest && e.target.closest('.thumbs, .notes-panel, .notes-grip')) {{ x0 = null; return; }}
      x0 = e.touches[0].clientX; }}, {{ passive: true }});
    addEventListener('touchend', (e) => {{
      if (x0 === null) return; const dx = e.changedTouches[0].clientX - x0; x0 = null;
      if (Math.abs(dx) > 50) this.go(this.current + (dx < 0 ? 1 : -1));
    }});
  }}
  go(i, fromHash) {{
    i = Math.max(0, Math.min(i, this.slides.length - 1));
    if (this.thumbItems && this.current !== i) this.fillThumb(this.current);
    this.slides.forEach((s, k) => {{ s.classList.toggle('active', k === i); s.classList.toggle('visible', k === i); }});
    this.current = i;
    this.counter.textContent = `${{i + 1}} / ${{this.slides.length}}`;
    const aw = this.area ? this.area.W : innerWidth;
    this.progress.style.width = (aw * (i + 1) / this.slides.length) + 'px';
    if (!fromHash) {{ try {{ history.replaceState(null, '', '#' + (i + 1)); }} catch (e) {{ /* sandboxed viewer (about:srcdoc): skip the hash */ }} }}
    this.renderNotes();
    if (this.thumbItems) this.thumbItems.forEach((t, k) => {{ t.classList.toggle('on', k === i); if (k === i) {{ t.setAttribute('aria-current', 'true'); if (this.thumbsOpen) t.scrollIntoView({{ block: 'nearest' }}); }} else t.removeAttribute('aria-current'); }});
  }}
  renderNotes() {{
    /* Notes use a tiny markup: "## " heading, "- " bullet, **bold**, `code`, blank line = new paragraph. */
    const n = this.slides[this.current].querySelector('aside.notes');
    const text = n && n.textContent.trim() ? n.textContent : 'No speaker notes for this slide.';
    this.panel.innerHTML = '';
    const head = document.createElement('span'); head.className = 'np-head';
    head.textContent = `Speaker notes · slide ${{this.current + 1}}`;
    const body = document.createElement('div'); body.className = 'np-body';
    const inline = (el, str) => {{
      str.split(/(\\*\\*[^*]+\\*\\*|`[^`]+`)/).forEach((part) => {{
        if (!part) return;
        if (part.startsWith('**') && part.endsWith('**')) {{ const b = document.createElement('strong'); b.textContent = part.slice(2, -2); el.append(b); }}
        else if (part.startsWith('`') && part.endsWith('`')) {{ const c = document.createElement('code'); c.textContent = part.slice(1, -1); el.append(c); }}
        else el.append(document.createTextNode(part));
      }});
    }};
    let ul = null, p = null;
    text.split('\\n').forEach((raw) => {{
      const line = raw.trim();
      if (!line) {{ ul = null; p = null; return; }}
      if (line.startsWith('## ')) {{ ul = null; p = null; const h = document.createElement('h4'); inline(h, line.slice(3)); body.append(h); return; }}
      if (line.startsWith('- ')) {{ p = null; if (!ul) {{ ul = document.createElement('ul'); body.append(ul); }} const li = document.createElement('li'); inline(li, line.slice(2)); ul.append(li); return; }}
      ul = null;
      if (!p) {{ p = document.createElement('p'); body.append(p); }} else p.append(document.createTextNode(' '));
      inline(p, line);
    }});
    const nx = document.createElement('button'); nx.type = 'button'; nx.className = 'panel-close np-close';
    nx.title = 'Close the notes (N)'; nx.setAttribute('aria-label', 'Close the notes'); nx.textContent = '\u00D7';
    nx.onclick = () => this.toggleNotes();
    this.panel.append(nx, head, body);
  }}
  toggleNotes() {{ this.panel.classList.toggle('open'); this.rescale(); }}
}}
const deck = new SlidePresentation();

/* ===========================================
   INLINE EDITOR
   E toggles edit mode; edits autosave to this browser.
   =========================================== */
const editor = {{
  isActive: false,
  key: 'fs-edits:' + location.pathname + ':' + document.title,
  targets() {{ return document.querySelectorAll('.frame h1, .frame h2, .frame h3, .frame p, .frame li, .frame td, .frame th, .frame .v, .frame .k'); }},
  toggleEditMode() {{
    this.isActive = !this.isActive;
    document.body.classList.toggle('editing', this.isActive);
    document.getElementById('editToggle').classList.toggle('active', this.isActive);
    this.targets().forEach((el) => el.setAttribute('contenteditable', this.isActive ? 'true' : 'false'));
    if (!this.isActive) this.save();
  }},
  save() {{
    const data = {{}};
    this.targets().forEach((el, i) => data[i] = el.innerHTML);
    try {{ localStorage.setItem(this.key, JSON.stringify(data)); }} catch (e) {{}}
  }},
  restore() {{
    let data = null; try {{ data = JSON.parse(localStorage.getItem(this.key)); }} catch (e) {{}}
    if (!data) return; this.targets().forEach((el, i) => {{ if (data[i] !== undefined) el.innerHTML = data[i]; }});
  }}
}};
editor.restore();
document.addEventListener('input', () => editor.save());
const editToggle = document.getElementById('editToggle');
const hotzone = document.querySelector('.edit-hotzone');
let hideTimeout = null;
editToggle.addEventListener('click', () => editor.toggleEditMode());
hotzone.addEventListener('click', () => editor.toggleEditMode());
hotzone.addEventListener('mouseenter', () => {{ clearTimeout(hideTimeout); editToggle.classList.add('show'); }});
hotzone.addEventListener('mouseleave', () => {{ hideTimeout = setTimeout(() => {{ if (!editor.isActive) editToggle.classList.remove('show'); }}, 400); }});
editToggle.addEventListener('mouseenter', () => clearTimeout(hideTimeout));
editToggle.addEventListener('mouseleave', () => {{ hideTimeout = setTimeout(() => {{ if (!editor.isActive) editToggle.classList.remove('show'); }}, 400); }});
document.addEventListener('keydown', (e) => {{
  if ((e.key === 'e' || e.key === 'E') && !e.target.isContentEditable) editor.toggleEditMode();
}});
</script>
</body>
</html>
"""
out.write_text(doc)
print(f"wrote {out} ({total} slides, {len(doc)//1024} KB)")
