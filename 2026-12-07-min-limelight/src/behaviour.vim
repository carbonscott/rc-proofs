" Behaviour checks with the real config loaded. Writes PASS/FAIL lines to $OUT.
let s:r = []
function! Check(name, got, want)
  call add(s:r, printf('%s  %-46s got=%s want=%s', a:got ==# a:want ? 'PASS' : 'FAIL', a:name, string(a:got), string(a:want)))
endfunction
function! Ours(win) abort
  return len(filter(getmatches(a:win), 'v:val.id == 4747'))
endfunction
function! AllOurs()
  return map(getwininfo(), 'Ours(v:val.winid)')
endfunction
function! Fg()
  return synIDattr(synIDtrans(hlID('LimelightDim')), 'fg', 'cterm')
endfunction

" 1. toggle on / off
call cursor(6, 1)
Limelight
call Check('on: autocmds registered', exists('#MinLimelight#CursorMoved'), 1)
call Check('on: one dim match in window', Ours(win_getid()), 1)
call Check('on: dark background -> ctermfg 240', Fg(), '240')
Limelight
call Check('toggle off: autocmds gone', exists('#MinLimelight#CursorMoved'), 0)
call Check('toggle off: match gone', Ours(win_getid()), 0)
Limelight!
call Check(':Limelight! while off stays off, no error', exists('#MinLimelight#CursorMoved'), 0)

" 2. three windows across two tabs, then :Limelight! clears all of them
Limelight
split
doautocmd WinEnter
call cursor(15, 1) | doautocmd CursorMoved
tabnew notes.md
doautocmd BufEnter
call Check('tab 2 window dimmed on entry', Ours(win_getid()), 1)
tabprevious
call Check('3 windows / 2 tabs each hold the match', AllOurs(), [1, 1, 1])
Limelight!
call Check(':Limelight! clears every window+tab', AllOurs(), [0, 0, 0])
tabonly | only

" 3. colorscheme reload keeps the dim colour; plain :hi clear (no event) is the control
Limelight
colorscheme default
call Check('after :colorscheme (bg='.&bg.') dim colour re-set', Fg(), &bg ==# 'light' ? '250' : '240')
hi clear
call Check('control: :hi clear alone wipes it', Fg(), '')
Limelight!

" 4. light background and user override
set background=light
Limelight
call Check('light background -> ctermfg 250', Fg(), '250')
Limelight!
let g:LIMELIGHT_FG = 244
Limelight
call Check('g:LIMELIGHT_FG=244 honoured', Fg(), '244')
Limelight!
unlet g:LIMELIGHT_FG

" 5. the [L mapping toggles
execute "normal [L"
call Check('[L mapping turns it on', exists('#MinLimelight#CursorMoved'), 1)
execute "normal [L"
call Check('[L mapping turns it off', exists('#MinLimelight#CursorMoved'), 0)

call add(s:r, 'ERRORS ' . join(filter(split(execute('messages'), "\n"), 'v:val =~# "^E\\d\\+:" && v:val !~# "E529"'), ' | '))
call writefile(s:r, $OUT)
qa!
