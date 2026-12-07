if $IMPL ==# 'ref'
  let g:limelight_conceal_ctermfg = 240 | silent! set t_Co=256
  execute 'set rtp+=' . $REFDIR | runtime plugin/limelight.vim
else
  source ~/.vim/bundle/vim-min-limelight/min-limelight.vim
endif
Limelight
let s:n = 2000
let s:t = reltime()
for s:i in range(s:n)
  call cursor(40000 + (s:i % 2) * 20000 + s:i, 1)
  doautocmd CursorMoved
endfor
call writefile([printf('%s %s %s  %.3f ms per CursorMoved (cursor moves each time)', $IMPL, $ED, expand('%'), reltimefloat(reltime(s:t)) * 1000 / s:n)], $OUT, 'a')
qa!
