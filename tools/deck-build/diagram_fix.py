"""Bring a diagram SVG in line with diagram-design's rules (used by dd.py and to update live decks).

1. Canvas margin: the viewBox gets an 8px margin on every side, so the strokes of edge boxes are not clipped
   (a stroke is centred on the box edge, so half of it fell outside a viewBox that started at 0).
2. Rounded corners: node boxes rx=9 (diagram-design radius-md 6, x1.5 for 1920x1080 slides), zones rx=12.
   The opaque paper mask under a node gets the same radius so no square corner shows.
3. Label gap: an arrow label must sit beside its connector with a visible 6-10px gap, never on the line.
   A label whose mask touches a connector is moved above a horizontal segment (or below if that is blocked),
   or to the right of a vertical segment (or left). Problems that cannot be solved are reported.

Usage as a script: diagram_fix.py <in.html> <out.html>  (fixes every <svg class="...fig..."> in the file)
"""
import re, sys

NODE_RX, ZONE_RX, PAD, GAP = 9, 12, 8, 8
NUM = r'-?\d+(?:\.\d+)?'


def _attrs(tag):
    return dict(re.findall(r'([\w:-]+)\s*=\s*"([^"]*)"', tag)) | dict(re.findall(r"([\w:-]+)\s*=\s*'([^']*)'", tag))


def _f(a, k, d=0.0):
    try:
        return float(a.get(k, d))
    except ValueError:
        return d


def _segments(body):
    segs = []
    body_nodefs = re.sub(r'<defs>.*?</defs>', '', body, flags=re.S)
    for tag in re.findall(r'<path\b[^>]*>', body_nodefs):
        a = _attrs(tag)
        if not a.get('stroke') or a.get('fill', 'none') not in ('none',):
            continue
        toks = re.findall(r'[MLQHVZmlqhvz]|' + NUM, a.get('d', ''))
        pts, cur, cmd, i = [], None, None, 0
        while i < len(toks):
            t = toks[i]
            if t.isalpha():
                cmd = t; i += 1; continue
            if cmd in ('M', 'L'):
                p = (float(toks[i]), float(toks[i + 1])); i += 2
                if cmd == 'L' and cur: segs.append((cur, p))
                cur = p
                if cmd == 'M': cmd = 'L'
            elif cmd == 'Q':
                p = (float(toks[i + 2]), float(toks[i + 3])); i += 4
                if cur: segs.append((cur, p))
                cur = p
            else:
                i += 1
    for tag in re.findall(r'<line\b[^>]*>', body_nodefs):
        a = _attrs(tag)
        segs.append(((_f(a, 'x1'), _f(a, 'y1')), (_f(a, 'x2'), _f(a, 'y2'))))
    # keep only axis-aligned segments of some length (rounded corners create tiny diagonal bits)
    out = []
    for (x1, y1), (x2, y2) in segs:
        if abs(y1 - y2) < 0.5 and abs(x1 - x2) > 6: out.append(('h', y1, min(x1, x2), max(x1, x2)))
        elif abs(x1 - x2) < 0.5 and abs(y1 - y2) > 6: out.append(('v', x1, min(y1, y2), max(y1, y2)))
    return out


def _hits(r, seg, m=0.0):
    x, y, w, h = r
    k, c, lo, hi = seg
    if k == 'h':
        return y - m <= c <= y + h + m and lo < x + w and hi > x
    return x - m <= c <= x + w + m and lo < y + h and hi > y


