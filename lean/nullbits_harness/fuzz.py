"""Differential test: C harness vs. reference models of null_val.c (see NullBits.lean)."""
import random, subprocess, sys

def size(n): return (n + 7) // 8

def pack(z, n):  # faithful: OR of (byte << k) truncated to 8 bits, no normalisation
    out = []
    for i in range(size(n)):
        v = 0
        for k in range(7, -1, -1):
            c = i * 8 + (7 - k)
            if c < n:
                v |= ((z[c] & 0xFF) << k) & 0xFF
        out.append(v)
    return out

def unpack(f, n): return [(f[c // 8] >> (7 - c % 8)) & 1 for c in range(n)]

def init(cols):
    return [0xFF if (i + 1) * 8 <= cols else (0xFF << ((i + 1) * 8 - cols)) & 0xFF
            for i in range(size(cols))]

def setflags(z, f, col, n, ncols):
    if col == 0 and n == ncols:
        return 0, pack(z, n)
    out = []
    old = unpack(f, ncols)
    for i in range(size(ncols)):
        v = 0
        for k in range(7, -1, -1):
            c = i * 8 + (7 - k)
            if col <= c < col + n:
                v |= ((z[c - col] & 0xFF) << k) & 0xFF
            elif c < ncols:
                v |= old[c] << k
        out.append(v)
    return 1, out

def hexs(b): return ''.join('%02x' % x for x in b)
def byte(): return random.choice([0, 1]) if random.random() < .9 else random.randrange(-128, 256)

random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
cases, exp = [], []
for _ in range(40000):
    t = random.choice('PIS')
    if t == 'P':
        n = random.randint(1, 40) if random.random() < .95 else random.randint(-2, 0)
        z = [byte() for _ in range(max(n, 0))]
        cases.append('P %d %s' % (n, ' '.join(map(str, z))))
        if n <= 0: exp.append('FATAL')
        else:
            f = pack(z, n); exp.append('%s %s' % (hexs(f), ''.join(map(str, unpack(f, n)))))
    elif t == 'I':
        c = random.randint(-1, 40)
        cases.append('I %d' % c); exp.append('FATAL' if c <= 0 else hexs(init(c)))
    else:
        ncols = random.randint(1, 40) if random.random() < .95 else random.randint(-2, 0)
        if ncols <= 0:
            col, n = random.randint(-2, 2), random.randint(-2, 2) if random.random() < .5 else ncols
            if random.random() < .3: col, n = 0, ncols
            z = [byte() for _ in range(max(n, 0))]
            cases.append('S %d %d %d %s' % (ncols, col, n, ' '.join(map(str, z))))
            exp.append('FATAL')
            continue
        col = random.randint(-2, ncols + 2) if random.random() < .3 else random.randint(0, ncols - 1)
        n = random.randint(0, max(0, ncols - col) + (3 if random.random() < .3 else 0)) if random.random() < .9 else ncols
        if random.random() < .15: col, n = 0, ncols
        n = max(n, 0)
        f = [random.randrange(256) for _ in range(size(ncols))]
        z = [byte() for _ in range(n)]
        cases.append('S %d %d %d %s %s' % (ncols, col, n, hexs(f) and ' '.join('%02x' % x for x in f), ' '.join(map(str, z))))
        r, o = setflags(z, f, col, n, ncols); exp.append('%d %s' % (r, hexs(o)))
open('cases.txt','w').write('\n'.join(cases)+'\n')
res = subprocess.run(['./harness'], input='\n'.join(cases) + '\n', capture_output=True, text=True)
if res.returncode: print('harness failed', res.returncode, res.stderr[:2000]); sys.exit(1)
got = res.stdout.split('\n')[:-1]
bad = [(c, e, g) for c, e, g in zip(cases, exp, got) if e != g]
open('c_out.txt','w').write(res.stdout)
print(len(cases), 'cases;', len(bad), 'mismatches;', len(got) == len(cases))
for b in bad[:5]: print(b)
