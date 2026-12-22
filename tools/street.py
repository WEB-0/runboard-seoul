# 런보드 서울: 거리 시설물. street.mesh 하나에 part 로 담는다. 각 part 의 원점은 바닥 중심, 앞면은 -Y
# 실행: Blender -b --factory-startup -P tools/street.py -- [이름 ...]   (이름을 주면 그 part 만 시험 파일로 굽는다)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
STEEL = ('metal', (.52, .53, .54)); GAL = ('plain', (.40, .41, .42)); DGR = ('plain', (.055, .058, .062)); BLK = ('plain', (.014, .014, .015)); WHT = ('plain', (.78, .78, .76)); WARM = (1, .70, .36); NEUT = (1, .93, .80); GREEN = srgb('#1d5a3c'); YEL = srgb('#f0b41c')
def sign(k, w, h, at, param, emit=0, rot=(0, 0, 0), flip=False):
    """그림판. at = 가운데, 앞면 -Y (rot 로 돌린다)"""
    with k.at(at, rot): k.mat('sign', (1, 1, 1), emit, param); k.face([(-w/2, 0, -h/2), (w/2, 0, -h/2), (w/2, 0, h/2), (-w/2, 0, h/2)], [(0, 0), (1, 0), (1, 1), (0, 1)], 0)
def pole(k, r0, r1, h, at=(0, 0, 0), n=10, base=True, mt=GAL):
    x, y, z = at; k.mat(*mt); k.lathe([(r0, 0), (r1, h)], n, at, 60); k.face([(x+r1*math.cos(2*math.pi*i/n), y+r1*math.sin(2*math.pi*i/n), z+h) for i in range(n)], smooth=0)
    if base:
        k.box((r0*3.6, r0*3.6, .03), (x, y, z), base=True, skip='z-'); k.lathe([(r0*1.5, .03), (r0*1.42, .30), (r0*1.02, .36)], n, at, 30); [k.cyl(.014, .05, (x+a*r0*1.5, y+b*r0*1.5, z+.03), n=5) for a in (-1, 1) for b in (-1, 1)]
def two(k, pts, uv=None): k.face(pts, uv, 0); k.face(pts[::-1], uv[::-1] if uv else None, 0)

def lamp_big(k):
    pole(k, .115, .062, 9.4, n=12); k.mat(*DGR); k.box((.13, .012, .34), (0, -.112, .95)); k.mat(*GAL); k.lathe([(.075, 9.28), (.085, 9.33), (.085, 9.52), (.03, 9.60), (0, 9.62)], 12)
    for s in (1, -1):
        k.mat(*GAL); k.tube([(0, 0, 9.42), (s*.55, 0, 9.70), (s*1.25, 0, 9.90), (s*2.0, 0, 9.98)], [.045, .042, .036, .032], 8)
        with k.at((s*2.36, 0, 9.99), (0, s*4, 0)):
            k.mat('plain', (.30, .31, .32)); R = [[(x*.42, y*.155, .0) for x, y in ((-1, -.8), (-.8, -1), (.8, -1), (1, -.8), (1, .8), (.8, 1), (-.8, 1), (-1, .8))], [(x*.42, y*.155, .035) for x, y in ((-1, -.8), (-.8, -1), (.8, -1), (1, -.8), (1, .8), (.8, 1), (-.8, 1), (-1, .8))], [(x*.36, y*.10, .075) for x, y in ((-1, -.8), (-.8, -1), (.8, -1), (1, -.8), (1, .8), (.8, 1), (-.8, 1), (-1, .8))]]
            k.loft(R, smooth=30); k.face(R[2], smooth=0); k.mat(*DGR); k.face(R[0][::-1], smooth=0); k.mat('plain', NEUT, 1); [k.box((.30, .115, .014), (x, y, -.006), skip='z+') for x in (-.18, .18) for y in (-.066, .066)]; k.mat(*DGR); [k.box((.012, .20, .03), (x, 0, .075)) for x in (-.24, -.16, -.08, 0, .08, .16, .24)]
def lamp_small(k):
    m = ('plain', srgb('#3a332c')); pole(k, .062, .042, 3.62, n=10, mt=m); k.mat(*m); k.lathe([(.042, 3.60), (.085, 3.68), (.175, 3.76), (.185, 3.80), (.175, 3.82)], 16); k.mat('plain', WARM, 1); k.lathe([(.120, 3.82), (.150, 3.90), (.158, 4.10), (.150, 4.24)], 16, smooth=60); k.mat(*m)
    for i in range(4): a = math.radians(45+90*i); k.tube([(.172*math.cos(a), .172*math.sin(a), 3.80), (.180*math.cos(a), .180*math.sin(a), 4.05), (.168*math.cos(a), .168*math.sin(a), 4.27)], .009, 4)
    k.lathe([(.150, 4.235), (.265, 4.25), (.270, 4.275), (.16, 4.36), (.05, 4.42), (.018, 4.50), (0, 4.52)], 16); k.mat('plain', (.6, .45, .28), .55); k.face([(.255*math.cos(-2*math.pi*i/16), .255*math.sin(-2*math.pi*i/16), 4.247) for i in range(16)], smooth=0); k.mat(*m); k.lathe([(.075, .36), (.080, .40), (.062, .44)], 10)

HEADS = (-5.15, -2.05); LX = (-.525, -.175, .175, .525); ZS = 5.72
def head(k, x):
    with k.at((x, -.20, ZS)):
        k.mat(*BLK); k.box((1.44, .17, .40), (0, .06, 0), bevel=.03); k.mat('plain', (.03, .03, .032)); k.box((1.62, .012, .56), (0, .150, 0))
        for i, lx in enumerate(LX):
            c = [(.12, .012, .010), (.12, .075, .006), (.010, .085, .045), (.010, .085, .045)][i]; k.mat('plain', c); k.face([(lx+.142*math.cos(2*math.pi*j/18), -.030, .142*math.sin(2*math.pi*j/18)) for j in range(18)], smooth=0)
            k.mat(*BLK)
            for u, v, f in ((-.030, -.24, False),):                                     # 위를 덮는 차양
                A = [math.radians(-28+236*j/12) for j in range(13)]; L = lambda a: v+.10*max(0, -math.sin(a))**.5*1.0+.05*(1-max(0, math.sin(a)))
                for a, b in zip(A, A[1:]): p = [(lx+.152*math.cos(a), u, .152*math.sin(a)), (lx+.152*math.cos(b), u, .152*math.sin(b)), (lx+.152*math.cos(b), L(b), .152*math.sin(b)), (lx+.152*math.cos(a), L(a), .152*math.sin(a))]; k.face(p, smooth=60); k.face(p[::-1], smooth=60)
        k.mat(*GAL); k.box((.10, .14, .10), (-.45, .20, .05)); k.box((.10, .14, .10), (.45, .20, .05)); k.box((1.3, .05, .07), (0, .20, .08))
def signal(k):
    pole(k, .135, .10, 6.55, n=12); k.mat(*GAL); k.tube([(0, 0, 5.80), (-2.2, 0, 5.92), (-6.0, 0, 5.98)], [.075, .062, .045], 9); k.tube([(0, 0, 6.42), (-1.5, 0, 5.95)], .022, 6); k.box((.24, .24, .34), (0, 0, 5.80)); [head(k, x) for x in HEADS]; [k.box((.07, .10, .34), (x, -.045, 5.84)) for h in HEADS for x in (h-.45, h+.45)]
    k.mat(*DGR); k.box((.34, .24, .62), (.0, .24, 1.55), bevel=.012); k.mat('plain', (.7, .7, .68)); k.tube([(-3.6, 0, 5.98), (-3.6, 0, 6.30), (-3.6, -.10, 6.36)], .02, 6); k.box((.10, .30, .10), (-3.6, -.18, 6.33), (12, 0, 0), bevel=.015); k.mat(*BLK); k.box((.075, .02, .075), (-3.6, -.335, 6.30), (12, 0, 0))
def lens(k, i, c):
    k.mat('plain', c, 1)
    for h in HEADS: k.face([(h+LX[i]+.138*math.cos(2*math.pi*j/18), -.236, ZS+.138*math.sin(2*math.pi*j/18)) for j in range(18)], smooth=0)
