# 런보드 서울: 라이더와 롱보드. 관절 자리는 meta 에 적고, 게임이 점마다 뼈 가중치를 계산해 움직인다(param 이 옷 조각 번호)
# 좌표: 앞(나아가는 쪽) -Y, 몸은 -X 를 본다(왼발이 앞). 무릎을 반쯤 굽힌 자세로 빚어야 깊이 웅크려도 옷이 덜 찌그러진다
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
V3 = lambda *a: np.array(a, float); U = lambda v: np.asarray(v, float)/np.linalg.norm(v)
def ik(a, c, l1, l2, pole):
    d = c-a; L = min(np.linalg.norm(d), (l1+l2)*.999); u = d/np.linalg.norm(d); x = (l1*l1-l2*l2+L*L)/(2*L); h = math.sqrt(max(l1*l1-x*x, 0)); p = pole-u*np.dot(pole, u); return a+u*x+U(p)*h
DECK = .112
J = dict(pel=V3(.135, 0, .95), chest=V3(-.02, -.02, 1.20), neck=V3(-.09, -.035, 1.385), head=V3(-.135, -.06, 1.545),
         sL=V3(-.045, -.200, 1.335), sR=V3(-.045, .185, 1.335), eL=V3(-.10, -.42, 1.17), eR=V3(-.06, .41, 1.17), wL=V3(-.22, -.60, 1.06), wR=V3(-.18, .56, 1.02),
         hL=V3(.135, -.092, .925), hR=V3(.135, .092, .925), aL=V3(.055, -.285, DECK+.10), aR=V3(.055, .285, DECK+.10))
TH, SH = .435, .425; J['kL'] = ik(J['hL'], J['aL'], TH, SH, V3(-1, -.35, 0)); J['kR'] = ik(J['hR'], J['aR'], TH, SH, V3(-1, .25, 0))
FL, FR = U(V3(-.80, -.60, 0)), U(V3(-.995, -.10, 0)); SP = U(J['chest']-J['pel']); FRONT = U(np.cross(V3(0, 1, 0), SP)); FRONT = FRONT if FRONT[0] < 0 else -FRONT
TILT = math.degrees(math.atan2(SP[0], SP[2]))
NAVY, CREAM, PANT, WHITE, BLK, ORG = srgb('#1c2c4e'), srgb('#e6dcc6'), srgb('#5b6f8c'), srgb('#eceae4'), srgb('#17181a'), srgb('#d2601f')
def box_of(pts, pad): a = np.array(pts, float); return a.min(0)-pad, a.max(0)+pad
def put(k, S, faces, layer, tag, col, relax=2, smooth=70, paint=None):
    V, F, t = S.mesh(faces=faces, relax=relax); k.mat(layer, (1, 1, 1), 0, tag); c = np.tile(np.array(col, float), (len(V), 1)); 
    if paint is not None: c = paint(V, c)
    k.raw(V.tolist(), F, smooth=smooth, vcol=[tuple(x) for x in c])
def along(p, a, b): q = b-a; L = np.linalg.norm(q); return (p-a)@(q/L), L
def rings(a, m, b, amp, f, w=.16, seed=0.):
    """팔꿈치·무릎처럼 굽는 곳에 모이는 주름. 접히는 안쪽에서 깊다"""
    d1, d2 = U(m-a), U(b-m); n = U(d1+d2); inn = U((a+b)/2-m)
    def g(X, Y, Z):
        x, y, z = X-m[0], Y-m[1], Z-m[2]; t = x*n[0]+y*n[1]+z*n[2]; i = (x*inn[0]+y*inn[1]+z*inn[2])/.07; q = Y*23+X*17+seed
        return amp*np.exp(-(t/w)**2)*(.45+.55*np.clip(i, -.2, 1.2))*np.sin(t*f+np.sin(q)*1.1+seed)
    return g
def folds(a, f, s=0): return lambda X, Y, Z: a*(np.sin(f*Z+11*X+7*Y+s)*.6+np.sin(f*.57*Z-15*X+12*Y+s*2.3)*.4)

