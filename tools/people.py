# 런보드 서울: 보행자. people.mesh 에 part 로 담는다
# 실행: Blender -b --factory-startup -P tools/people.py -- [이름 ...]   (이름을 주면 그 part 만 시험 파일로 굽는다)
# 옷·머리·살을 따로 빚어(SDF) 겹친다. 그래야 옷단과 소맷부리가 또렷하고 실루엣이 옷처럼 보인다.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
V3 = lambda *a: np.array(a, float)
SKIN = [srgb('#c99a7c'), srgb('#d6a98c'), srgb('#b98766')]; HAIR = [srgb('#17120f'), srgb('#2a1c14'), srgb('#3d2a1c'), srgb('#8d8a86')]

def put(k, S, faces, layer, col, relax=2, smooth=75, e=0, shade=None):
    V, F, t = S.mesh(faces=faces, relax=relax); k.mat(layer, col, e); k.raw(V.tolist(), F, smooth=smooth, vcol=None if shade is None else [(float(x),)*3 for x in shade(V)])
def sc(pts, pad=.09, h=.012):
    a = np.array(pts, float); return Sculpt(a.min(0)-pad, a.max(0)+pad, h)
def folds(a, f=38, seed=0):
    """옷 주름: 비스듬한 물결 두 겹"""
    return lambda X, Y, Z: a*(np.sin(f*Z+9*X+6*Y+seed)*.6+np.sin(f*.6*Z-14*X+11*Y+seed*2.1)*.4)

class Pose:
    """관절 위치(키 1.72 m 기준). 앞은 -Y, L 은 +X 쪽"""
    def __init__(s, pel=(0, 0, .93), chest=(0, -.012, 1.27), neck=(0, -.005, 1.455), head=(0, -.03, 1.605), look=(0, 0), sw=.170, L=None, R=None, aL=None, aR=None, fL=(0, -1, 0), fR=(0, -1, 0)):
        s.pel, s.chest, s.neck, s.head, s.look, s.sw = V3(*pel), V3(*chest), V3(*neck), V3(*head), look, sw
        p = s.pel; s.L = [V3(*q) for q in (L or [(p[0]+.092, p[1], p[2]-.03), (p[0]+.10, p[1]-.015, .49), (p[0]+.10, p[1]+.02, .09)])]; s.R = [V3(*q) for q in (R or [(p[0]-.092, p[1], p[2]-.03), (p[0]-.10, p[1]-.015, .49), (p[0]-.10, p[1]+.02, .09)])]
        c = s.chest; s.sL, s.sR = V3(c[0]+sw, c[1]+.015, c[2]+.112), V3(c[0]-sw, c[1]+.015, c[2]+.112)
        s.aL = [s.sL]+[V3(*q) for q in (aL or [(c[0]+.245, c[1]+.045, 1.13), (c[0]+.235, c[1]-.03, .885)])]; s.aR = [s.sR]+[V3(*q) for q in (aR or [(c[0]-.245, c[1]+.045, 1.13), (c[0]-.235, c[1]-.03, .885)])]
        s.fL, s.fR = V3(*fL), V3(*fR)
STAND = dict()
WALK = dict(L=[(.09, -.01, .90), (.095, -.185, .515), (.085, -.285, .115)], R=[(-.09, .01, .90), (-.092, .035, .485), (-.085, .315, .185)], aL=[(.252, .125, 1.155), (.262, .085, .905)], aR=[(-.245, -.075, 1.14), (-.215, -.255, .985)], fL=(.05, -1, .30), fR=(-.03, -.80, -.62), chest=(0, -.025, 1.268), neck=(0, -.03, 1.452), head=(0, -.062, 1.602))
WALK2 = dict(L=[(.09, .01, .90), (.095, .03, .485), (.082, .285, .175)], R=[(-.09, -.01, .90), (-.092, -.165, .51), (-.078, -.25, .112)], aL=[(.245, -.06, 1.145), (.215, -.235, .975)], aR=[(-.25, .115, 1.155), (-.258, .085, .905)], fL=(.03, -.82, -.60), fR=(-.05, -1, .26), chest=(0, -.022, 1.268), neck=(0, -.026, 1.452), head=(0, -.055, 1.602))

def torso(S, P, w=1., d=1., g=0., fem=False, low=True):
    """몸통 덩어리. g = 옷 두께"""
    c, p = P.chest, P.pel; m = (c+p)/2; q = p-c; tilt = math.degrees(math.atan2(-(c[1]-p[1]), c[2]-p[2]))*-1
    r = (-tilt, 0, 0) if abs(q[2]) > .05 else (0, 0, 0); r = (math.degrees(math.atan2(c[1]-p[1], c[2]-p[2]))*-1, 0, 0)
    S.ball(c+V3(0, .005, .01), ((.150 if fem else .165)*w+g, (.098 if fem else .108)*d+g, .175+g), k=.05, rot=r); [S.cone(P.neck+V3(x*.030, .006, -.050), q-V3(x*.010, 0, .004), .050+g*.8, .042+g*.8, k=.045) for x, q in ((1, P.sL), (-1, P.sR))]; S.cone(c+V3(0, .0, .12), P.neck-V3(0, 0, .02), .085+g, .055+g*.6, k=.05)
    S.ball(m, ((.118 if fem else .140)*w+g, (.086 if fem else .098)*d+g, .16+g), k=.06, rot=r)
    if fem: [S.ball(c+V3(x, -.075*d-g*.5, .012), (.062+g*.3, .050+g*.3, .062), k=.035) for x in (-.066, .066)]
    if low: S.ball(p+V3(0, .01, 0), ((.172 if fem else .160)*w+g, (.118 if fem else .108)*d+g, .14+g), k=.06, rot=r)
def arm(S, a, r=(.052, .044, .034), g=.012, k=.03): S.cone(a[0], a[1], r[0]+g, r[1]+g, k=k); S.cone(a[1], a[2], r[1]+g, r[2]+g, k=.02)

