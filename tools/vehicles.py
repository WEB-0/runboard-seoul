# 런보드 서울: 탈것. taxi sedan suv bus truck scooter
# 실행: Blender -b --factory-startup -P tools/vehicles.py -- taxi
# 차체를 '둘레 x 높이'로 펼친 도면에 창·램프·이음선을 그리고, 삼각형으로 나눈 다음 곡면에 감싼다.
# 법선은 삼각형이 아니라 곡면 식에서 직접 얻으므로 면 수가 적어도 도장이 매끈하게 비친다.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from bisect import bisect_right
from contextlib import contextmanager
from mathutils.geometry import delaunay_2d_cdt

def ss(x, a=0., b=1.): x = min(1, max(0, (x-a)/(b-a))); return x*x*(3-2*x)
def mix(a, b, t): return a+(b-a)*t

# ---------------------------------------------------------------- 곡선과 곡면
class Cv:
    """점들을 지나는 1차원 곡선. c2=True 면 자연 3차 스플라인, 아니면 넘치지 않는 PCHIP. 끝 바깥은 직선으로 잇는다"""
    def __init__(s, pts, c2=False):
        s.x = [float(p[0]) for p in pts]; s.y = [float(p[1]) for p in pts]; n = len(s.x)
        h = [s.x[i+1]-s.x[i] for i in range(n-1)]; d = [(s.y[i+1]-s.y[i])/h[i] for i in range(n-1)]
        if n == 2: m = [d[0]]*2
        elif c2:
            A = np.zeros((n, n)); b = np.zeros(n); A[0, 0] = A[-1, -1] = 2; A[0, 1] = A[-1, -2] = 1; b[0] = 3*d[0]; b[-1] = 3*d[-1]
            for i in range(1, n-1): A[i, i-1] = 1/h[i-1]; A[i, i] = 2/h[i-1]+2/h[i]; A[i, i+1] = 1/h[i]; b[i] = 3*(d[i-1]/h[i-1]+d[i]/h[i])
            m = np.linalg.solve(A, b).tolist()
        else:
            m = [d[0]]+[0]*(n-2)+[d[-1]]
            for i in range(1, n-1):
                if d[i-1]*d[i] > 0: a, b = 2*h[i]+h[i-1], h[i]+2*h[i-1]; m[i] = (a+b)/(a/d[i-1]+b/d[i])
        s.m = m
    def __call__(s, x):
        X, Y, m = s.x, s.y, s.m
        if x <= X[0]: return Y[0]+m[0]*(x-X[0])
        if x >= X[-1]: return Y[-1]+m[-1]*(x-X[-1])
        i = bisect_right(X, x)-1; h = X[i+1]-X[i]; t = (x-X[i])/h; a = 1-t
        return Y[i]*(1+2*t)*a*a+m[i]*h*t*a*a+Y[i+1]*t*t*(3-2*t)-m[i+1]*h*t*t*a

class Belt:
    """차체를 한 바퀴 두르는 면. t = 앞 가운데(0)에서 +X 쪽으로 돌아 뒤 가운데(T)까지 잰 길이, z = 높이.
    off(t, z, y, ny): 바깥으로 나온 정도, shear(t, z): 앞뒤로 기울인 정도, xs(z): 높이에 따른 폭 비율"""
    def __init__(s, plan, off, shear=None, n=1400):
        plan = list(plan); e = [(-x, y) for x, y in plan[2:0:-1]]+plan+[(-x, y) for x, y in plan[-2:-4:-1]]; u = [0]
        for a, b in zip(e, e[1:]): u.append(u[-1]+math.hypot(b[0]-a[0], b[1]-a[1]))
        cx, cy = Cv(list(zip(u, [p[0] for p in e])), True), Cv(list(zip(u, [p[1] for p in e])), True); U = np.linspace(u[2], u[-3], n)
        X, Y = np.array([cx(v) for v in U]), np.array([cy(v) for v in U]); L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]); s.T = float(L[-1]); W = np.linspace(0, s.T, n)
        X, Y = np.interp(W, L, X), np.interp(W, L, Y); dx, dy = np.gradient(X), np.gradient(Y); l = np.hypot(dx, dy); s.X, s.Y, s.NX, s.NY = X.tolist(), Y.tolist(), (dy/l).tolist(), (-dx/l).tolist(); s.X[0] = s.X[-1] = s.NX[0] = s.NX[-1] = 0
        s.n = n; s.off = off; s.shear = shear; s.xs = None; s.tw = float(W[int(np.argmax(X))])
    def c(s, t):
        f = t/s.T*(s.n-1); i = min(s.n-2, max(0, int(f))); f -= i; g = 1-f
        return s.X[i]*g+s.X[i+1]*f, s.Y[i]*g+s.Y[i+1]*f, s.NX[i]*g+s.NX[i+1]*f, s.NY[i]*g+s.NY[i+1]*f
    def P(s, t, z):
        m = 1
        if t < 0: t, m = -t, -1
        elif t > s.T: t, m = 2*s.T-t, -1
        x, y, nx, ny = s.c(t); d = s.off(t, z, y, ny); return Vector((m*(x+nx*d)*(s.xs(z) if s.xs else 1), y+ny*d+(s.shear(t, z) if s.shear else 0), z))
    def _find(s, f, a, b):
        for _ in range(34):
            m = (a+b)/2
            if f(m) < 0: a = m
            else: b = m
        return (a+b)/2
    def F(s, x, z): return (0. if x <= 0 else s._find(lambda t: s.P(t, z).x-x, 0, s.tw), z)          # 앞에서 본 x
    def R(s, x, z): return (s.T if x <= 0 else s._find(lambda t: x-s.P(t, z).x, s.tw, s.T), z)        # 뒤에서 본 x
    def S(s, y, z): return (s._find(lambda t: s.P(t, z).y-y, 0, s.T), z)                              # 옆에서 본 y

def refine(f, u0, u1, tol, lmax, _d=0, _a=None, _b=None):
    """곡선 f(u) 를 꺾은선으로 바꿀 때 필요한 u 목록 (u0 포함, u1 제외)"""
    a = f(u0) if _a is None else _a; b = f(u1) if _b is None else _b; m = (u0+u1)/2; p = f(m)
    if _d < 9 and ((p-(a+b)/2).length > tol or (a-b).length > lmax or (_d == 0 and (f(u0*.7+u1*.3)-(a*.7+b*.3)).length > tol)): return refine(f, u0, m, tol, lmax, _d+1, a, p)+refine(f, m, u1, tol, lmax, _d+1, p, b)
    return [u0]
def path(P, pts, tol, lmax, closed=False):
    """도면 위 꺾은선(a,b)을 곡면에 맞게 더 잘게 나눈다"""
    o = []; n = len(pts)
    for i in range(n if closed else n-1):
        a, b = pts[i], pts[(i+1) % n]
        o += [(mix(a[0], b[0], u), mix(a[1], b[1], u)) for u in refine(lambda u: P(mix(a[0], b[0], u), mix(a[1], b[1], u)), 0, 1, tol, lmax)]
    return o if closed else o+[tuple(pts[-1][:2])]
def smoothpath(pts, n=4):
    """꺾은선을 부드러운 곡선으로"""
    u = [0]
    for a, b in zip(pts, pts[1:]): u.append(u[-1]+math.hypot(b[0]-a[0], b[1]-a[1]))
    x, y = Cv(list(zip(u, [p[0] for p in pts])), len(pts) > 3), Cv(list(zip(u, [p[1] for p in pts])), len(pts) > 3); m = (len(pts)-1)*n; return [(x(u[-1]*i/m), y(u[-1]*i/m)) for i in range(m+1)]
def rnd(poly, r, n=3):
    """다각형 모서리를 둥글게. r 은 수 또는 모서리마다의 목록"""
    o = []; m = len(poly); r = r if hasattr(r, '__len__') else [r]*m
    for i in range(m):
        p, a, b = Vector(poly[i][:2]), Vector(poly[i-1][:2]), Vector(poly[(i+1) % m][:2]); q = min(r[i], (a-p).length*.48, (b-p).length*.48)
        if q < 1e-4: o.append(tuple(p)); continue
        a = p+(a-p).normalized()*q; b = p+(b-p).normalized()*q
        for j in range(n+1): t = j/n; o.append(tuple(a*(1-t)**2+p*2*t*(1-t)+b*t*t))
    return o
def strip(pts, w, closed=False):
    """꺾은선을 폭 w 의 띠(다각형)로. closed 면 (바깥, 안) 두 고리"""
    n = len(pts); L, R = [], []
    for i in range(n):
        p = Vector(pts[i][:2]); a = Vector(pts[i-1][:2]) if (i or closed) else None; b = Vector(pts[(i+1) % n][:2]) if (i < n-1 or closed) else None
        d1 = (p-a).normalized() if a is not None else None; d2 = (b-p).normalized() if b is not None else None; d1 = d1 or d2; d2 = d2 or d1; d = (d1+d2)
        d = d.normalized() if d.length > 1e-6 else d1; q = Vector((-d.y, d.x))/max(.35, d.dot(d1)); L.append(tuple(p+q*w/2)); R.append(tuple(p-q*w/2))
    return (L, R) if closed else R+L[::-1]
def inpoly(poly, X, Y):
    c = np.zeros(len(X), bool); j = len(poly)-1
    for i in range(len(poly)):
        xi, yi = poly[i][:2]; xj, yj = poly[j][:2]
        if yi != yj: c ^= ((yi > Y) != (yj > Y)) & (X < (xj-xi)*(Y-yi)/(yj-yi)+xi)
        j = i
    return c

