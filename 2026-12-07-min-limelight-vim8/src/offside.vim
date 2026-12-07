" Side effects of :Limelight off with 4 windows in 2 tabs. Writes PASS/FAIL to $OUT.
let s:r = []
function! Check(name, got, want)
  call add(s:r, printf('%s  %-52s got=%s want=%s', a:got ==# a:want ? 'PASS' : 'FAIL', a:name, string(a:got), string(a:want)))
endfunction
function! Ours(win)
  return len(filter(getmatches(a:win), 'v:val.id == 4747'))
endfunction
let g:fired = []
augroup OffSpy
  autocmd!
  autocmd WinEnter * call add(g:fired, 'WinEnter')
  autocmd WinLeave * call add(g:fired, 'WinLeave')
  autocmd BufEnter * call add(g:fired, 'BufEnter')
  autocmd BufLeave * call add(g:fired, 'BufLeave')
  autocmd TabEnter * call add(g:fired, 'TabEnter')
  autocmd TabLeave * call add(g:fired, 'TabLeave')
augroup END
Limelight
call cursor(6, 3) | doautocmd CursorMoved
split | call cursor(15, 1) | doautocmd CursorMoved
vsplit | call cursor(20, 4) | doautocmd CursorMoved
tabnew notes.md | call cursor(22, 2) | doautocmd CursorMoved
tabprevious
2wincmd w | 3wincmd w
" now: tab 1, current window 3, previous window 2
let s:before = {'tab': tabpagenr(), 'win': winnr(), 'prev': winnr('#'),
      \ 'curs': map(getwininfo(), '[v:val.winid, getcurpos(v:val.winid)[1:2]]')}
call Check('before off: every window in both tabs dimmed', map(getwininfo(), 'Ours(v:val.winid)'), [1, 1, 1, 1])
let g:fired = []
Limelight!
call Check('after off: no window in any tab dimmed', map(getwininfo(), 'Ours(v:val.winid)'), [0, 0, 0, 0])
call Check('current tab unchanged', tabpagenr(), s:before.tab)
call Check('current window unchanged', winnr(), s:before.win)
call Check('previous window (wincmd p) unchanged', winnr('#'), s:before.prev)
call Check('cursor in every window unchanged', map(getwininfo(), '[v:val.winid, getcurpos(v:val.winid)[1:2]]'), s:before.curs)
call Check('no Win/Buf/Tab Enter/Leave autocmd fired', g:fired, [])
call Check('Limelight autocmds removed', exists('#MinLimelight#CursorMoved'), 0)
" a fresh single window with no previous window: off must not error
tabonly | only
Limelight
Limelight
call Check('off with no previous window: no error', filter(split(execute('messages'), "\n"), 'v:val =~# "^E\\d\\+:" && v:val !~# "E529"'), [])
call writefile(s:r, $OUT)
qa!