def hand(k, a, skin, grip=False, n=64):
    """손: 손바닥과 손가락 덩어리, 엄지"""
    w = a[2]; d = a[2]-a[1]; d = d/np.linalg.norm(d); s = sc([w, w+d*.17], .05, .008); up = np.cross(d, V3(1, 0, 0)); up /= np.linalg.norm(up)+1e-9
    if grip: s.ball(w+d*.055, (.036, .040, .042), k=.01); s.cone(w-d*.03, w+d*.03, .025, .028, k=.02)
    else: s.cone(w-d*.03, w+d*.075, .025, .034, k=.02, flat=((1, 0, 0), .55)); s.cone(w+d*.075, w+d*.150, .030, .018, k=.02, flat=((1, 0, 0), .55)); s.cone(w+d*.03, w+d*.095-up*.030, .013, .010, k=.012)
    put(k, s, n, 'plain', skin, 1)
def shoe(k, ank, f, col, sole=(.75, .74, .72), n=90, boot=False, heel=0):
    f = f/np.linalg.norm(f); side = np.cross(f, V3(0, 0, 1)); side /= np.linalg.norm(side); u = np.cross(side, f); h = ank-u*.058-f*.045; t = h+f*.20
    s = sc([h, t, ank+V3(0, 0, .06)], .07, .009); s.cone(h+u*.012, t+u*.004-f*.02, .040, .036, k=.02); s.ball(t-f*.03+u*.006, (.044, .056, .034), k=.02); s.cone(h+u*.02, ank+V3(0, 0, .05 if boot else .02), .040, .043 if boot else .038, k=.02); s.cut(h-u*.030, -u); put(k, s, n, 'plain', col, 1)
    c = (h+t)/2-u*.030; M = Matrix((side, f, u)).transposed(); k.mat('plain', sole); q = [c+side*x*w+f*y for x, y, w in ((-1, -.112, .026), (1, -.112, .026), (1, .0, .031), (1, .075, .037), (.5, .122, .037), (-.5, .122, .037), (-1, .075, .037), (-1, .0, .031))]; lo = [p-u*.006 for p in q]; hi = [p+u*.016 for p in q]
    if np.dot(np.cross(q[1]-q[0], q[2]-q[1]), u) < 0: lo.reverse(); hi.reverse()
    k.loft([lo, hi], smooth=40)

def head(k, P, skin, hair, style='short', fem=False, n=300, face=True, hat=None):
    yaw, pit = P.look; c = P.head
    with k.at(tuple(c), (pit, 0, yaw)):
        s = Sculpt((-.12, -.15, -.20), (.12, .13, .15), .0075); w = .94 if fem else 1.
        s.ball((0, .012, .035), (.076*w, .094, .088), k=0); s.ball((0, -.012, -.035), (.060*w, .074, .078), k=.045); s.ball((0, -.048, -.082), (.030*w, .030, .026), k=.035); s.cone((0, .02, -.06), (0, .035, -.16), .050*w, .054*w, k=.03)
        s.cone((0, -.086, .008), (0, -.103, -.024), .008, .013, k=.012); [s.ball((x*.032, -.092, .012), (.018, .012, .011), k=.012, op='cut') for x in (-1, 1)]; [s.ball((x*.074*w, .008, -.008), (.010, .018, .028), k=.008) for x in (-1, 1)]; s.ball((0, -.080, -.052), (.022, .014, .010), k=.012)
        lip = lambda V: np.where((np.abs(V[:, 2]+.052) < .011) & (np.abs(V[:, 0]) < .026) & (V[:, 1] < -.066), .72, 1.)
        put(k, s, n, 'plain', skin, 1, shade=lip)
        if face:                                                                       # 눈과 눈썹
            for x in (-1, 1):
                k.mat('plain', (.018, .013, .011)); k.face([(x*.020, -.0905, .008), (x*.044, -.0815, .008), (x*.043, -.0820, .0145), (x*.022, -.0905, .0165)][::x], smooth=0); k.mat('plain', tuple(a*.9+.02 for a in hair)); k.face([(x*.016, -.0985, .031), (x*.049, -.0865, .031), (x*.050, -.0845, .036), (x*.016, -.0975, .038)][::x], smooth=0)
        if style is None: return
        s = Sculpt((-.16, -.16, -.42), (.16, .20, .20), .0085); s.ball((0, .016, .040), (.084*w, .102, .092), k=0)
        plane = lambda y0, z0, y1, z1: s.cut((0, y0, z0), (0, z1-z0, -(y1-y0)), .012)
        if style == 'short': s.ball((0, .020, .062), (.074*w, .086, .090), k=.03); s.cone((.040, -.062, .100), (-.052, -.066, .078), .024, .017, k=.022); s.cone((.045, -.055, .095), (.072, -.030, .040), .020, .012, k=.02); [s.cone((x*.076, -.012, .03), (x*.076, -.008, -.018), .010, .006, k=.012) for x in (-1, 1)]; plane(-.088, .060, .060, -.070); s.warp(lambda X, Y, Z: .004*np.sin(75*X+40*Y)+.003*np.sin(60*Z-45*X))
        elif style == 'perm':
            for i in range(26): a = i*2.4; z = .13-.18*(i/26); r = .082+.02*math.sin(math.pi*i/26); s.ball((r*math.cos(a), .02+r*1.1*math.sin(a), z), .036, k=.02)
            plane(-.070, .070, .070, -.090)
        else:
            plane(-.078, .085, .010, -.10); [s.cone((x*.024, -.066, .082), (x*.078, -.040, .015), .019, .013, k=.03) for x in (-1, 1)]
            if style == 'bob': [s.cone((x*.074, .010, .04), (x*.082, .005, -.105), .034, .026, k=.03) for x in (-1, 1)]; s.cone((-.05, .062, .0), (-.055, .066, -.105), .044, .034, k=.04); s.cone((.05, .062, .0), (.055, .066, -.105), .044, .034, k=.04)
            elif style == 'long': [s.cone((x*.074, .018, .04), (x*.090, .016, -.13), .032, .032, k=.03) for x in (-1, 1)]; [s.cone((x*.07, .040, -.10), (x*.085, .062, -.27), .040, .022, k=.03) for x in (-1, 1)]; s.cone((0, .065, .0), (0, .098, -.29), .066, .040, k=.05, flat=((0, 1, 0), .6))
            elif style == 'pony': s.ball((0, .115, .062), (.032, .030, .030), k=.02); s.cone((0, .135, .050), (0, .165, -.06), .034, .036, k=.02); s.cone((0, .165, -.06), (0, .140, -.19), .036, .012, k=.02)
            elif style == 'bun': s.ball((0, .098, -.030), (.040, .034, .036), k=.015)
            elif style == 'braid': s.cone((0, .075, -.02), (0, .098, -.14), .036, .030, k=.03); s.cone((0, .098, -.14), (0, .112, -.40), .028, .016, k=.02)
            s.warp(lambda X, Y, Z: .0035*np.sin(95*X+20*Y)+.003*np.sin(70*Y+30*Z))
        put(k, s, 330 if style in ('long', 'perm', 'braid', 'bob') else 230, 'plain', hair, 1)

