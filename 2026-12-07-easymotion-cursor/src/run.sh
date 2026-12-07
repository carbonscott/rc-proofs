#!/usr/bin/env bash
# One recorded take of min-easymotion's cursor mark: master, then the fix.
#
#   src/run.sh FIX_REPO BASE_REPO OUT_DIR
#
# FIX_REPO and BASE_REPO are checkouts of carbonscott/rc (the ~/.vim repo) at
# the fix and at master. A throwaway home (OUT_DIR/home) has ~/.vim -> FIX_REPO
# and ~/before/.vim -> BASE_REPO, each with a vimrc that sources the same
# files as the real ~/.vimrc (the leader is "["). asciinema records a login
# shell inside a private tmux server; this script types into it, a key at a
# time, as a person would, and waits for the screen before each next key.
# `vim` is Neovim 0.9.5 on this host (as for the user); `vim.basic` is Vim 9.1.
# Writes OUT_DIR/demo.cast, chapters.txt, keys.txt, shots/*.ansi (pane
# snapshots with colours) and shots/*.meta (time and terminal cursor).
set -u
here=$(cd "$(dirname "$0")" && pwd)
FIX=$(cd "${1:?usage: run.sh FIX_REPO BASE_REPO OUT_DIR}" && pwd)
BASE=$(cd "${2:?}" && pwd)
OUT=$(mkdir -p "${3:?}" && cd "$3" && pwd)
H=$OUT/home

# --- the throwaway home --------------------------------------------------------
rm -rf "$H" "$OUT/shots" "$OUT/sock" "$OUT/chapters.txt" "$OUT/demo.cast" "$OUT/keys.txt" "$OUT/readback.json"
mkdir -p "$H/.config/nvim" "$H/before/.config/nvim" "$OUT/shots" "$OUT/sock"
ln -s "$FIX" "$H/.vim"
ln -s "$BASE" "$H/before/.vim"
ln -s "$here" "$H/src"
python3 - "$FIX/bundle/vim-min-easymotion/test" "$H" <<'EOF'
import sys; sys.path.insert(0, sys.argv[1]); import e2e     # the test's fixture and vimrc
h = sys.argv[2]
for home in (h, h + "/before"):
    open(home + "/.vimrc", "w").write(e2e.VIMRC)
    open(home + "/.config/nvim/init.vim", "w").write(e2e.NVIM_INIT)
open(h + "/note.md", "w").write(e2e.FIXTURE)
EOF
cat > "$H/.bashrc" <<'EOF'
unset TMUX TMUX_PANE
export LANG=C.UTF-8 BG_COLOR=dark
PS1='\[\e[2m\]\D{%H:%M:%S}\[\e[0m\] \w \$ '
EOF
printf 'export UV_CACHE_DIR=%s\n' "$OUT/uvcache" >> "$H/.bashrc"   # warmed below: no network in the take
printf '. ~/.bashrc\n' > "$H/.bash_profile"
touch "$H/.hushlogin"
printf 'set -g status off\nset -g default-terminal tmux-256color\nset -s escape-time 10\n' > "$OUT/rec.conf"

UV_CACHE_DIR=$OUT/uvcache uv run -q --with pyte python -I -c 'import pyte' || exit 1
export TMUX_TMPDIR=$OUT/sock LANG=C.UTF-8
unset TMUX TMUX_PANE
R() { tmux -L emrec "$@"; }
trap 'R kill-server 2> /dev/null' EXIT