class Car(Kit):
    """곡면의 정확한 법선을 함께 싣는 Kit"""
    def __init__(s, name): super().__init__(name); s.nm = {}
    def nface(s, pts, nr, uv=None, smooth=60):
        R = s.M.to_3x3()
        for p, n in zip(pts, nr):
            q = s.M @ Vector(p); s.nm.setdefault(tuple(round(c*5000) for c in q), set()).add(tuple(round(c, 3) for c in (R @ n).normalized()))
        return s.face(pts, uv, smooth)
    def _solve(s, P):
        r = super()._solve(P); p, N = r[0], r[1]
        for i in range(0, len(p), 3):
            f = np.cross(p[i+1]-p[i], p[i+2]-p[i]); f /= np.linalg.norm(f)+1e-20
            for j in (i, i+1, i+2):
                g = s.nm.get(tuple(round(float(c)*5000) for c in p[j]))
                if g:
                    a = sum((np.array(n) for n in g if n[0]*f[0]+n[1]*f[1]+n[2]*f[2] > .5), np.zeros(3)); l = np.linalg.norm(a)
                    if l > 1e-6: N[j] = a/l
        return r
    def bakeall(s, reach, ao=40, ground=('body', 'lod')):
        """덩어리마다 따로 굽는다 (서로 겹쳐 놓인 part 끼리 그늘지지 않게). 바닥은 z=0"""
        out = {}
        for q in [q for q in s.parts if s.parts[q].fs and q != '_g']:
            g = q in ground or ground is True
            if g: s.part('_g'); s.mat('plain').face([(0, 0, 0), (1e-3, 0, 0), (0, 1e-3, 0)])
            s.bake(ao=ao, reach=reach, ground=g, only=[q]+(['_g'] if g else [])); s.drop('_g'); s.res.pop('_g', None); out.update(s.res)
        s.res = out; s.stat = {q: (len(v[0]), len(v[9])//3) for q, v in out.items()}; return s
    @contextmanager
    def frame(s, M):
        s._st.append(s.M.copy()); s.M = s.M @ M
        try: yield s
        finally: s.pop()

class Sheet:
    """곡면 P(a,b) 위의 도면. edge = 바깥 테두리 [(a,b) 또는 (a,b,정확한 점)], 반시계"""
    def __init__(s, P, edge, e=.008): s.P = P; s.edge = edge; s.reg = []; s.g = []; s.cr = []; s.e = e
    def add(s, poly, m, depth=0., wall=None, one=False):
        """one=True 면 +X 쪽에만"""
        s.reg.append((poly, m, depth, wall, one)); return s
    def line(s, pts, w, m, depth=0., closed=False, base=None):
        if closed: a, b = strip(pts, w, True); s.add(a, m, depth); s.add(b, base, 0)
        else: s.add(strip(pts, w), m, depth)
        return s
    def grid(s, A, B): s.g += [(a, b) for a in A for b in B]; return s
    def n(s, a, b): e = s.e; return (s.P(a+e, b)-s.P(a-e, b)).cross(s.P(a, b+e)-s.P(a, b-e)).normalized()
    def at(s, a, b, up=0.):
        """곡면 위 한 점의 좌표계: x = a 방향, -y = 바깥, z = 위"""
        n = s.n(a, b); x = s.P(a+s.e, b)-s.P(a-s.e, b); x = (x-n*x.dot(n)).normalized(); z = n.cross(x); return Matrix.Translation(s.P(a, b)+n*up) @ Matrix((x, -n, z)).transposed().to_4x4()
    def build(s, k, base, tol=.0016, lmax=.34, clear=.018, mirror=True, smooth=60, sides=None):
        pts, con, ex = [], [], {}
        def loop(q):
            i = len(pts); m = len(q); pts.extend(Vector(p[:2]) for p in q); con.extend((i+j, i+(j+1) % m) for j in range(m))
        loop(s.edge); ex = {i: p[2] for i, p in enumerate(s.edge) if len(p) > 2}
        for poly, *_ in s.reg: loop(path(s.P, poly, tol, lmax, True))
        for q in s.cr: i = len(pts); pts.extend(Vector(p) for p in q); con.extend((i+j, i+j+1) for j in range(len(q)-1))      # 접힌 선: 다른 선과 만나는 곳에 꼭짓점이 생긴다
        if s.g:
            g = np.array(s.g); g = g[inpoly(s.edge, g[:, 0], g[:, 1])]; far = np.full(len(g), 9.)
            for i, j in con:
                a, b = np.array(pts[i]), np.array(pts[j]); d = b-a; t = np.clip(((g-a) @ d)/max(d @ d, 1e-12), 0, 1); far = np.minimum(far, np.hypot(*(g-a-t[:, None]*d).T))
            pts.extend(Vector(q) for q in g[far > clear])
        V, _, F, ov, _, _ = delaunay_2d_cdt(pts, con, [], 0, 1e-5); xy = np.array([tuple(v) for v in V]); F = [f if (V[f[1]]-V[f[0]]).cross(V[f[2]]-V[f[0]]) > 0 else f[::-1] for f in F]
        cx = xy[np.array(F)].mean(1); ok = inpoly(s.edge, cx[:, 0], cx[:, 1]); reg = np.full(len(F), -1)
        for i, (poly, *_) in enumerate(s.reg): reg[inpoly(poly, cx[:, 0], cx[:, 1])] = i
        dep = lambda r: s.reg[r][2] if r >= 0 else 0.
        nc, pc = {}, {}
        def N(v):
            if v not in nc: nc[v] = s.n(*xy[v])
            return nc[v]
        def Q(v, d):
            if (v, d) not in pc:
                e = next((ex[o] for o in ov[v] if o in ex), None); p = e if e is not None else s.P(*xy[v]); pc[v, d] = p-N(v)*d if d else p
            return pc[v, d]
        E = {}; W = []
        for f, r, o in zip(F, reg, ok):
            if o:
                for i in range(3): E[f[i], f[(i+1) % 3]] = r
        for (a, b), r in E.items():
            q = E.get((b, a))
            if q is not None and dep(q) > dep(r)+1e-6: W.append(([Q(b, dep(r)), Q(a, dep(r)), Q(a, dep(q)), Q(b, dep(q))], s.reg[q][3] or s.reg[q][1]))
        for m in (sides or ((1, -1) if mirror else (1,))):
            fl = lambda p: Vector((p.x*m, p.y, p.z))
            for f, r, o in zip(F, reg, ok):
                if not o or (r >= 0 and s.reg[r][1] is None): continue
                k.mat(*(s.reg[r][1] if r >= 0 and not (m < 0 and s.reg[r][4]) else base)); d = dep(r); f = f if m > 0 else f[::-1]; k.nface([fl(Q(v, d)) for v in f], [fl(N(v)) for v in f], [tuple(xy[v]) for v in f], smooth)
            for q, w in W: k.mat(*w); k.face([fl(p) for p in (q if m > 0 else q[::-1])], smooth=0)
        return s

# ---------------------------------------------------------------- 재질
BLACK = ('plain', (.016, .016, .018)); DARK = ('plain', (.006, .006, .007)); SEAM = ('plain', (.010, .010, .011)); GLOSS = ('autoglass', (1, 1, 1)); CHROME = ('chrome', (1, 1, 1)); SATIN = ('chrome', (.45, .45, .47))
HEAD = ('headlight', (1, 1, 1)); HEADD = ('headlight', (.30, .32, .36)); TAIL = ('taillight', (1, 1, 1)); TAILD = ('taillight', (.22, .22, .22)); IND = ('indicator', (1, 1, 1)); REV = ('plain', (.46, .47, .49)); REFL = ('plain', (.30, .010, .012)); WHITE = ('paint', (1, 1, 1))

# ---------------------------------------------------------------- 바퀴
def wheel(k, r, w, rr, spokes=5, twin=True, face=('plain', (.40, .41, .43)), pocket=('plain', (.02, .02, .022)), n=26, two=True):
    """원점 = 바퀴 중심, 회전축 X. 안팎이 같은 모양이라 어느 쪽에 달아도 된다"""
    with k.at(rot=(0, 90, 0)):
        k.mat('rubber', (1, 1, 1)); h = w/2; k.lathe([(rr-.002, -h*.80), (rr+.012, -h*.93), (mix(rr, r, .5), -h), (r-.022, -h*.92), (r-.004, -h*.72), (r, -h*.35), (r, h*.35), (r-.004, h*.72), (r-.022, h*.92), (mix(rr, r, .5), h), (rr+.012, h*.93), (rr-.002, h*.80)], n, smooth=50)
        for m in ((1, -1) if two else (1,)):
            with k.at(scale=(1, 1, m)):
                k.mat('chrome', (.8, .8, .82)); k.lathe([(rr+.006, h*.90), (rr-.004, h*.94), (rr-.016, h*.88)], n, smooth=50); k.mat(*pocket); k.lathe([(rr-.016, h*.88), (rr-.034, h*.12)], n, smooth=50)
                k.mat('chrome', (.30, .29, .28)); k.lathe([(rr-.034, h*.12), (rr*.42, h*.12)], n//2, smooth=0); k.mat(*pocket); k.lathe([(rr*.42, h*.30), (0, h*.30)], n//2, smooth=0)
                for i in range(spokes):
                    for o in ((-1, 1) if twin else (0,)):
                        a = 2*math.pi*(i+.5)/spokes; ro, ri = rr-.013, rr*.20; b0, b1 = a+o*.30, a+o*.155; hw0, hw1 = (.030, .017) if twin else (.055, .036); zi, zo = h*.62, h*.86
                        pt = lambda rad, an, s, z: (rad*math.cos(an)-s*math.sin(an), rad*math.sin(an)+s*math.cos(an), z)
                        A = [pt(ri, b0, -hw0, zi), pt(ri, b0, 0, zi+.012), pt(ri, b0, hw0, zi)]; C = [pt(ro, b1, -hw1, zo), pt(ro, b1, 0, zo+.004), pt(ro, b1, hw1, zo)]; D = [pt(ri, b0, -hw0*.8, h*.25), pt(ri, b0, hw0*.8, h*.25)]; G = [pt(ro, b1, -hw1*.7, h*.5), pt(ro, b1, hw1*.7, h*.5)]
                        k.mat(*face); k.face([A[0], C[0], C[1], A[1]], smooth=30); k.face([A[1], C[1], C[2], A[2]], smooth=30); k.mat(*pocket); k.face([D[0], G[0], C[0], A[0]], smooth=0); k.face([A[2], C[2], G[1], D[1]], smooth=0)
                k.mat(*face); k.lathe([(rr*.27, h*.60), (rr*.24, h*.70), (rr*.12, h*.74)], 14, smooth=50); k.mat('plain', (.03, .03, .032)); k.lathe([(rr*.12, h*.74), (rr*.10, h*.78), (0, h*.79)], 14, smooth=50)

def wheel_lod(k, r, w, rr, at, n=8):
    x, y, z = at; s = 1 if x > 0 else -1
    with k.at((x, y, z), (0, 90, 0), (1, 1, s)):
        h = w/2; k.mat('rubber'); k.lathe([(r, -h), (r, h), (rr, h)], n, smooth=30); k.mat('chrome', (.35, .35, .37)); k.lathe([(rr, h), (0, h*.8)], n, smooth=30)

# ---------------------------------------------------------------- 승용차
class Spec:
    tol = .0030                                                                        # 곡선을 꺾은선으로 바꿀 때 허용하는 어긋남 (m)
    def __init__(s, **k): s.__dict__.update(k)

def auto(k, c, lod=False):
    """승용차 한 대. c = Spec (치수와 곡선, 꾸밈 함수)"""
    tol, lmax = (.024, 1.6) if lod else (c.tol, .5); ya, yb, r = c.ya, c.yb, c.r; PT = ('paint', c.col); Ra = c.arch
    zt = A = None
    def off(t, z, y, ny):
        f = ny*ny if ny < 0 else 0; g = ny*ny if ny > 0 else 0; sd = 1-f-g; d = f*c.df(z)+g*c.dr(z)+sd*c.ds(z-c.rise*y*ss(z, .3, .6))
        e_ = z-c.crz(y); d -= sd*((c.cra*(1-math.exp(-e_/.035)) if e_ > 0 else c.cra*.75*(1-math.exp(e_/.045)))*ss(y, ya-.75, ya+.1)*(1-.5*ss(y, yb+.2, yb+.9)))
        if sd > .15:
            for yw, bul in ((ya, c.bulf), (yb, c.bulr)):
                q = math.hypot(y-yw, z-r)-Ra; d += sd*bul*(math.exp(-(q/.17)**2) if q > 0 else 1)
            d -= sd*c.waist*math.exp(-((y-(ya+yb)/2)/.75)**2)*math.exp(-((z-.50)/.13)**2)        # 문짝 아래쪽 오목한 면
        h = zt(t)-z
        if h < c.H: d -= A(t)*(1-max(h, -.03)/c.H)**2.6
        return d
    B = Belt(c.plan, off); key = lambda e: ({'f': lambda v: B._find(lambda t: B.c(t)[0]-v, 0, B.tw), 'r': lambda v: B._find(lambda t: v-B.c(t)[0], B.tw, B.T), 's': lambda v: B._find(lambda t: B.c(t)[1]-v, 0, B.T)}[e[0]](e[1]) if e[1] or e[0] == 's' else (0 if e[0] == 'f' else B.T), e[2])
    zt = Cv([key(e) for e in c.top], True); A = Cv([key(e) for e in c.roll]); T = B.T; zb = Cv([key(e) for e in c.bot]); P = B.P; Et = lambda t: P(t, zt(t))
    # 위 테두리: 앞 가운데 -> 앞유리 모서리 -> 뒤 기둥 밑 -> 뒤 가운데
    tc = B._find(lambda t: Et(t).y-c.cowl[1], 0, T); td = B._find(lambda t: Et(t).y-c.deck[1], 0, T)
    e1, e2, e3 = [refine(Et, a, b, tol, lmax)+[b] for a, b in ((0, tc), (tc, td), (td, T))]; top = e1[:-1]+e2[:-1]+e3; ex = {t: Et(t) for t in top}
    # 아래 테두리와 휠아치
    def arch(yw):
        h = math.asin(min(1, (r-zb(B.S(yw, .2)[0]))/Ra)); n = 6 if lod else 15; o = []
        for i in range(n+1): a = math.pi+h-(math.pi+2*h)*i/n; o.append(B.S(yw+Ra*math.cos(a), r+Ra*math.sin(a)))
        return o
    af, ar = arch(ya), arch(yb); low = []
    for a, b in ((0, af[0][0]), (af[-1][0], ar[0][0]), (ar[-1][0], T)): low.append([(t, zb(t)) for t in refine(lambda t: P(t, zb(t)), a, b, tol, lmax)+[b]])
    edge = low[0][:-1]+af+low[1][1:-1]+ar+low[2][1:-1]+path(P, [(T, zb(T)), (T, zt(T))], tol, lmax)[:-1]+[(t, zt(t), ex[t]) for t in reversed(top)]+path(P, [(0, zt(0)), (0, zb(0))], tol, lmax)[1:-1]
    S = Sheet(P, edge, .014); c.belt(S, B, c, zt, PT, lod)
    ts = refine(lambda t: P(t, .6), 0, T, tol*1.4, .30 if not lod else 1.3)+[T]
    if not lod:
        hs = []
        for a, b, d in ((ya-.55, ya+.80, .135), (yb-.62, yb+.72, .115)): h = np.arange(B.S(a, .8)[0], B.S(b, .8)[0], d).tolist(); ts = [t for t in ts if not h[0]-.05 < t < h[-1]+.05]; hs += h
        ts += hs; sh = [t for t in ts if ya-.75 < P(t, .7).y < yb+.95]; sh.sort(); S.cr += [[(t, c.crz(P(t, .7).y)+e) for t in sh] for e in (-.045, -.012, .012, .045)]
        # 휠아치를 따라 도는 동심원 격자: 휀더 볼륨의 반사가 톱니처럼 꺾이지 않게
        S.g += [B.S(yw+(Ra+d)*math.cos(a), r+(Ra+d)*math.sin(a)) for yw in (ya, yb) for d in (.03, .075, .135, .21) for a in np.radians(np.arange(6, 175, 13.5)) if r+(Ra+d)*math.sin(a) < c.crz(yw)-.055]
    if lod: S.grid(ts, c.zg[3:-1:4])
    else: S.g += [(t, z) for t in ts for z in c.zg if not (-.075 < z-c.crz(P(t, .7).y) < .075 and ya-.80 < P(t, .7).y < yb+1.0) and all(math.hypot(P(t, z).y-yw, z-r) > Ra+.245 or z > c.crz(yw)-.05 for yw in (ya, yb))]
    S.build(k, PT, tol, lmax, .02 if not lod else .10)
    # 보닛과 트렁크: 테두리 E 사이를 채우는 볼록한 면
    def cap(ta, tb, zc, seam, front):
        w = np.linspace(ta, tb, 260); q = [Et(float(t)) for t in w]; ys = np.array([p.y for p in q]); xs = np.array([p.x for p in q]); zs = np.array([p.z for p in q]); o = np.argsort(ys); ys, xs, zs = ys[o], xs[o], zs[o]
        def H(x, y): X = max(float(np.interp(y, ys, xs)), 1e-3); u = min(1.05, abs(x)/X); z0 = float(np.interp(y, ys, zs)); return Vector((x, y, zc(y)-(zc(y)-z0)*u**c.crown+c.ridge(abs(x), y)*(1-u**6)))
        return H
    if c.hood:
        H = cap(0, tc, c.hood, None, True); y0, x1, y1 = c.cowl[0], Et(tc).x, c.cowl[1]; cw = lambda x: y0+(y1-y0)*(x/x1)**2; rear = [(x, cw(x)) for x in [x1*i/(3 if lod else 8) for i in range((3 if lod else 8)-1, 0, -1)]]
        mid = path(H, [(0, y0), (0, Et(0).y)], tol, lmax)[:-1]; ed = [(ex[t].x, ex[t].y, ex[t]) for t in e1]+rear+mid; Sh = Sheet(H, ed); xe = lambda y: float(np.interp(y, [ex[t].y for t in e1], [ex[t].x for t in e1])); c.bonnet(Sh, H, xe, cw, x1, PT, lod)
        Sh.grid(*((np.linspace(.1, .85, 7), np.linspace(Et(0).y+.08, y1-.05, 9)) if not lod else ([.4], [ya]))).build(k, PT, tol, lmax, .03)
    if c.trunk:
        D = cap(td, T, c.trunk, None, False); y0, x1, y1 = c.deck[0], Et(td).x, c.deck[1]; dk = lambda x: y0+(y1-y0)*(x/x1)**2; mid = path(D, [(0, Et(T).y), (0, y0)], tol, lmax); fr = [(x, dk(x)) for x in [x1*i/(3 if lod else 8) for i in range(1, (3 if lod else 8))]]
        Sd = Sheet(D, [(ex[t].x, ex[t].y, ex[t]) for t in e3[:-1]]+mid+fr); c.lid(Sd, D, dk, x1, PT, lod); Sd.grid(*((np.linspace(.1, .8, 6), np.linspace(y1, Et(T).y-.05, 5)) if not lod else ([], []))).build(k, PT, tol, lmax, .03)
    # 옆 창틀 면 (y,z)
    m2 = [t for t in e2]; Ey = [ex[t].y for t in m2]; dn = np.linspace(tc, td, 200); q = [Et(float(t)) for t in dn]; qy = np.array([p.y for p in q]); qx = np.array([p.x for p in q]); qz = np.array([p.z for p in q])
    xE = lambda y: float(np.interp(y, qy, qx)); zE = lambda y: float(np.interp(y, qy, qz)); m = len(c.rail)-1; rl = [(c.cowl[1], zE(c.cowl[1]))]+list(c.rail[1:-1])+[(c.deck[1], zE(c.deck[1]))]; ry, rz = [Cv([(i/m, p[j]) for i, p in enumerate(rl)], True) for j in (0, 1)]
    ro = list(c.roof); ro[0] = (c.cowl[0], (H(0, c.cowl[0]).z if c.hood else ro[0][1])-.004); ro[-1] = (c.deck[0], D(0, c.deck[0]).z-.004) if c.trunk else ro[-1]; cy, cz = [Cv([(i/m, p[j]) for i, p in enumerate(ro)], True) for j in (0, 1)]
    rs = [(ry(i/160), rz(i/160)) for i in range(161)]; railz = lambda y: float(np.interp(y, [p[0] for p in rs], [p[1] for p in rs]))
    def G(y, z): h = z-zE(y); u = min(1.1, max(0, h/max(railz(y)-zE(y), .05))); return Vector((xE(y)-c.tum(max(h, -.02))-.014*u**8, y, z))
    rail = lambda s: G(ry(s), rz(s))
    rq = refine(rail, 0, 1, tol, lmax)+[1]; rp = {s: rail(s) for s in rq}; ed = [(ex[t].y, ex[t].z, ex[t]) for t in m2]+[(rp[s].y, rp[s].z, rp[s]) for s in reversed(rq[1:-1])]
    Sg = Sheet(G, ed); c.side(Sg, G, zE, railz, lambda s: (ry(s), rz(s)), PT, lod)
    if not lod: Sg.grid(np.linspace(c.cowl[1], c.deck[1], 16), [.98+.075*i for i in range(9)])
    Sg.build(k, PT, tol, lmax, .02)
    # 앞유리·지붕·뒷유리 (a = 가운데에서 옆, b = 앞에서 뒤로 잰 길이)
    W0 = .62; nq = 240; qs = [i/nq for i in range(nq+1)]; cp = [Vector((0, cy(s), cz(s))) for s in qs]; bl = np.concatenate([[0], np.cumsum([(b-a).length for a, b in zip(cp, cp[1:])])]); BL = float(bl[-1]); s2b = lambda s: float(np.interp(s, qs, bl)); b2s = lambda b: float(np.interp(b, bl, qs)) if 0 <= b <= BL else (b/BL)
    def U(a, b): s = b2s(b); u = a/W0; v = abs(u); e = rail(min(1, max(0, s))); w = .78*v**2.2+.22*v**12; k_ = .022*(1-v**8)*((1-ss(s, 0, .035))+(ss(s, .965, 1) if c.trunk else 0)); return Vector((u*e.x, mix(cy(s), e.y, v*v), mix(cz(s), e.z, w)-k_))
    n = 3 if lod else 7; ed = [(W0*i/n, 0) for i in range(n)]+[(W0, s2b(s), rp[s]) for s in rq]+[(W0*i/n, BL) for i in range(n-1, 0, -1)]
    ed += path(U, [(0, BL), (0, 0)], tol, lmax)[:-1]; St = Sheet(U, ed); c.cabin(St, U, s2b, W0, BL, rail, PT, lod)
    if not lod: St.grid([W0*i/6 for i in range(1, 6)]+[W0*.93], [BL*i/20 for i in range(1, 20)])
    St.build(k, PT, tol, lmax, .03)
    if not c.trunk:
        e = [ex[t] for t in e3]; x9 = max(p.x for p in e); g = [U(W0*min(1, p.x/x9), BL)+Vector((0, 0, .004)) for p in e]
        for m in (1, -1): k.mat(*PT); [k.face([Vector((p.x*m, p.y, p.z)) for p in ((e[i], e[i+1], g[i+1], g[i])[::m])], smooth=60) for i in range(len(e)-1)]
    # 바퀴집, 문턱, 바닥
    x0 = c.track-c.tw*.5-.06
    for m in (1, -1):
        fl = lambda p: Vector((p[0]*m, p[1], p[2])); 
        for a, yw in ((af, ya), (ar, yb)):
            q = [P(*p) for p in a]
            if lod: k.mat(*DARK); C = Vector((x0+.1, yw, r)); [k.face([fl(p) for p in ((q[i], q[i+1], C)[::-m])], smooth=0) for i in range(len(q)-1)]; continue
            lip = [Vector((p.x-.022, yw+(p.y-yw)*.985, r+(p.z-r)*.985)) for p in q]; ins = [Vector((x0, yw+(p.y-yw)*1.0, r+(p.z-r)*1.0)) for p in q]
            for u, v, mt in ((q, lip, c.lip or PT), (lip, ins, DARK)):
                k.mat(*mt); [k.face([fl(p) for p in ((u[i+1], u[i], v[i], v[i+1])[::m])], smooth=60) for i in range(len(q)-1)]
            k.mat(*DARK); C = Vector((x0, yw, r-.1)); [k.face([fl(p) for p in ((ins[i+1], ins[i], C)[::m])], smooth=0) for i in range(len(q)-1)]
    k.mat(*DARK); F = [P(*p[:2]) for p in low[0]]; Mi = [P(*p[:2]) for p in low[1]]; Re = [P(*p[:2]) for p in low[2]]
    for g in (F, [Vector((x0, Mi[0].y, Mi[0].z))]+Mi+[Vector((x0, Mi[-1].y, Mi[-1].z))], Re):
        zf = max(p.z for p in g)+.01; g = [Vector((p.x*.985, p.y, zf)) for p in g]; h = g+[Vector((-p.x, p.y, p.z)) for p in reversed(g)]; o = [p for i, p in enumerate(h) if (p-h[i-1]).length > 1e-4]; k.face(o[::-1], smooth=0)
    if not lod:
        z = zb(T*.5)+.03
        for yw in (ya, yb): k.face([(-x0, yw-Ra, z), (-x0, yw+Ra, z), (x0, yw+Ra, z), (x0, yw-Ra, z)], smooth=0)
    k.S = Spec(B=B, S=S, G=Sg, U=St, zt=zt, zE=zE, W0=W0, BL=BL, s2b=s2b, rail=rail, Et=Et, xE=xE); return k.S

def mirror_arm(k, at, col, w=.205, h=.135, cap=True):
    """사이드미러 한 쌍. at = 문에 붙는 점(+X 쪽)"""
    for m in (1, -1):
        with k.at(scale=(m, 1, 1)):
            with k.at(at):
                k.mat(*BLACK); k.loft([[(0, -.035, -.012), (0, .045, -.012), (0, .045, .014), (0, -.035, .014)], [(.10, -.022, .020), (.10, .040, .020), (.10, .040, .046), (.10, -.022, .046)]], smooth=0)
                R = []; cx = .085+w/2
                for y, s, u in ((-.085, .30, .010), (-.070, .66, .006), (-.040, .90, .002), (.000, 1., 0), (.052, .985, 0), (.066, .93, 0)):
                    R.append([(cx+w/2*s*math.copysign(abs(math.cos(a))**.62, math.cos(a))-.010*(1-s), y+.022*(math.cos(a)), .085+u+h/2*s*math.copysign(abs(math.sin(a))**.70, math.sin(a))) for a in [math.pi*2*i/12+.2 for i in range(12)]])
                for i in range(5):
                    for j in range(12):
                        p, q, a, b = R[i][j], R[i][(j+1) % 12], R[i+1][(j+1) % 12], R[i+1][j]; zz = (p[2]+q[2])/2; k.mat(*(col if zz > .055 else BLACK)); k.face([p, b, a, q], smooth=70)
                k.mat(*col); k.face(R[0], smooth=70); k.mat(*BLACK); k.face(R[5][::-1], smooth=0); g = R[5]; c0 = sum((Vector(p) for p in g), Vector())/12; k.mat('chrome', (.55, .62, .72)); k.face([tuple(c0+(Vector(p)-c0)*.90+Vector((0, .002, 0))) for p in g][::-1], smooth=0)
                k.mat(*IND); k.face([(cx-.02, -.0865+.0, .080), (cx+w*.42, -.040, .080), (cx+w*.42, -.040, .087), (cx-.02, -.0865, .087)], smooth=0)

def plate(k, M, param):
    """번호판 520x110. M = 판 가운데 좌표계(-y 가 바깥)"""
    with k.frame(M):
        k.mat(*BLACK); k.box((.548, .012, .134), (0, .004, 0), skip='y+'); k.mat('sign', (1, 1, 1), 0, param); k.face([(-.26, -.004, -.055), (.26, -.004, -.055), (.26, -.004, .055), (-.26, -.004, .055)], [(0, 0), (1, 0), (1, 1), (0, 1)], 0)

def handle(k, S, a, b, col, w=.19):
    for m in (1, -1):
        with k.at(scale=(m, 1, 1)):
            with k.frame(S.at(a, b)): k.mat(*SEAM); k.box((w*.62, .004, .040), (0, .001, -.002), skip='y+'); k.mat(*col); k.box((w, .016, .024), (0, -.022, 0), bevel=.007); k.box((.022, .02, .018), (-w*.42, -.008, 0), skip='y+ y-'); k.box((.022, .02, .018), (w*.42, -.008, 0), skip='y+ y-')

def wipers(k, U, W0, b0):
    k.mat(*DARK)
    for a0, a1, s in ((.44, -.10, 1), (-.02, -.52, 1)):
        n = 5; p = []
        for i in range(n+1): a = mix(a0, a1, i/n)*W0/.62; b = b0+.055+.055*math.sin(math.pi*i/n)**.8; v = U(a, b); nn = (U(a+.01, b)-U(a-.01, b)).cross(U(a, b+.01)-U(a, b-.01)).normalized(); p.append(v+nn*.016)
        k.tube(p, .009, 4, smooth=0); k.tube([U(a0*W0/.62, b0-.01)+Vector((0, 0, .015)), p[2]+Vector((0, 0, .014)), p[3]], .008, 4, smooth=0)

def fin(k, y, z, col):
    k.mat(*col); R = []
    for s, w, h in ((0, .004, .004), (.25, .022, .022), (.6, .030, .048), (.85, .024, .064), (1, .010, .066)): yy = y-.085+.17*s; R.append([(-w, yy, z-.012), (w, yy, z-.012), (w*.35, yy+.012*s, z+h), (-w*.35, yy+.012*s, z+h)])
    k.loft(R[::-1], smooth=50); k.face(R[-1][::-1], smooth=0)

# ---------------------------------------------------------------- 창틀 그림 (세 차종 공통)
def dlo(G, zE, rp, q0, q1, top, low, n=17):
    """옆 유리 테두리. 레일에서 top 만큼 안으로, 허리선에서 low 만큼 위로"""
    t = []
    for i in range(n+1):
        q = mix(q0, q1, i/n); a, b, p = rp(q-.004), rp(q+.004), rp(q); d = Vector((b[0]-a[0], b[1]-a[1])).normalized(); y, z = p[0]+d.y*top, p[1]-d.x*top
        if z > zE(y)+low+.012: t.append((y, z))
    f, r = t[0], t[-1]; lo = lambda y: zE(y)+low; k = lambda a, b: a[0]+(b[0]-a[0])*(lo(a[0])-a[1])/((b[1]-a[1])-(lo(b[0])-lo(a[0])))      # 위 선을 이어 허리선과 만나는 점
    yf, yr = k(t[0], t[1]), k(t[-1], t[-2]); yf = max(yf, f[0]-.09); yr = min(yr, r[0]+.09); m = 14; return [(mix(yf, yr, i/m), lo(mix(yf, yr, i/m))) for i in range(m+1)]+t[::-1]

def side_glass(S, G, zE, rp, c, PT, lod):
    q0, q1 = c.dloq; D = dlo(G, zE, rp, q0, q1, c.frame, .016, 8 if lod else 17); by = lambda y, z: y+c.bslant*(z-1)
    if lod: S.add(D, GLOSS); return
    S.line([p for p in [rp(mix(c.dq0, c.dq1, i/20)) for i in range(21)] for p in [(p[0], p[1]-.020)]], .006, SEAM)                          # 문틀과 지붕 사이 틈
    S.add(dlo(G, zE, rp, q0, q1, c.frame-.013, .002), c.trim); S.add(dlo(G, zE, rp, q0, q1, c.frame-.006, .010), BLACK); S.add(D, GLOSS, .007, BLACK)
    for y0, y1 in c.pillars: S.add([(by(y0, .8), .8), (by(y1, .8), .8), (by(y1, 1.7), 1.7), (by(y0, 1.7), 1.7)], ('plain', (.013, .013, .014)), 0); 
    y0, y1 = c.pillars[0]; ym = (y0+y1)/2; S.line([(by(ym, .8), .8), (by(ym, 1.7), 1.7)], .006, DARK)
    # 창틀 밖으로 나간 기둥 그림은 도장으로 되돌린다
    top = [rp(mix(0, 1, i/30)) for i in range(31)]; out = dlo(G, zE, rp, q0, q1, c.frame-.013, .002); T = out[15:]
    S.add([(p[0], p[1]) for p in T[::-1]]+[(T[0][0]+.0, T[0][1]+.4), (T[-1][0]-.0, T[-1][1]+.8)], PT)
    S.line([(p[0], p[1]-.020) for p in [rp(mix(c.dq0, c.dq1, i/20)) for i in range(21)]], .006, SEAM)
    e = rp(c.dq1); S.line([(e[0], e[1]-.020), (e[0]-.012, e[1]-c.frame+.012)], .006, SEAM)
    y = D[0][0]; S.add([(y-.02, zE(y)+.004), (y+c.sail, zE(y)+.004), (y+c.sail-.004, zE(y)+.30), (y-.02, zE(y)+.30)], BLACK, 0); T2 = dlo(G, zE, rp, q0, q1, c.frame-.013, .002)[15:]
    S.add([(p[0], p[1]) for p in T2[::-1] if p[0] < y+c.sail+.05]+[(y+c.sail+.05, 1.9), (y-.4, 1.9), (y-.4, .9)], PT)
    S.line([(p[0], p[1]-.020) for p in [rp(mix(c.dq0, c.dq0+.3, i/12)) for i in range(13)]], .006, SEAM)

def cabin_glass(S, U, s2b, W0, BL, rail, c, PT, lod):
    bw, br = s2b(c.wq), s2b(c.bq); a = W0*.905
    ws = [(-.1, -.1), (a+.012, -.1), (a, bw*.5), (a-.012, bw-.05), (a-.05, bw-.004), (0, bw+.006)]; rw = [(-.1, br-.004), (W0*c.bw0-.04, br), (W0*c.bw0, br+.05), (W0*c.bw1, BL+.1), (-.1, BL+.1)]
    if lod: S.add(ws, GLOSS); S.add(rw, GLOSS); return
    for q in (ws, rw): p = path(U, q, .002, .3, True); S.add(strip(p, .020, True)[0], BLACK); S.add(q, GLOSS, .003, BLACK)
    if c.ditch: S.line([(W0*.93, bw*.96), (W0*.915, mix(bw, br, .3)), (W0*.905, mix(bw, br, .7)), (W0*c.bw0+.018, br+.02)], .011, BLACK)
    if c.trunk: S.add([(-.1, br+.022), (.15, br+.022), (.15, br+.038), (-.1, br+.038)], ('taillight', (.25, .25, .25)))

# ---------------------------------------------------------------- 택시 (중형 세단)
def taxi_belt(S, B, c, zt, PT, lod):
    F, R, Y = B.F, B.R, B.S; a = S.add; T = B.T
    if lod:
        a([F(0, .32), F(.50, .32), F(.60, .47), F(.52, .60), F(0, .60)], BLACK); a([F(.42, .69), F(.76, .672), Y(-1.95, .75), Y(-1.95, .785), F(.62, .75), F(.42, .745)], HEAD)
        a([R(0, .86), R(.50, .86), R(.62, .80), Y(2.12, .81), Y(2.03, .93), R(.6, .95), R(0, .94)], TAIL); a([R(0, .1), Y(1.8, .1), Y(1.8, .24), R(.6, .37), R(0, .39)], BLACK); a([(Y(-1.1, .2)[0], .1), (Y(.95, .2)[0], .1), (Y(.95, .2)[0], .22), (Y(-1.1, .2)[0], .22)], BLACK); return
    # 앞
    a([(-.1, .1), (Y(-1.86, .2)[0], .1), (Y(-1.86, .2)[0], .205), F(.82, .235), F(.60, .262), (-.1, .262)], BLACK)
    a([(-.1, .322), F(.47, .322), F(.575, .392), F(.598, .50), F(.548, .588), (-.1, .604)], BLACK, .030); xg = Cv([(.32, .46), (.39, .568), (.50, .592), (.60, .535)])
    for z in (.362, .405, .448, .491, .534, .572): a([(-.1, z-.0065), (F(xg(z)-.012, z)[0], z-.0065), (F(xg(z)-.012, z)[0], z+.0065), (-.1, z+.0065)], ('plain', (.05, .05, .052)), .010)
    S.line([(-.1, .604), F(.548, .588), F(.598, .50), F(.575, .392), F(.47, .322), (-.1, .322)], .012, SATIN)
    a([F(.665, .338), F(.790, .318), Y(-2.13, .345), Y(-2.15, .392), F(.795, .398), F(.690, .388)], BLACK, .018)
    hl = [F(.415, .694), F(.58, .668), F(.74, .664), Y(-2.13, .688), Y(-1.955, .752), Y(-1.915, .786), Y(-2.08, .781), F(.79, .764), F(.62, .752), F(.415, .745)]; a(rnd(hl, .02, 2), GLOSS, .006, BLACK)
    for x in (.47, .545, .62, .695): a([F(x, .688), F(x+.052, .686), F(x+.055, .722), F(x+.002, .722)], HEAD, .014)
    S.line([(-.1, .735), F(.42, .736), F(.62, .741), F(.79, .752), Y(-2.09, .769), Y(-1.96, .775)], .011, HEAD); S.line([(-.1, .7525), F(.30, .7525), F(.44, .753), F(.60, .7575), F(.606, .772), F(.605, .83)], .006, SEAM)
    S.line([Y(-1.935, .765), Y(-1.905, .70), Y(-1.855, .62), Y(-1.78, .585)], .006, SEAM)
    # 옆
    a([(Y(-1.2, .2)[0], .1), (Y(1.02, .2)[0], .1), (Y(1.02, .2)[0], .218), (Y(-1.2, .2)[0], .218)], BLACK)
    d1 = smoothpath([(-.815, .97), (-.842, .82), (-.848, .62), (-.825, .43), (-.785, .29), (-.755, .262)], 2); dr = smoothpath([(1.27, 1.02), (1.225, .86), (1.125, .745), (1.02, .635), (.945, .50), (.905, .36), (.872, .262)], 2)
    S.line([Y(*p) for p in d1+[(.2, .258)]+dr[::-1]], .0065, SEAM); S.line([Y(.278, 1.0), Y(.282, .6), Y(.292, .258)], .0065, SEAM)
    fd = rnd([Y(1.60, .775), Y(1.745, .785), Y(1.74, .915), Y(1.60, .905)], .03); o, i = strip(fd, .005, True); a(o, SEAM, one=True); a(i, PT, one=True)
    # 뒤
    a([(T+.1, .1), (Y(1.76, .2)[0], .1), (Y(1.76, .2)[0], .235), R(.84, .262), R(.66, .345), R(.56, .392), (T+.1, .392)], BLACK); S.line([R(.50, .33), (T+.1, .33)], .010, SATIN)
    a([R(.60, .452), R(.745, .458), R(.745, .476), R(.60, .470)], REFL, .004)
    a([(T+.1, .692), R(.335, .692), R(.365, .722), R(.352, .838), (T+.1, .838)], PT, .024); a([(T+.1, .822), R(.33, .822), R(.33, .838), (T+.1, .838)], BLACK, .010)
    tl = [(T+.1, .866), R(.505, .866), R(.585, .800), R(.775, .800), Y(2.17, .812), Y(2.055, .852), Y(1.985, .918), Y(2.06, .944), R(.77, .955), R(.55, .949), (T+.1, .941)]; a(tl, TAILD, .005, BLACK)
    S.line([(T+.1, .920), R(.56, .926), R(.78, .930), Y(2.09, .922), Y(2.03, .912)], .013, TAIL); S.line([R(.605, .828), R(.77, .828), Y(2.16, .836), Y(2.085, .862)], .014, TAIL); S.line([R(.605, .828), R(.565, .866), R(.525, .892), (T+.1, .894)], .008, ('taillight', (.7, .7, .7)))
    a([R(.62, .852), R(.70, .852), R(.70, .896), R(.62, .896)], ('indicator', (.40, .32, .30)), .010); a([R(.715, .852), R(.765, .853), R(.765, .896), R(.715, .896)], REV, .010)
    S.line([R(.612, 1.1), R(.606, .95), R(.600, .80), R(.580, .69), R(.55, .668), (T+.1, .668)], .0065, SEAM); S.line([R(.580, .69), R(.70, .712), R(.79, .765), Y(2.21, .806)], .006, SEAM); S.line([Y(2.10, .835), Y(1.98, .745), Y(1.83, .675), Y(1.55, .635)], .006, SEAM)

def taxi_bonnet(S, H, xe, cw, x1, PT, lod):
    n = 8; S.add([(-.1, cw(0)-.075)]+[(x1*.93*i/n, cw(x1*.93*i/n)-.075+.03*(i/n)**3) for i in range(1, n+1)]+[(x1*.93, cw(x1)+.2), (-.1, cw(x1)+.2)], BLACK)
    if lod: return
    S.line([(.605, -2.40), (.655, -2.16), (.715, -1.90), (.742, -1.55), (.748, -1.25), (.735, -1.06)], .0065, SEAM); S.line([(-.1, cw(0)-.078)]+[(x, cw(x)-.078) for x in (.2, .4, .6)]+[(.735, -1.075)], .006, SEAM)

def taxi_lid(S, D, dk, x1, PT, lod):
    if lod: return
    S.line([(.60, 2.42), (.612, 2.20), (.622, 2.02), (.618, 1.80)], .0065, SEAM); S.line([(-.1, dk(0)+.026)]+[(x, dk(x)+.026) for x in (.2, .4)]+[(.6, dk(.6)+.022)], .010, SEAM)

def TAXI(): return Spec(L=4.91, W=1.86, ya=-1.505, yb=1.335, r=.334, tw=.215, track=.805, arch=.382, col=srgb('#D9822B'), lip=None,
    plan=[(0, -2.455), (.34, -2.438), (.60, -2.375), (.775, -2.235), (.868, -1.98), (.908, -1.55), (.921, -.9), (.928, -.1), (.930, .7), (.922, 1.35), (.893, 1.85), (.825, 2.195), (.68, 2.375), (.37, 2.440), (0, 2.455)],
    df=Cv([(.16, -.15), (.20, -.075), (.26, -.028), (.33, -.006), (.44, 0), (.56, 0), (.64, -.010), (.70, -.030), (.745, -.055), (.79, -.10)]),
    ds=Cv([(.16, -.095), (.205, -.060), (.27, -.044), (.38, -.036), (.50, -.026), (.60, -.010), (.655, 0), (.70, -.001), (.78, -.014), (.88, -.036), (.97, -.062), (1.10, -.11)]),
    dr=Cv([(.20, -.20), (.26, -.09), (.33, -.032), (.42, -.006), (.52, 0), (.62, -.002), (.675, -.022), (.74, -.050), (.84, -.064), (.95, -.058), (1.02, -.038), (1.08, -.020)]),
    rise=.022, bulf=.012, bulr=.020, waist=.012, H=.15,
    top=[('f', 0, .772), ('f', .30, .773), ('f', .60, .784), ('f', .775, .806), ('s', -1.9, .853), ('s', -1.4, .905), ('s', -1.0, .936), ('s', -.4, .950), ('s', .4, .963), ('s', 1.1, .988), ('s', 1.7, 1.026), ('s', 2.1, 1.050), ('r', .66, 1.062), ('r', .30, 1.070), ('r', 0, 1.072)],
    roll=[('f', 0, .035), ('f', .5, .045), ('f', .775, .075), ('s', -1.8, .085), ('s', -1.25, .075), ('s', -.85, .036), ('s', .3, .030), ('s', 1.1, .040), ('s', 1.65, .100), ('s', 2.05, .080), ('r', .66, .030), ('r', 0, .012)],
    bot=[('f', 0, .20), ('f', .6, .20), ('s', -1.9, .185), ('s', -1.1, .165), ('s', .9, .165), ('s', 1.8, .20), ('r', .7, .235), ('r', 0, .245)],
    zg=[.23, .30, .38, .46, .54, .61, .655, .70, .75, .80, .85, .90, .95, 1.0, 1.035], cowl=(-1.17, -.985), deck=(1.86, 1.80), crown=2.5, ridge=lambda x, y: .007*math.exp(-((x-.47+.07*(y+2.3))/.055)**2)*ss(y, -2.36, -2.0)*(1-ss(y, -1.35, -1.1)),
    hood=Cv([(-2.40, .765), (-2.30, .806), (-2.15, .846), (-1.90, .888), (-1.60, .924), (-1.17, .962)], True), trunk=Cv([(1.80, 1.082), (2.0, 1.086), (2.2, 1.083), (2.38, 1.073)], True),
    tum=lambda h: .36*h+.42*h*h, rail=[(-.985, .93), (-.75, 1.072), (-.50, 1.205), (-.24, 1.305), (-.05, 1.347), (.17, 1.368), (.42, 1.370), (.70, 1.352), (.98, 1.306), (1.26, 1.232), (1.53, 1.135), (1.80, 1.03)],
    roof=[(-1.17, .96), (-.88, 1.115), (-.59, 1.256), (-.31, 1.372), (-.10, 1.421), (.15, 1.443), (.42, 1.446), (.72, 1.430), (1.01, 1.387), (1.30, 1.308), (1.59, 1.200), (1.86, 1.084)],
    dloq=(.03, .985), frame=.050, trim=BLACK, pillars=[(.235, .325), (1.195, 1.222)], bslant=.10, sail=.10, dq0=.02, dq1=.80, cra=.011, crz=lambda y: .712+.030*y,  wq=.285, bq=.70, bw0=.80, bw1=.885, ditch=True,
    belt=taxi_belt, bonnet=taxi_bonnet, lid=taxi_lid, side=lambda S, G, zE, rz, rp, PT, lod: side_glass(S, G, zE, rp, TAXI_, PT, lod), cabin=lambda S, U, s2b, W0, BL, rail, PT, lod: cabin_glass(S, U, s2b, W0, BL, rail, TAXI_, PT, lod))
TAXI_ = TAXI()

def fit(k, c, lod=False):
    """차 한 대 분량의 공통 부속"""
    q = k.S; m = c.mir; mirror_arm(k, (q.xE(m[0])-.012, m[0], q.zE(m[0])+m[1]), ('paint', c.col))
    for y, z in c.handles: handle(k, q.S, *q.B.S(y, z), ('paint', c.col) if c.trim is BLACK else SATIN)
    wipers(k, q.U.P, q.W0, 0)

def cnt(k, q='body'): return sum(max(1, n-2) for n in k.parts[q].fs)
def finish(k, c, size):
    k.meta = {'wheels': [[round(s*c.track, 3), y, c.r] for y in (c.ya, c.yb) for s in (1, -1)], 'r': c.r, 'size': size}

def taxi():
    k = Car('taxi'); c = TAXI_; c.mir = (-.70, .012); c.handles = [(.085, .800), (1.02, .822)]; k.part('body'); auto(k, c); q = k.S; fit(k, c); k.drop('main')
    plate(k, q.S.at(q.B.T, .762, -.010), 7); plate(k, q.S.at(0, .470, .012), 7)
    b = q.s2b(.355); z = q.U.P(0, b); fin(k, 1.02, q.U.P(0, q.s2b(.655)).z+.006, ('paint', c.col))
    # 지붕등
    with k.at((0, z.y, z.z)):
        k.mat(*BLACK); k.box((.52, .11, .03), (0, 0, .012)); y0, y1, h0, h1 = .082, .052, .022, .178
        prof = lambda w, d, zz: [(-w, -d, zz), (w, -d, zz), (w, d, zz), (-w, d, zz)]; sh = ('plain', srgb('#F0B428'), .55)
        k.mat(*sh); A, C = prof(.262, y0, h0), prof(.232, y1, h1); [k.face([A[i], A[(i+1) % 4], C[(i+1) % 4], C[i]], smooth=0) for i in range(4)]; D = prof(.215, y1-.018, h1+.012); [k.face([C[i], C[(i+1) % 4], D[(i+1) % 4], D[i]], smooth=0) for i in range(4)]; k.face(D, smooth=0)
        for s in (1, -1):
            with k.at(rot=(0, 0, 0 if s > 0 else 180)): k.mat('sign', (1, 1, 1), 1, 4); f = lambda x, v: (x, -mix(y0, y1, v)-.002, mix(h0, h1, v)); k.face([f(-.205, .02), f(.205, .02), f(.205, .98), f(-.205, .98)], [(0, 0), (1, 0), (1, 1), (0, 1)], 0)
    # 앞유리 안 '빈차' 표시등 (조수석 쪽)
    U = q.U.P; P = [U(-.40, .16), U(-.24, .16), U(-.24, .205), U(-.40, .205)]; n = (P[1]-P[0]).cross(P[3]-P[0]).normalized()*.004; k.mat('plain', srgb('#ff2a12'), 1); k.face([p+n for p in P], smooth=0)
    k.part('wheel'); wheel(k, c.r, c.tw, .234, 5, True)
    k.part('lod'); auto(k, c, True); [wheel_lod(k, c.r, c.tw, .234, (s*c.track, y, c.r)) for y in (c.ya, c.yb) for s in (1, -1)]; z = k.S.U.P(0, b); k.mat('plain', srgb('#F0B428'), .8); k.box((.5, .13, .17), (0, z.y, z.z+.09), skip='z-')
    for m in (1, -1):
        with k.at((0, z.y, z.z), (0, 0, 0 if m > 0 else 180)): k.mat('sign', (1, 1, 1), 1, 4); k.face([(-.215, -.068, .025), (.215, -.068, .025), (.215, -.068, .165), (-.215, -.068, .165)], [(0, 0), (1, 0), (1, 1), (0, 1)], 0)
    finish(k, c, [1.86, 4.91, 1.62]); return k

# ---------------------------------------------------------------- 준대형 세단
def doors(S, Y, d1, dr, b, z0, w=.0065):
    d1 = smoothpath(d1, 2); dr = smoothpath(dr, 2); S.line([Y(*p) for p in d1+[(b, z0-.003)]+dr[::-1]], w, SEAM); S.line([Y(b-.012, 1.2), Y(b-.008, .7), Y(b, z0-.003)], w, SEAM)
def fuel(S, Y, y, z, PT, w=.145, h=.13): o, i = strip(rnd([Y(y, z), Y(y+w, z+.006), Y(y+w-.005, z+h+.006), Y(y, z+h)], .03), .005, True); S.add(o, SEAM, one=True); S.add(i, PT, one=True)

def sedan_belt(S, B, c, zt, PT, lod):
    F, R, Y = B.F, B.R, B.S; a = S.add; T = B.T; g = [(-.1, .285), F(.33, .285), F(.40, .36), F(.435, .60), F(.415, .716), (-.1, .724)]
    lo = [F(.545, .548), F(.735, .545), Y(-2.245, .56), Y(-2.215, .625), F(.77, .640), F(.575, .640)]; tl = [(T+.1, .872), R(.56, .872), R(.80, .876), Y(2.16, .886), Y(2.05, .905), Y(2.07, .932), R(.80, .940), R(.56, .934), (T+.1, .930)]
    if lod:
        a(g, BLACK); a(lo, HEAD); a([(-.1, .748), F(.8, .765), Y(-2.12, .785), Y(-2.12, .765), F(.8, .745), (-.1, .728)], HEAD); a(tl, TAIL); a([(T+.1, .1), Y(1.8, .1), Y(1.8, .22), R(.6, .33), (T+.1, .34)], BLACK); a([(Y(-1.1, .2)[0], .1), (Y(.9, .2)[0], .1), (Y(.9, .2)[0], .20), (Y(-1.1, .2)[0], .20)], BLACK); return
    a([(-.1, .1), (Y(-1.93, .2)[0], .1), (Y(-1.93, .2)[0], .20), F(.82, .225), F(.60, .245), (-.1, .245)], BLACK)
    a(g, BLACK, .034); S.line(g, .016, SATIN); xg = Cv([(.285, .325), (.36, .392), (.60, .425), (.72, .405)])
    for i in range(7):                                                                   # 격자 그릴
        z = .335+i*.054; a([(-.1, z-.005), (F(xg(z)-.012, z)[0], z-.005), (F(xg(z)-.012, z)[0], z+.005), (-.1, z+.005)], ('plain', (.10, .10, .105)), .034)
    for x in (.0, .072, .144, .216, .288, .355): a([F(x-.004, .30) if x else (-.004, .30), F(x+.004, .30), F(x+.004+x*.10, .708), F(x-.004+x*.10, .708) if x else (-.004, .708)], ('plain', (.10, .10, .105)), .034)
    a(rnd(lo, .018, 2), GLOSS, .010, BLACK); [a([F(x, .560), F(x+.058, .559), F(x+.058, .627), F(x, .627)], HEAD, .018) for x in (.585, .655, .722)]
    a([F(.470, .300), F(.80, .285), Y(-2.17, .315), Y(-2.19, .355), F(.79, .352), F(.50, .372)], BLACK, .020); S.line([F(.485, .335), F(.80, .318), Y(-2.17, .338)], .010, SATIN, .004)
    S.line([(-.1, .741), F(.40, .744), F(.70, .752), F(.82, .760), Y(-2.12, .776)], .013, HEAD, .003); S.line([(-.1, .757), F(.40, .760), F(.62, .768), F(.625, .84)], .006, SEAM); S.line([Y(-2.10, .776), Y(-2.02, .70), Y(-1.95, .60), Y(-1.91, .52)], .006, SEAM)
    a([(Y(-1.3, .2)[0], .1), (Y(1.0, .2)[0], .1), (Y(1.0, .2)[0], .196), (Y(-1.3, .2)[0], .196)], BLACK); S.line([Y(-1.18, .235), Y(.90, .235)], .012, SATIN)
    doors(S, Y, [(-.865, 1.0), (-.892, .84), (-.898, .64), (-.875, .44), (-.835, .30), (-.80, .272)], [(1.225, 1.05), (1.185, .88), (1.09, .765), (.985, .655), (.905, .52), (.86, .38), (.828, .272)], .235, .272); fuel(S, Y, 1.60, .800, PT)
    # 뒤: 가늘게 이어진 후미등, 범퍼의 번호판
    a(tl, TAILD, .006, BLACK); S.line([(T+.1, .902), R(.56, .904), R(.80, .908), Y(2.14, .909)], .016, TAIL, .002); [S.line([R(x, .882), R(x, .926)], .008, ('taillight', (.8, .8, .8)), .001) for x in (.60, .645, .69, .735, .78)]
    a([(T+.1, .1), (Y(1.78, .2)[0], .1), (Y(1.78, .2)[0], .215), R(.86, .245), R(.70, .318), R(.60, .338), (T+.1, .338)], BLACK); S.line([(T+.1, .352), R(.60, .352), R(.71, .332), R(.86, .258), Y(1.80, .228)], .012, SATIN); [a(rnd([R(x, .262), R(x+.13, .266), R(x+.12, .312), R(x+.01, .312)], .012, 2), ('chrome', (.55, .55, .56)), -.004) for x in (.50,)]
    a([(T+.1, .478), R(.315, .478), R(.345, .508), R(.335, .625), (T+.1, .625)], PT, .022); a([R(.60, .425), R(.80, .435), R(.80, .452), R(.60, .442)], REFL, .004); a([R(.60, .458), R(.68, .461), R(.68, .478), R(.60, .475)], REV, .004)
    S.line([R(.625, 1.15), R(.622, .95), R(.612, .80), R(.585, .705), R(.55, .682), (T+.1, .682)], .0065, SEAM); S.line([R(.585, .705), R(.72, .728), R(.83, .80), Y(2.20, .880)], .006, SEAM); S.line([Y(2.10, .892), Y(2.02, .79), Y(1.86, .70), Y(1.575, .665)], .006, SEAM)

def sedan_bonnet(S, H, xe, cw, x1, PT, lod):
    n = 8; S.add([(-.1, cw(0)-.075)]+[(x1*.93*i/n, cw(x1*.93*i/n)-.075+.03*(i/n)**3) for i in range(1, n+1)]+[(x1*.93, cw(x1)+.2), (-.1, cw(x1)+.2)], BLACK)
    if not lod: S.line([(.625, -2.48), (.672, -2.22), (.728, -1.96), (.752, -1.62), (.755, -1.35), (.742, -1.15)], .0065, SEAM); S.line([(-.1, cw(0)-.078)]+[(x, cw(x)-.078) for x in (.2, .4, .6)]+[(.742, -1.165)], .006, SEAM)
def sedan_lid(S, D, dk, x1, PT, lod):
    if not lod: S.line([(.625, 2.50), (.635, 2.25), (.640, 2.0), (.630, 1.70)], .0065, SEAM); S.line([(-.1, dk(0)+.026)]+[(x, dk(x)+.026) for x in (.2, .4)]+[(.62, dk(.6)+.022)], .010, SEAM)

SEDAN_ = Spec(tol=.0045, L=5.035, W=1.88, ya=-1.585, yb=1.310, r=.348, tw=.245, track=.810, arch=.398, col=(1, 1, 1), lip=None,
    plan=[(0, -2.518), (.36, -2.505), (.64, -2.452), (.82, -2.325), (.892, -2.06), (.922, -1.6), (.932, -.95), (.938, -.1), (.940, .7), (.934, 1.35), (.910, 1.86), (.850, 2.25), (.70, 2.440), (.38, 2.504), (0, 2.518)],
    df=Cv([(.16, -.13), (.20, -.060), (.26, -.022), (.33, -.004), (.44, 0), (.58, 0), (.68, -.008), (.74, -.024), (.77, -.045), (.81, -.09)]),
    ds=Cv([(.16, -.095), (.205, -.060), (.27, -.044), (.38, -.036), (.50, -.026), (.60, -.010), (.655, 0), (.70, -.001), (.78, -.012), (.88, -.032), (.97, -.058), (1.10, -.10)]),
    dr=Cv([(.18, -.18), (.24, -.08), (.31, -.030), (.42, -.006), (.52, 0), (.64, -.002), (.69, -.018), (.76, -.040), (.86, -.052), (.95, -.050), (1.04, -.030), (1.10, -.012)]),
    rise=.018, bulf=.011, bulr=.018, waist=.014, H=.15, cra=.012, crz=lambda y: .735+.022*y,
    top=[('f', 0, .790), ('f', .30, .791), ('f', .62, .800), ('f', .82, .822), ('s', -2.0, .870), ('s', -1.5, .922), ('s', -1.05, .950), ('s', -.4, .966), ('s', .4, .982), ('s', 1.1, 1.004), ('s', 1.7, 1.040), ('s', 2.15, 1.066), ('r', .68, 1.080), ('r', .30, 1.088), ('r', 0, 1.090)],
    roll=[('f', 0, .030), ('f', .5, .038), ('f', .80, .070), ('s', -1.9, .085), ('s', -1.35, .075), ('s', -.9, .036), ('s', .3, .030), ('s', 1.1, .042), ('s', 1.60, .095), ('s', 2.1, .075), ('r', .68, .026), ('r', 0, .010)],
    bot=[('f', 0, .19), ('f', .6, .19), ('s', -2.0, .175), ('s', -1.2, .155), ('s', .9, .155), ('s', 1.8, .19), ('r', .7, .215), ('r', 0, .22)],
    zg=[.22, .29, .37, .45, .53, .60, .65, .70, .75, .80, .85, .90, .95, 1.0, 1.05], cowl=(-1.27, -1.07), deck=(1.76, 1.66), crown=2.6, ridge=lambda x, y: .009*math.exp(-((x-.50+.08*(y+2.4))/.05)**2)*ss(y, -2.42, -2.05)*(1-ss(y, -1.45, -1.2)),
    hood=Cv([(-2.48, .782), (-2.38, .824), (-2.22, .866), (-1.95, .910), (-1.65, .946), (-1.27, .982)], True), trunk=Cv([(1.66, 1.092), (1.9, 1.102), (2.2, 1.104), (2.46, 1.094)], True),
    tum=lambda h: .36*h+.40*h*h, rail=[(-1.07, .93), (-.83, 1.090), (-.57, 1.225), (-.30, 1.325), (-.10, 1.368), (.13, 1.388), (.38, 1.390), (.66, 1.374), (.93, 1.330), (1.19, 1.255), (1.43, 1.155), (1.66, 1.04)],
    roof=[(-1.27, .96), (-.96, 1.135), (-.66, 1.278), (-.37, 1.392), (-.15, 1.440), (.11, 1.461), (.38, 1.463), (.68, 1.447), (.97, 1.403), (1.24, 1.325), (1.50, 1.218), (1.76, 1.10)],
    dloq=(.03, .975), frame=.048, trim=SATIN, pillars=[(.185, .275), (1.125, 1.150)], bslant=.10, sail=.10, dq0=.02, dq1=.805, wq=.285, bq=.71, bw0=.80, bw1=.885, ditch=False, mir=(-.785, .012), handles=[(.045, .832), (.985, .852)],
    belt=sedan_belt, bonnet=sedan_bonnet, lid=sedan_lid, side=lambda S, G, zE, rz, rp, PT, lod: side_glass(S, G, zE, rp, SEDAN_, PT, lod), cabin=lambda S, U, s2b, W0, BL, rail, PT, lod: cabin_glass(S, U, s2b, W0, BL, rail, SEDAN_, PT, lod))

def sedan():
    k = Car('sedan'); c = SEDAN_; k.part('body'); auto(k, c); q = k.S; fit(k, c); k.drop('main'); PT = ('paint', c.col)
    plate(k, q.S.at(q.B.T, .552, -.010), 8); plate(k, q.S.at(0, .395, .010), 8); fin(k, .98, q.U.P(0, q.s2b(.665)).z+.006, PT)
    U = q.U.P                                                                                # 검은 파노라마 지붕
    k.part('wheel'); wheel(k, c.r, c.tw, .254, 7, True); k.part('lod'); auto(k, c, True); [wheel_lod(k, c.r, c.tw, .254, (s*c.track, y, c.r)) for y in (c.ya, c.yb) for s in (1, -1)]
    finish(k, c, [1.88, 5.035, 1.46]); return k

# ---------------------------------------------------------------- 중형 SUV
def suv_belt(S, B, c, zt, PT, lod):
    F, R, Y = B.F, B.R, B.S; a = S.add; T = B.T; r = c.r
    gr = [(-.1, .565), F(.52, .565), F(.60, .64), F(.585, .845), (-.1, .845)]; hl = [F(.63, .60), F(.77, .60), Y(-2.17, .625), Y(-2.16, .735), F(.78, .745), F(.645, .745)]
    tl = [(T+.1, .918), R(.55, .918), R(.62, .800), R(.80, .800), Y(2.13, .812), Y(2.03, .90), Y(2.02, 1.0), Y(2.10, 1.020), R(.62, 1.018), R(.56, .975), (T+.1, .975)]
    clad = lambda y, R_: [Y(y+R_*math.cos(math.radians(i)), r+R_*math.sin(math.radians(i))) for i in range(200, -21, -20 if not lod else -55)]
    a([(-.1, .1), (Y(-1.8, .25)[0], .1), (Y(-1.8, .25)[0], .37), F(.82, .40), F(.70, .44), F(.55, .43), (-.1, .43)], BLACK); a([(Y(-1.3, .3)[0], .1), (Y(1.2, .3)[0], .1), (Y(1.2, .3)[0], .345), (Y(-1.3, .3)[0], .345)], BLACK); a([(T+.1, .1), (Y(1.6, .3)[0], .1), (Y(1.6, .3)[0], .40), R(.84, .44), R(.72, .50), (T+.1, .50)], BLACK)
    for y in (c.ya, c.yb): a(clad(y, c.arch+(.055 if not lod else .06)), BLACK)
    if lod: a(gr, BLACK); a(hl, HEAD); a(tl, TAIL); return
    a(gr, BLACK, .034); xg = Cv([(.565, .51), (.64, .592), (.845, .575)])
    for i in range(5): z = .60+i*.052; a([(-.1, z-.012), (F(xg(z)-.014, z)[0], z-.012), (F(xg(z)-.014, z)[0], z+.012), (-.1, z+.012)], ('plain', (.07, .07, .074)), .010)
    S.line([(-.1, .874), F(.60, .874), F(.80, .882), Y(-2.17, .892), Y(-2.05, .898)], .034, GLOSS, .004); S.line([(-.1, .874), F(.60, .874), F(.80, .882), Y(-2.17, .892), Y(-2.07, .897)], .016, HEAD, .004)
    a(rnd(hl, .02, 2), GLOSS, .010, BLACK); [a([F(x, z), F(x+.062, z), F(x+.062, z+.052), F(x, z+.052)], HEAD, .018) for x in (.665, .738) for z in (.614, .678)]
    a([(-.1, .30), F(.46, .30), F(.52, .372), F(.50, .40), (-.1, .40)], DARK, .022); a([(-.1, .235), F(.42, .235), F(.50, .30), (-.1, .30)], ('plain', (.36, .37, .38)), -.004); S.line([(-.1, .930), F(.30, .930), F(.62, .938), F(.63, 1.05)], .006, SEAM); S.line([Y(-2.06, .885), Y(-1.98, .80), Y(-1.92, .70), Y(-1.90, .64)], .006, SEAM)
    doors(S, Y, [(-.835, 1.12), (-.862, .95), (-.868, .72), (-.85, .52), (-.825, .40), (-.80, .352)], [(1.215, 1.15), (1.185, 1.0), (1.115, .885), (1.02, .79), (.945, .68), (.888, .54), (.855, .352)], .265, .352); fuel(S, Y, 1.62, .885, PT)
    S.line([Y(-1.02, .322), Y(.80, .322)], .012, ('plain', (.30, .31, .32)))
    # 뒤
    a(tl, TAILD, .007, BLACK); S.line([(T+.1, .947), R(.56, .948), R(.635, .990), R(.80, .992), Y(2.09, .990)], .017, TAIL, .003); S.line([R(.645, .985), R(.665, .828), R(.80, .826), Y(2.10, .840)], .017, TAIL, .003); a([R(.70, .860), R(.78, .860), R(.78, .905), R(.69, .905)], ('indicator', (.40, .32, .30)), .012); a([R(.69, .915), R(.78, .915), R(.78, .960), R(.685, .960)], REV, .012)
    a([(T+.1, .655), R(.33, .655), R(.36, .685), R(.345, .800), (T+.1, .800)], PT, .024); S.line([(T+.1, .812), R(.36, .812)], .014, SATIN, -.003)
    S.line([R(.635, 1.2), R(.63, .80), R(.61, .62), R(.58, .598), (T+.1, .598)], .0065, SEAM); S.line([R(.61, .62), R(.75, .66), R(.82, .80)], .006, SEAM); S.line([Y(2.09, .83), Y(1.98, .75), Y(1.82, .70), Y(1.63, .685)], .006, SEAM)
    a([(T+.1, .245), R(.42, .245), R(.50, .30), R(.48, .345), (T+.1, .345)], ('plain', (.36, .37, .38)), -.004); a([R(.62, .515), R(.80, .522), R(.80, .545), R(.62, .538)], REFL, .004)

def suv_bonnet(S, H, xe, cw, x1, PT, lod):
    n = 8; S.add([(-.1, cw(0)-.07)]+[(x1*.93*i/n, cw(x1*.93*i/n)-.07+.03*(i/n)**3) for i in range(1, n+1)]+[(x1*.93, cw(x1)+.2), (-.1, cw(x1)+.2)], BLACK)
    if not lod: S.line([(.63, -2.40), (.690, -2.15), (.742, -1.90), (.765, -1.60), (.768, -1.30), (.755, -1.11)], .0065, SEAM); S.line([(-.1, cw(0)-.073)]+[(x, cw(x)-.073) for x in (.2, .4, .6)]+[(.752, -1.125)], .006, SEAM)

SUV_ = Spec(ltol=.045, L=4.815, W=1.90, ya=-1.5075, yb=1.3075, r=.366, tw=.245, track=.815, arch=.418, col=(1, 1, 1), lip=BLACK,
    plan=[(0, -2.408), (.38, -2.398), (.66, -2.352), (.835, -2.235), (.905, -1.98), (.932, -1.55), (.942, -.9), (.948, -.1), (.950, .7), (.946, 1.3), (.925, 1.80), (.868, 2.18), (.72, 2.345), (.40, 2.398), (0, 2.408)],
    df=Cv([(.20, -.13), (.25, -.060), (.32, -.022), (.42, -.004), (.55, 0), (.78, -.002), (.87, -.014), (.93, -.036), (.97, -.062), (1.01, -.10)]),
    ds=Cv([(.20, -.070), (.25, -.040), (.33, -.026), (.45, -.022), (.58, -.014), (.70, -.002), (.76, 0), (.82, -.002), (.92, -.014), (1.02, -.034), (1.12, -.060), (1.25, -.10)]),
    dr=Cv([(.23, -.16), (.29, -.07), (.36, -.022), (.46, -.002), (.56, 0), (.615, -.012), (.68, -.036), (.80, -.046), (.95, -.052), (1.04, -.062), (1.12, -.080)]),
    rise=.018, bulf=.014, bulr=.018, waist=.012, H=.15, cra=.013, crz=lambda y: .850+.022*y,
    top=[('f', 0, .965), ('f', .35, .967), ('f', .66, .978), ('f', .83, .996), ('s', -1.9, 1.030), ('s', -1.45, 1.066), ('s', -1.0, 1.088), ('s', -.4, 1.098), ('s', .4, 1.108), ('s', 1.1, 1.120), ('s', 1.7, 1.130), ('s', 2.1, 1.128), ('r', .70, 1.118), ('r', .35, 1.110), ('r', 0, 1.108)],
    roll=[('f', 0, .030), ('f', .5, .036), ('f', .80, .060), ('s', -1.8, .075), ('s', -1.30, .070), ('s', -.85, .036), ('s', .3, .030), ('s', 1.1, .036), ('s', 1.7, .050), ('s', 2.1, .045), ('r', .70, .020), ('r', 0, .010)],
    bot=[('f', 0, .235), ('f', .6, .235), ('s', -1.95, .23), ('s', -1.1, .215), ('s', .9, .215), ('s', 1.8, .235), ('r', .7, .245), ('r', 0, .245)],
    zg=[.29, .36, .44, .52, .60, .67, .73, .78, .83, .88, .93, .98, 1.03, 1.08], cowl=(-1.23, -1.02), deck=(2.335, 2.14), crown=2.8, ridge=lambda x, y: .010*math.exp(-((x-.56+.08*(y+2.3))/.05)**2)*ss(y, -2.32, -1.98)*(1-ss(y, -1.42, -1.15)),
    hood=Cv([(-2.37, .960), (-2.28, 1.000), (-2.12, 1.038), (-1.88, 1.074), (-1.58, 1.104), (-1.23, 1.130)], True), trunk=None,
    tum=lambda h: .30*h+.34*h*h, rail=[(-1.02, 1.09), (-.80, 1.245), (-.56, 1.388), (-.31, 1.498), (-.08, 1.556), (.24, 1.586), (.62, 1.594), (1.00, 1.588), (1.36, 1.568), (1.68, 1.535), (1.90, 1.470), (2.03, 1.325), (2.14, 1.13)],
    roof=[(-1.23, 1.12), (-.94, 1.300), (-.65, 1.455), (-.37, 1.580), (-.12, 1.640), (.22, 1.672), (.62, 1.682), (1.02, 1.678), (1.42, 1.660), (1.78, 1.630), (2.05, 1.575), (2.21, 1.365), (2.335, 1.115)],
    dloq=(.03, .945), frame=.052, trim=SATIN, pillars=[(.215, .305), (1.150, 1.215), (1.80, 1.9)], bslant=.10, sail=.10, dq0=.02, dq1=.69, wq=.285, bq=.845, bw0=.80, bw1=.86, ditch=False, mir=(-.745, .012), handles=[(.075, .955), (1.00, .968)],
    belt=suv_belt, bonnet=suv_bonnet, lid=None, side=lambda S, G, zE, rz, rp, PT, lod: side_glass(S, G, zE, rp, SUV_, PT, lod), cabin=lambda S, U, s2b, W0, BL, rail, PT, lod: cabin_glass(S, U, s2b, W0, BL, rail, SUV_, PT, lod))

def suv():
    k = Car('suv'); c = SUV_; k.part('body'); auto(k, c); q = k.S; fit(k, c); k.drop('main'); PT = ('paint', c.col); U = q.U.P; W0 = q.W0
    plate(k, q.S.at(q.B.T, .727, -.012), 8); plate(k, q.S.at(0, .505, .006), 8); fin(k, 1.50, U(0, q.s2b(.715)).z+.006, PT)
    def extra(lod):
        # 지붕 끝 스포일러와 보조 제동등
        b = q.s2b(.822); n = 2 if lod else 8; A = [U(W0*.87*(i/n*2-1), b-.10)+Vector((0, 0, .004)) for i in range(n+1)]; E = [Vector((p.x*.985, U(0, b).y+.150-.075*(p.x/.6)**2, p.z-.026)) for p in A]; D = [e+Vector((0, -.012, -.030)) for e in E]; G = [U(W0*.87*(i/n*2-1), b+.035) for i in range(n+1)]
        k.mat(*PT); [k.face([P0[i], P0[i+1], P1[i+1], P1[i]], smooth=40) for P0, P1 in ((A, E), (E, D)) for i in range(n)]; k.mat(*BLACK); [k.face([D[i], D[i+1], G[i+1], G[i]], smooth=0) for i in range(n) if not lod]
        for i, s in ((0, -1), (n, 1)): k.mat(*PT); f = [A[i], E[i], D[i], G[i]]; k.face(f if s < 0 else f[::-1], smooth=0)
        if not lod: k.mat('taillight', (.6, .6, .6)); y = E[4].y-.004; z = E[4].z-.015; k.face([(.15, y, z-.007), (-.15, y, z-.007), (-.15, y+.002, z+.006), (.15, y+.002, z+.006)], smooth=0)
    extra(False)
    for m in (1, -1):                                                                        # 루프랙
        P = [q.rail(s) for s in (.36, .40, .50, .60, .70, .755)]; h = (.0, .034, .042, .042, .034, .0); k.mat(*SATIN); k.tube([(m*(p.x-.045), p.y, p.z+.026+e) for p, e in zip(P, h)], .013, 6)
    k.part('wheel'); wheel(k, c.r, c.tw, .262, 5, True); k.part('lod'); auto(k, c, True); extra(True); [wheel_lod(k, c.r, c.tw, .262, (s*c.track, y, c.r), 7) for y in (c.ya, c.yb) for s in (1, -1)]
    finish(k, c, [1.90, 4.815, 1.73]); return k

# ---------------------------------------------------------------- 저상 시내버스 (간선, 파랑)
def person_low(k, at, col, hair=(.02, .016, .014), skin=(.50, .30, .20), e=.16, stand=False):
    """창 너머로 보이는 승객. 머리, 어깨, 몸통만"""
    x, y, z = at
    with k.at((x, y, z)):
        k.mat('fabric', col, e); k.loft([[(a*sx*.5, b*sy*.5+oy, h) for a, b in ((-.7, -1), (.7, -1), (1, 0), (.7, 1), (-.7, 1), (-1, 0))] for h, sx, sy, oy in ((.0 if not stand else -.14, .36, .24, 0), (.30, .40, .23, .01), (.46, .43, .20, .02), (.545, .20, .13, .01))], smooth=60)
        
        if stand:                                                                        # 다리와 손잡이를 잡은 팔
            m = 1 if x > 0 else -1; k.tube([(m*.19, .01, .45), (m*.30, -.05, .62), (m*.27, -.03, .86)], [.055, .045, .035], 5, caps=False); k.mat('fabric', (.035, .038, .05), e*1.3); [k.loft([[(s*.088+a, b+.01, h) for a, b in ((-w, -w), (w, -w), (w, w), (-w, w))] for h, w in ((-.655, .050), (-.12, .084))], smooth=60) for s in (1, -1)]; k.mat('plain', (.02, .02, .022), e); [k.box((.09, .24, .05), (s*.088, -.03, -.645)) for s in (1, -1)]
        k.mat('plain', skin, e); k.lathe([(.052, .53), (.06, .60), (.078, .66), (.074, .73), (0, .78)], 6, smooth=60, sy=1.1); k.mat('plain', hair, e*.7); k.lathe([(.086, .665), (.092, .73), (.066, .80), (0, .825)], 6, (0, .014, 0), 60, sy=1.12)

def bus_wheel(k, r, w):
    rr = .292; h = w/2; n = 28
    with k.at(rot=(0, 90, 0)):
        k.mat('rubber'); k.lathe([(rr, -h*.85), (rr+.012, -h*.95), (mix(rr, r, .5), -h), (r-.02, -h*.95), (r, -h*.7), (r, h*.7), (r-.02, h*.95), (mix(rr, r, .5), h), (rr+.012, h*.95), (rr, h*.85)], n, smooth=50)
        for m in (1, -1):
            with k.at(scale=(1, 1, m)):
                al = ('plain', (.38, .39, .41)); k.mat(*al); k.lathe([(rr+.004, h*.9), (rr-.012, h*.95), (rr-.03, h*.70), (rr-.045, h*.42), (.215, h*.48), (.185, h*.62), (.130, h*.66)], n, smooth=40); k.mat('plain', (.16, .165, .17)); k.lathe([(.130, h*.66), (.110, h*1.02), (.075, h*1.10), (0, h*1.11)], 14, smooth=45)
                k.mat(*DARK)
                for i in range(10):                                                    # 통풍 구멍과 너트
                    a = 2*math.pi*i/10
                    with k.at(rot=(0, 0, math.degrees(a))): k.face([(.218, -.024, h*.485), (.243, -.024, h*.455), (.243, .024, h*.455), (.218, .024, h*.485)], smooth=0)
                k.mat('chrome', (.6, .6, .62))
                for i in range(10):
                    a = 2*math.pi*(i+.5)/10
                    with k.at((.158*math.cos(a), .158*math.sin(a), h*.62)): k.cyl(.013, .026, n=5, r2=.010, smooth=0)

def bus():
    k = Car('bus'); BL = ('paint', srgb('#1F5FBF')); L2 = 5.4975; ya, yb, r = -2.84, 2.56, .4785; Ra = .565; zt = 3.05; H = .24
    ds = Cv([(.26, -.030), (.32, -.008), (.42, 0), (1.0, 0), (2.4, -.012), (2.8, -.026), (3.10, -.040)]); df = Cv([(.26, -.07), (.33, -.015), (.45, 0), (.95, 0), (1.05, -.008), (3.1, -.008)])
    def off(t, z, y, ny): f = ny*ny if ny < 0 else 0; h = zt-z; return f*df(z)+(1-f)*ds(z)-(.13*(1-max(h, -.03)/H)**2.5 if h < H else 0)
    B = None; lean = Cv([(.2, 0), (.95, 0), (1.15, .010), (2.0, .085), (3.1, .185)])
    def shear(t, z): x, y, _, _ = B.c(t); return lean(z)*(1-ss(y, -5.15, -3.70))
    B = Belt([(0, -L2), (.62, -5.482), (.98, -5.415), (1.165, -5.275), (1.232, -5.03), (1.245, -4.6), (1.245, -3), (1.245, 0), (1.245, 3), (1.245, 4.95), (1.232, 5.26), (1.16, 5.42), (1.0, 5.480), (.6, 5.4965), (0, L2)], off, shear)
    F, R, Y = B.F, B.R, B.S; T = B.T; P = B.P; GB = ('autoglass', (.8, .8, .8)); LITE = (.62, .64, .65)
    sill, head = 1.06, 2.46; q = lambda y0, y1, z0, z1: [Y(y0, z0), Y(y1, z0), Y(y1, z1), Y(y0, z1)]
    left = [(-4.62, -3.82, .92), (-3.68, -2.44, sill), (-2.34, -1.10, sill), (-1.00, .24, sill), (.34, 1.58, sill), (1.68, 2.92, 1.18), (3.02, 4.26, 1.18)]; right = [(-3.62, -2.02, sill), (-1.92, -.66, sill), (1.12, 1.98, sill), (2.08, 3.12, 1.18), (3.22, 4.26, 1.18)]; doors_ = [(-4.98, -3.76), (-.56, .98)]
    def shell(lod):
        k.mat('plain'); tol, lm = (.03, 3) if lod else (.005, 1.4)
        zb = lambda y: .30; arcs = []
        for yw in (ya, yb):
            h = math.asin((r-.30)/Ra); n = 6 if lod else 14; arcs.append([Y(yw+Ra*math.cos(math.pi+h-(math.pi+2*h)*i/n), r+Ra*math.sin(math.pi+h-(math.pi+2*h)*i/n)) for i in range(n+1)])
        lo = lambda a, b: [(t, .30) for t in refine(lambda t: P(t, .30), a, b, tol, lm)+[b]]; top = refine(lambda t: P(t, zt), 0, T, tol, lm)+[T]
        low = [lo(0, arcs[0][0][0]), lo(arcs[0][-1][0], arcs[1][0][0]), lo(arcs[1][-1][0], T)]
        edge = low[0][:-1]+arcs[0]+low[1][1:-1]+arcs[1]+low[2][1:-1]+path(P, [(T, .30), (T, zt)], tol, lm)[:-1]+[(t, zt) for t in reversed(top)]+path(P, [(0, zt), (0, .30)], tol, lm)[1:-1]
        ts = refine(lambda t: P(t, .8), 0, T, tol*1.3, .8 if not lod else 4)+[T]
        for sd in (1, -1):
            S = Sheet(P, edge); a = S.add; HOLE = None; W = left if sd > 0 else right
            # 검은 유리 띠와 앞유리
            a(q(-5.02 if sd > 0 else -3.76, 4.62, sill-.075 if not lod else sill, head+.075), GB, 0)
            if lod:
                [a(q(y0, y1, z0+.02, head), ('plain', (.075, .068, .056), 1)) for y0, y1, z0 in W]; a([(-.1, 1.0), F(1.12, 1.0), F(1.12, 2.92), (-.1, 2.92)], GB); a([(-.1, 1.3), F(1.0, 1.3), F(1.0, 2.4), (-.1, 2.4)], ('plain', (.045, .043, .038), 1)); a([F(.70, .62), F(1.12, .62), Y(-5.05, .82), F(.70, .82)], HEAD); a([R(.95, .8), R(1.16, .8), R(1.16, 1.5), R(.95, 1.5)], TAIL); a([(T+.1, 1.72), R(1.0, 1.72), R(1.0, 2.5), (T+.1, 2.5)], GB)
                if sd < 0: [a(q(y0, y1, .36, head), ('plain', (.060, .055, .046), 1)) for y0, y1 in doors_]
                S.build(k, BL, tol, lm, .3, sides=(sd,)); continue
            a(rnd([(-.4, .985), F(1.10, .985), Y(-4.96, 1.10), Y(-4.90, 2.50), F(1.06, 2.975), (-.4, 2.975)], [0, .05, .05, .10, .08, 0]), GB, 0)
            ws = rnd([(-.4, 1.06), F(1.06, 1.06), Y(-5.14, 1.14), Y(-5.07, 2.46), F(1.03, 2.50), (-.4, 2.50)], [0, .06, .05, .08, .05, 0]); a(ws, HOLE, .03, BLACK)
            for y0, y1, z0 in W:
                a(rnd(q(y0, y1, z0, head), .07, 2), HOLE, .035, BLACK)
                if y0 > -3.75 and z0 > 1: a(q(y0-.01, y1+.01, 2.085, 2.125), BLACK, .012); a(q((y0+y1)/2-.014, (y0+y1)/2+.014, 2.10, head+.01), BLACK, .012)
            if sd < 0:
                for y0, y1 in doors_:
                    a(rnd(q(y0-.05, y1+.05, .315, head+.10), .05, 2), GB, 0); m = (y0+y1)/2; a(q(y0, y1, .345, head+.03), ('plain', (.02, .02, .022)), .028)
                    for u, v in ((y0+.055, m-.045), (m+.045, y1-.055)): a(rnd(q(u, v, .52, head-.03), .05, 2), HOLE, .045, BLACK)
                    a(q(m-.012, m+.012, .345, head+.03), DARK, .034)
            # 앞: 램프, 범퍼
            a(rnd([F(.66, .640), F(1.02, .632), Y(-5.16, .66), Y(-5.07, .80), F(1.04, .845), F(.70, .838)], .04, 2), GLOSS, .012, BLACK); [a([F(x, .665), F(x+.085, .664), F(x+.085, .745), F(x, .745)], HEAD, .022) for x in (.735, .845, .950)]; S.line([F(.71, .800), F(1.03, .806), Y(-5.12, .78)], .020, HEAD, .014)
            a([(-.4, .655), F(.60, .655), F(.63, .835), (-.4, .835)], BLACK, .015); S.line([(-.4, .745), F(.60, .745)], .02, ('plain', (.10, .10, .11)), .008); S.line([(-.4, .905), F(.62, .905), F(1.05, .90), Y(-4.95, .88)], .008, SEAM); S.line([(-.4, .575), F(1.05, .575), Y(-5.0, .575), Y(-3.62 if sd > 0 else -5.0, .575)], .008, SEAM); a([F(.70, .40), F(1.0, .40), F(1.0, .50), F(.70, .50)], BLACK, .02); a([F(.76, .42), F(.86, .42), F(.86, .485), F(.76, .485)], HEADD, .01)
            # 옆: 판 이음과 점검구
            for y in ([-3.72, -1.05, .30, 1.62, 3.55, 4.62] if sd > 0 else [-1.30, 1.10, 3.55, 4.62]): S.line([Y(y, .30), Y(y, .985)], .008, SEAM)
            S.line([Y(-2.26, .62), Y(1.98 if sd > 0 else -.62, .62)], .008, SEAM); S.line([Y(-4.9, 2.80), Y(4.9, 2.80)], .010, SEAM); S.line([Y(3.14, .62), Y(5.0, .62)], .008, SEAM)
            if sd > 0: a(rnd(q(3.72, 4.50, .66, .96), .03, 2), BLACK, .012); [S.line([Y(3.76, z), Y(4.46, z)], .018, ('plain', (.07, .10, .16)), .004) for z in (.71, .765, .82, .875, .93)]
            else: a(rnd(q(3.75, 4.30, .68, .95), .03, 2), SEAM); a(rnd(q(3.758, 4.292, .688, .942), .025, 2), BL)
            for y in (-1.7, .1, 3.4): a(q(y, y+.10, .50, .535), ('indicator', (.8, .8, .8)))
            # 뒤: 창, 엔진룸 뚜껑, 램프, 범퍼
            a(rnd([(T+.4, 1.78), R(.92, 1.78), R(1.00, 1.86), R(.99, 2.52), (T+.4, 2.52)], [0, .06, .06, .08, 0]), GB, .008, BLACK)
            S.line([R(.88, .66), R(.88, 1.62), (T+.4, 1.62)], .010, SEAM); S.line([(T+.4, .66), R(1.12, .66), Y(5.0, .66)], .010, SEAM); a([(T+.4, 1.30), R(.70, 1.30), R(.70, 1.54), (T+.4, 1.54)], BLACK, .015); [S.line([(T+.4, z), R(.69, z)], .022, ('plain', (.05, .08, .14)), .004) for z in (1.335, 1.385, 1.435, 1.485)]
            a(rnd([R(.955, .72), R(1.115, .72), R(1.115, 1.56), R(.955, 1.56)], .05, 2), BLACK, .008)
            for z, mt in ((.80, TAILD), (.955, REV), (1.11, IND), (1.265, TAIL), (1.42, TAIL)): a(rnd([R(.972, z), R(1.098, z), R(1.098, z+.125), R(.972, z+.125)], .05, 2), mt, .004)
            a([R(.72, .42), R(1.0, .42), R(1.0, .47), R(.72, .47)], REFL, .003); a([(T+.4, .30), Y(4.9, .30), Y(4.9, .37), R(1.0, .37), (T+.4, .37)], BLACK)
            S.grid(ts, [.38, .6, .9, 1.0, 1.4, 1.9, 2.3, 2.58, 2.72, 2.83, 2.90, 2.96, 3.01]); S.build(k, BL, tol, lm, .05, sides=(sd,))
        E = [P(t, zt) for t in top]; C = [Vector((p.x*.55, p.y*.93, 3.115)) for p in E]
        for m in (1, -1): k.mat(*BL); [k.face([Vector((p.x*m, p.y, p.z)) for p in ((E[i], E[i+1], C[i+1], C[i])[::m])], smooth=60) for i in range(len(E)-1)]
        k.face([(p.x, p.y, p.z) for p in C]+[(-p.x, p.y, p.z) for p in C[-2:0:-1]], smooth=0)
        for ar, yw in zip(arcs, (ya, yb)):
            for m in (1, -1):
                g = [P(*p) for p in ar]; x0 = .84; k.mat(*DARK); fl = lambda p, x: Vector(((p.x if x is None else x)*m, p.y, p.z))
                if lod: [k.face((fl(g[i], None), fl(g[i+1], None), Vector((x0*m, yw, r)))[::-m], smooth=0) for i in range(len(g)-1)]; continue
                [k.face((fl(g[i+1], None), fl(g[i], None), fl(g[i], x0), fl(g[i+1], x0))[::m], smooth=60) for i in range(len(g)-1)]; [k.face((fl(g[i+1], x0), fl(g[i], x0), Vector((x0*m, yw, r-.17)))[::m], smooth=0) for i in range(len(g)-1)]
        k.mat(*DARK); g = [P(t, .30) for t, _ in low[0]]+[Vector((.84, ya-Ra, .30)), Vector((.84, ya+Ra, .30))]+[P(t, .30) for t, _ in low[1]]+[Vector((.84, yb-Ra, .30)), Vector((.84, yb+Ra, .30))]+[P(t, .30) for t, _ in low[2]]; k.face(([(p.x, p.y, .31) for p in g]+[(-p.x, p.y, .31) for p in g[-2:0:-1]])[::-1], smooth=0)
    k.part('body'); shell(False); k.drop('main'); zr = 2.60; W = 1.175
    # ---- 실내
    pl = lambda c, e: k.mat('plain', c, e)
    pl((.10, .11, .12), .07); k.face([(-W, -5.2, .355), (W, -5.2, .355), (W, 1.55, .355), (-W, 1.55, .355)], smooth=0); k.face([(-W, 1.55, .78), (W, 1.55, .78), (W, 4.95, .78), (-W, 4.95, .78)], smooth=0); pl((.42, .30, .03), .12); k.face([(-W, 1.55, .355), (W, 1.55, .355), (W, 1.55, .78), (-W, 1.55, .78)], smooth=0)
    pl(LITE, .17); k.face([(-.80, -5.0, zr), (-.80, 4.95, zr), (.80, 4.95, zr), (.80, -5.0, zr)], smooth=0)
    for m in (1, -1):
        fl = lambda *p: [(x*m, y, z) for x, y, z in (p if m > 0 else p[::-1])]
        pl(LITE, .14); k.face(fl((.80, -5.0, zr), (.80, 4.95, zr), (W, 4.95, 2.44), (W, -5.0, 2.44)), smooth=0)
        pl((1, .97, .90), 1); [k.face(fl((.50, y, zr-.012), (.50, y+1.32, zr-.012), (.68, y+1.32, zr-.012), (.68, y, zr-.012)), smooth=0) for y in (-4.6, -3.1, -1.6, -.1, 1.4, 2.9)]
        pl((.36, .39, .42), .12); segs = [(-5.0, 4.95)] if m > 0 else [(-3.70, -.62), (1.04, 4.95)]
        for y0, y1 in segs:                                                              # 바퀴집 자리는 비워 둔다
            for u, v, z in ((y0, min(y1, ya-.6), .355), (max(y0, ya+.6), min(y1, yb-.6), .355), (max(y0, yb-.6), min(y1, yb+.6), 1.07), (max(y0, yb+.6), y1, .78)):
                if v-u > .02: k.face(fl((W, v, z), (W, u, z), (W, u, 1.05 if v < 1.7 else 1.17), (W, v, 1.05 if v < 1.7 else 1.17)), smooth=0)
        pl((.20, .21, .23), .10); k.box((.42, 1.2, .29), (m*.97, yb, .78), base=True, skip='z- '+('x+' if m > 0 else 'x-'))
        ws_ = sorted((a, b) for a, b, _ in (left if m > 0 else right)); pil = [(ws_[i][1], ws_[i+1][0]) for i in range(len(ws_)-1)]+[(ws_[-1][1], 4.95)]+([(-5.12, -4.62)] if m > 0 else [(-5.10, -4.93), (-3.81, -3.62), (-.66, -.51), (.93, 1.12)]); pl(LITE, .11)
        for y0, y1 in pil:
            if y1-y0 < 1.0: k.face(fl((W, y1, 1.0), (W, y0, 1.0), (W, y0, 2.46), (W, y1, 2.46)), smooth=0)
        pl((.20, .21, .23), .10); k.box((.42, 1.2, .72), (m*.97, ya, .355), base=True, skip='z- '+('x+' if m > 0 else 'x-'))
        k.mat('metal', (.80, .62, .10), .13); k.tube([(m*.52, -3.6, 2.12), (m*.52, 4.7, 2.12)], .017, 4, smooth=60)
        for y in (-3.4, -1.95, -.62, 1.02, 2.3, 3.6): k.tube([(m*.52, y, .36 if y < 1.5 else .78), (m*.52, y, 2.6)], .017, 4, smooth=60, caps=False)
        for y in np.arange(-3.1, 1.4, .42):
            if abs(y+1.95) < .15 or abs(y+.62) < .15: continue
            pl((.55, .57, .58), .12); k.face([(m*.52-.012, y, 1.90), (m*.52+.012, y, 1.90), (m*.52+.012, y, 2.11), (m*.52-.012, y, 2.11)], smooth=0); k.face([(m*.52+.012, y, 1.90), (m*.52-.012, y, 1.90), (m*.52-.012, y, 2.11), (m*.52+.012, y, 2.11)], smooth=0); k.box((.012, .10, .10), (m*.52, y, 1.86), skip='z+ z- y+ y-')
    pl((.10, .105, .11), .07); k.face([(1.05, -5.31, 2.51), (-1.05, -5.31, 2.51), (-1.05, -5.0, zr), (1.05, -5.0, zr)], smooth=0); [k.face([(m*1.05, -5.31, 2.51), (m*1.05, -5.0, zr), (m*1.205, -5.02, 2.45)][::m], smooth=0) for m in (1, -1)]      # 앞유리 위 안쪽
    pl((.34, .36, .39), .12); k.face([(-W, 4.95, .78), (W, 4.95, .78), (W, 4.95, zr), (-W, 4.95, zr)], smooth=0)
    def seat(x, y, z, c=srgb('#2B4C86')):
        k.mat('fabric', c, .12); k.box((.42, .42, .09), (x, y, z+.40), skip='z-'); k.box((.42, .07, .56), (x, y+.225, z+.70), (-8, 0, 0)); k.mat('plain', (.18, .19, .20), .2); k.box((.06, .30, .36), (x, y, z), base=True, skip='z- z+')
    se = [(.93, y, .355) for y in (-1.95, -1.15, -.35, .45, 1.2)]+[(-.93, y, .355) for y in (-1.75, -1.0, 1.32)]+[(s*x, y, .78) for y in (2.15, 2.95, 3.75, 4.55) for s, x in ((1, .94), (1, .50), (-1, .94), (-1, .50))]
    [seat(*p) for p in se]; rng = np.random.default_rng(4); cl = ['#30343c', '#6b4a3a', '#8a9099', '#b9a58a', '#3d5a4a', '#a33c3c', '#d8d4cc', '#24304a']
    for i in (0, 2, 3, 5, 8, 10, 11, 14, 17, 22): x, y, z = se[i]; person_low(k, (x, y+.05, z+.44), srgb(cl[i % 8]), hair=(.02, .016, .014) if i % 5 else (.20, .19, .18), e=.13)
    for x, y, c in ((-.18, -2.4, 0), (.22, .1, 3), (-.25, .75, 7)): person_low(k, (x, y, 1.02), srgb(cl[c]), e=.13, stand=True)
    # 운전석
    pl((.03, .03, .033), .06); k.box((1.95, .42, .20), (.08, -5.08, .92), skip='z-'); k.box((.70, .36, .50), (.62, -5.05, .45), skip='z-'); k.mat('fabric', (.03, .03, .035), .2); k.box((.46, .46, .10), (.62, -4.30, .92)); k.box((.46, .10, .72), (.62, -4.05, 1.28), (-8, 0, 0)); person_low(k, (.62, -4.20, .97), srgb('#3b6fae'), e=.13); pl((.02, .02, .02), .05)
    with k.at((.62, -4.82, 1.18), (-62, 0, 0)): k.tube([(.215*math.cos(a), .215*math.sin(a), 0) for a in [math.pi*2*i/14 for i in range(14)]], .016, 4, closed=True)
    k.mat('metal', (.6, .6, .62), .2); k.box((.30, .28, .95), (-.18, -4.72, .355), base=True); pl((.10, .55, .85), .9); k.face([(-.30, -4.865, 1.12), (-.06, -4.865, 1.12), (-.06, -4.865, 1.27), (-.30, -4.865, 1.27)], smooth=0); pl((.5, .52, .54), .11); k.box((.95, .03, 1.0), (.70, -3.76, .355), base=True); k.tube([(.22, -3.76, 1.3), (.22, -3.76, 2.6)], .016, 4)
    # ---- 바깥 부속: 전광판, 노선판, 거울, 와이퍼, 지붕 장비, 번호판
    zc = 2.735; M = Matrix.Translation(P(0, zc)+Vector((0, -.012, 0))) @ Matrix.Rotation(-.095, 4, 'X')
    with k.frame(M): k.mat(*DARK); k.box((1.98, .02, .37), (0, .012, 0), skip='y+'); k.mat('sign', (1, 1, 1), 1, 5); k.face([(-.93, -.001, -.155), (.93, -.001, -.155), (.93, -.001, .155), (-.93, -.001, .155)], [(0, 0), (1, 0), (1, 1), (0, 1)], 0)
    for y, s, w in ((-3.05, -1, .98), (-4.22, 1, .72)):
        h = w/8; x = P(*Y(y, 2.28)).x+.004; k.mat(*DARK); k.box((.02, w+.05, h*2+.04), (s*(x-.012), y, 2.31)); k.mat('sign', (1, 1, 1), 1, 6); f = [(s*x, y-s*w/2, 2.31-h), (s*x, y+s*w/2, 2.31-h), (s*x, y+s*w/2, 2.31+h), (s*x, y-s*w/2, 2.31+h)]; k.face(f, [(0, 0), (1, 0), (1, 1), (0, 1)], 0)
    yr = P(T, 2.62).y+.004; k.mat(*DARK); k.box((1.06, .02, .20), (0, yr, 2.645), skip='y-'); k.mat('sign', (1, 1, 1), 1, 5); k.face([(.48, yr+.012, 2.565), (-.48, yr+.012, 2.565), (-.48, yr+.012, 2.725), (.48, yr+.012, 2.725)], [(0, 0), (1, 0), (1, 1), (0, 1)], 0)
    k.mat(*TAIL); k.box((.40, .015, .03), (0, yr-.0, 2.50), skip='y-')
    plate(k, Matrix.Translation(P(0, .475)+Vector((0, -.012, 0))), 7); plate(k, Matrix.Translation(P(T, .56)+Vector((0, .012, 0))) @ Matrix.Rotation(math.pi, 4, 'Z'), 7)
    for m in (1, -1):
        with k.at(scale=(m, 1, 1)):
            k.mat(*BLACK); k.tube([(1.02, -5.24, 2.88), (1.10, -5.52, 2.90), (1.24, -5.72, 2.78), (1.30, -5.74, 2.52)], .022, 6); R_ = [[(1.31+.115*s*math.copysign(abs(math.cos(a))**.5, math.cos(a)), y, 2.28+.235*s*math.copysign(abs(math.sin(a))**.5, math.sin(a))) for a in [math.pi*2*(i+.5)/12 for i in range(12)]] for y, s in ((-5.80, .72), (-5.77, .96), (-5.71, 1), (-5.69, .95))]
            k.loft([q[::-1] for q in R_], smooth=50); k.face(R_[0], smooth=0); k.mat('chrome', (.55, .62, .72)); k.face(R_[-1][::-1], smooth=0)
    k.mat(*DARK)
    for x0, x1 in ((.12, .98), (-.92, -.06)):
        g = [P(*(F(abs(x), z)))*1 for x, z in ()]; b = lambda x, z: Vector((x, P(F(abs(x), z)[0], z).y-.03, z)); k.tube([b(x0, 1.0), b(mix(x0, x1, .45), 1.12), b(mix(x0, x1, .8), 1.20)], .013, 4, smooth=0); k.tube([b(mix(x0, x1, .30), 1.075), b(mix(x0, x1, .7), 1.17), b(x1, 1.28)], .012, 4, smooth=0)
    def roof(lod):
        k.mat('paint', srgb('#dfe3e6')); k.box((1.86, 2.5, .27), (0, -1.9, 3.10), bevel=0 if lod else .07, base=True, skip='z-'); k.box((1.90, 3.6, .22), (0, 1.9, 3.10), bevel=0 if lod else .06, base=True, skip='z-')
        if lod: return
        k.mat('plain', (.05, .05, .055)); [k.box((1.2, .05, .02), (0, y, 3.37), base=True, skip='z-') for y in np.arange(-2.9, -.9, .14)]; [k.lathe([(.27, 3.322), (.27, 3.345), (.05, 3.345)], 14, (0, y, 0), 20) for y in (.8, 1.6, 2.4, 3.2)]
        k.mat('paint', srgb('#1F5FBF')); k.box((1.0, .75, .09), (0, -4.0, 3.10), bevel=.03, base=True, skip='z-')
    roof(False); k.part('wheel'); bus_wheel(k, r, .285)
    k.part('lod'); shell(True); roof(True); [wheel_lod(k, r, .285, .292, (s*1.075, y, r)) for y in (ya, yb) for s in (1, -1)]; k.mat('sign', (1, 1, 1), 1, 5)
    with k.frame(M): k.face([(-.93, -.03, -.155), (.93, -.03, -.155), (.93, -.03, .155), (-.93, -.03, .155)], [(0, 0), (1, 0), (1, 1), (0, 1)], 0)
    k.face([(.48, yr+.012, 2.565), (-.48, yr+.012, 2.565), (-.48, yr+.012, 2.725), (.48, yr+.012, 2.725)], [(0, 0), (1, 0), (1, 1), (0, 1)], 0)
    k.meta = {'wheels': [[s*1.075, y, r] for y in (ya, yb) for s in (1, -1)], 'r': r, 'size': [2.49, 10.995, 3.39]}; return k

# ---------------------------------------------------------------- 1톤 캡오버 트럭
def truck():
    k = Car('truck'); PT = WHITE; L2 = 2.5575; ya, yb, r = -1.3425, 1.2975, .318; Ra = .372
    df = Cv([(.28, -.09), (.34, -.03), (.42, 0), (.58, .004), (.64, -.010), (.80, -.012), (.95, -.020), (1.05, -.028), (1.95, -.028)]); ds = Cv([(.28, -.05), (.36, -.018), (.50, -.004), (.70, 0), (.95, -.004), (1.03, -.018), (1.35, -.058), (1.70, -.112), (1.95, -.160)])
    zt = lambda t: 1.835; H = .16; lean = Cv([(.2, 0), (.98, 0), (1.06, .020), (1.20, .085), (1.50, .245), (1.75, .390), (1.95, .520)])
    def off(t, z, y, ny):
        f = ny*ny if ny < 0 else 0; d = f*df(z); h = zt(t)-z; e = z-.80
        if y > -2.3: d -= .008*((1-math.exp(-e/.03)) if e > 0 else .6*(1-math.exp(e/.04)))
        return d-(.075*(1-.45*ss(y, -1.3, -.85))*(1-max(h, -.03)/H)**2.6 if h < H else 0)
    B = Belt([(0, -L2), (.38, -2.547), (.62, -2.502), (.775, -2.395), (.845, -2.19), (.866, -1.85), (.870, -1.4), (.868, -.95), (.852, -.80), (.80, -.725), (.66, -.700), (0, -.700)], off); B.shear = lambda t, z: lean(z)*(1-ss(B.c(t)[1], -2.18, -.98)); B.xs = lambda z: 1+ds(z)/.87; F, R, Y = B.F, B.R, B.S; T = B.T; P = B.P
    def cab(lod):
        tol, lm = (.024, 1.5) if lod else (.0022, .45); h = math.asin(min(1, (r-.30)/Ra)); n = 6 if lod else 14; arc = [Y(ya+Ra*math.cos(math.pi+h-(math.pi+2*h)*i/n), r+Ra*math.sin(math.pi+h-(math.pi+2*h)*i/n)) for i in range(n+1)]
        lo = lambda a, b: [(t, .30) for t in refine(lambda t: P(t, .30), a, b, tol, lm)+[b]]; top = refine(lambda t: P(t, zt(t)), 0, T, tol, lm)+[T]; l0, l1 = lo(0, arc[0][0]), lo(arc[-1][0], T); ex = {t: P(t, zt(t)) for t in top}
        S = Sheet(P, l0[:-1]+arc+l1[1:-1]+path(P, [(T, .30), (T, zt(T))], tol, lm)[:-1]+[(t, zt(t), ex[t]) for t in reversed(top)]+path(P, [(0, zt(0)), (0, .30)], tol, lm)[1:-1]); a = S.add
        ws = [(-.3, 1.075), F(.70, 1.075), F(.775, 1.12), F(.735, 1.735), F(.68, 1.765), (-.3, 1.775)]; dg = [Y(-2.10, 1.085), Y(-1.245, 1.075), Y(-1.245, 1.69), Y(-1.70, 1.715), Y(-1.80, 1.69)]; qg = [Y(-1.13, 1.085), Y(-.90, 1.095), Y(-.90, 1.67), Y(-1.13, 1.69)]; hl = [F(.50, .640), F(.74, .640), Y(-2.27, .66), Y(-2.20, .90), F(.755, .905), F(.56, .865)]
        a([(-.3, .1), Y(-.7, .1), Y(-.7, .335), Y(-2.1, .355), F(.7, .37), (-.3, .37)], BLACK)
        if lod: a(ws, GLOSS); a(dg, GLOSS); a(hl, HEAD); a([(-.3, .72), F(.5, .72), F(.55, .86), (-.3, .86)], BLACK); S.grid([Y(-2.2, .8)[0], Y(-1.0, .8)[0]], [.9, 1.5])
        else:
            a([(-.3, .30), F(.84, .30), Y(-2.0, .30), Y(-1.86, .40), Y(-1.92, .555), Y(-2.2, .575), F(.70, .600), (-.3, .600)], ('plain', (.055, .056, .06))); a([(-.3, .375), F(.42, .375), F(.46, .42), F(.42, .47), (-.3, .47)], DARK, .02); a(rnd([F(.55, .395), F(.68, .395), F(.68, .465), F(.55, .465)], .02, 2), GLOSS, .01, BLACK); a([F(.58, .41), F(.65, .41), F(.65, .45), F(.58, .45)], HEADD, .006)
            a([(-.3, .705), F(.47, .705), F(.53, .845), (-.3, .845)], BLACK, .020); [a([(-.3, z), F(.46, z), F(.46, z+.016), (-.3, z+.016)], ('plain', (.30, .31, .32)), .006) for z in (.745, .790)]
            a(rnd(hl, .03, 2), GLOSS, .010, BLACK); a(rnd([F(.60, .675), F(.70, .675), F(.71, .775), F(.61, .775)], .03, 2), HEAD, .018); a(rnd([F(.735, .69), Y(-2.31, .70), Y(-2.31, .775), F(.735, .775)], .02, 2), HEAD, .018); S.line([F(.585, .835), F(.76, .865), Y(-2.23, .87)], .018, ('indicator', (.8, .75, .7)), .006)
            a(strip(path(P, ws, .003, .4, True), .022, True)[0], BLACK); a(ws, GLOSS, .004, BLACK); S.line([(-.3, 1.045), F(.70, 1.043), F(.80, 1.03)], .008, SEAM); S.line([(-.3, .905), F(.55, .905), F(.76, .925), Y(-2.20, .925)], .007, SEAM)
            for g in (dg, qg): g = rnd(g, .04, 2); a(strip(path(P, g, .003, .4, True), .026, True)[0], BLACK); a(g, GLOSS, .006, BLACK)
            dr = smoothpath([(-2.175, 1.05), (-2.205, .85), (-2.20, .62), (-2.17, .46), (-2.10, .385)], 2); S.line([Y(*p) for p in dr]+[Y(-1.80, .385)], .0065, SEAM); S.line([Y(-1.185, 1.76), Y(-1.185, .62)], .0065, SEAM); S.line([Y(-1.185, .62), Y(-1.02, .50), Y(-.97, .385), Y(-.97, .36)], .0065, SEAM); S.line([Y(-2.175, 1.05), Y(-2.02, 1.40), Y(-1.86, 1.745), Y(-1.185, 1.76)], .0065, SEAM)
            a(rnd([Y(-1.42, .800), Y(-1.25, .800), Y(-1.25, .855), Y(-1.42, .855)], .02, 2), BLACK, .012); a(rnd([Y(-1.405, .815), Y(-1.265, .815), Y(-1.265, .84), Y(-1.405, .84)], .01, 2), ('plain', (.05, .05, .055)), -.008); a([Y(-1.90, .69), Y(-1.84, .69), Y(-1.84, .72), Y(-1.90, .72)], IND, -.004)
            a([R(.62, 1.12), R(.62, 1.62), (T+.3, 1.62), (T+.3, 1.12)], GLOSS, .006, BLACK); ts = refine(lambda t: P(t, .7), 0, T, tol*1.3, .36)+[T]; S.grid(ts, [.40, .50, .60, .70, .78, .80, .82, .90, .98, 1.06, 1.2, 1.35, 1.5, 1.62, 1.72, 1.78])
        S.build(k, PT, tol, lm, .02 if not lod else .15)
        E = [ex[t] for t in top]; rs = [[Vector((p.x*(1-u*.98), mix(p.y, -1.32, u*.96), p.z+.105*(1-(1-u)**2.3))) for p in E] for u in ((0, .12, .35, .7, 1) if not lod else (0, .5, 1))]
        for m in (1, -1):
            k.mat(*PT)
            for A, C in zip(rs, rs[1:]): [k.face([Vector((q.x*m, q.y, q.z)) for q in ((A[i], A[i+1], C[i+1], C[i])[::m])], smooth=70) for i in range(len(E)-1)]
            g = [P(*p) for p in arc]; x0 = .50; fl = lambda p, x: Vector(((p.x if x is None else x)*m, p.y, p.z)); k.mat(*DARK)
            if lod: [k.face((fl(g[i], None), fl(g[i+1], None), Vector((x0*m, ya, r)))[::-m], smooth=0) for i in range(len(g)-1)]
            else: k.mat(*BLACK); [k.face((fl(g[i+1], None), fl(g[i], None), fl(g[i], x0), fl(g[i+1], x0))[::m], smooth=60) for i in range(len(g)-1)]; k.mat(*DARK); [k.face((fl(g[i+1], x0), fl(g[i], x0), Vector((x0*m, ya, r-.1)))[::m], smooth=0) for i in range(len(g)-1)]
        k.mat(*DARK); g = [P(*p) for p in l0]+[Vector((x0, ya-Ra, .3)), Vector((x0, ya+Ra, .3))]+[P(*p) for p in l1]; k.face(([(p.x, p.y, .31) for p in g]+[(-p.x, p.y, .31) for p in g[-2:0:-1]])[::-1], smooth=0); return S
    rng = np.random.default_rng(7); y0, y1, zd, hg = -.625, L2-.01, .775, .355; ym = (y0+y1)/2; Lb = y1-y0; GRY = ('plain', (.20, .21, .22)); BED = ('paint', (.86, .87, .88)); FR = ('plain', (.018, .018, .02))
    def bed(lod):
        k.mat('planks', (.24, .20, .16)); k.face([(-.80, y0, zd), (.80, y0, zd), (.80, y1, zd), (-.80, y1, zd)], smooth=0); k.mat(*FR); k.box((1.66, Lb, .055), (0, ym, zd-.03), skip='z+' if not lod else 'z+ z-')
        k.mat(*BED)
        for m in (1, -1): k.box((.028, Lb, hg), (m*.838, ym, zd-.01), base=True, skip='z-')
        k.box((1.69, .028, hg), (0, y1, zd-.01), base=True, skip='z-'); k.box((1.69, .028, hg+.10), (0, y0, zd-.01), base=True, skip='z-')
        for x in (-.36, .36): k.mat(*FR); k.box((.07, 3.35, .15), (x, .80, .52), skip='')
        k.mat(*FR); k.box((1.5, .05, .30), (0, yb-Ra-.10, .58), skip='z+'); k.box((1.56, .06, .10), (0, y1-.05, .455))
        for m in (1, -1): k.mat(*(TAIL if lod else BLACK)); k.box((.34, .05, .13), (m*.60, y1-.012, .60), skip='y-')
    def cargo(lod):
        # 상자와 플라스틱 상자, 뒤쪽은 파란 방수포를 덮고 끈으로 묶음
        CB = [srgb('#b08a5c'), srgb('#a57f52'), srgb('#bb9768')]; b = 0 if lod else .012
        for x, y, w, d, h, c in ((-.52, -.28, .52, .56, .56, 0), (.05, -.30, .56, .52, .44, 1), (.56, -.27, .42, .58, .62, 2), (-.50, .30, .56, .52, .48, 1), (.08, .27, .52, .56, .60, 2), (.58, .32, .40, .52, .50, 0), (-.48, -.26, .46, .48, .36, 2.56), (.04, -.28, .50, .46, .40, 1.44), (.10, .28, .46, .46, .30, 0.60), (-.46, .30, .48, .44, .34, 1.48)):
            z = zd+(c-int(c)); i = int(c); k.mat('plain', CB[i % 3]); k.box((w, d, h), (x, y, z), (0, 0, 0 if lod else float(rng.uniform(-4, 4))), bevel=0, base=True, skip='z-')
            if not lod: k.mat('plain', srgb('#c9b48c')); k.box((.05, d+.004, h+.003), (x, y, z), base=True, skip='z- x+ x-')
        n, m_ = (4, 3) if lod else (20, 18); hh = lambda a, b: (.66+.13*ss(b, .42, .50)-.10*ss(a, .55, .66)*(1-ss(b, .42, .5)))*(1-abs(2*a-1)**9.)*(1-abs(2*b-1)**11.); W, D, yc = 1.60, 1.86, 1.56
        def tarp(a, b):
            x, y = (a-.5)*W, yc+(b-.5)*D; z = hh(a, b)
            if not lod: z *= 1+.05*math.sin(7*a+2.1)*math.cos(5.*b)+.045*math.sin(17*b+3*a); z -= .055*sum(math.exp(-((b-c)/.018)**2) for c in (.24, .52, .79)); x += .02*math.sin(11*b)*abs(2*a-1)
            return (x, y, zd+.02+max(0, z))
        k.mat('fabric', srgb('#2f6fc4')); k.surf(tarp, n, m_, uv=lambda a, b: (a*W, b*D), smooth=50)
        if not lod:
            k.mat('plain', srgb('#d9c84a'))
            for c in (.24, .52, .79): k.tube([Vector(tarp(a, c))+Vector((0, 0, .030)) for a in np.linspace(.02, .98, 11)]+[Vector((.856, yc+(c-.5)*D, zd+.12))], .008, 3, smooth=0, caps=False); k.tube([Vector(tarp(.02, c)), Vector((-.856, yc+(c-.5)*D, zd+.12))], .008, 3, smooth=0, caps=False)
    k.part('body'); S = cab(False); k.drop('main'); bed(False); cargo(False)
    # 문짝 골, 경첩, 걸쇠, 모서리 기둥
    for m in (1, -1):
        with k.at(scale=(m, 1, 1)):
            k.mat(*BED); [k.box((.012, Lb-.06, .040), (.856, ym, zd+z), skip='x-') for z in (.06, .165, .27)]; k.mat(*GRY); [k.box((.022, .05, .14), (.862, y, zd+.02), skip='x-') for y in (y0+.35, ym-.35, ym+.45, y1-.30)]; [k.box((.05, .05, hg+.02), (.838, y, zd-.015), base=True, skip='z-') for y in (y0+.01, y1-.01)]; k.mat('chrome', (.5, .5, .52)); [k.box((.016, .035, .10), (.868, y, zd+.27), skip='x-') for y in (y0+.10, y1-.10)]
            k.mat(*BED); k.tube([(.78, y0+.02, zd+.3), (.78, y0+.02, 1.80), (.70, y0+.02, 1.87), (0, y0+.02, 1.87)], .021, 6); k.tube([(.40, y0+.02, zd+.3), (.40, y0+.02, 1.86)], .014, 5, caps=False)
            # 옆 보호대, 흙받이, 연료통
            k.mat('plain', (.42, .43, .45)); [k.box((.02, 1.10, .055), (.80, -.02, z), skip='x-') for z in (.44, .575)]; k.mat(*FR); [k.box((.03, .04, .32), (.78, y, .56), skip='x- z+') for y in (-.45, .42)]; k.box((.26, .012, .34), (.70, yb+Ra+.02, .40), skip='z+')
            k.mat(*BLACK); k.lathe([(Ra-.02, -.12), (Ra-.02, .13)], 10, smooth=60, a0=0, a1=180) if False else None
            with k.at((.72, yb, r), (0, 90, 0)): k.lathe([(Ra-.025, .12), (Ra-.025, -.14)], 10, smooth=60, a0=100, a1=260); k.lathe([(Ra-.020, -.14), (Ra-.020, .12)], 10, smooth=60, a0=100, a1=260)
            # 뒤 램프
            for x, w, mt in ((.475, .075, REV), (.56, .085, IND), (.665, .115, TAIL)): k.mat(*mt); k.box((w, .02, .105), (x, y1+.018, .60), skip='y-')
            k.mat(*REFL); k.box((.10, .012, .035), (.60, y1-.012, .45), skip='y-')
            # 사이드미러: 세로로 긴 대형 거울
            k.mat(*BLACK); k.tube([(.835, -2.02, 1.12), (.98, -2.10, 1.16), (.98, -2.10, 1.52), (.79, -1.93, 1.50)], .011, 5); q = [[(.985+.082*s*math.copysign(abs(math.cos(a))**.5, math.cos(a)), y, 1.335+.145*s*math.copysign(abs(math.sin(a))**.5, math.sin(a))) for a in [math.pi*2*(i+.5)/12 for i in range(12)]] for y, s in ((-2.185, .7), (-2.165, .95), (-2.115, 1), (-2.10, .95))]
            k.loft([g[::-1] for g in q], smooth=50); k.face(q[0], smooth=0); k.mat('chrome', (.55, .62, .72)); k.face(q[-1][::-1], smooth=0)
    k.mat(*FR); k.cyl(.17, .62, (-.62, -.42, .52), n=12, axis='y'); k.box((.30, .50, .22), (.60, -.15, .55)); k.tube([(-.30, .1, .40), (-.30, 2.1, .38), (-.42, 2.46, .36)], .03, 6)
    k.mat(*BED); [k.box((.45, .012, .040), (x, y1+.016, zd+z), skip='y-') for z in (.06, .165, .27) for x in (-.56, 0, .56)]
    plate(k, S.at(0, .505, .012), 8); plate(k, Matrix.Translation((0, y1+.012, .60)) @ Matrix.Rotation(math.pi, 4, 'Z'), 8)
    k.mat(*DARK)
    for a0, a1 in ((.60, -.02), (-.10, -.62)):
        b = lambda x, z: P(F(abs(x), z)[0], z)*1; g = []
        for i in range(6): x = mix(a0, a1, i/5); z = 1.09+.055*math.sin(math.pi*i/5); p = b(x, z); g.append(Vector((x, p.y-.020, p.z+.012)))
        k.tube(g, .010, 4, smooth=0); p = b(a0*.9, 1.05); k.tube([Vector((a0*.95, p.y-.01, 1.045)), g[1]+Vector((0, -.012, .0)), g[3]], .008, 4, smooth=0)
    k.part('wheel'); rr = .205; w = .185; h = w/2; n = 24
    with k.at(rot=(0, 90, 0)):
        k.mat('rubber'); k.lathe([(rr-.002, -h*.80), (rr+.012, -h*.95), (mix(rr, r, .5), -h), (r-.02, -h*.9), (r, -h*.6), (r, h*.6), (r-.02, h*.9), (mix(rr, r, .5), h), (rr+.012, h*.95), (rr-.002, h*.80)], n, smooth=50)
        for m in (1, -1):
            with k.at(scale=(1, 1, m)):
                k.mat('plain', (.40, .41, .42)); k.lathe([(rr+.004, h*.86), (rr-.010, h*.90), (rr-.022, h*.6), (.150, h*.40), (.125, h*.62), (.070, h*.66)], n, smooth=40); k.mat('plain', (.05, .05, .055)); k.lathe([(.070, h*.66), (.055, h*.98), (0, h*1.0)], 12, smooth=40); k.mat(*DARK)
                for i in range(8):
                    with k.at(rot=(0, 0, 45*i)): k.face([(.153, -.020, h*.425), (.176, -.020, h*.51), (.176, .020, h*.51), (.153, .020, h*.425)], smooth=0)
    k.part('lod'); cab(True); bed(True); cargo(True); [wheel_lod(k, r, .19, rr, (s*.74, y, r), 7) for y in (ya, yb) for s in (1, -1)]
    k.meta = {'wheels': [[s*.74, y, r] for y in (ya, yb) for s in (1, -1)], 'r': r, 'size': [1.74, 5.115, 1.94]}; return k

# ---------------------------------------------------------------- 배달 오토바이 (운전자와 배달통 포함, 바퀴까지 body 하나)
def scooter():
    import people as pp
    from people import V3, sc, put, folds
    k = Car('scooter'); k.part('body'); k.drop('main'); r = .252; yf, yb = -.665, .650; BODY = ('paint', srgb('#e8e8e4')); BK = ('plain', (.022, .022, .024)); MT = ('plain', (.10, .10, .105)); up = Vector((0, .42, 1)).normalized()
    # 바퀴
    for y, w, ro in ((yf, .110, r), (yb, .130, r)):
        with k.at((0, y, ro), (0, 90, 0)):
            h = w/2; k.mat('rubber'); k.lathe([(.180, -h*.80), (.205, -h*.98), (.235, -h*.80), (ro, -h*.25), (ro, h*.25), (.235, h*.80), (.205, h*.98), (.180, h*.80)], 24, smooth=60)
            for m in (1, -1):
                with k.at(scale=(1, 1, m)):
                    k.mat(*MT); k.lathe([(.182, h*.80), (.170, h*.74), (.166, 0)], 24, smooth=40); k.mat('plain', (.30, .31, .32)); k.lathe([(.055, h*.10), (.050, h*.70), (0, h*.74)], 10, smooth=30)
                    for i in range(5):
                        with k.at(rot=(0, 0, 72*i)): k.face([(.045, -.018, h*.62), (.172, -.026, h*.60), (.172, .026, h*.60), (.045, .018, h*.62)], smooth=0); k.face([(.045, .018, h*.62), (.172, .026, h*.60), (.172, .030, 0), (.045, .022, 0)], smooth=0); k.face([(.045, -.022, 0), (.172, -.030, 0), (.172, -.026, h*.60), (.045, -.018, h*.62)], smooth=0)
                    if m > 0: k.mat('chrome', (.5, .5, .5)); k.lathe([(.115, h*.80), (.075, h*.80)], 16, smooth=0)
    # 앞 포크, 앞 흙받이, 스윙암과 엔진, 완충기, 머플러
    k.mat('metal', (.45, .46, .48)); [k.tube([(x*.075, yf, r), (x*.070, yf+.215, .74)], .019, 7) for x in (-1, 1)]
    with k.at((0, yf, r), (0, 90, 0)):
        k.mat(*BODY); k.lathe([(r+.004, -.070), (r+.020, -.064), (r+.036, -.030), (r+.038, .030), (r+.020, .064), (r+.004, .070)], 14, smooth=60, a0=112, a1=268); k.mat(*DARK); k.lathe([(r+.004, .066), (r+.026, .030), (r+.026, -.030), (r+.004, -.066)], 14, smooth=60, a0=112, a1=268)
    k.mat(*BK); k.box((.17, .46, .20), (.02, .42, .36), bevel=.03); k.box((.05, .42, .09), (.11, .50, .30), bevel=.015); k.box((.12, .18, .16), (.0, .20, .33), bevel=.02); [k.tube([(x*.125, yb-.02, .33), (x*.115, yb-.13, .63)], .024, 7) for x in (-1, 1)]; k.mat('chrome', (.45, .45, .47)); k.tube([(-.105, .22, .20), (-.13, .36, .235), (-.155, .44, .27)], .020, 7); k.mat(*MT); k.tube([(-.155, .42, .265), (-.165, .50, .285), (-.180, .80, .375)], [.040, .058, .052], 10); k.mat('chrome', (.6, .6, .62)); k.tube([(-.180, .80, .375), (-.182, .825, .382)], [.044, .040], 10)
    # 차체: 앞 가리개, 발판, 뒤 몸통
    q = Sculpt((-.30, -.92, .18), (.30, .98, 1.14), .0125); q.cone((0, -.655, .82), (0, -.50, .93), .085, .080, k=.04, flat=((0, 0, 1), .8)); q.cone((-.11, -.600, .80), (.11, -.600, .80), .070, k=.05); q.cone((0, -.560, .74), (0, -.40, .40), .135, .085, k=.06, flat=((0, 1, .45), .55)); [q.cone((x*.15, -.52, .74), (x*.135, -.36, .36), .055, .050, k=.05, flat=((1, 0, 0), .55)) for x in (-1, 1)]
    q.cube((0, -.12, .285), (.165, .34, .045), .03, .04); q.cube((0, -.14, .40), (.062, .26, .10), .04, .05); [q.cone((x*.10, .08, .48), (x*.085, .80, .735), .095, .042, k=.06) for x in (-1, 1)]; q.cone((0, .10, .56), (0, .78, .76), .10, .050, k=.06); q.cone((0, yb, r), (0, yb+.001, r), r+.035, k=.01, op='cut'); q.cone((-.3, yb-.02, r), (.3, yb-.02, r), r+.030, k=.01, op='cut'); q.cone((-.3, yf, r), (.3, yf, r), r+.045, k=.01, op='cut')
    V, F, t = q.mesh(faces=1150, relax=2)
    for f in F:
        c = sum((Vector(V[i]) for i in f), Vector())/len(f); low = c.z < .335 or (c.z < .30+.52*max(0, c.y-.05) and c.y > -.05) or (c.y > -.50 and c.y < -.0 and c.z < .56 and abs(c.x) < .11); k.mat(*(BK if low else BODY)); k.face([tuple(map(float, V[i])) for i in f], smooth=60)
    q = Sculpt((-.18, -.12, .66), (.18, .62, .92), .012); q.cone((0, .0, .765), (0, .20, .765), .100, .122, k=.03, flat=((0, 0, 1), .46)); q.cone((0, .26, .795), (0, .50, .815), .118, .085, k=.03, flat=((0, 0, 1), .46)); put(k, q, 230, 'fabric', (.020, .020, .022))
    # 등화
    k.mat(*HEAD)
    for m in (1, -1): f = [(m*.012, -.742, .800), (m*.118, -.690, .845), (m*.128, -.676, .815), (m*.020, -.744, .770)]; k.face(f[::-m], smooth=0)
    k.mat(*GLOSS); k.face([(-.13, -.692, .866), (-.03, -.760, .816), (.03, -.760, .816), (.13, -.692, .866), (.05, -.672, .912), (-.05, -.672, .912)], smooth=0); k.mat(*IND); [k.face([(m*.135, -.668, .800), (m*.175, -.635, .815), (m*.172, -.635, .797), (m*.135, -.668, .785)][::-m], smooth=0) for m in (1, -1)]
    k.mat(*BLACK); k.box((.20, .03, .075), (0, .825, .755), (12, 0, 0)); k.mat(*TAIL); k.box((.175, .012, .030), (0, .842, .768), (12, 0, 0), skip='y-'); k.mat(*IND); [k.box((.045, .012, .022), (x*.075, .840, .738), (12, 0, 0), skip='y-') for x in (-1, 1)]
    k.mat(*BK); k.box((.16, .010, .22), (0, .865, .60), (14, 0, 0)); k.mat('plain', (.82, .82, .80)); k.box((.21, .006, .115), (0, .892, .575), (14, 0, 0))
    # 바람막이, 손잡이, 거울, 휴대폰 거치대
    k.mat(*GLOSS); w = lambda a, b: ((a-.5)*mix(.30, .24, b), -.625+.17*b+.10*(2*a-1)**2, .875+.33*b); k.surf(w, 6, 3, smooth=70); k.surf(w, 6, 3, smooth=70, flip=True)
    H = [(-.335, -.395, 1.035), (-.20, -.440, 1.030), (-.08, -.480, .960), (.08, -.480, .960), (.20, -.440, 1.030), (.335, -.395, 1.035)]; k.mat(*BK); k.tube(H, .014, 6); [k.tube([H[a], H[b]], .020, 7) for a, b in ((0, 1), (5, 4))]; k.box((.17, .10, .055), (0, -.475, .975), (20, 0, 0), bevel=.015); [k.tube([(x*.19, -.470, 1.045), (x*.32, -.445, 1.045)], .006, 4) for x in (-1, 1)]
    k.mat('plain', (.02, .02, .022)); k.box((.082, .012, .160), (.115, -.445, 1.10), (-28, 0, 0)); k.mat('plain', srgb('#cfe3f5'), .7); k.box((.070, .002, .146), (.115, -.4385, 1.103), (-28, 0, 0), skip='y-')
    for x in (-1, 1):
        with k.at(scale=(x, 1, 1)): k.mat(*BK); k.tube([(.205, -.455, 1.04), (.235, -.480, 1.17), (.275, -.480, 1.215)], .007, 5); R_ = [[(.300+.058*g*math.cos(a), y, 1.235+.038*g*math.sin(a)) for a in [2*math.pi*i/10 for i in range(10)]] for y, g in ((-.505, .55), (-.488, 1), (-.476, .97))]; k.loft([g[::-1] for g in R_], smooth=60); k.face(R_[0], smooth=0); k.mat('chrome', (.55, .62, .72)); k.face(R_[-1][::-1], smooth=0)
    # 짐받이와 배달통
    k.mat(*MT); [k.tube([(x*.12, .46, .775), (x*.13, .62, .860), (x*.13, .92, .865)], .011, 5) for x in (-1, 1)]; k.box((.34, .36, .018), (0, .76, .876)); z0 = .885; k.mat('fabric', srgb('#23262b')); k.box((.46, .47, .44), (0, .765, z0), bevel=.014, base=True); k.mat('plain', srgb('#d6e24a'), .10); k.box((.465, .475, .030), (0, .765, z0+.30), bevel=.0145, skip='z+ z-'); k.mat('plain', (.75, .77, .78), .05); k.box((.4645, .4745, .014), (0, .765, z0+.10), bevel=.0145, skip='z+ z-'); k.mat('fabric', (.012, .012, .013)); k.box((.47, .48, .016), (0, .765, z0+.372), skip='z+ z-')
    # 운전자
    P = pp.Pose(pel=(0, .175, .885), chest=(0, .100, 1.215), neck=(0, .062, 1.398), head=(0, .010, 1.545), look=(0, -4), sw=.172, L=[(.092, .140, .865), (.175, -.230, .735), (.150, -.170, .375)], R=[(-.092, .140, .865), (-.175, -.230, .735), (-.150, -.170, .375)], aL=[(.300, -.075, 1.120), (.285, -.345, 1.055)], aR=[(-.300, -.075, 1.120), (-.285, -.345, 1.055)], fL=(.10, -1, -.06), fR=(-.10, -1, -.06)); sk = pp.SKIN[0]
    pp.legs(k, P, 'fabric', srgb('#2a2d33'), (.084, .064, .056), n=460); [pp.shoe(k, a[2], f, srgb('#1a1a1c'), (.55, .54, .52), 80) for a, f in ((P.L, P.fL), (P.R, P.fR))]; pp.top(k, P, 'fabric', srgb('#33424f'), .825, .030, 760, cuffs=srgb('#1c232a'), seed=2, amp=.006); [pp.hand(k, a, (.02, .02, .022), True, 56) for a in (P.aL, P.aR)]
    q = sc([P.chest+V3(.2, .2, .2), P.pel-V3(.2, .2, .1)], .06, .0125); pp.torso(q, P, 1, 1, .030, False); vv = q.mesh(faces=None)[0]; pp.band(k, vv, 1.165, 1.205, .010, 'plain', srgb('#dfe4e6'), e=.10); k.mat('plain', (.03, .03, .032)); pp.helmet(k, P, srgb('#eceae4'))
    # 원경: 한 덩어리로 빚어 색만 나눈다
    k.part('lod'); q = Sculpt((-.42, -1.0, 0), (.42, 1.08, 1.76), .026); q.cone((0, -.60, .80), (0, -.40, .34), .15, .11, k=.05, tag=1); q.cone((0, -.40, .30), (0, .15, .30), .12, k=.05, tag=2); q.cone((0, .12, .52), (0, .78, .74), .14, .08, k=.05, tag=1); q.cone((0, .0, .78), (0, .45, .80), .11, k=.03, tag=2); q.cube((0, .765, 1.105), (.225, .23, .215), .03, .01, tag=5); q.cone((-.30, -.40, 1.04), (.30, -.40, 1.04), .03, k=.02, tag=2); q.cone((0, .30, .30), (0, .55, .34), .10, k=.04, tag=2)
    for a in (P.L, P.R): q.cone(a[0], a[1], .10, .075, k=.03, tag=3); q.cone(a[1], a[2]-V3(0, 0, .05), .075, .065, k=.03, tag=3)
    q.ball(P.chest, (.20, .15, .24), k=.05, tag=4); q.ball(P.pel, (.18, .14, .15), k=.05, tag=4); [(q.cone(a[0], a[1], .075, .065, k=.03, tag=4), q.cone(a[1], a[2], .06, .05, k=.03, tag=4)) for a in (P.aL, P.aR)]; q.ball(P.head+V3(0, .0, .02), (.13, .15, .14), k=.02, tag=6)
    V, F, t = q.mesh(faces=430, relax=1); C = {1: BODY, 2: BK, 3: ('fabric', srgb('#2a2d33')), 4: ('fabric', srgb('#33424f')), 5: ('fabric', srgb('#23262b')), 6: ('plain', srgb('#eceae4'))}
    for f in F: g = [int(t[i]) for i in f]; k.mat(*C.get(max(set(g), key=g.count), BK)); k.face([tuple(map(float, V[i])) for i in f], smooth=60)
    for y in (yf, yb):
        with k.at((0, y, r), (0, 90, 0)): k.mat('rubber'); k.lathe([(0, -.05), (r, -.05), (r, .05), (0, .05)], 10, smooth=20)
    k.mat(*HEAD); k.box((.22, .03, .05), (0, -.75, .81)); k.mat(*TAIL); k.box((.18, .03, .04), (0, .87, .765)); k.mat('plain', srgb('#d6e24a'), .10); k.box((.47, .48, .03), (0, .765, z0+.30), skip='z+ z-')
    k.meta = {'wheels': [], 'r': r, 'size': [.74, 1.95, 1.72]}; return k

CARS = {'taxi': taxi, 'sedan': sedan, 'suv': suv, 'bus': bus, 'truck': truck, 'scooter': scooter}
if __name__ == '__main__':
    for a in sys.argv[sys.argv.index('--')+1:]:
        k = CARS[a](); k.bakeall({'bus': 1.2, 'scooter': .45}.get(a, .7), ao=40); k.save()