def signal_red(k): lens(k, 0, (1, .045, .02))
def signal_yellow(k): lens(k, 1, (1, .50, .03))
def signal_green(k): lens(k, 3, (.05, 1, .48))
def signal_ped(k):
    pole(k, .072, .066, 3.35, n=10); k.mat(*BLK); k.box((.36, .16, .74), (0, -.16, 2.86), bevel=.025); k.mat(*GAL); [k.box((.05, .12, .05), (0, -.05, z)) for z in (2.66, 3.06)]
    fig = lambda dx, st: [[(.028*math.cos(2*math.pi*i/8), .095+.028*math.sin(2*math.pi*i/8)) for i in range(8)], [(-.040, .058), (-.034, -.010), (.034, -.010), (.040, .058)], [(-.034, -.010), (-.034-dx, -.115), (-.010-dx, -.115), (.002, -.010)], [(-.002, -.010), (.010+dx, -.115), (.034+dx, -.115), (.034, -.010)], [(-.040, .058), (-.062-dx*.6, -.010), (-.050-dx*.6, -.016), (-.032, .030)][::1], [(.040, .058), (.032, .030), (.050+dx*.6, -.016), (.062+dx*.6, -.010)][::1]]
    for z, c, e, dx in ((3.035, (1, .05, .02), 1, .0), (2.685, (.012, .10, .055), 0, .030)):
        k.mat('plain', (.008, .008, .009)); k.face([(-.145, -.243, z-.145), (.145, -.243, z-.145), (.145, -.243, z+.145), (-.145, -.243, z+.145)], smooth=0); k.mat('plain', c, e)
        for q in fig(dx, 0): a = sum(q[i-1][0]*q[i][1]-q[i][0]*q[i-1][1] for i in range(len(q))); k.face([(x, -.246, z+y) for x, y in (q if a > 0 else q[::-1])], smooth=0)
        k.mat(*BLK); [two(k, p) for p in ([(-.16, -.24, z+.155), (.16, -.24, z+.155), (.16, -.36, z+.145), (-.16, -.36, z+.145)], [(-.16, -.24, z-.05), (-.16, -.24, z+.155), (-.16, -.36, z+.145), (-.16, -.30, z-.05)], [(.16, -.24, z-.05), (.16, -.24, z+.155), (.16, -.36, z+.145), (.16, -.30, z-.05)])]
    k.mat('plain', YEL); k.box((.15, .09, .24), (0, -.105, 1.10), bevel=.012); k.mat('plain', (.65, .04, .03)); k.cyl(.028, .02, (0, -.150, 1.13), n=10, axis='y', rot=(180, 0, 0))

WIRES = [[-.95, -.15, 10.42], [0, 0, 11.0], [.95, -.15, 10.42]]+[[x, -.15, 9.02] for x in (-.62, -.22, .22, .62)]+[[.17, 0, 7.15], [.17, 0, 6.85], [-.17, 0, 6.45], [-.17, 0, 6.25]]
def pole_(k):
    k.mat('concrete', (.46, .455, .44)); k.lathe([(.185, 0), (.112, 10.85)], 14, smooth=60); k.face([(.112*math.cos(2*math.pi*i/14), .112*math.sin(2*math.pi*i/14), 10.85) for i in range(14)], smooth=0)
    k.mat('plain', (.02, .02, .022)); k.lathe([(.190, .55), (.182, 1.95)], 14, smooth=60); k.mat('plain', YEL)
    for j in range(4):                                                                  # 노랑·검정 빗금 띠
        for i in range(14): a, b = 2*math.pi*i/14, 2*math.pi*(i+1)/14; z = .60+j*.34; f = lambda t, u: ((.1955-.0057*u)*math.cos(t), (.1955-.0057*u)*math.sin(t), u); s0, s1 = .10*math.sin(a), .10*math.sin(b); k.face([f(a, z+s0), f(b, z+s1), f(b, z+s1+.15), f(a, z+s0+.15)], smooth=60)
    k.mat(*GAL)
    for z, L in ((10.18, 2.1), (8.78, 1.5)):
        k.box((L, .075, .075), (0, -.15, z)); k.box((.10, .10, .11), (0, -.10, z)); [k.tube([(s*L*.36, -.15, z-.02), (s*.06, -.13, z-.46)], .016, 4) for s in (1, -1)]
    k.mat('plain', srgb('#6a3a2a'))
    for x in (-.95, 0, .95): k.lathe([(.022, 10.21), (.055, 10.25), (.030, 10.28), (.058, 10.31), (.030, 10.34), (.050, 10.37), (.022, 10.42)], 8, (x, -.15 if x else -.0, .0 if x else .66-.10), 40) if x else k.lathe([(.022, 10.85), (.055, 10.89), (.030, 10.92), (.055, 10.95), (.022, 11.0)], 8, (0, 0, 0), 40)
    k.mat(*WHT); [k.lathe([(.020, 8.81), (.042, 8.85), (.030, 8.93), (.042, 8.97), (.018, 9.02)], 8, (x, -.15, 0), 40) for x in (-.62, -.22, .22, .62)]
    k.mat(*GAL); k.box((1.62, .10, .10), (0, -.20, 7.62)); k.box((1.62, .06, .06), (0, -.20, 8.28)); [k.box((.08, .34, .06), (s*.16, -.08, z)) for s in (1, -1) for z in (7.62, 8.28)]
    for x in (-.52, .52):                                                               # 변압기
        k.mat('plain', (.42, .43, .42)); k.lathe([(.0, 7.55), (.235, 7.56), (.245, 7.62), (.245, 8.26), (.255, 8.28), (.255, 8.33), (.20, 8.40), (0, 8.43)], 14, (x, -.42, 0), 40); [k.box((.02, .05, .50), (x+.255*math.cos(a), -.42+.255*math.sin(a), 7.95), (0, 0, math.degrees(a)+90)) for a in (-2.6, -2.1, -1.57, -1.05, -.55)]; k.mat('plain', srgb('#6a3a2a')); [k.lathe([(.030, 8.36), (.045, 8.42), (.026, 8.46), (.042, 8.50), (.022, 8.60)], 7, (x+d, -.42, 0), 40) for d in (-.10, .10)]; k.mat(*BLK); [k.tube([(x+d, -.42, 8.60), (x+d*.8, -.30, 9.2), (x*.9+d, -.17, 10.10)], .010, 4, caps=False) for d in (-.10, .10)]
    k.mat(*GAL); [k.box((.09, .16, .05), (s*.15, 0, z)) for s, z in ((1, 7.15), (1, 6.85), (-1, 6.45), (-1, 6.25))]; k.mat(*BLK); k.box((.24, .16, .42), (-.05, -.22, 5.85), bevel=.02); k.tube([(-.05, -.22, 6.05), (-.10, -.20, 6.24), (-.17, 0, 6.27)], .012, 4); k.mat('plain', (.30, .31, .32)); k.box((.34, .20, .50), (0, .24, 3.1), bevel=.015); k.tube([(.14, .10, 0), (.14, .10, 7.1)], .030, 6, caps=False)
    k.mat(*GAL)
    for i in range(12): s = 1 if i % 2 else -1; z = 2.3+i*.42; k.tube([(s*.14, 0, z), (s*.33, 0, z)], .010, 4)
    k.mat('plain', (.75, .75, .73)); k.box((.17, .012, .26), (0, -.178, 2.35))

def glassframe(k, x0, x1, z0, z1, y, mt, band=True):
    """유리벽: 가는 틀과 부딪힘 방지 줄무늬만 두고 유리는 비워 둔다"""
    k.mat(*mt); w = .045; [k.box((w, .04, z1-z0), (x, y, (z0+z1)/2)) for x in (x0+w/2, x1-w/2)]; [k.box((x1-x0-2*w, .04, w), ((x0+x1)/2, y, z)) for z in (z0+w/2, z1-w/2)]
    if band: k.mat('plain', (.72, .76, .77)); n = max(3, int((x1-x0)/.16)); [two(k, [(x-.030, y, z), (x+.030, y, z), (x+.030, y, z+.030), (x-.030, y, z+.030)]) for i in range(n) for x in (mix(x0+.12, x1-.12, i/(n-1)),) for z in (1.02, 1.42)]
def mix(a, b, t): return a+(b-a)*t
def busstop(k):
    fr = ('plain', (.075, .080, .085)); al = ('plain', (.42, .43, .44)); L = 4.0
    k.mat(*fr); [k.box((.11, .15, 2.52), (x, .62, 0), base=True, skip='z-') for x in (-3.9, -1.3, 1.3, 3.9)]
    prof = [(-.98, 2.60), (-.95, 2.66), (.2, 2.74), (.92, 2.60), (.92, 2.54), (.2, 2.64)]                     # 지붕: 앞으로 뻗은 얇은 날개
    k.mat(*fr); k.loft([[(L, y, z) for y, z in prof], [(-L, y, z) for y, z in prof]], smooth=20); [k.face([(x, y, z) for y, z in (prof if x < 0 else prof[::-1])], smooth=0) for x in (-L, L)]
    k.mat('plain', NEUT, 1); [k.box((2.3, .09, .02), (x, .18, 2.622), (0, 0, 0), skip='z+') for x in (-2.6, 0, 2.6)]; k.mat('plain', srgb('#1F5FBF')); k.box((8.02, .02, .10), (0, -.985, 2.62))
    for x0, x1 in ((-3.84, -1.36), (-1.24, 1.24), (1.36, 3.84)): glassframe(k, x0, x1, .28, 2.36, .62, al)
    for s in (-1, 1):                                                                   # 옆 광고판 (안팎 두 면)
        if s < 0:
            k.mat(*fr); k.box((.16, 1.34, 2.06), (-3.92, -.12, .22), base=True); [k.box((.10, .08, .24), (-3.92, y, 0), base=True, skip='z-') for y in (-.62, .38)]; sign(k, 1.20, 1.80, (-4.004, -.12, 1.27), 15, 1, (0, 0, -90)); sign(k, 1.20, 1.80, (-3.836, -.12, 1.27), 15, 1, (0, 0, 90))
        else:
            with k.at((3.9, .0, 0), (0, 0, 90)): glassframe(k, -.55, .55, .28, 2.36, 0, al)
    sign(k, 1.50, .50, (2.55, -1.000, 2.93), 14, 1); k.mat(*fr); k.box((1.58, .10, .58), (2.55, -.945, 2.93)); sign(k, 1.50, .50, (2.55, -.890, 2.93), 14, 1, (0, 0, 180)); [k.box((.05, .05, .10), (2.55+d, -.945, 2.63)) for d in (-.5, .5)]
    # 의자, 도착 안내기, 노선도
    k.mat('planks', srgb('#a9794b')); [k.box((2.3, .085, .035), (x, y, .45), bevel=.006) for x in (-1.6, 1.0) for y in (.18, .28, .38)]; k.mat(*fr); [k.box((.06, .32, .43), (x+d, .28, 0), base=True, skip='z- z+') for x in (-1.6, 1.0) for d in (-.9, .9)]; [k.tube([(x+d, .13, .47), (x+d, .13, .66), (x+d, .42, .66), (x+d, .42, .47)], .014, 5) for x in (-1.6, 1.0) for d in (0,)]
    k.box((.92, .10, .44), (-2.3, -.30, 2.24)); k.box((.05, .05, .20), (-2.3, -.30, 2.52)); k.mat('plain', (.95, .42, .08), .9); [k.box((w, .006, .055), (-2.3-.40+w/2, -.353, z), skip='y+') for w, z in ((.62, 2.37), (.74, 2.26), (.50, 2.15))]
    k.mat('plain', (.80, .81, .80), .15); k.box((.78, .012, 1.10), (2.6, .585, 1.40)); k.mat('plain', srgb('#1F5FBF')); k.box((.78, .014, .12), (2.6, .583, 1.89))
    for i in range(6): k.mat('plain', (.25, .28, .32)); k.box((.62, .014, .012), (2.6, .583, 1.72-i*.13))
