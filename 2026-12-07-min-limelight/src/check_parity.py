import sys, glob, os, re
exp = {}
for line in open('expected.tsv'):
    c, a, b = map(int, line.split())
    exp[c] = (a, b)
N = 23
rows = []
def load(p):
    d, msg = {}, ''
    for line in open(p):
        line = line.rstrip('\n')
        if line.startswith('MSG '): msg = ' '.join(re.findall(r'E\d+:[^|]*', line)); continue
        L, c, dim = line.split('\t')
        d[(int(L), int(c))] = tuple(int(x) for x in dim.split(',') if x)
    return d, msg
ok = True
for ed in ('nvim', 'vim'):
    for impl in ('mine', 'ref'):
        d, msg = load(f'parity/{impl}.{ed}.notes.md.tsv')
        bad = [(k, v) for k, v in d.items()
               if v != tuple(x for x in range(1, N+1) if not exp[k[0]][0] <= x <= exp[k[0]][1])]
        print(f'notes.md  {impl:4} {ed:4}  positions={len(d):2}  mismatches_vs_expected={len(bad)}  errors={msg!r}')
        ok &= not bad and not msg
        for b in bad[:5]: print('   ', b)
for f in ('empty.txt', 'one.txt', 'allblank.txt', 'leading.txt'):
    for ed in ('nvim', 'vim'):
        m, mm = load(f'parity/mine.{ed}.{f}.tsv'); r, rm = load(f'parity/ref.{ed}.{f}.tsv')
        same = m == r
        print(f'{f:12} {ed:4}  positions={len(m)}  mine==limelight: {same}  mine={sorted(m.items())}  errors={mm!r}/{rm!r}')
        ok &= same and not mm
print('ALL PASS' if ok else 'SOMETHING FAILED')
