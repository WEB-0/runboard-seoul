# 런보드 서울 모델링 도구 (Blender 5.1 안에서 실행)
# 면을 쌓아 올려 하나의 자산을 만들고, 꼭짓점마다 재질 번호·색·차폐(AO)·야간 조명을 구워 assets/mesh/*.png 로 내보낸다.
# 좌표: Blender 기준 Z가 위, 앞면은 -Y. 단위는 미터. 내보낼 때 three.js 좌표(Y가 위, 앞면 +Z)로 바꾼다.
import bpy, math, json, os, sys, time
import numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'assets', 'mesh')
def png(path, data):
    """바이트열을 8비트 RGB 그림의 화소로 담는다. 브라우저에서는 src/assets.js 의 unpng 가 압축만 풀어 그대로 꺼낸다"""
    import zlib, struct, math
    n = -(-len(data)//3); w = math.ceil(math.sqrt(n)); h = -(-n//w); data = data+b'\0'*(w*h*3-len(data)); rows = b''.join(b'\0'+data[i*w*3:(i+1)*w*3] for i in range(h))
    ch = lambda t, b: struct.pack('>I', len(b))+t+b+struct.pack('>I', zlib.crc32(t+b))
    with open(path, 'wb') as f: f.write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))+ch(b'IDAT', zlib.compress(rows, 9))+ch(b'IEND', b''))

# ---- 재질 번호. 이름 -> (번호, 타일 크기 m, 미리보기 기본색, 거칠기, 금속성)
LAYERS = {
    # 512px 타일. 꼭짓점 색을 곱한다. (중립) 표시는 거의 흰색이라 꼭짓점 색이 곧 표면색이 된다
    'plain':     (0, 1.0, (1, 1, 1), .60, 0),          # 무늬 없음 (중립)
    'metal':     (1, 2.0, (1, 1, 1), .38, 1),          # 매끈한 금속 (중립)
    'concrete':  (2, 3.0, (1, 1, 1), .85, 0),          # 콘크리트 (중립)
    'ashlar':    (3, 4.0, (.62, .58, .52), .80, 0),    # 다듬은 화강석 쌓기: 궁궐 기단, 성문 육축. 한 타일에 가로 4 x 세로 8단
    'paving':    (4, 2.4, (.55, .53, .50), .75, 0),    # 화강석 판석 바닥
    'giwa':      (5, 1.2, (.16, .165, .17), .70, 0),   # 기와. u = 처마와 나란한 방향(수키와 간격 0.3 m), v = 물매 방향
    'dancheong': (6, 1.2, (.10, .33, .27), .65, 0),    # 단청 띠. u 방향으로 1.2 m 반복, v 0..1 이 띠의 아래..위
    'wood':      (7, 1.0, (1, 1, 1), .70, 0),          # 칠한 나무 (중립)
    'brick':     (8, 1.2, (.42, .17, .11), .85, 0),    # 붉은 벽돌
    'stucco':    (9, 4.0, (1, 1, 1), .88, 0),          # 빗물 자국 있는 칠벽 (중립)
    'panel':     (10, 3.0, (1, 1, 1), .45, .3),        # 금속 패널, 이음매 (중립)
    'rubble':    (11, 3.0, (.45, .43, .40), .88, 0),   # 산성·축대의 거친 돌쌓기
    'soil':      (12, 3.0, (.20, .15, .10), .95, 0),
    'lawn':      (13, 2.0, (.16, .24, .07), .95, 0),
    'bark':      (14, 1.0, (.20, .15, .12), .92, 0),
    'asphalt':   (15, 2.0, (.10, .10, .10), .85, 0),
    'sidewalk':  (16, 1.2, (.46, .44, .42), .82, 0),   # 보도블록
    'rock':      (17, 4.0, (.42, .39, .35), .88, 0),
    'planks':    (18, 1.0, (1, 1, 1), .75, 0),         # 널판 (중립)
    'shutter':   (19, 1.0, (1, 1, 1), .50, .5),        # 골판·셔터 (중립), v 방향으로 골 10개
    'whitetile': (20, 1.0, (.85, .86, .85), .25, 0),   # 터널 벽 타일
    'fabric':    (21, .5, (1, 1, 1), .92, 0),          # 천 (중립)
    # 무늬를 셰이더가 직접 그리는 것
    'curtain':   (40, 1.0, (.30, .40, .48), .12, 0),   # 유리 커튼월. uv 1칸 = 창 한 장(모듈 폭 x 층고). 꼭짓점 색 = 유리 색조. param = 밤에 켜진 창 비율(0..255)
    'curtain2':  (41, 1.0, (.30, .40, .48), .12, 0),   # 가로띠(스팬드럴)가 굵은 커튼월
    'glass':     (42, 1.0, (.10, .13, .15), .06, 0),   # 무늬 없는 유리
    # 탈것 전용
    'paint':     (48, 1.0, (1, 1, 1), .30, 0),         # 차체 도장. 흰색 꼭짓점 색이면 차마다 다른 색을 곱한다
    'autoglass': (49, 1.0, (.03, .035, .04), .05, 0),
    'rubber':    (50, 1.0, (.03, .03, .03), .90, 0),
    'chrome':    (51, 1.0, (.75, .76, .78), .12, 1),
    'headlight': (52, 1.0, (.95, .95, .92), .10, 0),   # 밤에 켜지는 전조등
    'taillight': (53, 1.0, (.55, .02, .02), .20, 0),   # 밤에 켜지고 제동하면 밝아진다
    'indicator': (54, 1.0, (.9, .35, .05), .20, 0),
    'sign':      (60, 1.0, (1, 1, 1), .55, 0),         # 간판 그림판. uv 는 0..1 로 두고 param = 그림 종류(README 표)
}
ID2NAME = {v[0]: k for k, v in LAYERS.items()}

