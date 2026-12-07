#!/bin/bash
# Drives the demo nvim in tmux server "mll" while it is recorded from server "rec".
set -u
D=/tmp/claude-1000/s/622345803007/scratchpad/proof
T="tmux -L mll"
mkdir -p $D/snaps; : > $D/chapters.tsv
chap() { printf '%s\t%s\n' "$(date +%s.%N)" "$1" >> $D/chapters.tsv; }
snap() { sleep 0.6
  $T capture-pane -p -e -t demo > $D/snaps/$1.demo.ans
  tmux -L rec capture-pane -p -e -t rec > $D/snaps/$1.full.ans
  date '+%Y-%m-%d %H:%M:%S %Z' > $D/snaps/$1.time; }
typ() { local s="$1" i c; for ((i=0;i<${#s};i++)); do c="${s:$i:1}"; [ "$c" = ";" ] && c="\;"; $T send-keys -t demo -l -- "$c"; sleep 0.045; done; }
key() { $T send-keys -t demo "$@"; }
pause() { sleep "${1:-1.5}"; }

pause 1.5
chap "Stock limelight.vim in this config: errors out"
typ "nvim --cmd 'let loaded_MinLimelight=1' --cmd 'set rtp+=\$PWD/limelight.vim' notes.md"; key Enter; pause 2
typ ":Limelight"; key Enter; pause 1.5; snap stock_error; pause 1.5
typ ":qa!"; key Enter; pause 1

chap "min-limelight, real config, Limelight off"
typ "nvim notes.md"; key Enter; pause 2
typ "6G"; pause 0.5; snap off; pause 1

chap ":Limelight on line 6: only lines 6-8 stay lit"
typ ":Limelight"; key Enter; pause 1; snap on_l6; pause 1.5

chap "j/k inside the paragraph: nothing changes"
typ "j"; pause 0.6; typ "j"; pause 0.8; snap on_l8; pause 1

chap "} to the blank line: both neighbours lit"
typ "}"; pause 1; snap blank_l9; pause 1.5

chap "Whitespace-only line 12 counts as blank"
typ "12G"; pause 1; snap ws_l12; pause 1.5
typ "13G"; pause 1; snap l13; pause 1

chap "Text changes without a cursor move (TextChanged)"
typ ":call setline(14, 'Line 14 was blank; now it is text.')"; key Enter; pause 1.2; snap textchanged; pause 1.5
typ "u"; pause 1.2; snap undo; pause 1

chap "Insert mode: the light follows as you type"
typ "15G"; pause 0.6; typ "o"; pause 0.3; typ "It grows as you type."; pause 0.8; snap insert; pause 1
key Escape; pause 0.8

chap "Split: each window keeps its own paragraph"
typ ":split"; key Enter; pause 0.8; typ "3G"; pause 0.8; key C-w; key j; pause 0.5; typ "20G"; pause 1; snap split; pause 1.5

chap ":Limelight again: off in every window"
typ ":Limelight"; key Enter; pause 1.2; snap split_off; pause 1.2
typ ":only"; key Enter; pause 0.8

chap "With :Focus (your Goyo stand-in) + [L mapping"
typ "gg"; pause 0.4; typ ":Focus w=76"; key Enter; pause 1.2; typ "6G"; pause 0.5; typ "[L"; pause 1.2; snap focus; pause 2
typ "[L"; pause 1; typ ":Focus"; key Enter; pause 1

chap "Quit"
typ ":qa!"; key Enter; pause 1.5
chap "END"