def body():
    k = Kit('rider'); P, C, N = J['pel'], J['chest'], J['neck']; rot = (0, TILT, 0)
    # ---- 과잠: 몸통과 소매를 한 덩어리로 이은 뒤 진동 둘레 평면에서 갈라야 이음선이 곧다
    lo, hi = box_of([P, C, N, J['sL'], J['sR'], J['eL'], J['eR'], J['wL'], J['wR']], .17); H = .0088; s = Sculpt(lo, hi, H); hem = P+SP*.005
    s.ball(C+V3(0, 0, .015)-FRONT*.004, (.130, .186, .205), k=.04, rot=rot); s.ball((P+C)/2-FRONT*.004, (.128, .170, .165), k=.07, rot=rot); s.ball(P+SP*.045, (.120, .157, .085), k=.05, rot=rot)
    for S0 in (J['sL'], J['sR']): s.cone(N-SP*.055, S0-V3(0, 0, .012), .068, .071, k=.05); s.ball(S0+V3(0, 0, -.014), (.073, .067, .075), k=.03)
    s.cone(N-SP*.06, N+U(J['head']-N)*.02, .078, .070, k=.03)
    s.warp(folds(.0030, 30, 1.2))
    def crease(X, Y, Z):   # 허리춤에서 접힌 주름
        t = (X-P[0])*SP[0]+(Y-P[1])*SP[1]+(Z-P[2])*SP[2]; return .0062*np.exp(-((t-.105)/.055)**2)*np.sin(t*95+np.sin(Y*19)*1.4+X*9)+.004*np.exp(-((t-.03)/.03)**2)*np.sin(Y*85)
    s.warp(crease); arms = []
    for tag, a, e, w, sg in ((2, J['sL'], J['eL'], J['wL'], -1), (3, J['sR'], J['eR'], J['wR'], 1)):
        q = Sculpt(lo, hi, H); d = U(w-e); u = U(e-a); q.cone(a-u*.03, e, .073, .0615, k=.03); q.cone(e, w-d*.035, .0625, .051, k=.035); q.warp(rings(a, e, w, .0085, 92, .10, 1.+tag)); q.warp(rings(a, e+d*.15, w+d*.1, .0045, 130, .07, 2.+tag)); q.warp(folds(.0022, 44, tag)); s._mix((slice(None),)*3, q.d, .040, 'add', 0)
        n = U(V3(0, sg, 0)*.80+u*.42); arms.append((tag, a, e, w, d, a-V3(0, sg, 0)*.040, n))
    full = s.d.copy(); XX = np.meshgrid(*[np.arange(full.shape[i], dtype=np.float32)*H+lo[i] for i in range(3)], indexing='ij', sparse=True)
    def region(a, e, c, n, w):                                                            # 소매가 차지하는 자리: 팔 둘레 안쪽이면서 진동 평면 바깥
        def seg(p, q0): q = q0-p; t = np.clip(sum((XX[i]-p[i])*q[i] for i in range(3))/(q@q), 0, 1); return np.sqrt(sum((XX[i]-p[i]-q[i]*t)**2 for i in range(3)))
        d = np.minimum(seg(a, e)-.106, seg(e, w+U(w-e)*.2)-.125); return np.maximum(d, -sum((XX[i]-c[i])*n[i] for i in range(3)))
    regs = {tag: region(a, e, c, n, w) for tag, a, e, w, d, c, n in arms}
    for g in regs.values(): s.d = np.maximum(s.d, -g-.005)
    s.cut(hem, -SP); put(k, s, 2300, 'fabric', 1, NAVY, 2, 70)
    G = [np.arange(full.shape[i])*H+lo[i] for i in range(3)]
    def at(q):      # 덩어리 겉면까지의 거리(가운데를 채워 읽는다)
        f = (np.asarray(q)-lo)/H; i = np.clip(np.floor(f).astype(int), 0, np.array(full.shape)-2); t = f-i; v = 0.
        for x in (0, 1):
            for y in (0, 1):
                for z in (0, 1): v = v+full[i[..., 0]+x, i[..., 1]+y, i[..., 2]+z]*(t[..., 0] if x else 1-t[..., 0])*(t[..., 1] if y else 1-t[..., 1])*(t[..., 2] if z else 1-t[..., 2])
        return v
    side = V3(0, 1, 0)
    def rim(t, off, m=44):
        c = P+SP*t; R = np.linspace(.04, .26, 160); out = []
        for i in range(m):
            th = 2*math.pi*i/m; dr = side*math.cos(th)-FRONT*math.sin(th); v = at(c+dr*R[:, None]); j = np.nonzero(v > 0)[0]; out.append(tuple(c+dr*((R[j[0]] if len(j) else .2)+off)))
        return out
    knit = tuple(np.array(NAVY)*.82)
    def bands(ring, T, cols, tag):
        for (t0, o0), (t1, o1), c in zip(T[:-1], T[1:], cols): k.mat('fabric', c, 0, tag); k.loft([ring(t0, o0), ring(t1, o1)], smooth=60)
    flip = lambda f: (lambda t, o: list(reversed(f(t, o))))
    ring = rim; R0 = ring(.01, 0); 
    if np.dot(np.cross(np.array(R0[1])-np.array(R0[0]), SP), np.array(R0[0])-P) < 0: ring = flip(rim)
    bands(ring, [(-.004, -.030), (-.006, -.004), (.004, .0035), (.017, .005), (.026, .0055), (.034, .0055), (.043, .005), (.058, .004), (.066, -.004)], [knit, knit, knit, CREAM, knit, CREAM, knit, knit], 1)
    # ---- 소매: 크림색 가죽, 손목은 시보리
    for tag, a, e, w, d, c, n in arms:
        s.d = np.maximum(full-.0026, regs[tag]); s.cut(w-d*.043, d, .008); put(k, s, 1050, 'plain', tag, CREAM, 2, 75)
        T0 = U(np.cross(d, V3(0, 0, 1))); B0 = np.cross(d, T0)
        def wr(t, r, w=w, d=d, T0=T0, B0=B0): return [tuple(w+d*t+(T0*math.cos(x)+B0*math.sin(x))*r) for x in np.linspace(0, 2*math.pi, 21)[:-1]]
        bands(wr, [(-.050, .040), (-.044, .0490), (-.028, .0485), (-.020, .0480), (-.010, .0472), (-.002, .0465), (.008, .0452), (.018, .0438), (.021, .0380)], [knit, knit, CREAM, knit, CREAM, knit, knit, knit], tag)
    # ---- 깃
    ax = U(J['head']-N); T = U(np.cross(ax, V3(0, 1, 0))); B = np.cross(ax, T); rr = [(.079, -.018), (.090, .004), (.091, .026), (.082, .046), (.070, .047), (.064, .028)]
    for j, (r0, r1) in enumerate(zip(rr[:-1], rr[1:])):
        k.mat('fabric', CREAM if j == 2 else tuple(np.array(NAVY)*.82), 0, 1); k.loft([[tuple(N+ax*z+(T*math.cos(t)*1.04+B*math.sin(t))*r) for t in np.linspace(0, 2*math.pi, 25)[:-1]] for r, z in (r0, r1)], smooth=70)
    s = Sculpt(*box_of([N, J['head']], .10), .009); s.cone(N-ax*.03, J['head']-ax*.02, .066, .064, k=0); put(k, s, 220, 'fabric', 10, BLK)
    # ---- 바지: 넉넉한 통, 발목에 주름이 쌓인다
    s = Sculpt(*box_of([P+V3(0, 0, .04), J['hL'], J['hR'], J['kL'], J['kR'], J['aL'], J['aR']], .15), .0105); s.ball(P+V3(.006, 0, -.02), (.123, .156, .115), k=.03, rot=(0, TILT*.5, 0))
    for h, q, a in ((J['hL'], J['kL'], J['aL']), (J['hR'], J['kR'], J['aR'])):
        d = U(a-q); s.cone(h+V3(.012, 0, -.005), q, .097, .0735, k=.045); s.ball(h+V3(.040, 0, -.03), (.088, .082, .108), k=.045); s.cone(q, a-d*.005, .0745, .0655, k=.035)
    for i, (h, q, a) in enumerate(((J['hL'], J['kL'], J['aL']), (J['hR'], J['kR'], J['aR']))):
        d = U(a-q); s.warp(rings(h, q, a, .0068, 88, .10, 1.7+i)); an = a-d*.06
        s.warp(lambda X, Y, Z, an=an, d=d, i=i: .0075*np.exp(-(((X-an[0])*d[0]+(Y-an[1])*d[1]+(Z-an[2])*d[2])/.075)**2)*np.exp(-(((X-an[0])**2+(Y-an[1])**2)/.03))*np.sin(((X-an[0])*d[0]+(Y-an[1])*d[1]+(Z-an[2])*d[2])*105+np.sin(X*31+Y*27+i)*1.5))
    s.warp(folds(.0030, 34, 3.1)); s.cut(P+SP*.05, SP)
    for a, q in ((J['aL'], J['kL']), (J['aR'], J['kR'])): d = U(a-q); g = Sculpt.__new__(Sculpt)
    zc = DECK+.082; s.cut(V3(0, 0, zc), (0, 0, -1), .003)
    def seam(V, c):
        for h, q, a in ((J['hL'], J['kL'], J['aL']), (J['hR'], J['kR'], J['aR'])):
            pass
        m = V[:, 2] < zc+.014; c[m] *= .86; return c
    put(k, s, 2900, 'fabric', 4, PANT, 2, 70, seam)
    # 무릎 보호대
    for tag, h, q, a in ((11, J['hL'], J['kL'], J['aL']), (12, J['hR'], J['kR'], J['aR'])):
        out = U(q-(h+a)/2); ax = U(a-h); s = Sculpt(*box_of([q], .19), .008); c = q+out*.052; s.ball(c, (.075, .075, .095), k=0, rot=(0, math.degrees(math.atan2(ax[0], ax[2])), 0)); s.ball(c+out*.020, (.052, .052, .066), k=.012, rot=(0, math.degrees(math.atan2(ax[0], ax[2])), 0)); s.cut(q+out*.040, -out, .006)
        put(k, s, 260, 'rubber', tag, (1.4, 1.4, 1.45), 1, 60)
    # ---- 신발
    for tag, a, f in ((5, J['aL'], FL), (6, J['aR'], FR)):
        sd = np.cross(f, V3(0, 0, 1)); g = V3(a[0], a[1], DECK)-f*.075; toe = g+f*.285; s = Sculpt(*box_of([g, toe, a+V3(0, 0, .03)], .07), .0058); up = V3(0, 0, 1)
        s.cone(g+f*.045+up*.052, toe-f*.055+up*.044, .049, .050, k=.02); s.ball(toe-f*.060+up*.034, (.060, .054, .040), k=.02); s.cone(g+f*.045+up*.05, a+up*.015, .050, .050, k=.025); s.cone(a+f*.02+up*.0, toe-f*.13+up*.050, .044, .040, k=.03); s.cut(g+up*.024, -up)
        def lace(V, c, g=g, f=f, sd=sd): t = (V-g)@f; w = np.abs((V-g)@sd); z = V[:, 2]-DECK; m = (t > .10) & (t < .195) & (w < .020) & (z > .062); c[m] = np.array(WHITE)*(.55+.45*(np.sin(t[m]*300) > 0))[:, None]; q = (t < .055) & (z > .062); c[q] = np.array(ORG)*.9; return c
        put(k, s, 620, 'plain', tag, WHITE, 1, 65, lace)
        out = []; n = 22
        for i in range(n): t = i/n*2*math.pi; x = .1425+.1475*math.cos(t); wd = .043+.010*math.sin(min(max((x-.10)/.15, 0), 1)*math.pi); wd *= (1-abs(math.cos(t))**7)**.5+.0; out.append((x, math.copysign(max(abs(math.sin(t))**.6, .0)*wd*1.02, math.sin(t))))
        for z0, z1, c, g1 in ((.0, .008, srgb('#a8713c'), 1.0), (.008, .029, srgb('#f0ece2'), 1.03)):
            R = [[tuple(g+f*(.1425+(x-.1425)*q)+sd*y*q+up*z) for x, y in out] for z, q in ((z0, g1), (z1, g1*.985))]; k.mat('plain', c, 0, tag)
            if np.dot(np.cross(np.array(R[0][1])-np.array(R[0][0]), up), np.array(R[0][0])-(g+f*.1425)) < 0: R = [list(reversed(r)) for r in R]
            k.loft(R, smooth=50, caps=True)
    # ---- 장갑: 손바닥에 미끄럼판
    for tag, e, w, sg in ((7, J['eL'], J['wL'], -1), (8, J['eR'], J['wR'], 1)):
        d = U(w-e); pn = U(V3(.12, 0, -1)-d*np.dot(V3(.12, 0, -1), d)); sd = np.cross(d, pn); s = Sculpt(*box_of([w-d*.02, w+d*.21], .08), .0058); s.cone(w-d*.012, w+d*.04, .038, .040, k=.0); 
        s.ball(w+d*.068, (.052, .052, .052), k=.02); pl = w+d*.075
        for i in range(4):
            y = (i-1.5)*.0215; b = pl+d*.026+sd*y; m = b+d*(.050-abs(i-1.4)*.005)+pn*.006; t = m+d*.024+pn*.024; s.cone(b, m, .0135, .0122, k=.010); s.cone(m, t, .0122, .0105, k=.006)
        th = pl-d*.03+sd*.036*(1 if tag == 7 else -1); s.cone(th, th+d*.045+sd*.022*(1 if tag == 7 else -1)+pn*.012, .0165, .0125, k=.014); s.cut(pl-pn*.030, -pn, .012); put(k, s, 520, 'rubber', tag, (1.5, 1.5, 1.6), 1, 65)
        c = pl+pn*.030; k.mat('plain', ORG, 0, tag); n = 16; A = lambda r, z: [tuple(c+(d*math.cos(t)+sd*math.sin(t))*r+pn*z) for t in np.linspace(0, 2*math.pi, n+1)[:-1]]; R = [A(.036, -.006), A(.037, .012), A(.033, .017), A(.001, .017)]; 
        if np.dot(np.cross(np.array(R[0][1])-np.array(R[0][0]), pn), np.array(R[0][0])-c) < 0: R = [list(reversed(r)) for r in R]
        k.loft(R, smooth=40)
    # ---- 등판 글자 자리: 겉옷 면을 따라 얇은 판을 띄운다
    p = np.array(k.cur.p).reshape(-1, 3); nf = k.cur.fs; from mathutils.bvhtree import BVHTree; V = [tuple(x) for x in p]; F = []; i = 0
    for n, t in zip(nf, k.cur.fp):
        if t == 1: F.append(tuple(range(i, i+n)))
        i += n
    bvh = BVHTree.FromPolygons(V, F)
    def cast(y, t, sgn, off): o = C+V3(0, y, 0)+SP*t-FRONT*.5*sgn; h = bvh.ray_cast(Vector(o), Vector(FRONT*sgn), 1.); q = np.array(h[0]) if h[0] is not None else o+FRONT*sgn*.36; return tuple(q-FRONT*sgn*off)
    k.part('patch'); k.mat('sign', (1, 1, 1), 0, 1); W, H0, H1 = .146, -.118, .082; NU, NV = 14, 9
    k.surf(lambda a, b: cast(-W+2*W*a, H0+(H1-H0)*b, 1, .0035), NU, NV, uv=lambda a, b: (a, b), smooth=80)
    k.part('chest'); k.mat('sign', (1, 1, 1), 0, 1); k.surf(lambda a, b: cast(-.035-.085*a, -.005+.085*b, -1, .0035), 5, 5, uv=lambda a, b: (a, b), smooth=80)
    k.meta = {'joints': {a: [round(float(x), 5) for x in b] for a, b in J.items()}, 'FL': FL.tolist(), 'FR': FR.tolist(), 'deck': DECK}
    return k

