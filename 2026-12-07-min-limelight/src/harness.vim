" Parity harness. Env: IMPL=mine|ref, OUT=<file>. Moves the cursor to every
" line (first and last column), fires CursorMoved, then reads back which lines
" any LimelightDim match covers, using Vim's own regex engine on the buffer.
set nocompatible
if $IMPL ==# 'ref'
  let g:limelight_conceal_ctermfg = 240
  let g:limelight_conceal_guifg = '#585858'
  silent! set t_Co=256
  execute 'set rtp+=' . $REFDIR
  runtime plugin/limelight.vim
else
  source ~/.vim/bundle/vim-min-limelight/min-limelight.vim
endif
Limelight

function! Dimmed()
  let pats = map(filter(getmatches(), 'v:val.group ==# "LimelightDim"'), 'v:val.pattern')
  let save = getpos('.')
  let res = []
  for k in range(1, line('$'))
    for p in pats
      call cursor(k, 1)
      if searchpos(p, 'cnW', k) != [0, 0]
        call add(res, k)
        break
      endif
    endfor
  endfor
  call setpos('.', save)
  return res
endfunction

let s:out = []
for s:L in range(1, line('$'))
  for s:c in uniq([1, max([1, col([s:L, '$']) - 1])])
    call cursor(s:L, s:c)
    doautocmd CursorMoved
    call add(s:out, printf("%d\t%d\t%s", s:L, s:c, join(Dimmed(), ',')))
  endfor
endfor
call add(s:out, 'MSG ' . substitute(execute('messages'), '\n', ' | ', 'g'))
call writefile(s:out, $OUT)
qa!