def legs(k, P, layer, col, r=(.082, .058, .046), g=.012, n=430, cuff=.13, fem=False):
    """바지. cuff = 발목에서 옷단까지"""
    s = sc([*P.L, *P.R, P.pel+V3(.17, .1, .12), P.pel-V3(.17, .1, 0)], .10, .012); s.ball(P.pel+V3(0, .008, -.005), ((.168 if fem else .158)+g, .110+g, .125+g), k=.03)
    for a in (P.L, P.R):
        d = a[2]-a[1]; d /= np.linalg.norm(d); e = a[2]+d*(.05-cuff+.08); s.cone(a[0]+V3(0, .012, -.01), a[1], r[0]+g, r[1]+g, k=.035); s.ball(a[0]+V3(0, .036, -.01), (.080+g, .072+g, .10), k=.04); s.cone(a[1], e, r[1]+g, r[2]+g, k=.02)
    s.warp(folds(.0040, 42, 1)); s.cut(P.pel+V3(0, 0, .125), (0, 0, 1)); put(k, s, n, layer, col)
def bare_legs(k, P, col, n=170):
    s = sc([*P.L, *P.R], .10, .011)
    for a in (P.L, P.R): s.cone(a[0], a[1], .075, .050, k=.02); s.cone(a[1], a[1]*.55+a[2]*.45+V3(0, .012, 0), .048, .050, k=.02); s.cone(a[1]*.55+a[2]*.45+V3(0, .012, 0), a[2], .048, .032, k=.02)
    put(k, s, n, 'plain', col)
def skirt(k, P, col, z1, r1, layer='fabric', n=26, m=5, pleat=.05, z0=None, r0=.150, sway=0.):
    """치마: 허리에서 밑단으로 퍼지는 주름치마"""
    p = P.pel; z0 = p[2]+.10 if z0 is None else z0; ly, ry = P.L[1][1], P.R[1][1]; cy = p[1]+.012
    def leg(a, z):                                                                       # 높이 z 에서 다리 중심과 굵기
        u, v = (a[0], a[1]) if z > a[1][2] else (a[1], a[2]); h = min(1, max(0, (z-u[2])/(v[2]-u[2]))); r = (.082, .062) if z > a[1][2] else (.062, .048); return u[0]+(v[0]-u[0])*h-p[0], u[1]+(v[1]-u[1])*h-cy, r[0]+(r[1]-r[0])*h
    def f(a, b, q0=1.):
        t = 2*math.pi*a; r = (r0+(r1-r0)*b**.8)*q0; q = 1+pleat*b*math.cos(9*t+.6*math.sin(3*t)); y = r*.80*math.sin(t)*q; w = b*b*sway; y += w*((ly if math.cos(t) > 0 else ry)*abs(math.cos(t))*.5); x = r*math.cos(t)*q; z = z0+(z1-z0)*b
        R, A = math.hypot(x, y), math.atan2(y, x)
        for c in ([leg(l, z-.03) for l in (P.L, P.R)] if sway else ()):                  # 내디딘 다리를 치마가 감싸며 부푼다
            d = A-math.atan2(c[1], c[0]); e = math.cos(d); R = max(R, (math.hypot(c[0], c[1])+c[2]+.020)*q0*max(0, e)**.55*min(1, b*3))
        return (p[0]+R*math.cos(A), cy+R*math.sin(A), z+.012*b*math.cos(9*t))
    k.mat(layer, col); k.surf(lambda a, b: f(a, 1-b), n, m, smooth=60); k.mat(layer, tuple(c*.35 for c in col)); k.surf(lambda a, b: f(a, .84+.15*b, .955), n, 1, smooth=60)

def top(k, P, layer, col, hem=.86, g=.018, n=620, sleeve=None, fem=False, r=(.052, .045, .036), arms=None, open_=None, w=1., cuffs=None, flare=0, seed=0, amp=.0045, gap=.036):
    """윗옷. hem = 밑단 높이, sleeve = 소매색(다르면), open_ = 앞섶 안쪽 옷색, cuffs = 소매·밑단 시보리 색"""
    pts = [P.chest+V3(.2, .14, .2), P.chest-V3(.2, .14, 0), P.pel-V3(.2, .16, .12), P.neck, *P.aL, *P.aR]; one = sleeve is None; s = sc(pts, .09, .0125)
    torso(s, P, w, 1., g, fem)
    if hem < P.pel[2]+.02: s.ball(P.pel+V3(0, .030, .005), ((.172 if fem else .160)+g, .112+g, .14+g), k=.04)
    if hem < P.pel[2]-.12: [s.cone(a[0], a[0]*.25+a[1]*.75, .098+g, .094+g, k=.07) for a in (P.L, P.R)]
    if hem < P.pel[2]-.06: b = P.pel+V3(0, .01, 0); s.cone(b, V3(b[0], b[1], hem), .150+g, .160+g+flare, k=.05, flat=((0, 1, 0), .74))
    if one: [arm(s, a, r, g*.8) for a in (P.aL, P.aR)]
    if open_ is not None:
        c, n9 = P.chest, P.neck; s.cube((0, c[1]-.215, (hem+c[2])/2-.1), (gap, .115, (c[2]-hem)/2+.16), .004, .004, 'cut'); s.cube((0, c[1]-.205, c[2]+.05), (gap*1.35, .115, .16), .02, .01, 'cut'); s.ball((0, n9[1]-.10, n9[2]+.005), (.052, .10, .10), k=.01, op='cut')
    s.cone(P.neck-V3(0, 0, .03), P.neck+V3(0, -.002, .022), .062+g*.4, .058+g*.4, k=.015); s.warp(folds(amp, 34, seed)); s.cut(V3(0, 0, hem), (0, 0, -1))
    if one:
        for a in (P.aL, P.aR): d = a[2]-a[1]; d /= np.linalg.norm(d); s.ball(a[2]+d*.055, .050, k=.0, op='cut')
    put(k, s, n, layer, col)
    if not one:
        s = sc([*P.aL, *P.aR], .09, .0125); [arm(s, a, r, g*.9) for a in (P.aL, P.aR)]; s.warp(folds(amp, 34, seed+1)); put(k, s, 300, layer, sleeve)
    if cuffs is not None:
        for a in (P.aL, P.aR): d = Vector(a[2]-a[1]).normalized(); q = Vector(a[2]); k.mat(layer, cuffs); k.tube([q-d*.035, q+d*.012], r[2]+g+.005, 9, caps=True)
    if open_ is not None:
        q = sc([P.chest+V3(.12, .05, .2), P.chest-V3(.12, .14, 0), P.pel-V3(.12, .1, .06), P.neck], .07, .013); torso(q, P, w*.97, .98, g*.30, fem); q.cone(P.neck-V3(0, 0, .04), P.neck+V3(0, -.004, .012), .060, .056, k=.02); q.cut(V3(0, .0, 0), (0, 1, 0)); q.cut(V3(0, 0, max(hem, P.pel[2]-.10)+.012), (0, 0, -1)); q.cube((0, 0, 1.2), (.085, .4, .6), .01, 0, 'and'); put(k, q, 130, layer, open_)

