"""Top-view floor-plan illustrations for the AGV parking deck (Cylos Swiss profile).

A scene is a grid map: aisles (light grey lanes with node dots), rack blocks, stations,
park spots, chargers, AGVs and routes. Coordinates are (col, row) grid cells.
Colour rules: the focal idle AGV and its route are red (one accent group);
other parked AGVs are ink; a working AGV that gets in the story is steel blue.
"""
from html import escape

INK = "#111111"; MUTED = "#3D3D3D"; SOFT = "#6E6E6E"; PAPER = "#FFFFFF"; PAPER2 = "#F4F4F2"
ACC = "#C8241B"; BLUE = "#1F4E8C"; RACK = "#E2E2E0"; DOT = "#B5B5B3"; TINT = "rgba(200,36,27,0.10)"
SANS = "Inter, system-ui, sans-serif"


class Floor:
    def __init__(self, slug, cols, rows, cell=60, pad=(0, 0, 0, 0), legend=None, title="", desc=""):
        self.slug, self.cols, self.rows, self.c = slug, cols, rows, cell
        self.pt, self.pr, self.pb, self.pl = pad
        self.legend = legend
        self.title, self.desc = title, desc
        self.L = {k: [] for k in ("floor", "heat", "aisle", "dots", "fixed", "routes", "agv", "marks", "text")}
        self.aisles = set()
        self.mini = cell < 36

    # geometry ---------------------------------------------------------------
    def xy(self, col, row):
        return self.pl + col * self.c, self.pt + row * self.c

    def mid(self, col, row):
        x, y = self.xy(col, row)
        return x + self.c / 2, y + self.c / 2

    @property
    def W(self):
        return self.pl + self.cols * self.c + self.pr

    @property
    def H(self):
        return self.pt + self.rows * self.c + self.pb + (64 if self.legend else 0)

    # floor ------------------------------------------------------------------
    def aisle(self, c0, r0, c1, r1):
        """Mark a rectangle of cells as aisle (inclusive)."""
        for c in range(min(c0, c1), max(c0, c1) + 1):
            for r in range(min(r0, r1), max(r0, r1) + 1):
                self.aisles.add((c, r))

    def racks(self, c0, r0, c1, r1, label="Racks"):
        x, y = self.xy(c0, r0); w = (c1 - c0 + 1) * self.c; h = (r1 - r0 + 1) * self.c
        s = [f'<rect x="{x+4}" y="{y+4}" width="{w-8}" height="{h-8}" fill="{RACK}"/>']
        # rack rows as thin lines
        n = r1 - r0 + 1
        for i in range(1, n):
            yy = y + i * self.c
            s.append(f'<line x1="{x+4}" y1="{yy}" x2="{x+w-4}" y2="{yy}" stroke="#CFCFCB" stroke-width="2"/>')
        if label and not self.mini:
            s.append(f'<text x="{x+w/2}" y="{y+h/2+8}" fill="{SOFT}" font-family="{SANS}" font-size="22" '
                     f'text-anchor="middle">{escape(label)}</text>')
        self.L["floor"].append("".join(s))

    def heat(self, col, row, strength=1.0):
        """Shade a cell to show demand (tinted red)."""
        x, y = self.xy(col, row)
        a = 0.08 + 0.24 * strength
        self.L["heat"].append(f'<rect x="{x}" y="{y}" width="{self.c}" height="{self.c}" fill="rgba(200,36,27,{a:.2f})"/>')

    def _draw_aisles(self):
        for (c, r) in self.aisles:
            x, y = self.xy(c, r)
            self.L["aisle"].append(f'<rect x="{x}" y="{y}" width="{self.c}" height="{self.c}" fill="{PAPER2}"/>')
            cx, cy = self.mid(c, r)
            if not self.mini:
                self.L["dots"].append(f'<circle cx="{cx}" cy="{cy}" r="4" fill="{DOT}"/>')
        # thin links between neighbouring aisle nodes
        for (c, r) in self.aisles:
            for dc, dr in ((1, 0), (0, 1)):
                if (c + dc, r + dr) in self.aisles:
                    x1, y1 = self.mid(c, r); x2, y2 = self.mid(c + dc, r + dr)
                    self.L["aisle"].append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#DADAD6" stroke-width="2"/>')

    # fixed things -----------------------------------------------------------
    def _pocket(self, col, row):
        if (col, row) not in self.aisles:
            x, y = self.xy(col, row)
            self.L["aisle"].append(f'<rect x="{x}" y="{y}" width="{self.c}" height="{self.c}" fill="{PAPER2}"/>')

    def station(self, col, row, name, color=INK):
        self._pocket(col, row)
        x, y = self.xy(col, row); i = self.c * 0.1
        sw = 2 if self.mini else 3
        self.L["fixed"].append(
            f'<rect x="{x+i}" y="{y+i}" width="{self.c-2*i}" height="{self.c-2*i}" fill="{PAPER}" stroke="{color}" stroke-width="{sw}"/>')
        if self.mini: return
        self.L["fixed"].append(
            f'<text x="{x+self.c/2}" y="{y+self.c/2+8}" fill="{color}" font-family="{SANS}" font-size="22" font-weight="600" '
            f'text-anchor="middle">{escape(name)}</text>')

    def spot(self, col, row, label="P", color=INK, chosen=False):
        self._pocket(col, row)
        x, y = self.xy(col, row); i = self.c * 0.12
        fill = TINT if chosen else PAPER
        stroke = ACC if chosen else color
        da = "3,2" if self.mini else "7,5"
        self.L["fixed"].append(
            f'<rect x="{x+i}" y="{y+i}" width="{self.c-2*i}" height="{self.c-2*i}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{1.5 if self.mini else 2.5}" stroke-dasharray="{da}"/>')
        if self.mini or not label: return
        self.L["fixed"].append(
            f'<text x="{x+self.c/2}" y="{y+self.c/2+8}" fill="{stroke if chosen else SOFT}" font-family="{SANS}" font-size="22" '
            f'font-weight="600" text-anchor="middle">{escape(label)}</text>')

    def charger(self, col, row):
        self._pocket(col, row)
        x, y = self.xy(col, row); i = self.c * 0.12
        self.L["fixed"].append(
            f'<rect x="{x+i}" y="{y+i}" width="{self.c-2*i}" height="{self.c-2*i}" fill="{RACK}" stroke="{INK}" stroke-width="{1.5 if self.mini else 2.5}"/>')
        if self.mini: return
        self.L["fixed"].append(
            f'<text x="{x+self.c/2}" y="{y+self.c/2+8}" fill="{MUTED}" font-family="{SANS}" font-size="22" font-weight="600" '
            f'text-anchor="middle">C</text>')

    # vehicles ---------------------------------------------------------------
    def agv(self, col, row, color=INK, heading="e", label=None, ghost=False):
        """AGV as a filled square with a white heading notch. ghost = dashed outline (past position)."""
        x, y = self.xy(col, row); i = self.c * 0.2; s = self.c - 2 * i
        if ghost:
            self.L["agv"].append(f'<rect x="{x+i}" y="{y+i}" width="{s}" height="{s}" fill="none" stroke="{color}" '
                                 f'stroke-width="2.5" stroke-dasharray="5,4"/>')
            return
        cx, cy = x + self.c / 2, y + self.c / 2; t = s * 0.26
        tri = {"e": [(cx + t, cy), (cx - t * 0.6, cy - t), (cx - t * 0.6, cy + t)],
               "w": [(cx - t, cy), (cx + t * 0.6, cy - t), (cx + t * 0.6, cy + t)],
               "n": [(cx, cy - t), (cx - t, cy + t * 0.6), (cx + t, cy + t * 0.6)],
               "s": [(cx, cy + t), (cx - t, cy - t * 0.6), (cx + t, cy - t * 0.6)]}[heading]
        pts = " ".join(f"{a:.1f},{b:.1f}" for a, b in tri)
        out = (f'<rect x="{x+i}" y="{y+i}" width="{s}" height="{s}" fill="{color}"/>'
               f'<polygon points="{pts}" fill="{PAPER}"/>')
        self.L["agv"].append(out)
        if label:
            self.note(col, row, label, color=color)

    # routes -----------------------------------------------------------------
    def route(self, cells, color=ACC, dashed=True, width=None, end=True, start_off=0.32, end_off=0.32, loop=False):
        width = width or (3 if self.mini else 5)
        pts = [self.mid(*c) for c in cells]
        if not loop:
            def shorten(a, b, d):
                ax, ay = a; bx, by = b; dx = bx - ax; dy = by - ay; L = (dx * dx + dy * dy) ** 0.5 or 1
                return ax + dx / L * d, ay + dy / L * d
            pts[0] = shorten(pts[0], pts[1], self.c * start_off)
            pts[-1] = shorten(pts[-1], pts[-2], self.c * end_off)
        d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + (" Z" if loop else "")
        key = {ACC: "acc", BLUE: "blue", INK: "ink", MUTED: "muted", SOFT: "soft"}.get(color, "acc")
        dash = (' stroke-dasharray="5,4"' if self.mini else ' stroke-dasharray="12,9"') if dashed else ""
        mk = f' marker-end="url(#{self.slug}-{key})"' if end else ""
        self.L["routes"].append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" '
                                f'stroke-linejoin="round"{dash}{mk}/>')

    def chevrons(self, cells, color=ACC):
        """Small direction arrows on a loop (circulatory policy)."""
        for (a, b) in zip(cells, cells[1:] + cells[:1]):
            (x1, y1), (x2, y2) = self.mid(*a), self.mid(*b)
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2; dx, dy = x2 - x1, y2 - y1
            L = (dx * dx + dy * dy) ** 0.5 or 1; ux, uy = dx / L, dy / L; s = 4 if self.mini else 9
            p = [(mx + ux * s, my + uy * s), (mx - ux * s - uy * s, my - uy * s + ux * s), (mx - ux * s + uy * s, my - uy * s - ux * s)]
            self.L["routes"].append(f'<polygon points="{" ".join(f"{u:.1f},{v:.1f}" for u, v in p)}" fill="{color}"/>')

    # marks and text -----------------------------------------------------------
    def note(self, col, row, text, dx=0, dy=-0.62, color=MUTED, size=22, anchor="middle", weight=600, boxed=True):
        cx, cy = self.mid(col, row); x = cx + dx * self.c; y = cy + dy * self.c + size * 0.35
        w = len(text) * size * (0.54 if weight >= 600 else 0.51) + 18
        rx = x - w / 2 if anchor == "middle" else (x - 8 if anchor == "start" else x - w + 8)
        box = (f'<rect x="{rx:.0f}" y="{y - size - 1:.0f}" width="{w:.0f}" height="{size + 11}" fill="{PAPER}" '
               f'stroke="{color}" stroke-width="1.5"/>') if boxed else ""
        self.L["text"].append(box + f'<text x="{x:.0f}" y="{y:.0f}" fill="{color}" font-family="{SANS}" font-size="{size}" '
                              f'font-weight="{weight}" text-anchor="{anchor}">{escape(text)}</text>')

    def text_at(self, x, y, text, color=MUTED, size=22, anchor="start", weight=500):
        self.L["text"].append(f'<text x="{x:.0f}" y="{y:.0f}" fill="{color}" font-family="{SANS}" font-size="{size}" '
                              f'font-weight="{weight}" text-anchor="{anchor}">{escape(text)}</text>')

    def cross(self, col, row, color=ACC):
        cx, cy = self.mid(col, row); s = self.c * 0.3
        self.L["marks"].append(f'<path d="M{cx-s} {cy-s}L{cx+s} {cy+s}M{cx+s} {cy-s}L{cx-s} {cy+s}" stroke="{color}" stroke-width="6"/>')

    def reserved(self, col, row, color=BLUE):
        x, y = self.xy(col, row); i = self.c * 0.08
        fill = "rgba(31,78,140,0.10)" if color == BLUE else TINT
        self.L["heat"].append(f'<rect x="{x+i}" y="{y+i}" width="{self.c-2*i}" height="{self.c-2*i}" fill="{fill}" '
                              f'stroke="{color}" stroke-width="2.5"/>')

    def ring(self, col, row, color=ACC):
        cx, cy = self.mid(col, row)
        self.L["marks"].append(f'<circle cx="{cx}" cy="{cy}" r="{self.c*0.5}" fill="none" stroke="{color}" stroke-width="3"/>')

    def outline(self, c0, r0, c1, r1, color=MUTED, label=None, dash="6,5"):
        x, y = self.xy(c0, r0); w = (c1 - c0 + 1) * self.c; h = (r1 - r0 + 1) * self.c
        self.L["marks"].append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{color}" '
                               f'stroke-width="2" stroke-dasharray="{dash}"/>')

    # legend -----------------------------------------------------------------
    def _legend(self):
        items = self.legend
        y = self.pt + self.rows * self.c + self.pb + 22
        x = self.pl
        out = []
        for kind in items:
            s = 30
            if kind == "idle":
                out.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{ACC}"/>'); lab = "Idle AGV"
            elif kind == "parked":
                out.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{INK}"/>'); lab = "Other idle AGV"
            elif kind == "busy":
                out.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{BLUE}"/>'); lab = "Working AGV"
            elif kind == "spot":
                out.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{PAPER}" stroke="{INK}" stroke-width="2" stroke-dasharray="6,4"/>'); lab = "Park spot"
            elif kind == "charger":
                out.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{RACK}" stroke="{INK}" stroke-width="2"/>'); lab = "Charger"
            elif kind == "station":
                out.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>'); lab = "Station"
            elif kind == "route":
                out.append(f'<line x1="{x}" y1="{y+s/2}" x2="{x+s+10}" y2="{y+s/2}" stroke="{ACC}" stroke-width="5" stroke-dasharray="10,7"/>'); s += 10; lab = "Idle trip"
            elif kind == "reserved":
                out.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="rgba(31,78,140,0.10)" stroke="{BLUE}" stroke-width="2.5"/>'); lab = "Reserved node"
            elif kind == "demand":
                out.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="rgba(200,36,27,0.20)"/>'); lab = "High demand"
            else:
                continue
            out.append(f'<text x="{x+s+12}" y="{y+23}" fill="{MUTED}" font-family="{SANS}" font-size="22">{lab}</text>')
            x += s + 12 + len(lab) * 22 * 0.56 + 34
        self.L["text"].append("".join(out))

    def svg(self, style=""):
        self._draw_aisles()
        if self.legend:
            self._legend()
        mk = "".join(
            f'<marker id="{self.slug}-{k}" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="3.6" markerHeight="3.6" '
            f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>'
            for k, c in (("acc", ACC), ("blue", BLUE), ("ink", INK), ("muted", MUTED), ("soft", SOFT)))
        order = ("floor", "aisle", "heat", "dots", "fixed", "routes", "agv", "marks", "text")
        body = "".join("".join(self.L[k]) for k in order)
        st = f' style="{style}"' if style else ""
        return (f'<svg class="fig" xmlns="http://www.w3.org/2000/svg" role="img" width="{self.W}" height="{self.H}" '
                f'viewBox="0 0 {self.W} {self.H}"{st} aria-labelledby="{self.slug}-t {self.slug}-d">'
                f'<title id="{self.slug}-t">{escape(self.title)}</title><desc id="{self.slug}-d">{escape(self.desc)}</desc>'
                f'<defs>{mk}</defs>{body}</svg>')