def subway(k):
    st = ('ashlar', (1.05, 1.05, 1.05)); fr = ('plain', (.30, .31, .32)); W, L = 1.80, 3.4
    k.mat(*st)
    for s in (1, -1): k.box((.26, 2*L-.3, 1.10), (s*(W-.13), .15, 0), base=True, skip='z-'); k.mat('paving', (.95, .95, .95)); k.box((.32, 2*L-.24, .06), (s*(W-.13), .15, 1.10), base=True, skip='z-'); k.mat(*st)
    k.box((2*W, .26, 1.10), (0, L-.13, 0), base=True, skip='z-'); k.mat('paving', (1, 1, 1)); [k.box((2*W-.52, .36, .16*(i+1)), (0, -L+.18+i*.36, 0), base=True, skip='z- y+') for i in range(2)]
    k.mat('plain', YEL); k.box((2*W-.56, .05, .006), (0, -L+.40, .322), skip='z-'); k.mat('paving', (.55, .55, .55)); k.face([(-W+.26, -L+.72, .32), (W-.26, -L+.72, .32), (W-.26, -L+1.05, .32), (-W+.26, -L+1.05, .32)], smooth=0)
    for i in range(3): y = -L+1.05+i*.36; z = .32-.10*i; c = .34*(1-i*.32); k.mat('paving', (c, c, c)); k.face([(-W+.26, y, z), (W-.26, y, z), (W-.26, y+.36, z), (-W+.26, y+.36, z)], smooth=0)      # 내려가는 계단은 점점 어둡게
    k.mat('plain', (.004, .004, .005)); k.face([(-W+.26, -L+2.13, .05), (W-.26, -L+2.13, .05), (W-.26, L-.26, .05), (-W+.26, L-.26, .05)], smooth=0); k.mat('whitetile', (1, 1, 1), .10); k.face([(W-.27, L-.265, .05), (-W+.27, L-.265, .05), (-W+.27, L-.265, 1.1), (W-.27, L-.265, 1.1)][::-1], smooth=0)
    # 유리 덮개: 앞이 높고 뒤가 낮은 곡선 지붕
    zf = lambda y: 3.05-.75*((y+L)/(2*L))**1.6; n = 6; k.mat(*fr)
    for i in range(n+1):
        y = -L+.10+(2*L-.25)*i/n; z = zf(y); [k.box((.07, .07, z-1.16), (s*(W-.13), y, 1.16), base=True, skip='z-') for s in (1, -1)]; k.box((2*W-.1, .07, .10), (0, y, z), base=True)
    for s in (1, -1): k.tube([(s*(W-.13), -L+(2*L-.1)*i/8, zf(-L+(2*L-.1)*i/8)+.05) for i in range(9)], .05, 4, sq=(.08, .10), smooth=0); k.tube([(s*(W-.13), -L+.1, 1.62), (s*(W-.13), L-.15, 1.62)], .012, 4); k.tube([(s*(W-.33), -L+.05, 1.18), (s*(W-.33), L-.6, .72)], .024, 6); k.mat('plain', (.72, .76, .77)); [two(k, [(s*(W-.13), y-.03, 1.88), (s*(W-.13), y+.03, 1.88), (s*(W-.13), y+.03, 1.91), (s*(W-.13), y-.03, 1.91)]) for y in np.linspace(-L+.35, L-.5, 26)]; k.mat(*fr)
    k.mat('glass', (.85, .95, 1)); k.surf(lambda a, b: ((a-.5)*2*(W+.05), -L-.25+(2*L+.3)*b, zf(-L+(2*L)*b)+.115), 3, 8, smooth=60); k.mat('plain', (.30, .33, .35), .10); k.surf(lambda a, b: ((.5-a)*2*(W+.05), -L-.25+(2*L+.3)*b, zf(-L+(2*L)*b)+.108), 3, 8, smooth=60)
    k.mat('plain', NEUT, 1); [k.box((.14, 1.1, .03), (0, y, zf(y)+.02), skip='z+') for y in (-2.4, -.4, 1.6)]
    for y, r in ((-L-.10, 0), (L-.02, 180)):
        z = 3.02 if r == 0 else 2.32; k.mat(*DGR); k.box((2.9, .14, .62), (0, y, z)); sign(k, 2.40, .60, (0, y-(.072 if r == 0 else -.072), z), 11, 1, (0, 0, r))
    k.mat(*DGR); k.box((.22, .22, .34), (W-.13, -L-.02, 1.30))
def bollard(k): k.mat('plain', (.30, .31, .32)); k.lathe([(.105, 0), (.105, .02), (.078, .035), (.072, .78), (.076, .80), (.076, .86), (.055, .905), (0, .925)], 14, smooth=40); k.mat('plain', srgb('#e8b21e')); k.lathe([(.0755, .60), (.0745, .70)], 14); k.mat('plain', (.85, .85, .85)); k.lathe([(.0760, .715), (.0755, .745)], 14)
def guardrail(k):
    prof = [(-.030, .43), (-.075, .455), (-.110, .485), (-.110, .515), (-.045, .565), (-.045, .605), (-.110, .655), (-.110, .685), (-.075, .715), (-.030, .74)]; k.mat('plain', (.46, .47, .475))
    for a, b in zip(prof, prof[1:]):
        for x0, x1 in ((-2, -.0), (0, 2)): k.face([(x0, a[0]-.05, a[1]), (x1, a[0]-.05, a[1]), (x1, b[0]-.05, b[1]), (x0, b[0]-.05, b[1])], smooth=50); k.face([(x1, a[0]-.046, a[1]), (x0, a[0]-.046, a[1]), (x0, b[0]-.046, b[1]), (x1, b[0]-.046, b[1])], smooth=50)
    for x in (-1, 1): k.mat('plain', (.38, .39, .40)); k.cyl(.07, .80, (x, .06, 0), n=12, caps=True); k.box((.09, .10, .20), (x, -.045, .585)); k.mat('chrome', (.4, .4, .4)); k.cyl(.016, .012, (x, -.095, .585), n=6, axis='y', rot=(180, 0, 0))
    k.mat('plain', srgb('#f2a11a')); k.box((.07, .02, .10), (0, -.115, .585)); k.mat('indicator', (1, 1, 1)); k.box((.055, .006, .080), (0, -.128, .585), skip='y+')
def fence(k):
    c = srgb('#7a5a3c'); d = srgb('#5f4630')
    for x in (-1, 1): k.mat('wood', d); k.lathe([(.075, 0), (.070, 1.12), (.050, 1.16), (0, 1.17)], 10, (x, 0, 0), 50); k.mat('wood', tuple(a*.6 for a in d)); k.lathe([(.0735, .98), (.0735, 1.0)], 10, (x, 0, 0))
    k.mat('wood', c)
    for z, r in ((1.02, .048), (.66, .040), (.30, .040)): k.tube([(-2, 0, z), (-1, 0, z+.004), (0, 0, z-.004), (1, 0, z+.003), (2, 0, z)], r, 9, caps=True)
def rail(k):
    m = ('plain', (.33, .35, .37)); k.mat(*m)
    for x in (-1, 1): k.box((.07, .07, 1.14), (x, 0, 0), base=True, skip='z-'); k.box((.16, .16, .015), (x, 0, 0), base=True, skip='z-')
    k.box((4, .045, .045), (0, 0, .14)); k.box((4, .045, .045), (0, 0, 1.00)); [k.box((.018, .018, .82), (-2+.0625+i*.125, 0, .57), skip='z+ z-') for i in range(32) if abs(abs(-2+.0625+i*.125)-1) > .05]; k.mat('metal', (.62, .63, .64)); k.tube([(-2, 0, 1.17), (2, 0, 1.17)], .030, 10)
def bench(k):
    k.mat('planks', srgb('#a8784c')); [k.box((1.8, .085, .035), (0, y, .43), bevel=.006) for y in (-.20, -.10, .0, .10, .20)]; [k.box((1.8, .030, .085), (0, .27+z*.12, .43+z), (-8, 0, 0), bevel=.006) for z in (.17, .29, .41)]; k.mat(*DGR)
    for x in (-.72, .72): k.box((.05, .05, .42), (x, -.18, 0), base=True, skip='z-'); k.box((.05, .05, .42), (x, .20, 0), base=True, skip='z-'); k.box((.05, .46, .035), (x, .02, .395)); k.box((.05, .035, .50), (x, .295, .62), (-8, 0, 0)); k.tube([(x, -.20, .42), (x, -.20, .63), (x, -.14, .66), (x, .27, .66)], .016, 6)