def srgb(h):
    """'#rrggbb' 또는 0..255 세 수 -> 선형 색 (꼭짓점 색은 모두 선형으로 다룬다)"""
    if isinstance(h, str):
        h = h.lstrip('#'); h = [int(h[i:i+2], 16) for i in (0, 2, 4)]
    return tuple(((c/255)/12.92 if c/255 <= .04045 else ((c/255+.055)/1.055)**2.4) for c in h)

class _Part:
    def __init__(s):
        s.p = []; s.uv = []; s.n = []           # 면의 꼭짓점마다
        s.fs = []; s.fl = []; s.fc = []; s.fe = []; s.fp = []; s.fsm = []; s.fd = []   # 면마다: 크기, 재질, 색, 발광, param, 매끈함(도), 잘게 나누기
        s.vc = []                                # 꼭짓점마다 덧색 (없으면 1)

class Kit:
    def __init__(s, name):
        s.name = name; s.parts = {}; s.meta = {}; s.lights = []; s.M = Matrix.Identity(4); s._st = []
        s.layer = 'plain'; s.color = (1, 1, 1); s.emit = 0; s.param = 0; s.dense = 0.0; s.smooth = 0
        s.part('main')
    # ---- 상태
    def part(s, name):
        """지금부터 쌓는 면이 들어갈 덩어리. 바퀴처럼 따로 움직일 것은 part 를 나눈다"""
        s.parts.setdefault(name, _Part()); s.cur = s.parts[name]; return s
    def mat(s, layer, color=(1, 1, 1), emit=0, param=0, dense=None):
        """color: 선형 0..1 (srgb('#..') 로 바꿔 넣기). emit: 0..1 스스로 내는 빛(밤에 켜짐). dense: 이 길이(m)보다 긴 사각면은 나눈다(0이면 그대로)"""
        assert layer in LAYERS, layer
        s.layer = layer; s.color = tuple(color); s.emit = emit; s.param = param
        if dense is not None: s.dense = dense
        return s
    def push(s, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        """rot 은 도 단위 XYZ. scale 은 수 하나 또는 셋"""
        if not hasattr(scale, '__len__'): scale = (scale,)*3
        s._st.append(s.M.copy())
        s.M = s.M @ Matrix.LocRotScale(Vector(loc), Euler([math.radians(a) for a in rot]), Vector(scale)); return s
    def pop(s): s.M = s._st.pop(); return s
    def at(s, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        k = s
        class _C:
            def __enter__(c): k.push(loc, rot, scale); return k
            def __exit__(c, *a): k.pop()
        return _C()
    # ---- 면 하나
    def face(s, pts, uvs=None, smooth=None, vcol=None):
        """pts: 3개 이상의 점 (바깥에서 볼 때 반시계). uvs 가 없으면 면이 보는 방향으로 미터 단위 투영"""
        P = s.cur; W = [s.M @ Vector(p) for p in pts]
        if s.M.determinant() < 0: W.reverse(); uvs = list(reversed(uvs)) if uvs is not None else None; vcol = list(reversed(vcol)) if vcol is not None else None
        if uvs is None:
            n = Vector((0, 0, 0))
            for i in range(len(W)):
                a, b = W[i], W[(i+1) % len(W)]; n += Vector(((a.y-b.y)*(a.z+b.z), (a.z-b.z)*(a.x+b.x), (a.x-b.x)*(a.y+b.y)))
            a = [abs(c) for c in n]
            if a[2] >= a[0] and a[2] >= a[1]: uvs = [(p.x, p.y) for p in W]
            elif a[1] >= a[0]: uvs = [((p.x if n.y < 0 else -p.x), p.z) for p in W]
            else: uvs = [((p.y if n.x > 0 else -p.y), p.z) for p in W]
        P.p += [tuple(p) for p in W]; P.uv += [tuple(u) for u in uvs]; P.vc += (list(vcol) if vcol is not None else [(1, 1, 1)]*len(W))
        P.fs.append(len(W)); P.fl.append(LAYERS[s.layer][0]); P.fc.append(s.color); P.fe.append(s.emit); P.fp.append(s.param)
        P.fsm.append(s.smooth if smooth is None else smooth); P.fd.append(s.dense); return s
    # ---- 기본 입체
    def box(s, size, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0, skip='', base=False):
        """size=(x,y,z). loc 은 중심, base=True 면 밑면 중심. bevel: 모서리 따기(m), 가까이 보이는 물건에 쓰면 빛이 산다. skip: 뺄 면 'x+ x- y+ y- z+ z-'"""
        x, y, z = [a/2 for a in size]; loc = (loc[0], loc[1], loc[2]+(z if base else 0)); skip = skip.split()
        with s.at(loc, rot):
            b = min(bevel, x*.49, y*.49, z*.49)
            F = {'x+': [(x, -y, -z), (x, y, -z), (x, y, z), (x, -y, z)], 'x-': [(-x, y, -z), (-x, -y, -z), (-x, -y, z), (-x, y, z)],
                 'y-': [(-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z)], 'y+': [(x, y, -z), (-x, y, -z), (-x, y, z), (x, y, z)],
                 'z+': [(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], 'z-': [(-x, y, -z), (x, y, -z), (x, -y, -z), (-x, -y, -z)]}
            ax = {'x': 0, 'y': 1, 'z': 2}
            for k, q in F.items():
                if k in skip: continue
                if b > 0:
                    i = ax[k[0]]; q = [tuple(c if j == i else c-math.copysign(b, c) for j, c in enumerate(p)) for p in q]
                s.face(q, smooth=0)
            if b > 0:
                S = (-1, 1)
                for a in S:
                    for c in S:
                        s._q([(a*(x-b), c*y, -z+b), (a*x, c*(y-b), -z+b), (a*x, c*(y-b), z-b), (a*(x-b), c*y, z-b)], (a, c, 0))
                        s._q([(a*(x-b), -y+b, c*z), (a*x, -y+b, c*(z-b)), (a*x, y-b, c*(z-b)), (a*(x-b), y-b, c*z)], (a, 0, c))
                        s._q([(-x+b, a*(y-b), c*z), (-x+b, a*y, c*(z-b)), (x-b, a*y, c*(z-b)), (x-b, a*(y-b), c*z)], (0, a, c))
                        for e in S: s._q([(a*(x-b), c*(y-b), e*z), (a*x, c*(y-b), e*(z-b)), (a*(x-b), c*y, e*(z-b))], (a, c, e))
        return s
    def _q(s, pts, out):
        a, b, c = Vector(pts[0]), Vector(pts[1]), Vector(pts[2])
        if (b-a).cross(c-a).dot(Vector(out)) < 0: pts = list(reversed(pts))
        s.face(pts, smooth=0)
    def cyl(s, r, h, loc=(0, 0, 0), n=16, r2=None, axis='z', caps=True, smooth=60, rot=(0, 0, 0)):
        """loc 은 밑면 중심에서 axis 방향으로 h. r2: 위 반지름"""
        r2 = r if r2 is None else r2
        prof = [(r, 0), (r2, h)]
        if caps: prof = [(0, 0)]+prof+[(0, h)]
        R = {'z': (0, 0, 0), 'x': (0, 90, 0), 'y': (-90, 0, 0)}[axis]
        with s.at(loc, rot):
            with s.at(rot=R): s.lathe(prof, n, smooth=smooth)
        return s
    def lathe(s, prof, n=24, loc=(0, 0, 0), smooth=40, a0=0, a1=360, sx=1, sy=1):
        """prof: [(반지름, 높이)...] 아래에서 위로. Z축으로 돌린다"""
        A = [math.radians(a0+(a1-a0)*i/n) for i in range(n+1)]; L = [0]
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]): L.append(L[-1]+math.hypot(r1-r0, z1-z0))
        rm = max(p[0] for p in prof)
        with s.at(loc):
            for j, ((r0, z0), (r1, z1)) in enumerate(zip(prof, prof[1:])):
                for i in range(n):
                    a, b = A[i], A[i+1]; u0, u1 = a*rm, b*rm
                    pt = lambda r, t, z: (r*math.cos(t)*sx, r*math.sin(t)*sy, z)
                    if r0 < 1e-6 and r1 < 1e-6: continue
                    if r0 < 1e-6: s.face([pt(r1, b, z1), pt(r1, a, z1), pt(0, 0, z0)], [(u1, L[j+1]), (u0, L[j+1]), ((u0+u1)/2, L[j])], smooth)
                    elif r1 < 1e-6: s.face([pt(r0, a, z0), pt(r0, b, z0), pt(0, 0, z1)], [(u0, L[j]), (u1, L[j]), ((u0+u1)/2, L[j+1])], smooth)
                    else: s.face([pt(r0, a, z0), pt(r0, b, z0), pt(r1, b, z1), pt(r1, a, z1)], [(u0, L[j]), (u1, L[j]), (u1, L[j+1]), (u0, L[j+1])], smooth)
        return s
    def prism(s, poly, z0, z1, caps='both', smooth=0, holes=()):
        """2차원 다각형(반시계)을 z0..z1 로 세운다. caps: both/top/bottom/none"""
        L = 0
        for ring, hole in [(poly, False)]+[(h, True) for h in holes]:
            L = 0
            for i in range(len(ring)):
                a, b = ring[i], ring[(i+1) % len(ring)]; d = math.hypot(b[0]-a[0], b[1]-a[1])
                if hole: a, b = b, a
                s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], [(L, z0), (L+d, z0), (L+d, z1), (L, z1)], smooth); L += d
        if caps != 'none':
            rings = [[Vector((x, y, 0)) for x, y in poly]]+[[Vector((x, y, 0)) for x, y in h] for h in holes]; flat = [p for r in rings for p in r]
            for t in tessellate_polygon(rings):
                a, b, c = [flat[i] for i in t]
                if (b-a).cross(c-a).z < 0: b, c = c, b
                if (b-a).cross(c-a).length < 1e-10: continue
                if caps in ('both', 'top'): s.face([(q.x, q.y, z1) for q in (a, b, c)], smooth=0)
                if caps in ('both', 'bottom'): s.face([(q.x, q.y, z0) for q in (a, c, b)], smooth=0)
        return s
    def plate(s, poly, y0, y1, **k):
        """정면(XZ 평면)에 그린 다각형을 앞뒤(y0..y1, y0가 앞)로 두껍게. 구멍은 holes"""
        with s.at(rot=(90, 0, 0)): s.prism(poly, -y1, -y0, **k)
        return s
    def loft(s, rings, closed=True, caps=False, smooth=60, vscale=1, uscale=1):
        """rings: 점 수가 같은 3차원 고리들을 차례로 잇는다. 고리는 진행 방향에서 보아 반시계"""
        n = len(rings[0]); m = n if closed else n-1; R = [[Vector(p) for p in r] for r in rings]; v = 0
        U = [0]
        for i in range(m): U.append(U[-1]+(R[0][(i+1) % n]-R[0][i]).length*uscale)
        for a, b in zip(R, R[1:]):
            dv = sum((q-p).length for p, q in zip(a, b))/n*vscale
            for i in range(m):
                j = (i+1) % n; q = [a[i], a[j], b[j], b[i]]
                if (q[2]-q[0]).cross(q[3]-q[1]).length < 1e-12: continue
                uv = [(U[i], v), (U[i+1], v), (U[i+1], v+dv), (U[i], v+dv)]
                if (q[0]-q[1]).length < 1e-7: q.pop(0); uv.pop(0)
                elif (q[2]-q[3]).length < 1e-7: q.pop(3); uv.pop(3)
                s.face(q, uv, smooth)
            v += dv
        if caps: s.face(list(reversed(rings[0])), smooth=0); s.face(rings[-1], smooth=0)
        return s
    def surf(s, fn, nu, nv, uv=None, smooth=80, flip=False, double=False):
        """fn(a,b) (0..1) -> 점. uv(a,b) -> 텍스처 좌표(미터). flip: 뒤집기"""
        P = [[Vector(fn(i/nu, j/nv)) for i in range(nu+1)] for j in range(nv+1)]
        T = [[(uv(i/nu, j/nv) if uv else (i/nu, j/nv)) for i in range(nu+1)] for j in range(nv+1)]
        for j in range(nv):
            for i in range(nu):
                q = [P[j][i], P[j][i+1], P[j+1][i+1], P[j+1][i]]; t = [T[j][i], T[j][i+1], T[j+1][i+1], T[j+1][i]]
                if (q[2]-q[0]).cross(q[3]-q[1]).length < 1e-12: continue
                if flip or double: s.face(q[::-1], t[::-1], smooth)
                if not flip or double: s.face(q, t, smooth)
        return s
    def tube(s, path, r, n=8, closed=False, caps=True, smooth=70, sq=None):
        """점들을 따라가는 둥근 관. r 은 수 또는 점마다의 목록. sq=(w,h) 면 네모 단면"""
        P = [Vector(p) for p in path]; m = len(P); rr = r if hasattr(r, '__len__') else [r]*m
        T = [((P[(i+1) % m] if closed or i < m-1 else P[i])-(P[i-1] if closed or i > 0 else P[i])).normalized() for i in range(m)]
        up = Vector((0, 0, 1)) if abs(T[0].z) < .9 else Vector((1, 0, 0)); N = (up-T[0]*up.dot(T[0])).normalized(); rings = []
        for i in range(m):
            if i: N = (N-T[i]*N.dot(T[i])); N = N.normalized() if N.length > 1e-6 else T[i].orthogonal().normalized()
            B = T[i].cross(N)
            if sq: w, h = sq; rings.append([P[i]+B*a*w/2+N*b*h/2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))][::-1])
            else: rings.append([P[i]+(N*math.cos(a)+B*math.sin(a))*rr[i] for a in [2*math.pi*k/n for k in range(n)]])
        if closed: rings.append(rings[0])
        s.loft(rings, caps=caps and not closed, smooth=0 if sq else smooth); return s
    def bmesh(s, me, pick=None, smooth=40, uv=None):
        """Blender 메시(수정자를 적용한 결과 등)를 그대로 가져온다. pick(중심, 법선, 재질번호) -> dict(layer=,color=,emit=,param=) 로 면마다 재질을 고를 수 있다"""
        ul = me.uv_layers.active.data if (uv == 'mesh' and me.uv_layers.active) else None
        for f in me.polygons:
            if pick:
                d = pick(f.center, f.normal, f.material_index)
                if d is None: continue
                s.mat(d.get('layer', s.layer), d.get('color', s.color), d.get('emit', 0), d.get('param', 0))
            s.face([me.vertices[i].co for i in f.vertices], [tuple(ul[l].uv) for l in f.loop_indices] if ul else None, smooth)
        return s
    def raw(s, V, F, uv=None, smooth=80, vcol=None):
        """점 배열과 면 배열(3각/4각)"""
        for f in F: s.face([V[i] for i in f], [uv[i] for i in f] if uv is not None else None, smooth, [vcol[i] for i in f] if vcol is not None else None)
        return s
    def copy(s, src, mats, color=None):
        """이미 쌓은 part(src 이름)를 변환 행렬(Matrix)마다 복제해 지금 part 에 넣는다"""
        A = s.parts[src]; P = s.cur
        for M in mats:
            M = s.M @ M; flip = M.determinant() < 0; i = 0
            for f, n in enumerate(A.fs):
                r = range(i, i+n); r = list(reversed(r)) if flip else r
                P.p += [tuple(M @ Vector(A.p[k])) for k in r]; P.uv += [A.uv[k] for k in r]; P.vc += [A.vc[k] for k in r]
                P.fs.append(n); P.fl.append(A.fl[f]); P.fc.append(color or A.fc[f]); P.fe.append(A.fe[f]); P.fp.append(A.fp[f]); P.fsm.append(A.fsm[f]); P.fd.append(A.fd[f]); i += n
        return s
    def drop(s, name): s.parts.pop(name, None); return s
    # ---- 야간 투광등
    def flood(s, pos, color=(1, .72, .42), power=30, to=None, cone=70):
        """경관 조명. to 를 주면 그 방향으로 cone(도) 안만 비춘다. power 30 이면 3 m 앞 벽이 환하다"""
        s.lights.append((Vector(pos), color, power, Vector(to) if to else None, cone)); return s
    # ---- 굽기와 내보내기
    def _solve(s, P):
        """면 -> 삼각형 꼭짓점 배열"""
        p = np.array(P.p, np.float64).reshape(-1, 3); uv = np.array(P.uv, np.float64).reshape(-1, 2); vc = np.array(P.vc, np.float64).reshape(-1, 3)
        op, ou, oc, of = [], [], [], []; i = 0
        for f, n in enumerate(P.fs):
            q = p[i:i+n]; t = uv[i:i+n]; c = vc[i:i+n]; i += n; d = P.fd[f]
            if n == 4 and d > 0:
                a = max(np.linalg.norm(q[1]-q[0]), np.linalg.norm(q[2]-q[3])); b = max(np.linalg.norm(q[3]-q[0]), np.linalg.norm(q[2]-q[1]))
                nu, nv = max(1, min(64, math.ceil(a/d-.01))), max(1, min(64, math.ceil(b/d-.01)))
                if nu*nv > 1:
                    g = lambda A, x, y: (A[0]*(1-x)+A[1]*x)*(1-y)+(A[3]*(1-x)+A[2]*x)*y
                    for y in range(nv):
                        for x in range(nu):
                            C = [(x/nu, y/nv), ((x+1)/nu, y/nv), ((x+1)/nu, (y+1)/nv), (x/nu, (y+1)/nv)]
                            op.append(np.array([g(q, *w) for w in C])); ou.append(np.array([g(t, *w) for w in C])); oc.append(np.array([g(c, *w) for w in C])); of.append(f)
                    continue
            op.append(q); ou.append(t); oc.append(c); of.append(f)
        tri_p, tri_u, tri_c, tri_f, tri_n = [], [], [], [], []
        for q, t, c, f in zip(op, ou, oc, of):
            n = len(q); nn = np.zeros(3)
            for k in range(n): nn += np.cross(q[k], q[(k+1) % n])
            L = np.linalg.norm(nn)
            if L < 1e-14: continue
            nn /= L
            if n <= 4: T = [(0, 1, 2)] if n == 3 else [(0, 1, 2), (0, 2, 3)]
            else:
                T = tessellate_polygon([[Vector(x) for x in q]]); T = [t3 if np.dot(np.cross(q[t3[1]]-q[t3[0]], q[t3[2]]-q[t3[0]]), nn) > 0 else (t3[0], t3[2], t3[1]) for t3 in T]
            for t3 in T: tri_p.append(q[list(t3)]); tri_u.append(t[list(t3)]); tri_c.append(c[list(t3)]); tri_f.append(f); tri_n.append(nn)
        tp = np.array(tri_p).reshape(-1, 3); tu = np.array(tri_u).reshape(-1, 2); tc = np.array(tri_c).reshape(-1, 3); tf = np.repeat(np.array(tri_f), 3); tn = np.repeat(np.array(tri_n), 3, axis=0)
        # 매끈한 면: 같은 자리의 법선을 각도 안에서 평균
        sm = np.array(P.fsm, float)[tf]; N = tn.copy(); idx = np.nonzero(sm > 0)[0]
        if len(idx):
            ar = np.linalg.norm(np.cross(tp[1::3]-tp[0::3], tp[2::3]-tp[0::3]), axis=1); ar = np.repeat(ar, 3)
            key = np.round(tp[idx]/2e-4).astype(np.int64); order = np.lexsort(key.T); ks = key[order]; cut = np.nonzero(np.any(np.diff(ks, axis=0) != 0, axis=1))[0]+1
            for grp in np.split(order, cut):
                g = idx[grp]
                if len(g) < 2: continue
                n = tn[g]; D = n @ n.T; W = (D >= np.cos(np.radians(sm[g]))[:, None]-1e-6)*ar[g][None, :]; v = W @ n; l = np.linalg.norm(v, axis=1); ok = l > 1e-12; N[g[ok]] = v[ok]/l[ok][:, None]
        fl = np.array(P.fl)[tf]; fc = np.array(P.fc, float).reshape(-1, 3)[tf]*tc; fe = np.array(P.fe, float)[tf]; fp = np.array(P.fp, float)[tf]
        # 타일 재질은 uv 를 미터에서 타일 단위로
        ts = np.ones(256)
        for v in LAYERS.values(): ts[v[0]] = v[1]
        tu = tu/ts[fl][:, None]
        return tp, N, tu, fc, fl, fe, fp
    def bake(s, ao=48, reach=6.0, ground=True, only=None):
        t0 = time.time(); s.res = {}
        A = {k: s._solve(P) for k, P in s.parts.items() if P.fs and (only is None or k in only)}
        allp = np.concatenate([a[0] for a in A.values()]); V = [tuple(x) for x in allp]; F = [(i, i+1, i+2) for i in range(0, len(V), 3)]
        if ground:
            e = float(np.abs(allp[:, :2]).max()*3+reach*2); z = float(allp[:, 2].min())-1e-3; b = len(V); V += [(-e, -e, z), (e, -e, z), (e, e, z), (-e, e, z)]; F += [(b, b+1, b+2), (b, b+2, b+3)]
        bvh = BVHTree.FromPolygons(V, F, all_triangles=True)
        # 반구에 고르게 뿌린 방향
        i = np.arange(max(ao, 1))+.5; ph = i*2.399963; r = np.sqrt(i/max(ao, 1)); dirs = np.stack([r*np.cos(ph), r*np.sin(ph), np.sqrt(1-r*r)], 1)
        for k, (p, n, u, c, l, e, pa) in A.items():
            dat = np.concatenate([np.round(p, 4), np.round(n, 2), np.round(u, 4), np.round(c, 3), l[:, None], np.round(e, 3)[:, None], pa[:, None]], 1)
            uq, first, inv = np.unique(dat, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); p, n, u, c, l, e, pa = [x[first] for x in (p, n, u, c, l, e, pa)]
            occ = np.ones(len(p)); ngt = np.zeros((len(p), 3)); eps = max(2e-3, reach*1e-3); memo = {}
            for j in range(len(p)):
                q = tuple(np.round(p[j], 3))+tuple(np.round(n[j], 1))
                if q in memo: occ[j], ngt[j] = memo[q]; continue
                N = Vector(n[j]); O = Vector(p[j])+N*eps
                if ao:
                    T = N.orthogonal().normalized(); B = N.cross(T); h = 0
                    for d in dirs:
                        hit = bvh.ray_cast(O, T*d[0]+B*d[1]+N*d[2], reach)
                        if hit[0] is not None: h += 1-(hit[3]/reach)**.5*.85
                    occ[j] = 1-h/ao
                for (lp, lc, pw, to, cone) in s.lights:
                    d = lp-O; D = d.length
                    if D < 1e-3: continue
                    d /= D; w = N.dot(d)
                    if w <= 0: continue
                    if to is not None:
                        a = math.degrees(math.acos(max(-1, min(1, (-d).dot((to-lp).normalized())))));
                        if a > cone/2: continue
                        w *= 1-(a/(cone/2))**2*.8
                    if D > .3 and bvh.ray_cast(O, d, D-.05)[0] is not None: continue
                    ngt[j] += np.array(lc)*(pw*w/(D*D+1.5))
                memo[q] = (occ[j], ngt[j].copy())
            s.res[k] = (p, n, u, np.clip(c, 0, 1), l, e, pa, np.clip(occ, 0, 1), ngt, inv.astype(np.uint32))
        s.stat = {k: (len(v[0]), len(v[9])//3) for k, v in s.res.items()}
        print(f'[{s.name}] 굽기 {time.time()-t0:.1f}s', {k: f'{v[0]}점 {v[1]}면' for k, v in s.stat.items()}); return s
    def save(s, path=None):
        path = path or os.path.join(OUT, s.name+'.png'); os.makedirs(os.path.dirname(path), exist_ok=True); H = {'name': s.name, 'parts': [], 'meta': s.meta}; blob = b''
        def put(a):
            nonlocal blob
            while len(blob) % 4: blob += b'\0'
            o = len(blob); blob += a.tobytes(); return o
        for k, (p, n, u, c, l, e, pa, occ, ngt, idx) in s.res.items():
            p = np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1); n = np.stack([n[:, 0], n[:, 2], -n[:, 1]], 1)
            lo = p.min(0); sc = np.maximum(p.max(0)-lo, 1e-6); ul = u.min(0); us = np.maximum(u.max(0)-ul, 1e-6); N = len(p)
            q = np.zeros((N, 4), np.uint16); q[:, :3] = np.round((p-lo)/sc*65535)
            nn = np.zeros((N, 4), np.int8); nn[:, :3] = np.round(np.clip(n, -1, 1)*127)
            C = np.zeros((N, 4), np.uint8); C[:, :3] = np.round(np.sqrt(c)*255); C[:, 3] = np.round(occ*255)      # 색은 제곱근으로 눌러 담는다
            D = np.zeros((N, 4), np.uint8); D[:, 0] = l; D[:, 1] = np.round(np.clip(e, 0, 1)*255); D[:, 2] = np.clip(pa, 0, 255)
            G = np.zeros((N, 4), np.uint8); G[:, :3] = np.round(np.sqrt(np.clip(ngt/4, 0, 1))*255)                  # 야간 조명 0..4 를 제곱근으로
            w = 2 if N < 65536 else 4
            H['parts'].append({'name': k, 'v': N, 'i': len(idx), 'lo': [round(float(x), 5) for x in lo], 'sc': [round(float(x), 5) for x in sc], 'ul': [round(float(x), 5) for x in ul], 'us': [round(float(x), 5) for x in us], 'w': w,
                'o': [put(q), put(nn), put(np.round((u-ul)/us*65535).astype(np.uint16)), put(C), put(D), put(G), put(idx.astype(np.uint16 if w == 2 else np.uint32))]})
        h = json.dumps(H, ensure_ascii=False, separators=(',', ':')).encode(); h += b' '*(-len(h) % 4)
        png(path, b'HGR1'+np.uint32(len(h)).tobytes()+h+blob)
        print(f'[{s.name}] 저장 {os.path.getsize(path)/1024:.0f} KB'); return s
    # ---- 미리보기
    def preview(s, path, views, size=(960, 640), night=False, sun=(35, 215), lens=50, samples=24, parts=None):
        """views: [(카메라 위치, 바라보는 점), ...] 를 한 장에 가로로 이어 붙인다. night=True 는 투광등과 발광만"""
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; mats = {}
        for k, (p, n, u, c, l, e, pa, occ, ngt, idx) in s.res.items():
            if parts and k not in parts: continue
            me = bpy.data.meshes.new(k); T = idx.reshape(-1, 3); me.from_pydata([tuple(x) for x in p], [], [tuple(int(a) for a in t) for t in T]); me.polygons.foreach_set('use_smooth', [True]*len(T)); me.normals_split_custom_set_from_vertices([tuple(x) for x in n])
            base = np.array([LAYERS[ID2NAME[i]][2] for i in range(61) if i in ID2NAME]); order = [i for i in range(61) if i in ID2NAME]; look = np.zeros((61, 3)); look[order] = base
            col = c*look[l]
            a = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([col*(1 if night else (.35+.65*occ[:, None])), np.ones((len(p), 1))], 1).ravel())
            g = col*(ngt+.012)+col*e[:, None]*4; a = me.color_attributes.new('ngt', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([g if night else col*e[:, None]*.6, np.ones((len(p), 1))], 1).ravel())
            ul = me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv', u[idx].ravel())
            fl = l[T[:, 0]]; use = sorted(set(fl.tolist()))
            for i in use:
                if i not in mats: mats[i] = s._mat(i, night)
                me.materials.append(mats[i])
            lut = {i: j for j, i in enumerate(use)}; me.polygons.foreach_set('material_index', [lut[i] for i in fl.tolist()]); sc.collection.objects.link(bpy.data.objects.new(k, me))
        pts = np.concatenate([r[0] for r in s.res.values()]); g = bpy.data.meshes.new('ground'); e = float(np.abs(pts).max()*6); z = float(pts[:, 2].min())-.002; g.from_pydata([(-e, -e, z), (e, -e, z), (e, e, z), (-e, e, z)], [], [(0, 1, 2, 3)]); gm = bpy.data.materials.new('g'); gm.diffuse_color = (.2, .2, .2, 1); gm.use_nodes = True; b = gm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.17, .17, .17, 1); b.inputs['Roughness'].default_value = .9; g.materials.append(gm); sc.collection.objects.link(bpy.data.objects.new('ground', g))
        w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.006, .01, .022, 1) if night else (.42, .55, .80, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1 if night else .9
        if not night: L = bpy.data.lights.new('sun', 'SUN'); L.energy = 4; L.color = (1, .87, .68); L.angle = .01; o = bpy.data.objects.new('sun', L); o.rotation_euler = (math.radians(90-sun[0]), 0, math.radians(180-sun[1])); sc.collection.objects.link(o)
        sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = samples; sc.render.resolution_x, sc.render.resolution_y = size; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = .4 if not night else .8
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.lens = lens; cam.data.clip_end = 5000; cam.data.clip_start = .02; sc.collection.objects.link(cam); sc.camera = cam; ims = []
        for i, (a, b) in enumerate(views):
            d = Vector(b)-Vector(a); cam.location = a; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); f = f'{path}.{i}.png'; sc.render.filepath = f; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f); q = np.empty(size[0]*size[1]*4, np.float32); im.pixels.foreach_get(q); ims.append(q.reshape(size[1], size[0], 4)); bpy.data.images.remove(im); os.remove(f)
        W = np.concatenate(ims, 1); im = bpy.data.images.new('o', W.shape[1], W.shape[0]); im.pixels.foreach_set(W.ravel()); im.filepath_raw = path; im.file_format = 'PNG'; im.save(); print('미리보기', path); return s
    def _mat(s, i, night):
        name = ID2NAME[i]; _, _, _, rough, metal = LAYERS[name]; m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; L = nt.links.new
        a = N('ShaderNodeAttribute'); a.attribute_name = 'col'; g = N('ShaderNodeAttribute'); g.attribute_name = 'ngt'; col = a.outputs['Color']; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; em = g.outputs['Color']
        def uvw(sx, sy): t = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (sx, sy, 1); L(t.outputs['UV'], mp.inputs['Vector']); return mp.outputs['Vector']
        def brick(sx, sy, mortar, off=.5, dark=.45, w=1, h=1):
            br = N('ShaderNodeTexBrick'); br.offset = off; br.inputs['Scale'].default_value = 1; br.inputs['Mortar Size'].default_value = mortar; br.inputs['Brick Width'].default_value = w; br.inputs['Row Height'].default_value = h; br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (.82, .82, .82, 1); br.inputs['Mortar'].default_value = (dark,)*3+(1,); L(uvw(sx, sy), br.inputs['Vector']); return br.outputs['Color']
        pat = None
        if name == 'giwa': wv = N('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.inputs['Scale'].default_value = 4/6.2832*1.0*1.571; L(uvw(1, 1), wv.inputs['Vector']); r = N('ShaderNodeMapRange'); r.inputs['To Min'].default_value = .45; r.inputs['To Max'].default_value = 1.5; L(wv.outputs['Color'], r.inputs['Value']); pat = r.outputs['Result']
        elif name == 'ashlar': pat = brick(4, 8, .03)
        elif name in ('brick',): pat = brick(5, 18, .08)
        elif name in ('paving', 'sidewalk'): pat = brick(4, 4, .03)
        elif name in ('curtain', 'curtain2'): pat = brick(1, 1, .05 if name == 'curtain' else .12, 0, .25)
        elif name == 'planks': pat = brick(1, 6, .06, .5, .5)
        elif name == 'shutter': pat = brick(.01, 10, .15, 0, .55)
        elif name == 'panel': pat = brick(3, 3, .02, 0, .5)
        elif name == 'rubble': pat = brick(5, 8, .08, .5, .4)
        if pat:
            mx = N('ShaderNodeVectorMath'); mx.operation = 'MULTIPLY'; L(col, mx.inputs[0]); L(pat, mx.inputs[1]); col = mx.outputs[0]
        if night: b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0
        else: L(col, b.inputs['Base Color'])
        L(em, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1; return m

# ---- 부드러운 덩어리(SDF) 조각: 사람, 동상, 해치처럼 이어진 형태에 쓴다
class Sculpt:
    """칸(voxel) 크기 h 로 lo..hi 상자를 채우고, 기본 덩어리를 부드럽게 더하거나 뺀다. mesh() 로 점과 면을 얻는다"""
    def __init__(s, lo, hi, h):
        s.lo = np.array(lo, np.float32); s.h = h; s.n = np.maximum(2, np.ceil((np.array(hi)-lo)/h).astype(int)+1)
        s.d = np.full(s.n, 1e3, np.float32); s.tag = np.zeros(s.n, np.uint8)
    def _box(s, c0, c1, pad):
        a = np.clip(np.floor((np.array(c0)-pad-s.lo)/s.h).astype(int), 0, s.n-1); b = np.clip(np.ceil((np.array(c1)+pad-s.lo)/s.h).astype(int)+1, 1, s.n); b = np.maximum(b, a+1)
        g = np.meshgrid(*[np.arange(a[i], b[i], dtype=np.float32)*s.h+s.lo[i] for i in range(3)], indexing='ij', sparse=True); return tuple(slice(a[i], b[i]) for i in range(3)), g
    def _mix(s, sl, d, k, op, tag):
        D = s.d[sl]
        if op == 'add':
            if k > 0: h = np.clip(.5+.5*(D-d)/k, 0, 1); r = D*(1-h)+d*h-k*h*(1-h)
            else: r = np.minimum(D, d)
            s.tag[sl] = np.where(d < D, tag, s.tag[sl])
        elif op == 'cut':
            if k > 0: h = np.clip(.5-.5*(D+d)/k, 0, 1); r = D*(1-h)-d*h+k*h*(1-h)
            else: r = np.maximum(D, -d)
        else: r = np.maximum(D, d)
        s.d[sl] = r
    def cone(s, a, b, ra, rb=None, k=.02, op='add', tag=0, flat=None):
        """끝 반지름이 다른 둥근 막대. flat=(축 벡터, 비율) 이면 그 방향으로 납작하게"""
        rb = ra if rb is None else rb; a, b = np.array(a, np.float32), np.array(b, np.float32); m = max(ra, rb)*1.0+k*2+s.h*3; sl, (X, Y, Z) = s._box(np.minimum(a, b), np.maximum(a, b), m+max(ra, rb))
        q = b-a; L2 = float(q@q)+1e-12; t = np.clip(((X-a[0])*q[0]+(Y-a[1])*q[1]+(Z-a[2])*q[2])/L2, 0, 1); dx, dy, dz = X-a[0]-q[0]*t, Y-a[1]-q[1]*t, Z-a[2]-q[2]*t
        if flat is not None:
            f = np.array(flat[0], np.float32); f /= np.linalg.norm(f); w = dx*f[0]+dy*f[1]+dz*f[2]; g = 1/flat[1]-1; dx, dy, dz = dx+f[0]*w*g, dy+f[1]*w*g, dz+f[2]*w*g
        s._mix(sl, np.sqrt(dx*dx+dy*dy+dz*dz)-(ra+(rb-ra)*t), k, op, tag); return s
    def ball(s, c, r, k=.02, op='add', tag=0, rot=None):
        """r 은 수 또는 (x,y,z) 반지름. rot: 도 단위 XYZ"""
        r = np.array(r if hasattr(r, '__len__') else (r,)*3, np.float32); R = np.array(Euler([math.radians(a) for a in (rot or (0, 0, 0))]).to_matrix(), np.float32); sl, (X, Y, Z) = s._box(np.array(c)-r.max(), np.array(c)+r.max(), k*2+s.h*3)
        x, y, z = X-c[0], Y-c[1], Z-c[2]; u, v, w = [R[0, i]*x+R[1, i]*y+R[2, i]*z for i in range(3)]; k0 = np.sqrt((u/r[0])**2+(v/r[1])**2+(w/r[2])**2); k1 = np.sqrt((u/r[0]**2)**2+(v/r[1]**2)**2+(w/r[2]**2)**2)+1e-9
        s._mix(sl, np.where(k0 < .2, (k0-1)*r.min(), k0*(k0-1)/k1), k, op, tag); return s
    def cube(s, c, half, round=.01, k=.01, op='add', tag=0, rot=None):
        half = np.array(half, np.float32); R = np.array(Euler([math.radians(a) for a in (rot or (0, 0, 0))]).to_matrix(), np.float32); m = float(np.linalg.norm(half)); sl, (X, Y, Z) = s._box(np.array(c)-m, np.array(c)+m, k*2+s.h*3)
        x, y, z = X-c[0], Y-c[1], Z-c[2]; q = [np.abs(R[0, i]*x+R[1, i]*y+R[2, i]*z)-(half[i]-round) for i in range(3)]
        o = np.sqrt(sum(np.maximum(a, 0)**2 for a in q)); s._mix(sl, o+np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0)-round, k, op, tag); return s
    def cut(s, point, normal, k=0):
        """평면으로 자른다. normal 쪽을 버린다"""
        g = np.meshgrid(*[np.arange(s.n[i], dtype=np.float32)*s.h+s.lo[i] for i in range(3)], indexing='ij', sparse=True); n = np.array(normal, float); n /= np.linalg.norm(n); s._mix((slice(None),)*3, sum((g[i]-point[i])*n[i] for i in range(3)).astype(np.float32), k, 'and', 0); return s
    def warp(s, fn):
        """fn(X,Y,Z) 만큼 표면을 부풀린다(+) 또는 파낸다(-). 옷 주름 등"""
        g = np.meshgrid(*[np.arange(s.n[i], dtype=np.float32)*s.h+s.lo[i] for i in range(3)], indexing='ij', sparse=True); s.d -= np.asarray(fn(*g), np.float32); return s
    def mesh(s, faces=None, relax=2):
        """점(N,3), 면 목록, 점마다의 tag. faces 를 주면 그 수까지 줄인다"""
        import openvdb as vdb
        g = vdb.FloatGrid(background=float(s.h*4)); g.copyFromArray(np.clip(s.d, -s.h*4, s.h*4).astype(np.float32)); V, T, Q = g.convertToPolygons(isovalue=0, adaptivity=0); V = V*s.h+s.lo
        me = bpy.data.meshes.new('t'); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, q[::-1])) for q in Q]+[tuple(map(int, t[::-1])) for t in T]); ob = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(ob)
        if relax: m = ob.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = relax
        if faces: m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, faces/max(1, len(Q)*2+len(T)))
        dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); m2 = bpy.data.meshes.new_from_object(ev); V = np.array([v.co for v in m2.vertices], np.float32).reshape(-1, 3); F = [tuple(p.vertices) for p in m2.polygons]
        # 바깥을 보는지 확인
        if F:
            vol = sum(float(np.dot(V[f[0]], np.cross(V[f[1]], V[f[2]]))) for f in F)
            if vol < 0: F = [f[::-1] for f in F]
        i = np.clip(np.round((V-s.lo)/s.h).astype(int), 0, s.n-1); tag = s.tag[i[:, 0], i[:, 1], i[:, 2]]; bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); bpy.data.meshes.remove(m2); return V, F, tag
