"""T-EX1-FEWEST: independent replays of (Objective Codes) and (Family F) answers from the printed result.
Input is the distance table in the answer's Prefixpoint kernel (cross-checked against the ex1 oracle in run_codes.py)."""
import hashlib, os, sys
from fractions import Fraction as F
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'wx_weakest'))
from weaklib import parse, text, find, find_all, kernel, blocks, canonical, weakness, diameter

def color_cnf(n, cf, clq, k):
    """the CNF dcalc hashes (ops_sym.c color_cnf + the goal unit of sym_prove)"""
    tru = n * k + 1; cls = [[tru]]
    for v in range(n): cls.append([v * k + j + 1 for j in range(k)])
    for x in range(n):
        for y in range(x + 1, n):
            if cf[x][y]: cls += [[-(x * k + j + 1), -(y * k + j + 1)] for j in range(k)]
    cls += [[v * k + j + 1] for j, v in enumerate(clq[:k])]; cls.append([tru])
    return 'p cnf %d %d\n' % (tru, len(cls)) + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cls), tru, len(cls)

def field(res, h):
    x = find(find(res, 'Value'), h); return text(x[1]) if x else None

def check_common(res, states, bound, uniform=True):
    """partition covers every state once; codes, weakness and defect recomputed; defect within the bound"""
    bad = []; n = len(states); D = kernel(res, states); bl = blocks(res, states)
    if sorted(i for b in bl for i in b) != list(range(n)): bad.append('blocks do not partition the states')
    if str(len(bl)) != field(res, 'Codes'): bad.append('Codes %s, %d blocks' % (field(res, 'Codes'), len(bl)))
    if F(field(res, 'Weakness')) != weakness(bl, n): bad.append('weakness')
    d = diameter(bl, D); iv = find(find(res, 'Value'), 'Defect')[1]
    if [F(iv[1]), F(iv[2])] != [d, d]: bad.append('defect %s, recomputed %s' % (text(iv), d))
    if d > bound: bad.append('defect %s above the bound %s' % (d, bound))
    return bad, D, bl

def check_codes(res, states, bound):
    """unrestricted: certificate is a clique of k states, or a refutation of k-1 codes (CNF rebuilt and hashed)"""
    bad, D, bl = check_common(res, states, bound); n = len(states); k = len(bl)
    cf = [[D[x][y] > bound for y in range(n)] for x in range(n)]; ix = {s: i for i, s in enumerate(states)}
    clq = [ix[text(e)] for e in find(find(res, 'Evidence'), 'Clique')[1:]]
    if not all(cf[a][b] for i, a in enumerate(clq) for b in clq[i + 1:]): bad.append('clique has a compatible pair')
    kind = text(find(find(res, 'Evidence'), 'Kind')[1])
    if kind == 'ConflictClique':
        if len(clq) != k: bad.append('clique of %d for %d codes' % (len(clq), k))
    elif kind == 'ColoringRefutation':
        if text(find(find(res, 'Evidence'), 'Refutes')[1]) != '(Codes %d)' % (k - 1): bad.append('refutes the wrong count')
        t, nv, ncl = color_cnf(n, cf, clq, k - 1)
        if '"%s"' % hashlib.sha256(t.encode()).hexdigest() != text(find(res, 'CnfSha256')[1]): bad.append('refuted CNF sha256 differs')
    else: bad.append('certificate kind ' + kind)
    return bad

def brute(D, bound):
    """(fewest codes, largest weakness, codes of the first largest-weakness partition) over every partition"""
    n = len(D); best = [n + 1, F(-1), None]
    def rec(i, bl):
        if i == n:
            best[0] = min(best[0], len(bl)); w = weakness(bl, n)
            if w > best[1]: best[1], best[2] = w, len(bl)
            return
        for b in bl:
            if all(D[i][j] <= bound for j in b): b.append(i); rec(i + 1, bl); b.pop()
        bl.append([i]); rec(i + 1, bl); bl.pop()
    rec(0, []); return best