def band(k, V, z0, z1, off, layer, col, n=22, e=0):
    c = V[np.abs(V[:, 2]-(z0+z1)/2) < .10].mean(0); R = []
    for z in (z0, z1):
        q = V[np.abs(V[:, 2]-z) < .022]; a = np.arctan2(q[:, 1]-c[1], q[:, 0]-c[0]); r = np.hypot(q[:, 0]-c[0], q[:, 1]-c[1]); rr = []
        for i in range(n): t = -math.pi+2*math.pi*i/n; d = np.abs((a-t+math.pi) % (2*math.pi)-math.pi); w = np.exp(-(d/.16)**2)+1e-9; rr.append(float((r*w).sum()/w.sum()))
        R.append([(c[0]+(r_+off)*math.cos(-math.pi+2*math.pi*i/n), c[1]+(r_+off)*math.sin(-math.pi+2*math.pi*i/n), z) for i, r_ in enumerate(rr)])
    k.mat(layer, col, e); k.loft(R, smooth=70)
def bag(k, at, size, col, strap=None, rot=(0, 0, 0)):
    k.mat('fabric', col)
    with k.at(at, rot): k.box(size, (0, 0, 0), bevel=min(size)*.25)
    if strap: k.tube(strap, .009, 4, smooth=60)
def phone(k, c, d, up, glow=1):
    """휴대폰: 화면이 -d 쪽을 본다"""
    d, up = Vector(d).normalized(), Vector(up).normalized(); x = up.cross(d).normalized(); up = d.cross(x); M = Matrix((x, d, up)).transposed().to_4x4(); M.translation = Vector(c); k._st.append(k.M.copy()); k.M = k.M @ M; k.mat('plain', (.02, .02, .022)); k.box((.074, .009, .152)); k.mat('plain', (.55, .68, .95), .55*glow); k.face([(-.033, -.0050, -.070), (.033, -.0050, -.070), (.033, -.0050, .070), (-.033, -.0050, .070)], smooth=0); k.pop()
def helmet(k, P, col, visor=True, hard=False):
    yaw, pit = P.look
    with k.at(tuple(P.head), (pit, 0, yaw)):
        if hard: k.mat('plain', col); k.lathe([(.118, .035), (.112, .050), (.108, .085), (.085, .130), (.045, .155), (0, .160)], 16, (0, .012, 0), 60, sy=1.18); k.face([(x*.115, -.10-.055*(1-abs(x)**2), .037) for x in (-1, -.5, 0, .5, 1)]+[(.10, -.02, .040), (-.10, -.02, .040)], smooth=0); return
        s = Sculpt((-.17, -.19, -.18), (.17, .19, .20), .010); s.ball((0, .010, .030), (.128, .150, .138), k=0); s.ball((0, -.045, -.055), (.100, .100, .070), k=.05); s.cut((0, 0, -.115), (0, 0, -1), .01); s.cube((0, -.150, .022), (.098, .085, .048), .03, .012, 'cut'); put(k, s, 330, 'plain', col, 1)
        k.mat('autoglass'); k.surf(lambda a, b: (.112*math.sin((a-.5)*2.1), .012-.146*math.cos((a-.5)*2.1), -.022+.092*b), 8, 2, smooth=70)

# ---------------------------------------------------------------- 사람들
def walk_a(k):
    """흰 셔츠 위에 베이지 트렌치코트를 입은 여자"""
    P = Pose(**{**WALK, 'sw': .162}); sk = SKIN[1]; c = srgb('#b79a72')
    bare_legs(k, P, srgb('#2b2a2c'), 170); [shoe(k, a[2], f, srgb('#1d1a19'), (.03, .03, .03), 80) for a, f in ((P.L, P.fL), (P.R, P.fR))]; top(k, P, 'fabric', c, .655, .018, 800, fem=True, open_=srgb('#e6e1d8'), flare=.055); k.mat('fabric', tuple(a*.72 for a in c)); k.lathe([(.152, 1.055), (.156, 1.095)], 18, (0, -.004, 0), 60, sy=.76)
    [hand(k, a, sk) for a in (P.aL, P.aR)]; head(k, P, sk, HAIR[1], 'long', True); bag(k, (.275, .03, .84), (.09, .25, .20), srgb('#5b3a2a'), [(.262, .10, .93), (.235, .06, 1.20), (.17, .02, 1.445), (.235, -.03, 1.20), (.268, -.05, .93)])
