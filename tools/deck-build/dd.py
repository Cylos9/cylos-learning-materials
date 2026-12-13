"""Tiny SVG helper for diagram-design diagrams in the Cylos Swiss profile, slide scale.

Profile: /mnt/project-files/diagram-design/cylos-swiss.md, sizes x1.5 for a 1920x1080 slide.
Rounded corners (added by diagram_fix), white paper, ink borders, muted arrows, accent on 1-2 focal items only.
Painting order: zones, arrows, labels, nodes, free text (arrows behind boxes).
"""
from html import escape

INK = "#111111"; MUTED = "#3D3D3D"; SOFT = "#6E6E6E"; PAPER = "#FFFFFF"; PAPER2 = "#F4F4F2"
ACC = "#C8241B"; TINT = "rgba(200,36,27,0.08)"; LINK = "#1F4E8C"; RULE = "#E2E2E0"
SANS = "Inter, system-ui, sans-serif"; HEAD = "'Inter Tight', Inter, system-ui, sans-serif"
MONO = "'JetBrains Mono', ui-monospace, monospace"
NAME, SUB, LAB, EYE = 30, 24, 24, 20      # node-name, sublabel, arrow-label, eyebrow (px on slide)


def tw(text, size, weight=400, mono=False):
    """Estimated text width (profile budget: 0.56em regular, 0.60em semibold, 0.62em mono)."""
    k = 0.62 if mono else (0.60 if weight >= 600 else 0.56)
    if mono: return len(text) * size * k
    caps = sum(c.isupper() for c in text)   # capitals are wider than the average letter
    return (len(text) + 0.2 * caps) * size * k