def bucket_members(m, states):
    """tied bucketings of 0..m-1 in the oracle's order (bit k of mask cuts after k); states are pairs"""
    for mask in range(1 << (m - 1)):
        bk = [0]
        for i in range(1, m): bk.append(bk[-1] + (mask >> (i - 1) & 1))
        ivs = [(bk.index(b), m - 1 - bk[::-1].index(b)) for b in range(bk[-1] + 1)]
        yield ivs, [(bk[p], bk[q]) for p, q in states]
def grid_members(r1, r2, v1, v2):
    """rounding grids, floor(v g + 1/2) (ex1lib.rnd), first parameter slowest"""
    h = F(1, 2)
    for a in range(r1[0], r1[1] + 1):
        c1 = [int(v * a + h) for v in v1]
        for b in range(r2[0], r2[1] + 1): yield (a, b), list(zip(c1, [int(v * b + h) for v in v2]))
def best_member(members, D, bound):
    n = len(D); best = None; tot = adm = 0
    cf = [[y for y in range(x + 1, n) if D[x][y] > bound] for x in range(n)]
    for par, code in members:
        tot += 1
        if any(code[x] == code[y] for x in range(n) for y in cf[x]): continue
        adm += 1; k = len(set(code))
        if best is None or k < best[0]: best = (k, par, code)
    return best, tot, adm

# ---- the ex1 belief memory from its definition (doc03 l.590-690; ex1lib.py l.22-55), without numpy ----
STATES = [(p, n) for p in range(16) for n in range(16)]
SV = [F(p, p + n) if p + n else F(1, 2) for p, n in STATES]
CV = [F(p + n, p + n + 4) for p, n in STATES]
def succ(gentle):
    I = {s: i for i, s in enumerate(STATES)}
    dec = (lambda p, n: ((p + 1) // 2, (n + 1) // 2) if p + n >= 8 else (p, n)) if gentle else (lambda p, n: (p // 2, n // 2))
    return [[I[min(p + 1, 15), n] for p, n in STATES], [I[p, min(n + 1, 15)] for p, n in STATES], [I[dec(p, n)] for p, n in STATES]]
def distance(gentle, g=F(1)):
    """d = max(d0, g d(Ta x, Ta y)) iterated to its fixpoint"""
    N = 256; sc = succ(gentle)
    D = [[max(abs(SV[x] - SV[y]), abs(CV[x] - CV[y])) for y in range(N)] for x in range(N)]; ch = True
    if g == 1:   # ranks instead of Fractions
        vals = sorted({v for r in D for v in r}); rk = {v: i for i, v in enumerate(vals)}; D = [[rk[v] for v in r] for r in D]
    pairs = [(x, y, [(s[x], s[y]) for s in sc]) for x in range(N) for y in range(x + 1, N)]
    while ch:
        ch = False; E = [r[:] for r in D]
        for x, y, nx in pairs:
            m = max(D[a][b] for a, b in nx)
            if g != 1: m = g * m
            if m > D[x][y]: E[x][y] = E[y][x] = m; ch = True
        D = E
    return [[vals[v] for v in r] for r in D] if g == 1 else D
def induce(bl, D, gentle):
    """(radius, arrow defect) of InduceApprox with Center representatives (ex1_oracle.py induce())"""
    sc = succ(gentle); code = {x: c for c, b in enumerate(bl) for x in b}
    rep = [min(b, key=lambda r: (max(D[x][r] for x in b), r)) for b in bl]
    q = [[code[s[r]] for r in rep] for s in sc]
    R = [[max(abs(SV[x] - SV[r]), abs(CV[x] - CV[r])) for r in rep] for x in range(256)]; ch = True
    while ch:
        ch = False
        for x in range(256):
            for c in range(len(rep)):
                m = max(R[s[x]][t[c]] for s, t in zip(sc, q))
                if m > R[x][c]: R[x][c] = m; ch = True
    return max(D[x][rep[code[x]]] for x in range(256)), max(R[x][code[x]] for x in range(256))