def walk_b(k):
    """남색 바람막이에 면바지를 입은 남자, 배낭"""
    P = Pose(**WALK2); sk = SKIN[0]; legs(k, P, 'fabric', srgb('#8d7f68'), n=450); [shoe(k, a[2], f, srgb('#e4e2dd'), n=85) for a, f in ((P.L, P.fL), (P.R, P.fR))]; top(k, P, 'fabric', srgb('#26364f'), .84, .024, 700, open_=srgb('#c9ccd0'), cuffs=srgb('#1a2536')); [hand(k, a, sk) for a in (P.aL, P.aR)]; head(k, P, sk, HAIR[0], 'short')
    bag(k, (0, .185, 1.20), (.29, .15, .42), srgb('#3a3d3f')); k.mat('fabric', srgb('#2c2f31')); [k.tube([(x*.10, .10, 1.42), (x*.115, -.02, 1.462), (x*.125, -.125, 1.36), (x*.135, -.11, 1.16), (x*.13, .08, 1.02)], .016, 4, sq=(.034, .012)) for x in (-1, 1)]
def walk_c(k):
    """개나리색 가디건에 꽃치마, 단발"""
    P = Pose(**{**WALK2, 'sw': .158}); sk = SKIN[1]; bare_legs(k, P, sk, 170); [shoe(k, a[2], f, srgb('#e9e6df'), n=80) for a, f in ((P.L, P.fL), (P.R, P.fR))]; skirt(k, P, srgb('#dcd3e3'), .46, .285, sway=.45); top(k, P, 'fabric', srgb('#d9b24a'), .88, .016, 620, fem=True, open_=srgb('#f0ece4')); [hand(k, a, sk) for a in (P.aL, P.aR)]; head(k, P, sk, HAIR[2], 'bob', True)
    bag(k, (-.255, .06, .88), (.055, .20, .15), srgb('#e8e2d6'), [(-.24, .10, .95), (-.12, .11, 1.25), (.10, .03, 1.455), (.05, -.11, 1.32), (-.16, -.10, 1.05), (-.245, .0, .95)])
def phone_(k):
    """서서 휴대폰을 보는 청년: 후드티와 청바지"""
    P = Pose(look=(0, 20), head=(0, -.060, 1.595), aR=[(-.235, -.01, 1.13), (-.095, -.235, 1.205)], aL=[(.250, .035, 1.13), (.215, -.085, .905)], L=[(.09, 0, .90), (.115, -.03, .49), (.120, -.01, .09)], R=[(-.09, 0, .90), (-.10, -.005, .49), (-.115, .045, .09)], fL=(.22, -1, 0), fR=(-.30, -1, 0)); sk = SKIN[0]
    legs(k, P, 'fabric', srgb('#3a4a66'), (.084, .062, .054), n=430); [shoe(k, a[2], f, srgb('#26272a'), n=85) for a, f in ((P.L, P.fL), (P.R, P.fR))]; top(k, P, 'fabric', srgb('#8f938f'), .83, .028, 680, cuffs=srgb('#7a7e7a')); hand(k, P.aL, sk); hand(k, P.aR, sk, True)
    s = sc([P.neck+V3(.1, .1, .02), P.neck-V3(.1, .1, .05)], .06, .011); s.cone(P.neck+V3(-.06, .045, -.015), P.neck+V3(.06, .045, -.015), .050, k=.03); s.cone(P.neck+V3(-.075, -.02, -.02), P.neck+V3(-.05, .05, -.01), .030, k=.03); s.cone(P.neck+V3(.075, -.02, -.02), P.neck+V3(.05, .05, -.01), .030, k=.03); put(k, s, 120, 'fabric', srgb('#7f8480')); head(k, P, sk, HAIR[0], 'short'); phone(k, (-.085, -.300, 1.245), (0, -.72, -.69), (0, -.60, .72))
def photo(k):
    """벚꽃을 올려 찍는 사람: 연청 자켓과 긴치마"""
    P = Pose(look=(0, -16), head=(0, -.010, 1.612), sw=.158, aL=[(.205, -.165, 1.30), (.070, -.335, 1.545)], aR=[(-.205, -.165, 1.30), (-.070, -.335, 1.545)], L=[(.09, 0, .90), (.10, -.06, .49), (.105, -.095, .09)], R=[(-.09, 0, .90), (-.095, .02, .49), (-.10, .085, .09)]); sk = SKIN[1]
    [shoe(k, a[2], f, srgb('#efece6'), n=80) for a, f in ((P.L, P.fL), (P.R, P.fR))]; bare_legs(k, P, sk, 150); skirt(k, P, srgb('#c9b79c'), .20, .27, m=6, pleat=.07); top(k, P, 'fabric', srgb('#7f9bb8'), .93, .020, 680, fem=True, open_=srgb('#f2eee8')); [hand(k, a, sk, True) for a in (P.aL, P.aR)]; head(k, P, sk, HAIR[1], 'pony', True); phone(k, (0, -.400, 1.610), (0, -.94, .34), (1, 0, 0), .8)
def pair(k):
    """팔짱 낀 두 사람"""
    with k.at((.205, 0, 0)):
        P = Pose(**{**WALK2, 'aR': [(-.235, .02, 1.14), (-.150, -.16, 1.045)]}); sk = SKIN[0]; legs(k, P, 'fabric', srgb('#2f3238'), n=330); [shoe(k, a[2], f, srgb('#4a3426'), n=60) for a, f in ((P.L, P.fL), (P.R, P.fR))]; top(k, P, 'fabric', srgb('#5d6b57'), .80, .024, 520, open_=srgb('#e8e6e0')); [hand(k, a, sk, n=48) for a in (P.aL, P.aR)]; head(k, P, sk, HAIR[0], 'short', n=220)
    with k.at((-.215, .01, 0), scale=.94):
        P = Pose(**{**WALK2, 'sw': .158, 'aL': [(.215, -.03, 1.14), (.250, -.17, 1.13)], 'look': (-14, 0), 'head': (.012, -.050, 1.602)}); sk = SKIN[1]; bare_legs(k, P, sk, 120); [shoe(k, a[2], f, srgb('#f0ede8'), n=60) for a, f in ((P.L, P.fL), (P.R, P.fR))]; skirt(k, P, srgb('#efe6e2'), .42, .27, n=22, m=4, sway=.45); top(k, P, 'fabric', srgb('#d79aa2'), .88, .018, 480, fem=True); [hand(k, a, sk, n=48) for a in (P.aL, P.aR)]; head(k, P, sk, HAIR[2], 'long', True, n=220)