# ---------------------------------------------------------------------------
# The shared warehouse used by every policy slide (15 x 9 cells):
#   row 0 top stations, row 1 top aisle, rows 2-6 racks + cross aisle at col 7,
#   row 7 bottom aisle, row 8 bottom stations; col 1 / col 13 side aisles,
#   col 0 left bay (central zone), col 14 right bay.
STATIONS = {"S1": (3, 0), "S2": (7, 0), "S3": (11, 0), "S4": (3, 8), "S5": (7, 8), "S6": (11, 8)}
LOOP = ([(c, 1) for c in range(1, 14)] + [(13, r) for r in range(2, 8)] +
        [(c, 7) for c in range(12, 0, -1)] + [(1, r) for r in range(6, 1, -1)])


def warehouse(slug, cell=60, legend=None, title="", desc="", rack_label="Racks", stations=True, pad=None):
    pad = pad or (0, 0 if cell < 36 else 40, 0, 0 if cell < 36 else 40)
    f = Floor(slug, 15, 9, cell, pad=pad, legend=legend, title=title, desc=desc)
    f.aisle(1, 1, 13, 1); f.aisle(1, 7, 13, 7); f.aisle(1, 1, 1, 7); f.aisle(13, 1, 13, 7); f.aisle(7, 1, 7, 7)
    f.racks(2, 2, 6, 6, rack_label); f.racks(8, 2, 12, 6, rack_label)
    if stations:
        for n, (c, r) in STATIONS.items():
            f.station(c, r, n)
    return f
