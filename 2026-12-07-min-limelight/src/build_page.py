"""Assemble the single-file proof page: inline PNGs, gzipped cast with chapter
markers, inlined asciinema-player (copied from the proof-report example page)."""
import base64, gzip, html, json, re, datetime as dt

D = '/tmp/claude-1000/s/622345803007/scratchpad/proof'
EX = '/home/exedev/.claude/skills/proof-report/examples/team-harness-proof-run.html'
PLUGIN = '/home/exedev/.vim/bundle/vim-min-limelight/min-limelight.vim'
esc = html.escape

# ---- recording + chapters -------------------------------------------------
lines = open(f'{D}/demo.cast').read().splitlines()
hdr = json.loads(lines[0]); ev = [json.loads(l) for l in lines[1:]]
ch = [l.split('\t') for l in open(f'{D}/chapters.tsv').read().splitlines()]
t_first = next(t for t, k, d in ev if k == 'o' and d == 'n')
off = float(ch[0][0]) - t_first
LABELS = {
 'Stock limelight.vim in this config: errors out': 'Stock limelight.vim in your config: errors out',
 'min-limelight, real config, Limelight off': 'min-limelight, real config, still off',
 ':Limelight on line 6: only lines 6-8 stay lit': ':Limelight on line 6: lines 6–9 lit, rest dimmed',
 'j/k inside the paragraph: nothing changes': 'j/k inside the paragraph: nothing changes',
 '} to the blank line: both neighbours lit': '} to blank line 9: paragraph above stays lit',
 'Whitespace-only line 12 counts as blank': 'A spaces-only line counts as blank',
 'Text changes without a cursor move (TextChanged)': 'Text changes, cursor still: light updates',
 'Insert mode: the light follows as you type': 'Insert mode: the light follows typing',
 'Split: each window keeps its own paragraph': 'Split: each window lights its own paragraph',
 ':Limelight again: off in every window': ':Limelight again: off in every window',
 'With :Focus (your Goyo stand-in) + [L mapping': 'With :Focus, toggled by [L',
 'Quit': 'Quit',
}
chapters = []
for e, lab in ch:
    if lab == 'END': continue
    t = float(e) - off
    wall = dt.datetime.fromtimestamp(float(e), dt.timezone.utc).strftime('%H:%M:%S')
    chapters.append((t, LABELS[lab], wall))
ev2 = ev + [[round(t, 3), 'm', lab] for t, lab, _ in chapters]
ev2.sort(key=lambda x: x[0])
cast = json.dumps(hdr) + '\n' + '\n'.join(json.dumps(x, ensure_ascii=False) for x in ev2) + '\n'
cast_b64 = base64.b64encode(gzip.compress(cast.encode(), 9)).decode()
rec_start = dt.datetime.fromtimestamp(off, dt.timezone.utc).strftime('%H:%M:%S')
poster = f'npt:{chapters[2][0] + 2.5:.1f}'

# ---- player from the example page ------------------------------------------
ex = open(EX).read()
css_start = ex.index('/* asciinema-player 3.17.0 stylesheet (inlined) */')
css_end = ex.index('</style>', css_start)
player_css = ex[css_start:css_end]
js_start = ex.index('<!-- asciinema-player 3.17.0, Apache-2.0, inlined -->')
js_end = ex.index('</script>', js_start) + len('</script>')
player_js = ex[js_start:js_end]

# ---- images ------------------------------------------------------------------
def img(name):
    return 'data:image/png;base64,' + base64.b64encode(open(f'{D}/shots/{name}.png', 'rb').read()).decode()
specs = {s['id']: s for s in json.load(open(f'{D}/shots.json'))}

def figure(sid, n, extra=''):
    s = specs[sid]
    return (f'<figure class="shot" id="shot-{n}"><img src="{img(sid)}" alt="{esc(s["title"])}" loading="lazy">'
            f'<figcaption><b>{n}.</b> {esc(s["title"])}. {extra}</figcaption></figure>')