def bin_(k):
    for x, c, h in ((-.27, srgb('#4a4f52'), .13), (.27, srgb('#2f6b4f'), .10)):
        k.mat('panel', (.52, .53, .54)); k.box((.50, .42, .82), (x, 0, .06), bevel=.03, base=True, skip='z-'); k.mat(*DGR); k.box((.44, .36, .06), (x, 0, 0), base=True, skip='z- z+'); k.mat('plain', c); k.box((.52, .44, .14), (x, 0, .88), bevel=.035, base=True); k.mat(*BLK); k.box((.30, .02, h), (x, -.206, .76), skip='y+'); k.mat('plain', c); k.box((.26, .008, .20), (x, -.213, .42), skip='y+'); k.mat(*WHT); k.lathe([(.045, 0), (.065, 0)], 12, (0, 0, 0)) if False else k.box((.09, .004, .09), (x, -.219, .43), (0, 45, 0), skip='y+')
def bike(k, steer=0):
    """공공자전거 한 대. 앞이 -Y"""
    G = srgb('#1f9a55'); W = srgb('#eef0ee'); r = .305; yf, yb = -.53, .50
    for y in (yf, yb):
        with k.at((0, y, r), (0, 90, steer if y < 0 else 0)): k.mat('rubber'); k.lathe([(r-.030, -.016), (r, 0), (r-.030, .016)], 14, smooth=70); k.mat('plain', (.55, .56, .57)); k.lathe([(r-.030, .016), (r-.030, -.016)], 14, smooth=30); k.mat('plain', (.30, .31, .32)); k.cyl(.030, .09, (0, 0, -.045), n=5)
        k.mat('plain', (.50, .51, .52))
        for i in range(5): a = math.pi*i/5; c, s = math.cos(a), math.sin(a); two(k, [(0, y+c*(r-.03)-s*.003, r+s*(r-.03)+c*.003), (0, y+c*(r-.03)+s*.003, r+s*(r-.03)-c*.003), (0, y-c*(r-.03)+s*.003, r-s*(r-.03)-c*.003), (0, y-c*(r-.03)-s*.003, r-s*(r-.03)+c*.003)])
    k.mat('plain', W); k.tube([(0, -.40, .72), (0, -.22, .47), (0, .06, .38), (0, .12, .30)], [.034, .036, .036, .030], 6); k.tube([(0, .12, .29), (0, .20, .58), (0, .225, .70)], .024, 5); k.tube([(0, -.385, .82), (0, yf+.10, .60)], .024, 5); [k.tube([(s*.045, yf+.10, .60), (s*.050, yf, r)], .013, 3) for s in (1, -1)]; [k.tube([(s*.012, .13, .30), (s*.055, yb, r)], .011, 3) for s in (1, -1)]; [k.tube([(s*.012, .20, .56), (s*.055, yb, r)], .009, 3) for s in (1, -1)]
    k.mat('plain', (.18, .19, .20)); k.tube([(0, .225, .70), (0, .245, .84)], .015, 5); k.tube([(0, -.385, .80), (0, -.372, .98)], .015, 5); k.tube([(-.28, -.24, 1.03), (-.22, -.34, 1.03), (0, -.375, .985), (.22, -.34, 1.03), (.28, -.24, 1.03)], .012, 4); k.mat(*BLK); [k.tube([(s*.29, -.215, 1.03), (s*.245, -.32, 1.03)], .017, 5) for s in (1, -1)]; k.loft([[(x*w, y, z) for x, z in ((-1, .855), (1, .855), (.8, .895), (-.8, .895))] for y, w in ((.10, .022), (.20, .045), (.30, .085), (.36, .080))][::-1], smooth=50, caps=True)
    k.mat('plain', G)                                                                  # 초록 흙받이, 체인 덮개, 앞바구니
    for y, a0, a1 in ((yf, 20, 140), (yb, 10, 165)):
        with k.at((0, y, r)):
            q = [((r+.020)*math.cos(math.radians(a)), (r+.020)*math.sin(math.radians(a))) for a in np.linspace(a0, a1, 6)] if y > 0 else [((r+.020)*math.cos(math.radians(a)), (r+.020)*math.sin(math.radians(a))) for a in np.linspace(40, 165, 6)]
            for (y0, z0), (y1, z1) in zip(q, q[1:]): k.face([(-.030, y0, z0), (-.030, y1, z1), (.030, y1, z1), (.030, y0, z0)], smooth=60); k.face([(-.030, y0*.985, z0*.985), (.030, y0*.985, z0*.985), (.030, y1*.985, z1*.985), (-.030, y1*.985, z1*.985)], smooth=60)
    k.box((.022, .46, .11), (.052, .30, .30), (4, 0, 0)); k.mat('plain', (.05, .05, .055)); k.box((.36, .24, .015), (0, -.60, .72)); [k.box((.36, .012, .22), (0, y, .72), (0, 0, 0), base=True, skip='z-') for y in (-.72, -.48)]; [k.box((.012, .24, .22), (x, -.60, .72), base=True, skip='z-') for x in (-.18, .18)]; k.mat('plain', G); k.box((.30, .006, .13), (0, -.729, .83)); k.mat('plain', (.30, .010, .012)); k.box((.05, .03, .035), (0, yb+.31, .56)); k.mat('chrome', (.6, .6, .6)); k.tube([(.07, .12, .29), (.10, .02, .20)], .010, 3); k.tube([(-.07, .12, .29), (-.10, .22, .38)], .010, 3); k.mat(*BLK); [k.box((.09, .05, .02), p) for p in ((.14, .02, .195), (-.14, .22, .385))]
def bikes(k):
    k.mat('plain', (.40, .41, .42)); k.box((4.5, .16, .05), (-.2, -.98, 0), base=True, skip='z-'); G = srgb('#1f9a55')
    for i in range(6): x = -2.05+i*.72; k.mat(*WHT); k.box((.13, .12, .74), (x-.16, -.98, .05), bevel=.03, base=True, skip='z-'); k.mat('plain', G); k.box((.136, .126, .10), (x-.16, -.98, .62)); k.mat('plain', (.4, .95, .6), .8); k.box((.05, .006, .03), (x-.16, -1.045, .72)); k.push((x, -.10, 0), (0, 5, 0)); bike(k, (6, -9, 12, 0, -6, 9)[i]); k.pop()
    k.mat(*WHT); k.box((.62, .12, 1.72), (2.55, -.95, 0), bevel=.03, base=True, skip='z-'); k.mat('plain', G); k.box((.63, .13, .07), (2.55, -.95, .06)); sign(k, .54, 1.08, (2.55, -1.0125, 1.08), 46, .5); sign(k, .54, 1.08, (2.55, -.8875, 1.08), 46, .5, (0, 0, 180))

OR = srgb('#e2561b')
def stool(k, x, y, a=0):
    with k.at((x, y, 0), (0, 0, a)): k.mat('plain', srgb('#c8231c')); k.lathe([(.150, .400), (.155, .425), (.140, .435), (0, .428)], 8, smooth=40); k.loft([[(sx*.14, sy*.14, .40) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(sx*.12, sy*.12, .36) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]][::-1], smooth=0); [k.box((.045, .045, .40), (sx*.13, sy*.13, .20), (sy*-5, sx*5, 0), skip='z-') for sx in (-1, 1) for sy in (-1, 1)]