def _overlap(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def fix_svg(svg, move_labels=True):
    report = []
    head = re.match(r'<svg\b[^>]*>', svg).group(0)
    body = svg[len(head):]
    a = _attrs(head)
    vb = [float(v) for v in re.findall(NUM, a.get('viewBox', ''))]
    if len(vb) == 4 and vb[0] == 0 and vb[1] == 0:
        W, H = vb[2], vb[3]
        nh = head.replace(a['viewBox'], f'{-PAD:g} {-PAD:g} {W + 2 * PAD:g} {H + 2 * PAD:g}', 1)
        for k in ('width', 'height'):
            if k in a and re.fullmatch(NUM, a[k]):
                nh = re.sub(rf'\b{k}="{a[k]}"', f'{k}="{float(a[k]) + 2 * PAD:g}"', nh, count=1)
        head = nh
    else:
        W, H = (vb[2], vb[3]) if len(vb) == 4 else (1e9, 1e9)

    # --- rounded corners -------------------------------------------------
    rects = list(re.finditer(r'<rect\b[^>]*?/?>', body))
    geo = lambda t: tuple(round(_f(_attrs(t), k), 1) for k in ('x', 'y', 'width', 'height'))
    stroked = {geo(m.group(0)) for m in rects if _attrs(m.group(0)).get('stroke') not in (None, 'none')}
    nodes = [g for g in stroked]

    def round_rect(m):
        t = m.group(0); at = _attrs(t)
        if 'rx' in at: return t
        g = geo(t)
        fill = at.get('fill', '').upper()
        if g in stroked:
            r = NODE_RX
        elif fill in ('#F4F4F2',) and at.get('stroke') in (None, 'none') and g[2] > 200 and g[3] > 150:
            r = ZONE_RX
        else:
            return t
        return t.replace('<rect', f'<rect rx="{r}"', 1)
    body = re.sub(r'<rect\b[^>]*?/?>', round_rect, body)

    # --- label gap ---------------------------------------------------------
    segs = _segments(body)
    zones = [geo(m.group(0)) for m in re.finditer(r'<rect\b[^>]*?/?>', body)
             if _attrs(m.group(0)).get('fill', '').upper() == '#F4F4F2' and _attrs(m.group(0)).get('stroke') in (None, 'none')
             and _f(_attrs(m.group(0)), 'width') > 200 and _f(_attrs(m.group(0)), 'height') > 150]
    pair_re = re.compile(r'(<rect\b[^>]*?/>)(\s*)(<text\b[^>]*>.*?</text>)', re.S)
    labels = []
    for m in pair_re.finditer(body):
        ra = _attrs(m.group(1))
        if ra.get('fill', '').upper() not in ('#FFFFFF', '#FFF', 'WHITE') or ra.get('stroke') not in (None, 'none'):
            continue
        r = (_f(ra, 'x'), _f(ra, 'y'), _f(ra, 'width'), _f(ra, 'height'))
        if r in stroked or any(abs(r[0] - g[0]) < .2 and abs(r[1] - g[1]) < .2 and abs(r[2] - g[2]) < .2 for g in nodes):
            continue  # node mask, not a label
        labels.append((m, r))
    placed = [r for _, r in labels]
    edits = []
    for idx, (m, r) in enumerate(labels):
        on = [s for s in segs if _hits(r, s, 1)] if move_labels else []
        if not on:
            if any(r[0] >= z[0] - 1 and r[1] >= z[1] - 1 and r[0] + r[2] <= z[0] + z[2] + 1 and r[1] + r[3] <= z[1] + z[3] + 1 for z in zones):
                edits.append((m.start(), m.end(), re.sub(r'fill="[^"]*"', 'fill="#F4F4F2"', m.group(1), count=1) + m.group(2) + m.group(3)))
            continue
        x, y, w, h = r
        cands = []
        for s in on:
            k, c = s[0], s[1]
            if k == 'h': cands += [(0, c - GAP - (y + h)), (0, c + GAP - y)]
            else: cands += [(c + GAP + 2 - x, 0), (c - GAP - 2 - (x + w), 0)]
        best = None
        for dx, dy in cands:
            nr = (x + dx, y + dy, w, h)
            bad = sum(_hits(nr, s, GAP - 2) for s in segs) * 3 + sum(_overlap(nr, n) for n in nodes) * 5 \
                + sum(_overlap(nr, p) for j, p in enumerate(placed) if j != idx) * 4 \
                + (nr[0] < -PAD or nr[1] < -PAD or nr[0] + w > W + PAD or nr[1] + h > H + PAD) * 5
            if best is None or bad < best[0]: best = (bad, dx, dy)
        bad, dx, dy = best
        txt = re.sub(r'<text\b[^>]*>', lambda q: re.sub(r'<[^>]+>', '', q.group(0)), m.group(3))
        if bad: report.append(f'label "{re.sub(r"<[^>]+>", "", m.group(3)).strip()}" moved but still close to something (score {bad})')
        placed[idx] = (x + dx, y + dy, w, h)

        def mv(tag, keys, d):
            for k in keys:
                at = _attrs(tag)
                if k in at:
                    tag = re.sub(rf'\b{k}="{re.escape(at[k])}"', f'{k}="{float(at[k]) + d:g}"', tag, count=1)
            return tag
        rect = mv(mv(m.group(1), ['x'], dx), ['y'], dy)
        # the mask takes the colour of what is behind it (a zone wash, or paper), so it never shows as a white block
        nr = placed[idx]
        under = [z for z in zones if nr[0] >= z[0] - 1 and nr[1] >= z[1] - 1 and nr[0] + nr[2] <= z[0] + z[2] + 1 and nr[1] + nr[3] <= z[1] + z[3] + 1]
        if under:
            rect = re.sub(r'fill="[^"]*"', 'fill="#F4F4F2"', rect, count=1)
        ttag = re.match(r'<text\b[^>]*>', m.group(3)).group(0)
        ntag = mv(mv(ttag, ['x'], dx), ['y'], dy)
        edits.append((m.start(), m.end(), rect + m.group(2) + ntag + m.group(3)[len(ttag):]))
    for s, e, rep in sorted(edits, reverse=True):
        body = body[:s] + rep + body[e:]
    return head + body, report


def fix_html(h):
    reports = []
    def one(m):
        s, rep = fix_svg(m.group(0))
        reports.extend(rep)
        return s
    h2 = re.sub(r'<svg\b[^>]*class="[^"]*\bfig\b[^"]*"[^>]*>.*?</svg>', one, h, flags=re.S)
    return h2, reports


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    out, rep = fix_html(open(src).read())
    open(dst, 'w').write(out)
    print('\n'.join(rep) or 'no problems')