def helmet(k):
    """머리 뼈에 붙는 헬멧. 원점은 머리 중심, 앞은 -Y"""
    k.part('helmet'); D = math.radians; rx, ry, rz = .127, .152, .136
    def P(th, ph, off=0.):
        c, s = math.cos(ph), math.sin(ph); fr = max(0, math.cos(th)); lo = max(0, -s)
        x = (rx+off)*abs(c)**.92*math.sin(th)*(1-.16*lo*lo*fr); y = -(ry+off)*abs(c)**.92*math.cos(th); y -= fr*fr*lo*.052; z = (rz+off)*s+(0 if s > 0 else -.012*lo)
        if math.cos(th) < 0: y *= 1.0-.10*lo; z += .012*lo                               # 뒤통수 아래는 들린다
        return (x, y, z)
    ph0 = lambda th: D(-66+9*(1-math.cos(th))/2)
    def shell(a, b): th = 2*math.pi*a; return P(th, ph0(th)+(D(90)-ph0(th))*b)
    k.mat('paint', ORG, 0, 9); k.surf(shell, 44, 22, smooth=70)
    # 가운데 줄
    k.mat('paint', CREAM, 0, 9); k.surf(lambda a, b: (lambda t: (lambda q: (q[0]+(a-.5)*.034, q[1], q[2]))(P(math.pi if t < .5 else 0., D(-50+280*min(t, .5)) if t < .5 else D(90-(t-.5)*2*52), .0022)))(b), 2, 26, smooth=70)
    # 바이저: 이마부터 턱까지 덮는 어두운 유리와 고무 테
    top = lambda u: D(37-13*abs(u)**2.2); bot = lambda u: D(-33+20*abs(u)**2.6)
    vz = lambda a, b, o=.005: (lambda u: P(u*D(88), bot(u)+(top(u)-bot(u))*b, o+.0045*(1-u*u)*math.sin(math.pi*b)**.5))(2*a-1)
    k.mat('autoglass', (1, 1, 1), 0, 9); k.surf(vz, 26, 12, smooth=80)
    k.mat('rubber', (1, 1, 1), 0, 9); k.tube([vz(i/26, 0, .004) for i in range(27)]+[vz(1-i/26, 1, .004) for i in range(27)], .0055, n=5, closed=True)
    for x in (-1, 1): q = P(x*D(93), D(4), .004); k.cyl(.017, .010, loc=(q[0]-(.004 if x > 0 else .006), q[1], q[2]), n=12, axis='x', smooth=30)
    # 턱의 숨구멍, 목 둘레
    for x in (-.034, 0, .034): q = P(math.atan2(x, .15), D(-45), .001); k.box((.022, .010, .007), (q[0], q[1], q[2]), bevel=.002)
    ring = [P(2*math.pi*i/28, ph0(2*math.pi*i/28)) for i in range(28)]; R = [[(x*q, y*q+(.012 if q < .9 else 0), z+o) for x, y, z in ring] for q, o in ((1.012, .010), (1.02, -.006), (.93, -.020), (.74, -.012), (.70, .03))]; k.loft([list(reversed(r)) for r in R], smooth=70)
    return k