# ---- read-back table -----------------------------------------------------------
rb = json.load(open(f'{D}/snaps/readback.json')) + json.load(open(f'{D}/extra/readback.json'))
exp = json.load(open(f'{D}/expected_screens.json'))
exp['vim91_on_l6'] = {'windows': [[6, 9]]}; exp['light_on_l6'] = {'windows': [[6, 9]]}
FRAME_NAME = {'stock_error': 'stock limelight, error', 'off': 'off, cursor line 6', 'on_l6': ':Limelight, line 6',
  'on_l8': 'j j → line 8', 'blank_l9': '} → blank line 9', 'ws_l12': 'line 12 (spaces only)', 'l13': 'line 13',
  'textchanged': 'setline(14) from line 13', 'undo': 'u (undo)', 'insert': 'o + typing, line 16',
  'split': ':split, lines 3 and 20', 'split_off': ':Limelight off, 2 windows', 'focus': ':Focus + [L, line 6',
  'vim91_on_l6': 'Vim 9.1, line 6', 'light_on_l6': 'BG_COLOR=light, line 6'}
def rng(w): return 'nothing dimmed' if w == 'none' else f'lit {w[0]}–{w[1]}'
def meas(win):
    if not win['dim']: return 'nothing dimmed'
    lit = win['lit']
    return f"lit {lit[0]}–{lit[-1]}, {len(win['dim'])} dimmed" if lit else f"{len(win['dim'])} dimmed"
def ftime(name):
    d = 'extra' if name in ('vim91_on_l6', 'light_on_l6') else 'snaps'
    return open(f'{D}/{d}/{name}.time').read().split(' ')[1]
rb_rows = []
for r in rb:
    n = r['snapshot']
    e = ' / '.join(rng(w) for w in exp[n]['windows'])
    m = ' / '.join(meas(w) for w in r['windows'])
    if n == 'stock_error': e += '; error on last row'; m += '; "Unsupported color scheme…"'
    colour = '250' if n == 'light_on_l6' else '240'
    rb_rows.append(f'<tr><td>{esc(FRAME_NAME[n])}</td><td class="num">{ftime(n)}</td><td>{esc(e)}</td><td>{esc(m)}</td>'
                   f'<td class="num">{colour}</td><td><span class="chip {"pass" if r["ok"] else "fail"}">{"PASS" if r["ok"] else "FAIL"}</span></td></tr>')

# ---- parity + behaviour + perf ----------------------------------------------------
parity = open(f'{D}/parity/summary.txt').read()
beh_n = open(f'{D}/beh.nvim.txt').read(); beh_v = open(f'{D}/beh.vim.txt').read()
perf = open(f'{D}/perf.txt').read()
plugin_src = open(PLUGIN).read()
plugin_body = plugin_src[plugin_src.index('" Minimal take'):]
harness = open(f'{D}/harness.vim').read()
behaviour = open(f'{D}/behaviour.vim').read()
expected_tsv = open(f'{D}/expected.tsv').read()

page = open(f'{D}/page.template.html').read()
for k, v in {
  '{{PLAYER_CSS}}': player_css, '{{PLAYER_JS}}': player_js, '{{CAST_B64}}': cast_b64, '{{POSTER}}': poster,
  '{{CHAPTERS}}': '\n'.join(f'<li><button type="button" data-marker="{i}"><span class="t">{int(t)//60}:{int(t)%60:02d}</span><span>{esc(lab)}<small>{wall} UTC</small></span></button></li>'
                            for i, (t, lab, wall) in enumerate(chapters)),
  '{{REC_START}}': rec_start, '{{REC_LEN}}': f'{ev[-1][0]:.0f}',
  '{{SHOT_PAIR}}': figure('01-stock-error', 1, 'Before.') + figure('03-on-line6', 3, 'After: the same file and config with min-limelight.'),
  '{{SHOTS}}': '\n'.join(figure(sid, int(sid[:2])) for sid in specs if sid not in ('01-stock-error', '03-on-line6')),
  '{{READBACK_ROWS}}': '\n'.join(rb_rows),
  '{{PARITY}}': esc(parity), '{{BEH_N}}': esc(beh_n), '{{BEH_V}}': esc(beh_v), '{{PERF}}': esc(perf),
  '{{PLUGIN_SRC}}': esc(plugin_body), '{{HARNESS}}': esc(harness), '{{BEHAVIOUR}}': esc(behaviour), '{{EXPECTED_TSV}}': esc(expected_tsv),
}.items():
    page = page.replace(k, v)
assert '{{' not in page, re.findall(r'\{\{\w+\}\}', page)
import os; os.makedirs(f'{D}/page', exist_ok=True)
open(f'{D}/page/index.html', 'w').write(page)
print('page bytes', len(page), 'cast gz b64', len(cast_b64), 'chapters', len(chapters), 'rec start', rec_start)
