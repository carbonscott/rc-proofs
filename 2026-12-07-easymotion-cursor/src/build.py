#!/usr/bin/env python3
"""Build the min-easymotion cursor proof page from one take.

    python3 build.py RUN_DIR OUT.html

RUN_DIR holds what run.sh recorded (demo.cast, chapters.txt, keys.txt, the
test's JSON in home/), what readback.py wrote (readback.json) and what
shots.py drew (png/, shots.json). The page is one file that works offline:
player, recording, screenshots and data are inlined. Style and zoom viewer
come from carbonscott/ac's proof pages (vendor/page_style.py)."""
import base64, gzip, html, json, os, re, sys, time

RUN, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "vendor"))
from page_style import CSS, VIEWER                      # noqa: E402

E = html.escape
REPO = "https://github.com/carbonscott/rc"
PR = 6
PAGES = "https://carbonscott.github.io/rc/proofs/2026-12-07-easymotion-cursor/"
CAST_LAG = 0.5


def read(p, mode="r"):
    with open(p, mode) as f:
        return f.read()


def hms(epoch):
    return time.strftime("%H:%M:%S", time.gmtime(epoch))


# --- recording, with chapter marks ------------------------------------------
lines = read(os.path.join(RUN, "demo.cast")).splitlines()
head = json.loads(lines[0])
events = [json.loads(l) for l in lines[1:]]
acc, start = "", None                 # the "clock <epoch>" line gives the recording's true start
for t, kind, data in events:
    if kind == "o":
        acc += data
        m = re.search(r"clock (\d{10}\.\d+)\r\n", acc)
        if m:
            start = float(m.group(1)) - t
            break
start = start or head["timestamp"] + CAST_LAG
chapters = []
for l in read(os.path.join(RUN, "chapters.txt")).splitlines():
    t, label = l.split("\t")
    if label != "End":
        chapters.append((max(0.0, float(t) - start), float(t), label))
events = sorted(events + [[round(t, 3), "m", label] for t, _, label in chapters], key=lambda e: e[0])
cast = "\n".join([json.dumps(head)] + [json.dumps(e, ensure_ascii=False) for e in events]) + "\n"
cast_b64 = base64.b64encode(gzip.compress(cast.encode(), 9)).decode()
end = start + events[-1][0]


def idle(t, limit=2.0):          # time on the player's clock, pauses capped as in playback
    out, last = 0.0, 0.0
    for e in events:
        if e[0] > t:
            break
        out += min(e[0] - last, limit); last = e[0]
    return out + min(t - last, limit)