def board(k):
    k.part('deck'); L, W = .505, .127
    hw = lambda t: W*(1-abs(t)**5.5)**.5*(1-.10*abs(t)**2)*(1-.06*(1-t*t)); cam = lambda t: DECK-.012+.028*max(0, abs(t)-.80)/.2*(1 if t > 0 else .55)-.006*(1-t*t)
    N = 40; TS = [math.sin((i/N-.5)*math.pi)*.9995 for i in range(N+1)]; Q = (-1, -.72, -.36, 0, .36, .72, 1); con = lambda q: .011*max(0, (abs(q)-.35)/.65)**1.6
    top = lambda t, q: (q*hw(t), t*L, cam(t)+.012+con(q)); bt = lambda t, q: (q*hw(t)*.985, t*L, cam(t)+con(q))
    wood, wood2 = srgb('#b98a55'), srgb('#8a5a30')
    for a, b in zip(TS[:-1], TS[1:]):
        for q, r in zip(Q[:-1], Q[1:]):
            k.mat('concrete', srgb('#2a2a2c')); k.face([top(a, q), top(a, r), top(b, r), top(b, q)], smooth=50)
            c = ORG if abs((a+b)/2+.06) < .05 or abs((a+b)/2-.10) < .02 else CREAM if abs((a+b)/2-.04) < .035 else wood; k.mat('paint', c); k.face([bt(a, r), bt(a, q), bt(b, q), bt(b, r)], smooth=50)
        for q in (-1, 1):
            for i in range(3):
                z = lambda t, f: tuple(np.array(bt(t, q))*(1-f)+np.array(top(t, q))*f); f0, f1 = i/3, (i+1)/3; F = [z(a, f0), z(b, f0), z(b, f1), z(a, f1)]; k.mat('plain', wood2 if i == 1 else wood); k.face(F if q < 0 else F[::-1], smooth=30)
    k.mat('metal', srgb('#c9ccd0'))
    for y in (-.335, .335):
        for x in (-.021, .021):
            for d in (-.027, .027): k.cyl(.0042, .0025, loc=(x, y+d, DECK-.0065+.006), n=8)
    # 트럭: 원점은 굴대 가운데. 앞뒤로 같은 것을 돌려 쓴다
    k.part('truck'); k.mat('metal', srgb('#aeb2b8')); z0 = DECK-.012-.0065-.04; k.box((.058, .082, .007), (0, 0, z0-.004), bevel=.002); k.box((.040, .05, .016), (0, .004, z0-.016), bevel=.004)
    k.mat('plain', srgb('#d2601f')); k.cyl(.0125, .020, loc=(0, -.008, z0-.040), n=12); k.mat('metal', srgb('#aeb2b8'))
    k.tube([(-.070, 0, 0), (-.045, 0, .004), (-.018, -.002, .012), (.018, -.002, .012), (.045, 0, .004), (.070, 0, 0)], .0135, n=8); k.box((.034, .046, .018), (0, .006, .014), bevel=.005); k.mat('metal', srgb('#6c7076')); k.cyl(.0045, .262, loc=(-.131, 0, 0), n=6, axis='x')
    # 바퀴: 원점은 가운데, 굴대는 X
    k.part('wheel'); k.mat('plain', srgb('#e0671c')); pr = [(.012, -.0255), (.030, -.0255), (.0365, -.021), (.0400, -.014), (.0405, 0), (.0400, .014), (.0365, .021), (.030, .0255), (.012, .0255)]
    k.push((0, 0, 0), (0, 90, 0)); k.lathe(pr, n=22, smooth=50); k.mat('metal', srgb('#d6d8da')); [k.cyl(.0135, .001, loc=(0, 0, z), n=12) for z in (.0245,)]; k.push((0, 0, 0), (180, 0, 0)); k.cyl(.0135, .001, loc=(0, 0, .0245), n=12); k.pop(); k.pop()
    k.meta['wheels'] = [[-.105, -.335, .04], [.105, -.335, .04], [-.105, .335, .04], [.105, .335, .04]]; return k