class Diagram:
    def __init__(self, slug, w, h, title, desc):
        self.slug, self.w, self.h, self.title, self.desc = slug, w, h, title, desc
        self.zones, self.arrows, self.labels, self.nodes, self.texts = [], [], [], [], []
        self.boxes = []   # (name, x, y, w, h) for geometry checks
        self.masks = []
        self.tboxes = []  # (text, x, y, w, h) of eyebrows and free text, for overlap checks

    # ---- zones -------------------------------------------------------------
    def zone(self, x, y, w, h, label=None, label_pos="top"):
        self.zones.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{PAPER2}"/>')
        if label:
            ly = y + 32 if label_pos == "top" else y + h - 16
            self.zones.append(self._eyebrow(x + 20, ly, label))
            self.tboxes.append((label, x + 20, ly - EYE * 0.8, len(label) * EYE * 0.72, EYE))

    def _eyebrow(self, x, y, t, color=SOFT, anchor="start"):
        return (f'<text x="{x}" y="{y}" fill="{color}" font-family="{SANS}" font-size="{EYE}" font-weight="600" '
                f'letter-spacing="0.08em" text-anchor="{anchor}">{escape(t.upper())}</text>')

    # ---- nodes -------------------------------------------------------------
    def node(self, x, y, w, h, name, sub=None, kind="backend", align="left", tag=None, sub2=None,
             name_size=NAME, mono_sub=False, sub_color=None, subs=None):
        fill, stroke, sw, dash = {
            "backend": (PAPER, INK, 3, None), "focal": (TINT, ACC, 4, None),
            "store": (PAPER2, INK, 3, None), "external": (PAPER, SOFT, 3, None),
            "optional": (PAPER, SOFT, 3, "8,6"), "plain": (PAPER, INK, 3, None),
        }[kind]
        d = f' stroke-dasharray="{dash}"' if dash else ""
        out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{PAPER}"/>',
               f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>']
        lines = list(subs) if subs else [l for l in (sub, sub2) if l]
        tagh = (EYE + 12) if tag else 0
        block = tagh + name_size + len(lines) * (SUB + 8)
        top = y + (h - block) / 2
        if tag:
            out.append(self._eyebrow((x + 24) if align == "left" else x + w / 2, top + EYE * 0.8, tag,
                                     ACC if kind == "focal" else SOFT, "start" if align == "left" else "middle"))
            top += tagh
        tx = x + 24 if align == "left" else x + w / 2
        anc = "start" if align == "left" else "middle"
        by = top + name_size * 0.8
        out.append(f'<text x="{tx}" y="{by:.0f}" fill="{INK}" font-family="{SANS}" font-size="{name_size}" '
                   f'font-weight="600" text-anchor="{anc}">{escape(name)}</text>')
        for i, l in enumerate(lines):
            ly = by + 12 + (i + 1) * (SUB + 8) - 8
            col = sub_color or SOFT
            if isinstance(l, tuple): l, col = l
            fam = MONO if mono_sub else SANS
            out.append(f'<text x="{tx}" y="{ly:.0f}" fill="{col}" font-family="{fam}" font-size="{SUB}" '
                       f'text-anchor="{anc}">{escape(l)}</text>')
        self.nodes.append("".join(out))
        self.boxes.append((name, x, y, w, h))
        return (x, y, w, h)

    # ---- arrows ------------------------------------------------------------
    def arrow(self, pts, kind="default", dashed=False, start=False, end=True, r=8, width=None):
        color = {"default": MUTED, "accent": ACC, "link": LINK, "soft": SOFT}[kind]
        sw = width or (5 if kind == "accent" else 4)
        d = self._path(pts, r)
        mk = f"{self.slug}-{kind}"
        attrs = f'fill="none" stroke="{color}" stroke-width="{sw}"'
        if dashed: attrs += ' stroke-dasharray="12,8"'
        if end: attrs += f' marker-end="url(#{mk})"'
        if start: attrs += f' marker-start="url(#{mk})"'
        self.arrows.append(f'<path d="{d}" {attrs}/>')
        self.segs = getattr(self, "segs", []) + [(pts, kind)]

    def line(self, pts, color=MUTED, sw=4, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.arrows.append(f'<path d="{self._path(pts, 8)}" fill="none" stroke="{color}" stroke-width="{sw}"{d}/>')
        self.plain = getattr(self, "plain", []) + [(pts, sw)]

    @staticmethod
    def _path(pts, r):
        if len(pts) == 2:
            (x1, y1), (x2, y2) = pts
            return f"M{x1} {y1}L{x2} {y2}"
        out = [f"M{pts[0][0]} {pts[0][1]}"]
        for i in range(1, len(pts) - 1):
            (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
            def toward(ax, ay, bx, by, dist):
                dx = (bx > ax) - (bx < ax); dy = (by > ay) - (by < ay)
                return ax + dx * dist, ay + dy * dist
            a = toward(x1, y1, x0, y0, r); b = toward(x1, y1, x2, y2, r)
            out.append(f"L{a[0]} {a[1]}Q{x1} {y1} {b[0]} {b[1]}")
        out.append(f"L{pts[-1][0]} {pts[-1][1]}")
        return "".join(out)

    # ---- labels ------------------------------------------------------------
    # Label rules (Cylos, 2026-12-08; diagram-design connector rule 2):
    #  R1 a label belongs to one segment and sits at the middle of that segment's open part
    #  R2 horizontal segment: label ABOVE the line; vertical segment: label to the RIGHT
    #  R3 fixed gap: GAP px between the line's edge and the label mask, never more, never less
    #  R4 symmetric layouts mirror their labels (pass side= to flip a pair: below / left)
    #  R5 no label may touch another element: lines, arrowheads, boxes (GAP clearance), other labels, texts, canvas edge
    #     (check() reports every breach; save() refuses to write a diagram that has one)
    GAP = 8

    def _mask(self, x, y, text, anchor, size, weight, mono):
        w = tw(text, size, weight, mono) + 12
        rx = x - 6 if anchor == "start" else (x - w + 6 if anchor == "end" else x - w / 2)
        return rx, y - size * 0.85, w, size * 1.1

    def label(self, x, y, text, anchor="start", color=MUTED, size=LAB, mono=False, weight=500):
        rx, ry, w, h = self._mask(x, y, text, anchor, size, weight, mono)
        fam = MONO if mono else SANS
        # no paper mask is drawn: R5 keeps every label clear of lines, so a mask would hide nothing
        # (and a white mask showed as a block on grey zones). The mask box is still used by check().
        self.labels.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="{color}" font-family="{fam}" font-size="{size}" '
                           f'font-weight="{weight}" text-anchor="{anchor}">{escape(text)}</text>')
        self.masks.append((text, rx, ry, w, h))

    def on(self, pts, text, seg=None, side=None, at=None, **kw):
        """Place a label on an arrow by the rules above. seg = segment index (default: longest),
        side = above|below (horizontal) or right|left (vertical), at = x or y to centre on instead of the middle."""
        segs = list(zip(pts, pts[1:]))
        if seg is None:
            seg = max(range(len(segs)), key=lambda i: abs(segs[i][0][0] - segs[i][1][0]) + abs(segs[i][0][1] - segs[i][1][1]))
        (x1, y1), (x2, y2) = segs[seg]
        size = kw.get("size", LAB); sw = 5 if kw.get("color") == ACC else 4
        half = sw / 2
        if y1 == y2:                                   # horizontal
            cx = at if at is not None else (x1 + x2) / 2
            side = side or "above"
            if side == "above":
                y = y1 - half - self.GAP - size * 0.25   # mask bottom = line edge - GAP
            else:
                y = y1 + half + self.GAP + size * 0.85   # mask top = line edge + GAP
            self.label(cx, y, text, anchor="middle", **kw)
        else:                                          # vertical
            cy = at if at is not None else (y1 + y2) / 2
            side = side or "right"
            y = cy + size * 0.35
            if side == "right":
                self.label(x1 + half + self.GAP + 6, y, text, anchor="start", **kw)
            else:
                self.label(x1 - half - self.GAP - 6, y, text, anchor="end", **kw)

    def text(self, x, y, t, size=SUB, color=SOFT, weight=400, anchor="start", family=SANS, eyebrow=False):
        if eyebrow:
            self.texts.append(self._eyebrow(x, y, t, color, anchor)); return
        w = tw(t, size, weight); bx = x if anchor == "start" else (x - w if anchor == "end" else x - w / 2)
        self.tboxes.append((t, bx, y - size * 0.8, w, size))
        self.texts.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="{family}" font-size="{size}" '
                          f'font-weight="{weight}" text-anchor="{anchor}">{escape(t)}</text>')

    def raw(self, s, layer="texts"):
        getattr(self, layer).append(s)

    # ---- output ------------------------------------------------------------
    def check(self):
        """Light geometry gate: boxes overlapping, label masks under later nodes, arrows through non-endpoints."""
        probs = []
        B = self.boxes
        for i in range(len(B)):
            for j in range(i + 1, len(B)):
                a, b = B[i], B[j]
                if a[1] < b[1] + b[3] and b[1] < a[1] + a[3] and a[2] < b[2] + b[4] and b[2] < a[2] + a[4]:
                    probs.append(f"boxes overlap: {a[0]} / {b[0]}")
        hit = lambda a, b: a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
        lines = []   # (rect around stroke, kind) incl. arrowheads
        for pts, kind in getattr(self, "segs", []):
            sw = 5 if kind == "accent" else 4
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                lines.append((min(x1, x2) - sw / 2, min(y1, y2) - sw / 2, abs(x2 - x1) + sw, abs(y2 - y1) + sw))
            (ex, ey) = pts[-1]; lines.append((ex - 10, ey - 10, 20, 20))       # arrowhead
        for pts, sw in getattr(self, "plain", []):
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                lines.append((min(x1, x2) - sw / 2, min(y1, y2) - sw / 2, abs(x2 - x1) + sw, abs(y2 - y1) + sw))
        M = self.masks
        for i, (t, mx, my, mw, mh) in enumerate(M):
            m = (mx, my, mw, mh)
            grown = (mx - self.GAP + 1, my - self.GAP + 1, mw + 2 * self.GAP - 2, mh + 2 * self.GAP - 2)
            for r in lines:
                if hit(grown, r): probs.append(f"label '{t}' closer than {self.GAP}px to a line or arrowhead")
            for (n, x, y, w, h) in self.boxes:
                inside = mx >= x and my >= y and mx + mw <= x + w and my + mh <= y + h
                if not inside and hit(grown, (x, y, w, h)): probs.append(f"label '{t}' closer than {self.GAP}px to node '{n}'")
            for (u, *r) in M[i + 1:]:
                if hit(m, r): probs.append(f"label '{t}' overlaps label '{u}'")
            for (u, *r) in self.tboxes:
                if hit(m, r): probs.append(f"label '{t}' overlaps text '{u}'")
            if mx < 0 or mx + mw > self.w or my < 0 or my + mh > self.h:
                probs.append(f"label '{t}' outside canvas")
        for (u, *r) in self.tboxes:
            for l in lines:
                if hit(r, l): probs.append(f"text '{u}' touches a line")
        for pts, kind in getattr(self, "segs", []):
            for k in range(len(pts) - 1):
                (x1, y1), (x2, y2) = pts[k], pts[k + 1]
                lo_x, hi_x, lo_y, hi_y = min(x1, x2), max(x1, x2), min(y1, y2), max(y1, y2)
                for (n, x, y, w, h) in B:
                    # strictly inside the box interior (2px tolerance at endpoints)
                    if lo_x < x + w - 2 and hi_x > x + 2 and lo_y < y + h - 2 and hi_y > y + 2:
                        ends_here = any(x - 2 <= px <= x + w + 2 and y - 2 <= py <= y + h + 2
                                        for px, py in (pts[0], pts[-1]))
                        if not ends_here or (0 < k < len(pts) - 2):
                            probs.append(f"arrow {pts[0]}->{pts[-1]} crosses '{n}'")
        for (n, x, y, w, h) in B:
            if x < 0 or y < 0 or x + w > self.w or y + h > self.h:
                probs.append(f"node '{n}' outside canvas")
        return probs

    def svg(self, extra_style=""):
        mk = "".join(
            f'<marker id="{self.slug}-{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="4" markerHeight="4" '
            f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>'
            for k, c in (("default", MUTED), ("accent", ACC), ("link", LINK), ("soft", SOFT)))
        body = "".join(self.zones + self.arrows + self.labels + self.nodes + self.texts)
        return (f'<svg class="fig" xmlns="http://www.w3.org/2000/svg" role="img" '
                f'aria-labelledby="{self.slug}-title {self.slug}-desc" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}"{extra_style}>'
                f'<title id="{self.slug}-title">{escape(self.title)}</title>'
                f'<desc id="{self.slug}-desc">{escape(self.desc)}</desc>'
                f'<defs>{mk}</defs>{body}</svg>')

    def fixed_svg(self):
        """svg() passed through diagram_fix: canvas margin, rounded corners (diagram-design radius), labels off their lines."""
        from diagram_fix import fix_svg
        out, rep = fix_svg(self.svg(), move_labels=False)  # labels are placed by on()
        for r in rep: print(self.slug, "LABEL:", r)
        return out

    def save(self, path):
        p = self.check()
        if p:
            print(self.slug, "GEOMETRY:", *p, sep="\n  ")
            if any("label" in x or "text" in x for x in p):
                raise SystemExit(f"{self.slug}: not saved, labels break the rules")
        open(path, "w").write(self.fixed_svg())
