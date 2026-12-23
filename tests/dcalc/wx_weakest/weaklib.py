"""T-EX1-WEAKEST helpers: S-expression parsing and independent replays of Greedy and Radius answers."""
import hashlib, re
from fractions import Fraction as F

def parse(s):
    toks = re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^()\s]+', s); st = [[]]
    for t in toks:
        if t == '(': st.append([])
        elif t == ')': x = st.pop(); st[-1].append(x)
        else: st[-1].append(t)
    return st[0]
def text(x): return x if isinstance(x, str) else '(' + ' '.join(text(y) for y in x) + ')'
def find(x, head):
    """first sublist (depth first) whose head is `head`"""
    if isinstance(x, list):
        if x and x[0] == head: return x
        for y in x:
            r = find(y, head)
            if r is not None: return r
    return None
def find_all(x, head, out=None):
    out = [] if out is None else out
    if isinstance(x, list):
        if x and x[0] == head: out.append(x)
        for y in x: find_all(y, head, out)
    return out
def rat(t): return F(t)

def kernel(res, states):
    """distance table from the Prefixpoint kernel (Entry x y d); absent pairs are 0"""
    ix = {s: i for i, s in enumerate(states)}; n = len(states); D = [[F(0)] * n for _ in range(n)]
    pp = [c for c in find_all(res, 'Certificate') if ['Kind', 'Prefixpoint'] in c][0]
    for e in find(pp, 'Kernel')[1:]:
        x, y, d = ix[text(e[1])], ix[text(e[2])], rat(e[3]); D[x][y] = D[y][x] = d
    return D
def blocks(res, states):
    ix = {s: i for i, s in enumerate(states)}
    return [[ix[text(m)] for m in b[1:]] for b in find(find(res, 'Value'), 'Partition')[1:]]
def canonical(bl): return sorted(sorted(b) for b in bl)

def greedy(D, lim):
    """the ex1 oracle greedy() (ex1_oracle.py l.646-668), on a distance table"""
    N = len(D); cl = [[i] for i in range(N)]; alive = list(range(N)); size = {i: 1 for i in range(N)}
    diam = {i: F(0) for i in range(N)}; CD = [row[:] for row in D]
    while True:
        bestp = None
        for x in range(len(alive)):
            A = alive[x]
            for y in range(x + 1, len(alive)):
                B = alive[y]; m = max(CD[A][B], diam[A], diam[B])
                if m <= lim:
                    key = (-size[A] * size[B], min(cl[A]), min(cl[B]))
                    if bestp is None or key < bestp[0]: bestp = (key, A, B, m)
        if bestp is None: break
        _, A, B, m = bestp
        cl[A] += cl[B]; size[A] += size[B]; diam[A] = m; alive.remove(B)
        for Z in alive:
            if Z != A: v = max(CD[A][Z], CD[B][Z]); CD[A][Z] = v; CD[Z][A] = v
    return [cl[A] for A in alive]
def weakness(bl, n): return sum(F(len(b) * len(b), n * n) for b in bl)
def diameter(bl, D): return max([D[x][y] for b in bl for x in b for y in b] + [F(0)])

def cover_cnf(n, wi, k):
    """the CNF dcalc hashes (ops_sym.c cover_cnf + the goal unit of sym_prove): returns (text, nv, ncl)"""
    tru = n + 1; nv = n + 1; cls = [[tru]]
    for x in range(n): cls.append([c + 1 for c in range(n) if wi[x][c]])
    if k <= 0: cls += [[-i] for i in range(1, n + 1)]
    elif k < n:
        base = nv; nv += (n - 1) * k; SV = lambda i, j: base + (i - 1) * k + j
        cls.append([-1, SV(1, 1)]); cls += [[-SV(1, j)] for j in range(2, k + 1)]
        for i in range(2, n):
            cls += [[-i, SV(i, 1)], [-SV(i - 1, 1), SV(i, 1)]]
            for j in range(2, k + 1): cls += [[-i, -SV(i - 1, j - 1), SV(i, j)], [-SV(i - 1, j), SV(i, j)]]
            cls.append([-i, -SV(i - 1, k)])
        cls.append([-n, -SV(n - 1, k)])
    cls.append([tru])
    body = ''.join(' '.join(map(str, c)) + ' 0\n' for c in cls)
    return 'p cnf %d %d\n' % (nv, len(cls)) + body, nv, len(cls)

def check_radius(res, states, lim):
    """independent replay of a Radius answer; returns a list of failed checks (empty = all hold)"""
    bad = []; n = len(states); D = kernel(res, states); ix = {s: i for i, s in enumerate(states)}
    val = find(res, 'Value'); cen = [ix[text(c)] for c in find(val, 'Representatives')[1:]]
    k = int(find(val, 'Codes')[1]); bl = blocks(res, states)
    if k != len(cen) or cen != sorted(cen): bad.append('Codes = number of centers, in declaration order')
    if not all(any(D[x][c] <= lim for c in cen) for x in range(n)): bad.append('centers cover every state within the bound')
    near = {x: min(cen, key=lambda c: (D[x][c], cen.index(c))) for x in range(n)}
    want = canonical([[x for x in range(n) if near[x] == c] for c in cen])
    if canonical(bl) != want: bad.append('classes = nearest center, ties to the first')
    dfx = max(D[x][near[x]] for x in range(n)); di = find(val, 'Defect')[1]
    if not (rat(di[1]) == rat(di[2]) == dfx and dfx <= lim): bad.append('defect = max distance to the center, within the bound')
    cr = [c for c in find_all(res, 'Certificate') if ['Kind', 'CoverRefutation'] in c]
    if not cr: return bad + ['CoverRefutation certificate']
    cr = cr[0]
    if int(find(cr, 'Refutes')[1][1]) != k - 1: bad.append('refutes k-1 centers')
    wi = [[D[x][c] <= lim for c in range(n)] for x in range(n)]
    cnf, nv, ncl = cover_cnf(n, wi, k - 1)
    if (int(find(cr, 'Variables')[1]), int(find(cr, 'Clauses')[1])) != (nv, ncl): bad.append('Variables/Clauses of the refuted CNF')
    if find(cr, 'CnfSha256')[1].strip('"') != hashlib.sha256(cnf.encode()).hexdigest(): bad.append('CnfSha256 = sha256 of the independently rebuilt CNF')
    return bad
