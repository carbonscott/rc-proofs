"""Minimal SGR parser for `tmux capture-pane -e` output -> grid of cells."""
import re
SGR = re.compile(r'\x1b\[([0-9;]*)m')

def parse(text):
    rows, st = [], dict(fg=None, bg=None, bold=False, rev=False, ul=False, it=False, dim=False)
    for line in text.split('\n'):
        row, pos = [], 0
        for m in SGR.finditer(line):
            for ch in line[pos:m.start()]:
                row.append((ch, dict(st)))
            pos = m.end()
            codes = [int(c) if c else 0 for c in m.group(1).split(';')] if m.group(1) else [0]
            i = 0
            while i < len(codes):
                c = codes[i]
                if c == 0: st.update(fg=None, bg=None, bold=False, rev=False, ul=False, it=False, dim=False)
                elif c == 1: st['bold'] = True
                elif c == 2: st['dim'] = True
                elif c == 3: st['it'] = True
                elif c == 4: st['ul'] = True
                elif c == 7: st['rev'] = True
                elif c == 22: st['bold'] = st['dim'] = False
                elif c == 23: st['it'] = False
                elif c == 24: st['ul'] = False
                elif c == 27: st['rev'] = False
                elif 30 <= c <= 37: st['fg'] = c - 30
                elif 90 <= c <= 97: st['fg'] = c - 90 + 8
                elif 40 <= c <= 47: st['bg'] = c - 40
                elif 100 <= c <= 107: st['bg'] = c - 100 + 8
                elif c == 39: st['fg'] = None
                elif c == 49: st['bg'] = None
                elif c in (38, 48) and i + 2 < len(codes) and codes[i+1] == 5:
                    st['fg' if c == 38 else 'bg'] = codes[i+2]; i += 2
                elif c in (38, 48) and i + 4 < len(codes) and codes[i+1] == 2:
                    st['fg' if c == 38 else 'bg'] = '#%02x%02x%02x' % tuple(codes[i+2:i+5]); i += 4
                i += 1
        for ch in line[pos:]:
            row.append((ch, dict(st)))
        rows.append(row)
    return rows

def text(row):
    return ''.join(ch for ch, _ in row)
