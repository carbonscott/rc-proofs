#!/usr/bin/env python3
"""Draw the annotated screenshots from the pane snapshots run.sh took.

Vendored from carbonscott/ac (proof/end-to-end/shots.py) and changed here:
the terminal's own cursor is drawn as an orange block, as in the user's
terminal, so it is not mistaken for the plugin's reversed cell; a box can be
the reversed cell (rev=True) or the terminal cursor (cursor=True), both found
in the capture; meta epochs may be fractional. shots.py sets SHOTS and RUN
and calls main().

Reads RUN_DIR/shots/NAME.ansi (tmux capture-pane -e) and NAME.meta (epoch,
wall-clock time, cursor x y). Each box is found by searching the captured
text, never by pixel position. Writes RUN_DIR/png/NAME.png at 2x, and
RUN_DIR/shots.json: titles, legends and each box's place in the image, which
the proof page's zoom viewer uses."""
import html, json, os, re, socket, sys

RUN = sys.argv[1]
HOST = socket.gethostname()
COLOURS = ["#35c8ff", "#ff4f9a", "#5ee08a", "#c9a0ff"]   # none orange: orange is the cursor

# Each shot: what it proves, and boxes found by text. A box is the row with
# `find` (the last one if last=True), down to the next row with `to`; it spans
# the rows' text, from the match if from_match, or only the match if span.
# popup=True boxes the first popup frame (┌ to └) instead.
SHOTS = []   # set by shots.py

# --- capture-pane -e to cells ---------------------------------------------------
FG, BG = "#d4d7dd", "#121417"
BASE16 = ["#1d1f24", "#e05561", "#8cc265", "#d18f52", "#4aa5f0", "#c162de", "#42b3c2", "#d7dae0",
          "#5c6370", "#ff616e", "#a5e075", "#f0a45d", "#4dc4ff", "#de73ff", "#4cd1e0", "#ffffff"]