def sit(k):
    """벤치(앉는 높이 0.43 m, 앉은 자리 가운데가 원점)에 앉은 사람"""
    P = Pose(pel=(0, .07, .545), chest=(0, .095, .885), neck=(0, .085, 1.070), head=(0, .050, 1.215), look=(12, 8), L=[(.09, .03, .525), (.115, -.385, .505), (.105, -.355, .09)], R=[(-.09, .03, .525), (-.125, -.375, .505), (-.150, -.42, .09)], aL=[(.245, .06, .745), (.110, -.155, .635)], aR=[(-.250, .05, .745), (-.120, -.17, .640)], fL=(.12, -1, 0), fR=(-.25, -1, 0)); sk = SKIN[0]
    legs(k, P, 'fabric', srgb('#4b4f55'), n=470); [shoe(k, a[2], f, srgb('#c9c5bd'), n=85) for a, f in ((P.L, P.fL), (P.R, P.fR))]; top(k, P, 'fabric', srgb('#a8583f'), .475, .022, 640, open_=srgb('#d9d6cf')); [hand(k, a, sk) for a in (P.aL, P.aR)]; head(k, P, sk, HAIR[0], 'short'); k.mat('plain', srgb('#f2efe8')); k.lathe([(.030, 0), (.038, .115), (.036, .120), (0, .118)], 12, (-.02, -.215, .640), 40)

def jeogori(k, P, col, git, n=240, hem=1.16, gor=None):
    """저고리: 짧은 몸판, 배래가 둥근 소매, 동정과 고름"""
    s = sc([P.chest+V3(.2, .14, .2), P.chest-V3(.2, .14, .2), P.neck], .09, .0125); torso(s, P, 1., 1., .020, True, False); s.warp(folds(.003, 30)); s.cut(V3(0, 0, hem), (0, 0, -1)); put(k, s, n, 'fabric', col)
    s = sc([*P.aL, *P.aR, P.aL[1]-V3(0, 0, .14), P.aR[1]-V3(0, 0, .14)], .09, .0125)
    for a in (P.aL, P.aR): m = (a[1]+a[2])/2; s.cone(a[0], a[1], .070, .076, k=.03); s.cone(a[1], a[2], .078, .046, k=.03); s.cone(a[1]-V3(0, 0, .020), m-V3(0, 0, .040), .076, .062, k=.04, flat=((1, 0, 0), .8))
    s.warp(folds(.003, 30)); [s.ball(a[2]+(a[2]-a[1])/np.linalg.norm(a[2]-a[1])*.062, .058, k=0, op='cut') for a in (P.aL, P.aR)]; put(k, s, 420, 'fabric', col); y = P.chest[1]; nk = P.neck
    for x in (-1, 1): k.mat('fabric', git); k.tube([(x*.052, nk[1]+.045, nk[2]+.012), (x*.066, nk[1]-.020, nk[2]-.010), (x*.034, y-.112, nk[2]-.085), (-.018, y-.142, nk[2]-.150)], .018, 4, sq=(.012, .040)); k.mat('fabric', (.88, .87, .84)); k.tube([(x*.050, nk[1]+.040, nk[2]+.026), (x*.060, nk[1]-.024, nk[2]+.006), (x*.030, y-.118, nk[2]-.068), (-.006, y-.147, nk[2]-.128)], .01, 4, sq=(.012, .016))
    if gor is not None:
        k.mat('fabric', gor); g = V3(-.028, y-.158, nk[2]-.165); k.box((.050, .022, .030), tuple(g), (0, 0, 0)); k.box((.028, .012, .11), tuple(g+V3(-.035, 0, .012)), (0, 60, 0))
        for dx, L in ((-.018, .56), (.016, .46)): k.tube([tuple(g+V3(dx*.3, -.004, -.01)), tuple(g+V3(dx, -.030, -.16)), tuple(g+V3(dx*1.4, -.075, -L*.65)), tuple(g+V3(dx*1.6, -.105, -L))], .01, 4, sq=(.036, .006), smooth=60)
def chima(k, P, col, r1=.44, z0=1.20, n=60, m=7, sway=0):
    c = P.chest; pr = Cv_([(0, .128), (.12, .185), (.35, .305), (.65, .395), (1, r1)])
    def f(a, b): t = 2*math.pi*a; r = pr(b); q = 1+(.014+.040*b)*math.cos(12*t+1.1*math.sin(2*t))+.02*b*math.cos(4*t+1); return (c[0]+r*q*math.cos(t), c[1]+.01+r*q*(.90 if b > .2 else .78+.6*b)*math.sin(t)+sway*b*b, z0+(.018-z0)*b)
    k.mat('fabric', col); k.surf(lambda a, b: f(a, 1-b), n, m, smooth=60, uv=lambda a, b: (a*2.6, b*1.2))
def Cv_(p):
    x, y = [q[0] for q in p], [q[1] for q in p]; return lambda v: float(np.interp(v, x, y))
def hanbok_w1(k):
    """분홍 저고리와 옥색 치마, 땋은 머리"""
    P = Pose(sw=.156, look=(10, 4), aL=[(.245, -.03, 1.165), (.085, -.205, 1.065)], aR=[(-.245, -.03, 1.165), (-.075, -.215, 1.060)]); sk = SKIN[1]; chima(k, P, srgb('#8fc4b4')); jeogori(k, P, srgb('#eeb9c0'), srgb('#d9808e'), gor=srgb('#b5405a')); [hand(k, a, sk, n=56) for a in (P.aL, P.aR)]; head(k, P, sk, HAIR[0], 'braid', True); k.mat('fabric', srgb('#b5304a')); k.box((.055, .014, .15), (0, .085, 1.17), (-4, 0, 0)); k.mat('plain', srgb('#c99b3a')); k.box((.012, .01, .05), (.055, -.165, 1.13)); k.mat('fabric', srgb('#c0405a')); k.box((.022, .016, .16), (.058, -.185, 1.02), (-8, 0, 0))
