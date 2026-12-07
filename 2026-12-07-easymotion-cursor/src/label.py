#!/usr/bin/env python3
"""Driver helper for run.sh: read `tmux capture-pane -p -e` on stdin and print
what is on screen, so the driver knows which key to type next.

    label.py labels    -> "yes" if any label is drawn, else "no"
    label.py two-key   -> "G S": the first two-key label (yellow G, then S)

It only steers the take; the read-back (readback.py) checks the results."""
import re, sys

TOKEN = re.compile(r"\x1b\[([0-9;:]*)m|\x1b\[[0-9;?]*[A-Za-z]|([^\x1b])")


def cells(ansi):
    fg, grid = None, []
    for line in ansi.split("\n"):
        row = []
        for m in TOKEN.finditer(line):
            if m.group(1) is not None:
                ps, i = (m.group(1) or "0").split(";"), 0
                while i < len(ps):
                    p = ps[i]
                    if p in ("0", "39", ""):
                        fg = None
                    elif p == "38" and ps[i + 1:i + 2] == ["5"]:
                        fg = int(ps[i + 2]); i += 2
                    elif p in ("38", "48") and ps[i + 1:i + 2] == ["2"]:
                        i += 4
                    elif p == "48" and ps[i + 1:i + 2] == ["5"]:
                        i += 2
                    i += 1
            elif m.group(2) is not None:
                row.append((m.group(2), fg))
        grid.append(row)
    return grid


g = cells(sys.stdin.read())[:-1]          # the last row is the command line
if sys.argv[1] == "labels":
    print("yes" if any(fg in (196, 220) for row in g for _, fg in row) else "no")
else:
    for row in g:
        for i, (c, fg) in enumerate(row):
            if fg == 220 and i + 1 < len(row):
                print(c, row[i + 1][0]); sys.exit(0)
    print("- -")