# --- driving the terminal ------------------------------------------------------
key() { R send-keys -t rec "$@"; sleep 0.05; }
typ() { # as if typed, a key at a time; tmux would read a lone ; as a separator
    local s=$1 i c
    for ((i = 0; i < ${#s}; i++)); do
        c=${s:i:1}
        if [ "$c" = ';' ]; then R send-keys -t rec -l -- '\;'; else R send-keys -t rec -l -- "$c"; fi
        sleep 0.03
    done
    sleep 0.2
}
screen() { R capture-pane -p -t rec; }
ansi() { R capture-pane -p -e -t rec; }
pos() { R display -p -t rec '#{cursor_x},#{cursor_y}'; }
cur() { local cy; cy=$(R display -p -t rec '#{cursor_y}'); R capture-pane -p -t rec -S "$cy" -E "$cy" | sed 's/ *$//'; }
fail() { echo "run.sh: timed out waiting for: $1" >&2; echo "--- screen:" >&2; screen >&2; exit 1; }
see() { local i=0; while [ $i -lt 150 ]; do screen | grep -qF -- "$1" && return 0; sleep 0.1; i=$((i + 1)); done; fail "$1"; }
lastrow() { local i=0; while [ $i -lt 150 ]; do screen | tail -1 | grep -qE -- "$1" && return 0; sleep 0.1; i=$((i + 1)); done; fail "last row ~ $1"; }
at() { local i=0; while [ $i -lt 150 ]; do [ "$(pos)" = "$1" ] && return 0; sleep 0.1; i=$((i + 1)); done; fail "cursor at $1 (have $(pos))"; }
labels() { local i=0; while [ $i -lt 150 ]; do [ "$(ansi | python3 "$here/label.py" labels)" = "$1" ] && return 0; sleep 0.1; i=$((i + 1)); done; fail "labels $1"; }
prompt() { local i=0; while [ $i -lt ${1:-150} ]; do case "$(cur)" in *'$') return 0 ;; esac; sleep 0.1; i=$((i + 1)); done; fail "shell prompt"; }
run() { typ "$1"; key Enter; prompt "${3:-150}"; sleep "${2:-1}"; }
chapter() { printf '%s\t%s\n' "$(date +%s.%N)" "$1" >> "$OUT/chapters.txt"; sleep 0.4; }
snap() { # name: what the viewer sees right now, with colours and the cursor
    sleep 0.6
    R capture-pane -p -e -t rec > "$OUT/shots/$1.ansi"
    printf '%s %s %s\n' "$(date +%s.%N)" "$(date '+%H:%M:%S %Z')" "$(R display -p -t rec '#{cursor_x} #{cursor_y}')" > "$OUT/shots/$1.meta"
    sleep 0.9
}
edit() { # command: start an editor on note.md, cursor on line 16
    typ "$1"; key Enter; see '# 2026-12-07'; sleep 0.6; typ '16G'; at 4,15; sleep 0.5
}
quit() { key Escape; sleep 0.3; typ ':q!'; key Enter; prompt; key C-l; prompt; }

# --- start recording -----------------------------------------------------------
R -f "$OUT/rec.conf" new-session -d -s rec -x 110 -y 36 \
    "cd '$H' && HOME='$H' asciinema rec -q --overwrite -c 'bash --login' '$OUT/demo.cast'"
sleep 1.5; prompt

chapter "Where and what: host, user, time, the two commits, versions"
run 'date "+%Y-%m-%d %H:%M:%S %Z"; hostname; whoami; echo "clock $(date +%s.%N)"'
run 'git -C ~/.vim log -1 --format="fix:    %h %s"; git -C ~/before/.vim log -1 --format="master: %h %s"'
run 'vim --version | head -1; vim.basic --version | head -1; tmux -V; grep -c . note.md' 1.5
snap versions
key C-l; prompt

chapter "master, Neovim: [f — the cursor leaves the text for the command line"
edit 'HOME=~/before vim note.md'
snap before-start
typ '[f'; lastrow '^Char:'
snap before-char
typ 's'; labels yes
snap before-labels
key Escape; labels no; quit

chapter "master, Vim 9.1: the same"
edit 'HOME=~/before vim.basic note.md'
typ '[f'; lastrow '^Char:'; typ 's'; labels yes
snap before-vim-labels
key Escape; labels no; quit

chapter "The fix, Neovim: [f — the cursor stays marked from Char: to the jump"
edit 'vim note.md'
typ '[f'; lastrow '^Char:'
snap after-char
typ 's'; labels yes
snap after-labels
read -r G S < <(ansi | python3 "$here/label.py" two-key); echo "$G $S" > "$OUT/keys.txt"
typ "$G"; sleep 0.8; labels yes
snap after-second
typ "$S"; labels no
snap after-jump

chapter "The fix: [w, [l, and Visual mode"
typ '16G'; typ '0'; at 4,15
typ '[w'; labels yes
snap after-w
typ 'a'; labels no; typ '16G'; typ '0'; at 4,15
typ '[l'; labels yes
snap after-l
typ 'a'; labels no; typ '16G'; typ '0'; at 4,15
typ 've'; at 8,15; typ '[f'; lastrow '^Char:'; typ 't'; labels yes
snap after-visual
typ 'a'; labels no; lastrow 'VISUAL'
snap after-visual-done
key Escape

chapter "The fix: an empty line, é, column 81, Esc, Ctrl-C, no matches"
typ '21G'; at 4,20; typ '[l'; labels yes
snap edge-empty
key Escape; labels no
typ '25G'; typ '0'; typ '3l'; at 7,24; typ '[f'; lastrow '^Char:'
snap edge-multibyte
key Escape; at 7,24
snap after-esc
typ '26G'; typ '81|'; at 84,25; typ '[w'; labels yes
snap edge-colorcolumn
key C-c; labels no; at 84,25
typ '16G'; typ '0'; at 4,15; typ '[f'; lastrow '^Char:'; typ 'Z'; lastrow 'No matches'
snap no-matches
quit

chapter "The fix, Vim 9.1: the same mark"
edit 'vim.basic note.md'
typ '[f'; lastrow '^Char:'
snap vim-char
typ 's'; labels yes
snap vim-labels
key Escape; labels no; quit

chapter "The end-to-end test, 13 cases in both editors: master, then the fix"
run 'cd ~/.vim/bundle/vim-min-easymotion && python3 test/e2e.py --repo ~/before/.vim --json ~/e2e-master.json | grep -E "^#"' 1 1200
run 'python3 test/e2e.py --json ~/e2e-fix.json | grep -E "^#"' 1 1200
key C-l; prompt
run 'cd ~ && python3 src/matrix.py e2e-master.json e2e-fix.json' 2
snap matrix
key C-l; prompt

chapter "Read-back: pyte, a separate terminal emulator, replays this recording"
run 'uv run -q --with pyte python -I src/readback.py ~/.. | cut -c1-108' 2.5
snap readback
chapter "End"
typ 'exit'; key Enter
sleep 1.5
echo "done: $(ls "$OUT/shots" | grep -c ansi) snapshots; cast $(wc -c < "$OUT/demo.cast") bytes"