def hanbok_w2(k):
    """옥색 저고리와 진분홍 치마, 치맛자락을 잡고 걷는다"""
    P = Pose(sw=.156, look=(-12, -4), chest=(0, -.025, 1.268), neck=(0, -.028, 1.452), head=(0, -.055, 1.603), aL=[(.262, .03, 1.150), (.255, -.095, .965)], aR=[(-.250, -.045, 1.160), (-.215, -.205, 1.120)]); sk = SKIN[1]; chima(k, P, srgb('#cf6f86'), .46, sway=.05); jeogori(k, P, srgb('#cfe5dc'), srgb('#7fb7a6'), gor=srgb('#2f7f74')); hand(k, P.aL, sk, True, 56); hand(k, P.aR, sk, True, 56); head(k, P, sk, HAIR[1], 'bun', True); k.mat('plain', srgb('#cda24a')); k.tube([(-.075, .098, 1.565), (.075, .098, 1.575)], .006, 5); phone(k, (-.205, -.255, 1.185), (0, -.8, -.5), (0, -.4, .8), .8)
def hanbok_m(k):
    """옥빛 도포에 갓을 쓴 남자"""
    P = Pose(sw=.180, look=(8, 2), aL=[(.262, .02, 1.150), (.170, -.175, 1.030)], aR=[(-.262, .02, 1.150), (-.170, -.175, 1.030)]); sk = SKIN[0]; c = srgb('#b9cdd0'); legs(k, P, 'fabric', srgb('#e2dfd8'), (.074, .064, .050), g=.004, n=180); [shoe(k, a[2], f, srgb('#1b1b1d'), (.75, .74, .72), 70, True) for a, f in ((P.L, P.fL), (P.R, P.fR))]
    s = sc([P.chest+V3(.2, .14, .2), P.chest-V3(.2, .14, .2), P.neck, *P.aL, *P.aR, (.26, .2, .30), (-.26, -.2, .30)], .10, .0145); torso(s, P, 1.02, 1., .026, False)
    for a in (P.aL, P.aR): m = (a[1]+a[2])/2; s.cone(a[0], a[1], .076, .084, k=.03); s.cone(a[1], a[2], .082, .070, k=.03); s.cone(a[1]-V3(0, 0, .05), a[2]-V3(0, 0, .16), .070, .075, k=.05, flat=((1, 0, 0), .55)); s.cone(m-V3(0, 0, .04), a[2]-V3(0, 0, .22), .070, .055, k=.05, flat=((1, 0, 0), .5))
    s.ball(P.pel+V3(0, .03, .0), (.205, .165, .20), k=.05); s.cone(P.pel+V3(0, .01, .02), (0, .02, .30), .165, .262, k=.06, flat=((0, 1, 0), .76)); s.warp(lambda X, Y, Z: .006*np.sin(38*np.arctan2(Y, X)*.5+3*Z)*np.clip((1.0-Z)*2, 0, 1)+.003*np.sin(30*Z+8*X)); s.cut((0, 0, .30), (0, 0, -1)); put(k, s, 900, 'fabric', c)
    y = P.chest[1]; nk = P.neck
    for x in (-1, 1): k.mat('fabric', (.86, .86, .84)); k.tube([(x*.056, nk[1]+.045, nk[2]+.020), (x*.070, nk[1]-.022, nk[2]), (x*.034, y-.128, nk[2]-.090), (-.022, y-.152, nk[2]-.165)], .014, 4, sq=(.012, .034))
    k.mat('fabric', srgb('#8a2f3a')); k.lathe([(.176, 1.135), (.178, 1.155)], 18, (0, 0, 0), 60, sy=.78); [k.tube([(x, -.150, 1.14), (x*1.3, -.178, .98), (x*1.2, -.185, .74)], .008, 4, smooth=60) for x in (-.02, .02)]; [k.box((.026, .026, .08), (x, -.187, .71)) for x in (-.025, .025)]
    [hand(k, a, sk, n=48) for a in (P.aL, P.aR)]; head(k, P, sk, HAIR[0], 'short')
    with k.at(tuple(P.head), (P.look[1]-3, 0, P.look[0])):
        k.mat('fabric', (.010, .010, .011)); k.lathe([(.088, .082), (.250, .075), (.252, .080), (.092, .092), (.080, .215), (0, .222)], 26, (0, .010, 0), 35); k.lathe([(.250, .074), (.088, .081)], 26, (0, .010, 0), 35); k.mat('plain', (.02, .02, .02)); [k.tube([(x*.080, -.01, .075), (x*.070, -.045, -.07), (x*.012, -.080, -.125), (x*.006, -.115, -.27)], .004, 4) for x in (-1, 1)]
def cheer_a(k):
    """두 팔을 번쩍 든 응원객: 주황 맨투맨"""
    P = Pose(look=(0, -10), head=(0, -.025, 1.612), aL=[(.330, -.03, 1.620), (.305, -.085, 1.880)], aR=[(-.330, -.03, 1.620), (-.300, -.080, 1.885)], L=[(.09, 0, .90), (.135, -.03, .49), (.165, .0, .09)], R=[(-.09, 0, .90), (-.135, -.02, .49), (-.165, .01, .09)], fL=(.25, -1, 0), fR=(-.25, -1, 0)); sk = SKIN[2]; P.sL[2] += .025; P.sR[2] += .025
    legs(k, P, 'fabric', srgb('#2d3f5c'), n=430); [shoe(k, a[2], f, srgb('#d8d5cf'), n=80) for a, f in ((P.L, P.fL), (P.R, P.fR))]; top(k, P, 'fabric', srgb('#d3682e'), .845, .034, 700, cuffs=srgb('#b9551f')); [hand(k, a, sk, True) for a in (P.aL, P.aR)]; head(k, P, sk, HAIR[0], 'short')
def cheer_b(k):
    """응원 막대를 든 여자: 흰 후드와 짧은 바지 대신 청바지"""
    P = Pose(sw=.160, look=(10, -8), head=(0, -.025, 1.612), aL=[(.300, -.10, 1.560), (.215, -.160, 1.805)], aR=[(-.310, -.02, 1.600), (-.330, -.050, 1.865)], L=[(.09, 0, .90), (.11, -.05, .49), (.115, -.03, .09)], R=[(-.09, 0, .90), (-.115, .0, .49), (-.125, .04, .09)], fL=(.15, -1, 0), fR=(-.25, -1, 0)); sk = SKIN[1]; P.sL[2] += .02; P.sR[2] += .02
    legs(k, P, 'fabric', srgb('#6d86a6'), (.078, .058, .050), n=420, fem=True); [shoe(k, a[2], f, srgb('#efece6'), n=80) for a, f in ((P.L, P.fL), (P.R, P.fR))]; top(k, P, 'fabric', srgb('#e9e6df'), .84, .026, 680, fem=True, cuffs=srgb('#d8d4cb')); [hand(k, a, sk, True) for a in (P.aL, P.aR)]; head(k, P, sk, HAIR[1], 'pony', True)
    for a, c in ((P.aL, '#f2f05a'), (P.aR, '#59d0f0')): w = Vector(a[2])+Vector((0, -.02, .055)); k.mat('plain', srgb(c), .8); k.tube([w-Vector((0, -.01, .07)), w+Vector((.02 if a is P.aL else -.03, -.05, .30))], [.016, .020], 7)