def pojangmacha(k):
    W, D, H = 2.0, 1.45, 2.05; tr = .09; fr = ('plain', (.45, .46, .47))
    k.mat(*fr); [k.tube([(x, y, 0), (x, y, H)], .020, 6, caps=False) for x in (-W, 0, W) for y in (-D, D)]; k.tube([(-W, 0, 2.62), (W, 0, 2.62)], .02, 6); [k.tube([(-W, y, H), (W, y, H)], .018, 6) for y in (-D, D)]
    def roof(a, b): x = (a-.5)*2*(W+.12); v = abs(2*b-1); y = (b-.5)*2*(D+.18); sag = .055*math.sin(math.pi*2*abs(a*2-1))**2 if 0 < a < 1 else 0; return (x, y, 2.66-.60*v**1.12-sag*(.35+.65*v)*v)
    k.mat('fabric', OR, tr); k.surf(roof, 8, 8, smooth=50, uv=lambda a, b: (a*4, b*3.6)); k.mat('fabric', OR, tr*2.2); k.surf(lambda a, b: Vector(roof(1-a, b))+Vector((0, 0, -.012)), 8, 8, smooth=50)
    for s in (-1, 1):                                                                   # 처마 물결 자락
        for i in range(16):
            x0, x1 = -(W+.12)+2*(W+.12)*i/16, -(W+.12)+2*(W+.12)*(i+1)/16; z = roof(i/16, 0 if s < 0 else 1)[2]; z2 = roof((i+1)/16, 0 if s < 0 else 1)[2]; y = s*(D+.18); k.mat('fabric', OR if i % 2 else srgb('#f1e6d2'), tr); xm = (x0+x1)/2; two(k, [(x0, y, z-.16), (xm, y+s*.01, z-.24), (x1, y, z2-.16), (x1, y, z2), (x0, y, z)])
        yz = [(-(D+.18), 2.06), (-D, .0), (D, .0), (D+.18, 2.06), (0, 2.66)]; k.mat('fabric', OR, tr)
        x = s*(W+.02); q = lambda y0, y1, z0, z1: two(k, [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)])
        q(-D, D, .0, .78); q(-D, -D+.16, .78, 1.75); q(D-.16, D, .78, 1.75); q(-.08, .08, .78, 1.75); two(k, [(x, -D, 1.75), (x, D, 1.75), (x, D, 2.10), (x, 0, 2.62), (x, -D, 2.10)]); k.mat('fabric', srgb('#f1e6d2'), tr); q(-D, D, .74, .80)
    k.mat('fabric', OR, tr); two(k, [(-W, D, 0), (W, D, 0), (W, D, 2.08), (-W, D, 2.08)])
    for x0, x1 in ((-W, -W+.55), (W-.42, W)): n = 5; k.surf(lambda a, b: (mix(x0, x1, a), -D-.03+.05*math.sin(a*14), b*2.02), n, 1, smooth=60, double=True)      # 걷어 올린 앞자락
    sign(k, 3.0, .50, (0, -D-.215, 2.33), 13, .6); k.mat('plain', (.10, .06, .03)); k.box((3.06, .03, .55), (0, -D-.195, 2.33))
    # 조리대, 냄비, 김, 음식, 알전구
    k.mat('metal', (.62, .63, .64), .10); k.box((2.5, .62, .05), (.1, -.62, .86)); k.mat('plain', srgb('#d9d2c4'), .16); k.box((2.4, .54, .84), (.1, -.62, 0), base=True, skip='z- z+'); k.mat('metal', (.5, .5, .5), .25); k.lathe([(.20, .885), (.22, 1.02), (.21, 1.02)], 14, (-.75, -.62, 0)); k.box((.72, .44, .06), (.05, -.62, .91)); k.mat('plain', srgb('#a83016'), .5); k.lathe([(.20, 1.0), (0, 1.005)], 12, (-.75, -.62, 0)); k.box((.64, .36, .02), (.05, -.62, .945)); k.mat('plain', srgb('#d9a55a'), .45); [k.box((.07, .16, .05), (.62+i*.10, -.62+(.02 if i % 2 else -.02), .91), (0, 0, 12*(i % 3)), bevel=.012) for i in range(6)]
    k.mat('plain', srgb('#c9d8d2'), .3); [k.cyl(.035, .24, (-.35+i*.09, -.42, .885), n=7, r2=.030) for i in range(3)]; k.mat('plain', srgb('#2f8a4a'), .35); [k.lathe([(.034, .885), (.034, 1.05), (.013, 1.10), (.013, 1.16), (0, 1.16)], 7, (.98+i*.09, -.42, 0)) for i in range(3)]
    k.mat('plain', srgb('#e8e0cf'), .20); k.box((.95, .60, .03), (-.55, .55, .71)); k.box((.95, .60, .03), (.85, .60, .71)); k.mat(*fr); [k.box((.05, .05, .70), (x, y, 0), base=True, skip='z- z+') for x in (-.55, .85) for y in (.56,)]
    for x, y, a in ((-.95, .15, 10), (-.25, .18, -20), (.50, .18, 5), (1.15, .20, 30), (-1.35, -1.85, 25), (-.55, -1.78, -10), (.35, -1.85, 15)): stool(k, x, y, a)
    k.mat('plain', (1, .78, .42), 1); [k.lathe([(0, -.075), (.045, -.045), (.050, -.010), (.022, .035), (0, .04)], 7, (x, y, 1.98)) for x, y in ((-1.2, -.5), (0, -.5), (1.2, -.5), (-.6, .6), (.7, .6))]; k.mat(*BLK); [k.tube([(x, y, 2.0), (x, y*.3, 2.55)], .005, 3, caps=False) for x, y in ((-1.2, -.5), (0, -.5), (1.2, -.5), (-.6, .6), (.7, .6))]; k.tube([(-2.12, -D-.24, 2.02)]+[(-2.12+4.24*i/8, -D-.24, 2.02-.05*(i % 2)) for i in range(1, 9)], .005, 3); k.mat('plain', (1, .82, .50), 1); [k.lathe([(0, -.05), (.026, -.03), (.026, .0), (0, .02)], 5, (-2.12+4.24*i/8, -D-.24, 1.985-.05*(i % 2))) for i in range(9)]
    k.mat('plain', srgb('#2a62b8')); k.box((.36, .26, .30), (1.70, -1.15, 0), base=True, skip='z-'); k.mat('plain', srgb('#c23a2a')); k.cyl(.16, .62, (1.72, 1.15, 0), n=12)
def parasol(k):
    n = 8; G = srgb('#1f6a45'); a = [2*math.pi*(i+.5)/n for i in range(n)]; R = 2.35; k.mat(*GAL); k.box((.55, .55, .10), (0, 0, 0), bevel=.02, base=True, skip='z-'); k.lathe([(.075, .10), (.072, .55), (.045, .60), (.042, 3.52), (.02, 3.60), (0, 3.62)], 12)
    pt = lambda t, r, z: (r*math.cos(t), r*math.sin(t), z); prof = [(0.0, 3.50), (.7, 3.36), (1.5, 3.10), (R, 2.72)]
    for i in range(n):
        t0, t1 = a[i], a[(i+1) % n]; tm = (t0+(t1 if t1 > t0 else t1+2*math.pi))/2
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            q = lambda t, r, z, d=0: pt(t, r, z) if t != tm else pt(tm, r*math.cos(math.pi/n)*.985, z-.03*r/R)
            for u, v in ((t0, tm), (tm, t1)):
                k.mat('fabric', G); p = [q(u, r1, z1), q(v, r1, z1), q(v, r0, z0), q(u, r0, z0)] if r0 > 0 else [q(u, r1, z1), q(v, r1, z1), (0, 0, z0)]; k.face(p, smooth=28); k.mat('fabric', tuple(c*.55 for c in G)); k.face([(x, y, z-.012) for x, y, z in p[::-1]], smooth=28)
        p0, pm, p1 = pt(t0, R, 2.72), pt(tm, R*math.cos(math.pi/n)*.985, 2.69), pt(t1, R, 2.72); k.mat('fabric', G); [two(k, [(u[0], u[1], u[2]-.20), (v[0], v[1], v[2]-.20), v, u]) for u, v in ((p0, pm), (pm, p1))]; k.mat('plain', (.62, .63, .64)); k.tube([(0, 0, 3.42), pt(t0, R*.62, 3.02), pt(t0, R, 2.70)], .012, 4, caps=False); k.tube([pt(t0, .06, 2.55), pt(t0, R*.55, 3.06)], .010, 4, caps=False)
    k.mat('plain', (.62, .63, .64)); k.lathe([(.075, 2.50), (.075, 2.60)], 10); k.mat('fabric', srgb('#e9e4d4')); k.box((.36, .012, .20), (0, -.060, 1.62)); k.mat('plain', G); k.box((.30, .014, .05), (0, -.060, 1.65))
def board(k, w, h, at, param, back=True):
    x, y, z = at; k.mat(*WHT); b = .035; k.box((w+.02, .05, h+.02), (x, y+.03, z), skip='y+'); k.mat('plain', (.34, .35, .36)); k.face([(x+w/2, y+.056, z-h/2), (x-w/2, y+.056, z-h/2), (x-w/2, y+.056, z+h/2), (x+w/2, y+.056, z+h/2)], smooth=0); [k.box((w-.1, .05, .06), (x, y+.08, z+d*h)) for d in (-.36, -.12, .12, .36)]; sign(k, w, h, (x, y+.004, z), param)
def roadsign(k):
    pole(k, .125, .10, 6.95, n=12); [k.box((4.2, .10, .10), (-2.05, 0, z)) for z in (5.45, 6.35)]; k.mat(*GAL); [k.box((.22, .22, .16), (0, 0, z)) for z in (5.45, 6.35)]; [k.box((.07, .07, 1.7), (x, -.06, 5.9)) for x in (-3.4, -1.2)]; board(k, 3.6, 1.8, (-2.30, -.20, 5.90), 16)
def gantry(k):
    X = 7.0; m = ('plain', (.40, .41, .42))
    for s in (-1, 1): k.push((s*X, 0, 0)); [pole(k, .10, .10, 7.1, (0, y, 0), 10, False, m) for y in (-.32, .32)]; k.mat('concrete', (.5, .5, .49)); k.box((.75, 1.3, .55), (0, 0, 0), base=True, bevel=.03, skip='z-'); k.mat(*m); [k.tube([(0, -.32, z), (0, .32, z+.8)], .030, 5, caps=False) for z in np.arange(.7, 6.0, .95)]; k.pop()
    k.mat(*m); [k.tube([(-X, y, z), (X, y, z)], .055, 8) for y in (-.32, .32) for z in (6.05, 6.95)]
    for i in range(14):
        x0, x1 = -X+i, -X+i+1; u = i % 2
        for y in (-.32, .32): k.tube([(x0, y, 6.05 if u else 6.95), (x1, y, 6.95 if u else 6.05)], .024, 4, caps=False, smooth=0)
        k.tube([(x0, -.32, 6.95), (x1, .32, 6.95)], .020, 4, caps=False, smooth=0); k.tube([(x0, .32, 6.05), (x1, -.32, 6.05)], .020, 4, caps=False, smooth=0); [k.tube([(x0, y, 6.05), (x0, y, 6.95)], .020, 4, caps=False, smooth=0) for y in (-.32, .32)]
    [board(k, 3.6, 1.8, (x, -.52, 6.45), p) for x, p in ((-3.1, 18), (3.1, 20))]; k.mat(*m); [k.box((.06, .16, 1.7), (x+d, -.43, 6.45)) for x in (-3.1, 3.1) for d in (-1.2, 1.2)]
