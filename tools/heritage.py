# 런보드 서울: 전통 건축과 동상. 실행: Blender -b --factory-startup -P heritage.py -- 이름 [이름 ...] [nopv]
# 지붕(우진각·팔작·사모·맞배·층 사이 띠지붕)은 Roof 하나로 그린다. 공포, 서까래, 막새, 마루도 모든 건물이 함께 쓴다.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import random
PV = os.path.join(__import__('tempfile').gettempdir(), 'runboard-seoul', 'heritage', '')
lerp = lambda a, b, t: a+(b-a)*t
clamp = lambda x, a, b: max(a, min(b, x))

# ---- 색 (선형)
RED, RED2, RED3 = srgb('#853324'), srgb('#6a281c'), srgb('#46201a')      # 석간주: 기둥 / 문짝 / 그늘진 널
G1, G2, G3 = srgb('#3f7f6d'), srgb('#2b6152'), srgb('#62a188')           # 뇌록 / 짙은 뇌록 / 양록
BLU, ORG, CRM = srgb('#2f5f7c'), srgb('#b85a30'), srgb('#d9c9a4')        # 삼청 / 장단 / 마구리
TILE, TILE2 = (.115, .12, .125), (.17, .175, .18)                        # 기와 부재
WHITE = srgb('#ddd8cc')                                                  # 양성바름 회반죽
STONE, STONE2 = (.60, .565, .505), (.52, .49, .44)                       # 낱개 화강석 ('concrete' 에 곱함)
WARM, WARM2 = (1, .70, .40), (1, .60, .30)
DC0, DC1 = .02, 1.18                                                      # 단청 띠의 아래..위. kit 이 두 방향 모두 타일 크기(1.2)로 나누므로 1.2 가 띠 한 폭이다
TPH = .15                                                                # 수키와 줄의 위상(m). giwa 텍스처는 0.15 + 0.3 n 에 수키와 등이 있다

# ---- 세월의 얼룩: 넓은 돌벽과 기와에 완만한 명암을 넣어 텍스처가 되풀이되는 티를 줄인다
from mathutils import noise
AGE = {'ashlar': .20, 'giwa': .26, 'stucco': .10, 'paving': .12}
class HKit(Kit):
    age = True; soil = .16
    def face(s, pts, uvs=None, smooth=None, vcol=None):
        a = AGE.get(s.layer, 0) if s.age is True else s.age or 0; g = s.soil if s.layer in ('ashlar', 'plain') else 0
        if vcol is None and (a or g):
            vcol = []
            for p in pts:
                q = s.M @ Vector(p); n = noise.noise(q*.31)*.65+noise.noise(q*1.07)*.45 if a else 0; c = (1-a*clamp(.5-.8*n, 0, 1))*(1-g*math.exp(-max(0, q.z)/.45)); vcol.append((c, c*(1-.012*a/.2), c*(1-.03*a/.2)))
        return super().face(pts, uvs, smooth, vcol)

# ---- 작은 도우미
def F(k, pts, out, uv=None, sm=0):
    """out 쪽을 보도록 필요하면 뒤집어 넣는다"""
    x = y = z = 0.
    for i in range(len(pts)):
        a, b = pts[i], pts[(i+1) % len(pts)]; x += (a[1]-b[1])*(a[2]+b[2]); y += (a[2]-b[2])*(a[0]+b[0]); z += (a[0]-b[0])*(a[1]+b[1])
    if x*out[0]+y*out[1]+z*out[2] < 0: pts = pts[::-1]; uv = uv[::-1] if uv is not None else None
    k.face(pts, uv, sm)

def slab(k, poly, c0, c1, axis='y', front=True, back=False, skip=(), edge=None):
    """다각형을 두껍게. axis='y': poly=(x,z), c0 가 앞(-Y). axis='x': poly=(앞으로 나온 거리, z). edge: 옆면 색"""
    P = (lambda a, z, c: (a, c, z)) if axis == 'y' else (lambda a, z, c: (c, -a, z)); o = (0, -1, 0) if axis == 'y' else (-1, 0, 0); n = len(poly)
    if front: F(k, [P(a, z, c0) for a, z in poly], o)
    if back: F(k, [P(a, z, c1) for a, z in poly], tuple(-c for c in o))
    sg = 1 if sum(poly[i][0]*poly[(i+1) % n][1]-poly[(i+1) % n][0]*poly[i][1] for i in range(n)) > 0 else -1; col = k.color
    if edge: k.color = edge
    for i in range(n):
        if i in skip: continue
        (a0, z0), (a1, z1) = poly[i], poly[(i+1) % n]; na, nz = (z1-z0)*sg, -(a1-a0)*sg
        F(k, [P(a0, z0, c0), P(a1, z1, c0), P(a1, z1, c1), P(a0, z0, c1)], (na, 0, nz) if axis == 'y' else (0, -na, nz))
    k.color = col

class uvs:
    """안에서 쌓은 면의 uv 를 (su, sv) 배 하고 (ou, ov) 만큼 민다. 돌과 벽돌의 크기를 바꿀 때 쓴다"""
    def __init__(s, k, su, sv=None, ou=0, ov=0): s.k, s.t = k, (su, su if sv is None else sv, ou, ov)
    def __enter__(s): s.P = s.k.cur; s.i = len(s.P.uv); return s.k
    def __exit__(s, *a): su, sv, ou, ov = s.t; s.P.uv[s.i:] = [(u*su+ou, v*sv+ov) for u, v in s.P.uv[s.i:]]

def turn(k, sides):
    """옆마다 돌려서, 안에서는 늘 앞면(-Y)인 것처럼 그린다. 0 앞, 1 오른쪽, 2 뒤, 3 왼쪽"""
    for s in sides:
        with k.at(rot=(0, 0, 90*s)): yield s

def lamp(k, pos, color, power, to=None, cone=150):
    """지금 좌표계(turn, at) 안에서 투광등 놓기. kit 의 flood 는 늘 전체 좌표라 여기서 바꿔 준다"""
    k.flood(k.M @ Vector(pos), color, power, to=k.M @ Vector(to) if to else None, cone=cone)

def grid(k, P, uv, out, sm=0):
    """점 격자 P[행][열] 를 면으로"""
    for j in range(len(P)-1):
        for i in range(len(P[0])-1): F(k, [P[j][i], P[j][i+1], P[j+1][i+1], P[j+1][i]], out, [uv[j][i], uv[j][i+1], uv[j+1][i+1], uv[j+1][i]], sm)