def xterm(n):
    if n < 16:
        return BASE16[n]
    if n < 232:
        n -= 16; lv = [0, 95, 135, 175, 215, 255]
        return "#%02x%02x%02x" % (lv[n // 36], lv[n // 6 % 6], lv[n % 6])
    g = 8 + 10 * (n - 232)
    return "#%02x%02x%02x" % (g, g, g)

TOKEN = re.compile(r"\x1b\[([0-9;:?]*)([A-Za-z])|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b.|([^\x1b])", re.S)

def sgr(st, params):
    ps = params.split(";") if params else ["0"]
    i = 0
    while i < len(ps):
        p = ps[i]
        if ":" in p:                                  # 38:2::r:g:b or 4:3
            sub = [int(x) if x else 0 for x in p.split(":")]
            if sub[0] in (38, 48):
                c = xterm(sub[2]) if sub[1] == 5 else "#%02x%02x%02x" % tuple(sub[-3:])
                st["fg" if sub[0] == 38 else "bg"] = c
            elif sub[0] == 4:
                st["u"] = sub[1] != 0
            i += 1; continue
        n = int(p or 0)
        if n == 0: st.update(fg=None, bg=None, b=0, d=0, i=0, u=0, r=0)
        elif n == 1: st["b"] = 1
        elif n == 2: st["d"] = 1
        elif n == 3: st["i"] = 1
        elif n == 4: st["u"] = 1
        elif n == 7: st["r"] = 1
        elif n == 22: st["b"] = st["d"] = 0
        elif n == 23: st["i"] = 0
        elif n == 24: st["u"] = 0
        elif n == 27: st["r"] = 0
        elif 30 <= n <= 37: st["fg"] = xterm(n - 30)
        elif 90 <= n <= 97: st["fg"] = xterm(n - 82)
        elif 40 <= n <= 47: st["bg"] = xterm(n - 40)
        elif 100 <= n <= 107: st["bg"] = xterm(n - 92)
        elif n == 39: st["fg"] = None
        elif n == 49: st["bg"] = None
        elif n in (38, 48) and i + 1 < len(ps):
            key = "fg" if n == 38 else "bg"
            if ps[i + 1] == "5":
                st[key] = xterm(int(ps[i + 2])); i += 2
            elif ps[i + 1] == "2":
                st[key] = "#%02x%02x%02x" % tuple(int(x or 0) for x in ps[i + 2:i + 5]); i += 4
        i += 1

def cells(path, width):
    text = open(path, encoding="utf-8", errors="replace").read()
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    st = dict(fg=None, bg=None, b=0, d=0, i=0, u=0, r=0)   # tmux carries state across lines
    grid = []
    for line in lines:
        row = []
        for m in TOKEN.finditer(line):
            if m.group(2) == "m":
                sgr(st, m.group(1))
            elif m.group(3) is not None:
                row.append((m.group(3), dict(st)))
        row = row[:width]
        row += [(" ", dict(fg=None, bg=None, b=0, d=0, i=0, u=0, r=0))] * (width - len(row))
        grid.append(row)
    return grid

def mix(a, b, t):
    a, b = [int(a[i:i + 2], 16) for i in (1, 3, 5)], [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x * t + y * (1 - t)) for x, y in zip(a, b))

def style(s):
    fg, bg = s["fg"] or FG, s["bg"]
    if s["r"]:
        fg, bg = bg or BG, fg
    if s["d"]:
        fg = mix(fg, bg or BG, 0.55)
    css = "color:%s" % fg
    if bg: css += ";background:%s" % bg
    if s["b"]: css += ";font-weight:700"
    if s["i"]: css += ";font-style:italic"
    if s["u"]: css += ";text-decoration:underline"
    return css

def row_html(row):
    out, run, cur = [], [], None
    def flush():
        if run:
            cls = ' class="bx"' if "\u2500" <= run[0] <= "\u259f" else ""
            out.append('<span%s style="%s">%s</span>' % (cls, cur[0], html.escape("".join(run))))
    for ch, s in row:
        key = (style(s), "\u2500" <= ch <= "\u259f")
        if key != cur:
            flush(); run = []
        cur = key; run.append(ch)
    flush()
    return "".join(out)

# --- finding boxes by text ------------------------------------------------------
def locate(b, text, sid, grid=None, cursor=None):
    if b.get("rev"):                          # the reversed cells, found by attribute
        hits = [(y, x) for y, row in enumerate(grid[:-1]) for x, (_, st) in enumerate(row) if st["r"]]
        if not hits:
            sys.exit("shots.py: %s: no reversed cell" % sid)
        return hits[0][0], hits[-1][0], min(x for _, x in hits), max(x for _, x in hits)
    if b.get("label"):                        # a one-key label (bold red, colour 196) by its letter
        for y, row in enumerate(grid[:-1]):
            for x, (ch, st) in enumerate(row):
                if ch == b["label"] and st["fg"] == xterm(196):
                    return y, y, x, x
        sys.exit("shots.py: %s: no label %r" % (sid, b["label"]))
    if b.get("cursor"):                       # the terminal's cursor, from tmux
        return cursor[1], cursor[1], cursor[0], cursor[0]
    rows = [r.rstrip() for r in text]
    def find(needle, start=0, last=False):
        hits = [i for i in range(start, len(rows)) if needle in rows[i]]
        if not hits:
            sys.exit("shots.py: %s: no row contains %r" % (sid, needle))
        return hits[-1] if last else hits[0]
    if b.get("popup"):
        r0 = find("┌"); r1 = find("└", r0 + 1)
        return r0, r1, rows[r0].index("┌"), max(rows[r0].rindex("┐"), rows[r1].rindex("┘"))
    r0 = find(b["find"], 0, b.get("last", False))
    r1 = find(b["to"], r0 + 1) if b.get("to") else r0
    c = rows[r0].index(b["find"])
    if b.get("chars"):                        # only the first n characters of the match
        return r0, r0, c, c + b["chars"] - 1
    if b.get("span"):
        return r0, r0, c, c + len(b["find"]) - 1
    c0 = c if b.get("from_match") else min(len(r) - len(r.lstrip()) for r in rows[r0:r1 + 1] if r.strip())
    return r0, r1, c0, max(len(r) for r in rows[r0:r1 + 1]) - 1

# --- page -----------------------------------------------------------------------
CSS = """
body{margin:0;background:#666;font-family:"IBM Plex Sans",sans-serif}
.card{width:max-content;background:#fff;margin:0 0 40px}
.bar{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:4px 24px;background:#1b1f26;color:#fff;padding:13px 18px 12px}
.bar .t{font-weight:600;font-size:21px;letter-spacing:-.005em}
.bar .p{font:13.5px "DejaVu Sans Mono",monospace;color:#a7b0bc;white-space:nowrap}
.tw{position:relative;background:#121417;padding:14px 22px 14px 44px}
.term{position:relative;z-index:1;font:15px/22px "DejaVu Sans Mono",monospace;white-space:pre;color:#d4d7dd;margin:0}
.term div{height:22px}
.term span{display:inline-block;height:22px;vertical-align:top}
.term span.bx{transform:scaleY(1.27)}   /* box-drawing glyphs fill the 22px row, as in a terminal */
.box{position:absolute;border:2px solid var(--c);border-radius:5px;box-shadow:0 0 0 1px rgba(0,0,0,.55)}
.dot,.ldot{width:21px;height:21px;border-radius:50%;background:var(--c);color:#111;font:700 13.5px/21px "IBM Plex Sans",sans-serif;text-align:center}
.ldot{width:23px;height:23px;line-height:23px;font-size:14px;margin-top:1px}
.dot{position:absolute;box-shadow:0 0 0 2px #121417}
.tag{position:absolute;background:var(--c);color:#111;font:600 13.5px/1 "IBM Plex Sans",sans-serif;padding:3px 7px 4px;border-radius:5px;white-space:nowrap;box-shadow:0 1px 0 rgba(0,0,0,.4)}
.cur{position:absolute;z-index:0;background:#f0a03c}   /* under the text, as a terminal draws it */
.box,.dot,.tag{z-index:2}
.legend{list-style:none;margin:0;padding:14px 22px 16px;display:grid;gap:9px;color:#1b1f26;font-size:17px;line-height:1.35}
.legend li{display:grid;grid-template-columns:23px 1fr;gap:12px;align-items:start;max-width:1000px}
"""

JS = r"""
(() => {
  const out = {};
  for (const card of document.querySelectorAll('.card')) {
    const tw = card.querySelector('.tw'), term = card.querySelector('.term');
    const probe = document.createElement('span'); probe.textContent = 'M'.repeat(100); term.appendChild(probe);
    const cw = probe.getBoundingClientRect().width / 100; probe.remove();
    card.style.width = Math.ceil(110 * cw + 44 + 22) + 'px';      // the terminal's width; titles wrap
    const lh = 22, padL = 44, padT = 14;
    const spec = JSON.parse(card.dataset.spec), text = JSON.parse(card.dataset.text);
    const W = tw.clientWidth, H = tw.clientHeight;
    const taken = [];
    const hit = (a, b) => a.x < b.x + b.w - 3 && b.x < a.x + a.w - 3 && a.y < b.y + b.h - 3 && b.y < a.y + a.h - 3;
    const coversText = r => {
      const r0 = Math.floor((r.y + 3 - padT) / lh), r1 = Math.floor((r.y + r.h - 4 - padT) / lh);
      const c0 = Math.floor((r.x - padL) / cw), c1 = Math.floor((r.x + r.w - 1 - padL) / cw);
      for (let i = Math.max(0, r0); i <= Math.min(text.length - 1, r1); i++)
        if (text[i].slice(Math.max(0, c0), Math.max(0, c1 + 1)).trim()) return true;
      return false;
    };
    const boxes = spec.boxes.map(b => ({x: padL + b.c0 * cw - 5, y: padT + b.r0 * lh + 0.5, w: (b.c1 - b.c0 + 1) * cw + 10, h: (b.r1 - b.r0 + 1) * lh - 1}));
    boxes.forEach((r, i) => {
      const b = spec.boxes[i];
      const el = document.createElement('div'); el.className = 'box'; el.style.cssText = `--c:${b.color};left:${r.x}px;top:${r.y}px;width:${r.w}px;height:${r.h}px`; tw.appendChild(el);
      taken.push(r);
    });
    boxes.forEach((r, i) => {                 // the number: left of the box, else on its top-left corner
      const b = spec.boxes[i], c = [];
      for (let k = 0; k < (b.r1 - b.r0 + 1); k++) c.push({x: r.x - 28, y: r.y + k * lh + lh / 2 - 11, w: 21, h: 21});
      c.push({x: 12, y: r.y + lh / 2 - 11, w: 21, h: 21}, {x: r.x - 10, y: r.y - 10.5, w: 21, h: 21});
      const others = taken.filter(q => q !== r), ok = p => p.x >= 2 && !others.some(q => hit(p, q));
      const p = c.find(p => ok(p) && !coversText(p)) || c.find(ok) || c[0];
      const d = document.createElement('div'); d.className = 'dot'; d.textContent = b.n;
      d.style.cssText = `--c:${b.color};left:${p.x}px;top:${p.y}px`; tw.appendChild(d);
      taken.push(p);
    });
    spec.boxes.forEach((b, i) => {
      const r = boxes[i], t = document.createElement('div'); t.className = 'tag'; t.textContent = b.tag; t.style.setProperty('--c', b.color);
      t.style.left = '0px'; t.style.top = '0px'; tw.appendChild(t);
      const tw_ = t.offsetWidth, th = t.offsetHeight, c = [];
      for (let k = 0; k < (b.r1 - b.r0 + 1); k++) c.push({x: r.x + r.w + 8, y: r.y + k * lh + (lh - th) / 2});
      c.push({x: r.x + r.w - tw_, y: r.y - th - 3}, {x: r.x, y: r.y - th - 3}, {x: r.x + r.w - tw_, y: r.y + r.h + 3}, {x: r.x, y: r.y + r.h + 3}, {x: r.x + r.w - tw_ - 6, y: r.y + 3});
      const inside = p => p.x >= 4 && p.y >= 2 && p.x + tw_ <= W - 4 && p.y + th <= H - 2;
      const cand = c.map(p => ({...p, w: tw_, h: th})).filter(inside);
      const free = p => !taken.some(q => hit(p, q));
      const pick = cand.find(p => free(p) && !coversText(p)) || cand.find(free) || cand[0] || {x: r.x, y: r.y, w: tw_, h: th};
      t.style.left = pick.x + 'px'; t.style.top = pick.y + 'px'; taken.push(pick);
    });
    if (spec.cursor) {
      const [cx, cy] = spec.cursor;
      if (cy < text.length) { const c = document.createElement('div'); c.className = 'cur';
        c.style.cssText = `left:${padL + cx * cw}px;top:${padT + cy * lh}px;width:${cw}px;height:${lh}px`; tw.insertBefore(c, tw.firstChild); }
    }
    const cr = card.getBoundingClientRect(), tr = tw.getBoundingClientRect();
    out[card.id.slice(5)] = {w: cr.width, h: cr.height, boxes: boxes.map(r => ({x: r.x + tr.left - cr.left, y: r.y + tr.top - cr.top, w: r.w, h: r.h}))};
  }
  return out;
})()
"""

def main():
    os.makedirs(os.path.join(RUN, "png"), exist_ok=True)
    cards, meta = [], []
    for s in SHOTS:
        base = os.path.join(RUN, "shots", s["id"])
        grid = cells(base + ".ansi", 110)
        text = ["".join(ch for ch, _ in row) for row in grid]
        if s.get("crop"):                             # outside tmux: drop the empty rows below
            last = max(i for i, r in enumerate(text) if r.strip())
            grid, text = grid[:last + 2], text[:last + 2]
        epoch, hhmmss, zone, cx, cy = open(base + ".meta").read().split()
        boxes = []
        for n, b in enumerate(s["boxes"], 1):
            r0, r1, c0, c1 = locate(b, text, s["id"], grid, (int(cx), int(cy)))
            boxes.append(dict(n=n, color=COLOURS[n - 1], tag=b["tag"], text=b["text"], r0=r0, r1=r1, c0=c0, c1=c1))
        prov = "%s · %s %s · %s" % (HOST, hhmmss, zone, s["where"])
        spec = dict(boxes=boxes, cursor=[int(cx), int(cy)])
        legend = "".join('<li><span class="ldot" style="--c:%s">%d</span><span>%s</span></li>' % (b["color"], b["n"], html.escape(b["text"])) for b in boxes)
        cards.append('<div class="card" id="shot-%s" data-spec="%s" data-text="%s"><div class="bar"><div class="t">%s</div><div class="p">%s</div></div>'
                     '<div class="tw"><pre class="term">%s</pre></div><ol class="legend">%s</ol></div>' % (
                         s["id"], html.escape(json.dumps(spec)), html.escape(json.dumps(text)), html.escape(s["title"]), html.escape(prov),
                         "".join("<div>%s</div>" % row_html(r) for r in grid), legend))
        meta.append(dict(id=s["id"], title=s["title"], prov=prov, epoch=float(epoch), time="%s %s" % (hhmmss, zone),
                         legend=[dict(n=b["n"], color=b["color"], tag=b["tag"], text=b["text"]) for b in boxes]))
    page = "<!DOCTYPE html><meta charset=utf-8><style>%s</style>%s" % (CSS, "".join(cards))
    with open(os.path.join(RUN, "shots.html"), "w") as f:
        f.write(page)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or None)   # any local Chromium
        pg = br.new_page(device_scale_factor=2, viewport={"width": 1200, "height": 900})
        pg.goto("file://" + os.path.abspath(os.path.join(RUN, "shots.html")))
        pg.evaluate("document.fonts.ready")
        geo = pg.evaluate(JS)
        for m in meta:
            pg.locator("#shot-" + m["id"]).screenshot(path=os.path.join(RUN, "png", m["id"] + ".png"))
            g = geo[m["id"]]
            m["w"], m["h"] = round(g["w"] * 2), round(g["h"] * 2)   # image pixels, at 2x
            for item, r in zip(m["legend"], g["boxes"]):
                item["rect"] = [round(v * 2) for v in (r["x"], r["y"], r["w"], r["h"])]
        br.close()
    with open(os.path.join(RUN, "shots.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print("%d screenshots in %s" % (len(meta), os.path.join(RUN, "png")))