def gate(k):
    X = 7.0; m = ('plain', (.62, .63, .65)); H0, H1 = 5.15, 6.85; NV = srgb('#23283a'); SK = srgb('#e2683c')
    for s in (-1, 1):
        k.push((s*X, 0, 0)); k.mat(*m); [k.tube([(x, y, 0), (x, y, 7.0)], .028, 6) for x in (-.24, .24) for y in (-.24, .24)]; [k.tube([(-.24, y, z), (.24, y, z+.5)], .014, 4, caps=False) for y in (-.24, .24) for z in np.arange(0, 6.9, .5)]; [k.tube([(x, -.24, z), (x, .24, z+.5)], .014, 4, caps=False) for x in (-.24, .24) for z in np.arange(0, 6.9, .5)]
        k.mat(*DGR); k.box((1.5, 1.5, .06), (0, 0, 0), base=True, skip='z-'); k.mat('concrete', (.55, .55, .53)); [k.box((.42, .42, .34), (x, y, .06), bevel=.03, base=True, skip='z-') for x in (-.5, .5) for y in (-.5, .5)]; k.mat('fabric', NV); k.box((.62, .02, 4.4), (0, -.285, 2.75)); k.box((.62, .02, 4.4), (0, .285, 2.75)); k.mat('fabric', SK); [k.box((.624, .024, .50), (0, y, 4.62), (0, 0, 0)) for y in (-.285, .285)]; k.mat('fabric', srgb('#f2c04a')); [k.box((.624, .024, .08), (0, y, 4.28)) for y in (-.285, .285)]; k.pop()
    k.mat(*m); [k.tube([(-X, y, z), (X, y, z)], .028, 6) for y in (-.24, .24) for z in (H0-.05, H1+.10)]; [k.tube([(-X+i*.7, y, H1+.10 if i % 2 else H0-.05), (-X+(i+1)*.7, y, H0-.05 if i % 2 else H1+.10)], .013, 4, caps=False, smooth=0) for i in range(20) for y in (-.24, .24)]
    k.mat('fabric', (.70, .70, .68)); k.box((12.5, .03, 1.64), (0, -.285, 6.0)); k.box((12.5, .03, 1.64), (0, .285, 6.0)); sign(k, 12.5, 1.5625, (0, -.302, 6.0), 40, .30); sign(k, 12.5, 1.5625, (0, .302, 6.0), 40, .30, (0, 0, 180)); k.mat('plain', (.62, .63, .65)); [k.tube([(x, -.24, H1+.08), (x, -.85, H1+.42)], .014, 4) for x in (-4.5, -1.5, 1.5, 4.5)]; k.mat(*BLK); [k.box((.30, .16, .10), (x, -.90, H1+.42), (35, 0, 0)) for x in (-4.5, -1.5, 1.5, 4.5)]; k.mat('plain', NEUT, 1); [k.box((.26, .12, .012), (x, -.900+.0298, H1+.420-.0426), (35, 0, 0), skip='z+') for x in (-4.5, -1.5, 1.5, 4.5)]
def banner_pole(k):
    for s in (1, -1):
        k.mat(*GAL); [k.tube([(s*.05, 0, z), (s*.80, 0, z)], .014, 6) for z in (4.28, 5.92)]; [k.lathe([(.070, z-.05), (.098, z-.05), (.098, z+.05), (.070, z+.05)], 12, smooth=30) for z in (4.28, 5.92)] if s > 0 else None; x = s*.46; w, h = .60, 1.56; n = 4; k.mat('sign', (1, 1, 1), 0, 45); bow = lambda b: .018*math.sin(math.pi*b)
        for i in range(n): b0, b1 = i/n, (i+1)/n; z0, z1 = 5.10-h/2+h*b0, 5.10-h/2+h*b1; f = [(x-w/2, -bow(b0), z0), (x+w/2, -bow(b0), z0), (x+w/2, -bow(b1), z1), (x-w/2, -bow(b1), z1)]; k.face(f, [(0, b0), (1, b0), (1, b1), (0, b1)], 60); k.face([(p[0], p[1]+.004, p[2]) for p in f[::-1]], [(0, b0), (1, b0), (1, b1), (0, b1)], 60)
def cone(k): O = srgb('#e8511a'); k.mat('rubber', (1, 1, 1)); k.box((.38, .38, .035), (0, 0, 0), bevel=.012, base=True, skip='z-'); k.mat('plain', O); k.lathe([(.145, .035), (.118, .18)], 16); k.mat('plain', (.86, .86, .85)); k.lathe([(.118, .18), (.098, .30)], 16); k.mat('plain', O); k.lathe([(.098, .30), (.082, .40)], 16); k.mat('plain', (.86, .86, .85)); k.lathe([(.082, .40), (.064, .50)], 16); k.mat('plain', O); k.lathe([(.064, .50), (.032, .685), (.026, .70)], 16); k.mat(*BLK); k.lathe([(.026, .70), (0, .695)], 16)
def barrier(k):
    prof = [(.24, 0), (.24, .10), (.20, .20), (.105, .48), (.085, .78), (.060, .82)]
    for x0, x1, c in ((-.62, -.02, srgb('#e8511a')), (.02, .62, srgb('#ecebe6'))):
        k.mat('plain', c); ring = lambda x, e=0: [(x, -(y-e), z-(e if z > .5 else 0)) for y, z in prof]+[(x, (y-e), z-(e if z > .5 else 0)) for y, z in prof[::-1]]; k.loft([ring(x0, .015), ring(x0+.03), ring(x1-.03), ring(x1, .015)][::-1], closed=False, smooth=25); k.face(ring(x0, .015), smooth=0); k.face(ring(x1, .015)[::-1], smooth=0); k.mat(*BLK); [k.box((.16, .006, .10), ((x0+x1)/2, s*-.165, .34), (s*-18, 0, 0)) for s in (1, -1)]
    k.mat('indicator'); [k.box((.09, .006, .06), (s*.32, -.094, .70)) for s in (1, -1)]; k.mat('plain', (.9, .9, .9)); k.box((1.1, .004, .07), (0, -.150, .50), (-15, 0, 0)) if False else None
def median(k):
    k.mat('concrete', (.55, .55, .53)); k.box((4.0, .34, .16), (0, 0, 0), base=True, bevel=0, skip='z-'); G = ('plain', (.42, .44, .45))
    for x in (-1, 1): k.mat(*G); k.box((.07, .07, .92), (x, 0, .16), base=True, bevel=.008); k.mat('plain', srgb('#f2b51d')); k.box((.074, .074, .10), (x, 0, .92)); k.mat('indicator'); [k.box((.05, .006, .05), (x, s*.039, .92)) for s in (1, -1)]
    for a, b in ((-2.0, -1.04), (-.96, .96), (1.04, 2.0)): k.mat(*G); [k.box((b-a, .032, .032), ((a+b)/2, 0, z)) for z in (.30, .62, .98)]; n = max(2, int((b-a)/.24)); [k.box((.014, .014, .66), (a+(b-a)*(i+.5)/n, 0, .64), skip='z+ z-') for i in range(n)]
    k.mat('plain', srgb('#f2b51d')); [k.box((.40, .345, .10), (x, 0, .10), skip='z- z+') for x in (-1.6, -.8, 0, .8, 1.6)]