# ---- 지붕
class Roof:
    """X,Y: 처마 가운데의 반폭. xr,yr: 위 끝의 반폭(용마루면 yr=0, 사모면 둘 다 0, 띠지붕이면 위층 벽). z0,z1: 처마 끝과 위 끝의 높이(가운데)
    flare: 안허리곡(추녀 끝이 평면에서 더 나감), lift: 앙곡(추녀 끝이 들림), sag: 용마루 끝이 들림, curve: 지붕면의 오목함, bg: 합각이 시작되는 높이 비율(팔작만 1보다 작다)"""
    def __init__(s, X, Y, z0, z1, xr=0, yr=0, flare=.45, lift=.75, sag=0, curve=.34, bg=1, pw=2.3, kind='hip'):
        s.X, s.Y, s.z0, s.z1, s.xr, s.yr, s.fl, s.lift, s.sag, s.c, s.bg, s.pw, s.kind = X, Y, z0, z1, xr, yr, flare, lift, sag, curve, bg, pw, kind; s.fx = 0 if kind == 'gable' else flare
        b = np.linspace(0, 1, 33); q = [s.loc(0, 0, x) for x in b]; s._b = b; s._v = np.concatenate([[0], np.cumsum([math.hypot(q[i+1][1]-q[i][1], q[i+1][2]-q[i][2]) for i in range(32)])])
    def cx(s, b): return lerp(s.X+s.fx, s.xr, min(b/s.bg, 1))
    def cy(s, b): return lerp(s.Y+s.fl, s.yr, b)
    def L(s, side): return s.cy(0) if side % 2 else s.cx(0)
    def half(s, side, b): return s.cy(b) if side % 2 else s.cx(b)
    def loc(s, side, t, b):
        """옆면 좌표(앞면처럼 본 것)에서 지붕면 위의 점"""
        g = 1-abs(t)**s.pw; z = s.z0+s.lift*abs(t)**s.pw*(1-b)**1.6+(s.z1-s.z0)*(b*(1-s.c)+s.c*b*b)+s.sag*(1 if side % 2 else t*t)*b*b
        return (t*s.cy(b), -(s.cx(b)-s.fx*g*(1-min(b/s.bg, 1))), z) if side % 2 else (t*s.cx(b), -(s.cy(b)-s.fl*g*(1-b)), z)
    def pt(s, side, t, b):
        x, y, z = s.loc(side, t, b); return [(x, y, z), (-y, x, z), (-x, -y, z), (y, -x, z)][side]
    def skin(s, k, nu=(26, 14), nv=8, tint=(1, 1, 1)):
        """기와 면"""
        k.mat('giwa', tint, dense=0)
        for side in turn(k, (0, 2) if s.kind == 'gable' else (0, 1, 2, 3)):
            m = s.bg if side % 2 else 1; mp = (lambda b: b*m) if side % 2 or s.bg == 1 else (lambda b: b*2*s.bg if b < .5 else lerp(s.bg, 1, b*2-1))
            k.surf(lambda a, b: s.loc(side, 2*a-1, mp(b)), nu[side % 2], max(3, nv//2) if side % 2 and s.bg < 1 else nv, uv=lambda a, b: ((2*a-1)*s.half(side, mp(b))+TPH, float(np.interp(mp(b), s._b, s._v))), smooth=50)
    def edge(s, k, sides=(0, 1, 2, 3), step=.3, r=.078, tail=.42, lod=2):
        """처마 끝 막새 줄"""
        for side in turn(k, sides):
            L = s.L(side); n = int((L-.12)/step); b1 = tail/float(s._v[-1]); H1 = s.half(side, b1); A = Vector((1, 0, 0)); seg = 3 if lod > 1 else 2
            for i in range(-n, n+1):
                al = i*step; P = Vector(s.loc(side, al/L, 0)); Q = Vector(s.loc(side, clamp(al/H1, -1, 1), b1)); d = (Q-P).normalized(); N = A.cross(d).normalized(); A2 = d.cross(N)
                an = [math.pi*(1-j/seg) for j in range(seg+1)]; ring = [[c+A2*r*math.cos(t)+N*r*math.sin(t) for t in an] for c in (P-d*.05, Q)]
                k.mat('plain', TILE2 if i % 3 else TILE)
                for j in range(seg): F(k, [ring[0][j], ring[0][j+1], ring[1][j+1], ring[1][j]], N*math.sin((an[j]+an[j+1])/2)+A2*math.cos((an[j]+an[j+1])/2), sm=70)
                c = P-d*.055+N*.012; m = 8 if lod > 1 else 6; k.mat('plain', TILE2); F(k, [c+A2*r*1.12*math.cos(6.2832*j/m)+N*r*1.12*math.sin(6.2832*j/m) for j in range(m)], -d)
                if i < n:
                    k.mat('plain', TILE); a, b = r*.8, step-r*.8; q = [P-d*.03+A2*a+N*.0, P-d*.03+A2*a-N*.055, P-d*.04+A2*(a+b)/2-N*.10, P-d*.03+A2*b-N*.055, P-d*.03+A2*b]
                    if al/L > .5: q = [p+Vector((0, 0, (s.loc(side, min(1, (al+step)/L), 0)[2]-P.z)*w)) for p, w in zip(q, (.1, .1, .5, .9, .9))]
                    if al/L < -.5: q = [p+Vector((0, 0, (s.loc(side, (al+step)/L, 0)[2]-P.z)*w)) for p, w in zip(q, (.1, .1, .5, .9, .9))]
                    F(k, q if lod > 1 else [q[0], q[2]-N*.0, q[4]], -d)
    # ---- 처마 밑
    def _und(s, side, La, Oin):
        L = s.L(side)
        def M(al, f):
            x, y, z = s.loc(side, clamp(al/L, -1, 1), 0); return Vector((lerp(x, clamp(al, -La, La), f), lerp(y, -Oin, f), 0)), z
        return L, M
    def under(s, k, La, Oin, zin, sides=(0, 1, 2, 3), step=.38, nu=(18, 10), lod=2, plain=(), soff=None, raf=None):
        """겹처마: 부연과 서까래, 개판, 평고대. La, Oin: 옆마다 외목도리 줄의 반길이와 거리(짝수 옆 값, 홀수 옆 값). zin: 서까래가 도리에 얹히는 높이. plain: 서까래를 그리지 않을 옆"""
        D = max(.5, s.Y-Oin[0]); soff = soff or srgb('#7d3f2c'); raf = raf or G1; zb = lambda ze, f: ze-.14+f*D*.24; zr = lambda ze, f: lerp(zb(ze, .34)-.18, zin, (f-.34)/.66)
        for side in turn(k, sides):
            L, M = s._und(side, La[side % 2], Oin[side % 2]); n = nu[side % 2]; A = [L*(2*i/n-1) for i in range(n+1)]; bare = side in plain
            def row(f, zf): return [Vector((p.x, p.y, zf(z))) for p, z in (M(a, f) for a in A)]
            k.mat('wood', G2 if bare else soff, dense=0); up = [[(a, 0) for a in A], [(a, 1) for a in A]]
            if bare: R = [row(.03, lambda z: z-.12), row(.34, lambda z: zr(z, .34)-.05), row(1.02, lambda z: zin)]; grid(k, R, [[(a, j) for a in A] for j in range(3)], (0, 0, -1), 40); continue
            grid(k, [row(.03, lambda z: z-.12), row(.42, lambda z: zb(z, .42))], up, (0, 0, -1), 40); grid(k, [row(.33, lambda z: zr(z, .33)), row(.7, lambda z: zr(z, .7)), row(1.04, lambda z: zr(z, 1.04))], [[(a, j) for a in A] for j in range(3)], (0, 0, -1), 40)
            k.mat('wood', RED); grid(k, [row(.045, lambda z: z-.17), row(.045, lambda z: z-.03)], up, (0, -1, 0)); grid(k, [row(.325, lambda z: zr(z, .33)-.02), row(.325, lambda z: zb(z, .33)-.10)], up, (0, -1, 0))
            m = int((L-.22)/step)
            for i in range(-m, m+1):
                al = i*step; p0, ze = M(al, .06); p1, _ = M(al, .42); d = (p1-p0).normalized(); lat = Vector((-d.y, d.x, 0))*.055; a, b = Vector((p0.x, p0.y, zb(ze, .06))), Vector((p1.x, p1.y, zb(ze, .42))); dn = Vector((0, 0, -.13))
                k.mat('wood', raf); F(k, [a+lat+dn, b+lat+dn, b-lat+dn, a-lat+dn], (0, 0, -1)); F(k, [a+lat, b+lat, b+lat+dn, a+lat+dn], lat); F(k, [a-lat, b-lat, b-lat+dn, a-lat+dn], -lat)
                k.mat('wood', srgb('#a9bd9c')); F(k, [a+lat, a-lat, a-lat+dn, a+lat+dn], -d)
                p0, ze = M(al, .315); p1, _ = M(al, 1.02); d = (p1-p0).normalized(); lat = Vector((-d.y, d.x, 0)); a, b = Vector((p0.x, p0.y, zr(ze, .315)-.085)), Vector((p1.x, p1.y, zr(ze, 1.02)-.085)); r = .083
                c = [lat*r*math.cos(t)-Vector((0, 0, r*math.sin(t))) for t in ([0, 1.047, 2.094, 3.1416] if lod > 1 else [0, 1.5708, 3.1416])]; k.mat('wood', raf)
                for j in range(len(c)-1): F(k, [a+c[j], a+c[j+1], b+c[j+1], b+c[j]], c[j]+c[j+1]+Vector((0, 0, -.01)), sm=70)
                k.mat('wood', srgb('#c78c66')); F(k, [a+lat*r*math.cos(t)+Vector((0, 0, r*math.sin(t))) for t in [1.0472*j for j in range(6)]], -d)
            # 추녀와 사래, 토수
            pth = []
            for f in (1.05, .7, .34, .1, -.02): p, ze = M(L, f); pth.append((p.x, p.y, (zr(ze, f) if f >= .34 else zb(ze, f)-.02)-.12))
            k.mat('wood', G2, dense=0); k.tube(pth, 0, sq=(.22, .30)); e = Vector(pth[-1]); d = (e-Vector(pth[-2])).normalized()
            k.mat('plain', TILE2); l = Vector((-d.y, d.x, 0)).normalized(); u = l.cross(d)*-1; u = u if u.z > 0 else -u
            k.loft([[e+d*a+l*w*x+u*(c+h*y) for x, y in ((-1, -1), (1, -1), (1.1, .2), (.6, 1), (-.6, 1), (-1.1, .2))] for a, w, h, c in ((-.04, .13, .17, 0), (.14, .16, .20, .02), (.30, .13, .15, .03), (.38, .10, .10, .09), (.46, .06, .05, .15))], caps=True, smooth=30)
    def under1(s, k, La, Oin, zin, sides=(0, 1, 2, 3), step=.38, nu=(14, 8), wood=None, r=.062, plain=(2,)):
        """홑처마(살림집): 둥근 서까래와 회벽 앙토, 평고대"""
        wood = wood or srgb('#6e4c33')
        for side in turn(k, sides):
            L, M = s._und(side, La[side % 2], Oin[side % 2]); n = nu[side % 2]; A = [L*(2*i/n-1) for i in range(n+1)]; zr = lambda ze, f: lerp(ze-.13, zin, f)
            if s.kind == 'gable': M0 = M; M = lambda al, f: (lambda p, z: (Vector((al, p.y, 0)), z))(*M0(al, f))
            def row(f, dz): return [Vector((p.x, p.y, zr(z, f)+dz)) for p, z in (M(a, f) for a in A)]
            up = [[(a, 0) for a in A], [(a, 1) for a in A]]; k.mat('stucco', srgb('#cfc6b2'), dense=0); grid(k, [row(.04, 0), row(1.02, 0)], up, (0, 0, -1), 40); k.mat('wood', wood); grid(k, [row(.03, -.05), row(.03, .08)], up, (0, -1, 0)); m = -1 if side in plain else int((L-.18)/step)
            for i in range(-m, m+1):
                al = i*step; p0, ze = M(al, .06); p1, _ = M(al, 1.02); d = (p1-p0).normalized(); lat = Vector((-d.y, d.x, 0)); a, b = Vector((p0.x, p0.y, zr(ze, .06)-r)), Vector((p1.x, p1.y, zr(ze, 1.02)-r)); c = [lat*r*math.cos(t)-Vector((0, 0, r*math.sin(t))) for t in (0, 1.5708, 3.1416)]
                for j in range(2): F(k, [a+c[j], a+c[j+1], b+c[j+1], b+c[j]], c[j]+c[j+1]+Vector((0, 0, -.01)), sm=95)
                F(k, [a+lat*r*math.cos(t)+Vector((0, 0, r*math.sin(t))) for t in [1.2566*j for j in range(5)]], -d)
            if s.kind != 'gable': k.tube([(*M(L, f)[0].xy, zr(M(L, f)[1], f)-.09) for f in (1.02, .5, .02)], 0, sq=(.14, .20))
    # ---- 마루
    def ridge(s, n=14): return [(s.xr*(2*i/n-1), 0, s.z1+s.sag*(2*i/n-1)**2) for i in range(n+1)]
    def hip(s, c, b): return Vector(s.pt(c, 1, b))

def maru(k, path, w, h, cap=.09, white=True, sink=.18, ends=(1, 1), hs=None):
    """마루 한 줄: 흰 회반죽(white) 또는 기와 켜 몸체에 수키와 덮개. hs: 점마다의 높이"""
    P = [Vector(p) for p in path]; n = len(P); H = hs or [h]*n; R = []; D = [0]
    for i in range(1, n): D.append(D[-1]+(P[i]-P[i-1]).length)
    for i in range(n):
        T = P[min(i+1, n-1)]-P[max(i-1, 0)]; l = Vector((-T.y, T.x, 0)).normalized(); R.append((l, T.normalized()))
    sec = lambda i: [(-w/2, -sink), (-w*.43, H[i]*.55), (-w/2, H[i])]; top = [(-w/2-.045, -.02), (-w*.36, cap*.75), (0, cap), (w*.36, cap*.75), (w/2+.045, -.02)]
    for i in range(n-1):
        for sg in (1, -1):
            for j in range(2):
                q = [P[i]+R[i][0]*sg*sec(i)[j][0]+Vector((0, 0, sec(i)[j][1])), P[i+1]+R[i+1][0]*sg*sec(i+1)[j][0]+Vector((0, 0, sec(i+1)[j][1])), P[i+1]+R[i+1][0]*sg*sec(i+1)[j+1][0]+Vector((0, 0, sec(i+1)[j+1][1])), P[i]+R[i][0]*sg*sec(i)[j+1][0]+Vector((0, 0, sec(i)[j+1][1]))]
                if white: k.mat('stucco', WHITE, dense=0)
                else: k.mat('shutter', TILE2, dense=0)
                F(k, q, R[i][0]*-sg, [(D[i], sec(i)[j][1]), (D[i+1], sec(i+1)[j][1]), (D[i+1], sec(i+1)[j+1][1]), (D[i], sec(i)[j+1][1])], 0)
        k.mat('plain', TILE, dense=0)
        for j in range(4): F(k, [P[i]+R[i][0]*top[j][0]+Vector((0, 0, H[i]+top[j][1])), P[i+1]+R[i+1][0]*top[j][0]+Vector((0, 0, H[i+1]+top[j][1])), P[i+1]+R[i+1][0]*top[j+1][0]+Vector((0, 0, H[i+1]+top[j+1][1])), P[i]+R[i][0]*top[j+1][0]+Vector((0, 0, H[i]+top[j+1][1]))], (0, 0, 1), sm=50)
    for e, i in zip(ends, (0, n-1)):
        if e: s = [(-w/2, -sink), (w/2, -sink), (w/2+.03, H[i]), (0, H[i]+cap), (-w/2-.03, H[i])]; k.mat('plain', TILE2); F(k, [P[i]+R[i][0]*a+Vector((0, 0, b)) for a, b in s], R[i][1]*(-1 if i == 0 else 1))

# ---- 지붕 위 장식 (옆모습 다각형을 도톰하게)
CHWI = [(0, 0), (1.0, 0), (1.13, .32), (1.04, .78), (1.16, 1.12), (1.10, 1.48), (.86, 1.72), (.56, 1.74), (.42, 1.58), (.55, 1.44), (.72, 1.40), (.72, 1.2), (.54, 1.04), (.30, 1.0), (.04, .94), (-.14, .76), (.03, .60), (.14, .50), (-.06, .38), (-.02, .2)]     # 취두: 용마루를 문 머리와 말려 올라간 꼬리
YONG = [(0, 0), (.50, 0), (.72, .10), (.60, .24), (.78, .34), (.84, .52), (.66, .62), (.56, .80), (.42, .74), (.40, .94), (.26, .80), (.10, .86), (.12, .60), (-.02, .42)]       # 용두: 추녀 쪽을 보는 머리
def orn(k, poly, th, loc, az=0, sc=1, col=TILE2, inset=.80):
    """장식 하나. az: 다각형의 +x 가 향하는 방위(도)"""
    cx = sum(p[0] for p in poly)/len(poly); cz = sum(p[1] for p in poly)/len(poly); In = [(lerp(cx, x, inset), lerp(cz, z, inset)) for x, z in poly]; n = len(poly)
    with k.at(loc, (0, 0, az), sc):
        k.mat('plain', col, dense=0)
        for sg in (-1, 1):
            F(k, [(x, sg*th/2, z) for x, z in In], (0, sg, 0))
            for i in range(n): j = (i+1) % n; a, b = poly[i], poly[j]; F(k, [(a[0], sg*th*.28, a[1]), (b[0], sg*th*.28, b[1]), (In[j][0], sg*th/2, In[j][1]), (In[i][0], sg*th/2, In[i][1])], (b[1]-a[1], sg*2*math.hypot(b[0]-a[0], b[1]-a[1]), a[0]-b[0]))
        slab(k, poly, -th*.28, th*.28, front=False)
def japsang(k, p, az, h=.42, first=False):
    """잡상 하나"""
    with k.at(p, (0, 0, az), h/.42):
        k.mat('plain', TILE2, dense=0); k.lathe([(.12, 0), (.12, .11), (.05, .25), (.07, .33), (0, .42)] if not first else [(.13, 0), (.13, .12), (.05, .30), (.14, .39), (0, .50)], 5, smooth=50)
        k.box((.09, .05, .06), (.09, 0, .15), skip='x- z-'); k.box((.07, .05, .05), (.06, 0, .33), skip='x- z- z+')

def dress(k, R, corners=(0, 1, 2, 3), n=7, b0=.98, bm=.44, w=.34, h=.52, top=False, white=True, yh=.9, figs=(0, 1, 2, 3)):
    """추녀마루, 용두, 잡상. b0: 마루가 시작되는 위쪽, bm: 용두 자리"""
    for c in corners:
        az = math.degrees(math.atan2(*(R.hip(c, 0)-R.hip(c, .5)).yx)); B = [lerp(b0, bm, i/5) for i in range(6)]
        maru(k, [R.hip(c, b) for b in B], w, h, white=white, ends=(0, 1)); B2 = [lerp(bm, .03, i/5) for i in range(6)]; maru(k, [R.hip(c, b) for b in B2], w*.92, h*.5, white=white, ends=(0, 1))
        p = R.hip(c, bm); orn(k, YONG, .30, p+Vector((0, 0, h*.55)), az, yh)
        if c in figs:
            a, b = R.hip(c, bm-.07), R.hip(c, .05); run = (b-a).length; m = min(n, int(run/.36))
            for i in range(m): japsang(k, R.hip(c, lerp(bm-.10, .05, (m-1-i)/max(1, m-1)))+Vector((0, 0, h*.5+.07)), az, .44 if i else .52, i == 0)

# ---- 공포
def gongpo(k, lod=2, e=.33, diag=False):
    """다포 한 조를 원점(평방 윗면, 기둥 줄)에 놓는다. 앞(-Y)으로 두 걸음 나온다. 높이 1.35 m. diag: 귀포의 대각 살미만"""
    h = .19; Z = [.20+.21*i for i in range(5)]; k.mat('wood', G1, dense=0)
    def arm(L, o, z, col=G1):
        c = h*.95; k.mat('wood', col); q = [(-L/2, z+h), (-L/2, z+h*.5), (-L/2+c, z), (L/2-c, z), (L/2, z+h*.5), (L/2, z+h)]
        slab(k, q if lod > 1 else [q[0], q[2], q[3], q[5]], -o-.06, -o+.06, skip=(5,) if lod > 1 else (3,), edge=ORG)
    def tongue(o, z, tip=.34, up=1, col=G1, w=.12):
        q = [(0, z), (o+.06, z), (o+.06+tip*.55, z+.02), (o+.06+tip, z+(.17 if up else -.03)), (o+.06+tip*.5, z+.15), (o+.02, z+h), (0, z+h)]
        if lod < 2: q = [(0, z), (o+.08, z), (o+.06+tip, z+(.16 if up else 0)), (o+.02, z+h), (0, z+h)]
        k.mat('wood', col); slab(k, q, -w/2, w/2, 'x', True, True, skip=(len(q)-1, len(q)-2), edge=CRM if lod > 1 else G3)
    def soro(xs, o, z):
        k.mat('wood', ORG)
        for x in xs: k.box((.17, .15, .10), (x, -o-.01, z-.05), skip='z+ y+' if lod > 1 else 'z+ z- y+')
    if diag:
        for i, o in enumerate((e, 2*e, 2*e)): tongue(o*1.414, Z[i], .42, i < 2, G1, .15)
        return
    k.mat('wood', RED); k.box((.40, .36, .20), (0, 0, .10), skip='z+ z- y+')
    if lod > 1: arm(.86, 0, Z[0]); arm(1.24, 0, Z[1], G2)
    else: arm(1.0, 0, Z[0], G2)
    arm(.86, e, Z[1], G3); arm(1.24, e, Z[2], G1) if lod > 1 else None; arm(.86, 2*e, Z[2], G3); arm(1.24, 2*e, Z[3], BLU if lod > 1 else G1)
    tongue(e, Z[0]); tongue(2*e, Z[1]); tongue(2*e, Z[2], .40, 0, G3)
    if lod > 1: tongue(2*e, Z[3], .22, 1, G1)
    if lod > 1: soro((-.36, .36), e, Z[2]); soro((-.54, 0, .54), e, Z[3]); soro((-.36, .36), 2*e, Z[3]); soro((-.54, 0, .54), 2*e, Z[4])
    else: soro((-.36, .36), e, Z[2]); soro((-.5, 0, .5), 2*e, Z[4])

def ikgong(k, lod=1):
    """이익공 한 조. 원점은 창방 윗면. 높이 .62"""
    k.mat('wood', RED, dense=0); k.box((.34, .32, .16), (0, 0, .08), skip='z+ z- y+'); k.mat('wood', G1); slab(k, [(-.55, .40), (-.55, .30), (-.38, .20), (.38, .20), (.55, .30), (.55, .40)], -.07, .07, skip=(5,), edge=ORG)
    for z, tip in ((-.22, .46), (.06, .50)): k.mat('wood', G3 if z > 0 else G1); slab(k, [(0, z), (.20, z), (.20+tip*.6, z+.04), (.20+tip, z+.22), (.20+tip*.5, z+.20), (.18, z+.26), (0, z+.26)], -.065, .065, 'x', True, True, skip=(5, 6), edge=CRM)
def hwaban(k):
    """창방 위 칸 가운데의 화반"""
    k.mat('wood', G3, dense=0); slab(k, [(-.16, 0), (.16, 0), (.34, .30), (.20, .40), (-.20, .40), (-.34, .30)], -.05, .05, skip=(0, 3), edge=ORG)

def bays(xs, n):
    """기둥 줄 xs 사이에 공간포 n[i] 개씩 넣은 위치"""
    p = [xs[0]]
    for i in range(len(xs)-1): m = n[i] if hasattr(n, '__len__') else n; p += [lerp(xs[i], xs[i+1], j/(m+1)) for j in range(1, m+2)]
    return p

def beam(k, side, La, o, z0, z1, t, layer='dancheong', col=(1, 1, 1), bottom=True, dense=1.4):
    """벽 줄을 따라가는 보. o: 앞면까지의 거리"""
    k.mat(layer, col, dense=dense); a = La; F(k, [(-a, -o, z0), (a, -o, z0), (a, -o, z1), (-a, -o, z1)], (0, -1, 0), [(-a, DC0), (a, DC0), (a, DC1), (-a, DC1)] if layer == 'dancheong' else None)
    if bottom: k.mat('wood', G2, dense=dense); F(k, [(-a, -o, z0), (a, -o, z0), (a, -o+t, z0), (-a, -o+t, z0)], (0, 0, -1))
    k.dense = 0

GH = {'dapo': (.20, 1.35, .66), 'ik': (0, .62, .30)}                      # 공포 종류 -> 평방 두께, 공포 높이, 외목도리가 나온 거리
def zin_of(zc, br='dapo'): return zc+GH[br][0]+GH[br][1]
def story(k, xs, ys, zf, zc, R, nb=(4, 1), lod=2, full=(0, 1, 2, 3), cr=.23, step=.38, edge_lod=None, inner=None, nu=(18, 10), panel=None, br='dapo', tint=(1, 1, 1), skin=(26, 14)):
    """기둥과 창방·평방, 공포, 겹처마, 기와를 갖춘 한 층. zf: 바닥, zc: 창방 윗면, nb: (앞뒤 칸마다 공간포, 옆 칸마다 공간포), full: 공포와 서까래를 갖출 옆, br: 'dapo' 또는 'ik'(익공)"""
    X, Y = xs[-1], ys[-1]; pb, gh, pj = GH[br]; zb = zc+pb; zin = zb+gh; La = (X+pj, Y+pj); Oin = (Y+pj, X+pj)
    # 기둥
    k.mat('wood', RED, dense=.9); pts = {(x, y) for x in xs for y in ys if x in (xs[0], xs[-1]) or y in (ys[0], ys[-1])} | set(inner or [])
    for x, y in sorted(pts): k.cyl(cr, zc-zf-.02, (x, y, zf), n=10, r2=cr*.92, caps=False)
    for side in turn(k, (0, 1, 2, 3)):
        a, o = (X, Y) if side % 2 == 0 else (Y, X)
        beam(k, side, a+.24, o+.12, zc-.40, zc, .24)
        if pb: beam(k, side, a+.36, o+.20, zc, zb, .40)
        k.mat('wood', panel or srgb('#5d2b20'), dense=1.5); F(k, [(-a, -o-.0, zb), (a, -o, zb), (a, -o, zin+.1), (-a, -o, zin+.1)], (0, -1, 0)); k.dense = 0
        beam(k, side, a+pj, o+pj+.10, zin-(.40 if pb else .30), zin-.10, .22, bottom=side in full)
    k.part('_g'); gongpo(k, lod) if pb else ikgong(k, lod); k.part('_d'); gongpo(k, lod, diag=True) if pb else ikgong(k, lod); k.part('main'); rz = lambda a: Matrix.Rotation(math.radians(a), 4, 'Z'); m = []; md = []
    for side in full:
        a, o, P = (X, Y, bays(xs, nb[0])) if side % 2 == 0 else (Y, X, bays(ys, nb[1])); m += [rz(90*side) @ Matrix.Translation((p, -o, zb)) for p in P]; md += [rz(90*side) @ Matrix.Translation((a, -o, zb)) @ rz(45)]
        if (side-1) % 4 not in full: md += [rz(90*side) @ Matrix.Translation((-a, -o, zb)) @ rz(-45)]
    k.copy('_g', m); k.copy('_d', md); k.drop('_g'); k.drop('_d')
    if not pb:
        for side in turn(k, full):
            o, q = (Y, xs) if side % 2 == 0 else (X, ys)
            for a, b in zip(q, q[1:]):
                with k.at(((a+b)/2, -o, zb)): hwaban(k)
    R.under(k, La, Oin, zin, step=step, lod=lod, nu=nu, plain=[s for s in range(4) if s not in full]); R.skin(k, skin, tint=tint); R.edge(k, full, lod=edge_lod or lod)
    rest = [s for s in range(4) if s not in full]
    if rest: R.edge(k, rest, step=.6, r=.12, lod=1)
    return zb, zin

def panmun(k, side, bay, o, z0, z1, w=1.15, col=RED2):
    """판문: 칸마다 널문 여러 짝과 문설주"""
    for a, b in bay:
        n = max(2, round((b-a)/w)); s = (b-a)/n; k.mat('wood', RED, dense=0)
        F(k, [(a, -o-.05, z0), (b, -o-.05, z0), (b, -o-.05, z0+.16), (a, -o-.05, z0+.16)], (0, -1, 0)); F(k, [(a, -o-.05, z1-.12), (b, -o-.05, z1-.12), (b, -o-.05, z1), (a, -o-.05, z1)], (0, -1, 0))
        for i in range(n):
            x = a+s*i; k.mat('planks', col, dense=1.2); q = [(x+.07, -o-.02, z0+.16), (x+s-.07, -o-.02, z0+.16), (x+s-.07, -o-.02, z1-.12), (x+.07, -o-.02, z1-.12)]; F(k, q, (0, -1, 0), [(p[2], p[0]) for p in q])
            k.mat('wood', RED, dense=0); k.box((.14, .10, z1-z0), (x, -o, (z0+z1)/2), skip='z+ z- y+'); zz = lerp(z0+.16, z1-.12, .5); k.mat('wood', RED3); k.box((s-.14, .04, .07), (x+s/2, -o-.02, zz), skip='x+ x- y+')

# ---- 돌
def brick(k, su=4.4, sv=4.0): return uvs(k, su, sv)                      # 'ashlar' 를 줄여 전돌로 쓴다
JEON = (.44, .47, .52)
def yukchuk(k, W, D, H, bat, arch, zs, step=1.15, rows=(3, 5), tint=(1, 1, 1), chamber=2.6, seed=1):
    """육축. bat: 높이 1 m 에 들어가는 기울기. arch: [(가운데 x, 반폭, 홍예가 솟는 높이)], zs: 홍예가 시작되는 높이"""
    rnd = random.Random(seed); wx = lambda z: W/2-bat*z; dy = lambda z: D/2-bat*z; na = 14; xs = [(-W/2, zs, 0)]; cur = -W/2
    for xc, hw, hh in sorted(arch)+[(W/2+0, 0, 0)]:
        n = max(1, round((xc-hw-cur)/step)); xs += [(lerp(cur, xc-hw, i/n), zs, 0) for i in range(1, n+1)]
        if hw: xs += [(xc-hw*math.cos(math.pi*i/na), zs+hh*math.sin(math.pi*i/na), 1) for i in range(1, na+1)]; cur = xc+hw
    lo = [zs*i/rows[0] for i in range(rows[0]+1)]; up = [i/rows[1] for i in range(rows[1]+1)]; last = len(xs)-1
    for side in turn(k, (0, 2)):
        k.mat('ashlar', tint, dense=0); X = lambda i, z: -wx(z) if i == 0 else wx(z) if i == last else xs[i][0]
        for i in range(last):
            Z0, Z1 = [zs+(H-zs)*f if xs[i][1] == zs else xs[i][1]+(H-xs[i][1])*f for f in up], [xs[i+1][1]+(H-xs[i+1][1])*f for f in up]
            for j in range(rows[1]): q = [(X(i, Z0[j]), Z0[j]), (X(i+1, Z1[j]), Z1[j]), (X(i+1, Z1[j+1]), Z1[j+1]), (X(i, Z0[j+1]), Z0[j+1])]; F(k, [(x, -dy(z), z) for x, z in q], (0, -1, 0), q)
            if not xs[i+1][2]:
                for j in range(rows[0]): q = [(X(i, lo[j]), lo[j]), (X(i+1, lo[j]), lo[j]), (X(i+1, lo[j+1]), lo[j+1]), (X(i, lo[j+1]), lo[j+1])]; F(k, [(x, -dy(z), z) for x, z in q], (0, -1, 0), q)
        # 홍예석과 문설주 돌
        for xc, hw, hh in arch:
            def stone(q):
                c = rnd.uniform(.93, 1.05); k.mat('concrete', tuple(min(1, v*c) for v in STONE), dense=0); mx = sum(p[0] for p in q)/4; mz = sum(p[1] for p in q)/4
                o = [(x, -dy(z)-.005, z) for x, z in q]; f = [(lerp(mx, x, .955), -dy(z)-.055, lerp(mz, z, .955)) for x, z in q]; F(k, f, (0, -1, 0))
                for i in range(4): j = (i+1) % 4; F(k, [o[i], o[j], f[j], f[i]], ((q[i][0]+q[j][0])/2-mx, -.3, (q[i][1]+q[j][1])/2-mz))
            m = 13 if hw > 2.5 else 11; r1 = 1+.66/hw; A = [math.pi*i/m for i in range(m+1)]
            for i in range(m): stone([(xc-hw*math.cos(a)*r, zs+hh*math.sin(a)*(1+(r-1)*hw/hh)) for a, r in ((A[i], 1), (A[i], r1), (A[i+1], r1), (A[i+1], 1))])
            for sg in (-1, 1):
                for j in range(3): w = .66 if j % 2 else .95; stone([(xc+sg*hw, zs*j/3), (xc+sg*(hw+w), zs*j/3), (xc+sg*(hw+w), zs*(j+1)/3), (xc+sg*hw, zs*(j+1)/3)])
        # 앞뒤 홍예 통로
        for xc, hw, hh in arch:
            k.mat('ashlar', tint, dense=0); prof = [(xc-hw, 0), (xc-hw, zs/2)]+[(xc-hw*math.cos(math.pi*i/na), zs+hh*math.sin(math.pi*i/na)) for i in range(na+1)]+[(xc+hw, zs/2), (xc+hw, 0)]; Ld = [0]
            for a, b in zip(prof, prof[1:]): Ld.append(Ld[-1]+math.dist(a, b))
            yy = lambda z, f: lerp(-dy(z)-.05, -D/2+chamber, f)
            for i in range(len(prof)-1):
                a, b = prof[i], prof[i+1]; nrm = (-(b[1]-a[1]), 0, b[0]-a[0]); nrm = (b[1]-a[1], 0, -(b[0]-a[0]))
                for f in (0, .5): F(k, [(a[0], yy(a[1], f), a[1]), (b[0], yy(b[1], f), b[1]), (b[0], yy(b[1], f+.5), b[1]), (a[0], yy(a[1], f+.5), a[1])], nrm, [(yy(a[1], f), Ld[i]), (yy(b[1], f), Ld[i+1]), (yy(b[1], f+.5), Ld[i+1]), (yy(a[1], f+.5), Ld[i])], 40)
            # 안쪽 방의 막음벽 (홍예 둘레)
            cw, ct = hw+.32, zs+hh+.32
            if side == 2:
                y = -D/2+chamber; A2 = [(xc-hw*math.cos(math.pi*i/na), zs+hh*math.sin(math.pi*i/na)) for i in range(na+1)]
                for a, b in zip(A2, A2[1:]): F(k, [(a[0], y, a[1]), (b[0], y, b[1]), (b[0], y, ct), (a[0], y, ct)], (0, 1, 0))
                for sg in (-1, 1): F(k, [(xc+sg*hw, y, 0), (xc+sg*cw, y, 0), (xc+sg*cw, y, ct), (xc+sg*hw, y, ct)], (0, 1, 0))
    # 안쪽 방: 벽, 단청 천장, 열어 둔 문짝, 바닥
    y0, y1 = -D/2+chamber, D/2-chamber
    for xc, hw, hh in arch:
        cw, ct = hw+.32, zs+hh+.32; k.mat('ashlar', tint, dense=1.6)
        for sg in (-1, 1): F(k, [(xc+sg*cw, y0, 0), (xc+sg*cw, y1, 0), (xc+sg*cw, y1, ct), (xc+sg*cw, y0, ct)], (-sg, 0, 0))
        k.mat('wood', srgb('#4f8a76'), dense=1.6); F(k, [(xc-cw, y0, ct), (xc+cw, y0, ct), (xc+cw, y1, ct), (xc-cw, y1, ct)], (0, 0, -1)); k.dense = 0
        for i in range(5): k.mat('wood', ORG if i % 2 else BLU); k.box((2*cw, .16, .16), (xc, lerp(y0, y1, (i+.5)/5), ct-.08), skip='z+ x+ x-')
        for sg in (-1, 1): k.mat('planks', RED2, dense=1.4); k.box((.12, hw*.98, ct-.25), (xc+sg*(cw-.10), y0+.1+hw*.49, (ct-.25)/2+.08), skip='z-' + (' x+' if sg > 0 else ' x-')); k.dense = 0
        k.mat('paving', (1, 1, 1), dense=1.6); F(k, [(xc-cw, -D/2-.02, .05), (xc+cw, -D/2-.02, .05), (xc+cw, D/2+.02, .05), (xc-cw, D/2+.02, .05)], (0, 0, 1)); k.dense = 0
    # 옆벽
    zz = [H*i/6 for i in range(7)]; ny = max(2, round(D/step/1.3))
    for side in turn(k, (1, 3)): k.mat('ashlar', tint, dense=0); P = [[(lerp(-dy(z), dy(z), i/ny), -wx(z), z) for i in range(ny+1)] for z in zz]; grid(k, P, [[(p[0], p[2]) for p in r] for r in P], (0, -1, 0))
    # 미석
    k.mat('concrete', STONE, dense=1.8); w, d = wx(H), dy(H)
    for side in turn(k, (0, 1, 2, 3)): a, o = (w, d) if side % 2 == 0 else (d, w); k.box((2*a+.24, .5, .24), (0, -o+.25-.12, H-.04), skip='y+ z-'); F(k, [(-a-.12, -o-.12, H-.16), (a+.12, -o-.12, H-.16), (a+.12, -o+.02, H-.16), (-a-.12, -o+.02, H-.16)], (0, 0, -1))
    k.dense = 0; return w, d, H+.08

def yeojang(k, w, d, z, h=1.2, t=.46, sides=(0, 1, 2, 3), tint=JEON):
    """전돌 여장: 몸체와 기와 얹은 덮개"""
    for side in turn(k, sides):
        a, o = (w, d) if side % 2 == 0 else (d, w); k.mat('ashlar', tint, dense=1.25)
        with brick(k):
            F(k, [(-a, -o, z), (a, -o, z), (a, -o, z+h-.16), (-a, -o, z+h-.16)], (0, -1, 0)); F(k, [(-a+t, -o+t, z), (a-t, -o+t, z), (a-t, -o+t, z+h-.16), (-a+t, -o+t, z+h-.16)], (0, 1, 0))
        k.mat('ashlar', tuple(c*.72 for c in tint), dense=1.7)
        with brick(k): slab(k, [(o+.07, z+h-.16), (o+.07, z+h-.07), (o-t/2, z+h+.04), (o-t-.07, z+h-.07), (o-t-.07, z+h-.16)], -a-.07, a+.07, 'x', False, False)
    k.dense = 0

def gungjang(k, x0, x1, H=4.2, seam=None, back=True):
    """궁 담장. seam: 옆 토막과 만나는 x (무늬를 잇는다). 10 m 토막(-5..5)과 무늬가 이어진다"""
    S = seam if seam is not None else -5; P = [(.60, 0), (.60, .46), (.52, .48), (.46, 2.98), (.50, 3.0), (.50, 3.22), (.64, 3.24), (.64, 3.36)]
    M = [('ashlar', (1, 1, 1), 1.2, .95), None, ('ashlar', (1, .97, .93), 4.4, 2.5), None, ('ashlar', JEON, 4.8, 4.2), None, ('ashlar', JEON, 4.8, 4.2)]; z0, z1 = 3.36, 4.0; n = max(1, round((x1-x0)/2)); step = 10/34; o0 = .92
    k.age, old = 0, k.age                                                # 토막끼리 이어지도록 얼룩은 넣지 않는다
    for side in turn(k, (0, 2) if back else (0,)):
        a, b = (x0, x1) if side == 0 else (-x1, -x0); s = S if side == 0 else -S
        for i, m in enumerate(M):
            (o1, a0), (o2, a1) = P[i], P[i+1]; lay, col, su, sv = m or ('concrete', STONE, 1, 1); k.mat(lay, col, dense=1.7 if i == 2 else 0)
            for j in range(n if i in (2,) else 1):
                nn = n if i in (2,) else 1; p, q = lerp(a, b, j/nn), lerp(a, b, (j+1)/nn); uv = [((p-s)*su+2, a0*sv+o1), ((q-s)*su+2, a0*sv+o1), ((q-s)*su+2, a1*sv+o2), ((p-s)*su+2, a1*sv+o2)]
                F(k, [(p, -o1, a0), (q, -o1, a0), (q, -o2, a1), (p, -o2, a1)], (0, -1, .3 if a1-a0 < .05 and o2 < o1 else 0) if a1-a0 > .03 else (0, 0, 1 if o2 < o1 else -1), uv)
        k.mat('plain', TILE); F(k, [(a, -.64, z0), (b, -.64, z0), (b, -o0, z0+.05), (a, -o0, z0+.05)], (0, 0, -1))
        k.mat('giwa'); R = [(o0, z0+.12), (.46, 3.70), (.10, z1)]; v = 0
        for (p, a0), (q, a1) in zip(R, R[1:]): dv = math.hypot(p-q, a1-a0); u = lambda x: (x-s)*1.02+.15+TPH; F(k, [(a, -p, a0), (b, -p, a0), (b, -q, a1), (a, -q, a1)], (0, -1, 1), [(u(a), v), (u(b), v), (u(b), v+dv), (u(a), v+dv)], 40); v += dv
        i0, i1 = math.ceil((a-s)/step-.5-1e-6), math.floor((b-s)/step-.5+1e-6)
        for i in range(i0, i1+1):
            x = s+(i+.5)*step; r = .075; y, z = -o0, z0+.12; m = 8 if side == 0 else 6; k.mat('plain', TILE2); d = Vector((0, .46, .22)).normalized(); N = Vector((0, -d.z, d.y)); c = Vector((x, y, z)); A = Vector((1, 0, 0))
            F(k, [c-d*.04+A*r*1.1*math.cos(6.2832*j/m)+N*r*1.1*math.sin(6.2832*j/m) for j in range(m)], -d)
            if side == 0: [F(k, [c-d*.04+A*r*math.cos(t0)+N*r*math.sin(t0), c-d*.04+A*r*math.cos(t1)+N*r*math.sin(t1), c+d*.3+A*r*math.cos(t1)+N*r*math.sin(t1), c+d*.3+A*r*math.cos(t0)+N*r*math.sin(t0)], N+A*(math.cos(t0)+math.cos(t1))*.5, sm=70) for t0, t1 in ((3.1416, 1.5708), (1.5708, 0))]
            
            if i < i1: F(k, [c+A*r*.8, c+A*r*.9-N*.05, c+A*step/2-N*.10-d*.02, c+A*(step-r*.9)-N*.05, c+A*(step-r*.8)] if side == 0 else [c+A*r*.8, c+A*step/2-N*.10-d*.02, c+A*(step-r*.8)], -d)
    maru(k, [(x0, 0, z1-.06), (x1, 0, z1-.06)], .26, .22, cap=.08, white=False, sink=.05, ends=(0, 0)); k.age = old

def sign(k, p, w, h, param, tilt=12, frame=.10, col=None, emit=0, rot=0):
    """현판. p: 판의 가운데"""
    with k.at(p, (0, 0, rot)):
        with k.at(rot=(tilt, 0, 0)):
            k.mat('sign', (1, 1, 1), emit=emit, param=param, dense=0); F(k, [(-w/2, -.06, -h/2), (w/2, -.06, -h/2), (w/2, -.06, h/2), (-w/2, -.06, h/2)], (0, -1, 0), [(0, 0), (1, 0), (1, 1), (0, 1)])
            k.mat('wood', col or srgb('#7b3a2a'))
            for sx, sz, x, z in ((w+2*frame, frame, 0, h/2+frame/2), (w+2*frame, frame, 0, -h/2-frame/2), (frame, h, -w/2-frame/2, 0), (frame, h, w/2+frame/2, 0)): k.box((sx, .16, sz), (x, -.05, z), skip='y+')
            k.mat('wood', RED3); F(k, [(-w/2-frame, .02, -h/2-frame), (w/2+frame, .02, -h/2-frame), (w/2+frame, .02, h/2+frame), (-w/2-frame, .02, h/2+frame)], (0, 1, 0))

# ======== 광화문
def gwanghwamun(k):
    W, D, H = 34.4, 14.8, 7.4; ar = [(0, 2.83, 2.83), (-8.2, 2.29, 2.29), (8.2, 2.29, 2.29)]
    w, d, zt = yukchuk(k, W, D, H, .05, ar, 2.72); yeojang(k, w-.05, d-.05, zt, 1.22)
    for sg in (-1, 1):                                                   # 석루조
        with k.at((sg*4.55, -d, H-.42)): k.mat('concrete', STONE, dense=0); k.loft([[(-.17*s, -y, -.16*s+dz), (.17*s, -y, -.16*s+dz), (.2*s, -y, .14*s+dz), (-.2*s, -y, .14*s+dz)] for y, s, dz in ((-.1, 1, 0), (.45, 1, 0), (.75, 1.1, -.02), (1.0, .8, -.05))], caps=True, smooth=0)
    gungjang(k, w+.35, W/2+6, seam=W/2+6); gungjang(k, -W/2-6, -w-.35, seam=-W/2-6)
    # 문루: 아래층은 트이고 위층은 판문
    xs, ys = [-12.12, -4.25, 4.25, 12.12], [-3.6, 0, 3.6]; zf, zc = zt+.12, 9.95; zin = zc+.2+1.35
    R1 = Roof(12.12+2.80, 3.6+2.80, zin-.56, 13.0, 11.05+.2, 2.5+.2, flare=.42, lift=.72, curve=.22)
    story(k, xs, ys, zf, zc, R1, full=(0, 1, 3), inner=[(-4.25, 0), (4.25, 0)])
    k.mat('wood', srgb('#4a2a20'), dense=2); F(k, [(-12, -3.6, zc-.02), (12, -3.6, zc-.02), (12, 3.6, zc-.02), (-12, 3.6, zc-.02)], (0, 0, -1))            # 천장
    for x in (-12.12, -4.25, 4.25, 12.12): k.mat('wood', G1, dense=1.5); k.box((.34, 7.0, .42), (x, 0, zc-.62), skip='z+ y+ y-')
    k.mat('paving', (.8, .8, .8), dense=2); F(k, [(-12.6, -4.1, zf), (12.6, -4.1, zf), (12.6, 4.1, zf), (-12.6, 4.1, zf)], (0, 0, 1)); k.dense = 0
    dress(k, R1, n=7, b0=.97, bm=.56, w=.32, h=.46, yh=.78, figs=(0, 3))
    for side in turn(k, (0, 1, 3)): a = 11.3 if side % 2 == 0 else 2.75; maru(k, [(-a, -(2.62 if side % 2 == 0 else 11.17), 12.95), (a, -(2.62 if side % 2 == 0 else 11.17), 12.95)], .24, .20, sink=.1, ends=(0, 0))
    xu, yu = [-11.05, -4.25, 4.25, 11.05], [-2.5, 0, 2.5]; zc2 = 14.72; zin2 = zc2+1.55
    R2 = Roof(11.05+2.85, 2.5+2.85, zin2-.56, 19.3, 8.1, 0, flare=.46, lift=.82, sag=.34, curve=.36)
    story(k, xu, yu, 12.9, zc2, R2, full=(0, 1, 3))
    for side in turn(k, (0, 1, 3)): q = xu if side % 2 == 0 else yu; panmun(k, side, [(q[i]+.2, q[i+1]-.2) for i in range(len(q)-1)], 2.5 if side % 2 == 0 else 11.05, 13.2, zc2-.38)
    k.mat('wood', RED2); F(k, [(-11, 2.5, 13), (11, 2.5, 13), (11, 2.5, zc2), (-11, 2.5, zc2)], (0, 1, 0))
    maru(k, R2.ridge(16), .46, .84, cap=.12, sink=.25)
    for sg in (-1, 1): orn(k, CHWI, .54, (sg*(R2.xr-.62), 0, R2.z1+R2.sag-.05), 0 if sg > 0 else 180, 1.18, TILE)
    dress(k, R2, n=7, b0=.93, bm=.43, w=.36, h=.56, yh=.95, figs=(0, 3))
    sign(k, (0, -2.5-1.28, 14.86), 3.95, 1.066, 1, tilt=13, frame=.13)
    k.meta.update(arches=[[xc, hw, round(2.72+hh, 2)] for xc, hw, hh in ar], base=[W, D, H], wall=dict(y=0, x=[W/2+6, -W/2-6]))      # 홍예: [가운데 x, 반폭, 높이]
    # 야간 조명
    for i in range(10): x = (i-4.5)*3.5; lamp(k, (x, -D/2-2.6, .12), WARM, 15, to=(x*.98, -D/2+.4, 4.2), cone=175)
    for xc, hw, hh in ar: lamp(k, (xc, 0, .4), WARM, 13); lamp(k, (xc, -5.6, .3), WARM, 5, to=(xc, -4, 6), cone=170)
    for i in range(9): x = (i-4)*3.05; lamp(k, (x, -d+.75, zt+.35), WARM, 13, to=(x, -4.6, zt+4.0), cone=140)
    for i in range(8): x = (i-3.5)*2.9; lamp(k, (x, -5.2, 13.0), WARM, 12, to=(x, -3.2, 16.6), cone=165)
    for x in (-18, -9, 0, 9, 18): lamp(k, (x, -27, .5), WARM, 75, to=(x*.8, -5, 9), cone=170)                                # 광장에서 번지는 빛
    for i in range(4): lamp(k, ((i-1.5)*6.4, 0, zf+.4), WARM2, 7)
    for sg in (-1, 1):
        for y in (-3.5, 1.5): lamp(k, (sg*(w-.8), y*.8, zt+.35), WARM, 12, to=(sg*13, y*.6, zt+4), cone=140)
        lamp(k, (sg*(W/2+2.0), -3.6, .15), WARM, 13, to=(sg*(W/2-.5), -3.6, 4.4), cone=175)
        for x in (1.6, 4.6): lamp(k, (sg*(W/2+x), -2.0, .1), WARM, 5, to=(sg*(W/2+x), -.4, 2.6), cone=170)
        lamp(k, (sg*13.3, 0, 12.7), WARM, 11, to=(sg*12, 0, 16.8), cone=165)
    for x in (-1.2, 1.2): lamp(k, (x, -6.7, 12.9), (1, .82, .60), 9, to=(x*.9, -3.8, 14.9), cone=95)
    return dict(ao=32, reach=5, views=[((0, -62, 1.5), (0, 0, 9.0)), ((15, -31, 1.5), (0, 0, 8.6)), ((9, -25, 1.5), (7.5, -4, 12)), ((19, -20, 1.5), (13, -5, 12.5))], lens=(46, 26, 60, 60), size=(700, 470))

# ======== 숭례문
def seongbyeok(k, x0, x1, h0, h1, yf=-2.6, yb=2.6, cap=1.0):
    """성벽 토막: 앞뒤 다듬은 네모돌, 위에 돌 여장. x0 이 문 쪽이고 높이가 h0 에서 h1 로 낮아진다"""
    n = max(2, round(abs(x1-x0)/1.6)); X = [lerp(x0, x1, i/n) for i in range(n+1)]; Hh = [lerp(h0, h1, (i/n)**1.15) for i in range(n+1)]; b = .06
    for y, sg in ((yf, 1), (yb, -1)):
        k.mat('ashlar', (1, .97, .92), dense=0)
        for i in range(n):
            for j in range(4):
                q = [(X[i], Hh[i]*j/4), (X[i+1], Hh[i+1]*j/4), (X[i+1], Hh[i+1]*(j+1)/4), (X[i], Hh[i]*(j+1)/4)]; F(k, [(x, y+sg*b*z, z) for x, z in q], (0, -sg, 0), [(x*1.7*sg, z*1.15) for x, z in q])
        for i in range(n):                                               # 여장: 토막마다 틈을 둔 몸체와 덮개돌
            a, c = X[i]+(X[i+1]-X[i])*.03, X[i+1]-(X[i+1]-X[i])*.03; h = (Hh[i]+Hh[i+1])/2; k.mat('ashlar', (.95, .93, .90), dense=0)
            if sg < 0: continue
            with uvs(k, 2.2): k.box((abs(c-a), .55, cap+.25), ((a+c)/2, y+b*h+.32, h+cap/2-.10), skip='z- z+')
            k.mat('concrete', STONE2); k.box((abs(c-a)+.02, .72, .16), ((a+c)/2, y+b*h+.32, h+cap+.10), skip='z-')
    k.mat('lawn', (1, 1, 1)); [F(k, [(X[i], yf+b*Hh[i]+.6, Hh[i]), (X[i+1], yf+b*Hh[i+1]+.6, Hh[i+1]), (X[i+1], yb-b*Hh[i+1], Hh[i+1]), (X[i], yb-b*Hh[i], Hh[i])], (0, 0, 1)) for i in range(n)]
    k.mat('ashlar', (1, .97, .92)); h = h1; F(k, [(x1, yf, 0), (x1, yb, 0), (x1, yb-b*h, h), (x1, yf+b*h, h)], (1 if x1 > x0 else -1, 0, 0), [(yf*1.7, 0), (yb*1.7, 0), (yb*1.7, h*1.15), (yf*1.7, h*1.15)])

def sungnyemun(k):
    W, D, H = 31.4, 16.4, 8.2; ar = [(0, 2.45, 2.40)]; w, d, zt = yukchuk(k, W, D, H, .06, ar, 2.36, step=1.5, seed=4, tint=(1, .975, .94)); yeojang(k, w-.05, d-.05, zt, 1.25)
    for sg in (-1, 1):
        for y in (-d, d):
            with k.at((sg*5.2, y, H-.42), (0, 0, 0 if y < 0 else 180)): k.mat('concrete', STONE, dense=0); k.loft([[(-.17*s, -y1, -.16*s), (.17*s, -y1, -.16*s), (.2*s, -y1, .14*s), (-.2*s, -y1, .14*s)] for y1, s in ((-.1, 1), (.5, 1), (.95, .85))], caps=True, smooth=0)
    seongbyeok(k, W/2-.35, W/2+20, 6.9, 3.4); seongbyeok(k, -W/2+.35, -W/2-8, 6.9, 4.6)
    xs, ys = [-12.1, -7.6, -2.75, 2.75, 7.6, 12.1], [-4.0, 0, 4.0]; zf, zc = zt+.12, 10.95; zin = zin_of(zc); nb = ([2, 2, 2, 2, 2], 2)
    R1 = Roof(12.1+2.70, 4.0+2.70, zin-.54, 14.0, 11.1+.2, 2.95+.2, flare=.40, lift=.66, curve=.22)
    story(k, xs, ys, zf, zc, R1, nb, lod=1, step=.43, nu=(16, 10), skin=(20, 12), inner=[(x, 0) for x in (-7.6, -2.75, 2.75, 7.6)])
    k.mat('wood', srgb('#4a2a20'), dense=2.4); F(k, [(-12, -4, zc-.02), (12, -4, zc-.02), (12, 4, zc-.02), (-12, 4, zc-.02)], (0, 0, -1)); k.mat('paving', (.8, .8, .8)); F(k, [(-12.6, -4.5, zf), (12.6, -4.5, zf), (12.6, 4.5, zf), (-12.6, 4.5, zf)], (0, 0, 1)); k.dense = 0
    for x in xs[1:-1]: k.mat('wood', G1, dense=1.8); k.box((.32, 7.8, .40), (x, 0, zc-.60), skip='z+ y+ y-')
    dress(k, R1, n=6, b0=.97, bm=.58, w=.30, h=.42, yh=.72)
    for side in turn(k, (0, 1, 2, 3)): a, o = (11.4, 3.05) if side % 2 == 0 else (3.2, 11.2); maru(k, [(-a, -o, 13.95), (a, -o, 13.95)], .22, .18, sink=.1, ends=(0, 0))
    xu, yu = [-11.1, -7.6, -2.75, 2.75, 7.6, 11.1], [-2.95, 0, 2.95]; zc2 = 15.55; zin2 = zin_of(zc2)
    R2 = Roof(11.1+2.75, 2.95+2.75, zin2-.54, 20.15, 7.9, 0, flare=.44, lift=.76, sag=.30, curve=.36)
    story(k, xu, yu, 13.8, zc2, R2, ([1, 2, 2, 2, 1], 1), lod=1, step=.43, nu=(16, 10), skin=(20, 12))
    for side in turn(k, (0, 1, 2, 3)): q = xu if side % 2 == 0 else yu; panmun(k, side, [(q[i]+.2, q[i+1]-.2) for i in range(len(q)-1)], 2.95 if side % 2 == 0 else 11.1, 14.15, zc2-.38, w=1.25)
    maru(k, R2.ridge(12), .44, .76, cap=.11, sink=.25)
    for sg in (-1, 1): orn(k, CHWI, .50, (sg*(R2.xr-.58), 0, R2.z1+R2.sag-.05), 0 if sg > 0 else 180, 1.08, TILE)
    dress(k, R2, n=8, b0=.93, bm=.46, w=.34, h=.50, yh=.88)
    sign(k, (0, -2.95-1.42, 15.10), 1.12, 2.46, 2, tilt=9, frame=.15)
    k.meta.update(arches=[[0, 2.45, 4.76]], base=[W, D, H], wall=dict(y=[-2.6, 2.6], east=[W/2, W/2+20], west=[-W/2-8, -W/2]))
    for i in range(8): x = (i-3.5)*4.0; [lamp(k, (x, sg*(D/2+2.6), .12), WARM, 15, to=(x*.98, sg*(D/2-.4), 4.6), cone=175) for sg in (-1, 1)]
    for sx in (-1, 1):
        for y in (-5.6, 5.6): lamp(k, (sx*(W/2+1.5), y, .1), WARM, 12, to=(sx*(W/2-.4), y, 4.2), cone=175)
    lamp(k, (0, 0, .4), WARM, 13); lamp(k, (0, -6.2, .3), WARM, 5, to=(0, -4, 6), cone=170)
    for sg in (-1, 1):
        for i in range(7): x = (i-3)*3.7; lamp(k, (x, sg*(d-.8), zt+.35), WARM, 13, to=(x, sg*4.9, zt+4), cone=140); lamp(k, (x*.93, sg*5.6, 14.0), WARM, 12, to=(x*.93, sg*3.6, 17.6), cone=165)
        for y in (-3, 3): lamp(k, (sg*(w-.8), y, zt+.35), WARM, 12, to=(sg*13, y*.8, zt+4), cone=140); lamp(k, (sg*13.5, y*.5, 13.75), WARM, 11, to=(sg*12, y*.5, 17.6), cone=165)
        for i in range(5): x = W/2+2+i*4; lamp(k, (x, sg*4.4, .1), WARM, 8, to=(x, sg*2.4, 3), cone=170)
        for i in range(2): x = -W/2-2-i*4; lamp(k, (x, sg*4.4, .1), WARM, 8, to=(x, sg*2.4, 3), cone=170)
    for x in (-10, -5, 0, 5, 10): lamp(k, (x, 0, zf+.4), WARM2, 6)
    for x in (-.8, .8): lamp(k, (x, -7.2, 13.6), (1, .82, .60), 9, to=(x*.5, -4.2, 15.6), cone=95)
    for sg in (-1, 1):
        for x in (-16, -5.5, 5.5, 16): lamp(k, (x, sg*28, .5), WARM, 80, to=(x*.8, sg*5, 9), cone=170)
    return dict(ao=32, reach=5, views=[((-6, -55, 1.5), (2, 0, 9)), ((36, -34, 1.5), (4, 0, 8.6)), ((-30, 30, 1.5), (-2, 0, 9)), ((11, -24, 1.5), (7, -4, 13))], lens=(40, 34, 34, 60), size=(700, 470))

# ======== 궁 담장, 동십자각
def gung_wall(k): gungjang(k, -5, 5); return dict(ao=32, reach=2.5, views=[((-7, -9, 1.5), (0, 0, 2)), ((1.5, -4.5, 1.5), (0, 0, 3.2))], lens=(40, 40))

def dongsipjagak(k):
    H = 4.9; hb = 5.3; b = .055; w = lambda z: hb-b*z; m = 7
    for side in turn(k, (0, 1, 2, 3)):
        k.mat('ashlar', (1, .98, .95), dense=0); P = [[(lerp(-w(z), w(z), i/m), -w(z), z) for i in range(m+1)] for z in [H*j/5 for j in range(6)]]; grid(k, P, [[(p[0]*.72, p[2]*.715) for p in r] for r in P], (0, -1, 0))
        k.mat('concrete', STONE, dense=2); a = w(H)+.1; k.box((2*a, .5, .26), (0, -a+.25, H), skip='y+ z-'); F(k, [(-a, -a, H-.13), (a, -a, H-.13), (a, -a+.12, H-.13), (-a, -a+.12, H-.13)], (0, 0, -1)); k.dense = 0
    zt = H+.13; o = w(H)-.05; yeojang(k, o, o, zt, 1.0, .40)
    for side in turn(k, (0, 1, 2, 3)):                                   # 십자 구멍
        for i in range(5):
            x = (i-2)*1.75; k.mat('plain', (.03, .03, .035))
            for sx, sz in ((.42, .11), (.11, .42)): F(k, [(x-sx/2, -o-.012, zt+.42-sz/2), (x+sx/2, -o-.012, zt+.42-sz/2), (x+sx/2, -o-.012, zt+.42+sz/2), (x-sx/2, -o-.012, zt+.42+sz/2)], (0, -1, 0))
    q = [-2.95, -1.15, 1.15, 2.95]; zf, zc = zt+.45, zt+3.25; zin = zin_of(zc, 'ik'); k.mat('ashlar', dense=0); k.box((7.0, 7.0, .45), (0, 0, zt+.22), skip='z-')
    R = Roof(2.95+1.95, 2.95+1.95, zin-.50, zin+2.75, 0, 0, flare=.34, lift=.58, curve=.36); story(k, q, q, zf, zc, R, (0, 0), lod=2, cr=.17, br='ik', step=.44, nu=(12, 12), skin=(12, 12), edge_lod=1)
    k.mat('wood', srgb('#5a3a2a'), dense=1.5); F(k, [(-2.9, -2.9, zc-.02), (2.9, -2.9, zc-.02), (2.9, 2.9, zc-.02), (-2.9, 2.9, zc-.02)], (0, 0, -1)); k.dense = 0
    dress(k, R, n=4, b0=.96, bm=.50, w=.28, h=.38, yh=.62)
    k.mat('plain', TILE2); k.lathe([(.42, -.25), (.42, .10), (.26, .18), (.40, .42), (.36, .62), (.18, .74), (.26, .92), (.14, 1.08), (.10, 1.28), (0, 1.45)], 12, (0, 0, R.z1), smooth=50)       # 절병통
    for side in turn(k, (0, 1, 2, 3)):
        for x in (-2.7, 0, 2.7): lamp(k, (x, -hb-1.6, .1), WARM, 9, to=(x, -hb+.3, 3), cone=175); lamp(k, (x*.9, -o+.65, zt+.2), WARM, 5, to=(x*.9, -3.1, zt+3.4), cone=150)
    lamp(k, (0, 0, zf+.3), WARM2, 6)
    return dict(ao=32, reach=4, views=[((-14, -24, 1.5), (0, 0, 5.4)), ((5, -14, 1.5), (0, 0, 7.5))], lens=(50, 40), size=(700, 520))

# ======== 보신각
def nangan(k, side, a, o, z, h=.95, step=1.1):
    """계자난간"""
    k.mat('wood', RED, dense=0); k.box((2*a+.2, .10, .12), (0, -o, z+h), skip='x+ x-'); k.box((2*a, .08, .10), (0, -o+.06, z+.42), skip='x+ x- y+'); k.mat('wood', G1); k.box((2*a, .10, .30), (0, -o+.08, z+.17), skip='x+ x- y+'); n = round(2*a/step)
    for i in range(n+1): x = lerp(-a, a, i/n); k.mat('wood', RED); slab(k, [(o-.12, z), (o+.02, z), (o+.10, z+h*.5), (o+.06, z+h), (o-.04, z+h), (o-.02, z+h*.5)], x-.05, x+.05, 'x', True, True, skip=(0, 3))

def bosingak(k):
    xs = [-8.6, -5.3, -1.95, 1.95, 5.3, 8.6]; ys = [-6.4, -3.2, 0, 3.2, 6.4]; zb = .9; z2 = 5.0; zc = z2+3.55
    k.mat('ashlar', dense=2.2); k.box((21.6, 17.2, zb), (0, 0, zb/2), skip='z- z+'); k.mat('paving'); F(k, [(-10.8, -8.6, zb), (10.8, -8.6, zb), (10.8, 8.6, zb), (-10.8, 8.6, zb)], (0, 0, 1)); k.dense = 0
    for i in range(5): k.mat('concrete', STONE); k.box((6.4, .34, zb*(i+1)/6), (0, -8.6-.34*(4.5-i), zb*(i+1)/12), skip='z- y+')
    k.mat('concrete', STONE, dense=1.2)                                  # 돌기둥
    for x in xs:
        for y in ys:
            if x in (xs[0], xs[-1]) or y in (ys[0], ys[-1]) or (abs(x) > 3 and abs(y) > 1): h = z2-.62-zb; k.loft([[(x+sx*r, y+sy*r, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for r, z in ((.42, zb), (.42, zb+.28), (.33, zb+.32), (.30, zb+h*.6), (.28, zb+h))], smooth=0)
    k.dense = 0; o2 = (6.4+.95, 8.6+.95)
    for side in turn(k, (0, 1, 2, 3)):                                   # 마루 틀과 난간
        a, o = (8.6, 6.4) if side % 2 == 0 else (6.4, 8.6); beam(k, side, a+.3, o+.16, z2-.62, z2-.16, .32); k.mat('wood', RED, dense=2); k.box((2*(a+.95), .12, .20), (0, -o-.95+.06, z2-.06), skip='x+ x- y+')
        k.mat('wood', G2); F(k, [(-a-.95, -o-.95, z2-.16), (a+.95, -o-.95, z2-.16), (a+.95, -o+.1, z2-.16), (-a-.95, -o+.1, z2-.16)], (0, 0, -1)); k.dense = 0; nangan(k, side, a+.86, o+.86, z2)
    k.mat('wood', srgb('#5a3324'), dense=2.2); F(k, [(-9.4, -7.2, z2-.2), (9.4, -7.2, z2-.2), (9.4, 7.2, z2-.2), (-9.4, 7.2, z2-.2)], (0, 0, -1)); F(k, [(-9.5, -7.3, z2), (9.5, -7.3, z2), (9.5, 7.3, z2), (-9.5, 7.3, z2)], (0, 0, 1)); k.dense = 0
    zin = zin_of(zc, 'dapo'); R = Roof(8.6+2.55, 6.4+2.55, zin-.52, zin+4.7, 7.1, 0, flare=.42, lift=.72, sag=.26, curve=.34, bg=.42)
    story(k, xs, ys, z2, zc, R, (1, 1), lod=1, cr=.24, step=.42, nu=(14, 12), skin=(18, 14), full=(0, 1, 3)); k.mat('wood', srgb('#5a3a2a'), dense=2.2); F(k, [(-8.5, -6.3, zc+.3), (8.5, -6.3, zc+.3), (8.5, 6.3, zc+.3), (-8.5, 6.3, zc+.3)], (0, 0, -1)); k.dense = 0
    paljak(k, R); maru(k, R.ridge(10), .42, .66, cap=.11, sink=.25)
    for sg in (-1, 1): orn(k, CHWI, .46, (sg*(R.xr-.55), 0, R.z1+R.sag-.05), 0 if sg > 0 else 180, .95, TILE)
    dress(k, R, n=5, b0=R.bg*1.0, bm=.24, w=.32, h=.44, yh=.80)
    sign(k, (0, -6.4-1.15, zc+.10), 2.6, 1.0, 3, tilt=12, frame=.13)
    k.mat('metal', srgb('#7c6b41'), dense=0); k.lathe([(1.02, 0), (1.14, .02), (1.14, .22), (1.08, .30), (1.10, 1.1), (1.04, 1.9), (.92, 2.55), (.74, 2.92), (.40, 3.08), (0, 3.12)], 28, (0, 0, z2+.55), smooth=50)   # 종
    for z, r in ((z2+1.68, 1.125), (z2+2.88, 1.0)): k.lathe([(r-.03, 0), (r+.02, .02), (r+.02, .10), (r-.03, .12)], 28, (0, 0, z), smooth=0)
    k.tube([(-.28, 0, z2+3.5), (-.22, 0, z2+3.95), (.22, 0, z2+3.95), (.28, 0, z2+3.5)], .09, n=6); k.mat('wood', RED); k.box((.5, 6.6, .5), (0, 0, zc-.12)); k.box((3.9, .4, .4), (0, 0, zc-.35)); k.cyl(.16, 2.9, (0, -4.3, z2+1.25), n=10, axis='y'); k.tube([(0, -3.6, z2+1.4), (0, -3.6, zc-.1)], .02, n=4); k.tube([(0, -2.2, z2+1.4), (0, -2.2, zc-.1)], .02, n=4)
    for side in turn(k, (0, 1, 2, 3)):
        a, o = (8.6, 6.4) if side % 2 == 0 else (6.4, 8.6); n = 5 if side % 2 == 0 else 4
        for i in range(n): x = (i-(n-1)/2)*2*a/n; lamp(k, (x, -o-.55, z2+.12), WARM, 17, to=(x, -o-.1, zc+1), cone=165); lamp(k, (x, -o-1.9, zb+.1), WARM, 7, to=(x, -o+.4, 4.0), cone=160); lamp(k, (x, -o-6.0, .2), WARM, 9, to=(x, -o-2, .6), cone=150)
    for x in (-3, 3): lamp(k, (x, -3.0, z2+.3), (1, .78, .48), 24, to=(0, 0, z2+2.0), cone=150); lamp(k, (x, 2.8, z2+.2), WARM, 9, to=(0, 0, z2+2.4), cone=150)
    for x in (-6, 0, 6): lamp(k, (x, 0, zb+.3), WARM2, 8)
    for x in (-.8, .8): lamp(k, (x, -9.3, zc-.9), (1, .82, .60), 3.5, to=(x, -7.4, zc+.1), cone=150)
    return dict(ao=32, reach=5, views=[((-3, -30, 1.5), (0, 0, 6.6)), ((24, -24, 1.5), (0, 0, 6.8))], lens=(36, 36), size=(700, 500))

def paljak(k, R, inset=.55, col=None, wall='wood', band=.42, tri=5, white=True, w=.32, h=.44, bc=RED, uc=G2):
    """팔작·맞배지붕의 합각벽, 박공널, 내림마루. 지붕 옆면이 끝나는 bg 위쪽을 닫는다"""
    b0 = R.bg if R.kind != 'gable' else 0; B = [lerp(b0, 1, i/tri) for i in range(tri+1)]
    for side in turn(k, (1, 3)):
        s = 0 if side == 1 else 2; Q = [Vector(R.loc(0, 1, b)) for b in B]; xg = Q[-1].x-inset     # 앞면의 오른쪽 가장자리. 옆면 좌표: 앞으로(-y) = x, 오른쪽 = y
        A = [(q.y, q.z) for q in Q]; C = [(-y, z) for y, z in reversed(A)]; poly = A+C[1:]; z0 = A[0][1]-.05; k.mat(wall, col or srgb('#6b2c20'), dense=0)
        for (y0, a), (y1, b) in zip(A, A[1:]):
            F(k, [(y0, -xg, z0), (y1, -xg, z0), (y1, -xg, b), (y0, -xg, a)], (0, -1, 0)); F(k, [(-y0, -xg, z0), (-y1, -xg, z0), (-y1, -xg, b), (-y0, -xg, a)], (0, -1, 0))
        xe = Q[0].x
        for sg in (1, -1):
            for (y0, a), (y1, b), q0, q1 in zip(A, A[1:], Q, Q[1:]):
                k.mat('wood', bc); F(k, [(sg*y0, -q0.x+.06, a-band), (sg*y1, -q1.x+.06, b-band), (sg*y1, -q1.x+.06, b-.03), (sg*y0, -q0.x+.06, a-.03)], (0, -1, 0)); k.mat('wood', uc); F(k, [(sg*y0, -q0.x, a-.05), (sg*y1, -q1.x, b-.05), (sg*y1, -xg, b-.05), (sg*y0, -xg, a-.05)], (0, 0, -1))
        if R.bg < 1:                                                     # 합각 아래 지붕 이음
            k.mat('giwa', dense=0); up = [R.loc(1, t/5, R.bg) for t in range(-5, 6)]; rs = (up[5][1]*-1-xg)*.42; zz = [R.loc(0, 1, b)[2] for b in np.linspace(R.bg, 1, 40)]; yi = R.cy(float(np.interp(up[-1][2]+rs, zz, np.linspace(R.bg, 1, 40))))-.04; dn = [(yi*t/5, -xg, q[2]+rs) for t, q in zip(range(-5, 6), up)]
            for i in range(10): F(k, [up[i], up[i+1], dn[i+1], dn[i]], (0, -.3, 1), [(up[i][0]+TPH, 0), (up[i+1][0]+TPH, 0), (dn[i+1][0]+TPH, .7), (dn[i][0]+TPH, .7)], 40)
        maru(k, [Vector((sg*0+Q[i].y, -Q[i].x+w*.55, Q[i].z)) for i in range(tri, -1, -1)], w, h, white=white, ends=(0, 1)); maru(k, [Vector((-Q[i].y, -Q[i].x+w*.55, Q[i].z)) for i in range(tri, -1, -1)], w, h, white=white, ends=(0, 1))

# ======== 한옥
OAK, OAK2 = srgb('#6b4a32'), srgb('#4a3324'); PAPER = srgb('#f0cc8a'); LIME = srgb('#e2dccd')
def chang(k, x0, x1, z0, z1, o, n, emit=.44, v=6, hz=(3, 4, 3)):
    """세살창 n 짝: 불 비친 창호지와 문살"""
    w = (x1-x0)/n; q = lambda a, b, c, d, y: F(k, [(a, -y, c), (b, -y, c), (b, -y, d), (a, -y, d)], (0, -1, 0))
    for i in range(n):
        a, b = x0+w*i, x0+w*(i+1); k.mat('plain', PAPER, emit=emit*(1 if i % 3 else .85), dense=0); q(a, b, z0, z1, o); k.mat('wood', OAK2)
        for c, d in ((a, a+.055), (b-.055, b)): q(c, d, z0, z1, o+.03)
        for c, d in ((z0, z0+.07), (z1-.06, z1)): q(a+.055, b-.055, c, d, o+.03)
        for j in range(1, v): x = lerp(a+.05, b-.05, j/v); q(x-.010, x+.010, z0+.07, z1-.06, o+.015)
        h = z1-z0-.13
        for g, (m, f) in enumerate(zip(hz, (.06, .5, .94))):
            for j in range(m): z = z0+.07+h*f+(j-(m-1)/2)*.062; z = clamp(z, z0+.10, z1-.09); q(a+.055, b-.055, z-.010, z+.010, o+.018)

def hanok(k, xs, D, units, kind='pal', base=.5, floor=.45, zc=3.05, ov=1.15, rise=2.0, bg=.45, toe=True, em=.5, tint=(1, 1, 1), bk=None, step=.38, v=6, nu=(14, 8)):
    """길가 한옥. units: 앞면 칸마다 'd'(여닫이 네 짝) 'w'(창) 'b'(벽) 'm'(트인 마루) 'g'(널대문)"""
    X, Y = xs[-1], D/2; zf = base+floor; zc += base; zin = zc+.10
    k.mat('ashlar', (1, .98, .94), dense=2)
    with uvs(k, 1.5, 1.6): k.box((2*X+1.7, D+1.7, base), (0, 0, base/2), skip='z- z+')
    k.mat('paving', (.95, .93, .9)); F(k, [(-X-.85, -Y-.85, base), (X+.85, -Y-.85, base), (X+.85, Y+.85, base), (-X-.85, Y+.85, base)], (0, 0, 1)); k.dense = 0
    k.mat('concrete', STONE2); k.box((1.5, .42, base*.55), (xs[len(xs)//2-1]*.5+xs[len(xs)//2]*.5, -Y-1.05, base*.275), skip='z- y+')
    for x in xs:
        for y in (-Y, Y): k.mat('concrete', STONE2, dense=0); k.box((.34, .34, .16), (x, y, base+.08), skip='z-'); k.mat('wood', OAK, dense=1.4 if y < 0 else 0); k.box((.21, .21, zc-base-.16), (x, y, (zc+base+.16)/2), skip='z- z+' if y < 0 else 'z- z+ y-')
    k.dense = 0; sideu = 'wb' if D > 5 else 'b'
    if len(sideu) > 1: k.mat('wood', OAK); [k.box((.19, .19, zc-base), (sg*X, 0, (zc+base)/2), skip='z- z+') for sg in (-1, 1)]
    for side in turn(k, (0, 1, 2, 3)):
        a, o = (X, Y) if side % 2 == 0 else (Y, X); bx = xs if side % 2 == 0 else list(np.linspace(-Y, Y, len(sideu)+1)); un = units if side == 0 else (bk or 'b'*(len(xs)-1)) if side == 2 else sideu
        k.mat('wood', OAK); [k.box((2*a+(.5 if side % 2 == 0 else 0), t, h), (0, -o+t/2-f, z), skip='y+' if side % 2 == 0 else 'y+ x+ x-') for t, h, z, f in ((.24, .24, zc-.02, .12), (.14, .16, zc-.24, .07))]
        for u, (p, q) in zip(un, zip(bx, bx[1:])):
            p += .105; q -= .105; W = lambda z0, z1, c=LIME, l='stucco', y=o-.03: (k.mat(l, c, dense=2), F(k, [(p, -y, z0), (q, -y, z0), (q, -y, z1), (p, -y, z1)], (0, -1, 0))); B = lambda z, h=.13: (k.mat('wood', OAK, dense=0), k.box((q-p, .12, h), ((p+q)/2, -o+.04, z), skip='x+ x- y+'))
            zt = zc-.32
            if u == 'm':
                yb = o-1.7; k.mat('planks', OAK, dense=1.5); F(k, [(p-.1, -o-.1, zf), (q+.1, -o-.1, zf), (q+.1, -yb, zf), (p-.1, -yb, zf)], (0, 0, 1)); k.mat('wood', OAK2); k.box((q-p+.2, .12, .24), ((p+q)/2, -o-.06, zf-.12), skip='y+ x+ x-'); p -= .1; q += .1; W(zf, zc, y=yb); p += .1; q -= .1; k.dense = 0
                for x, sg in ((p-.1, 1), (q+.1, -1)): k.mat('stucco', LIME); F(k, [(x, -o, zf), (x, -yb, zf), (x, -yb, zc), (x, -o, zc)], (sg, 0, 0))
                k.mat('wood', OAK2); F(k, [(p-.1, -o, zc-.05), (q+.1, -o, zc-.05), (q+.1, -yb, zc-.05), (p-.1, -yb, zc-.05)], (0, 0, -1)); chang(k, p+.35, q-.35, zf+.12, zt, yb+.02, 4, em); lamp(k, ((p+q)/2, -o+.7, zc-.45), WARM, 2.2)
            elif u == 'd': B(zf-.05, .16); W(base, zf-.13); chang(k, p-.03, q+.03, zf+.03, zt, o-.02, 4 if q-p > 2.1 else 2, em, v, (3, 4, 3) if v > 5 else (3, 3, 3)); B(zt+.05); W(zt+.11, zc-.3)
            elif u == 'w': m = zf+.62; B(zf-.05, .16); W(base, zf-.13); W(zf+.03, m); B(m); c = (p+q)/2; hw = min(.85, (q-p)*.36); W(m+.06, zt); chang(k, c-hw, c+hw, m+.08, zt, o+.0, 2, em, 5, (3, 3, 3)); B(zt+.05); W(zt+.11, zc-.3)
            elif u == 'g': W(base, zt, (.012, .010, .008), 'plain', o-.10); k.mat('planks', srgb('#5a3a26'), dense=0); [F(k, [(x0, -o+.05, base+.1), (x1, -o+.05, base+.1), (x1, -o+.05, zt), (x0, -o+.05, zt)], (0, -1, 0), [(0, 0), (0, 1), (3, 1), (3, 0)]) for x0, x1 in ((p, (p+q)/2-.02), ((p+q)/2+.02, q))]; B(base+.08, .16); B(zt+.05); W(zt+.11, zc-.3); k.mat('metal', (.05, .05, .05)); [k.box((q-p-.1, .03, .07), ((p+q)/2, -o+.035, z), skip='y+') for z in (base+.6, zt-.4)]
            else: B(zf-.05, .16); W(base, zf-.13); W(zf+.03, zf+.98); B(zf+1.05); W(zf+1.12, zt); B(zt+.05); W(zt+.11, zc-.3)
            k.dense = 0
    if toe:                                                              # 툇마루
        a, b = toe; k.mat('planks', OAK, dense=1.5); F(k, [(a, -Y-.75, zf-.06), (b, -Y-.75, zf-.06), (b, -Y-.05, zf-.06), (a, -Y-.05, zf-.06)], (0, 0, 1)); k.mat('wood', OAK2, dense=0); k.box((b-a, .08, .16), ((a+b)/2, -Y-.72, zf-.14), skip='y+'); [k.box((.12, .12, zf-.2-base), (x, -Y-.66, (zf-.2+base)/2), skip='z+ z-') for x in np.linspace(a+.15, b-.15, 4)]
    g = kind == 'gable'; R = Roof(X+(.75 if g else ov), Y+ov, zin-ov*.46+.13, zin+rise, X+.75 if g else X-.35, 0, flare=.10 if g else .26, lift=.16 if g else .42, sag=.12 if g else .16, curve=.30, bg=1 if g else bg, kind=kind if g else 'hip')
    R.under1(k, (X+.05, Y+.05), (Y+.05, X+.05), zin, sides=(0, 2) if g else (0, 1, 2, 3), step=step, nu=nu); R.skin(k, (12, 8), 6, tint); R.edge(k, (0,) if g else (0, 1, 3), lod=1, step=.30, r=.07, tail=.30); R.edge(k, (2,), step=.6, r=.11, lod=1, tail=.30)
    paljak(k, R, inset=.70 if g else .45, col=LIME, wall='stucco', band=.24, tri=4, white=False, w=.22, h=.20, bc=OAK, uc=OAK2); maru(k, R.ridge(8), .26, .34, cap=.08, white=False, sink=.15)
    for sg in (-1, 1): orn(k, [(0, 0), (.30, 0), (.40, .20), (.34, .46), (.16, .52), (.02, .40)], .24, (sg*(R.xr-.22), 0, R.z1+R.sag+.05), 0 if sg > 0 else 180, .85, TILE)
    if not g:
        for c in range(4): maru(k, [R.hip(c, b) for b in (bg, bg*.66, bg*.33, .03)], .20, .17, white=False, cap=.07, ends=(0, 1))
    if g:                                                                # 옆벽 위 세모
        for side in turn(k, (1, 3)): k.mat('stucco', LIME, dense=0); F(k, [(-Y, -X+.02, zc), (Y, -X+.02, zc), (0, -X+.02, zc+rise*.92)], (0, -1, 0)); k.mat('wood', OAK); k.box((D, .16, .2), (0, -X-.02, zc+.02), skip='y+'); k.box((.18, .14, rise*.8), (0, -X, zc+rise*.4), skip='y+ z-')
    for x in (xs[0]*.62, xs[-1]*.62): lamp(k, (x, -Y-.95, zc-.7), WARM, 3.2); k.mat('plain', srgb('#ffdf9e'), emit=1, dense=0); k.box((.17, .17, .26), (x, -Y-.62, zc-.42)); k.mat('wood', OAK2); k.box((.03, .03, .30), (x, -Y-.62, zc-.16), skip='z+ z-')
    return R

def hanok_a(k): hanok(k, [-5.4, -2.7, 0, 2.7, 5.4], 5.4, 'wmdd', toe=(.1, 5.3)); return dict(ao=32, reach=2.5, views=[((-7, -15, 1.5), (0, 0, 2.6)), ((11, -12, 1.5), (0, 0, 2.6))], lens=(40, 40), size=(700, 460))
def hanok_b(k): hanok(k, [-4.4, -1.5, 1.5, 4.4], 4.6, 'gdw', kind='gable', base=.35, rise=1.75, toe=(-1.4, 1.4), em=.45, tint=(.95, .95, .96)); return dict(ao=32, reach=2.5, views=[((-6, -13, 1.5), (0, 0, 2.4)), ((10, -9, 1.5), (0, 0, 2.4))], lens=(40, 40), size=(700, 460))
def hanok_c(k): hanok(k, [-6.2, -3.72, -1.24, 1.24, 3.72, 6.2], 6.0, 'ddddd', base=.85, floor=.30, zc=3.2, ov=1.3, rise=2.35, toe=(-6.1, 6.1), em=.6, bk='bbbbb', step=.46, v=5, nu=(10, 6)); return dict(ao=32, reach=2.5, views=[((-8, -18, 1.5), (0, 0, 3)), ((13, -14, 1.5), (0, 0, 3))], lens=(40, 40), size=(700, 460))

# ======== 광화문 뒤 궁궐 지붕
def palace_back(k):
    def far(R, zw, hole=1.5, chw=1.0, segs=4, ridge=True, wr=.55):
        """멀리서 볼 지붕: 기와면, 처마 두께, 흰 마루"""
        R.skin(k, (16, 10), 5)
        for side in turn(k, (0, 1, 2, 3)):
            L, n = R.L(side), 16; E = [Vector(R.loc(side, 2*i/n-1, 0)) for i in range(n+1)]; k.mat('plain', TILE2, dense=0); grid(k, [[e+Vector((0, 0, -.20)) for e in E], E], [[(0, 0)]*(n+1)]*2, (0, -1, 0)); k.mat('wood', G2); In = [Vector((e.x*.80, e.y+2.3, R.z0+.30)) for e in E]; grid(k, [[e+Vector((0, .1, -.2)) for e in E], In], [[(0, 0)]*(n+1)]*2, (0, 0, -1), 40)
        for c in range(4): b1 = .95 if R.bg == 1 else R.bg; maru(k, [R.hip(c, lerp(b1, .03, i/segs)) for i in range(segs+1)], wr*.8, .5, ends=(0, 1))
        if ridge:
            maru(k, R.ridge(8), wr, .95, cap=.14, sink=.3)
            for sg in (-1, 1): orn(k, CHWI, .6, (sg*(R.xr-.6), 0, R.z1+R.sag-.05), 0 if sg > 0 else 180, chw, TILE)
    def body(X, Y, z0, z1, n):
        for side in turn(k, (0, 1, 3)):
            a, o = (X, Y) if side % 2 == 0 else (Y, X); k.mat('wood', RED3, dense=0); F(k, [(-a, -o, z0), (a, -o, z0), (a, -o, z1), (-a, -o, z1)], (0, -1, 0)); k.mat('dancheong'); F(k, [(-a, -o-.2, z1-1.7), (a, -o-.2, z1-1.7), (a, -o-.2, z1-1.0), (-a, -o-.2, z1-1.0)], (0, -1, 0), [(-a, DC0), (a, DC0), (a, DC1), (-a, DC1)]); k.mat('wood', G2); F(k, [(-a, -o-.5, z1-1.0), (a, -o-.5, z1-1.0), (a, -o-.9, z1+.3), (-a, -o-.9, z1+.3)], (0, -1, 0))
            if side == 0:
                for i in range(n+1): k.mat('wood', RED); k.box((.5, .3, z1-1-z0), (lerp(-a, a, i/n), -o-.1, (z0+z1-1)/2), skip='z+ z- y+')
    def gate(y, X, Y, zb):
        with k.at((0, y, 0)):
            k.mat('ashlar', dense=0); k.box((2*X+4, 2*Y+4, zb), (0, 0, zb/2), skip='z- y+'); z = zb+5.0; body(X, Y, zb, z, 3); far(Roof(X+2.5, Y+2.5, z-.3, z+1.7, X-.9, Y-.9, flare=.4, lift=.65, curve=.2), z, ridge=False)
            body(X-1.0, Y-1.0, z+1.4, z+4.2, 3); far(Roof(X+1.5, Y+1.5, z+3.9, z+7.3, X-3.6, 0, flare=.42, lift=.72, sag=.3, curve=.34), z)
    gate(100, 8.9, 4.3, 1.2); gate(160, 9.6, 4.6, 1.8)
    for y, x0, x1, h in ((100, 12.2, 58, 4.3), (160, 13, 50, 4.8)):       # 행각
        for sg in (-1, 1):
            with k.at((sg*(x0+x1)/2, y, 0)):
                a = (x1-x0)/2; k.mat('giwa')
                for s2 in (1, -1): F(k, [(-a, -3.9*s2, h), (a, -3.9*s2, h), (a, -1.8*s2, h+.95), (-a, -1.8*s2, h+.95)], (0, -s2, 1), [(-a, 0), (a, 0), (a, 2.3), (-a, 2.3)], 40); F(k, [(-a, -1.8*s2, h+.95), (a, -1.8*s2, h+.95), (a, 0, h+2.1), (-a, 0, h+2.1)], (0, -s2, 1), [(-a, 2.3), (a, 2.3), (a, 4.4), (-a, 4.4)], 40)
                k.mat('plain', TILE2); F(k, [(-a, -3.9, h-.2), (a, -3.9, h-.2), (a, -3.9, h), (-a, -3.9, h)], (0, -1, 0)); k.mat('wood', G2); F(k, [(-a, -2.8, h-.7), (a, -2.8, h-.7), (a, -3.85, h-.2), (-a, -3.85, h-.2)], (0, -1, -1)); k.mat('wood', RED2); F(k, [(-a, -2.8, 0), (a, -2.8, 0), (a, -2.8, h-.7), (-a, -2.8, h-.7)], (0, -1, 0)); maru(k, [(-a, 0, h+2.05), (a, 0, h+2.05)], .4, .5, ends=(1, 1))
    with k.at((0, 215, 0)):                                              # 근정전
        k.mat('ashlar', dense=0); k.box((46, 38, 1.4), (0, 0, .7), skip='z- y+'); k.box((38, 30, 1.4), (0, 0, 2.1), skip='z- y+'); body(15.0, 10.4, 2.8, 9.0, 5); far(Roof(15+3.1, 10.4+3.1, 8.7, 11.9, 12.3, 7.7, flare=.5, lift=.95, curve=.2), 9, ridge=False, segs=5, wr=.65)
        body(12.1, 7.5, 11.6, 15.4, 5); R = Roof(12.1+3.1, 7.5+3.1, 15.1, 21.6, 10.4, 0, flare=.55, lift=1.05, sag=.45, curve=.36, bg=.40); far(R, 15, chw=1.35, segs=5, wr=.7); paljak(k, R, .6, tri=4, w=.5, h=.6)
    for y, x, z in ((100, 8, 7.5), (160, 9, 8), (215, 14, 12)):           # 밤에는 처마 밑만 은은하게
        for sx in (-1, 0, 1): lamp(k, (sx*x, y-17 if y < 200 else y-25, .4), WARM, 110, to=(sx*x*.8, y, z), cone=130)
    return dict(ao=24, reach=8, views=[((0, -40, 1.5), (0, 100, 12)), ((30, 20, 30), (0, 150, 8))], lens=(50, 40), size=(700, 420))

# ======== 동상과 해치
JA = {'ㄱ': [[(0, 1), (1, 1), (1, 0)]], 'ㄴ': [[(0, 1), (0, 0), (1, 0)]], 'ㄷ': [[(1, 1), (0, 1), (0, 0), (1, 0)]], 'ㅁ': [[(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]], 'ㅅ': [[(.5, 1), (0, 0)], [(.42, .72), (1, 0)]], 'ㅈ': [[(0, 1), (1, 1)], [(.5, 1), (0, 0)], [(.42, .68), (1, 0)]],
      'ㅊ': [[(.3, 1.3), (.7, 1.3)], [(0, 1), (1, 1)], [(.5, 1), (0, 0)], [(.42, .68), (1, 0)]], 'ㅇ': [[(.5+.5*math.sin(6.2832*i/12), .5+.5*math.cos(6.2832*i/12)) for i in range(13)]],
      'ㅏ': [[(.3, 0), (.3, 1)], [(.3, .5), (1, .5)]], 'ㅣ': [[(.5, 0), (.5, 1)]], 'ㅔ': [[(0, .5), (.5, .5)], [(.5, 0), (.5, 1)], [(1, 0), (1, 1)]], 'ㅐ': [[(0, 0), (0, 1)], [(0, .5), (.8, .5)], [(.8, 0), (.8, 1)]], 'ㅗ': [[(0, 0), (1, 0)], [(.5, 0), (.5, 1)]], 'ㅜ': [[(0, 1), (1, 1)], [(.5, 1), (.5, 0)]]}
def geul(k, word, x, z, sz, y, t=.09, d=.05, vert=False, gap=1.18):
    """돋을새김 한글. word: '세종' 처럼 낱자를 나눈 목록 [('ㅅ','ㅔ',''), ...]. x,z: 첫 글자의 왼쪽 아래"""
    for n, (a, b, c) in enumerate(word):
        ox, oz = (x, z-n*sz*gap) if vert else (x+n*sz*gap, z); hv = b[0] in 'ㅗㅜ'
        if len(b) > 1: L = [(a, .02, .52, .68, 1), (b[0], 0, .60, .42, .58), (b[1], .70, 1, .40, 1), (c, .2, .85, 0, .30)]
        elif hv: L = [(a, .18, .82, .66, 1), (b, 0, 1, .40, .56), (c, .18, .82, 0, .30)] if c else [(a, .15, .85, .52, 1), (b, 0, 1, .06, .38)]
        else: L = [(a, 0, .56, .50, 1), (b, .68, 1, .42, 1), (c, .15, .95, 0, .32)] if c else [(a, 0, .56, .10, .92), (b, .68, 1, 0, 1)]
        for j, x0, x1, z0, z1 in L:
            for line in JA.get(j, []):
                Q = [(ox+sz*lerp(x0, x1, u), oz+sz*lerp(z0, z1, v)) for u, v in line]
                for (ax, az), (bx, bz) in zip(Q, Q[1:]):
                    l = math.dist((ax, az), (bx, bz)) or 1; ux, uz = (bx-ax)/l, (bz-az)/l; h = t*sz/2; e = h if j != 'ㅇ' else h*.3; slab(k, [(ax-ux*e-uz*h, az-uz*e+ux*h), (ax-ux*e+uz*h, az-uz*e-ux*h), (bx+ux*e+uz*h, bz+uz*e-ux*h), (bx+ux*e-uz*h, bz+uz*e+ux*h)], y-d, y, skip=(1, 3) if j == 'ㅇ' else ())

def tier(k, w, d, z0, z1, w1=None, d1=None, y=0, col=STONE, bev=.05, layer='ashlar', dense=1.4):
    """기단 한 단 (위로 갈수록 좁아질 수 있음). 윗모서리를 살짝 딴다. ashlar 는 두 배 가까이 키워 큰 화강석 판으로 쓴다"""
    if layer == 'ashlar':
        with uvs(k, .58, .62, .3*z0, .1): k.color = (1, 1, 1); return _tier(k, w, d, z0, z1, w1, d1, y, (1, .985, .96), bev, layer, dense)
    return _tier(k, w, d, z0, z1, w1, d1, y, col, bev, layer, dense)
def _tier(k, w, d, z0, z1, w1, d1, y, col, bev, layer, dense):
    w1, d1 = w1 or w, d1 or d; k.mat(layer, col, dense=dense); R = [(w, d, z0), (w1, d1, z1-bev), (w1-2*bev, d1-2*bev, z1)]
    for (a, b, p), (a1, b1, q) in zip(R, R[1:]):
        for (x0, y0), (x1, y1) in zip([(-1, -1), (1, -1), (1, 1), (-1, 1)], [(1, -1), (1, 1), (-1, 1), (-1, -1)]): F(k, [(x0*a/2, y+y0*b/2, p), (x1*a/2, y+y1*b/2, p), (x1*a1/2, y+y1*b1/2, q), (x0*a1/2, y+y0*b1/2, q)], (x0+x1, y0+y1, .2))
    a, b = w1/2-bev, d1/2-bev; F(k, [(-a, y-b, z1), (a, y-b, z1), (a, y+b, z1), (-a, y+b, z1)], (0, 0, 1)); k.dense = 0

def yi_figure():
    lo, hi, h = (-.62, -.50, -.02), (.62, .46, 2.12), .0125; S = Sculpt(lo, hi, h); A = Sculpt(lo, hi, h); Y = ((0, 1, 0), .80)
    S.cone((0, .015, 1.0), (0, .02, .18), .165, .275, .0, flat=((0, 1, 0), .82)); S.warp(lambda x, y, z: .010*np.sin(np.arctan2(y, x)*17)*np.clip((.85-z)*2, 0, 1)); S.cut((0, 0, .27), (0, 0, -1))            # 속 철릭
    for x in (-1, 1): S.cone((x*.125, .03, .05), (x*.155, -.15, .045), .066, .052, .02); S.cone((x*.12, .02, .05), (x*.12, .02, .40), .068, .09, .02)
    A.cone((0, .01, 1.02), (0, .015, .40), .185, .285, .0, flat=((0, 1, 0), .84)); A.cut((0, 0, .47), (0, 0, -1)); A.cone((0, -.12, .98), (0, -.24, .40), .085, .10, .01, flat=((0, 1, 0), .35)); A.cut((0, 0, .44), (0, 0, -1))      # 갑옷 자락과 앞 드림
    A.cone((0, 0, 1.06), (0, -.005, 1.36), .175, .205, .04, flat=Y); A.ball((0, -.03, 1.33), (.20, .15, .15), .05); A.cone((-.17, .01, 1.455), (.17, .01, 1.455), .075, .075, .05)
    for x in (-1, 1):
        A.ball((x*.235, .01, 1.44), (.115, .125, .10), .03)                                                                            # 견갑
        e = (x*.375, .045, 1.17); A.cone((x*.27, .01, 1.42), e, .098, .088, .02)
    A.warp(lambda x, y, z: np.where((z < 1.50) & (z > .40), .011*(np.mod(z/.066, 1)-.5), 0)+.004*np.sin(np.arctan2(y, x)*26)*(z < 1.42))                                                              # 미늘 줄
    S.d = np.minimum(S.d, A.d)
    S.cone((-.375, .045, 1.16), (-.355, -.20, 1.06), .070, .052, .02); S.cone((.375, .045, 1.16), (.345, -.115, .955), .070, .052, .02)                                                            # 아래팔
    for p, q in (((-.355, -.13, 1.09), (-.355, -.17, 1.07)), ((.355, -.045, 1.03), (.352, -.075, 1.00))): S.cone(p, q, .078, .072, .01)                                                                    # 토시 깃
    S.ball((-.352, -.245, 1.045), (.052, .058, .060), .015); S.ball((.340, -.155, .915), (.050, .055, .062), .015); S.cone((-.352, -.285, 1.075), (-.30, -.275, 1.06), .018, .015, .01)
    S.ball((0, 0, 1.055), (.196, .168, .038), .01); S.ball((0, -.165, 1.055), (.055, .022, .048), .01); S.cone((0, .145, 1.50), (0, .17, .62), .15, .19, .03, flat=((0, 1, 0), .22))                       # 허리띠, 등 자락
    S.cone((0, .01, 1.46), (0, -.005, 1.60), .075, .070, .02); S.ball((0, -.015, 1.695), (.082, .098, .115), .02); S.ball((0, -.055, 1.625), (.058, .055, .045), .02)                                  # 목과 얼굴
    S.cone((0, -.112, 1.715), (0, -.122, 1.680), .010, .017, .008); S.cone((-.05, -.095, 1.738), (.05, -.095, 1.738), .014, .014, .01); [S.ball((x*.034, -.110, 1.718), .012, .006, 'cut') for x in (-1, 1)]; S.cone((-.03, -.108, 1.650), (.03, -.108, 1.650), .012, .012, .01)
    S.cone((0, -.095, 1.615), (0, -.088, 1.50), .036, .012, .015); [S.cone((x*.02, -.112, 1.655), (x*.055, -.085, 1.60), .010, .006, .008) for x in (-1, 1)]                                        # 수염
    S.ball((0, .0, 1.80), (.118, .132, .125), .01); S.ball((0, -.02, 1.765), (.140, .160, .020), .008); S.cone((0, -.11, 1.765), (0, -.165, 1.750), .075, .05, .01, flat=((0, 0, 1), .20)); S.cone((0, 0, 1.90), (0, 0, 2.07), .024, .008, .012); S.ball((0, 0, 1.945), .034, .008); S.ball((0, 0, 1.985), (.055, .055, .014), .006)   # 투구
    for x in (-1, 1): S.cone((x*.104, .022, 1.76), (x*.128, .025, 1.56), .078, .088, .012, flat=((1, 0, 0), .36))
    S.cone((0, .108, 1.75), (0, .135, 1.55), .105, .125, .012, flat=((0, 1, 0), .35)); return S

def geobukseon(k):
    """기단 앞 작은 거북선. 길이 3 m, 뱃머리가 -Y"""
    k.mat('metal', srgb('#6a5a3a'), dense=0); st = [(-1.18, .26, .42), (-.95, .48, .30), (-.4, .62, .22), (.3, .62, .22), (.95, .50, .32), (1.22, .34, .50)]
    k.loft([[(-w*.55, y, z0), (w*.55, y, z0), (w, y, .62), (-w, y, .62)] for y, w, z0 in st], caps=True, smooth=30)
    k.loft([[(w*1.05*math.cos(a), y, .62+max(.0, h)*math.sin(a)) for a in [math.pi*i/8 for i in range(9)]] for y, w, h in ((-1.12, .34, .16), (-.9, .52, .34), (-.4, .66, .46), (.3, .66, .46), (.9, .54, .36), (1.2, .36, .18))], closed=False, smooth=40)
    F(k, [(.34*1.05*math.cos(a), -1.12, .62+.16*math.sin(a)) for a in [math.pi*i/8 for i in range(9)]], (0, -1, 0))
    k.tube([(0, -1.05, .66), (0, -1.28, .74), (0, -1.36, .92), (0, -1.50, .98), (0, -1.68, .92)], [.10, .09, .085, .11, .05], n=7); k.tube([(-.06, -1.42, 1.04), (-.12, -1.34, 1.16)], [.025, .01], n=4); k.tube([(.06, -1.42, 1.04), (.12, -1.34, 1.16)], [.025, .01], n=4); k.tube([(0, 1.15, .66), (0, 1.40, .80), (0, 1.52, 1.0)], [.07, .05, .02], n=5)
    for y in (-.75, -.45, -.15, .15, .45, .75):
        for a in (.55, 1.05, 1.57, 2.09, 2.59): w, h = .64*(1-.25*abs(y)), .46*(1-.25*abs(y)); p = Vector((w*math.cos(a), y, .62+h*math.sin(a))); n = Vector((math.cos(a), 0, math.sin(a))); k.tube([p-n*.02, p+n*.12], [.022, .003], n=3, caps=False)
        for sg in (-1, 1): k.tube([(sg*.55, y, .56), (sg*1.02, y+.06, .16)], .022, n=4)

def yi_statue(k):
    tier(k, 9.4, 8.6, 0, .45, y=-.5); tier(k, 7.6, 6.8, .45, .95, y=-.4); tier(k, 5.6, 5.0, .95, 3.35, 5.3, 4.7); tier(k, 4.0, 2.2, .95, 2.15, 3.8, 2.0, y=-3.2); tier(k, 5.6, 5.0, 3.35, 3.6, bev=.08)
    tier(k, 3.75, 3.25, 3.6, 9.75, 3.15, 2.75, dense=1.2); tier(k, 3.55, 3.15, 9.75, 10.1, bev=.06); tier(k, 3.3, 2.9, 10.1, 10.5)
    k.mat('metal', srgb('#4b4232')); fy = lambda z: -(3.25/2-(z-3.6)*.25/6.15)
    with k.at((0, fy(6.75)-.02, 6.75), (-2.3, 0, 0)):                     # 이름판
        k.box((1.02, .08, 5.0), (0, 0, 0), skip='y+', bevel=.02); k.mat('metal', srgb('#b59a62')); geul(k, [('ㅊ', 'ㅜ', 'ㅇ'), ('ㅁ', 'ㅜ', ''), ('ㄱ', 'ㅗ', 'ㅇ'), ('ㅇ', 'ㅣ', ''), ('ㅅ', 'ㅜ', 'ㄴ'), ('ㅅ', 'ㅣ', 'ㄴ'), ('ㅈ', 'ㅏ', 'ㅇ'), ('ㄱ', 'ㅜ', 'ㄴ'), ('ㅅ', 'ㅏ', 'ㅇ')], -.215, 1.90, .43, -.04, t=.12, d=.025, vert=True, gap=1.24)
    for side in turn(k, (1, 3)): k.mat('metal', srgb('#57492f')); k.box((3.6, .10, 1.45), (0, -2.74, 2.1), skip='y+', bevel=.03); [k.box((.34, .10, .9), (x, -2.82, 2.05), skip='y+', bevel=.05) for x in (-1.3, -.8, -.25, .3, .85, 1.35)]     # 옆 부조
    with k.at((0, -3.15, 2.15), scale=(.95, .82, .95)): geobukseon(k)
    for sg in (-1, 1):                                                   # 북
        with k.at((sg*2.75, -3.1, .95)): k.mat('metal', srgb('#6a5a3a')); k.box((.7, .7, .35), (0, 0, .175), skip='z-'); k.cyl(.50, .8, (-.4, 0, .92), n=14, axis='x', r2=.50)
    V, Fc, _ = yi_figure().mesh(faces=8600); sc = 6.5/2.075; k.mat('metal', srgb('#5f5644'))
    with k.at((0, 0, 10.5), scale=(sc*1.10, sc*1.12, sc)):
        k.raw(V, Fc, smooth=75); k.box((.94, .74, .03), (0, -.02, .0), skip='z-'); k.mat('metal', srgb('#584e3b'))
        a, b = Vector((-.425, -.345, .035)), Vector((-.350, -.268, 1.17)); d = (b-a).normalized(); k.tube([a, a+d*.03, b], [.020, .034, .038], n=8); k.tube([b-d*.05, b+d*.005], .046, n=8); k.tube([b-d*.34, b-d*.30], .045, n=8); k.lathe([(0, 0), (.072, 0), (.072, .018), (0, .018)], 10, tuple(b+d*.01)); k.tube([b+d*.02, b+d*.28, b+d*.31], [.028, .031, .036], n=8)     # 칼
    for sg in (-1, 1): lamp(k, (sg*6.0, -7.5, .3), WARM, 34, to=(0, -1, 6), cone=100); lamp(k, (sg*5.5, 4.0, .3), WARM, 22, to=(0, 0, 7), cone=100); lamp(k, (sg*6.5, -7.0, 8.5), WARM, 72, to=(0, 0, 13.6), cone=70); lamp(k, (sg*5.5, 5.5, 8.5), WARM2, 40, to=(0, 0, 13.6), cone=70); lamp(k, (sg*2.6, -6.4, .5), WARM, 5, to=(0, -3.2, 2.6), cone=140)
    return dict(ao=32, reach=2.0, views=[((-9, -21, 1.5), (0, 0, 8.2)), ((1.5, -26, 6), (0, 0, 13.4)), ((-10, -11, 1.5), (0, -2.4, 2.4))], lens=(36, 95, 50), size=(620, 700))

def sejong_figure():
    S = Sculpt((-.68, -.74, -.02), (.68, .60, 1.66), .0135); fz = ((1, 0, 0), .45)
    S.cube((0, .16, .24), (.40, .36, .24), .03, .0); S.cube((0, .47, .52), (.40, .055, .50), .05, .01); [S.cube((x*.42, .12, .50), (.050, .36, .055), .03, .02) for x in (-1, 1)]; [S.ball((x*.42, -.25, .52), (.065, .075, .075), .02) for x in (-1, 1)]     # 어좌
    S.ball((0, .16, .60), (.27, .24, .17), .04); S.cone((0, .15, .62), (0, .10, 1.02), .205, .195, .06, flat=((0, 1, 0), .85)); S.cone((-.17, .10, 1.10), (.17, .10, 1.10), .095, .095, .06)                                                             # 몸통
    for x in (-1, 1): S.cone((x*.12, .10, .55), (x*.225, -.33, .54), .145, .135, .05); S.cone((x*.225, -.33, .54), (x*.215, -.38, .06), .135, .150, .05)                                                                                                       # 다리를 덮은 옷자락
    S.cone((-.10, -.29, .50), (-.09, -.36, .05), .135, .17, .09); S.cone((.10, -.29, .50), (.09, -.36, .05), .135, .17, .09); S.cone((-.24, -.36, .04), (.24, -.36, .04), .165, .165, .05)
    S.warp(lambda x, y, z: .011*np.sin(x*62+np.sin(z*9)*1.2)*np.clip((.50-z)*3, 0, 1)*(y < -.2)); S.cut((0, 0, .0), (0, 0, -1))
    for x in (-1, 1): S.cone((x*.13, -.50, .045), (x*.145, -.60, .045), .058, .050, .02)
    S.cone((-.24, .10, 1.08), (-.385, .02, .84), .105, .105, .04); S.cone((-.385, .02, .84), (-.315, -.30, .95), .098, .085, .03); S.cone((-.375, -.04, .84), (-.385, -.02, .62), .10, .085, .04, flat=fz); S.cone((-.33, -.22, .92), (-.355, -.17, .68), .082, .095, .03, flat=fz)      # 든 오른팔과 소매
    S.ball((-.305, -.385, .975), (.040, .060, .030), .012, rot=(18, 0, 0)); [S.cone((-.305+dx, -.42, .985), (-.300+dx*1.3, -.485, 1.000), .014, .011, .006) for dx in (-.030, -.010, .010, .030)]; S.cone((-.275, -.37, .98), (-.245, -.41, .995), .015, .012, .008)
    S.cone((.24, .10, 1.08), (.385, .02, .82), .105, .105, .04); S.cone((.385, .02, .82), (.275, -.27, .735), .098, .085, .03); S.cone((.375, -.03, .82), (.40, -.02, .60), .10, .085, .04, flat=fz); S.ball((.235, -.335, .725), (.055, .050, .032), .012)                                # 왼팔
    S.ball((0, -.088, .985), (.100, .030, .100), .008); S.ball((0, -.115, .985), (.060, .020, .060), .008); S.ball((0, .06, .735), (.212, .186, .028), .02)                                                                                                         # 흉배와 옥대
    q = 1.16; hp = lambda p: tuple(o+(c-o)*q for c, o in zip(p, (0, .06, 1.17))); hr = lambda r: tuple(v*q for v in r) if hasattr(r, '__len__') else r*q                                                                                                  # 머리는 밑에서 올려다보므로 조금 크게
    HC = lambda a, b, ra, rb, k, **o: S.cone(hp(a), hp(b), ra*q, rb*q, k, **o); HB = lambda c, r, k, *o, **w: S.ball(hp(c), hr(r), k, *o, **w)
    S.cone((0, .09, 1.10), (0, .07, 1.22), .085, .076, .03); HB((0, .055, 1.305), (.083, .098, .118), .02); HB((0, .02, 1.245), (.064, .062, .05), .02); [HB((x*.084, .065, 1.305), (.014, .028, .038), .006) for x in (-1, 1)]                              # 얼굴
    HC((0, -.040, 1.325), (0, -.052, 1.288), .010, .018, .008); HC((-.046, -.028, 1.350), (.046, -.028, 1.350), .013, .013, .01); [HB((x*.033, -.040, 1.328), .012, .006, 'cut') for x in (-1, 1)]; HC((-.026, -.036, 1.256), (.026, -.036, 1.256), .011, .011, .008)
    HC((0, -.025, 1.215), (0, -.045, 1.07), .046, .016, .015, flat=((0, 1, 0), .6)); [HC((x*.018, -.042, 1.262), (x*.058, -.018, 1.19), .010, .006, .008) for x in (-1, 1)]; [HC((x*.078, .03, 1.27), (x*.066, -.005, 1.13), .012, .006, .01) for x in (-1, 1)]     # 수염
    HB((0, .055, 1.388), (.096, .110, .052), .008); S.cube(hp((0, .055, 1.372)), (.108, .124, .025), .02, .006); HB((0, .100, 1.440), (.082, .064, .066), .012); [HC((x*.030, .150, 1.415), (x*.046, .158, 1.490), .040, .047, .006, flat=((0, 1, 0), .30)) for x in (-1, 1)]     # 익선관
    return S

def sejong_statue(k):
    tier(k, 11.5, 9.2, 0, .35, y=-.3); tier(k, 9.8, 7.9, .35, .75, y=-.2); tier(k, 7.2, 6.5, .75, 1.15); tier(k, 6.5, 5.9, 1.15, 3.75, 6.3, 5.7, dense=1.1); tier(k, 6.7, 6.1, 3.75, 4.2, bev=.08)
    k.mat('metal', srgb('#c79a4a')); geul(k, [('ㅅ', 'ㅔ', ''), ('ㅈ', 'ㅗ', 'ㅇ'), ('ㄷ', 'ㅐ', ''), ('ㅇ', 'ㅗㅏ', 'ㅇ')], -1.98, 1.95, .86, -2.90, t=.13, d=.07, gap=1.22)
    V, Fc, _ = sejong_figure().mesh(faces=9800); sc = 6.2/1.575; k.mat('metal', srgb('#d2a14c'))
    with k.at((0, .45, 4.2), scale=sc):
        k.raw(V, Fc, smooth=75); k.box((1.12, 1.24, .035), (0, -.06, .0), skip='z-')
        with k.at((.215, -.385, .775), (32, 0, 6)):                       # 책
            k.mat('metal', srgb('#c08f3e'))
            for sg in (-1, 1): k.loft([[(sg*.004, y, .0), (sg*.05, y, .018), (sg*.13, y, .010), (sg*.135, y, -.012), (sg*.004, y, -.016)][::sg] for y in (-.105, .105)], caps=True, smooth=30)
            k.mat('metal', srgb('#8a6227')); [k.box((.007, .16, .002), (sg*x, 0, .0185-abs(x-.05)*.10), skip='z-') for sg in (-1, 1) for x in (.030, .055, .080, .105)]
    for sg in (-1, 1): lamp(k, (sg*4.8, -8.0, 3.4), WARM, 52, to=(0, 0, 7), cone=100); lamp(k, (sg*7.2, 2.5, 3.0), WARM, 40, to=(0, 0, 7.4), cone=100); lamp(k, (sg*2.6, -5.6, .4), WARM, 6, to=(sg*1.5, -2.9, 2.6), cone=160)
    return dict(ao=32, reach=2.0, views=[((5, -19, 1.5), (0, 0, 5.1)), ((-1.5, -21, 5.5), (0, 0, 7.6)), ((-15, -9, 5), (0, 0, 7.3))], lens=(36, 85, 70), size=(560, 640))

def haechi(k):
    S = Sculpt((-.86, -1.42, -.02), (.86, 1.16, 2.06), .023); hd = lambda x, y, z: tuple(Vector((0, -.50, 1.42))+Matrix.Rotation(math.radians(16), 3, 'Z') @ Vector((x, y+.50, z-1.42)))
    S.ball((0, .42, .52), (.50, .52, .50), .10); S.cone((0, .30, .72), (0, -.32, 1.02), .46, .40, .12); S.ball((0, -.42, .92), (.40, .34, .42), .10)                                                                                       # 몸통
    for x in (-1, 1):
        S.cone((x*.26, -.52, .92), (x*.30, -.62, .16), .175, .130, .06); S.ball((x*.30, -.72, .10), (.165, .235, .115), .04); [S.ball((x*.30+d, -.90, .075), (.052, .075, .068), .015) for d in (-.10, 0, .10)]                            # 앞다리
        S.ball((x*.43, .40, .40), (.205, .42, .37), .06); S.ball((x*.46, -.02, .10), (.155, .27, .115), .04); [S.ball((x*.46+d, -.22, .075), (.050, .075, .066), .015) for d in (-.09, 0, .09)]
        for j in range(3): S.ball((x*(.30+.05*j), -.36+.17*j, 1.20-.17*j), (.10, .12, .12), .03)                                                                                                                                        # 어깨 갈기
    S.warp(lambda x, y, z: np.where((z > .55) & (y > -.30), .012*np.sin(z*46)*np.sin(np.arctan2(x, z-.4)*13), 0))                                                                                                                        # 비늘
    S.ball(hd(0, -.55, 1.44), (.39, .40, .36), .06); S.ball(hd(0, -.88, 1.36), (.30, .22, .19), .05); S.ball(hd(0, -.86, 1.17), (.25, .19, .10), .03); S.cube(hd(0, -1.00, 1.235), (.27, .16, .020), .01, .012, 'cut', rot=(0, 0, 16))                 # 머리와 입
    S.ball(hd(0, -1.08, 1.45), (.115, .075, .075), .03); [S.ball(hd(x*.06, -1.145, 1.445), .022, .01, 'cut') for x in (-1, 1)]
    for x in (-1, 1):
        S.ball(hd(x*.175, -.90, 1.565), (.085, .075, .085), .012); S.ball(hd(x*.175, -.968, 1.565), .030, .008, 'cut'); S.cone(hd(x*.07, -.95, 1.665), hd(x*.30, -.84, 1.700), .050, .038, .02); S.cone(hd(x*.32, -.55, 1.60), hd(x*.42, -.46, 1.72), .085, .045, .03)     # 눈, 눈썹, 귀
        [S.cone(hd(x*d, -1.03, 1.27), hd(x*d, -1.04, 1.19), .030, .014, .006) for d in (.09, .20)]
        for j in range(5): a = 1.0+.42*j; S.ball(hd(x*.40*math.sin(a), -.36+.04*j, 1.42+.40*math.cos(a)), .098, .015)                                                                                                                        # 곱슬 갈기
        for j in range(3): S.ball(hd(x*(.10+.10*j), -.30, 1.76-.05*j*j), .095, .015)
    S.cone(hd(0, -.74, 1.74), hd(0, -.62, 1.87), .055, .03, .02); S.ball((0, -.80, .98), .085, .012); S.cone((-.30, -.62, 1.08), (.30, -.62, 1.08), .042, .042, .015)                                                                          # 뿔, 방울
    S.cone((0, .90, .42), (0, .98, .86), .13, .11, .05); S.cone((0, .98, .86), (0, .82, 1.12), .12, .08, .03); [S.ball((x*.10, .96, z), .10, .02) for x in (-1, 1) for z in (.62, .86)]; S.cut((0, 0, .0), (0, 0, -1))                              # 꼬리
    V, Fc, _ = S.mesh(faces=4900); k.age = .18; k.soil = 0; tier(k, 2.30, 3.10, 0, .30, bev=.04, layer='plain'); tier(k, 1.95, 2.75, .30, .46, 1.80, 2.60, bev=.02, layer='plain'); tier(k, 1.72, 2.50, .46, .86, bev=.02, layer='plain'); tier(k, 1.84, 2.62, .86, 1.00, 2.02, 2.82, bev=.02, layer='plain'); tier(k, 2.06, 2.86, 1.00, 1.22, bev=.05, layer='plain')
    for side in turn(k, (0, 1, 2, 3)):
        a, o = (.86, 1.25) if side % 2 == 0 else (1.25, .86); k.mat('plain', STONE2, dense=0); n = 2 if side % 2 == 0 else 3
        for i in range(n): w = 2*a/n-.14; x = lerp(-a, a, (i+.5)/n); k.box((w, .04, .26), (x, -o-.005, .66), skip='y+', bevel=.018)
    k.mat('plain', (.60, .57, .52)); k.age = .30
    with k.at((0, .12, 1.22), scale=.98): k.raw(V, Fc, smooth=70)
    for sg in (-1, 1): lamp(k, (sg*2.2, -3.4, 1.5), WARM, 9, to=(0, -.2, 1.9), cone=130); lamp(k, (sg*2.8, 1.2, 1.2), WARM, 6, to=(0, .3, 1.8), cone=140)
    return dict(ao=40, reach=.9, views=[((-2.6, -6.6, 1.5), (0, 0, 1.6)), ((4.6, -4.2, 1.5), (0, .1, 1.6))], lens=(50, 50), size=(560, 560))

# ======== 실행
def clean(k):
    """넓이 없는 삼각형과 겹친 삼각형을 뺀다 (미리보기의 Blender 가 이런 면에서 멈춘다)"""
    for n, r in k.res.items():
        t = r[9].reshape(-1, 3); p = r[0][t]; a = np.linalg.norm(np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]), axis=1)/2; ok = (a > 2e-7) & (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
        _, f = np.unique(np.sort(t, 1), axis=0, return_index=True); u = np.zeros(len(t), bool); u[f] = True; b = t[~(ok & u)]
        if len(b): print(f'[{k.name}] {n}: 빈 면 {len(b)} 개를 뺌', np.round(r[0][b[0]], 2).tolist())
        t = t[ok & u]; used, inv = np.unique(t.ravel(), return_inverse=True); k.res[n] = tuple(x[used] for x in r[:9])+(inv.reshape(-1).astype(np.uint32),)
    k.stat = {n: (len(v[0]), len(v[9])//3) for n, v in k.res.items()}; return k
def plaque(k):
    """현판의 네 귀퉁이는 틀에 닿아 있어 굽는 광선이 막힌다. 아래에서 비춘 빛을 직접 준다 (아래가 조금 더 밝게)"""
    for r in k.res.values():
        m = r[4] == LAYERS['sign'][0]
        if m.any() and k.lights: r[8][m] = np.outer(1.05-.40*r[2][m][:, 1], (1, .88, .70))
    return k
def glow(k, dif=1.25, emi=2.6):
    """저장할 때만 쓴다. 게임은 구운 투광등을 색 x (1-금속도)에만 곱하므로 금속(동상, 종)은 15%만 밝아진다. 모자란 몫을 발광으로 옮긴다"""
    out = {}
    for n, r in k.res.items():
        m = np.isin(r[4], [LAYERS['metal'][0], LAYERS['shutter'][0]]); r = list(r); q = r[8] @ np.array([.4, .5, .1])*(.30+.70*r[7]**1.4); q = 1.25*q**1.2; r[5] = np.where(m, np.clip(r[5]+q*.85*dif/emi, 0, 1), r[5]); out[n] = tuple(r)      # 구석은 어둡게, 밝은 곳은 더 밝게
    return out
ASSETS = {f.__name__: f for f in (gwanghwamun, sungnyemun, gung_wall, dongsipjagak, bosingak, hanok_a, hanok_b, hanok_c, palace_back, yi_statue, sejong_statue, haechi)}
if __name__ == '__main__':
    arg = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; os.makedirs(PV, exist_ok=True)
    for name in [a for a in arg if a in ASSETS]:
        t = time.time(); k = HKit(name); o = ASSETS[name](k); print(f'[{name}] 쌓기 {time.time()-t:.1f}s'); plaque(clean(k.bake(ao=o.get('ao', 32), reach=o.get('reach', 4)))); keep = k.res; k.res = glow(k); k.save(); k.res = keep
        A = np.concatenate([r[0] for r in k.res.values()]); print(f'[{name}] 크기', np.round(A.max(0)-A.min(0), 2), '최저', np.round(A.min(0), 2), '최고', np.round(A.max(0), 2), '삼각형', sum(v[1] for v in k.stat.values()))
        if 'nopv' in arg: continue
        ls = o['lens'] if hasattr(o['lens'], '__len__') else [o['lens']]*len(o['views'])
        for nt in (False, True):
            if ('day' in arg and nt) or ('night' in arg and not nt): continue
            for l in sorted(set(ls)): k.preview(f"{PV}{name}_{'night' if nt else 'day'}_{l}.png", [v for v, q in zip(o['views'], ls) if q == l], size=o.get('size', (700, 470)), night=nt, lens=l, samples=16)
