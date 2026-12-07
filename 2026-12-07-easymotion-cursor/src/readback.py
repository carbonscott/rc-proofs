#!/usr/bin/env python3
"""Independent read-back: replay the recording in pyte and look at the screen.

    uv run --with pyte python -I readback.py OUT_DIR

pyte is a terminal emulator written in Python. It shares no code with tmux
(which the test and the screenshots read), with Vim, Neovim or the plugin.
This script feeds it the bytes asciinema recorded (OUT_DIR/demo.cast) and
stops at the moments run.sh took a snapshot (OUT_DIR/shots/NAME.meta holds
only the wall-clock time). At each moment it lists the reversed cells in
the text area and where the terminal's cursor is, and compares them with the
table below, which was written before the take. Screen places come from the
take's own note.md: a 4-cell number column, then the text.

The recording's clock is matched to the wall clock by the line
"clock <epoch>" that run.sh printed at the start of the take.
Prints a table, writes OUT_DIR/readback.json, exits 1 on any failure."""
import json, os, re, sys
import pyte

OUT = sys.argv[1]
W, H, NUMW = 110, 36, 4
LINES = open(os.path.join(OUT, "home", "note.md"), encoding="utf-8").read().split("\n")


def cell(lnum, col):          # byte column col of line lnum -> screen (x, y)
    return NUMW + len(LINES[lnum - 1].encode()[:col - 1].decode()), lnum - 1


# Written before the take. mark: the one reversed cell wanted (line, col), or
# None for no reversed cell. cursor: where the terminal's cursor must be.
# moment: text the last row must hold, so the moment is the right one.
EXPECT = [
    ("before-char", "master, Neovim: [f, Char: prompt", None, "last row", "Char:"),
    ("before-labels", "master, Neovim: labels for s", None, "last row", "labels"),
    ("before-vim-labels", "master, Vim: labels for s", None, "last row", "labels"),
    ("after-char", "fix, Neovim: [f, Char: prompt", (16, 1), None, "Char:"),
    ("after-labels", "fix, Neovim: labels for s", (16, 1), None, "labels"),
    ("after-second", "fix, Neovim: second key of a two-key label", (16, 1), None, "labels"),
    ("after-jump", "fix, Neovim: after the jump", None, "label", "not Char:"),
    ("after-w", "fix, Neovim: [w labels", (16, 1), None, "labels"),
    ("after-l", "fix, Neovim: [l labels", (16, 1), None, "labels"),
    ("after-visual", "fix, Neovim: Visual mode, [f t labels", (16, 5), None, "labels"),
    ("after-visual-done", "fix, Neovim: Visual mode after the jump", None, None, "-- VISUAL --"),
    ("edge-empty", "fix, Neovim: [l on an empty line", (21, 1), None, "labels"),
    ("edge-multibyte", "fix, Neovim: [f on é", (25, 4), None, "Char:"),
    ("after-esc", "fix, Neovim: Esc at Char:", None, (25, 4), "not Char:"),
    ("edge-colorcolumn", "fix, Neovim: [w on column 81", (26, 81), None, "labels"),
    ("no-matches", "fix, Neovim: [f Z, no matches", None, (16, 1), "No matches"),
    ("vim-char", "fix, Vim 9.1: [f, Char: prompt", (16, 1), None, "Char:"),
    ("vim-labels", "fix, Vim 9.1: labels for s", (16, 1), None, "labels"),
]

# --- the recording ---------------------------------------------------------------
lines = open(os.path.join(OUT, "demo.cast"), encoding="utf-8").read().splitlines()
events = [json.loads(l) for l in lines[1:]]
events = [e for e in events if e[1] == "o"]
start, acc = None, ""
for t, _, data in events:            # the line may arrive in several events
    acc += data
    m = re.search(r"clock (\d{10}\.\d+)\r\n", acc)
    if m:
        start = float(m.group(1)) - t
        break
if start is None:
    sys.exit("readback: no 'clock' line in the recording")

screen = pyte.Screen(W, H)
stream = pyte.Stream(screen)
moments = sorted((float(open(os.path.join(OUT, "shots", n + ".meta")).read().split()[0]) - start, n)
                 for n, *_ in EXPECT)
states, i = {}, 0
for t, name in moments:
    while i < len(events) and events[i][0] <= t:
        stream.feed(events[i][2]); i += 1
    buf = screen.buffer
    rev = [(x, y) for y in range(H - 1) for x in range(W) if buf[y][x].reverse]
    red = [(x, y, buf[y][x].data) for y in range(H - 1) for x in range(W) if buf[y][x].fg == "ff0000"]
    labels = sum(1 for y in range(H - 1) for x in range(W) if buf[y][x].fg in ("ff0000", "ffd700"))
    last = "".join(buf[H - 1][x].data for x in range(W)).rstrip()
    nums = {y: "".join(buf[y][x].data for x in range(NUMW)).strip() for y in range(H - 1)}
    states[name] = dict(t=round(t, 2), rev=rev, red=red, labels=labels, last=last, nums=nums,
                        cursor=(screen.cursor.x, screen.cursor.y),
                        char={(x, y): buf[y][x].data for (x, y) in rev})

keys = open(os.path.join(OUT, "keys.txt")).read().split()      # the two-key label the driver typed
rows = []
for name, what, mark, cursor, moment in EXPECT:
    s = states[name]
    want_rev = [cell(*mark)] if mark else []
    if moment == "labels":
        at = s["labels"] > 0
    elif moment == "not Char:":
        at = not s["last"].startswith("Char:")
    else:
        at = moment is None or s["last"].startswith(moment)
    if cursor == "last row":
        want_cur, cur_ok = "on the last row", s["cursor"][1] == H - 1
    elif cursor == "label":                                    # the cell of the label typed
        where = [(x, y) for x, y, c in states["after-second"]["red"] if c == keys[1]]
        want_cur = where[0] if where else "?"
        cur_ok = s["cursor"] == want_cur
    elif cursor:
        want_cur = cell(*cursor); cur_ok = s["cursor"] == want_cur
    else:
        want_cur, cur_ok = "anywhere", True
    num_ok = True
    if mark:                                                   # 'relativenumber' shows 0 on the cursor's line
        num = s["nums"][cell(*mark)[1]]
        num_ok = num == "0"
    measured = "reversed %s%s; cursor %s;%s last row %r; %d label cells" % (
        s["rev"], " (%s)" % "".join(s["char"].values()) if s["rev"] else "", s["cursor"],
        " line %d numbered %r;" % (mark[0], num) if mark else "", s["last"][:24], s["labels"])
    expected = "reversed %s; cursor %s;%s moment: %s" % (want_rev, want_cur,
        " line %d numbered '0';" % mark[0] if mark else "", moment or "-")
    rows.append(dict(id=name, what=what, tool="pyte, at %.2f s" % s["t"], expected=expected, measured=measured,
                     ok=bool(s["rev"] == want_rev and cur_ok and at and num_ok)))

for r in rows:
    print("%s  %-44s %s" % ("PASS" if r["ok"] else "FAIL", r["what"][:44], r["measured"][:60]))
n = sum(r["ok"] for r in rows)
print("readback.py (pyte, no tmux or editor code): %d of %d PASS" % (n, len(rows)))
json.dump(rows, open(os.path.join(OUT, "readback.json"), "w"), indent=1, ensure_ascii=False)
sys.exit(0 if n == len(rows) else 1)
