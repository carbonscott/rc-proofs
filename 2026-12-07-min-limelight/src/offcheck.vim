let g:limelight_conceal_ctermfg = 240 | silent! set t_Co=256
execute 'set rtp+=' . $REFDIR | runtime plugin/limelight.vim
Limelight
call cursor(6,1) | doautocmd CursorMoved
split | call cursor(15,1) | doautocmd CursorMoved
let s:before = map(getwininfo(), 'len(filter(getmatches(v:val.winid), "v:val.group ==# ''LimelightDim''"))')
Limelight!
let s:after = map(getwininfo(), 'len(filter(getmatches(v:val.winid), "v:val.group ==# ''LimelightDim''"))')
call writefile(['stock limelight, 2 windows: dim matches per window before off=' . string(s:before) . ' after :Limelight! (no window change)=' . string(s:after)], $OUT)
qa!