def planter(k):
    k.mat('concrete', (.62, .60, .57)); W, D, H = 1.5, .55, .50; k.loft([[(sx*(W/2-.05), sy*(D/2-.04), 0) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(sx*W/2, sy*D/2, H) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], smooth=0); q = [(sx, sy) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4): a, b = q[i], q[(i+1) % 4]; k.face([(a[0]*W/2, a[1]*D/2, H), (b[0]*W/2, b[1]*D/2, H), (b[0]*(W/2-.05), b[1]*(D/2-.05), H), (a[0]*(W/2-.05), a[1]*(D/2-.05), H)], smooth=0); k.face([(a[0]*(W/2-.05), a[1]*(D/2-.05), H), (b[0]*(W/2-.05), b[1]*(D/2-.05), H), (b[0]*(W/2-.05), b[1]*(D/2-.05), H-.035), (a[0]*(W/2-.05), a[1]*(D/2-.05), H-.035)], smooth=0)
    k.mat('soil'); k.face([(sx*(W/2-.05), sy*(D/2-.05), H-.03) for sx, sy in q], smooth=0); rng = np.random.default_rng(3); C = [srgb(c) for c in ('#e8b71e', '#c2326a', '#f0eee6', '#7a4fb0', '#e06a28')]
    for i in range(26):
        x, y = rng.uniform(-W/2+.10, W/2-.10), rng.uniform(-D/2+.09, D/2-.09); z = H-.02; h = rng.uniform(.10, .20); k.mat('lawn', (.9, 1.1, .8)); a0 = rng.uniform(0, 3)
        for j in range(4): a = a0+j*1.57; two(k, [(x, y, z), (x+.07*math.cos(a-.4), y+.07*math.sin(a-.4), z+h*.6), (x+.11*math.cos(a), y+.11*math.sin(a), z+h*.75), (x+.07*math.cos(a+.4), y+.07*math.sin(a+.4), z+h*.6)])
        k.mat('plain', C[i % 5]); k.lathe([(0, 0), (.050, .022), (.045, .040), (0, .030)], 6, (x+.02, y, z+h), 50)
def kiosk(k):
    W, D, H = 1.25, .80, 2.35; P = ('panel', srgb('#6b6259')); k.mat(*P); k.box((.06, 2*D, H), (-W+.03, 0, 0), base=True, skip='z- z+'); k.box((.06, 2*D, H), (W-.03, 0, 0), base=True, skip='z- z+'); k.box((2*W, .06, H), (0, D-.03, 0), base=True, skip='z- z+'); k.box((2*W-.12, .06, .86), (0, -D+.03, 0), base=True, skip='z-'); k.box((2*W-.12, .06, .34), (0, -D+.03, 2.01), base=True, skip='z+'); k.mat('panel', srgb('#4a443e')); k.box((2*W+.30, 2*D+.30, .14), (0, 0, H), bevel=.03, base=True)
    L = (.80, .78, .72); k.mat('plain', L, .16); w, d = W-.075, D-.075; k.face([(-w, d, .86), (w, d, .86), (w, d, H-.01), (-w, d, H-.01)], smooth=0); k.face([(-w, -d, .86), (-w, d, .86), (-w, d, H-.01), (-w, -d, H-.01)], smooth=0); k.face([(w, d, .86), (w, -d, .86), (w, -d, H-.01), (w, d, H-.01)], smooth=0); k.face([(-w, -d, H-.012), (-w, d, H-.012), (w, d, H-.012), (w, -d, H-.012)], smooth=0); k.mat('plain', NEUT, 1); k.box((1.6, .16, .03), (0, -.2, H-.03), skip='z+')
    k.mat('metal', (.6, .6, .6), .1); k.box((2*W-.1, .56, .04), (0, -D-.12, .88)); k.mat('fabric', srgb('#2f5d4a')); q = lambda a, b: ((a-.5)*2*(W+.05), -D-.80*b, 2.32-.34*b); k.surf(q, 8, 2, smooth=30, flip=True); k.surf(lambda a, b: Vector(q(a, b))-Vector((0, 0, .012)), 8, 2, smooth=30); [two(k, [((a-.5)*2*(W+.05), -D-.80, 1.98-.13), ((a+.125-.5)*2*(W+.05), -D-.80, 1.98-.13), ((a+.125-.5)*2*(W+.05), -D-.80, 1.98), ((a-.5)*2*(W+.05), -D-.80, 1.98)]) for a in np.arange(0, 1, .125)]
    rng = np.random.default_rng(5); C = [srgb(c) for c in ('#c9382c', '#e8c13a', '#2f7cc0', '#3b9a55', '#e8e4da', '#d9762a', '#7a3f8f')]
    for i in range(16): k.mat('plain', C[int(rng.integers(7))], .10); k.box((.12, rng.uniform(.10, .16), rng.uniform(.05, .20)), (-1.08+(i % 8)*.31, -D-.28+(i//8)*.22, .90), base=True, skip='z-')
    for z in (1.15, 1.50, 1.85):
        k.mat('plain', (.6, .58, .52), .2); k.box((2*W-.14, .26, .02), (0, D-.20, z)); [(k.mat('plain', C[int(rng.integers(7))], .32), k.box((.14, .12, rng.uniform(.12, .24)), (-1.02+i*.205, D-.20, z+.01), base=True, skip='z- y+')) for i in range(11)]
    k.mat('plain', srgb('#e8e4da'), .7); k.box((2*W-.3, .03, .24), (0, -D-.02, 2.18), skip='y+'); k.mat('plain', srgb('#b5382c'), .6); k.box((1.3, .034, .10), (0, -D-.022, 2.18), skip='y+')
def utilbox(k):
    c = srgb('#7d8a80'); k.mat('concrete', (.5, .5, .48)); k.box((1.30, .82, .12), (0, 0, 0), base=True, skip='z-'); k.mat('plain', c); k.box((1.20, .72, 1.28), (0, 0, .12), bevel=.02, base=True, skip='z-'); k.box((1.26, .78, .05), (0, 0, 1.40), bevel=.015, base=True); k.mat(*BLK); k.box((.008, .006, 1.16), (0, -.362, .76), skip='y+'); [k.box((.44, .006, .010), (x, -.362, z), skip='y+') for x in (-.30, .30) for z in (1.12, 1.16, 1.20, 1.24, .28, .32, .36)]; k.mat(*DGR); [k.box((.03, .03, .14), (x, -.372, .80), bevel=.006) for x in (-.05, .05)]
    k.mat('plain', YEL); k.box((.20, .006, .18), (-.32, -.363, .82), skip='y+'); k.mat(*BLK); k.face([(-.38, -.3675, .76), (-.26, -.3675, .76), (-.32, -.3675, .87)], smooth=0); k.mat('plain', (.8, .8, .78)); k.box((.26, .006, .12), (.32, -.363, .82), skip='y+')
def ac(k):
    k.mat('plain', (.66, .66, .63)); k.box((.84, .32, .66), (0, 0, .05), bevel=.018, base=True); k.mat(*DGR); [k.box((.07, .34, .05), (x, 0, 0), base=True, skip='z-') for x in (-.28, .28)]; cx, cz = -.12, .38; k.mat(*BLK); k.face([(cx+.255*math.cos(2*math.pi*i/20), -.1605, cz+.255*math.sin(2*math.pi*i/20)) for i in range(20)], smooth=0); k.mat('plain', (.10, .10, .11))
    for i in range(3): a = 2*math.pi*i/3; k.face([(cx+r*math.cos(a+d), -.163, cz+r*math.sin(a+d)) for r, d in ((.05, -.5), (.22, -.15), (.235, .45), (.06, .5))], smooth=0)
    k.mat('plain', (.58, .58, .55)); [k.tube([(cx+r*math.cos(2*math.pi*i/14), -.172, cz+r*math.sin(2*math.pi*i/14)) for i in range(14)], .005, 3, closed=True, smooth=0) for r in (.07, .135, .20, .258)]; [k.box((.50, .008, .008), (cx, -.168, cz), (0, a, 0), skip='y+') for a in (0, 45, 90, 135)]; k.mat(*DGR); [k.box((.12, .004, .012), (.33, -.1615, z), skip='y+') for z in (.60, .56, .52, .48)]; k.mat('plain', (.75, .73, .68)); k.tube([(.42, .02, .20), (.50, .02, .22), (.52, .10, .10), (.52, .22, .02)], .022, 6)
def tank(k, c):
    k.mat('concrete', (.55, .54, .52)); k.box((1.35, 1.35, .22), (0, 0, 0), base=True, skip='z-'); k.mat('plain', c); p = [(.60, .22), (.615, .26)]
    for i in range(5): z = .34+i*.20; p += [(.615, z), (.590, z+.03), (.590, z+.06), (.615, z+.09)]
    p += [(.615, 1.36), (.56, 1.48), (.40, 1.56), (.24, 1.59)]; k.lathe(p, 20, smooth=35); k.mat('plain', tuple(a*.8 for a in c)); k.lathe([(.24, 1.59), (.25, 1.60), (.25, 1.66), (.22, 1.68), (0, 1.69)], 14, smooth=30); k.mat('plain', (.55, .55, .53)); k.tube([(.60, 0, .34), (.72, 0, .34), (.72, 0, .02)], .025, 6); k.tube([(-.2, .60, 1.40), (-.2, .74, 1.40), (-.2, .74, .02)], .022, 6)
def tank_yellow(k): tank(k, srgb('#e0a419'))
def tank_blue(k): tank(k, srgb('#2f6fb8'))
def hvac(k):
    c = (.58, .59, .59); k.mat('concrete', (.5, .5, .49)); [k.box((.25, 1.9, .20), (x, 0, 0), base=True, skip='z-') for x in (-.95, .95)]; k.mat('panel', c); k.box((2.5, 1.8, 1.45), (0, 0, .20), bevel=.02, base=True); k.mat(*DGR); [k.box((.98, .012, 1.05), (x, s*.902, .92)) for x in (-.60, .60) for s in (-1, 1)]; k.mat('plain', (.40, .41, .41)); [k.box((.98, .035, .030), (x, s*.910, .46+i*.115), (s*-30, 0, 0)) for x in (-.60, .60) for s in (-1, 1) for i in range(9)]
    for x in (-.62, .62): k.mat('plain', (.50, .51, .51)); k.lathe([(.50, 1.65), (.47, 1.72), (.47, 1.92), (.50, 1.95), (.47, 1.95), (.45, 1.90), (.45, 1.75)], 20, (x, 0, 0), 30); k.mat(*BLK); k.lathe([(.45, 1.76), (0, 1.76)], 20, (x, 0, 0)); k.mat('plain', (.20, .20, .21)); [k.box((.40, .13, .012), (x+.22*math.cos(a), .22*math.sin(a), 1.83), (20, 0, math.degrees(a))) for a in (0, 1.57, 3.14, 4.71)]; k.lathe([(.08, 1.80), (.08, 1.88), (0, 1.89)], 10, (x, 0, 0)); k.mat('plain', (.45, .46, .46)); [k.tube([(x+r*math.cos(2*math.pi*i/16), r*math.sin(2*math.pi*i/16), 1.955) for i in range(16)], .007, 3, closed=True, smooth=0) for r in (.15, .30, .45)]; [k.box((.94, .012, .012), (x, 0, 1.955), (0, 0, a)) for a in (0, 60, 120)]
    k.mat('metal', (.60, .61, .62)); k.tube([(1.25, .35, .85), (1.62, .35, .85), (1.62, .35, .12)], .11, 10); k.tube([(1.25, -.35, .60), (1.55, -.35, .60), (1.55, -.35, .12)], .07, 8)
def stairhouse(k):
    W, D, H = 1.6, 1.9, 2.55; G = srgb('#2f8a5a'); k.mat('stucco', srgb('#cfc6b4'), dense=1.3); k.box((2*W, 2*D, H), (0, 0, 0), base=True, skip='z- z+'); k.mat('concrete', srgb('#b9b2a2'), dense=0); k.box((2*W+.30, 2*D+.30, .16), (0, 0, H), base=True, skip='z+'); k.mat('concrete', G); k.box((2*W+.30, .12, .18), (0, -D-.09, H+.16), base=True, skip='z-'); k.box((2*W+.30, .12, .18), (0, D+.09, H+.16), base=True, skip='z-'); [k.box((.12, 2*D+.06, .18), (s*(W+.09), 0, H+.16), base=True, skip='z- y+ y-') for s in (1, -1)]; k.face([(-W-.15, -D-.15, H+.17), (W+.15, -D-.15, H+.17), (W+.15, D+.15, H+.17), (-W-.15, D+.15, H+.17)], smooth=0)
    k.box((2*W+.02, 2*D+.02, .22), (0, 0, 0), base=True, skip='z- z+'); k.mat('plain', srgb('#5d6a70')); k.box((.90, .05, 2.02), (-.55, -D-.012, .12), base=True, skip='y+ z-'); k.mat(*GAL); [k.box((.06, .08, 2.08), (-.55+d, -D-.02, .12), base=True, skip='y+ z-') for d in (-.48, .48)]; k.box((1.02, .08, .06), (-.55, -D-.02, 2.17), skip='y+'); k.mat('chrome'); k.box((.10, .06, .025), (-.20, -D-.06, 1.10)); k.mat('plain', (1, .80, .50), .75); k.box((.70, .03, .50), (.78, -D-.006, 1.62), skip='y+'); k.mat(*GAL); k.box((.78, .05, .05), (.78, -D-.02, 1.36), skip='y+'); k.box((.78, .05, .05), (.78, -D-.02, 1.89), skip='y+'); [k.box((.05, .05, .58), (.78+d, -D-.02, 1.62), skip='y+') for d in (-.37, 0, .37)]; k.mat('plain', NEUT, 1); k.box((.20, .10, .08), (-.55, -D-.06, 2.36), skip='y+'); k.mat('concrete', G); k.box((1.3, .60, .12), (-.55, -D-.30, 0), base=True, skip='z- y+'); k.mat('plain', (.72, .72, .70)); k.tube([(W+.05, -D+.3, 0), (W+.05, -D+.3, H-.02)], .045, 7, caps=False)
def billboard(k):
    W, H, z0 = 10., 5., 1.3; m = ('plain', (.30, .31, .32)); k.mat(*m)
    for x in (-4.2, -1.4, 1.4, 4.2): k.box((.14, .14, z0+H-.1), (x, .28, 0), base=True, skip='z-'); k.tube([(x, 2.4, .02), (x, .30, z0+H*.78)], .055, 6, caps=False); k.tube([(x, 2.4, .05), (x, .30, .10)], .045, 6, caps=False); k.tube([(x, 1.3, 2.5), (x, .30, 2.5)], .035, 5, caps=False); k.mat('concrete', (.5, .5, .48)); k.box((.45, .45, .16), (x, .28, 0), base=True, skip='z-'); k.box((.45, .45, .16), (x, 2.4, 0), base=True, skip='z-'); k.mat(*m)
    for z in (z0+.3, z0+1.7, z0+3.2, z0+4.7): k.box((W-.1, .08, .10), (0, .17, z))
    for x0, x1 in ((-4.2, -1.4), (1.4, 4.2)): [k.tube([(x0, 2.36, .1), (x1, .34, z0+H*.75)], .022, 4, caps=False), k.tube([(x1, 2.36, .1), (x0, .34, z0+H*.75)], .022, 4, caps=False)]
    k.mat('panel', (.45, .46, .47)); k.face([(W/2, .12, z0), (-W/2, .12, z0), (-W/2, .12, z0+H), (W/2, .12, z0+H)], smooth=0); k.mat('plain', (.10, .10, .105)); [k.box((W+.16, .22, .10), (0, .03, z)) for z in (z0-.05, z0+H+.05)]; [k.box((.10, .22, H), (s*(W/2+.03), .03, z0+H/2)) for s in (1, -1)]
    k.mat('sign', (1, 1, 1), .10, 0, dense=1.0); k.face([(-W/2, -.02, z0), (W/2, -.02, z0), (W/2, -.02, z0+H), (-W/2, -.02, z0+H)], [(0, 0), (1, 0), (1, 1), (0, 1)], 0); k.mat(*m, dense=0)
    for x in (-3.75, -1.25, 1.25, 3.75): k.mat(*m); k.tube([(x, .1, z0-.05), (x, -1.15, z0-.25)], .022, 5); k.box((.34, .16, .12), (x, -1.22, z0-.20), (-40, 0, 0)); k.mat('plain', NEUT, 1); k.box((.28, .012, .09), (x, -1.178, z0-.149), (50, 0, 0)); k.flood((x, -1.15, z0-.05), (1, .93, .80), 16, to=(x, 0, z0+2.4), cone=130)
def antenna(k):
    k.mat('concrete', (.5, .5, .48)); k.box((.6, .6, .20), (0, 0, 0), base=True, skip='z-'); k.mat(*GAL); k.lathe([(.045, .20), (.040, 3.6), (.022, 3.62), (.020, 5.6), (0, 5.62)], 9); [k.tube([(1.1*math.cos(a), 1.1*math.sin(a), 0), (.04*math.cos(a), .04*math.sin(a), 3.3)], .006, 3, caps=False, smooth=0) for a in (.5, 2.6, 4.7)]
    for z, a, L in ((4.9, 0, 1.5), (4.3, 65, 1.1)):
        with k.at((0, 0, z), (0, 0, a)): k.tube([(0, -L*.6, 0), (0, L*.4, 0)], .012, 4); [k.tube([(-w, y, 0), (w, y, 0)], .007, 3, smooth=0) for y, w in ((-L*.58+i*L*.16, .16+.035*i) for i in range(7))]
    for z, a in ((2.5, 0), (2.5, 120), (2.5, 240)):                                      # 통신사 안테나 판
        with k.at((0, 0, z), (0, 0, a)): k.mat('plain', (.72, .72, .70)); k.box((.26, .10, 1.35), (0, -.30, 0), bevel=.02); k.mat(*GAL); [k.box((.05, .22, .05), (0, -.14, d)) for d in (-.45, .45)]
    k.mat('plain', (.68, .68, .66))
    with k.at((.10, -.10, 1.35), (65, 0, 35)): k.lathe([(0, 0), (.16, .018), (.28, .062), (.34, .10)], 14, smooth=50); k.lathe([(.34, .104), (.28, .066), (.16, .022), (0, .004)], 14, smooth=50); k.mat(*GAL); k.tube([(0, -.30, .09), (0, -.06, .36)], .009, 4); k.box((.05, .05, .08), (0, -.05, .36))
    k.mat('plain', (1, .10, .05), 1); k.lathe([(.030, 5.60), (.035, 5.66), (.02, 5.70), (0, 5.71)], 8)

PARTS = dict(lamp_big=lamp_big, lamp_small=lamp_small, signal=signal, signal_red=signal_red, signal_yellow=signal_yellow, signal_green=signal_green, signal_ped=signal_ped, pole=pole_, busstop=busstop, subway=subway, bollard=bollard, guardrail=guardrail, fence=fence, rail=rail, bench=bench, bin=bin_, bikes=bikes, pojangmacha=pojangmacha, parasol=parasol, roadsign=roadsign, gantry=gantry, gate=gate, banner_pole=banner_pole, cone=cone, barrier=barrier, median=median, planter=planter, kiosk=kiosk, utilbox=utilbox, ac=ac, tank_yellow=tank_yellow, tank_blue=tank_blue, hvac=hvac, stairhouse=stairhouse, billboard=billboard, antenna=antenna)
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; out = {}; k = Kit('street'); k.drop('main'); size = {}
    for n in (a or PARTS):
        k.lights = []; k.smooth = 0; k.dense = 0; k.part(n); PARTS[n](k); k.bake(ao=32, reach=.9, ground=not n.startswith('signal_') or n == 'signal_ped', only=[n]); out.update(k.res); p = k.res[n][0]; size[n] = [round(float(x), 2) for x in (*p.min(0), *p.max(0))]
    k.res = out; k.meta = {'wires': WIRES, 'signal_heads': [[x, -.236, ZS] for x in HEADS], 'lamp_heads': {'lamp_big': [[2.36, 0, 9.95], [-2.36, 0, 9.95]], 'lamp_small': [[0, 0, 4.05]]}, 'box': size}; k.save(None if not a else os.path.join(__import__('tempfile').gettempdir(), 'runboard-seoul', 'street_t.png'))