def student(k):
    """과잠(남색 몸판, 흰 소매)에 배낭을 멘 학생"""
    P = Pose(**{**WALK, 'look': (-10, 4)}); sk = SKIN[0]; legs(k, P, 'fabric', srgb('#26282d'), n=430); [shoe(k, a[2], f, srgb('#e6e3dd'), n=85) for a, f in ((P.L, P.fL), (P.R, P.fR))]; top(k, P, 'fabric', srgb('#1f2f55'), .845, .026, 460, sleeve=srgb('#ddd8cc'), open_=srgb('#e8e8e6'), cuffs=srgb('#1f2f55')); [hand(k, a, sk) for a in (P.aL, P.aR)]; head(k, P, sk, HAIR[0], 'short', n=260)
    k.mat('fabric', srgb('#ddd8cc')); k.lathe([(.176, .845), (.182, .868)], 16, (0, .0, 0), 60, sy=.74); bag(k, (0, .19, 1.19), (.30, .16, .44), srgb('#22242a')); k.mat('fabric', srgb('#1c1e22')); [k.tube([(x*.10, .10, 1.42), (x*.115, -.03, 1.466), (x*.128, -.145, 1.36), (x*.138, -.125, 1.16), (x*.135, .08, 1.02)], .016, 4, sq=(.036, .012)) for x in (-1, 1)]
def worker(k):
    """형광 조끼와 안전모, 빨간 신호봉"""
    P = Pose(look=(0, 2), aR=[(-.275, -.09, 1.215), (-.255, -.330, 1.300)], aL=[(.265, .03, 1.135), (.262, -.05, .895)], L=[(.09, 0, .90), (.125, -.02, .49), (.140, .0, .09)], R=[(-.09, 0, .90), (-.125, -.02, .49), (-.145, .02, .09)], fL=(.25, -1, 0), fR=(-.25, -1, 0)); sk = SKIN[2]
    legs(k, P, 'fabric', srgb('#2b3444'), (.084, .064, .056), n=380); [shoe(k, a[2], f, srgb('#3a2c20'), (.05, .05, .05), 85, True) for a, f in ((P.L, P.fL), (P.R, P.fR))]; top(k, P, 'fabric', srgb('#33415a'), .86, .018, 430)
    s = sc([P.chest+V3(.22, .16, .22), P.pel-V3(.22, .16, .14)], .06, .0125); torso(s, P, 1.04, 1.04, .032, False); s.ball(P.pel+V3(0, .032, .005), (.200, .152, .17), k=.04); [s.ball(a[0]+V3(.055*q, 0, -.02), (.055, .085, .095), k=.01, op='cut') for a, q in ((P.aL, 1), (P.aR, -1))]; s.ball(P.neck+V3(0, -.06, .0), (.066, .11, .10), k=.01, op='cut'); s.cut((0, 0, .875), (0, 0, -1)); s.cut(P.neck+V3(0, 0, .0), (0, 0, 1))
    V, F, t = s.mesh(faces=460, relax=2); k.mat('fabric', srgb('#c9ec2a'), .08); k.raw(V.tolist(), F, smooth=70); [band(k, V, z, z+.045, .006, 'plain', srgb('#eef0f0'), e=.12) for z in (.950, 1.085)]; [k.tube([tuple(P.chest+V3(x*.098, y, z)) for y, z in ((.150, -.12), (.150, .06), (.095, .155), (.01, .192), (-.085, .150), (-.153, .05), (-.158, -.12))], .01, 4, sq=(.040, .010)) for x in (-1, 1)]
    hand(k, P.aL, sk); hand(k, P.aR, sk, True); head(k, P, sk, HAIR[0], 'short', n=260); helmet(k, P, srgb('#f0efe9'), hard=True); w = Vector(P.aR[2])+Vector((0, -.055, .01)); k.mat('plain', (.03, .03, .03)); k.tube([w-Vector((0, .02, .06)), w+Vector((0, -.01, .06))], .016, 7); k.mat('plain', srgb('#ff3018'), 1); k.tube([w+Vector((0, -.01, .06)), w+Vector((0, -.10, .42))], .020, 8)

PEOPLE = dict(walk_a=walk_a, walk_b=walk_b, walk_c=walk_c, phone=phone_, photo=photo, pair=pair, sit=sit, hanbok_w1=hanbok_w1, hanbok_w2=hanbok_w2, hanbok_m=hanbok_m, cheer_a=cheer_a, cheer_b=cheer_b, student=student, worker=worker)
HT = dict(walk_a=1.65, walk_b=1.75, walk_c=1.62, phone=1.76, photo=1.63, pair=1.76, sit=1.72, hanbok_w1=1.62, hanbok_w2=1.64, hanbok_m=1.74, cheer_a=1.74, cheer_b=1.62, student=1.75, worker=1.72)
def bake_each(k, ao, reach):
    """part 마다 따로 굽는다. 모두 원점에 겹쳐 있어 한꺼번에 구우면 서로 그늘진다"""
    out = {}
    for q in [q for q in k.parts if k.parts[q].fs]: k.bake(ao=ao, reach=reach, only=[q]); out.update(k.res)
    k.res = out; return k
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; k = Kit('people'); k.drop('main')
    for n in (a or PEOPLE):
        k.part(n)
        with k.at(scale=HT[n]/1.72): PEOPLE[n](k)
    k.meta = {'height': {n: HT[n] for n in (a or PEOPLE)}}; bake_each(k, 32, .35); k.save(None if not a else os.path.join(__import__('tempfile').gettempdir(), 'runboard-seoul', 'people_t.png'))