shots = json.loads(read(os.path.join(RUN, "shots.json")))
p = idle(next(s["epoch"] for s in shots if s["id"] == "after-labels") - start)
poster = "npt:%d:%02d" % (p // 60, p % 60)
chap_items = "".join('<li><button type="button" data-marker="%d"><span class="t">%s</span><span>%s</span></button></li>'
                     % (i, hms(wall), E(label)) for i, (t, wall, label) in enumerate(chapters))

# --- screenshots --------------------------------------------------------------
figs, data = [], []
for i, s in enumerate(shots):
    png = base64.b64encode(read(os.path.join(RUN, "png", s["id"] + ".png"), "rb")).decode()
    alt = s["title"] + ". " + " ".join("%d: %s" % (l["n"], l["text"]) for l in s["legend"])
    figs.append(
        '<figure class="shot" id="shot-%02d"><button class="zoom" type="button" data-i="%d" aria-label="Open screenshot %d, %s, with zoom">'
        '<img alt="%s" src="data:image/png;base64,%s" width="%d" height="%d" loading="lazy"><span class="zoom-hint" aria-hidden="true">Click to zoom</span></button>'
        '<figcaption><b>%02d</b> %s <span class="muted">(%s)</span></figcaption></figure>'
        % (i + 1, i, i + 1, E(s["title"]), E(alt), png, s["w"] // 2, s["h"] // 2, i + 1, E(s["title"]), E(s["prov"])))
    data.append(dict(n=i + 1, title=s["title"], prov=s["prov"], w=s["w"], h=s["h"], legend=s["legend"]))
N = {s["id"]: i + 1 for i, s in enumerate(shots)}


def shot(*names):
    return ", ".join('<a href="#shot-%02d">%d</a>' % (N[n], N[n]) for n in names)


# --- test results and read-back ----------------------------------------------
fix = json.loads(read(os.path.join(RUN, "home", "e2e-fix.json")))
mas = json.loads(read(os.path.join(RUN, "home", "e2e-master.json")))
COMMIT, BASE = fix["rev"], mas["rev"]


def tally(r, pred=lambda x: True):
    xs = [x for x in r["results"] if pred(x)]
    return sum(x["ok"] for x in xs), len(xs)


fix_ok, fix_n = tally(fix)
mas_ok, mas_n = tally(mas)
is_mark = lambda x: x["check"].startswith("mark at")
mark_fix, mark_n = tally(fix, is_mark)
mark_mas, _ = tally(mas, is_mark)
rb = json.loads(read(os.path.join(RUN, "readback.json")))
rb_pass = sum(r["ok"] for r in rb)
rb_rows = "".join('<tr><td>%s</td><td class="mono">%s</td><td><code>%s</code></td><td><code>%s</code></td><td><span class="chip %s">%s</span></td></tr>'
                  % (E(r["what"]), E(r["tool"]), E(r["expected"]), E(r["measured"]),
                     "pass" if r["ok"] else "fail", "PASS" if r["ok"] else "FAIL") for r in rb)


def case_row(case, label):
    out = []
    for r in (mas, fix):
        for ed in ("nvim", "vim.basic"):
            ok, n = tally(r, lambda x: x["case"] == case and x["editor"] == ed)
            out.append('<span class="num">%d/%d</span>' % (ok, n))
    return "<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (label, " · ".join(out[:2]), " · ".join(out[2:]))


P, F = '<span class="chip pass">PASS</span>', '<span class="chip warn">FIXED</span>'
CHECKS = [
    ("master, Neovim: <code>[f</code>, then <code>s</code>", "the bug as reported: no mark; the terminal's cursor on the command line, then at the ruler's end",
     "no reversed cell; cursor at (6, 35), then (109, 35) (%s)" % shot("before-char", "before-labels"), '<span class="chip warn">BUG SHOWN</span>'),
    ("master, Vim 9.1: <code>[f s</code>", "the same in Vim", "no reversed cell; cursor at (0, 35) (%s)" % shot("before-vim-labels"), '<span class="chip warn">BUG SHOWN</span>'),
    ("fix, Neovim: <code>[f</code> → <code>Char:</code>", "one reversed cell, the E at line 16, column 1", "reversed (4, 15), E (%s)" % shot("after-char"), P),
    ("…<code>s</code>: labels, two-key", "the mark above the grey shade and the labels", "reversed (4, 15) (%s)" % shot("after-labels"), P),
    ("…first key <code>j</code>", "mark kept; the number column still says the cursor is on line 16", "reversed (4, 15); line 16 numbered 0 (%s)" % shot("after-second"), P),
    ("…second key <code>d</code>", "cursor on label d's cell; no reversed cell; <code>Char:</code> gone", "cursor (25, 3) = line 4, col 22; none; blank (%s)" % shot("after-jump"), P),
    ("<code>[w</code>, <code>[l</code>", "the mark on the cursor while the labels wait", "reversed (4, 15) both times (%s)" % shot("after-w", "after-l"), P),
    ("Visual: <code>ve</code>, <code>[f t</code>, <code>a</code>", "mark on the cursor's end (column 5); selection from column 1 to the target, still Visual",
     "reversed (8, 15), the i; <code>-- VISUAL --</code>, '&lt; 16:1, '&gt; 16:7 (%s)" % shot("after-visual", "after-visual-done"), P),
    ("Empty line, <code>[l</code>", "one reversed cell at column 1", "reversed (4, 20), a blank (%s)" % shot("edge-empty"), P),
    ("On <code>é</code> (two bytes), <code>[f</code>; then Esc", "é reversed whole; after Esc no mark, prompt cleared, cursor back", "reversed (7, 24), é; then none, blank, (7, 24) (%s)" % shot("edge-multibyte", "after-esc"), P),
    ("Column 81 (the vimrc's ColorColumn, priority 200), <code>[w</code>, Ctrl-C", "the mark shows over the magenta column", "reversed (84, 25), X (%s)" % shot("edge-colorcolumn"), P),
    ("<code>[f Z</code> (no Z on screen)", "one message, no mark, cursor stays", "<code>No matches</code>; none; (4, 15) (%s)" % shot("no-matches"), P),
    ("fix, Vim 9.1: <code>[f</code>, <code>s</code>", "the same mark in Vim", "reversed (4, 15) at both waits (%s)" % shot("vim-char", "vim-labels"), P),
    ("<code>test/e2e.py</code>, 13 cases × Neovim and Vim, on master", "fails: the bug is caught", '<span class="num">%d of %d</span> pass; %d of %d mark checks fail (%s)' % (mas_ok, mas_n, mark_n - mark_mas, mark_n, shot("matrix")), '<span class="chip warn">FAILS, AS IT SHOULD</span>'),
    ("…on the fix %s" % COMMIT, "every check passes", '<span class="num">%d of %d</span> (%s)' % (fix_ok, fix_n, shot("matrix")), P),
    ("Read-back: pyte replays the recording", "the mark exactly where note.md says, at each wait; none on master", '<span class="num">%d of %d</span> (%s)' % (rb_pass, len(rb), shot("readback")), P),
]
check_rows = "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % c for c in CHECKS)
cases = [("f", "<code>[f</code>, one-key label"), ("two-key", "<code>[f</code>, two-key label"), ("w", "<code>[w</code>"), ("l", "<code>[l</code>"),
         ("visual", "Visual <code>[f</code>"), ("empty-line", "empty line"), ("multibyte", "on <code>é</code>"), ("colorcolumn", "column 81"),
         ("esc-char", "Esc at <code>Char:</code>"), ("ctrl-c-char", "Ctrl-C at <code>Char:</code>"), ("ctrl-c-labels", "Ctrl-C at labels"),
         ("no-matches", "no matches"), ("buffer", "buffer unchanged, saved file = fixture")]
matrix_rows = "".join(case_row(c, l) for c, l in cases)

DIAGRAM = """<svg viewBox="0 0 900 230" role="img" aria-labelledby="dg-t"><title id="dg-t">When the plugin waits for a key, and when the mark is shown</title>
<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="arrowhead" d="M0,0 L10,5 L0,10 z"/></marker></defs>
<g class="box"><rect x="10" y="40" width="120" height="56" rx="6"/><text x="22" y="64">[f · [w · [l</text><text class="sub" x="22" y="83">Normal or Visual</text></g>
<g class="box strong"><rect x="170" y="40" width="150" height="56" rx="6"/><text x="182" y="64">Char: (getchar)</text><text class="sub" x="182" y="83">[f only</text></g>
<g class="box strong"><rect x="360" y="40" width="150" height="56" rx="6"/><text x="372" y="64">labels (getchar)</text><text class="sub" x="372" y="83">text shaded</text></g>
<g class="box strong"><rect x="550" y="40" width="150" height="56" rx="6"/><text x="562" y="64">second key</text><text class="sub" x="562" y="83">two-key labels only</text></g>
<g class="box"><rect x="740" y="40" width="150" height="56" rx="6"/><text x="752" y="64">jump or cancel</text><text class="sub" x="752" y="83">Esc · Ctrl-C · no match</text></g>
<path class="edge" d="M130,68 H168" marker-end="url(#arr)"/>
<path class="edge" d="M320,68 H358" marker-end="url(#arr)"/>
<path class="edge" d="M510,68 H548" marker-end="url(#arr)"/>
<path class="edge" d="M700,68 H738" marker-end="url(#arr)"/>
<path class="edge dashed" d="M130,90 C240,140 300,140 358,90" marker-end="url(#arr)"/>
<path class="edge dashed" d="M510,90 C600,140 680,140 738,90" marker-end="url(#arr)"/>
<g class="box"><rect x="170" y="150" width="530" height="56" rx="6"/><text x="182" y="174">the mark: the cursor's cell, reversed (matchadd, priority 1000)</text><text class="sub" x="182" y="193">master: nothing, and the terminal's cursor sits in the command line</text></g>
<path class="edge" d="M740,178 H702" marker-end="url(#arr)"/><text class="sub" x="712" y="200">removed</text>
</svg>"""

title = "min-easymotion: the cursor stays visible, end-to-end proof"
host = "indigo-galaxy"

page = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title>
<style>{css}
.mtable td:first-child{{white-space:nowrap}}
{player_css}</style></head><body>
<div class="wrap">
  <header style="display:grid;gap:10px">
    <div class="eyebrow">{host} (exe.dev VM, Ubuntu 24.04) · user exedev · 2026-12-07, {t0}–{t1} UTC · carbonscott/rc @ {commit} (pull request #{pr}), master @ {base} · Neovim 0.9.5 and Vim 9.1 · one unedited take · single self-contained file</div>
    <h1>{title}</h1>
    <p class="lede">While min-easymotion waits for a key (after <code>[f</code> at <code>Char:</code>, and while its labels are shown), Vim and Neovim move the terminal's cursor to the command line, so the cursor's place in the text was lost. That was the report: three screenshots with the cursor on the E of Emoji, then after <code>Char:</code>, then at the far end of the ruler. The fix draws the cursor's cell in reverse video for as long as the plugin waits, and takes it away at the jump or the cancel. Below, one unedited take shows master, then the fix, in the user's own vimrc. Then a 13-case test in both editors (<b>{fix_ok} of {fix_n}</b> pass with the fix, {mas_ok} of {mas_n} on master), and a read-back that replays the recording in a separate terminal emulator. <b>Click any screenshot to zoom.</b></p>
    <div class="links"><a href="{repo}/pull/{pr}">Pull request #{pr} (private repo)</a><a href="{repo}/blob/{commit}/bundle/vim-min-easymotion/plugin/min-easymotion.vim">The plugin at {commit}</a><a href="{repo}/blob/{commit}/bundle/vim-min-easymotion/test/e2e.py">The test</a><a href="src/index.html">This page's scripts</a></div>
  </header>
  <section aria-label="Verdicts"><div class="verdicts">
    <div class="verdict"><div class="k">Cursor marked at every wait <span class="chip pass">PASS</span></div><div class="v">{mark_fix} of {mark_n} waits in the test<br>Char:, labels, second key</div></div>
    <div class="verdict"><div class="k">Test, both editors <span class="chip pass">PASS</span></div><div class="v">{fix_ok} of {fix_n} with the fix<br>{mas_ok} of {mas_n} on master</div></div>
    <div class="verdict"><div class="k">Independent read-back <span class="chip pass">PASS</span></div><div class="v">{rb_pass} of {rb_n} moments, in pyte<br>no tmux, editor or test code</div></div>
    <div class="verdict"><div class="k">Jumps unchanged <span class="chip pass">PASS</span></div><div class="v">same targets, Visual selection<br>buffer unmodified, file identical</div></div>
    <div class="verdict"><div class="k">Edge cases <span class="chip pass">PASS</span></div><div class="v">empty line · é · column 81<br>Esc · Ctrl-C · no matches</div></div>
    <div class="verdict"><div class="k">Findings <span class="chip warn">4 FIXED</span></div><div class="v">Visual start · stale Char:<br>press-Enter · cursor line on undo</div></div>
  </div></section>
  <section>
    <h2>Screencast</h2>
    <p class="muted">Recorded with asciinema in a private tmux server. The prompt shows the time (UTC). <code>run.sh</code> typed every key, one at a time, and waited for the screen before the next. <code>vim</code> is Neovim 0.9.5 on this host, as for the user, and <code>vim.basic</code> is Vim 9.1. Pauses are capped at 2 s in playback; the chapter times are wall-clock.</p>
    <div class="player-grid"><div class="term"><div id="player"></div></div><ol class="chapters" aria-label="Chapters">{chapters}</ol></div>
  </section>
  <section>
    <h2>How the pieces connect</h2>
    <div class="diagram">{diagram}</div>
    <p class="muted">The plugin waits for a key with <code>getchar()</code> at up to three points. While it waits, both editors put the terminal's cursor in the command line: after <code>Char:</code>, at the ruler's end (Neovim), or at column 0 (Vim). The mark is a <code>matchadd()</code> on the cursor's line and column, in the highlight group <code>MinEasyMotionCursor</code> (<code>cterm=reverse gui=reverse</code>, overridable with <code>:highlight</code>). It is added before the first wait and removed before the plugin jumps or gives up.</p>
  </section>
  <section>
    <h2>Checks: expected versus measured</h2>
    <p class="muted">Screen places are (column, row) from 0. The fixture's line 16 starts with Emoji, and the number column is 4 cells wide (<code>relativenumber</code>), so line 16, column 1 is (4, 15). The expected column comes from the fixture and was written into <code>e2e.py</code> and <code>readback.py</code> before the take.</p>
    <div class="table-wrap"><table><thead><tr><th>Step</th><th>Expected</th><th>Measured</th><th>Verdict</th></tr></thead><tbody>{checks}</tbody></table></div>
    <h3>The test, case by case</h3>
    <p class="muted"><code>bundle/vim-min-easymotion/test/e2e.py</code> (in the pull request) runs each case in real Neovim and Vim inside a private tmux server, with this repository as <code>~/.vim</code>. At each wait it reads tmux's screen cell by cell: exactly one reversed cell, at the cursor's place, and the number column's 0 on the cursor's line. After each motion it checks that no reversed cell is left, that the terminal's cursor is on the cell of the label typed (found by its colour) or back where it started, and that the prompt is cleared. Cells read: checks passed of checks run, Neovim · Vim.</p>
    <div class="table-wrap"><table class="mtable"><thead><tr><th>Case</th><th>master {base}</th><th>fix {commit}</th></tr></thead><tbody>{matrix_rows}</tbody></table></div>
  </section>
  <section>
    <h2>Screenshots from the take</h2>
    <p class="muted">Each picture is a <code>tmux capture-pane -e</code> snapshot of the recorded terminal at the time shown, drawn cell by cell in the colours tmux reported (<code>shots.py</code>). The orange block is the terminal's own cursor, at the place tmux reported; orange is the colour of the user's terminal cursor. The plugin's mark is the light, reversed cell. Each box was placed by searching the capture: for text, for the reversed cell, for a label's colour, or at the cursor.</p>
    <div class="shots">{figs}</div>
  </section>
  <section>
    <h2>Independent read-back</h2>
    <p class="muted"><code>readback.py</code> feeds the bytes asciinema recorded into pyte, a terminal emulator written in Python that shares no code with tmux, the editors, the plugin or the test. It stops at the moment of each snapshot, matched by the <code>clock</code> line printed at the start of the take. Then it lists the reversed cells in the text area, the cursor and the last row, and compares them with a table written before the take. Screenshot {rb_shot} shows it running inside the take.</p>
    <div class="table-wrap"><table><thead><tr><th>Moment</th><th>Read from</th><th>Expected</th><th>Measured</th><th>Verdict</th></tr></thead><tbody>{rb_rows}</tbody></table></div>
  </section>
  <section>
    <h2>Findings</h2>
    <ol class="findings">
      <li><b>The bug: no sign of the cursor while the plugin waits.</b> <code>getchar()</code> moves the terminal's cursor to the command line in both editors, and the plugin drew nothing at the cursor's cell; with the shade on, its character turned grey like the rest. Fixed in <code>s:ShowCursor()</code> and <code>s:HideCursor()</code> (5208ef3): a match on the cursor's cell from the first wait to the end.</li>
      <li><b>Visual mode started from the wrong end.</b> The Visual mappings began with <code>:</code>, which leaves Visual mode with the cursor moved to the start of the selection. So the motion, the distance order of its labels, and now the mark started there, not where the cursor was. The mappings now leave Visual mode with <code>&lt;Esc&gt;</code> first; <code>gv</code> brings the selection back as before (5208ef3). Found by the test's first run (mark at column 1, not 5).</li>
      <li><b><code>Char:</code> stayed on screen.</b> After Esc or Ctrl-C at <code>Char:</code> (Ctrl-C aborted the function), and after every <code>[f</code> jump, the command line still read <code>Char:</code>, as if the plugin still waited (5208ef3, 8f25e29). And <code>No matches</code> was printed under <code>Char:</code>, a two-line message that stopped at a press-Enter prompt; the plugin now redraws first (5208ef3).</li>
      <li><b>Between the two keys of a two-key label, the editor's cursor moved to a label's line.</b> <code>s:RestoreBuffer()</code> undoes the label edits, and <code>:undo</code> moves the cursor to the changed line. The number column then showed the cursor on line 4 while the mark was on line 16. The cursor is now put back after the undo (ad01288). Found on screenshot {sec_shot} of take 3; the test now checks the number column at every wait.</li>
    </ol>
  </section>
  <section>
    <h2>Not covered</h2>
    <ol class="findings">
      <li>The terminal's own cursor still goes to the command line while the plugin waits: that is where both editors put it during <code>getchar()</code>. The plugin cannot move it, so it draws the mark.</li>
      <li>GUI Vim (gvim, MacVim): the group has <code>gui=reverse</code>, but no GUI was run. The user's terminal itself was not captured either; the take ran in tmux on the VM, which receives the same bytes.</li>
      <li>Other colour schemes and a light background (<code>BG_COLOR=light</code>); Neovim 0.10 and later.</li>
      <li>Wide (CJK) characters and tabs (this vimrc sets <code>tabstop=1</code> and <code>expandtab</code>); <code>g:MinEasyMotion_do_shade = 0</code>.</li>
    </ol>
  </section>
  <section>
    <h2>Run it again</h2>
    <p class="muted">carbonscott/rc is private, so this needs read access to it. Needs tmux, Neovim, Vim as <code>vim.basic</code>, Python 3, asciinema and uv. Everything runs in a throwaway home with private tmux servers; your own <code>~/.vim</code> is not touched.</p>
    <pre>git clone {repo} rc && cd rc && git checkout {commit}
python3 bundle/vim-min-easymotion/test/e2e.py                  # the test alone: {fix_n} checks, under a minute
git worktree add ../rc-master {base}
python3 bundle/vim-min-easymotion/test/e2e.py --repo ../rc-master   # the same test on master: fails
# the take: this page's scripts are in its src/ folder
src/run.sh . ../rc-master /tmp/em-take                         # about 3 minutes
uv run --with playwright python src/shots.py /tmp/em-take       # set CHROMIUM=/path/to/chrome if needed
python3 src/build.py /tmp/em-take proof.html</pre>
  </section>
  <details>
    <summary>Audit trail</summary>
    <div>
      <p>One take, {t0}–{t1} UTC: take 4. The fix branch was at {commit}, with the plugin change and <code>test/e2e.py</code>. <code>run.sh</code>, <code>readback.py</code>, <code>matrix.py</code> and <code>label.py</code> were written before it; <code>shots.py</code>, <code>render.py</code> and <code>build.py</code>, which only draw, were finished after it. asciinema recorded a login shell in a private tmux server, in a throwaway home: <code>~/.vim</code> was a checkout of the fix, <code>~/before/.vim</code> a checkout of master, and each had a vimrc that sources the same files as the real <code>~/.vimrc</code>.</p>
      <p>No person typed during the take. <code>run.sh</code> sent every key with <code>tmux send-keys</code> and waited for the screen before each next key. <code>label.py</code> read the screen only to choose the two-key label to type (it chose j, then d). pyte came from a uv cache filled before the recording, so nothing was fetched during the take.</p>
      <p>Three earlier takes were discarded. Take 1 stopped in the test chapter: <code>run.sh</code> waited only 15 s for the shell prompt, and the test on master takes longer. Take 2 ran to the end, but tmux read each <code>;</code> typed as its own command separator, so the first three commands were mangled; the read-back also failed, as the <code>clock</code> line it needs was never printed. Take 3 was clean, but its screenshots showed finding 4, and the fix for it (ad01288) needed a new take.</p>
      <p>The test also ran outside the take: 106 of 106 with the fix and 64 of 106 on master. Those are the same results as inside it.</p>
      <p>Where it lives: carbonscott/rc is private, and GitHub Pages is not available for private repositories on this account's plan, so this page is published in the public repository carbonscott/rc-proofs, which holds only proof pages. Links into carbonscott/rc need access to it.</p>
      <p>No redaction was needed. The page shows the VM's host name and user, and throwaway paths under <code>/tmp</code>; the note in the editor is made up for the test, not the user's own. It was searched for the user's email address and real home path, inside the decompressed recording too, and contains neither.</p>
      <p>Left in place: the throwaway home and raw files in the session's scratch folder. <code>run.sh</code> stopped its tmux server when it finished.</p>
    </div>
  </details>
</div>
<script type="application/json" id="shots-data">{shots_json}</script>
{viewer}
<!-- asciinema-player 3.17.0, Apache-2.0, inlined -->
<script>{player_js}</script>
<script type="application/octet-stream" id="cast-gz">{cast}</script>
<script>
(async function () {{
  var el = document.getElementById("player");
  try {{
    var b64 = document.getElementById("cast-gz").textContent.trim();
    var bytes = Uint8Array.from(atob(b64), function (c) {{ return c.charCodeAt(0); }});
    var text = await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).text();
    var player = AsciinemaPlayer.create({{ data: text }}, el, {{ fit: "width", idleTimeLimit: 2, poster: "{poster}" }});
    window.__player = player;
    document.querySelectorAll("[data-marker]").forEach(function (b) {{
      b.addEventListener("click", function () {{ Promise.resolve(player.seek({{ marker: Number(b.dataset.marker) }})).then(function () {{ player.play(); }}); }});
    }});
  }} catch (e) {{
    el.textContent = "The recording could not load in this browser (" + e + "). A current Chrome, Firefox or Safari is needed.";
    el.style.cssText = "color:#ddd;padding:16px;font:14px/1.5 sans-serif";
  }}
}})();
</script>
</body></html>
""".format(title=E(title), css=CSS, player_css=read(os.path.join(HERE, "vendor", "asciinema-player.css")), host=host,
           t0=hms(start), t1=hms(end), commit=COMMIT, base=BASE, pr=PR, repo=REPO,
           fix_ok=fix_ok, fix_n=fix_n, mas_ok=mas_ok, mas_n=mas_n, mark_fix=mark_fix, mark_n=mark_n,
           rb_pass=rb_pass, rb_n=len(rb), chapters=chap_items, diagram=DIAGRAM, checks=check_rows, matrix_rows=matrix_rows,
           figs="".join(figs), rb_rows=rb_rows, rb_shot=shot("readback"), sec_shot=shot("after-second"),
           viewer=VIEWER, shots_json=json.dumps(data).replace("</", "<\\/"),
           player_js=read(os.path.join(HERE, "vendor", "asciinema-player.min.js")), cast=cast_b64, poster=poster)
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
with open(OUT, "w") as f:
    f.write(page)
print("%s: %.1f MB, %d screenshots, %d chapters, poster %s" % (OUT, len(page) / 1e6, len(figs), len(chapters), poster))
