"""Render tmux capture-pane -e snapshots to annotated PNGs.
Cells are drawn exactly as tmux captured them; boxes are located by searching the
captured text (never by guessed pixel positions). Rendered with Playwright at 2x."""
import json, html, re, sys
from ansi import parse, text

BASE16 = ['#2e3436', '#cc0000', '#4e9a06', '#c4a000', '#3465a4', '#75507b', '#06989a', '#d3d7cf',
          '#555753', '#ef2929', '#8ae234', '#fce94f', '#729fcf', '#ad7fa8', '#34e2e2', '#eeeeec']
def c256(n):
    if isinstance(n, str): return n
    if n < 16: return BASE16[n]
    if n < 232:
        n -= 16; lv = [0, 95, 135, 175, 215, 255]
        return '#%02x%02x%02x' % (lv[n // 36], lv[(n // 6) % 6], lv[n % 6])
    v = 8 + 10 * (n - 232); return '#%02x%02x%02x' % (v, v, v)

THEMES = {'dark': dict(fg='#d0d0d0', bg='#121417'), 'light': dict(fg='#1c1c1c', bg='#fbfbf8')}
COLORS = ['#ff9f1c', '#2ec4b6', '#e71d73', '#7b9cff']

def row_of(rows, needle, start=0):
    for i in range(start, len(rows)):
        if needle in text(rows[i]): return i
    raise SystemExit(f'not found: {needle!r}')

def render_rows(rows, theme):
    th = THEMES[theme]; out = []
    for r in rows:
        spans, prev, buf = [], None, ''
        def flush():
            if not buf: return
            fg, bg, bold, rev = prev
            f = c256(fg) if fg is not None else th['fg']; b = c256(bg) if bg is not None else None
            if rev: f, b = (b or th['bg']), f
            st = f'color:{f};' + (f'background:{b};' if b else '') + ('font-weight:700;' if bold else '')
            spans.append(f'<span style="{st}">{html.escape(buf)}</span>')
        for ch, a in r:
            key = (a['fg'], a['bg'], a['bold'], a['rev'])
            if key != prev: flush(); prev, buf = key, ''
            buf += ch
        flush()
        out.append('<div class="r">' + ''.join(spans) + '&#8203;</div>')
    return ''.join(out)

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body {{ margin:0; background:#e9edf2; font-family:'DejaVu Sans',sans-serif; }}
#shot {{ display:inline-block; margin:0; background:#fff; border:1px solid #c9d1db; border-radius:8px; overflow:hidden; width:{W}px; }}
.bar {{ display:flex; justify-content:space-between; gap:16px; align-items:baseline; padding:9px 14px; background:#1d2733; color:#f2f5f8; font-size:14.5px; }}
.bar b {{ font-weight:600; }} .bar .prov {{ font:12px 'DejaVu Sans Mono',monospace; color:#a9b6c5; white-space:nowrap; }}
.term {{ position:relative; background:{BG}; padding:10px 12px; }}
.grid {{ font:15px/21px 'DejaVu Sans Mono',monospace; white-space:pre; color:{FG}; }}
.r {{ height:21px; }}
.box {{ position:absolute; border:2.5px solid; border-radius:5px; box-sizing:border-box; }}
.dot {{ position:absolute; width:22px; height:22px; border-radius:50%; color:#111; font:700 13px/22px 'DejaVu Sans',sans-serif; text-align:center; left:-13px; top:calc(50% - 11px); box-shadow:0 0 0 2px {BG}; }}
.tag {{ position:absolute; font:700 11.5px/1 'DejaVu Sans',sans-serif; color:#111; padding:4px 6px; border-radius:4px; white-space:nowrap; }}
.dot.corner {{ left:-11px; top:-13px; }}
.tag.in {{ right:5px; top:3px; }}
.tag.top {{ right:10px; top:-11px; }}
.tag.outl {{ right:calc(100% + 8px); top:50%; transform:translateY(-50%); }}
.tag.out {{ left:calc(100% + 8px); top:50%; transform:translateY(-50%); }}
.cur {{ position:absolute; width:{CW}px; height:21px; background:rgba(255,255,255,.55); mix-blend-mode:difference; }}
.legend {{ margin:0; padding:10px 16px 12px 16px; list-style:none; display:grid; gap:5px; font-size:13.5px; color:#1d2733; background:#f6f8fa; border-top:1px solid #dde3ea; }}
.legend li {{ display:grid; grid-template-columns:24px 1fr; gap:6px; align-items:start; }}
.legend .n {{ width:19px; height:19px; border-radius:50%; color:#111; font:700 11.5px/19px 'DejaVu Sans',sans-serif; text-align:center; }}
</style></head><body><div id="shot">
<div class="bar"><b>{TITLE}</b><span class="prov">{PROV}</span></div>
<div class="term"><div class="grid">{GRID}</div>{BOXES}</div>
<ol class="legend">{LEGEND}</ol>
</div></body></html>"""

def build(spec, CW=9.03):
    raw = open(spec['src']).read().rstrip('\n')
    rows = parse(raw)
    theme = spec.get('theme', 'dark')
    cols = max(len(r) for r in rows)
    LH, PADX, PADY = 21, 12, 10
    boxes, legend = [], []
    for k, c in enumerate(spec['callouts']):
        color = COLORS[k % len(COLORS)]
        a = row_of(rows, c['from']); b = row_of(rows, c['to'], a) if 'to' in c else a
        if 'from_row_offset' in c: a += c['from_row_offset']
        if 'to_row_offset' in c: b += c['to_row_offset']
        x0 = c.get('col0', 0); x1 = c.get('col1', cols)
        if 'span' in c:
            x0 = text(rows[a]).index(c['span']); x1 = x0 + len(c['span'])
            x0 = max(0, x0 - 1); x1 = min(cols, x1 + 1)
        left = PADX + x0 * CW - 4; top = PADY + a * LH + 1
        w = (x1 - x0) * CW + 8; h = (b - a + 1) * LH - 2
        where = {'left': 'outl', 'top': 'top', 'in': 'in'}.get(c.get('tagpos'), 'out')
        boxes.append(f'<div class="box" style="left:{left:.1f}px;top:{top}px;width:{w:.1f}px;height:{h}px;border-color:{color}">'
                     f'<div class="dot{" corner" if "span" in c else ""}" style="background:{color}">{k+1}</div>'
                     f'<div class="tag {where}" style="background:{color}">{html.escape(c["tag"])}</div></div>')
        legend.append(f'<li><span class="n" style="background:{color}">{k+1}</span><span>{c["legend"]}</span></li>')
    if 'cursor' in spec:
        crow = row_of(rows, spec['cursor']['row_text']) if 'row_text' in spec['cursor'] else spec['cursor']['row']
        ccol = spec['cursor']['col']
        boxes.append(f'<div class="cur" style="left:{PADX + ccol*CW:.1f}px;top:{PADY + crow*LH}px"></div>')
    th = THEMES[theme]
    W = int(PADX * 2 + cols * CW + 2)
    return PAGE.format(W=W, BG=th['bg'], FG=th['fg'], CW=f'{CW:.2f}', TITLE=html.escape(spec['title']),
                       PROV=html.escape(spec['prov']), GRID=render_rows(rows, theme), BOXES=''.join(boxes),
                       LEGEND=''.join(legend))

if __name__ == '__main__':
    from playwright.sync_api import sync_playwright
    specs = json.load(open(sys.argv[1]))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(device_scale_factor=2, viewport={'width': 1100, 'height': 900})
        pg.set_content('<span id=m style="font:15px DejaVu Sans Mono">' + 'x'*200 + '</span>')
        cw = pg.evaluate("document.getElementById('m').getBoundingClientRect().width / 200")
        print('mono advance', cw)
        for s in specs:
            h = build(s, cw)
            open(f"shots/{s['id']}.html", 'w').write(h)
            pg.set_content(h)
            pg.wait_for_timeout(100)
            pg.locator('#shot').screenshot(path=f"shots/{s['id']}.png")
            print('wrote', s['id'])
        br.close()
