"""Independent read-back: decide from the terminal cells tmux captured which buffer
lines nvim drew dimmed (fg 240), and compare with expected_screens.json.
Shares no code with the plugin: it only sees the screen."""
import json, sys
from ansi import parse, text
import os
DIM = int(os.environ.get("DIM", 240))
exp = json.load(open('expected_screens.json'))
base = open('notes.md').read().split('\n')[:-1]
bufs = {'orig': base}
tc = list(base); tc[13] = 'Line 14 was blank; now it is text.'; bufs['textchanged'] = tc
ins = list(base); ins.insert(15, 'It grows as you type.'); bufs['insert'] = ins
which = {'textchanged': 'textchanged', 'insert': 'insert', 'split': 'insert', 'split_off': 'insert', 'focus': 'insert'}

def regions(rows):
    """Split screen rows into windows: a row without the number column (status line,
    '~' filler, command line) ends a region. Focus mode has no number column."""
    out, cur = [], []
    for i, r in enumerate(rows[:-1]):      # last row = command line
        t = text(r)
        body = t[4:] if t[:4].strip().isdigit() or t[:4].strip() == '' and len(t) > 4 and t[:4] != '    ' else None
        if t[:4].strip().isdigit():
            cur.append((i, t[4:].rstrip(), r[4:]))
        elif t.startswith(' ' * 13) and t.strip() and t.strip() != '~':     # Focus: centred, no numbers
            cur.append((i, t[13:].rstrip(), r[13:]))
        else:
            if cur: out.append(cur); cur = []
    if cur: out.append(cur)
    return out

def focus_region(rows):
    """Focus mode: one centred window, no number column, text from column 13.
    Keep rows from the first to the last that hold text or a dimmed cell."""
    # Vim (not Neovim) fills the status line with ^ when StatusLine and
    # StatusLineNC look the same, as vim-focus makes them; skip that row.
    stl = lambda t: t.strip() != '' and set(t.strip()) <= set('^=')
    keep = [i for i, r in enumerate(rows[:-1])
            if not stl(text(r)[13:]) and (text(r)[13:].strip() not in ('', '~') or any(a.get('fg') == DIM for _, a in r))]
    return [[(i, text(rows[i])[13:].rstrip(), rows[i][13:]) for i in range(keep[0], keep[-1] + 1)]]

def classify(cells):
    chars = [(ch, a) for ch, a in cells]
    # trailing cells: nvim paints the zero-width end-of-line match too, so even
    # empty lines carry a 240 cell when dimmed
    if not any(a.get('fg') == DIM for ch, a in chars): return 'lit'
    text_cells = [a.get('fg') == DIM for ch, a in chars if ch != ' ']
    return 'dim' if all(text_cells) else 'mixed'

def check(name, ans_path):
    e = exp[name]
    rows = parse(open(ans_path).read().rstrip('\n'))
    buf = bufs[which.get(name, 'orig')]
    regs = focus_region(rows) if name == 'focus' else regions(rows)
    res = {'snapshot': name, 'windows': [], 'ok': True}
    if len(regs) != len(e['windows']):
        res['ok'] = False; res['error'] = f'found {len(regs)} windows, expected {len(e["windows"])}'; return res
    for reg, want in zip(regs, e['windows']):
        # find topline from the first row whose text is unique in the buffer
        top = None
        for k, (i, t, cells) in enumerate(reg):
            if t.strip() and buf.count(t) == 1:
                top = buf.index(t) + 1 - k; break
        lines = {}
        for k, (i, t, cells) in enumerate(reg):
            ln = top + k
            if ln > len(buf): break
            if t.strip() and t.strip('·') and buf[ln-1].rstrip() != t:
                res.setdefault('text_mismatch', []).append((ln, t)); res['ok'] = False
            lines[ln] = classify(cells)
        if want == 'none':
            want_lit = set(lines)
        else:
            want_lit = set(range(want[0], want[1] + 1))
        bad = {ln: st for ln, st in lines.items() if st != ('lit' if ln in want_lit else 'dim')}
        res['windows'].append({'shown': f'{min(lines)}-{max(lines)}', 'lit': sorted(l for l, s in lines.items() if s == 'lit'),
                               'dim': sorted(l for l, s in lines.items() if s == 'dim'), 'mismatch': bad})
        res['ok'] &= not bad
    if 'lastrow_contains' in e:
        last = text(rows[-1])
        res['lastrow'] = last.strip()[:70]
        res['ok'] &= e['lastrow_contains'] in last
    return res

if __name__ == '__main__':
    d = sys.argv[1]
    allok = True
    out = []
    for name in exp:
        if name.startswith('_'): continue
        r = check(name, f'{d}/{name}.demo.ans'); out.append(r); allok &= r['ok']
        w = '; '.join(f"lines {x['shown']}: lit {x['lit'][0] if x['lit'] else '-'}..{x['lit'][-1] if x['lit'] else '-'} ({len(x['lit'])}), dim {len(x['dim'])}" + (f" MISMATCH {x['mismatch']}" if x['mismatch'] else '') for x in r['windows'])
        print(f"{'PASS' if r['ok'] else 'FAIL'}  {name:12} {w} {r.get('error','')} {r.get('lastrow','')} {r.get('text_mismatch','')}")
    json.dump(out, open(f'{d}/readback.json', 'w'), indent=1)
    print('ALL PASS' if allok else 'SOMETHING FAILED')