k = body(); helmet(k); board(k)
if '--quick' in sys.argv: k.bake(ao=12, reach=.5, ground=False)
else:
    # 헬멧, 판, 트럭, 바퀴는 원점이 저마다 달라 따로 굽는다
    R = {}; [(k.bake(ao=40, reach=.45, ground=False, only=o), R.update(k.res)) for o in (['main'], ['patch'], ['chest'], ['helmet'], ['deck'], ['truck'], ['wheel'])]; k.res = R
k.save()
if '--view' in sys.argv:
    D = os.path.join(__import__('tempfile').gettempdir(), 'runboard-seoul', 'rider', ''); os.makedirs(D, exist_ok=True)
    r = {a: list(b) for a, b in k.res.items()}; h = J['head']; yaw = math.radians(-62); c, s = math.cos(yaw), math.sin(yaw)
    p = r['helmet'][0]; q = p.copy(); q[:, 0] = c*p[:, 0]-s*p[:, 1]; q[:, 1] = s*p[:, 0]+c*p[:, 1]; r['helmet'][0] = q+h; n = r['helmet'][1]; m = n.copy(); m[:, 0] = c*n[:, 0]-s*n[:, 1]; m[:, 1] = s*n[:, 0]+c*n[:, 1]; r['helmet'][1] = m
    t = [list(r['truck']), list(r['truck'])]; t[0][0] = r['truck'][0]+V3(0, -.335, .04); t[1][0] = r['truck'][0]*V3(-1, -1, 1)+V3(0, .335, .04); t[1][1] = r['truck'][1]*V3(-1, -1, 1); del r['truck']; r['t0'], r['t1'] = t
    for i, w in enumerate(k.meta['wheels']): a = list(r['wheel']); a[0] = r['wheel'][0]+V3(*w); r[f'w{i}'] = a
    del r['wheel']; k.res = {a: tuple(b) for a, b in r.items()}; a = (-.0, 0, .85)
    k.preview(D+'a.png', [((.9, 3.0, 1.5), a), ((3.1, .3, 1.4), a), ((-2.8, -1.4, 1.2), a)], size=(620, 760), lens=52)
    k.preview(D+'b.png', [((.35, 1.0, 1.75), (-.1, -.05, 1.35)), ((-.75, -.75, 1.6), (-.13, -.06, 1.5)), ((-.9, -.55, .7), (0, -.1, .2))], size=(620, 620), lens=50)
