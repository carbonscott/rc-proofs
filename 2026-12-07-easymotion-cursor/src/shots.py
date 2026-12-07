#!/usr/bin/env python3
"""Draw the annotated screenshots for the min-easymotion cursor proof.

    uv run --with playwright python shots.py RUN_DIR

The renderer is render.py (from carbonscott/ac). Boxes are found in the
capture: by text, by the reversed cell (rev), by a label's letter and colour
(label), or at the terminal's cursor as tmux reported it (cursor). The
terminal's cursor is drawn as an orange block."""
import importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("render", os.path.join(HERE, "render.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)                 # reads RUN from sys.argv[1]
RUN = sys.argv[1]
G, S = open(os.path.join(RUN, "keys.txt")).read().split()
TOT = re.search(r"all\s+(\d+ of \d+) pass\s+(\d+ of \d+) pass",
                re.sub(r"\x1b\[[0-9;]*m", "", open(os.path.join(RUN, "shots", "matrix.ansi")).read())).groups()
FIXREV = re.search(r"fix:    ([0-9a-f]{7})", open(os.path.join(RUN, "shots", "versions.ansi")).read()).group(1)
rb = json.load(open(os.path.join(RUN, "readback.json")))
n_ok, n_rb = sum(r["ok"] for r in rb), len(rb)

NV, NVB, VB, VBB = "Neovim 0.9.5, the fix", "Neovim 0.9.5, master", "Vim 9.1, the fix", "Vim 9.1, master"
MARK = dict(rev=True, tag="the mark")
NOMARK = dict(find="Emoji", chars=1, tag="no mark")
R.SHOTS = [
    dict(id="versions", where="the recorded shell",
         title="Where and what: the host, the time, the fix and master, the editors",
         boxes=[dict(find="2026-12-07 18:", to="clock ", tag="host, user, time",
                     text="The take ran on indigo-galaxy as exedev on 7 December 2026, in UTC. The clock line lets the read-back match the recording to the wall clock."),
                dict(find="fix:    " + FIXREV, to="master: 614c71e", tag="two checkouts",
                     text="~/.vim is the fix branch at %s. ~/before/.vim is master at 614c71e, the plugin as it was. Each has a vimrc that sources the same files as the real ~/.vimrc." % FIXREV),
                dict(find="NVIM v0.9.5", to="21", tag="editors",
                     text="vim is Neovim 0.9.5 on this host, as for the user; vim.basic is Vim 9.1. (21 is the count of non-empty lines in note.md, the test's fixture.)")]),
    dict(id="before-start", where=NVB,
         title="master, before the motion: the cursor is on the E of Emoji",
         boxes=[dict(cursor=True, tag="the cursor",
                     text="The terminal's cursor, drawn orange as in the user's terminal, is on line 16, column 1: the E of Emoji. Every later picture is about this one cell.")]),
    dict(id="before-char", where=NVB,
         title="master, [f: the cursor leaves the text, and nothing marks where it was",
         boxes=[dict(NOMARK, text="Line 16, column 1, where the cursor is: nothing marks it."),
                dict(cursor=True, tag="moved to the command line",
                     text="getchar() moved the terminal's cursor to the command line, after Char:. This is the user's second screenshot.")]),
    dict(id="before-labels", where=NVB,
         title="master, [f s: while the labels wait, the cursor is at the far end of the ruler",
         boxes=[dict(NOMARK, text="The E is shaded grey like the rest of the text, so the cursor's place cannot be seen."),
                dict(cursor=True, tag="after All",
                     text="The terminal's cursor sits after All, at the right edge of the last row. This is the user's third screenshot.")]),
    dict(id="before-vim-labels", where=VBB,
         title="master, Vim 9.1: the same, with the cursor at the start of the command line",
         boxes=[dict(NOMARK, text="No mark on line 16 in Vim either."),
                dict(cursor=True, tag="column 0",
                     text="Vim parks its cursor at the start of the command line while the labels wait.")]),
    dict(id="after-char", where=NV,
         title="The fix, [f: the cursor's cell is drawn reversed while Char: waits",
         boxes=[dict(MARK, text="The plugin draws the cursor's cell, the E on line 16, in reverse video (highlight group MinEasyMotionCursor)."),
                dict(cursor=True, tag="where the key is read",
                     text="The terminal's cursor still goes to the command line after Char:, where the key is read. The mark shows where the text cursor is.")]),
    dict(id="after-labels", where=NV,
         title="The fix, [f s: the mark stays on top of the shade and the labels",
         boxes=[dict(MARK, text="The E stays reversed while every other character is shaded and the labels wait. The mark's match priority, 1000, is above the shade's and the labels'."),
                dict(cursor=True, tag="terminal cursor",
                     text="Neovim's own cursor is still at the right end of the last row, as on master.")]),
    dict(id="after-second", where=NV,
         title="The fix, two-key label, after the first key (%s): the mark is still there" % G,
         boxes=[dict(MARK, text="The plugin redraws for the second key and keeps the mark."),
                dict(find="0 Emoji", chars=1, tag="cursor line",
                     text="The number column still reads 0 on line 16: the editor's own cursor has not moved. On master, the undo that takes the labels down moved it to line 4."),
                dict(label=S, tag="label %s" % S,
                     text="After %s, only that group's labels are left. %s is the label typed next; it sits on line 4." % (G, S))]),
    dict(id="after-jump", where=NV,
         title="Label %s typed: the cursor is on the target; the mark and Char: are gone" % S,
         boxes=[dict(cursor=True, tag="on the target",
                     text="The terminal's cursor is on line 4, column 22, where label %s was: the s of release." % S),
                dict(NOMARK, text="Line 16 is plain text again: no reversed cell is left behind, and the command line no longer says Char:.")]),
    dict(id="after-w", where=NV,
         title="The fix, [w: word labels, with the mark on the cursor",
         boxes=[dict(MARK, text="Neovim leaves its own cursor in the text for [w, on this same cell; the mark is there too. In Vim the cursor goes to the command line here, so the mark is all there is.")]),
    dict(id="after-l", where=NV,
         title="The fix, [l: line labels, with the mark on the cursor",
         boxes=[dict(MARK, text="Line 16 is the cursor's line, so it has no label; the mark shows where the cursor is.")]),
    dict(id="after-visual", where=NV,
         title="The fix, Visual mode: the mark is on the cursor's end of the selection",
         boxes=[dict(MARK, text="ve selected Emoji, leaving the cursor on the i at column 5. The mark is there. On master, ':' in the mapping moved the cursor to the E at column 1."),
                dict(cursor=True, tag="terminal cursor",
                     text="The terminal's cursor is on the command line, as for [f in Normal mode.")]),
    dict(id="after-visual-done", where=NV,
         title="Visual mode after the jump: the selection runs from the E to the target",
         boxes=[dict(cursor=True, tag="the target",
                     text="Label a was the t of to, at column 7. The selection (blue) runs from column 1 to it: gv restored it, and the jump moved its end."),
                dict(find="-- VISUAL --", span=True, tag="still Visual",
                     text="Still in Visual mode, so an operator can act on the selection next.")]),
    dict(id="edge-empty", where=NV,
         title="An empty line: the mark is one reversed cell",
         boxes=[dict(MARK, text="Line 21 has no characters. The mark is a zero-width match, which Vim and Neovim draw one cell wide.")]),
    dict(id="edge-multibyte", where=NV,
         title="A two-byte character: the mark covers é whole",
         boxes=[dict(MARK, text="The cursor is on é in Café: byte column 4, screen cell 4. The mark covers the whole character."),
                dict(cursor=True, tag="terminal cursor", text="The terminal's cursor is after Char:.")]),
    dict(id="after-esc", where=NV,
         title="Esc at Char: the mark and the prompt are gone; the cursor is back on é",
         boxes=[dict(cursor=True, tag="back on é",
                     text="The terminal's cursor is back on é, where it started, and the command line is clear. On master, Char: stayed on the command line.")]),
    dict(id="edge-colorcolumn", where=NV,
         title="Column 81: the mark shows above the vimrc's ColorColumn match",
         boxes=[dict(MARK, text="The X at column 81 is reversed, not magenta. The vimrc draws column 81 with a match of priority 200, and the mark's priority is 1000.")]),
    dict(id="no-matches", where=NV,
         title="No matches: one clean message, no mark, the cursor where it was",
         boxes=[dict(find="No matches", span=True, tag="one message",
                     text="No Z is on screen. On master, this message stacked under Char: and Neovim asked to press Enter."),
                dict(cursor=True, tag="cursor stays", text="The cursor is still on the E, with no mark left.")]),
    dict(id="vim-char", where=VB,
         title="Vim 9.1 with the fix: the same mark at Char:",
         boxes=[dict(MARK, text="The same reversed E in Vim 9.1."),
                dict(cursor=True, tag="terminal cursor", text="Vim's cursor is after Char:.")]),
    dict(id="vim-labels", where=VB,
         title="Vim 9.1 with the fix: Vim's cursor is at column 0; the mark shows the E",
         boxes=[dict(MARK, text="While the labels wait, the E is reversed."),
                dict(cursor=True, tag="column 0",
                     text="Vim puts its cursor at the start of the command line in every label stage, so without the mark the cursor cannot be found.")]),
    dict(id="matrix", where="the recorded shell",
         title="The end-to-end test, 13 cases in 2 editors: master %s, the fix %s" % TOT,
         boxes=[dict(find="case            Neovim", to="buffer", tag="per case",
                     text="Each row is one case, in Neovim and Vim: checks passed out of checks run. On master, 30 mark checks fail, 8 find Char: left on screen, 2 find the cursor line moved and 2 meet a press-Enter prompt; the jumps, the Visual selection and the buffer pass."),
                dict(find="all             ", tag="totals",
                     text="master 614c71e: %s. The fix: %s. The test reads tmux's screen cell by cell and finds each label by its colour." % TOT)]),
    dict(id="readback", where="the recorded shell",
         title="Read-back in pyte, a separate terminal emulator: %d of %d PASS" % (n_ok, n_rb),
         boxes=[dict(find="PASS  master, Neovim: [f", to="PASS  master, Vim: labels", tag="master: no mark",
                     text="pyte replayed this recording to the moment of each snapshot. On master it found no reversed cell, and the cursor on the last row."),
                dict(find="PASS  fix, Neovim: [f, Char:", to="PASS  fix, Vim 9.1: labels", tag="fix: one cell",
                     text="With the fix: exactly one reversed cell at each wait, at the place note.md gives (E, i, a blank, é, X); none after the motion."),
                dict(find="readback.py (pyte", span=True, tag="%d of %d" % (n_ok, n_rb),
                     text="The read-back uses no tmux, editor or test code.")]),
]
R.main()
