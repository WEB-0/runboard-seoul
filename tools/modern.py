# 런보드 서울 현대 랜드마크. 실행: Blender -b --factory-startup -P modern.py -- lotte [namsan_tower ...]
# 이름 뒤에 :nosave 를 붙이면 미리보기만, :nopre 를 붙이면 굽고 저장만 한다
import sys, os, ast, bisect; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
PRE = os.path.join(__import__('tempfile').gettempdir(), 'runboard-seoul', 'modern', ''); os.makedirs(PRE, exist_ok=True)
V3 = Vector; pi = math.pi; sin = math.sin; cos = math.cos
WARM, NEUT, COOL = (1, .70, .40), (1, .86, .66), (.80, .90, 1)
WHITE, STEEL, DARK = (.80, .81, .82), (.52, .54, .56), (.07, .075, .08)
ASSETS = {}
_mat0 = Kit._mat
def _mat1(s, i, night): m = _mat0(s, i, night); m.use_backface_culling = True; return m
Kit._mat = _mat1
def asset(f): ASSETS[f.__name__] = f; return f

# ---- 도우미
def curve(K):
    """(x,y) 매듭을 지나는 매끈한 단조 곡선"""
    X = [a for a, b in K]; Y = [b for a, b in K]; n = len(X); d = [(Y[i+1]-Y[i])/(X[i+1]-X[i]) for i in range(n-1)]
    m = [d[0]]+[0 if d[i-1]*d[i] <= 0 else 2*d[i-1]*d[i]/(d[i-1]+d[i]) for i in range(1, n-1)]+[d[-1]]
    def f(x):
        if x <= X[0]: return Y[0]
        if x >= X[-1]: return Y[-1]
        i = bisect.bisect_right(X, x)-1; h = X[i+1]-X[i]; t = (x-X[i])/h
        return Y[i]*(1+2*t)*(1-t)**2+m[i]*h*t*(1-t)**2+Y[i+1]*t*t*(3-2*t)+m[i+1]*h*t*t*(t-1)
    return f
def mix(a, b, t): return a+(b-a)*t
def off(P, d):
    """반시계 다각형을 바깥으로 d 만큼"""
    n = len(P); R = []
    for i in range(n):
        a, b, c = [V3((p[0], p[1])) for p in (P[i-1], P[i], P[(i+1) % n])]; e, f = (b-a).normalized(), (c-b).normalized()
        u, v = V3((e.y, -e.x)), V3((f.y, -f.x)); m = (u+v)*(d/max(.2, 1+u.dot(v))); R.append((b.x+m.x, b.y+m.y))
    return R
def rect(w, d, cx=0, cy=0, ch=0, r=0, n=4):
    """가운데가 cx,cy 인 직사각형(반시계, 앞왼쪽부터). ch 모따기, r 둥근 모서리"""
    x, y = w/2, d/2
    if r: return [(cx+sx*(x-r)+r*cos(a0+pi/2*i/n), cy+sy*(y-r)+r*sin(a0+pi/2*i/n)) for sx, sy, a0 in ((-1, -1, pi), (1, -1, -pi/2), (1, 1, 0), (-1, 1, pi/2)) for i in range(n+1)]
    if ch: return [(cx+a, cy+b) for a, b in ((-x, -y+ch), (-x+ch, -y), (x-ch, -y), (x, -y+ch), (x, y-ch), (x-ch, y), (-x+ch, y), (-x, y-ch))]
    return [(cx-x, cy-y), (cx+x, cy-y), (cx+x, cy+y), (cx-x, cy+y)]
def bar(k, a, b, w, h, up=(0, 0, 1), f='tbpm', smooth=0):
    """a 에서 b 로 가는 네모 막대. up 쪽이 t(윗면), b 밑면, p/m 옆면, 0/1 끝막이"""
    a, b, up = V3(a), V3(b), V3(up); t = (b-a).normalized(); s = t.cross(up)
    if s.length < 1e-5: s = t.orthogonal()
    s.normalize(); n = s.cross(t).normalized(); L = (b-a).length; s = s*(w/2); n = n*(h/2)
    F = {'t': ([a-s+n, a+s+n, b+s+n, b-s+n], w), 'b': ([a+s-n, a-s-n, b-s-n, b+s-n], w), 'p': ([a+s+n, a+s-n, b+s-n, b+s+n], h), 'm': ([a-s-n, a-s+n, b-s+n, b-s-n], h)}
    for c in f:
        if c in F: q, d = F[c]; k.face(q, [(0, 0), (d, 0), (d, L), (0, L)], smooth)
        elif c == '0': k.face([a-s-n, a+s-n, a+s+n, a-s+n], smooth=0)
        elif c == '1': k.face([b+s-n, b-s-n, b-s+n, b+s+n], smooth=0)
def skin(k, R, U, V, closed=True, smooth=40, flip=False, pick=None):
    """고리(R[층][점])를 uv 를 직접 주어 잇는다. U: 점마다(닫힌 고리면 하나 더), V: 층마다 또는 (층,점) 함수"""
    n = len(R[0]); m = n if closed else n-1; v = V if callable(V) else (lambda j, i: V[j])
    for j in range(len(R)-1):
        for i in range(m):
            if pick and not pick(j, i): continue
            h = (i+1) % n; q = [R[j][i], R[j][h], R[j+1][h], R[j+1][i]]; t = [(U[i], v(j, i)), (U[i+1], v(j, h)), (U[i+1], v(j+1, h)), (U[i], v(j+1, i))]
            if flip: q.reverse(); t.reverse()
            k.face(q, t, smooth)
def cwall(k, P, z0, z1, mw, fh, closed=True, v0=0, smooth=0, sides=None, z1b=None):
    """커튼월. 변마다 창 수를 정수로 맞춘다"""
    n = len(P); nf = max(1, round((z1-z0)/fh)); u = 0
    for i in range(n if closed else n-1):
        a, b = P[i], P[(i+1) % n]; L = math.hypot(b[0]-a[0], b[1]-a[1]); m = max(1, round(L/mw))
        if sides is None or i in sides: k.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], [(u, v0), (u+m, v0), (u+m, v0+nf), (u, v0+nf)], smooth)
        u += m
def wall(k, P, z0, z1, closed=True, smooth=0, sides=None):
    n = len(P); L = 0
    for i in range(n if closed else n-1):
        a, b = P[i], P[(i+1) % n]; d = math.hypot(b[0]-a[0], b[1]-a[1])
        if sides is None or i in sides: k.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], [(L, z0), (L+d, z0), (L+d, z1), (L, z1)], smooth)
        L += d
def band(k, P, z0, z1, d, top=True, bot=True, closed=True, smooth=0, sides=None):
    """다각형 둘레에 d 만큼 내민 띠"""
    O = off(P, d); n = len(P); L = 0
    for i in range(n if closed else n-1):
        j = (i+1) % n; a, b, p, q = O[i], O[j], P[i], P[j]; e = math.hypot(b[0]-a[0], b[1]-a[1])
        if sides is None or i in sides:
            k.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(L, z0), (L+e, z0), (L+e, z1), (L, z1)], smooth)
            if top: k.face([(*a, z1), (*b, z1), (*q, z1), (*p, z1)], smooth=0)
            if bot: k.face([(*p, z0), (*q, z0), (*b, z0), (*a, z0)], smooth=0)
        L += e
def cap(k, P, z, up=True): _cap(k, P, z, up)
def _cap(k, P, z, up):
    for t in tessellate_polygon([[V3((x, y, 0)) for x, y in P]]):
        a, b, c = [V3((P[i][0], P[i][1], z)) for i in t]; s = (b-a).cross(c-a).z
        if abs(s) < 1e-9: continue
        if (s < 0) == up: b, c = c, b
        k.face([a, b, c], smooth=0)
def vfins(k, P, sp, z0, z1, w, d, closed=True, sides=None, ends=True, top=False, half=False):
    """벽을 따라 세로 핀. 변마다 간격 sp 안팎"""
    n = len(P)
    for i in range(n if closed else n-1):
        if sides is not None and i not in sides: continue
        a, b = V3((*P[i], 0)), V3((*P[(i+1) % n], 0)); e = b-a; L = e.length; m = max(1, round(L/sp)); o = V3((e.y, -e.x, 0)).normalized()
        for j in ([q+.5 for q in range(m)] if half else range(0 if ends else 1, m+1 if ends else m)):
            c = a+e*(j/m)+o*(d/2); bar(k, c+V3((0, 0, z0)), c+V3((0, 0, z1)), w, d, o, 'tpm'+('1' if top else ''))
def circ(r, n, cx=0, cy=0, a0=0, ry=None): return [(cx+r*cos(a0+2*pi*i/n), cy+(ry or r)*sin(a0+2*pi*i/n)) for i in range(n)]
def rail(k, P, z, h=1.1, sp=2.0, closed=True, col=STEEL, sides=None, t=.05):
    """난간: 위아래 가로대와 기둥"""
    k.mat('metal', col); n = len(P)
    for i in range(n if closed else n-1):
        if sides is not None and i not in sides: continue
        a, b = V3((*P[i], z)), V3((*P[(i+1) % n], z)); L = (b-a).length; m = max(1, round(L/sp))
        for q in (h, h*.55): bar(k, a+V3((0, 0, q)), b+V3((0, 0, q)), t, t, f='tpm')
        for j in range(m): c = a+(b-a)*(j/m); bar(k, c, c+V3((0, 0, h)), t, t, (b-a).cross(V3((0, 0, 1))), 'tpm')
def boxes(k, L):
    for (x, y, z), (w, d, h) in L: k.box((w, d, h), (x, y, z), base=True, skip='z-')
def finish(k, name, shots, ao=24, reach=10, flags=(), parts=None):
    """parts: 서로 다른 원점을 쓰는 덩어리 묶음은 따로 굽는다"""
    if os.environ.get('SHOTS'): shots = ast.literal_eval(os.environ['SHOTS'])      # 다른 자리에서 보고 싶을 때. 예: [('c1',False,[((0,-80,2),(0,0,20))],(690,480),24,None)]
    R = {}
    for g in (parts or [None]):
        k.bake(ao=ao, reach=reach if not isinstance(reach, dict) else reach[g[0]], only=g)
        for q, v in k.res.items():
            T = v[9].reshape(-1, 3); a, b, c = [v[0][T[:, i]] for i in range(3)]; ok = np.linalg.norm(np.cross(b-a, c-a), axis=1) > 1e-7; g_ = np.isin(v[4], (40, 41, 42)); v[7][g_] = .4+.6*v[7][g_]; v[8][g_] *= .6; R[q] = v[:9]+(T[ok].ravel(),)
    k.res = R; tot = sum(len(v[9])//3 for v in R.values()); P = np.concatenate([v[0] for v in R.values()]); print(f'== {name} 삼각형 {tot} 크기', np.round(P.max(0)-P.min(0), 1), '범위', np.round(P.min(0), 1), np.round(P.max(0), 1))
    if 'nosave' not in flags: k.save()
    if 'nopre' not in flags:
        for tag, night, views, size, lens, ps in shots: k.preview(f'{PRE}{name}_{tag}.png', views, size=size, night=night, lens=lens, parts=ps)

# ---- 1. 롯데월드타워
@asset
def lotte(flags):
    k = Kit('lotte'); FH = 4.1
    W = curve([(0, 35.2), (60, 36.2), (120, 36.1), (200, 34.7), (280, 31.9), (350, 28.5), (420, 24.2), (470, 20.4), (515, 15.6), (541, 11.6), (556, 8.5)])
    G = curve([(0, 1.7), (400, 1.7), (440, 2.1), (480, 3.0), (515, 4.2), (541, 5.5), (556, 6.1)])
    RR = curve([(0, .34), (300, .42), (440, .52), (515, .62), (556, .7)])
    NF, NC, NS = 7, 6, 16; N = NF*2+NC*2+NS
    U = [0]
    for i in range(N): U.append(U[-1]+2)
    memo = {}
    def ring(z):
        if z in memo: return memo[z]
        w, g = W(z), G(z); r = min(RR(z)*w, w-g-.02); P = []
        for i in range(N+1):
            if i < NF: P.append((g+(w-r-g)*i/NF, -w, 0, -1))
            elif i < NF+NC: a = -pi/2+pi/2*(i-NF)/NC; P.append((w-r+r*cos(a), -(w-r)+r*sin(a), cos(a), sin(a)))
            elif i < NF+NC+NS: P.append((w, -(w-r)+2*(w-r)*(i-NF-NC)/NS, 1, 0))
            elif i < N-NF: a = pi/2*(i-NF-NC-NS)/NC; P.append((w-r+r*cos(a), w-r+r*sin(a), cos(a), sin(a)))
            else: P.append((w-r-(w-r-g)*(i-N+NF)/NF, w, 0, 1))
        memo[z] = P; return P
    yn = [p[1]/W(515) for p in ring(515)]; ZT = [555-25*abs(y)**2.6 for y in yn]
    zx = lambda x: 3.4+12.5*cos(pi/2*min(1, x/26))**1.6                # 치맛자락처럼 걷어 올린 아랫단
    def zb(i): x, y = ring(0)[i][:2]; return zx(x) if abs(y) > W(0)-6 else 3.4
    SH = [26, 48, 71, 94, 117, 139, 160, 168, 191, 214, 237, 259, 280, 296, 304, 326, 348, 370, 391, 411, 430, 438]
    LA = [438+i*(515-438)/6 for i in range(1, 7)]; CR = [.28, .55, .80, 1]
    def lev(kind, a, i):
        z = zb(i) if kind == 'b' else (a if kind == 'z' else 515+a*(ZT[i]-515)); p = ring(z if kind != 'c' else round(z, 2))[i]; return V3((p[0], p[1], z)), V3((p[2], p[3], 0))
    L = [('b', 0)]+[('z', z) for z in SH]+[('z', z) for z in LA]+[('c', s) for s in CR]
    P = [[lev(a, b, i) for i in range(N+1)] for a, b in L]; nS = len(SH); top = len(L)-1
    pos = lambda j, i, o=0: P[j][i][0]+P[j][i][1]*o
    def at(j, f, o=0):                                                # 고리 길이의 비율 f 자리
        q = [P[j][i][0] for i in range(N+1)]; S = [0]
        for a, b in zip(q, q[1:]): S.append(S[-1]+(b-a).length)
        t = f*S[-1]; i = min(N-1, max(0, bisect.bisect_right(S, t)-1)); u = (t-S[i])/(S[i+1]-S[i]); n = (P[j][i][1]*(1-u)+P[j][i+1][1]*u).normalized(); return q[i]*(1-u)+q[i+1]*u+n*o, n
    dep = 3.4; DK = 505
    for sx in (1, -1):
        with k.at(scale=(sx, 1, 1)):
            k.part('main')
            R = [[P[j][i][0] for i in range(N+1)] for j in range(len(L))]; vz = lambda j, i: P[j][i][0].z/FH
            for j in range(len(L)-1):
                mech = L[j][1] in (160, 296, 430) and L[j][0] == 'z'
                if mech: k.mat('curtain2', (.72, .76, .78), param=0)
                elif j < nS: k.mat('curtain', (1, .985, .96), param=96)
                else: k.mat('curtain', (.92, .95, 1), param=70 if j < nS+6 else 0)
                skin(k, R[j:j+2], U, lambda a, i: vz(j+a, i), closed=False, smooth=35, pick=(lambda a, i: NF <= i < N-NF) if j == 0 else None)
            hem = []                                                  # 아랫단 선: 앞뒤는 네 배로 촘촘하게
            for i in range(N):
                fl = i < NF or i >= N-NF; m = 3 if fl else 1; a, b, c, e = pos(0, i), pos(0, i+1), pos(1, i), pos(1, i+1); lo = []
                for q in range(m+1): p = a.lerp(b, q/m); p.z = zx(p.x) if fl else p.z; lo.append(p)
                if fl:
                    k.mat('curtain', (1, .985, .96), param=96)
                    for q in range(m): u = [U[i]+(U[i+1]-U[i])*(q+t)/m for t in (0, 1)]; h = [c.lerp(e, (q+t)/m) for t in (0, 1)]; k.face([lo[q], lo[q+1], h[1], h[0]], [(u[0], lo[q].z/FH), (u[1], lo[q+1].z/FH), (u[1], h[1].z/FH), (u[0], h[0].z/FH)], 35)
                hem += [(lo[q], (P[0][i][1]*(1-q/m)+P[0][i+1][1]*q/m).normalized()) for q in range(m)]
            hem.append((pos(0, N), P[0][N][1]))
            # 흰 세로 핀 (몸통 전체)
            k.mat('plain', (.83, .845, .86))
            mid = lambda j, i, o: ((P[j][i][0]+P[j][i+1][0])/2+(P[j][i][1]+P[j][i+1][1]).normalized()*o, (P[j][i][1]+P[j][i+1][1]).normalized())
            FJ = [0, 1]+list(range(3, nS, 2))+[nS]
            for i in range(N):
                for ja, jb in zip(FJ, FJ[1:]): (a, m), (b, _) = mid(ja, i, .14), mid(jb, i, .14); bar(k, a, b, .30, .78, m, 'tpm')
                if i % 2 == 0:
                    for j in range(nS, top): (a, m), (b, _) = mid(j, i, .12), mid(j+1, i, .12); bar(k, a, b, .22, .5, m, 'tpm')
            # 아랫단 테두리와 처마 밑
            k.mat('plain', (.85, .86, .87))
            for (a, n0), (b, n1) in zip(hem, hem[1:]):
                bar(k, a+n0*.25, b+n1*.25, .55, .7, n0+n1, 'tpm'); c, e = [V3((q.x if abs(q.y) > W(0)-1 else q.x*.89, q.y*.89, q.z)) for q in (a, b)]; k.face([a, c, e, b], smooth=0)
            # 솔기 옆벽
            k.mat('panel', (.70, .72, .74))
            for j in range(len(L)-1):
                for i, s in ((0, 1), (N, -1)):
                    a, b = P[j][i][0], P[j+1][i][0]
                    if a.z > DK: continue
                    q = [a, a+V3((0, s*dep, 0)), b+V3((0, s*dep, 0)), b]; q = q if s < 0 else q[::-1]; k.face(q, [(0, a.z), (dep, a.z), (dep, b.z), (0, b.z)], 0)
            # 정수리 안쪽 벽과 윗면: 두 뿔로 갈라진다
            I = [NF, NF+2, NF+4, NF+6]+[NF+NC+a for a in (3, 6, 8, 10, 13)]+[NF+NC+NS+a for a in (0, 2, 4, 6)]; inn = lambda j, i: V3((G(P[j][i][0].z), P[j][i][0].y, P[j][i][0].z))
            k.part('led').mat('plain', (.9, .9, .9), emit=.30)
            for j in range(nS+5, top):
                for a, b in zip(I, I[1:]): k.face([inn(j, b), inn(j, a), inn(j+1, a), inn(j+1, b)], smooth=0)
            k.part('main').mat('panel', (.78, .79, .80))
            for a, b in zip(I, I[1:]): k.face([pos(top, a), pos(top, b), inn(top, b), inn(top, a)], smooth=0)
            # 랜턴 격자: 앞면은 led, 옆면은 흰 강재
            B = 8
            for j in range(nS, top):
                for c in range(B):
                    odd = (j-nS) % 2
                    for f0, f1 in ((c/B, (c+.5)/B), ((c+1)/B, (c+.5)/B)):
                        if odd: f0, f1 = f1, f0
                        (a, n0), (b, n1) = at(j, f0, .35), at(j+1, f1, .35); w = .72 if j < nS+6 else .62
                        k.part('main').mat('plain', (.86, .87, .88)); bar(k, a, b, w, .9, n0+n1, 'pm'); k.part('led').mat('plain', (1, 1, 1), emit=1); bar(k, a, b, w, .9, n0+n1, 't')
            # 랜턴 층 띠
            k.part('led').mat('plain', (1, 1, 1), emit=.55)
            for j in range(nS, nS+7):
                for t in ((0, .5) if j < nS+6 else (0,)):
                    for i in range(N):
                        a, b = [pos(j, q, .32)*(1-t)+pos(j+1, q, .32)*t for q in (i, i+1)]; h = V3((0, 0, .42)); k.face([a, b, b+h, a+h], smooth=35)
            # 솔기 줄조명과 정수리 테두리
            k.mat('plain', (1, 1, 1), emit=1)
            for i in (0, N):
                for j in range(0, top): o = V3((.30, 0, 0)); bar(k, pos(j, i, .1)+o, pos(j+1, i, .1)+o, .7, .5, P[j][i][1], 'tpm')
            for i in range(N): bar(k, pos(top, i, .05), pos(top, i+1, .05), .6, .7, (0, 0, 1), 'tpm')
    # 솔기 안벽과 층마다의 가로 빛줄
    for s in (-1, 1):
        k.part('main').mat('curtain', (.55, .6, .66), param=150); Z = [z for z in [12]+SH+LA if z < DK]+[DK]
        for a, b in zip(Z, Z[1:]):
            q = [(-G(a), s*(W(a)-dep), a), (G(a), s*(W(a)-dep), a), (G(b), s*(W(b)-dep), b), (-G(b), s*(W(b)-dep), b)]; t = [(0, a/FH), (3, a/FH), (3, b/FH), (0, b/FH)]
            k.face(q if s < 0 else q[::-1], t if s < 0 else t[::-1], 0)
        k.part('led').mat('plain', (1, 1, 1), emit=.8)
        for i in range(5, 123):
            z = i*FH; g = G(z); y = s*(W(z)-dep+.35); q = [(-g, y, z-.28), (g, y, z-.28), (g, y, z+.28), (-g, y, z+.28)]; k.face(q if s < 0 else q[::-1], smooth=0)
    k.part('main').mat('panel', (.5, .5, .5)); g, w = G(DK), W(DK)-dep; k.face([(-g, -w, DK), (g, -w, DK), (g, w, DK), (-g, w, DK)])
    # 로비: 걷어 올린 치마 안쪽의 높은 유리
    LB = [(x, y) for x, y in rect(63.5, 63.5, r=11, n=5)]; k.mat('curtain', (1, .93, .82), param=250); cwall(k, LB, 0, 18, 2.1, 4.5); k.mat('plain', (.8, .8, .78)); band(k, LB, 0, .5, .25, bot=False); band(k, LB, 8.8, 9.2, .3); k.mat('plain', (1, .86, .64), emit=.8); wall(k, off(LB, .32), 8.9, 9.08); k.mat('plain', (1, .9, .74), emit=.55); [k.box((3.1, .12, 3.2), (x, -31.9, .5), base=True, skip='y+ z-') for x in (-9.5, -5.7, -1.9, 1.9, 5.7, 9.5)]; k.mat('metal', (.34, .35, .36)); [k.box((.22, .5, 3.6), (x, -32.0, .3), base=True, skip='y+ z-') for x in (-11.4, -7.6, -3.8, 0, 3.8, 7.6, 11.4)]; k.box((23.2, 1.1, .35), (0, -32.2, 4.05), skip='y+')
    k.mat('plain', WHITE); vfins(k, LB, 6.3, 0, 17.5, .35, .6)
    # 유리 캐노피
    yc = -W(0); nx = 12
    def can(a, b): x = (a-.5)*2; return (x*23, yc+3.0-(16.5-5.5*x*x)*b, 7.2+2.1*b**1.5-1.0*x*x)
    k.mat('glass', (1, 1, 1)); k.surf(can, nx, 4, smooth=60, flip=True); k.mat('plain', (.70, .75, .78)); k.surf(lambda a, b: V3(can(a, b))-V3((0, 0, .18)), nx, 4, smooth=60)
    k.mat('plain', WHITE)
    for i in range(nx):                                                # 갈비는 유리 꼭짓점 사이에
        for j in range(4): bar(k, V3(can((i+.5)/nx, j/4))-V3((0, 0, .34)), V3(can((i+.5)/nx, (j+1)/4))-V3((0, 0, .34)), .16, .42, f='bpm')
    for i in range(nx): bar(k, can(i/nx, 1), can((i+1)/nx, 1), .3, .55, f='tbpm')
    k.mat('plain', (1, .86, .62), emit=1)
    for i in range(nx): a, b = [V3(can((i+t)/nx, .55))-V3((0, 0, .2)) for t in (.12, .38)]; bar(k, a, b, .5, .06, f='b')
    k.mat('metal', (.7, .71, .72))
    for x in (-15.5, -5.5, 5.5, 15.5):
        a = x/46+.5; t = V3(can(a, .72)); f = V3((x, t.y, 0)); k.cyl(.26, t.z-.3, f, n=8, caps=False)
        for d in (-3, 3): bar(k, f+V3((0, 0, t.z*.55)), V3(can(a+d/46, .72))-V3((0, 0, .3)), .16, .16, (0, 1, 0))
    _mall(k)
    for x in (-15.5, -5.5, 5.5, 15.5): k.flood((x, yc-6.5+.02*x*x, 1.2), WARM, 34, to=(x, yc-6, 9), cone=165)
    for x, y in ((-44, -44), (44, -44), (-44, 44)): k.flood((x, y, 1), COOL, 900, to=(x*.72, y*.72, 60), cone=70)
    v = [((-70, -1500, 2), (0, 0, 268)), ((60, -420, 1.7), (0, 0, 215)), ((-8, -118, 1.7), (3, 0, 62))]
    finish(k, 'lotte', [('far', False, [((-150, -900, 2), (0, 0, 275)), ((900, -30, 2), (0, 0, 275)), ((620, -650, 2), (0, 0, 275))], (460, 860), 40, None), ('night', True, [((-150, -900, 2), (0, 0, 275)), ((900, -30, 2), (0, 0, 275)), ((620, -650, 2), (0, 0, 275))], (460, 860), 40, None),
        ('foot', False, [((-26, -128, 1.7), (22, 0, 32)), ((6, -92, 1.7), (0, -20, 90))], (690, 760), 20, None), ('crown', False, [((-95, -420, 420), (0, 0, 498)), ((-380, -190, 400), (0, 0, 498)), ((-95, -420, 200), (0, 0, 500))], (460, 640), 85, None)], reach=9, flags=flags)
def _mall(k):
    """탑 옆 쇼핑몰: 1층 유리 가게, 아이보리 석재 기둥, 위로 물러난 유리층"""
    P = rect(104, 92, 101, 10, r=9, n=4); k.part('main')
    k.mat('curtain', (1, .92, .80), param=255); cwall(k, off(P, -1.6), 0, 6.6, 3.0, 6.6)
    k.mat('plain', (.78, .77, .74)); band(k, off(P, -1.6), 6.6, 7.9, 2.6)
    k.mat('plain', (1, .84, .58), emit=.9); wall(k, off(P, 1.16), 6.75, 6.95)
    k.mat('curtain', (.95, .95, .95), param=130); cwall(k, off(P, -.9), 7.9, 34, 1.7, 5.2)
    k.mat('stucco', (.80, .76, .68), dense=6); n = len(P)
    for i in range(n):
        a, b = V3((*P[i], 0)), V3((*P[(i+1) % n], 0)); e = b-a; L = e.length; o = V3((e.y, -e.x, 0)).normalized()
        if L < 5:                                                      # 둥근 모서리는 유리에 가로띠
            for z, h in ((7.9, 1.6), (14.0, 1.0), (19.4, 1.0), (24.8, 1.0), (30.2, 3.8)): k.face([a+V3((0, 0, z)), b+V3((0, 0, z)), b+V3((0, 0, z+h)), a+V3((0, 0, z+h))], smooth=30); k.face([a+V3((0, 0, z+h)), b+V3((0, 0, z+h)), (b-o)+V3((0, 0, z+h)), (a-o)+V3((0, 0, z+h))], smooth=0); k.face([b+V3((0, 0, z)), a+V3((0, 0, z)), (a-o)+V3((0, 0, z)), (b-o)+V3((0, 0, z))], smooth=0)
            continue
        m = round(L/8.6)
        for j in range(m):
            if i == 4 and j in (4, 5, 6): continue                     # 정면 한가운데는 유리 아트리움
            c = a+e*((j+.5)/m); w = L/m*.46; bar(k, c+V3((0, 0, 7.9)), c+V3((0, 0, 34)), w, 1.9, o, 'tpm')
            if j % 3 == 1: bar(k, c+V3((0, 0, 20)), c+V3((0, 0, 20.9)), L/m*1.6, 2.1, o, 'tpm01')
    k.mat('plain', (.80, .78, .73), dense=0); band(k, off(P, -.9), 34, 36.2, 1.7); k.mat('plain', (1, .84, .6), emit=.8); wall(k, off(P, .96), 35.0, 35.22)
    k.mat('paving'); cap(k, off(P, -.9), 36.2)
    Q = rect(80, 66, 104, 16, r=12, n=4); k.mat('curtain', (.9, .95, 1), param=120); cwall(k, Q, 36.2, 47.2, 1.7, 5.5); k.mat('plain', (.8, .79, .76)); band(k, Q, 47.2, 48.6, 1.4); k.mat('concrete', (.45, .45, .45)); cap(k, Q, 48.6)
    k.mat('panel', (.6, .61, .62)); boxes(k, [((90, 20, 48.6), (22, 16, 5)), ((118, 26, 48.6), (14, 20, 4))])
    # 정면 아트리움: 앞으로 볼록한 유리와 가로 핀
    f = lambda a, z: (87+a*26, -36.4-4.5*sin(pi*a), z); k.mat('curtain', (.95, 1, 1), param=200)
    k.surf(lambda a, b: f(a, 7.9+28.3*b), 10, 1, uv=lambda a, b: (a*16, b*6), smooth=40); k.mat('plain', WHITE)
    for z in (7.9, 14, 20, 26, 32, 36.2):
        for i in range(10): bar(k, V3(f(i/10, z))+V3((0, -.2, 0)), V3(f((i+1)/10, z))+V3((0, -.2, 0)), .7, .35, f='tbpm')
    _capstrip = [f(i/10, 36.2) for i in range(11)]; k.mat('plain', (.6, .6, .6)); k.face([V3(p) for p in _capstrip]+[V3((113, -35, 36.2)), V3((87, -35, 36.2))], smooth=0)
    # 탑과 잇는 유리 다리
    k.mat('curtain', (.95, 1, 1), param=210); B = rect(16, 26, 43.5, 6); cwall(k, B, 8, 26, 2, 4.5, sides=(0, 2)); k.mat('plain', WHITE); band(k, B, 26, 27, .4, sides=(0, 2)); cap(k, B, 27); cap(k, B, 8, False)
    for x in (58, 75, 124, 141): k.flood((x, -41, .4), WARM, 55, to=(x, -35, 20), cone=95)

# ---- 2. N서울타워
@asset
def namsan_tower(flags):
    k = Kit('namsan_tower'); C = (.74, .73, .70); LITE = (.82, .82, .80); n = 48
    Rb = curve([(0, 6.6), (8, 6.1), (20, 5.75), (60, 5.35), (98, 5.1), (136, 5.1)])
    # 몸통: 세로 골 12줄. 골 바닥과 면은 led(낮에는 흰 콘크리트로 보인다), 갈비대는 콘크리트
    Z = [9]+[9+i*(97-9)/30 for i in range(1, 31)]; ng = 12; e = lambda z: max(.16, .95*math.exp(-(z-9)/26)+.62*math.exp(-(97-z)/20)+.10)
    for g in range(ng):
        for j in range(len(Z)-1):
            z0, z1 = Z[j], Z[j+1]; r0, r1 = Rb(z0), Rb(z1); a = 2*pi*(g+.5)/ng; w = 2*pi/ng
            k.part('led').mat('concrete', (1, 1, 1), emit=min(1, e((z0+z1)/2))*.38)
            for q in range(4):
                b0, b1 = a-w*.40+w*.8*q/4, a-w*.40+w*.8*(q+1)/4; k.face([(r0*cos(b0), r0*sin(b0), z0), (r0*cos(b1), r0*sin(b1), z0), (r1*cos(b1), r1*sin(b1), z1), (r1*cos(b0), r1*sin(b0), z1)], [(b0*6, z0), (b1*6, z0), (b1*6, z1), (b0*6, z1)], 40)
        for j in range(0, len(Z)-1, 2):
            z0, z1 = Z[j], Z[min(j+2, len(Z)-1)]; a = 2*pi*g/ng; d = V3((cos(a), sin(a), 0)); k.mat('concrete', (.93, .92, .90), emit=min(1, e((z0+z1)/2))*.17); bar(k, d*(Rb(z0)+.05)+V3((0, 0, z0)), d*(Rb(z1)+.05)+V3((0, 0, z1)), 1.2, .9, d, 'tpm')
    k.part('main').mat('plain', DARK)                                 # 계단실 작은 창
    for g in (3, 9):
        a = 2*pi*(g+.5)/ng
        for z in range(16, 96, 5): d = V3((cos(a), sin(a), 0)); k.box((.12, .7, 1.5), d*(Rb(z)+.03)+V3((0, 0, z)), (0, 0, math.degrees(a)), skip='x- y- y+ z- z+')
    k.mat('concrete', C)
    for z in (30, 52, 74): k.lathe([(Rb(z)+.50, z), (Rb(z)+.62, z+.1), (Rb(z)+.62, z+.7), (Rb(z)+.50, z+.8)], 36)
    # 전망대: 지름이 다른 원반. (반지름, 높이) 띠마다 재질
    W_ = lambda: k.part('main').mat('panel', (.86, .86, .85)); LD = lambda e: k.part('led').mat('plain', (1, 1, 1), emit=e)
    def rev(prof, sm=30, m=n): k.lathe(prof, m, smooth=sm)
    def win(r0, r1, z0, z1, mod, p, col=(.62, .70, .76)):              # 창띠
        k.part('main').mat('curtain', col, param=p); m = n; u = lambda i: i*mod/m
        for i in range(m):
            a, b = 2*pi*i/m, 2*pi*(i+1)/m; k.face([(r0*cos(a), r0*sin(a), z0), (r0*cos(b), r0*sin(b), z0), (r1*cos(b), r1*sin(b), z1), (r1*cos(a), r1*sin(a), z1)], [(u(i), 0), (u(i+1), 0), (u(i+1), 1), (u(i), 1)], 30)
    def rib(r0, z0, r1, z1, m, w=.22, h=.35, a0=0):                    # 방사형 갈비
        for i in range(m): a = a0+2*pi*i/m; d = V3((cos(a), sin(a), 0)); bar(k, d*r0+V3((0, 0, z0)), d*r1+V3((0, 0, z1)), w, h, V3((0, 0, 1)) if abs(z1-z0) < abs(r1-r0) else d, 'tbpm')
    W_()
    for z in (89.5, 92.3, 95.1): rev([(5.2, z), (6.9, z+.1), (6.9, z+.55), (5.2, z+.6)], 20, 36); rail(k, circ(6.8, 18), z+.55, 1.0, 3, t=.07); W_()
    LD(.75); rev([(5.2, 97), (6.6, 98.4), (10.0, 100.3)], 50)          # 아래 원반 밑면(빛받이)
    W_(); rib(5.4, 97.0, 10.1, 100.2, 24, .25, .5); rev([(10.0, 100.3), (10.75, 100.35), (10.9, 100.6), (10.95, 101.7), (10.8, 101.75)]); win(10.8, 11.25, 101.75, 104.7, 48, 235); W_(); rev([(11.25, 104.7), (11.45, 104.75), (11.45, 105.9), (11.2, 106.1), (8.9, 106.3)])
    LD(1); rev([(11.58, 105.2), (11.58, 105.5)])
    W_(); rev([(8.9, 106.3), (8.9, 108.8)]); k.mat('plain', DARK); [k.box((.1, .9, 1.3), (8.93*cos(a), 8.93*sin(a), 107.5), (0, 0, math.degrees(a)), skip='x- y- y+ z- z+') for a in [2*pi*(i+.5)/24 for i in range(24)]]
    LD(.8); rev([(8.9, 108.8), (10.4, 109.6), (13.0, 111.2)], 50)      # 큰 원반 밑면
    W_(); rib(9.0, 108.7, 13.0, 111.05, 32, .25, .5); rev([(13.0, 111.2), (13.75, 111.25), (13.95, 111.5), (14.0, 112.7), (13.85, 112.75)]); win(13.85, 14.2, 112.75, 115.7, 60, 245)
    W_(); rev([(14.2, 115.7), (14.4, 115.75), (14.4, 116.75), (13.7, 116.8)]); win(13.7, 13.9, 116.8, 119.7, 60, 245); W_(); rev([(13.9, 119.7), (14.35, 119.75), (14.45, 120.0), (14.45, 121.0), (14.2, 121.25), (13.2, 121.3), (8.4, 121.5)])
    LD(1); rev([(14.53, 116.1), (14.53, 116.45)]); rev([(14.58, 120.35), (14.58, 120.7)])
    k.part('main'); k.mat('plain', WHITE); rib(14.05, 112.6, 14.4, 119.9, 20, .22, .3); rail(k, circ(13.9, 32), 121.3, 1.2, 3, t=.07)
    W_(); rev([(8.4, 121.5), (8.4, 122.6)]); win(8.4, 8.6, 122.6, 125.4, 36, 220); W_(); rev([(8.6, 125.4), (9.7, 125.6), (9.8, 126.3), (9.5, 126.5), (6.3, 126.6)]); LD(1); rev([(9.93, 125.85), (9.93, 126.1)]); rail(k.part('main'), circ(9.5, 24), 126.5, 1.1, 3, t=.07)
    # 안테나 층: 열린 고리와 접시
    k.mat('concrete', C); rev([(5.6, 126.6), (5.6, 135.2), (6.2, 135.3), (6.2, 135.9), (0, 136)], 30, 32)
    for z, r in ((129.6, 8.6), (132.6, 8.2)): W_(); rev([(5.6, z), (r, z), (r, z+.35), (5.6, z+.36)], 20, 32); rail(k, circ(r-.1, 20), z+.35, 1.1, 3, t=.07)
    k.mat('metal', STEEL)
    for i in range(12): a = 2*pi*i/12; d = V3((cos(a), sin(a), 0)); bar(k, d*8.1+V3((0, 0, 126.6)), d*8.1+V3((0, 0, 133.9)), .2, .2, d, 'tbpm')
    for a, z, r in ((20, 128, 1.1), (75, 131.2, .9), (130, 128.1, 1.0), (200, 131.1, 1.1), (255, 128.2, 1.2), (300, 131.3, .8), (335, 134.3, .9), (160, 134.3, .8)):
        with k.at((8.6*cos(math.radians(a)), 8.6*sin(math.radians(a)), z), (0, 90, a)): k.mat('plain', (.85, .85, .84)); k.lathe([(0, 0), (r*.6, .12), (r, .45), (r*.96, .5), (0, .16)], 14, smooth=50)
    k.mat('plain', (.86, .86, .85))
    for i in range(14): a = 2*pi*(i+.5)/14; k.box((.25, .45, 2.0), (8.9*cos(a), 8.9*sin(a), 122.7+(i % 2)*7.6), (0, 0, math.degrees(a)), skip='x-')
    # 철탑: 붉은 띠와 흰 띠의 사각 트러스, 위로 갈수록 가늘게
    RED, WHT = srgb('#c4341f'), (.86, .86, .84); wd = curve([(136, 3.3), (165, 2.35), (190, 1.55), (206, 1.15)])
    zz = [136, 140, 144, 148, 152, 156, 160, 164, 168, 172, 176, 180, 184, 188, 192, 196, 199.5, 203, 206]; colr = lambda z: RED if int((z-136)//10) % 2 == 0 else WHT
    for a, b in zip(zz, zz[1:]):
        k.mat('plain', colr((a+b)/2)); w0, w1 = wd(a), wd(b); th = .42 if a < 165 else .32
        c0 = [V3((sx*w0, sy*w0, a)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; c1 = [V3((sx*w1, sy*w1, b)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for i in range(4):
            j = (i+1) % 4; o = V3((c0[i].x, c0[i].y, 0)); bar(k, c0[i], c1[i], th, th, o); bar(k, c0[i], c0[j], .2, .24, f='tbpm'); m = (c1[i]+c1[j])/2; q = (c0[i]+c0[j]); q.z = 0
            bar(k, c0[i], m, .2, .2, q); bar(k, c0[j], m, .2, .2, q)
    k.mat('metal', STEEL)
    for z in (152, 168, 184): w = wd(z)+.9; k.box((w*2, w*2, .18), (0, 0, z)); rail(k, rect(w*2, w*2), z+.1, 1.0, 3, t=.07)
    k.mat('plain', (.85, .85, .83))                                   # 방송 안테나 판
    for z in range(141, 204, 4):
        w = wd(z)+.45
        for i in range(4): k.box((1.5 if z < 176 else .9, .22, 2.6), (w*(i == 1)-w*(i == 3), -w*(i == 0)+w*(i == 2), z+1.8), (0, 0, 90*i), skip='y+')
    zt, seg = 206, [(5, .95), (5, .95), (4.5, .62), (4.5, .62), (4, .34), (4, .34), (3.7, .14)]
    for i, (h, r) in enumerate(seg): k.mat('plain', WHT if i % 2 else RED); k.lathe([(r, zt), (r, zt+h), (0, zt+h+.02)] if i == len(seg)-1 or seg[i+1][1] < r else [(r, zt), (r, zt+h)], 10, smooth=50); zt += h
    k.mat('plain', (1, .10, .05), emit=1)                             # 항공 장애등
    for z, w in ((168, wd(168)), (206, 1.0), (236.6, 0)):
        for sx, sy in (((-1, -1), (1, 1)) if w else ((0, 0),)): k.box((.45, .45, .5), (sx*w, sy*w, z), base=True, skip='z-')
    for a in range(4): k.flood((7*cos(a*pi/2+.4), 7*sin(a*pi/2+.4), 137), NEUT, 420, to=(0, 0, 186), cone=70)
    _namsan_plaza(k)
    v = [((-60, -330, 2), (0, 0, 112)), ((250, -240, 60), (0, 0, 118)), ((-22, -62, 1.7), (2, 0, 62))]
    finish(k, 'namsan_tower', [('day', False, v, (460, 860), 42, None), ('night', True, v, (460, 860), 42, None), ('pod', False, [((-40, -95, 70), (0, 0, 116)), ((60, -90, 150), (0, 0, 122))], (690, 640), 60, None), ('base', False, [((-34, -58, 7), (4, 0, 7)), ((8, -46, 1.7), (-2, 0, 10))], (690, 480), 28, None), ('basen', True, [((-34, -58, 7), (4, 0, 7)), ((8, -46, 1.7), (-2, 0, 10))], (690, 480), 28, None)], reach=6, flags=flags)
def _namsan_plaza(k):
    """발치: 둥근 저층 건물, 앞 계단, 자물쇠 난간이 있는 테라스"""
    import random; rnd = random.Random(7); k.part('main'); R1, R2 = 21.0, 14.5; n = 40
    pc = lambda r, a, z: (r*cos(a), r*sin(a), z)
    # 1층(테라스 밑): 화강석 벽과 유리. 앞쪽 가운데는 계단
    st0, st1 = -pi/2-.42, -pi/2+.42
    def arc(r, a0, a1, m): return [(r*cos(a0+(a1-a0)*i/m), r*sin(a0+(a1-a0)*i/m)) for i in range(m+1)]
    P = arc(R1, st1, st0+2*pi, 34); k.mat('ashlar', (1.0, 1.0, 1.0), dense=2.0); wall(k, P, 0, 4.2, closed=False, smooth=30); k.mat('concrete', (.72, .71, .68), dense=0); band(k, P, 4.2, 4.9, .5, closed=False, smooth=30)
    k.mat('curtain', (1, .94, .84), param=240)
    for a0 in (st1+.18, st1+.95, st0-.18-.6, st0-.95-.6, st1+1.75, st0-1.75-.6): A = arc(R1+.06, a0, a0+.6, 4); cwall(k, A, .3, 3.6, 1.55, 3.3, closed=False, smooth=30); k.mat('plain', (.25, .24, .23)); band(k, A, 3.6, 3.85, .15, closed=False); k.mat('curtain', (1, .94, .84), param=240)
    k.mat('planks', (.42, .27, .17))                                  # 나무 데크
    for i in range(n):
        a, b = 2*pi*i/n, 2*pi*(i+1)/n; k.face([pc(R1+.4, a, 4.9), pc(R1+.4, b, 4.9), pc(R2, b, 4.9), pc(R2, a, 4.9)], smooth=0)
    # 2층: 둥근 유리 로비와 두꺼운 흰 처마
    k.mat('curtain', (1, .95, .86), param=250); C2 = circ(R2, n); cwall(k, C2, 4.9, 9.4, 1.14, 4.5, smooth=30); k.mat('plain', WHITE); vfins(k, circ(R2, 20), 50, 4.9, 9.4, .22, .35)
    k.mat('panel', (.84, .84, .82)); k.lathe([(R2-.2, 9.4), (R2+2.6, 9.7), (R2+3.0, 10.0), (R2+3.0, 10.7), (R2+2.4, 10.95), (6.2, 11.3)], n, smooth=30); k.mat('plain', (1, .82, .55), emit=.9); k.lathe([(R2+3.12, 10.2), (R2+3.12, 10.4)], n)
    k.mat('concrete', (.66, .65, .62)); k.lathe([(9.2, 11.1), (8.6, 13.4), (8.3, 13.6), (5.9, 13.7)], 32)
    # 앞 계단
    k.mat('paving', (1.05, 1.03, 1.0)); hw = 8.2; ns = 14; y0 = -R1*cos(.42)-1.2; run = .62
    for i in range(ns):
        z = 4.9*(ns-i)/ns; zl = 4.9*(ns-i-1)/ns; y = y0-(i)*run; k.face([(-hw, y-run, z), (hw, y-run, z), (hw, y, z), (-hw, y, z)], smooth=0); k.face([(-hw, y-run, zl), (hw, y-run, zl), (hw, y-run, z), (-hw, y-run, z)], smooth=0)
    k.face([(-hw, y0, 4.9), (hw, y0, 4.9), (hw, -R2+1, 4.9), (-hw, -R2+1, 4.9)], smooth=0)
    for s in (-1, 1):
        k.mat('concrete', (.70, .69, .66)); ye = y0-ns*run-.3; q = [(s*hw, y0+2.5, 0), (s*hw, ye, 0), (s*hw, ye, .9), (s*hw, y0, 5.9), (s*hw, y0+2.5, 5.9)]
        for d in (0, .7): f = [(p[0]+s*d, p[1], p[2]) for p in q]; k.face(f if (s*(1 if d else -1)) < 0 else f[::-1], smooth=0)
        for a, b in ((2, 3), (3, 4), (1, 2)): f = [q[a], q[b], (q[b][0]+s*.7, *q[b][1:]), (q[a][0]+s*.7, *q[a][1:])]; k.face(f if s < 0 else f[::-1], smooth=0)
        k.mat('metal', STEEL); bar(k, (s*hw*.33, y0, 5.85), (s*hw*.33, ye, .95), .07, .07); [bar(k, (s*hw*.33, y0-run*i, 4.9*(ns-i)/ns), (s*hw*.33, y0-run*i, 4.9*(ns-i)/ns+.95), .06, .06) for i in range(0, ns+1, 3)]
    # 자물쇠 난간: 철망 앞뒤로 다닥다닥 붙은 색색의 자물쇠
    LK = [srgb(c) for c in ('#d8352c', '#e8b21e', '#2f6fb5', '#e07ba0', '#3d9a5a', '#d9d5c8', '#c9a24a', '#8a8f96', '#f0ece0', '#7a4aa0')]
    A = arc(R1+.15, st1+.02, st0+2*pi-.02, 46); rail(k, A, 4.9, 1.35, 3, closed=False)
    for i in range(46):
        a, b = V3((*A[i], 4.9)), V3((*A[i+1], 4.9)); e = b-a; o = V3((e.y, -e.x, 0)).normalized(); k.mat('metal', (.35, .36, .38)); h = V3((0, 0, 1))
        for z in (.12, .35, .58, .82, 1.05): bar(k, a+h*z, b+h*z, .025, .025, f='t')
        front = i < 15 or i > 30
        for q in range(9 if front else 3):
            c = a+e*rnd.random()+h*rnd.uniform(.25, 1.2)+o*rnd.uniform(.03, .10); s = rnd.uniform(.09, .17); t = e.normalized()*s; u = V3((t.x*.25, t.y*.25, s*1.1)) if q % 2 else h*s*1.15; k.mat('plain', rnd.choice(LK)); k.face([c-t-u, c+t-u, c+t+u, c-t+u], smooth=0)
    # 자물쇠 나무 세 그루(원뿔 철망에 자물쇠)
    for x, y in ((-14.5, -13.4), (14.8, -13.0), (17.6, -7.4)):
        k.mat('metal', (.3, .31, .33)); k.cyl(.08, 3.4, (x, y, 4.9), n=6, caps=False)
        k.mat('plain', (.10, .13, .11)); k.lathe([(1.0, 5.4), (.12, 8.6), (0, 8.7)], 8, (x, y, 0), smooth=50)
        for q in range(58):
            t = rnd.random()**1.4; a = rnd.uniform(0, 2*pi); r = 1.06*(1-t)+.14*t; c = V3((x+r*cos(a), y+r*sin(a), 5.45+3.1*t)); h = rnd.uniform(.10, .17); e = V3((-sin(a), cos(a), 0))*h; u = V3((-cos(a)*.25, -sin(a)*.25, 1))*h*1.15; k.mat('plain', rnd.choice(LK)); k.face([c-e-u, c+e-u, c+e+u, c-e+u], smooth=0)
    # 뒤쪽 별관(플라자): 네모난 저층동
    Q = rect(26, 15, -17, 19, ch=2); k.mat('concrete', (.74, .73, .70)); wall(k, Q, 0, 8.6); k.mat('curtain', (1, .95, .86), param=200); cwall(k, off(Q, .08), 1.0, 3.8, 1.6, 2.8, sides=(0, 1, 7, 5)); cwall(k, off(Q, .08), 5.2, 8.0, 1.6, 2.8, sides=(0, 1, 7, 5)); k.mat('panel', (.84, .84, .82)); band(k, Q, 8.6, 9.5, 1.1); k.mat('concrete', (.5, .5, .49)); cap(k, Q, 9.5); k.mat('panel', (.6, .6, .6)); boxes(k, [((-20, 21, 9.5), (6, 5, 2.2)), ((-11, 20, 9.5), (3, 3, 1.6))])
    for a in (-2.5, -.65, .5, 2.2): k.flood((25.5*cos(a), 25.5*sin(a), .3), WARM, 26, to=(16*cos(a), 16*sin(a), 5), cone=120)
    for x in (-5.5, 5.5): k.flood((x, -17.6, 5.3), WARM, 24, to=(x, -17.2, 9.6), cone=170); k.flood((x, -24, 9.5), WARM, 60, to=(x, -27, 2), cone=120)
    for a in (-2.0, -1.1, .3, 1.6, 3.0): k.flood((17.6*cos(a), 17.6*sin(a), 11.6), NEUT, 90, to=(4*cos(a), 4*sin(a), 40), cone=80)

# ---- 3. 여의도
def edge(k, R, i, w, h, js=None):
    """고리들의 i 번째 점을 따라 올라가는 모서리 띠"""
    c = [sum((V3(p) for p in r), V3())/len(r) for r in R]
    for j in (js or range(len(R)-1)): a, b = V3(R[j][i]), V3(R[j+1][i]); o = a-c[j]; o.z = 0; bar(k, a, b, w, h, o, 'tpm')
@asset
def b63(flags):
    k = Kit('b63'); H = 249; GOLD = (1, .56, .15); TRIM = (.74, .49, .17)
    D = lambda z: 11.6+15.5*max(0, 1-z/215)**2.5; X = lambda z: 31.5+2.2*max(0, 1-z/215)**2.2; ch = 1.4
    Z = [0, 6, 13, 21, 30, 40, 52, 66, 82, 100, 122, 148, 178, 208, 232]
    def ring(z): x, d = X(z), D(z); return [(-x, -d+ch, z), (-x+ch, -d, z), (x-ch, -d, z), (x, -d+ch, z), (x, d-ch, z), (x-ch, d, z), (-x+ch, d, z), (-x, d-ch, z)]
    R = [ring(z) for z in Z]; nm = 40
    for j in range(len(Z)-1):
        z0, z1 = Z[j], Z[j+1]; v0, v1 = z0/4, z1/4
        for s in (-1, 1):                                             # 넓은 면: 오목하게 휘어 오르는 금빛 유리
            k.mat('curtain', GOLD, param=70); m = 10
            for i in range(m):
                f = lambda t, z: (s*-1*(-X(z)+ch+(2*X(z)-2*ch)*t), s*D(z), z); a, b = i/m, (i+1)/m; k.face([f(a, z0), f(b, z0), f(b, z1), f(a, z1)], [(a*nm, v0), (b*nm, v0), (b*nm, v1), (a*nm, v1)], 30)
            # 좁은 면: 가운데에 깊은 세로 홈
            for sg in (-1, 1):
                k.mat('curtain', GOLD, param=70); g = 2.6; q = [(s*X(z0), s*sg*g, z0), (s*X(z0), s*sg*(D(z0)-ch), z0), (s*X(z1), s*sg*(D(z1)-ch), z1), (s*X(z1), s*sg*g, z1)]; mm = 6; t = [(0, v0), (mm, v0), (mm, v1), (0, v1)]
                k.face(q if sg > 0 else q[::-1], t if sg > 0 else t[::-1], 0)
                k.mat('panel', (.30, .20, .09)); q = [(s*X(z0), s*sg*g, z0), (s*(X(z0)-2.4), s*sg*g, z0), (s*(X(z1)-2.4), s*sg*g, z1), (s*X(z1), s*sg*g, z1)]; k.face(q[::-1] if sg > 0 else q, smooth=0)
            k.mat('curtain', (.42, .28, .10), param=110); q = [(s*(X(z0)-2.4), -s*2.6, z0), (s*(X(z0)-2.4), s*2.6, z0), (s*(X(z1)-2.4), s*2.6, z1), (s*(X(z1)-2.4), -s*2.6, z1)]; k.face(q, [(0, v0), (3, v0), (3, v1), (0, v1)], 0)
        k.mat('metal', TRIM)
        for i in (0, 2, 4, 6): a, b = i, i+1; k.face([R[j][a], R[j][b], R[j+1][b], R[j+1][a]], smooth=20)
        for s in (-1, 1):                                             # 세로 핀
            if j % 2 == 0:
                z2 = Z[min(j+2, len(Z)-1)]
                for i in range(20): t = (i+.5)/20; bar(k, (mix(-X(z0)+ch, X(z0)-ch, t), s*(D(z0)+.05), z0), (mix(-X(z2)+ch, X(z2)-ch, t), s*(D(z2)+.05), z2), .28, .5, (0, s, 0), 'tpm')
    # 정수리: 전망층 띠, 루버, 난간, 기계실, 피뢰 마스트
    T = [(p[0], p[1]) for p in ring(232)]; k.mat('curtain', (.55, .36, .13), param=225); cwall(k, off(T, -.5), 232, 240, 1.55, 4); k.mat('metal', TRIM); band(k, T, 231.6, 232.6, .2); band(k, T, 235.6, 236.4, .12)
    k.mat('shutter', (.62, .44, .18)); wall(k, T, 240, 247.4); k.mat('metal', TRIM); band(k, T, 239.6, 240.6, .25); band(k, T, 247.2, 249, .3); vfins(k, T, 5.4, 240.6, 247.2, .5, .5, sides=(1, 5)); k.mat('concrete', (.4, .38, .35)); cap(k, T, 247.6)
    k.mat('panel', (.5, .42, .3)); boxes(k, [((-9, 0, 247.6), (20, 12, 5.6)), ((14, 1, 247.6), (13, 10, 4))]); k.mat('plain', (.8, .8, .78)); [k.cyl(.45, 9, (x, 0, 252), n=6, r2=.3, caps=False) or k.cyl(.22, 12, (x, 0, 261), n=6, r2=.1, caps=False) for x in (-13, 12)]
    k.mat('plain', (1, .10, .05), emit=1); boxes(k, [((-13, 0, 273), (.6, .6, .7)), ((12, 0, 273), (.6, .6, .7))])
    k.mat('plain', (1, .78, .42), emit=.9); wall(k, off(T, .48), 247.9, 248.35); wall(k, off(T, .43), 240.0, 240.25)
    # 저층부: 뒤와 옆으로 퍼진 금빛 낮은 건물, 앞 현관
    B = rect(118, 40, 0, 40, ch=5); k.mat('curtain', GOLD, param=190); cwall(k, B, 0, 13.5, 2, 4.5, sides=(0, 1, 2, 3, 4, 5, 6, 7)); k.mat('stucco', (.62, .52, .40)); band(k, B, 13.5, 15.2, .8); band(k, B, 0, .8, .4, bot=False); vfins(k, B, 8, .8, 13.5, .9, .6, sides=(1, 3, 5, 7)); k.mat('concrete', (.45, .43, .40)); cap(k, B, 15.0); k.mat('panel', (.55, .5, .42)); boxes(k, [((-30, 44, 15), (18, 12, 3.4)), ((32, 46, 15), (22, 10, 3))])
    k.mat('metal', TRIM); k.box((26, 11, .8), (0, -D(0)-4.2, 5.4)); k.mat('plain', (1, .84, .6), emit=1); k.box((23, 8.5, .1), (0, -D(0)-4.4, 4.96), skip='z+'); k.mat('plain', (.75, .72, .66)); [k.cyl(.4, 5, (x, -D(0)-8, 0), n=8, caps=False) for x in (-11, -3.7, 3.7, 11)]; k.mat('curtain', (1, .9, .7), param=255); k.box((24, .6, 4.6), (0, -D(0)-.1, 0), base=True, skip='z- y+')
    for s in (-1, 1):
        for x in (-24, -8, 8, 24): k.flood((x, s*-48, .5), WARM, 1500, to=(x, s*-13, 90), cone=110)
        for y in (-8, 8): k.flood((s*39, y, .5), WARM, 1100, to=(s*31, y, 80), cone=80)
    v = [((-180, -560, 2), (0, 0, 118)), ((620, -40, 2), (0, 0, 118)), ((-32, -92, 1.7), (0, 0, 60))]
    finish(k, 'b63', [('day', False, v, (460, 680), 44, None), ('night', True, v, (460, 680), 44, None)], flags=flags)
@asset
def assembly(flags):
    k = Kit('assembly'); GR = (.76, .74, .69); BX, BY, Z0, Z1 = 67, 47, 6.0, 38.5
    # 기단과 앞 계단
    k.mat('ashlar', (1.05, 1.04, 1.0), dense=7); wall(k, rect(BX*2, BY*2), 0, Z0-.7); k.mat('concrete', GR, dense=0); band(k, rect(BX*2, BY*2), Z0-.7, Z0, .5); k.mat('paving'); wall_ = rect(BX*2, BY*2); cap(k, wall_, Z0)
    ns, hw = 14, 25; k.mat('concrete', (.72, .70, .66))
    for i in range(ns):
        z = Z0*(ns-i)/ns; zl = Z0*(ns-i-1)/ns; y = -BY-.5-i*.85; k.face([(-hw, y-.85, z), (hw, y-.85, z), (hw, y, z), (-hw, y, z)]); k.face([(-hw, y-.85, zl), (hw, y-.85, zl), (hw, y-.85, z), (-hw, y-.85, z)])
    for s in (-1, 1): k.box((3.2, 14.5, 6.6), (s*(hw+1.6), -BY-6.6, 0), base=True, skip='z- y+'); k.box((3.8, 5, 2.4), (s*(hw+1.6), -BY-15, 0), base=True, skip='z-')
    # 24개의 팔각 기둥: 앞뒤 8개, 옆 4개씩
    xs = [-58+i*116/7 for i in range(8)]; ys = [-39+i*78/5 for i in range(6)]; COL = [(x, y) for y in (-39, 39) for x in xs]+[(x, y) for x in (-58, 58) for y in ys[1:-1]]; assert len(COL) == 24
    k.part('col').mat('concrete', (.80, .78, .73)); prof = [(2.1, 0), (2.1, .9), (1.72, 1.2), (1.66, 6.5), (1.6, 13), (1.54, 20), (1.48, 28), (1.46, 30), (2.15, 31.6), (2.15, 32.5)]; k.lathe(prof, 8, smooth=0, a0=22.5, a1=382.5)
    k.part('main'); k.copy('col', [Matrix.Translation((x, y, Z0)) for x, y in COL]); k.drop('col')
    # 안쪽 몸체: 돌기둥 사이 높은 창
    Q = rect(103, 64); k.mat('curtain', (.80, .86, .90), param=70); cwall(k, off(Q, -.6), Z0, Z1, 2.1, 5.4); k.mat('concrete', GR, dense=8); vfins(k, off(Q, -.6), 5.8, Z0, Z1, 2.0, 1.3, ends=True); k.mat('concrete', GR, dense=0); band(k, off(Q, -.6), Z0, Z0+1.6, 1.0, bot=False)
    for z in (16.2, 27.0): band(k, off(Q, -.6), z, z+1.3, .5)
    k.mat('plain', (1, .82, .55), emit=.9); k.box((22, .3, 6.5), (0, -31.6, Z0), base=True, skip='z- y+'); k.mat('concrete', (.80, .78, .73)); k.box((26, 4.5, 1.1), (0, -34, Z0+7.4))
    # 처마: 넓고 두꺼운 지붕판
    E = rect(130, 92); k.mat('concrete', (.80, .78, .74), dense=9)
    for a, b, c, d in ((-65, -46, 65, -30), (-65, 30, 65, 46), (-65, -30, -50, 30), (50, -30, 65, 30)): k.face([(a, d, Z1), (c, d, Z1), (c, b, Z1), (a, b, Z1)])
    wall(k, E, Z1, Z1+1.2); k.mat('concrete', (.80, .78, .74), dense=12); band(k, E, Z1+1.2, Z1+6.0, .9); k.mat('concrete', (.70, .68, .64), dense=0); band(k, E, Z1+6.0, Z1+7.2, 1.6); k.mat('concrete', (.52, .51, .49)); cap(k, E, Z1+7.0)
    k.mat('concrete', GR); wall(k, rect(98, 74), Z1+7, Z1+9.6); cap(k, rect(98, 74), Z1+9.6); zb = Z1+9.6
    k.mat('panel', (.6, .6, .58)); boxes(k, [((x, y, Z1+7), (9, 6, 2.6)) for x in (-56, 56) for y in (-24, 24)])
    # 돔: 지름 64 m. 청록 동판에 세로 골
    k.mat('concrete', (.78, .76, .71)); k.lathe([(34.2, zb-.1), (34.2, zb+1.2), (33.4, zb+1.5), (33.4, zb+3.2), (34.0, zb+3.4), (34.0, zb+4.0), (32, zb+4.1)], 48, smooth=20); zd = zb+4.0
    TEAL = srgb('#6f9c90'); A = [i*90/9 for i in range(10)]; prof = [(32*cos(math.radians(a)), zd+20.5*sin(math.radians(a))) for a in A[:-1]]+[(0, zd+20.5)]; k.mat('plain', TEAL); k.lathe(prof, 48, smooth=40)
    k.mat('plain', srgb('#5d877c'))
    for i in range(24):
        a = 2*pi*(i+.25)/24; d = V3((cos(a), sin(a), 0))
        for (r0, z0), (r1, z1) in zip(prof[:7], prof[1:8]): bar(k, d*r0+V3((0, 0, z0)), d*r1+V3((0, 0, z1)), .45, .5, d*r0+V3((0, 0, (z0-zd)*2)), 'tpm')
    k.lathe([(2.6, zd+20.1), (2.6, zd+21.4), (1.2, zd+22), (0, zd+22.1)], 12); k.mat('plain', (.8, .8, .78)); k.cyl(.16, 9, (0, 0, zd+22), n=6, r2=.08, caps=False)
    for x, y in COL: ox = (x > 57)-(x < -57); oy = (y > 38)-(y < -38); k.flood((x+ox*4.5, y+oy*4.5, Z0+.4), WARM, 105, to=(x-ox*2, y-oy*2, Z1-8), cone=100)
    for i in range(12): a = 2*pi*(i+.5)/12; k.flood((58*cos(a), 58*sin(a), zd+9), (.66, 1, .88), 760, to=(0, 0, zd+9), cone=80)
    for x in (-40, 0, 40): k.flood((x, -78, .5), NEUT, 900, to=(x, -46, 42), cone=60)
    for x in (-16, 16): k.flood((x, -70, 9), WARM, 150, to=(x, -52, 1), cone=120)
    for x in (-46, 46): k.flood((x, -62, .5), WARM, 210, to=(x, -47, 3), cone=140)
    v = [((-60, -190, 1.7), (0, 0, 32)), ((-190, -150, 60), (0, 0, 30))]
    finish(k, 'assembly', [('day', False, v, (690, 460), 28, None), ('night', True, v, (690, 460), 28, None)], reach=9, flags=flags)
@asset
def parc1(flags):
    k = Kit('parc1'); RED = srgb('#c2243c')
    def tower(cx, cy, H, w, d):
        k.part('main'); n = 5.4; x, y = w/2, d/2; P = [(cx+a, cy+b) for a, b in ((-x, -y+n), (-x+n, -y+n), (-x+n, -y), (x-n, -y), (x-n, -y+n), (x, -y+n), (x, y-n), (x-n, y-n), (x-n, y), (-x+n, y), (-x+n, y-n), (-x, y-n))]
        top = H-15; M = [H*.36, H*.68]                                  # 기계층
        zs = [9.5]+[q for m in M for q in (m, m+8.4)]+[top]
        for a, b in zip(zs, zs[1:]):
            if (b-a) < 9: k.mat('shutter', (.34, .36, .38))
            else: k.mat('curtain', (.86, .97, 1), param=105, dense=26)
            if (b-a) < 9: wall(k, P, a, b)
            else: cwall(k, P, a, b, 1.5, 4.2)
        k.mat('curtain', (1, .93, .82), param=250, dense=0); cwall(k, off(P, -1.6), 0, 9, 3, 9); k.mat('plain', WHITE); band(k, off(P, -1.6), 8.4, 9.4, 2.0)
        k.mat('plain', (.70, .73, .75)); vfins(k, P, 4.5, 9, top, .22, .45, sides=(2, 5, 8, 11), half=True)
        for z in zs[1:]: band(k, P, z-.4, z+.4, .5, sides=(2, 5, 8, 11))
        # 물러난 꼭대기 유리와 옥상 구조물
        Q = rect(w-2*n-3, d-2*n-3, cx, cy); k.mat('curtain', (.9, .97, 1), param=200); cwall(k, Q, top, H-3.5, 1.5, 4); k.mat('concrete', (.45, .45, .45)); cap(k, P, top); cap(k, Q, H-3.5); k.mat('plain', WHITE); band(k, Q, H-4.2, H-3.2, .8); k.mat('panel', (.55, .56, .58)); boxes(k, [((cx-4, cy+2, H-3.5), (14, 9, 3.4))])
        # 모서리마다 붉은 기둥 한 쌍: 유리 밖으로 드러나 끝까지 오르고, 층마다 붉은 들보로 묶인다
        for sx in (-1, 1):
            for sy in (-1, 1):
                a, b = V3((cx+sx*(x-n+1.3), cy+sy*(y-.9), 0)), V3((cx+sx*(x-.9), cy+sy*(y-n+1.3), 0)); o = V3((sx, sy, 0)).normalized(); up = V3((0, 0, 1))
                for c, w_ in ((a, 1), (b, 1)):
                    k.mat('plain', RED, emit=.22, dense=0); q = [(0, H-1)]
                    for z0, z1 in q: k.cyl(1.15, z1-z0, c+up*z0, n=10, caps=True, smooth=50)
                k.mat('plain', RED, emit=.16)
                for z in np.arange(9, H-6, 12.6): z = float(z); bar(k, a+up*z, b+up*z, .7, 1.0, up, 'tbpm'); c = V3((cx+sx*(x-n), cy+sy*(y-n), z)); bar(k, (a+b)/2+up*z, c, .5, .7, up, 'tbpm')
                for z in np.arange(9, H-20, 25.2): z = float(z); bar(k, a+up*z, b+up*(z+12.6), .32, .32, o); bar(k, b+up*(z+12.6), a+up*(z+25.2), .32, .32, o) if z+25.2 < H-6 else None
        k.mat('plain', RED, emit=.30)                                   # 꼭대기를 두르는 붉은 테
        c = [V3((cx+sx*(x-.9), cy+sy*(y-.9), H-2.2)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for i in range(4): bar(k, c[i], c[(i+1) % 4], 1.1, 1.5, up, 'tbpm'); m = (c[i]+c[(i+1) % 4])/2; bar(k, m, V3((cx, cy, H-4)), .5, .7, up, 'tbpm')
        for x_, y_ in ((-x-5, -y-5), (x+5, -y-5), (-x-5, y+5), (x+5, y+5)): k.flood((cx+x_, cy+y_, .5), (1, .45, .48), 1700, to=(cx+x_*.6, cy+y_*.6, 60), cone=110)
        k.mat('plain', (1, .10, .05), emit=1); boxes(k, [((c[0].x, c[0].y, H-1.4), (.7, .7, .8)), ((c[2].x, c[2].y, H-1.4), (.7, .7, .8))])
    tower(-46, -8, 330, 56, 44); tower(44, 6, 252, 56, 44)
    # 뒤편 쇼핑몰: 흰 상자 위로 붉은 돛대 여덟과 당김줄
    P = rect(150, 62, 4, 66, ch=4); k.mat('curtain', (1, .92, .8), param=255); cwall(k, off(P, -1), 0, 7, 3, 7); k.mat('panel', (.84, .84, .83)); wall(k, P, 7, 33); k.mat('plain', WHITE); band(k, P, 6.4, 7.6, 1.0); band(k, P, 32, 33.6, .8); [band(k, P, z, z+.5, .35) for z in (13.5, 20, 26.5)]; k.mat('glass', (1, 1.2, 1.3)); cap(k, P, 33.2)
    k.mat('plain', (1, .84, .6), emit=.8); wall(k, off(P, .98), 32.6, 32.85)
    for x in (-54, -18, 26, 62):
        for y, s in ((46, 1), (86, -1)):
            k.mat('plain', RED, emit=.25); k.cyl(.8, 21, (x, y, 33), n=8, r2=.5, caps=False); t = V3((x, y, 53.5))
            for dx, dy in ((-13, 9*s), (13, 9*s), (0, 17*s), (0, -9*s)): bar(k, t, (x+dx, y+dy, 33.6), .26, .26)
            bar(k, (x-9, y+6*s, 41), (x+9, y+6*s, 41), .5, .6)
    v = [((-240, -620, 2), (0, 0, 155)), ((330, -520, 60), (0, 20, 150)), ((-118, -86, 1.7), (-40, 0, 70))]
    finish(k, 'parc1', [('day', False, v, (460, 640), 40, None), ('night', True, v, (460, 640), 40, None)], flags=flags)
@asset
def ifc(flags):
    k = Kit('ifc'); GL = (.88, .97, 1)
    def crystal(cx, cy, H, w, d, c0, c1, tilt, rot):
        """모서리 면이 위로 갈수록 넓어지거나 좁아지는 수정 기둥. tilt: 꼭대기 자른 면의 기울기"""
        x, y = w/2, d/2
        def pt(i, z):
            t = z/H; c = [mix(a, b, t) for a, b in zip(c0, c1)]; s = 1-.05*t; q = [(-x, -y+c[0]), (-x+c[0], -y), (x-c[1], -y), (x, -y+c[1]), (x, y-c[2]), (x-c[2], y), (-x+c[3], y), (-x, y-c[3])][i]; return V3((q[0]*s, q[1]*s, z))
        def topz(i): p = pt(i, H*.95); return H-max(0, tilt[0]*(p.x/x+1)/2*1.0 if tilt[0] > 0 else -tilt[0]*(1-p.x/x)/2)-max(0, tilt[1]*(p.y/y+1)/2 if tilt[1] > 0 else -tilt[1]*(1-p.y/y)/2)
        TZ = [topz(i) for i in range(8)]
        with k.at((cx, cy, 0), (0, 0, rot)):
            L = [[pt(i, z) for i in range(8)] for z in (10.3, H*.33, H*.33+6, H*.66, H*.66+6)]+[[pt(i, TZ[i]) for i in range(8)]]
            for j in range(len(L)-1):
                k.mat('curtain2' if j in (1, 3) else 'curtain', (.62, .68, .72) if j in (1, 3) else GL, param=20 if j in (1, 3) else 115, dense=24)
                for i in range(8):
                    h = (i+1) % 8; q = [L[j][i], L[j][h], L[j+1][h], L[j+1][i]]; e = (V3((q[1].x-q[0].x, q[1].y-q[0].y, 0))); m = e.length
                    if m < .05 and (q[2]-q[3]).length < .05: continue
                    e = e.normalized() if m > .05 else V3((q[2].x-q[3].x, q[2].y-q[3].y, 0)).normalized(); o = V3((0, 0, 0)); k.face(q, [((V3((p.x, p.y, 0))-o).dot(e)/1.5, p.z/4.1) for p in q], 0)
            k.mat('metal', (.80, .83, .85), dense=0)
            for i in range(8):
                for j in range(len(L)-1): o = V3((L[j][i].x, L[j][i].y, 0)); bar(k, L[j][i], L[j+1][i], .5, .4, o, 'tpm')
            k.mat('plain', (.92, .96, 1), emit=1)                       # 비스듬한 정수리 테두리의 빛
            for i in range(8): bar(k, L[-1][i], L[-1][(i+1) % 8], .55, .7, (0, 0, 1), 'tpm')
            k.mat('glass', (1.3, 1.5, 1.6)); c = sum(L[-1], V3())/8-V3((0, 0, 1.2))
            for i in range(8): k.face([L[-1][i]-V3((0, 0, 1.0)), L[-1][(i+1) % 8]-V3((0, 0, 1.0)), c], smooth=0)
            B = [(p.x, p.y) for p in L[0]]; B2 = off(B, -1.8); k.mat('curtain', (1, .94, .84), param=250); cwall(k, B2, 0, 10, 2.5, 5); k.mat('plain', WHITE); band(k, B2, 9.3, 10.2, 2.2); vfins(k, B2, 9, 0, 9.4, .8, .8, ends=False)
            k.mat('glass', (1, 1.1, 1.2)); k.box((16, 7, .35), (0, -y-2.6, 6.2)); k.mat('plain', (1, .85, .62), emit=1); k.box((13, 4.5, .08), (0, -y-2.8, 5.96), skip='z+')
        a = math.radians(rot)
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)): px, py = sx*(x+7), sy*(y+7); k.flood((cx+px*1.25*cos(a)-py*1.25*sin(a), cy+px*1.25*sin(a)+py*1.25*cos(a), .5), COOL, 1500, to=(cx, cy, 60), cone=110)
    crystal(0, 22, 284, 48, 44, (3, 13, 3, 13), (17, 2.5, 17, 2.5), (30, 0), 0)
    crystal(-62, -14, 186, 42, 42, (11, 2.5, 11, 2.5), (2.5, 15, 2.5, 15), (-24, 0), 0)
    crystal(62, -16, 176, 44, 38, (2.5, 11, 2.5, 11), (14, 2.5, 14, 2.5), (0, 22), 0)
    # 가운데 유리 파빌리온(지하 쇼핑몰 입구): 물결 지붕
    f = lambda a, b: V3((-24+48*a, -38+22*b, 4.5+3.2*sin(a*pi*2+.6)*sin(b*pi)+2.0*b)); k.mat('glass', (1, 1.2, 1.3)); k.surf(f, 14, 4, smooth=60); k.surf(f, 14, 4, smooth=60, flip=True); k.mat('plain', WHITE)
    for i in range(0, 15, 2): [bar(k, f(i/14, j/4)+V3((0, 0, .1)), f(i/14, (j+1)/4)+V3((0, 0, .1)), .3, .4) for j in range(4)]; bar(k, (-24+48*i/14, -38, 0), f(i/14, 0), .25, .25, (0, 1, 0))
    k.mat('curtain', (1, .92, .8), param=250); cwall(k, rect(44, 16, 0, -26), 0, 4.2, 2, 4.2)
    v = [((-210, -520, 2), (0, 0, 132)), ((420, -330, 40), (0, 0, 128)), ((-6, -92, 1.7), (0, 0, 78))]
    finish(k, 'ifc', [('day', False, v, (460, 640), 42, None), ('night', True, v, (460, 640), 42, None)], flags=flags)
@asset
def lgtwin(flags):
    k = Kit('lgtwin'); BR = srgb('#8a6a50'); BR2 = srgb('#a5846a')
    for sx in (-1, 1):
        cx = sx*36; w, d = 44, 40; n = 4.2
        P = [(cx+a, b) for a, b in ((-w/2, -d/2+n), (-w/2+n, -d/2+n), (-w/2+n, -d/2), (w/2-n, -d/2), (w/2-n, -d/2+n), (w/2, -d/2+n), (w/2, d/2-n), (w/2-n, d/2-n), (w/2-n, d/2), (-w/2+n, d/2), (-w/2+n, d/2-n), (-w/2, d/2-n))]
        k.mat('curtain2', (1, .66, .42), param=110, dense=9); cwall(k, P, 8.5, 128, 1.6, 3.75, sides=(2, 5, 8, 11)); k.mat('curtain2', (1, .66, .42), param=110, dense=0); cwall(k, P, 8, 128, 1.6, 3.75, sides=(0, 1, 3, 4, 6, 7, 9, 10)); k.mat('stucco', BR, dense=26)
        for i in (2, 5, 8, 11):                                         # 갈색 화강석 기둥과 가운데 세로 홈
            a, b = V3((*P[i], 0)), V3((*P[(i+1) % 12], 0)); e = b-a; L = e.length; o = V3((e.y, -e.x, 0)).normalized(); up = V3((0, 0, 1))
            for t, ww in ((.03, 2.2), (.36, 1.5), (.64, 1.5), (.97, 2.2)): c = a+e*t; bar(k, c+up*0, c+up*130.5, ww, 1.1, o, 'tpm1')
            k.mat('curtain', (.55, .38, .26), param=150); q = [a+e*.385+o*.12, a+e*.615+o*.12]; k.face([q[0]+up*8, q[1]+up*8, q[1]+up*128, q[0]+up*128], [(0, 0), (6, 0), (6, 32), (0, 32)]); k.mat('stucco', BR2)
            for z in range(8, 129, 8): bar(k, a+e*.03+up*z, a+e*.36+up*z, 1.25, .75, o, 't'); bar(k, a+e*.64+up*z, a+e*.97+up*z, 1.25, .75, o, 't')
            k.mat('stucco', BR)
        k.mat('stucco', BR, dense=0); band(k, P, 127.5, 131, .7); k.mat('concrete', (.42, .38, .34)); cap(k, P, 130.4)
        Q = rect(30, 27, cx, 0, ch=3); k.mat('curtain2', (.9, .6, .4), param=80); cwall(k, Q, 130.4, 138, 1.6, 3.8); k.mat('stucco', BR2); band(k, Q, 137.4, 140, .6); k.mat('concrete', (.42, .38, .34)); cap(k, Q, 139.4); k.mat('panel', (.5, .45, .4)); boxes(k, [((cx, 0, 139.4), (12, 9, 2.8))])
        k.mat('plain', (1, .80, .52), emit=.8); wall(k, off(P, .88), 128.2, 128.5); wall(k, off(Q, .78), 137.8, 138.05)
        k.mat('curtain', (1, .90, .75), param=250); cwall(k, off(P, -1.2), 0, 8, 2.4, 8); k.mat('stucco', BR2); band(k, off(P, -1.2), 7.2, 8.4, 1.9)
        for x, y in ((-18, -34), (0, -36), (18, -34)): k.flood((cx+x, y-8, .5), WARM, 1100, to=(cx+x*.9, -20, 34), cone=120)
        k.flood((cx+sx*44, 0, .5), WARM, 1100, to=(cx+sx*22, 0, 34), cone=120)
    # 두 동을 잇는 저층 아트리움
    A = rect(34, 34, 0, 4); k.mat('curtain', (1, .84, .66), param=220); cwall(k, A, 0, 17, 2, 4.25, sides=(0, 2)); k.mat('stucco', BR2); band(k, A, 16.4, 18.4, .8, sides=(0, 2)); k.mat('glass', (1.2, 1.1, 1.0)); r = [(-17, 18.2), (-8, 21.5), (8, 21.5), (17, 18.2)]
    for (x0, z0), (x1, z1) in zip(r, r[1:]): k.face([(x0, -13, z0), (x1, -13, z1), (x1, 21, z1), (x0, 21, z0)], smooth=0)
    k.face([(-17, -13, 18.2), (17, -13, 18.2), (8, -13, 21.5), (-8, -13, 21.5)], smooth=0); k.mat('stucco', BR2); vfins(k, A, 6.8, 0, 16.4, .9, .9, sides=(0,)); k.box((22, 7, .9), (0, -16.5, 5.6)); k.mat('plain', (1, .84, .6), emit=1); k.box((19, 5, .08), (0, -16.8, 5.1), skip='z+')
    v = [((-120, -330, 2), (0, 0, 66)), ((230, -210, 30), (0, 0, 66))]
    finish(k, 'lgtwin', [('day', False, v, (690, 560), 42, None), ('night', True, v, (690, 560), 42, None)], flags=flags)
@asset
def fki(flags):
    k = Kit('fki'); H = 245; w, d = 54, 42; P = rect(w, d, ch=3.2); fh = 4.4; nf = 48; z0 = 13
    # 층마다 꺾인 외벽: 아래로 숙인 유리와 위로 젖힌 집광판
    n = len(P); O = off(P, .95); U = [0]
    for i in range(n): U.append(U[-1]+(max(1, round(math.dist(P[i], P[(i+1) % n])/1.55)) if i % 2 else 1))
    for f in range(nf):
        a, b, c = z0+f*fh, z0+f*fh+fh*.64, z0+(f+1)*fh
        for i in range(n):
            j = (i+1) % n; k.mat('curtain', (.80, .95, 1), param=120); k.face([(*P[i], a), (*P[j], a), (*O[j], b), (*O[i], b)], [(U[i], f+.06), (U[i+1], f+.06), (U[i+1], f+1), (U[i], f+1)], 0)
            if i % 2: k.mat('panel', (.10, .15, .26)); k.face([(*O[i], b), (*O[j], b), (*P[j], c), (*P[i], c)], [(U[i]*1.5, b), (U[i+1]*1.5, b), (U[i+1]*1.5, c), (U[i]*1.5, c)], 0)
            else: k.mat('plain', (.72, .75, .77)); k.face([(*O[i], b), (*O[j], b), (*P[j], c), (*P[i], c)], smooth=0)
    zt = z0+nf*fh                                                      # 224.2
    k.mat('plain', WHITE); band(k, P, zt-.2, zt+1.2, 1.1); k.mat('curtain', (.86, .97, 1), param=210); cwall(k, off(P, -1.5), zt+1.2, zt+9.6, 1.55, 4.2)
    k.mat('plain', WHITE); band(k, P, zt+9.2, zt+10.2, .9); vfins(k, P, 4.6, zt+1.2, zt+20.0, .35, .6, sides=(1, 3, 5, 7), top=True)
    for z in (13, 15.5, 18): band(k, P, zt+z, zt+z+.5, .5)
    k.mat('concrete', (.45, .46, .47)); cap(k, off(P, -1.5), zt+10.2); k.mat('panel', (.10, .15, .26))
    for i in range(6): y = -17+i*6.2; k.face([(-22, y, zt+15.5), (22, y, zt+15.5), (22, y+5.2, zt+18.6), (-22, y+5.2, zt+18.6)], smooth=0)
    k.mat('panel', (.55, .57, .6)); boxes(k, [((0, 2, zt+10.2), (26, 18, 4.6))]); k.mat('plain', (.92, .97, 1), emit=1); wall(k, off(P, 1.08), zt+9.5, zt+9.8); wall(k, off(P, .68), zt+18.05, zt+18.4)
    k.mat('plain', (1, .10, .05), emit=1); boxes(k, [((-26, -18, zt+20.4), (.7, .7, .7)), ((26, 18, zt+20.4), (.7, .7, .7))])
    # 로비와 앞의 조약돌 모양 회의동
    k.mat('curtain', (1, .94, .85), param=250); cwall(k, off(P, -1.8), 0, z0, 2.5, 6.5); k.mat('plain', WHITE); band(k, off(P, -1.8), z0-1.1, z0, 2.4); vfins(k, off(P, -1.8), 8, 0, z0-1, .9, .9, sides=(1, 3, 5, 7))
    def peb(a, b):
        t = 2*pi*a; ph = b*pi/2; r = 1+.10*cos(t*2+.5); q = cos(ph)**.75; return (34+27*r*q*cos(t), -27+16*r*q*sin(t), 15.5*sin(ph)**.85)
    def pick(a0, a1, m, col, e, b0, b1, nb): k.mat(m, col, emit=e, param=240); k.surf(lambda a, b: peb(mix(a0, a1, a), mix(b0, b1, b)), 26, nb, uv=lambda a, b: (a*48, b*2), smooth=60)
    pick(0, 1, 'curtain', (1, .95, .88), 0, 0, .20, 1); pick(0, 1, 'panel', (.82, .84, .85), 0, .20, .44, 2); pick(0, 1, 'curtain', (.9, .97, 1), 0, .44, .60, 1); pick(0, 1, 'panel', (.82, .84, .85), 0, .60, 1, 4)
    for x, y in ((-34, -28), (0, -32), (-36, 20), (36, 28), (0, 34)): k.flood((x, y, .5), COOL, 800, to=(x*.7, y*.65, 75), cone=80)
    k.flood((34, -52, .4), NEUT, 110, to=(34, -38, 8), cone=110); k.flood((8, -44, .4), NEUT, 110, to=(20, -33, 8), cone=110)
    v = [((-190, -470, 2), (0, 0, 118)), ((-70, -110, 1.7), (6, -10, 60)), ((-30, -70, 60), (-20, -20, 72))]
    finish(k, 'fki', [('day', False, v, (460, 640), 42, None), ('night', True, v, (460, 640), 42, None)], flags=flags)

# ---- 4. 한강대교 아치 한 경간 (도로 방향 = Y, 길이 64 m)
@asset
def hangang_span(flags):
    k = Kit('hangang_span'); PNT = srgb('#90a698'); PN2 = srgb('#7f9588'); n, p, X = 16, 3.9, 12.5; Y = [-31.2+p*i for i in range(n+1)]; up = V3((0, 0, 1)); ex = V3((1, 0, 0))
    zl = lambda y: .30+8.75*(1-(y/31.2)**2); zu = lambda y: 10.72-9.15*(y/31.2)**2
    for s in (-1, 1):
        x = s*X; xi = s*(X-.5)                                          # xi: 도로 쪽 면 (안쪽 폭 24 m)
        for i in range(n):
            a, b = Y[i], Y[i+1]; k.mat('plain', PNT)
            bar(k, (x, a, zu(a)), (x, b, zu(b)), .66, .46); bar(k, (x, a, zu(a)+.25), (x, b, zu(b)+.25), .92, .07)
            bar(k, (x, a, zl(a)), (x, b, zl(b)), .66, .42); bar(k, (x, a, zl(a)-.23), (x, b, zl(b)-.23), .92, .07)
            c, d = ((a, zl(a)), (b, zu(b))) if i < n/2 else ((a, zu(a)), (b, zl(b))); k.mat('plain', PN2)
            bar(k, (x, c[0], c[1]), (x, d[0], d[1]), .24, .42, ex)                                # 사재
        for i in range(n+1):
            y = Y[i]; k.mat('plain', PNT)
            for o in (-.27, .27): bar(k, (x+o, y, zl(y)), (x+o, y, zu(y)), .30, .05, ex)          # 수직재: H형강 (플랜지 둘과 웨브)
            bar(k, (x, y, zl(y)), (x, y, zu(y)), .04, .5, ex, 'pm')
            for z in (zl(y), zu(y)): k.box((.05, 1.15, .84), (s*(X-.35), y, z), skip='x+' if s > 0 else 'x-'); k.box((.05, 1.15, .84), (s*(X+.35), y, z), skip='z+ z- y+ y- '+('x-' if s > 0 else 'x+'))   # 거싯판
            if 0 < i < n:                                              # 바닥보까지 내려오는 수직 행어
                z1 = zl(y)-.25
                k.mat('plain', PNT, dense=2.7); bar(k, (x-s*.25, y, .2), (x-s*.25, y, z1), .40, .06, (-s, 0, 0), 'tbpm'); k.mat('plain', PNT, dense=0); bar(k, (x+s*.25, y, .2), (x+s*.25, y, z1), .40, .06, (s, 0, 0), 'tb')
                bar(k, (x, y, .2), (x, y, z1), .05, .46, ex, 'pm')
        # 끝받침
        for e in (-1, 1): k.box((1.0, 1.5, 1.75), (x, e*31.2, .55), bevel=.08, skip='z-'); k.box((1.25, 1.55, .5), (x, e*31.2, -1.75))
        # 상판 옆의 긴 보(타이)와 세로 보강재
        k.mat('plain', PNT, dense=4.1); k.box((1.0, 64, 1.75), (x, 0, -.655), skip='y+ y-'); k.mat('plain', PN2, dense=0)
        for y in Y: k.box((.14, .12, 1.5), (s*(X+.57), y, -.7), skip='z- z+ '+('x-' if s > 0 else 'x+'))
        k.box((1.16, 64, .10), (x, 0, .25), skip='y+ y-'); k.box((1.16, 64, .08), (x, 0, -1.53), skip='y+ y-')
        # 바깥 인도: 받침 까치발과 슬래브
        k.mat('paving', (1.1, 1.08, 1.05), dense=8); xa, xb = s*13.0, s*15.8; q = [(xa, -32, .15), (xb, -32, .15), (xb, 32, .15), (xa, 32, .15)]; k.face(q if s > 0 else q[::-1]); k.mat('concrete', (.68, .68, .65))
        q = [(xb, -32, -.32), (xb, 32, -.32), (xb, 32, .22), (xb, -32, .22)]; k.face(q if s > 0 else q[::-1]); k.mat('concrete', (.5, .5, .48)); q = [(xa, -32, -.16), (xb, -32, -.16), (xb, 32, -.16), (xa, 32, -.16)]; k.face(q[::-1] if s > 0 else q); k.mat('plain', PN2, dense=0)
        for y in Y:
            q = [(xa, y, -1.3), (s*15.6, y, -.45), (s*15.6, y, -.16), (xa, y, -.16)]
            for d in (-.06, .06): f = [(a, b+d, c) for a, b, c in q]; k.face(f if s*(-1 if d > 0 else 1) > 0 else f[::-1], smooth=0)
            bar(k, (xa, y, -1.3), (s*15.6, y, -.45), .26, .05, up, 'tb')
        # 작은 등기구: 하현재 안쪽 마디마다
        for i in range(1, n):
            y = Y[i]; k.mat('plain', DARK); k.box((.16, .46, .22), (xi-s*.10, y+.75, zl(y+.75)-.02), skip='x+' if s > 0 else 'x-'); k.mat('plain', (1, .86, .62), emit=1); k.box((.05, .36, .14), (xi-s*.19, y+.75, zl(y+.75)-.02), skip='x+' if s > 0 else 'x-')
        for i in range(1, n, 2): y = Y[i]; k.flood((s*(X-1.5), y, .4), (1, .82, .58), 26+zl(y)*8, to=(x, y, max(3.0, zl(y)*.8)), cone=175)
        for i in range(2, n, 4): y = Y[i]; k.flood((s*(X+2.2), y, .45), (1, .82, .58), 60+zl(y)*12, to=(x, y, zl(y)*.8+1), cone=160)
    # 위를 가로지르는 브레이싱: 두 칸마다 트러스 틀, 그 사이 X 자
    F = [4, 6, 8, 10, 12]; xb = X-.33
    for i in F:
        y = Y[i]; z0, z1 = zl(y), zu(y); k.mat('plain', PNT); e = i in (4, 12)
        k.mat('plain', PNT, dense=4.2); bar(k, (-xb, y, z1), (xb, y, z1), .42, .34); bar(k, (-xb, y, z0), (xb, y, z0), .42, .34); k.mat('plain', PN2, dense=0); m = 10
        for j in range(m): x0, x1 = -xb+2*xb*j/m, -xb+2*xb*(j+1)/m; bar(k, (x0, y, z0 if j % 2 else z1), (x1, y, z1 if j % 2 else z0), .16, .14, (0, 1, 0))
        for s in (-1, 1): bar(k, (s*(X-.5), y, z0-2.0), (s*(X-2.7), y, z0-.1), .26, .2, (0, 1, 0)); k.box((1.5, .05, .8), (s*(xb-.6), y-.2, z0+.2), skip='y+'); k.box((1.5, .05, .8), (s*(xb-.6), y+.2, z0+.2), skip='y-')
        k.mat('plain', (1, .88, .66), emit=1); [k.box((.5, .16, .06), (x, y, z0-.2), skip='z+') for x in (-7, 0, 7)]
        k.flood((-6, y+.9, z0-2.4), (1, .84, .62), 17, to=(-3, y, z1), cone=170); k.flood((6, y-.9, z0-2.4), (1, .84, .62), 17, to=(3, y, z1), cone=170)
    k.mat('plain', PNT)
    for a, b in zip([2]+F, F+[14]):
        for s in (-1, 1):
            if a == 2: bar(k, (s*xb, Y[2], zu(Y[2])), (-s*xb*.0, Y[4], zu(Y[4])), .24, .2)
            elif b == 14: bar(k, (0, Y[12], zu(Y[12])), (s*xb, Y[14], zu(Y[14])), .24, .2)
            else: bar(k, (s*xb, Y[a], zu(Y[a])), (-s*xb, Y[b], zu(Y[b])), .24, .2)
    # 상판 밑: 가로보와 세로보
    k.mat('concrete', (.45, .45, .43), dense=10); k.face([(-12, 32, -.42), (12, 32, -.42), (12, -32, -.42), (-12, -32, -.42)]); k.mat('plain', PN2, dense=0)
    for y in Y: k.box((24, .36, 1.1), (0, y, -.97), skip='z+ x+ x-'); k.box((24, .62, .07), (0, y, -1.5), skip='x+ x-')
    for x in (-8, -4, 0, 4, 8): k.box((.3, 64, .6), (x, 0, -.72), skip='z+ y+ y-')
    # 석조 교각: 앞뒤 끝에 반쪽씩 (이어 붙이면 한 기가 된다)
    for e in (-1, 1):
        with k.at(scale=(1, -e, 1)):                                    # y=-32 쪽 끝을 만들고 뒤집는다
            def pl(z, g=0): t = (z+22)/20; h = 3.0-.55*t+g; w = 14.2-.3*t; return [(w+h*cos(a), -32+h*sin(a), z) for a in [pi/2*i/6 for i in range(7)]]+[(-w-h*cos(a), -32+h*sin(a), z) for a in [pi/2*i/6 for i in range(6, -1, -1)]]
            Zp = [-22, -18, -14, -10, -6.5, -3.6]; R = [pl(z) for z in Zp]; U = [0]
            for a, b in zip(R[0], R[0][1:]): U.append(U[-1]+math.dist(a, b))
            k.mat('ashlar', (1.04, 1.02, .98), dense=0); skin(k, R, U, Zp, closed=False, smooth=30)
            k.mat('concrete', (.74, .72, .67)); C = [pl(-3.6, .1), pl(-3.4, .5), pl(-2.6, .5), pl(-2.45, .3)]; skin(k, C, U, [0, .3, 1.1, 1.3], closed=False, smooth=0); t = C[-1]
            for a, b in zip(t, t[1:]): k.face([a, b, (b[0], -32, b[2]), (a[0], -32, a[2])], smooth=0)
            k.mat('ashlar', (.9, .88, .85)); q = [R[0][-1], R[0][0], R[-1][0], R[-1][-1]]; k.face(q, smooth=0); k.mat('concrete', (.62, .61, .58)); [k.box((2.2, 2.0, .5), (x, -31, -2.2), skip='z- y-') for x in (-X, X)]
        for x in (-13, 0, 13): k.flood((x, e*24.0, -20.5), (1, .78, .5), 150, to=(x, e*30, -9), cone=130)
        for x in (-19, 19): k.flood((x, e*30.5, -20.5), (1, .78, .5), 60, to=(x*.85, e*31, -10), cone=130)
    k.meta = {'length': 64, 'inner': 24, 'rail_x': 15.7, 'rail_y': .15, 'rail_len': 4}
    # 인도 난간 한 토막 (길이 4 m, 원점은 가운데 바닥, 길이 방향 Y)
    k.part('rail').mat('plain', srgb('#c3ccc6')); bar(k, (0, -2, 1.18), (0, 2, 1.18), .12, .08); bar(k, (0, -2, 1.0), (0, 2, 1.0), .05, .05); bar(k, (0, -2, .16), (0, 2, .16), .06, .06)
    for y in (-1.94, .0): bar(k, (0, y, 0), (0, y, 1.2), .11, .11, ex)
    for i in range(26):
        y = -1.94+(i+1)*.1437*1.0+(.0 if i < 12 else .0)
        if i in (12,) or y > 1.95: continue
        bar(k, (0, y, .18), (0, y, 1.0), .028, .028, ex)
    inn = [((3.5, -27, 1.5), (-1.5, 6, 4.2)), ((-4.5, -4, 1.5), (4, 26, 6.2))]; far = [((95, -90, 6), (0, 0, -3)), ((60, -40, -18), (0, 0, -4))]
    finish(k, 'hangang_span', [('in', False, inn, (690, 460), 22, ['main']), ('innight', True, inn, (690, 460), 22, ['main']), ('out', False, far, (690, 460), 32, ['main']), ('outnight', True, far, (690, 460), 32, ['main'])], reach={'main': 3.5, 'rail': .6}, parts=[['main'], ['rail']], flags=flags)

# ---- 5. 종로와 세종대로
def earc(rx, ry, a0, a1, m, cx=0, cy=0): return [(cx+rx*cos(math.radians(a0+(a1-a0)*i/m)), cy+ry*sin(math.radians(a0+(a1-a0)*i/m))) for i in range(m+1)]
@asset
def jongno_tower(flags):
    k = Kit('jongno_tower'); SIL = (.74, .76, .78); GL = (.90, .98, 1); RF = 94.0
    # 아래 몸: 두 샤프트 사이로 완만하게 부푼 유리면
    m1 = 20; F = earc(29, 17, 180, 360, m1, 0, -1); P = F+[(29, 21), (-29, 21)]; k.mat('curtain', GL, param=130); cwall(k, P, 8.4, 46.2, 1.45, 4.2, smooth=30)
    k.mat('curtain', (1, .93, .82), param=250); cwall(k, off(P, -1.4), 0, 8.4, 2.6, 8.4, smooth=30); k.mat('metal', SIL); band(k, P, 7.6, 9.0, .5, smooth=30, top=False)
    k.mat('plain', (.78, .80, .81)); [band(k, P, z, z+.45, .45, smooth=30, top=False, sides=range(m1)) for z in [12.6+4.2*i for i in range(8)]]
    # 처마: 광장 위로 내민 강철 차양
    E = off(P, 6.0); fr = range(m1); k.mat('metal', (.62, .65, .67)); band(k, P, 46.2, 47.4, 6.0, smooth=30, sides=fr); k.mat('plain', WHITE); band(k, E, 46.0, 47.9, .25, smooth=30, sides=fr); k.mat('plain', (.70, .72, .73))
    for i in range(1, m1, 2): a, b = V3((*P[i], 42.0)), V3((*E[i], 46.0)); bar(k, a, b, .32, .32, f='bpm'); bar(k, V3((*P[i], 45.9)), b, .32, .5, f='bpm')
    k.mat('plain', (.92, .96, 1), emit=.9); wall(k, off(E, .42), 46.8, 47.05, sides=fr, smooth=30)
    # 기계층: 안으로 물러난 어두운 띠와 드러난 기둥
    k.mat('shutter', (.30, .32, .34)); wall(k, off(P, -4), 47.4, 53.2, smooth=30); k.mat('metal', SIL); [k.cyl(.6, 5.8, (x, y, 47.4), n=8, caps=False) for x, y in off(P, -1.8)[1:m1:3]]
    # 위 사무동: 폭이 좁고 앞면이 더 평평하다
    m2 = 14; B = earc(24, 11, 180, 360, m2, 0, -2)+[(24, 17), (-24, 17)]; k.mat('curtain', (.84, .95, 1), param=130); cwall(k, B, 53.2, RF-1.6, 1.45, 4.2, smooth=30); k.mat('metal', SIL); band(k, B, 52.6, 54.0, .7, smooth=30, top=False); band(k, B, RF-2.2, RF+1.4, .6, smooth=30); k.mat('plain', (.78, .80, .81)); [band(k, B, z, z+.4, .35, smooth=30, top=False, sides=range(m2)) for z in [57.4+4.2*i for i in range(8)]]
    k.mat('concrete', (.5, .5, .5)); cap(k, B, RF); k.mat('panel', (.55, .57, .58)); boxes(k, [((-9, 6, RF), (9, 7, 2.6)), ((10, 9, RF), (7, 6, 2.0))]); k.mat('plain', (.92, .96, 1), emit=.9); wall(k, off(B, .78), RF+.2, RF+.5, sides=range(m2), smooth=30)
    # 세 기둥: 땅에서 꼭대기 고리까지 올라가는 원통 샤프트. 둘은 양옆, 하나는 뒤
    SH = [(-30.0, 3.0), (30.0, 3.0), (0, 21.5)]; rs = 5.6; ns = 16
    for x, y in SH:
        k.mat('panel', (.80, .82, .84)); k.lathe([(rs, z) for z in (0, 24, 47, 70, RF, 101, 108, 115, 122.4)], ns, (x, y, 0), smooth=40); k.mat('metal', (.58, .61, .63))
        for z in list(range(12, 94, 14))+[98, 104, 110, 116]: k.lathe([(rs, z), (rs+.32, z), (rs+.32, z+.7), (rs, z+.95)], ns, (x, y, 0), smooth=0)
        k.mat('curtain', (.6, .7, .78), param=200)                     # 승강기 유리 세로줄
        for a in ((-90, -150) if x < 0 else ((-90, -30) if x > 0 else (-90,))): t = math.radians(a); c = V3((x+(rs+.1)*cos(t), y+(rs+.1)*sin(t), 0)); e = V3((-sin(t), cos(t), 0))*1.0; z0 = 10 if y < 10 else RF; k.face([c-e+V3((0, 0, z0)), c+e+V3((0, 0, z0)), c+e+V3((0, 0, 121)), c-e+V3((0, 0, 121))], [(0, 0), (1, 0), (1, round((121-z0)/4.2)), (0, round((121-z0)/4.2))], 0)
    # 떠 있는 고리층: 가운데가 뚫린 접시 (64 x 40 m, 두께 11.5 m)
    m = 40; c0 = 4.0; RX, RY = 1.10, 1.02                                # 샤프트 바깥까지 덮는다
    def el(rx, ry, z): return [(rx*cos(2*pi*i/m), c0+ry*sin(2*pi*i/m), z) for i in range(m)]
    def hoop(prof, smooth=30, uv=None):
        for (a, b, z0), (c, d, z1) in zip(prof, prof[1:]): skin(k, [el(a, b, z0), el(c, d, z1)], [i*(uv or 5) for i in range(m+1)], [0, 1] if uv else [0, math.hypot(c-a, z1-z0)], smooth=smooth)
    k.mat('panel', (.82, .84, .86)); hoop([(14, 6.8, 121.6), (31, 17.5, 121.6), (35.4, 21.6, 124.4)]); hoop([(35.4, 21.6, 124.4), (35.4, 21.6, 125.2)], 0)
    k.mat('curtain', (.86, .96, 1), param=235); hoop([(35.0, 21.3, 125.2), (35.0, 21.3, 129.6)], uv=3); k.mat('panel', (.82, .84, .86)); hoop([(35.0, 21.3, 129.6), (36.8, 22.8, 130.0), (36.8, 22.8, 131.3), (34.0, 20.4, 133.1), (14, 6.8, 133.1)], 20); k.mat('curtain', (.8, .9, .95), param=200); hoop([(14, 6.8, 133.1), (14, 6.8, 121.6)], uv=1)
    k.mat('plain', (.92, .97, 1), emit=1); hoop([(36.98, 22.98, 130.45), (36.98, 22.98, 130.9)]); hoop([(35.58, 21.78, 124.6), (35.58, 21.78, 125.0)]); k.mat('metal', SIL)
    for i in range(0, m, 2): a, b = el(35.15, 21.45, 125.2)[i], el(35.15, 21.45, 129.7)[i]; bar(k, a, b, .24, .3, (a[0]/35, (a[1]-c0)/21*1.6, 0), 'tpm')
    for i in range(0, m, 2): a, b = el(14.6, 7.2, 121.45)[i], el(30.6, 17.2, 121.45)[i]; bar(k, a, b, .5, .4, f='bpm')
    k.mat('plain', (.8, .8, .8)); k.cyl(.25, 9, (0, 21, 133), n=6, r2=.1, caps=False); k.mat('plain', (1, .1, .05), emit=1); k.box((.5, .5, .5), (0, 21, 142))
    for x, y in SH:
        for dx, dy in ((-10, -9), (10, -9), (0, 11)): k.flood((x+dx, y+dy, RF+1), (.70, .86, 1), 170, to=(x, y, 110), cone=130)
        if y < 10: k.flood((x, y-15, .5), COOL, 900, to=(x, y, 34), cone=100)
    for x in (-17, 0, 17): k.flood((x, -8, RF+2), (.78, .90, 1), 230, to=(x*.8, 3, 122), cone=130); k.flood((x, -38, .5), COOL, 520, to=(x*.7, -17, 24), cone=110)
    v = [((-60, -190, 1.7), (0, 0, 66)), ((130, -150, 40), (0, 0, 70)), ((8, -66, 1.7), (0, 0, 74))]
    finish(k, 'jongno_tower', [('day', False, v, (460, 680), 32, None), ('night', True, v, (460, 680), 32, None)], reach=7, flags=flags)
@asset
def cityhall(flags):
    k = Kit('cityhall'); ST = (.70, .67, .61)
    # 옛 청사: 가운데가 나온 3층 석조. 가로 92 m
    W2, D0, H0 = 46, 0, 15.6
    def block(x0, x1, y0, y1, h, bay, sides=(0, 1, 3)):
        P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; k.mat('curtain', (.72, .80, .84), param=110); cwall(k, off(P, -.35), 1.6, h-1.4, bay/2, (h-3.0)/3, sides=sides); k.mat('stucco', ST, dense=2.6)
        for i in sides:
            a, b = V3((*P[i], 0)), V3((*P[(i+1) % 4], 0)); e = b-a; L = e.length; m = max(1, round(L/bay)); o = V3((e.y, -e.x, 0)).normalized()
            for j in range(m+1): w = 1.5 if j in (0, m) else 1.15; c = a+e*min(max(j/m, w/2/L), 1-w/2/L)-o*.1; bar(k, c, c+V3((0, 0, h-1.2)), w, .75, o, 'tpm')
        k.mat('stucco', ST, dense=0)
        for z in (1.6+(h-3)/3-.6, 1.6+(h-3)*2/3-.6): band(k, off(P, -.35), z, z+1.15, .18, sides=sides)
        k.mat('stucco', (.60, .575, .52)); band(k, off(P, -.35), 0, 1.7, .6, bot=False, sides=sides); k.mat('stucco', ST); band(k, off(P, -.35), h-1.5, h-.6, .5, sides=sides); band(k, off(P, -.35), h-.6, h, .95, sides=sides); band(k, off(P, -.35), h, h+1.1, .3, sides=sides); k.mat('concrete', (.5, .49, .46)); cap(k, P, h+.4)
    block(-46, -10.5, 0, 17, H0, 3.55, (0, 1, 2, 3)); block(10.5, 46, 0, 17, H0, 3.55, (0, 1, 2, 3)); block(-10.5, 10.5, -3.2, 17, 20.4, 3.5, (0, 1, 2, 3))
    # 정면 현관
    k.mat('stucco', ST, dense=2); k.box((15, 4.4, 1.2), (0, -5.4, 5.4)); [k.box((1.3, 1.3, 4.8), (x, -6.8, 0), base=True, skip='z- z+') for x in (-6.7, -2.4, 2.4, 6.7)]; k.mat('paving', dense=0); [k.box((17-i*.0, .5, .17*(5-i)), (0, -8.2-i*.45, 0), base=True, skip='z- y+') for i in range(5)]; k.box((17, 5, .85), (0, -5.6, 0), base=True, skip='z- y+'); k.mat('plain', (1, .84, .58), emit=.9); k.box((11.5, .1, 3.4), (0, -3.35, 1.0), base=True, skip='y+ z-')
    # 시계탑과 돔 모양 지붕
    k.mat('stucco', ST, dense=2.4); T = rect(12.5, 10, 0, 6.5, ch=1.4); wall(k, T, 20.6, 27.2); k.mat('stucco', ST, dense=0); band(k, T, 20.6, 21.5, .5); band(k, T, 26.6, 27.6, .7); T2 = rect(8.6, 7.2, 0, 6.5, ch=1.4); k.mat('stucco', ST, dense=2.4); wall(k, T2, 27.4, 31.0); k.mat('stucco', ST, dense=0); band(k, T2, 30.6, 31.3, .5)
    k.mat('plain', srgb('#5f7d74')); k.lathe([(4.3, 31.2), (4.1, 32.2), (3.3, 33.6), (1.8, 34.7), (.5, 35.2), (.35, 36.2), (0, 36.6)], 16, (0, 6.5, 0), sx=1, sy=.86, smooth=50); k.mat('metal', STEEL); k.cyl(.09, 9, (0, 6.5, 36), n=6, caps=False)
    k.mat('plain', DARK); [k.box((1.0, .15, 2.2), (x, 2.86, 28.0), base=True, skip='y+') for x in (-2, 0, 2)]
    with k.at((0, 1.42, 24.1), (90, 0, 0)):                             # 시계
        k.mat('stucco', (.80, .77, .70)); k.lathe([(1.95, 0), (1.95, .22), (1.6, .25), (1.6, .12)], 28, smooth=20); k.mat('plain', (.95, .92, .82), emit=.55); k.lathe([(1.6, .12), (0, .121)], 28); k.mat('plain', (.03, .03, .03))
        for i in range(12): a = 2*pi*i/12; k.box((.09, .28 if i % 3 else .4, .02), (1.32*sin(a), 1.32*cos(a), .14), (0, 0, -math.degrees(a)), skip='z-')
        for a, l, w in ((-55, .8, .13), (60, 1.2, .09)): t = math.radians(a); k.box((w, l, .03), (l/2*sin(t), l/2*cos(t), .16), (0, 0, -a), skip='z-')
    # 신청사: 뒤에서 일어나 옛 청사 위로 덮치는 유리 파도
    SEC = [(25, 0), (27.2, 8), (28.0, 16), (26.6, 25), (23.0, 33.5), (17.5, 41), (10.5, 47.2), (3.4, 51.4), (-.6, 53.6), (-1.2, 54.9), (2.0, 56.0), (9, 56.9), (20, 56.6), (32, 53.6), (44, 47.5), (54, 38.5), (60, 26), (62, 12), (62.5, 0)]
    X0, X1, nx = -52, 55, 30
    def crest(t): return .60+.40*(sin(pi*min(1, max(0, (t*.93+.035))))**.62)*(1-.10*t)+.02*sin(t*9)      # 왼쪽이 높고 오른쪽으로 낮아지는 마루
    def pt(i, j):
        t = i/nx; y, z = SEC[j]; h = crest(t); ov = (.35+.65*sin(pi*(.12+.80*t)))                                # ov: 앞으로 덮치는 정도
        yy = 27+(y-27)*(ov if y < 27 else 1); return V3((X0+(X1-X0)*t, yy-2.2*sin(t*pi*2.2)*(1 if z < 50 else .6), z*h))
    G = [[pt(i, j) for i in range(nx+1)] for j in range(len(SEC))]; Vv = [0]
    for a, b in zip(SEC, SEC[1:]): Vv.append(Vv[-1]+math.dist(a, b)/4.2)
    for j in range(len(SEC)-1):
        k.mat('curtain', (.80, 1, .98) if j < 9 else (.66, .80, .82), param=150 if j < 8 else 40, dense=0)
        if j == 8: k.mat('metal', (.80, .84, .85))
        skin(k, G[j:j+2], [i*2.4 for i in range(nx+1)], Vv[j:j+2], closed=False, smooth=50)
    k.mat('plain', (.80, .84, .84))                                    # 물결을 따라 흐르는 가로 차양
    for jf in (.55, 1.1, 1.65, 2.2, 2.75, 3.3, 3.85, 4.4, 4.95, 5.5, 6.05, 6.6, 7.15):
        j = int(jf); f = jf-j; L = [G[j][i].lerp(G[j+1][i], f) for i in range(nx+1)]; q = (G[j+1][nx//2]-G[j][nx//2]); o = V3((0, -q.z, q.y)).normalized()
        for i in range(nx): bar(k, L[i]+o*.35, L[i+1]+o*.35, .22, .75, o, 'tpm')
    k.mat('plain', (.90, 1, .98), emit=.9)
    for i in range(nx): bar(k, G[8][i]+V3((0, -.12, 0)), G[8][i+1]+V3((0, -.12, 0)), .35, .3, (0, -1, 0), 'tpm')
    for i, s in ((0, -1), (nx, 1)):                                    # 옆 마구리
        k.mat('curtain', (.72, .9, .9), param=120); q = [G[j][i] for j in range(len(SEC))]; q = q if s < 0 else q[::-1]; k.face(q, [(p.y/1.6, p.z/4.2) for p in q], 0)
    for x in (-42, -31, -20, 20, 31, 42): k.flood((x, -7, .3), WARM, 78, to=(x, 0, 9), cone=130)
    for x in (-7, 7): k.flood((x, -13, .3), WARM, 150, to=(x*.6, -3, 14), cone=110); k.flood((x*1.3, -2, 20.8), WARM, 34, to=(x*.3, 3, 27), cone=120)
    for x in (-38, -14, 14, 38): k.flood((x, 14, 17), (.72, .95, 1), 230, to=(x, 25, 34), cone=130)
    v = [((-46, -92, 1.7), (2, 0, 24)), ((85, -80, 30), (0, 14, 22))]
    finish(k, 'cityhall', [('day', False, v, (690, 500), 26, None), ('night', True, v, (690, 500), 26, None)], reach=6, flags=flags)
@asset
def sejongcenter(flags):
    k = Kit('sejongcenter'); GR = (.80, .77, .71); ZT = 4.6
    # 넓은 앞 계단과 단
    ns = 12; k.mat('paving', (1.08, 1.06, 1.02))
    for i in range(ns): z = ZT*(ns-i)/ns; zl = ZT*(ns-i-1)/ns; y = -23-i*.62; k.face([(-58, y-.62, z), (58, y-.62, z), (58, y, z), (-58, y, z)]); k.face([(-58, y-.62, zl), (58, y-.62, zl), (58, y-.62, z), (-58, y-.62, z)])
    k.face([(-58, -23, ZT), (58, -23, ZT), (58, 34, ZT), (-58, 34, ZT)]); k.mat('ashlar'); wall(k, [(-58, 34), (-58, -23)], 0, ZT, closed=False); wall(k, [(58, -23), (58, 34)], 0, ZT, closed=False)
    for x in (-58.6, -19.5, 19.5, 58.6): k.mat('concrete', GR); k.box((1.6, 8.6, 5.3), (x, -26.6, 0), base=True, skip='z-')
    def hall(x0, x1, y0, y1, h, cols, r):
        """돌벽 몸체, 앞에 높은 열주, 두꺼운 처마"""
        cx, w = (x0+x1)/2, x1-x0; Q = rect(w-9, y1-y0-9, cx, (y0+y1)/2+3.0); k.mat('ashlar', (1.12, 1.10, 1.05), dense=4); wall(k, Q, ZT, h, sides=(1, 2, 3)); yw = Q[0][1]
        k.mat('ashlar', (1.12, 1.10, 1.05), dense=3); ww = (w-9)*.17; wall(k, [(Q[0][0], yw), (Q[0][0]+ww, yw)], ZT, h, closed=False); wall(k, [(Q[1][0]-ww, yw), (Q[1][0], yw)], ZT, h, closed=False)
        a, b = Q[0][0]+ww, Q[1][0]-ww; k.mat('curtain', (1, .93, .82), param=235); cwall(k, [(a, yw+1.2), (b, yw+1.2)], ZT, ZT+7.2, 1.6, 3.6, closed=False); k.mat('curtain2', (.80, .80, .76), param=120); cwall(k, [(a, yw+1.2), (b, yw+1.2)], ZT+8.4, h, .95, 1.9, closed=False); k.mat('concrete', GR, dense=4); k.box((b-a, 2.2, 1.3), ((a+b)/2, yw+.5, ZT+7.8)); k.mat('concrete', GR)
        [k.box((.7, 1.5, h-ZT-8.4), (a+(b-a)*(i+.5)/cols, yw+.8, ZT+8.4), base=True, skip='z- z+ y+') for i in range(cols)]
        for s, x in ((-1, a), (1, b)): k.box((1.4, 2, h-ZT), (x, yw+.4, ZT), base=True, skip='z- z+')
        # 열주: 배흘림 사각에 가까운 둥근 기둥, 주초와 주두
        for i in range(cols):
            x = x0+3.2+(w-6.4)*i/(cols-1); k.mat('concrete', (.84, .81, .75), dense=0); H = h-ZT
            k.lathe([(r*1.45, 0), (r*1.45, .5), (r*1.08, .8), (r*1.10, H*.2), (r*1.07, H*.38), (r*1.0, H*.6), (r*.93, H*.82), (r*.92, H-1.9), (r*1.25, H-1.2), (r*1.5, H-.9), (r*1.5, H)], 12, (x, y0+2.6, ZT), smooth=30)
        # 처마: 도리, 서까래 마구리, 지붕판
        k.mat('concrete', GR, dense=4.5); E = rect(w, y1-y0, cx, (y0+y1)/2); k.face([(x0-2.4, y1+2, h+1.6), (x1+2.4, y1+2, h+1.6), (x1+2.4, y0-2.4, h+1.6), (x0-2.4, y0-2.4, h+1.6)]); wall(k, E, h, h+1.7); k.mat('concrete', GR, dense=0); n_ = round(w/2.1)
        k.face([(x0, y0+5.2, h), (x1, y0+5.2, h), (x1, y0, h), (x0, y0, h)])
        for i in range(n_+1): k.box((.55, 2.6, .75), (x0+w*i/n_, y0-1.15, h+1.15), skip='y+ z+')
        O = off(E, 2.4); k.mat('concrete', (.84, .81, .75), dense=6); wall(k, O, h+1.6, h+4.8); k.mat('concrete', (.70, .67, .62), dense=0); band(k, O, h+4.6, h+5.6, .7); k.mat('concrete', (.5, .49, .46)); cap(k, O, h+5.2)
        k.mat('ashlar', (1.05, 1.03, 1.0)); T = rect(w*.62, (y1-y0)*.5, cx, (y0+y1)/2+7); wall(k, T, h+5.2, h+11); k.mat('concrete', GR); band(k, T, h+10.4, h+11.6, .8); cap(k, T, h+11.2)
    hall(-56, 12, -21, 34, 24.5, 6, 1.35); hall(28, 57, -21, 22, 18.5, 4, 1.05)
    # 두 채를 잇는 회랑 지붕과 뒤뜰로 난 길
    k.mat('concrete', (.84, .81, .75), dense=4); k.box((17, 12, 1.6), (20, 2, 15)); k.mat('concrete', GR, dense=0); [k.cyl(.75, 14.2-ZT, (x, y, ZT), n=10, caps=False) for x in (14.8, 25.2) for y in (-2.5, 6.5)]
    k.mat('plain', (1, .84, .58), emit=.9); [k.box((.35, .35, 1.0), (x, -23.6, ZT+1.0), base=True) for x in (-46, -34, -10, 2)]; k.mat('metal', DARK); [k.cyl(.07, 1.1, (x, -23.6, ZT), n=6, caps=False) for x in (-46, -34, -10, 2)]
    for i in range(6): x = -52.8+61.6*i/5; k.flood((x, -22.4, ZT+.2), WARM, 64, to=(x, -18.4, 21), cone=110); k.flood((x+(3 if i < 5 else -3), -15.5, ZT+.2), WARM, 60, to=(x, -12, 18), cone=130)
    for i in range(4): x = 31.2+22.6*i/3; k.flood((x, -22.4, ZT+.2), WARM, 46, to=(x, -18.4, 16), cone=110); k.flood((x, -15.8, ZT+.2), WARM, 40, to=(x, -12, 14), cone=130)
    for x in (-40, -5, 42): k.flood((x, -52, .4), NEUT, 420, to=(x, -23, 27), cone=70)
    v = [((-52, -74, 1.7), (-4, 0, 14)), ((70, -80, 22), (0, 0, 14))]
    finish(k, 'sejongcenter', [('day', False, v, (690, 460), 26, None), ('night', True, v, (690, 460), 26, None)], reach=6, flags=flags)
@asset
def kyobo(flags):
    k = Kit('kyobo'); BR = srgb('#6d4035'); BR2 = srgb('#5d352b'); w, d, H, fh = 47, 62, 92, 3.75; up = V3((0, 0, 1)); y0 = -d/2
    P = rect(w, d); k.mat('curtain2', (.52, .50, .48), param=115); cwall(k, off(P, -.8), 9, 88, 1.55, fh)
    # 적갈색 타일: 모서리의 큰 기둥, 층마다의 가로띠, 옥상 벽
    k.mat('stucco', BR, dense=9)
    for i in range(4):
        a, b = V3((*P[i], 0)), V3((*P[(i+1) % 4], 0)); e = b-a; L = e.length; o = V3((e.y, -e.x, 0)).normalized(); e = e.normalized()
        for c, ww in ((4.6, 9.2), (L-4.6, 9.2)): bar(k, a+e*c-o*.55+up*9, a+e*c-o*.55+up*88, ww, 1.1, o, 'tpm')
        k.mat('plain', srgb('#4b2b24'), dense=0)                          # 큰 기둥면의 줄눈
        for c in (3.1, 6.2, L-6.2, L-3.1): bar(k, a+e*c+up*9, a+e*c+up*87, .14, .06, o, 't')
        for z in np.arange(16.5, 86, 7.5).tolist():
            for c in (4.6, L-4.6): bar(k, a+e*(c-4.55)+o*.0+up*z, a+e*(c+4.55)+up*z, .14, .06, o, 't')
        m = 3 if L < 50 else 4; k.mat('stucco', BR, dense=0)
        for j in range(1, m): c = 9.2+(L-18.4)*j/m; bar(k, a+e*c-o*.4+up*9, a+e*c-o*.4+up*88, 1.7, .9, o, 'tpm')
        k.mat('stucco', BR2)
        for f in range(21): z = 9+fh*f+.55; bar(k, a+e*9.2-o*.55+up*z, a+e*(L-9.2)-o*.55+up*z, 1.25, .62, o, 'tpm')
        k.mat('stucco', BR, dense=9)
    k.mat('stucco', BR, dense=0); wall(k, P, 87.4, H); k.mat('stucco', BR2); band(k, P, 87, 88, .25); band(k, P, H-.7, H+.3, .3); k.mat('concrete', (.45, .42, .40)); cap(k, P, H-.6); k.mat('stucco', BR2); boxes(k, [((0, 4, H-.6), (26, 34, 5.2))]); k.mat('panel', (.5, .48, .46)); boxes(k, [((-6, 0, H+4.6), (8, 9, 2.4)), ((7, 12, H+4.6), (7, 7, 2))])
    # 저층부: 물러난 유리 로비, 굵은 기둥, 왼쪽 벽면의 글판 (20 x 8 m)
    k.mat('curtain', (1, .92, .80), param=250); cwall(k, off(P, -5), 0, 9, 2.6, 4.5); k.mat('concrete', (.62, .60, .57)); q = off(P, 0); k.face([(q[3][0], q[3][1], 9), (q[2][0], q[2][1], 9), (q[1][0], q[1][1], 9), (q[0][0], q[0][1], 9)])
    k.mat('stucco', BR); [k.box((2.6, 2.6, 9), (x, y, 0), base=True, skip='z- z+') for x in (-22.1, -7.4, 7.4, 22.1) for y in (y0+1.4, -y0-1.4)]; [k.box((2.6, 2.6, 9), (x, y, 0), base=True, skip='z- z+') for x in (-22.1, 22.1) for y in (-15, 0, 15)]; k.mat('plain', (1, .85, .6), emit=.8); [k.box((3, 1, .08), (x, y0+3, 8.93), skip='z+') for x in (-14.7, 0, 14.7)]
    SX, SZ = -11.2, 15.4; k.mat('stucco', BR2, dense=0); k.box((24.4, 1.2, 12.2), (SX, y0-.45, SZ)); k.mat('metal', (.30, .29, .28)); k.box((20.8, .3, 8.8), (SX, y0-1.18, SZ), skip='y+'); yb = y0-1.36
    k.mat('sign', (1, 1, 1), param=12, dense=2.1); k.face([(SX-10, yb, SZ-4), (SX+10, yb, SZ-4), (SX+10, yb, SZ+4), (SX-10, yb, SZ+4)], [(0, 0), (1, 0), (1, 1), (0, 1)]); k.mat('plain', DARK, dense=0)
    for i in range(6): x = SX-9+18*i/5; bar(k, (x, y0-1.2, SZ+4.7), (x, y0-3.4, SZ+5.0), .1, .1); k.box((.6, .3, .2), (x, y0-3.4, SZ+4.9)); k.mat('plain', (1, .92, .75), emit=1); k.box((.5, .2, .04), (x, y0-3.35, SZ+4.79), skip='z+'); k.mat('plain', DARK); k.flood((x, y0-3.4, SZ+4.7), (1, .92, .78), 14, to=(x, yb, SZ-1), cone=140)
    for x in (-18, 0, 18): k.flood((x, y0-13, .4), WARM, 520, to=(x, y0, 26), cone=110)
    for y in (-22, 0, 22): k.flood((-w/2-13, y, .4), WARM, 520, to=(-w/2, y, 26), cone=110); k.flood((w/2+13, y, .4), WARM, 520, to=(w/2, y, 26), cone=110)
    v = [((-62, -118, 1.7), (0, 0, 40)), ((-26, -72, 1.7), (-4, 0, 16))]
    finish(k, 'kyobo', [('day', False, v, (690, 640), 26, None), ('night', True, v, (690, 640), 26, None)], reach=6, flags=flags)

# ---- 6. 케이블카, 터널 입구, 유람선
@asset
def cablecar(flags):
    k = Kit('cablecar'); RED = srgb('#c5281f'); CRM = (.86, .85, .80); zf = -5.55          # zf: 바닥 높이. 원점은 케이블
    rr = lambda w, l, r, z, m=5: [(x, y, z) for x, y in rect(w, l, r=r, n=m-1)]
    LV = [(-.02, 1.7, 4.3, .5), (.18, 2.25, 4.95, .62), (.40, 2.42, 5.15, .66), (1.02, 2.50, 5.25, .68), (1.10, 2.50, 5.25, .68), (2.10, 2.40, 5.12, .66), (2.18, 2.42, 5.14, .66), (2.42, 2.36, 5.05, .64), (2.62, 2.05, 4.70, .56), (2.72, 1.5, 4.1, .4)]
    R = [rr(w, l, r, zf+z) for z, w, l, r in LV]; n = len(R[0]); U = [0]
    for i in range(n): U.append(U[-1]+math.dist(R[3][i], R[3][(i+1) % n]))
    for j in range(len(R)-1):
        if j == 4: continue
        k.mat('paint', RED if j in (1, 2) else ((.18, .18, .19) if j == 0 else CRM)); skin(k, R[j:j+2], U, [LV[j][0], LV[j+1][0]], smooth=40)
    k.mat('paint', CRM); k.face(R[-1], smooth=0); k.mat('plain', (.15, .15, .16)); k.face(R[0][::-1], smooth=0)
    # 창: 긴 면은 넷, 짧은 면은 둘. 창살을 앞으로
    a, b = R[4], R[5]; k.mat('curtain', (.80, .92, 1), param=255)
    for i in range(n): h = (i+1) % n; L = U[i+1]-U[i]; m = 4 if L > 3 else (2 if L > 1 else 1); g = .12 if m == 1 else 0; k.face([a[i], a[h], b[h], b[i]], [(i*9+g, 0), (i*9+m-g, 0), (i*9+m-g, 1), (i*9+g, 1)], 30)
    k.mat('paint', CRM)
    for i in range(n):
        h = (i+1) % n; L = U[i+1]-U[i]; m = 4 if L > 3 else (2 if L > 1 else 1); e = V3(a[h])-V3(a[i]); o = V3((e.y, -e.x, 0)).normalized()
        for q in range(m+1 if m > 1 else 0): bar(k, V3(a[i]).lerp(V3(a[h]), q/m)+o*.005, V3(b[i]).lerp(V3(b[h]), q/m)+o*.005, .10, .05, o, 'tpm')
    k.mat('rubber'); [bar(k, V3(R[2][i])+V3((0, 0, -.12)), V3(R[2][(i+1) % n])+V3((0, 0, -.12)), .12, .10) for i in range(n)]      # 완충대
    # 옆면 이름판(4:1), 문 틈, 앞뒤 등
    for s in (-1, 1):
        q = [(s*1.262, -1.55*s, zf+.44), (s*1.262, 1.55*s, zf+.44), (s*1.275, 1.55*s, zf+1.0), (s*1.275, -1.55*s, zf+1.0)]; q = [(x, y*.72, z) for x, y, z in q]; k.mat('sign', (1, 1, 1), param=42); k.face(q, [(0, 0), (1, 0), (1, 1), (0, 1)])
        k.mat('plain', (.2, .2, .2)); [bar(k, (s*1.262, y, zf+.42), (s*1.215, y, zf+2.14), .03, .03, (s, 0, 0), 't') for y in (1.32, 2.0)]
        k.mat('plain', (1, .9, .7) if s < 0 else (.9, .06, .04), emit=1); [k.box((.24, .03, .10), (x, s*2.612, zf+.72)) for x in (-.7, .7)]; k.mat('plain', (1, .84, .58), emit=.9); k.box((.10, 4.2, .05), (s*1.12, 0, zf+2.5), skip='z-')
    # 지붕 위 매달림대와 궤도 바퀴차
    k.mat('metal', (.42, .44, .46)); k.box((1.3, 2.8, .16), (0, 0, zf+2.80), bevel=.03)
    for s in (-1, 1): bar(k, (0, s*1.15, zf+2.85), (0, s*.28, -.85), .26, .16, (1, 0, 0)); bar(k, (0, s*.78, zf+3.62), (0, -s*.78, zf+3.62), .14, .12) if s > 0 else None
    k.mat('plain', srgb('#d6a21d')); k.box((.30, .85, .5), (0, 0, -.72), bevel=.04); k.mat('metal', (.42, .44, .46)); k.box((.10, 2.6, .34), (-.20, 0, -.18), bevel=.03); k.box((.10, 2.6, .34), (.20, 0, -.18), bevel=.03)
    for y in (-1.1, -.68, -.26, .26, .68, 1.1): k.cyl(.17, .22, (-.11, y, .17), n=12, axis='x')
    k.mat('metal', (.5, .5, .5)); k.lathe([(.10, -.45), (.13, -.4), (.13, 0), (.10, .05)], 10)
    k.meta = {'pylon_cable': [[-3.4, 18.0, 0], [3.4, 18.0, 0]], 'length': 5.25}
    # 지주: 높이 18 m 강재 트러스. 원점은 바닥 가운데, 케이블은 x=±3.4, z=18
    k.part('pylon'); G = srgb('#6f8a7c'); k.mat('concrete', (.62, .61, .58)); k.box((5.6, 5.6, .8), (0, 0, 0), base=True, skip='z-')
    c = [V3((sx, sy, 0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; Zp = [.8, 4.4, 7.8, 10.9, 13.7, 16.2]; W = lambda z: 2.2-1.25*(z-.8)/15.4
    for z0, z1 in zip(Zp, Zp[1:]):
        for i in range(4):
            j = (i+1) % 4; f = lambda q, z: q*W(z)+V3((0, 0, z)); k.mat('plain', G); bar(k, f(c[i], z0), f(c[i], z1), .24, .24, c[i]); bar(k, f(c[i], z1), f(c[j], z1), .13, .13); bar(k, f(c[i], z0), f(c[j], z1), .10, .10, c[i]+c[j]); bar(k, f(c[j], z0), f(c[i], z1), .10, .10, c[i]+c[j])
    k.mat('plain', G); k.box((8.6, 1.5, .5), (0, 0, 16.45), bevel=.04); [bar(k, (s*3.6, 0, 16.3), (s*.9, 0, 14.0), .2, .2, (0, 1, 0)) for s in (-1, 1)]
    for s in (-1, 1):
        k.mat('plain', srgb('#d6a21d')); k.box((.5, 1.2, .7), (s*3.4, 0, 16.7), base=True); k.mat('metal', (.4, .41, .42)); L = [(s*3.4, y, 18.0-.06-.045*y*y) for y in (-2.2, -1.5, -.75, 0, .75, 1.5, 2.2)]; [bar(k, p_, q_, .24, .20) for p_, q_ in zip(L, L[1:])]; [k.cyl(.2, .16, (s*3.4-.08, y, 17.1), n=10, axis='x') for y in (-1.2, -.4, .4, 1.2)]
    rail(k, rect(8.6, 1.9), 16.7, 1.1, 2.2); k.mat('plain', (1, .9, .7), emit=1); k.box((.3, .3, .3), (0, -.9, 15.6)); k.flood((0, -5, .5), NEUT, 160, to=(0, 0, 10), cone=80)
    finish(k, 'cablecar', [('day', False, [((-7, -7.5, -3.4), (0, 0, -3.1)), ((8.5, -3, -5.2), (0, 0, -3))], (690, 560), 40, ['main']), ('night', True, [((-7, -7.5, -3.4), (0, 0, -3.1)), ((8.5, -3, -5.2), (0, 0, -3))], (690, 560), 40, ['main']), ('pylon', False, [((-18, -26, 1.7), (0, 0, 9.5))], (560, 640), 40, ['pylon'])], ao=32, reach={'main': .8, 'pylon': 2}, parts=[['main'], ['pylon']], flags=flags)
@asset
def tunnel_portal(flags):
    k = Kit('tunnel_portal'); r, zs = 5.25, 1.75; ST = (1.10, 1.08, 1.04); HW, HH = 11.5, 11.8; n = 24
    A = [(r*cos(pi-pi*i/n), zs+r*sin(pi-pi*i/n)) for i in range(n+1)]; arch = [(-r, 0), (-r, .9)]+A+[(r, .9), (r, 0)]     # 왼쪽 바닥에서 아치를 넘어 오른쪽 바닥까지
    def outer(p):                                                      # 개구부 점에서 벽 테두리로
        x, z = p; a = math.atan2(z-zs, x)
        if z <= zs: return (math.copysign(HW, x), z*1.0)
        t = min(HW/max(1e-6, abs(cos(a))), (HH-zs)/max(1e-6, sin(a))); return (cos(a)*t, zs+sin(a)*t)
    O = [outer(p) for p in arch]; ring = .85
    I = [(lambda q, c: (c[0]+(q[0]-c[0])*(1+ring/r) if q[1] > zs else math.copysign(r+ring, q[0]), c[1]+(q[1]-c[1])*(1+ring/r) if q[1] > zs else q[1]))(p, (0, zs)) for p in arch]
    m = 5; k.mat('ashlar', ST)
    for i in range(len(arch)-1):
        for j in range(m):
            f = lambda p, q, t: (p[0]+(q[0]-p[0])*t, 0, p[1]+(q[1]-p[1])*t); q = [f(I[i], O[i], j/m), f(I[i+1], O[i+1], j/m), f(I[i+1], O[i+1], (j+1)/m), f(I[i], O[i], (j+1)/m)]; k.face(q, [(p[0], p[2]) for p in q], 0) if (V3(q[1])-V3(q[0])).cross(V3(q[2])-V3(q[0])).y < 0 else k.face(q[::-1], [(p[0], p[2]) for p in q[::-1]], 0)
    # 모서리 때문에 비는 두 귀퉁이
    for s in (-1, 1):
        L = [p for p in O if p[0]*s > 0 and p[1] > zs]; e = min(L, key=lambda p: abs(abs(p[0])-HW)+abs(p[1]-HH)); k0 = [p for p in O if abs(abs(p[0])-HW) < 1e-6 and p[0]*s > 0]; k1 = [p for p in O if abs(p[1]-HH) < 1e-6 and p[0]*s > 0]
        a, b = max(k0, key=lambda p: p[1]), max(k1, key=lambda p: abs(p[0])); q = [(a[0], 0, a[1]), (s*HW, 0, HH), (b[0], 0, b[1])]; k.face(q if s > 0 else q[::-1], [(p[0], p[2]) for p in (q if s > 0 else q[::-1])], 0)
    # 아치 홍예돌: 앞으로 나온 테, 개구부 안쪽 두께
    yo, yi = -.42, 2.2; k.mat('concrete', (.80, .77, .71))
    for i in range(len(arch)-1):
        a, b, c, d = arch[i], arch[i+1], I[i+1], I[i]; g = .02 if i > 1 and i < len(arch)-3 else 0
        k.mat('concrete', (.82, .79, .73) if i % 2 else (.74, .71, .66)); k.face([(a[0], yo, a[1]), (d[0], yo, d[1]), (c[0], yo, c[1]), (b[0], yo, b[1])][::-1], smooth=0); k.face([(d[0], yo, d[1]), (d[0], 0, d[1]), (c[0], 0, c[1]), (c[0], yo, c[1])][::-1], smooth=0)
        k.mat('concrete', (.62, .60, .56)); k.face([(a[0], yo, a[1]), (b[0], yo, b[1]), (b[0], yi, b[1]), (a[0], yi, a[1])][::-1], smooth=40)
    k.mat('concrete', (.70, .67, .61)); k.box((1.0, .62, 1.35), (0, -.40, zs+r+.62), bevel=.05)
    # 벽 윗갓과 기둥
    k.mat('concrete', (.78, .75, .69)); k.box((HW*2+1.4, 1.5, .55), (0, .35, HH+.27), bevel=.05); k.box((HW*2+.6, .3, .4), (0, -.2, HH-.45)); k.mat('ashlar', (1.0, .98, .94))
    for s in (-1, 1): k.box((2.0, 1.4, HH), (s*(HW-1.0), -.2, 0), base=True, skip='z- z+ y+'); k.mat('concrete', (.78, .75, .69)); k.box((2.5, 1.8, .5), (s*(HW-1.0), -.2, 0), base=True, skip='z-'); k.mat('ashlar', (1.0, .98, .94))
    k.mat('lawn'); k.face([(-HW-14, 1.1, HH+.3), (HW+14, 1.1, HH+.3), (HW+14, 6, HH+1.6), (-HW-14, 6, HH+1.6)], smooth=0)
    k.mat('ashlar', ST); [k.face([(a, .25, 0), (b, .25, 0), (b, .25, HH), (a, .25, HH)], smooth=0) for a, b in ((-HW-2.2, -HW+.2), (HW-.2, HW+2.2))]
    # 옹벽 날개: 길 양옆으로 앞으로 나오며 낮아진다
    LEN = 26; sg = 10
    for s in (-1, 1):
        x0, x1 = HW, HW+3.5; hh = lambda t: HH-(HH-3.4)*(t**1.15); W = lambda t, z: V3((s*(mix(x0, x1, t)+(z*.06)), -LEN*t, z))
        for i in range(sg):
            t0, t1 = i/sg, (i+1)/sg; h0, h1 = hh(t0), hh(t1); mz = 4; k.mat('ashlar', ST)
            for j in range(mz): q = [W(t0, h0*j/mz), W(t1, h1*j/mz), W(t1, h1*(j+1)/mz), W(t0, h0*(j+1)/mz)]; uv = [(LEN*t0, q[0].z), (LEN*t1, q[1].z), (LEN*t1, q[2].z), (LEN*t0, q[3].z)]; k.face(q if s < 0 else q, uv, 0) if (q[1]-q[0]).cross(q[2]-q[0]).x*s < 0 else k.face(q[::-1], uv[::-1], 0)
            k.mat('concrete', (.78, .75, .69)); a, b = W(t0, h0), W(t1, h1); o = V3((s*.25, 0, .2)); bar(k, a+o, b+o, 1.0, .42); k.mat('lawn'); q = [a+V3((s*.6, 0, .1)), b+V3((s*.6, 0, .1)), b+V3((s*6, 0, 1.2)), a+V3((s*6, 0, 1.2))]; k.face(q if (q[1]-q[0]).cross(q[2]-q[0]).z > 0 else q[::-1], smooth=0)
            k.mat('metal', (.50, .53, .52)); u = V3((0, 0, 1)); a, b = a+o+u*.2, b+o+u*.2; [bar(k, a+u*h, b+u*h, .06, .06) for h in (.55, 1.05)]; bar(k, a, a+u*1.08, .08, .08, (1, 0, 0), 'tbpm')
        e = W(1, 0); k.mat('concrete', (.78, .75, .69)); k.box((1.5, 1.2, 4.2), (e.x+s*.4, e.y-.3, 0), base=True, bevel=.05, skip='z-')
    k.mat('metal', (.50, .53, .52)); N_ = 12
    for i in range(N_): x0, x1 = -HW-.4+(HW*2+.8)*i/N_, -HW-.4+(HW*2+.8)*(i+1)/N_; [bar(k, (x0, 0, HH+.55+h), (x1, 0, HH+.55+h), .06, .06) for h in (.55, 1.05)]; bar(k, (x0, 0, HH+.5), (x0, 0, HH+1.62), .08, .08, (0, 1, 0), 'tbpm')
    # 이름판(8:1)과 차로 신호등
    k.mat('metal', (.30, .32, .33)); k.box((9.9, .26, 1.45), (0, -.72, 9.72), skip='y+'); k.mat('sign', (1, 1, 1), param=10); k.face([(-4.8, -.86, 9.12), (4.8, -.86, 9.12), (4.8, -.86, 10.32), (-4.8, -.86, 10.32)], [(0, 0), (1, 0), (1, 1), (0, 1)]); k.mat('metal', (.35, .36, .37)); [k.box((.12, .7, .12), (x, -.4, 9.7)) for x in (-4, 4)]
    for x in (-2.7, 2.7):
        k.mat('plain', (.03, .03, .03)); k.box((1.05, .34, 1.05), (x, -.72, 7.98), bevel=.03); k.box((1.15, .5, .06), (x, -.85, 8.55)); y = -.90; k.mat('plain', (.08, 1, .30), emit=1)
        k.face([(x-.11, y, 7.95), (x+.11, y, 7.95), (x+.11, y, 8.36), (x-.11, y, 8.36)], smooth=0); k.face([(x, y, 7.58), (x+.34, y, 7.97), (x-.34, y, 7.97)], smooth=0)
    k.mat('plain', (1, .30, .05), emit=1); [k.box((.3, .16, .3), (s*(r+.45), yo-.1, 2.9), skip='y+') for s in (-1, 1)]      # 경고등
    k.mat('plain', (.9, .75, .08)); [k.box((.36, .06, .5), (s*(r+.42), yo-.04, .35+i*1.0), skip='y+') for s in (-1, 1) for i in range(2)]; k.mat('plain', (.04, .04, .04)); [k.box((.36, .06, .5), (s*(r+.42), yo-.04, .85+i*1.0), skip='y+') for s in (-1, 1) for i in range(1)]
    for x in (-8, 8): k.flood((x, -4.5, .3), WARM, 46, to=(x*.9, 0, 6), cone=130)
    for x in (-4.5, 0, 4.5): k.flood((x, -2.6, HH+.6), NEUT, 20, to=(x, 0, 8.5), cone=130)
    for s in (-1, 1): [k.flood((s*(HW-2.2+1.7*t), -LEN*t, .3), WARM, 30, to=(s*(HW+3.5*t), -LEN*t, 3.5), cone=140) for t in (.25, .55, .85)]
    v = [((-1.8, -34, 1.6), (0, 0, 5.4)), ((-7, -13, 1.6), (2, 0, 5.6))]
    finish(k, 'tunnel_portal', [('day', False, v, (690, 460), 30, None), ('night', True, v, (690, 460), 30, None)], ao=32, reach=2.5, flags=flags)
@asset
def cruise(flags):
    k = Kit('cruise'); WH = (.86, .87, .87); NAVY = srgb('#1f3f6e'); L = 54; hb = 5.4
    # 선체: 원점은 물 높이의 가운데, 뱃머리는 -Y
    def sec(t):                                                        # t: 0 뱃머리 .. 1 고물
        w = hb*min(1, (max(0, t)/.30))**.62*(1-.10*max(0, (t-.8)/.2)**2); sh = 2.5+1.15*(1-min(1, t/.35))**2; return w, sh
    T = [0, .02, .05, .09, .14, .2, .27, .35, .5, .65, .8, .92, 1]; y = lambda t: -L/2+L*t
    def hull(f0, f1, col, layer='paint'):
        k.mat(layer, col)
        for t0, t1 in zip(T, T[1:]):
            for s in (-1, 1):
                P = []
                for t, f in ((t0, f0), (t1, f0), (t1, f1), (t0, f1)): w, sh = sec(t); z = -1.2+(sh+1.2)*f; b = w*(.62+.38*min(1, f/.55)**.8); P.append(V3((s*b, y(t)+(1-f)*2.2*(1-t)**6, z)))
                k.face(P if s > 0 else P[::-1], smooth=45)
    for f0, f1, c in ((0, .30, srgb('#7d2a22')), (.30, .55, NAVY), (.55, .86, WH), (.86, 1, NAVY)): hull(f0, f1, c)
    q = [V3((s*sec(1)[0]*b, L/2, z)) for s, b, z in ((-1, .62, -1.2), (1, .62, -1.2), (1, 1, .9), (1, 1, 2.5), (-1, 1, 2.5), (-1, 1, .9))]; k.mat('paint', WH); k.face([q[1], q[0], q[5], q[4], q[3], q[2]], smooth=0)
    k.mat('planks', (.45, .33, .22))
    for t0, t1 in zip(T, T[1:]): (a, z0), (b, z1) = sec(t0), sec(t1); k.face([(-a, y(t0), z0-.25), (a, y(t0), z0-.25), (b, y(t1), z1-.25), (-b, y(t1), z1-.25)], smooth=0) if a > 0 else k.face([(0, y(t0), z0-.25), (b, y(t1), z1-.25), (-b, y(t1), z1-.25)], smooth=0)
    # 선실 두 층: 앞이 둥글고 창이 이어진다
    def deck(y0, y1, w, z0, z1, mod):
        P = [(w*cos(a), y0+w*.9+w*.9*sin(a)) for a in [pi+pi*i/8 for i in range(9)]]+[(w, y1), (-w, y1)]; k.mat('paint', WH); wall(k, P, z0, z0+.75, smooth=30); k.mat('curtain', (1, .93, .80), param=255, emit=.35); cwall(k, off(P, -.06), z0+.75, z1-.45, mod, z1-z0-1.2, smooth=30); k.mat('paint', WH, emit=0); wall(k, P, z1-.45, z1, smooth=30); band(k, P, z1, z1+.22, .75, smooth=30); cap(k, P, z1+.2); k.mat('plain', (1, .84, .55), emit=1); wall(k, off(P, .77), z1+.05, z1+.14, smooth=30); k.mat('paint', WH)
        for i in (8, 10):
            a, b = V3((*P[i], 0)), V3((*P[(i+1) % len(P)], 0)); e = b-a; o = V3((e.y, -e.x, 0)).normalized(); m = round(e.length/mod)
            for j in range(0, m+1, 2): c = a+e*j/m; bar(k, c+V3((0, 0, z0+.7)), c+V3((0, 0, z1-.4)), .14, .12, o, 'tpm')
        return P
    deck(-16.5, 23.5, 4.5, 2.3, 5.1, 1.5); P2 = deck(-13.0, 20.5, 3.9, 5.3, 8.0, 1.5)
    # 조타실과 맨 위 열린 갑판: 난간, 차양, 줄전구
    B = [(-2.3, -9.3), (-1.5, -10.6), (1.5, -10.6), (2.3, -9.3), (2.3, -6), (-2.3, -6)]; k.mat('paint', WH); wall(k, B, 8.2, 9.1); k.mat('glass', (1.3, 1.5, 1.6)); wall(k, off(B, -.1), 9.1, 10.2); k.mat('paint', WH); band(k, B, 10.2, 10.6, .35); cap(k, B, 10.6)
    rail(k, off(P2, .6), 8.2, 1.05, 2.2, sides=(8, 9, 10), t=.06); k.mat('fabric', srgb('#e9e2d0'))
    k.surf(lambda a, b: (-3.4+6.8*a, 0+17*b, 10.9+.5*sin(pi*a)), 6, 1, smooth=50); k.surf(lambda a, b: (-3.4+6.8*a, 0+17*b, 10.86+.5*sin(pi*a)), 6, 1, smooth=50, flip=True); k.mat('metal', STEEL); [bar(k, (s*3.4, 17*j/4, 8.2), (s*3.4, 17*j/4, 10.9), .09, .09, (1, 0, 0)) for s in (-1, 1) for j in range(5)]
    k.mat('paint', NAVY); k.lathe([(1.0, 8.2), (.95, 11.0), (.8, 11.8), (0, 11.8)], 12, (0, 19, 0), sy=1.3); k.mat('paint', srgb('#c8352a')); k.lathe([(1.0, 9.9), (.99, 10.6)], 12, (0, 19, 0), sx=1.03, sy=1.34); k.mat('metal', (.7, .7, .7)); k.cyl(.09, 6.2, (0, -7.4, 10.6), n=6, r2=.05, caps=False); bar(k, (-1.3, -7.4, 14.2), (1.3, -7.4, 14.2), .07, .07)
    k.mat('plain', (1, .82, .5), emit=1); m = V3((0, -7.4, 16.6))
    for e, z in ((V3((0, -25.6, 4.2)), 16), (V3((0, 25.5, 5.4)), 22)):
        for i in range(1, z): p_ = m.lerp(e, i/z)-V3((0, 0, 1.6*sin(pi*i/z))); k.box((.16, .16, .16), p_)
    k.mat('metal', STEEL)
    for t0, t1 in zip(T[1:8], T[2:9]):                                  # 뱃머리 난간
        for s in (-1, 1): (a, z0), (b, z1) = sec(t0), sec(t1); [bar(k, (s*a*.96, y(t0), z0+h), (s*b*.96, y(t1), z1+h), .05, .05) for h in (.5, .95)]; bar(k, (s*a*.96, y(t0), z0), (s*a*.96, y(t0), z0+.97), .05, .05, (1, 0, 0))
    for s in (-1, 1): k.mat('plain', (1, .84, .55), emit=1); [k.box((.12, .3, .12), (s*5.42, yy, 1.9)) for yy in range(-8, 25, 4)]; k.mat('paint', srgb('#e2571e')); [k.box((.12, .7, .7), (s*4.62, yy, 3.0), bevel=.1) for yy in (-4, 8, 18)]
    v = [((-38, -44, 6), (0, 0, 4)), ((46, -14, 12), (0, 0, 4))]
    finish(k, 'cruise', [('day', False, v, (690, 420), 36, None), ('night', True, v, (690, 420), 36, None)], reach=2, flags=flags)

# ---- 7. 멀리 보이는 한강 다리 (길이 방향 X, 600 m)
@asset
def bridge_far(flags):
    k = Kit('bridge_far'); C = (.66, .65, .62); n = 10; sp = 60; hw = 10; ZD = 0
    zb = lambda x: -2.3-2.4*(1-abs(sin(pi*(x+300)/sp)))**1.6            # 교각에서 두꺼워지는 거더
    xs = [-300+7.5*i for i in range(81)]
    for a, b in zip(xs, xs[1:]):
        for s in (-1, 1):
            k.mat('concrete', C); q = [(a, s*(hw-2.2), zb(a)), (b, s*(hw-2.2), zb(b)), (b, s*(hw-2.2), -.7), (a, s*(hw-2.2), -.7)]; k.face(q if s < 0 else q[::-1], smooth=0)
        k.face([(a, hw-2.2, zb(a)), (b, hw-2.2, zb(b)), (b, 2.2-hw, zb(b)), (a, 2.2-hw, zb(a))], smooth=0)
    for s in (-1, 1): k.mat('concrete', (.74, .73, .70)); k.box((600, .5, 1.5), (0, s*hw, -.15), skip='x+ x-'); k.mat('concrete', (.5, .5, .48)); q = [(-300, s*hw, -.7), (300, s*hw, -.7), (300, s*(hw-2.2), -.7), (-300, s*(hw-2.2), -.7)]; k.face(q if s > 0 else q[::-1], smooth=0); k.mat('plain', (.45, .75, 1), emit=.8); k.box((600, .12, .22), (0, s*(hw+.3), -.75), skip='x+ x-'); k.mat('metal', STEEL); bar(k, (-300, s*hw, 1.5), (300, s*hw, 1.5), .15, .15)
    k.mat('asphalt'); k.face([(-300, -hw, .0), (300, -hw, .0), (300, hw, .0), (-300, hw, .0)], smooth=0)
    for i in range(n+1):
        x = -300+sp*i; x = max(-298, min(298, x)); k.mat('concrete', (.70, .69, .66), dense=0); P = [(x+1.6*cos(a)*1.0, 7.2*(1 if sin(a) > 0 else -1)*abs(sin(a))**.6) for a in [2*pi*q/8 for q in range(8)]]; wall(k, P, -22, zb(x)+.2, smooth=40); band(k, P, zb(x)-1.4, zb(x)+.1, .7); k.mat('concrete', (.6, .59, .56)); band(k, P, -22, -18, 1.6, bot=False)
        for s in (-1, 1): k.flood((x+(5 if x < 290 else -5), s*13, -19), (.55, .8, 1), 240, to=(x, 0, -8), cone=110)
    for i in range(20):                                               # 가로등
        x = -285+30*i
        for s in (-1, 1): k.mat('metal', (.45, .47, .48)); bar(k, (x, s*(hw-.3), .5), (x, s*(hw-.3), 9.5), .22, .22, (1, 0, 0), 'tbpm'); bar(k, (x, s*(hw-.3), 9.4), (x, s*(hw-3), 10), .16, .16, f='tbpm'); k.mat('plain', (1, .80, .48), emit=1); k.box((.7, 1.5, .3), (x, s*(hw-3.2), 9.95))
    v = [((-60, -520, 6), (0, 0, -2)), ((-330, -150, 25), (-120, 0, -6))]
    finish(k, 'bridge_far', [('day', False, v, (690, 330), 34, None), ('night', True, v, (690, 330), 34, None)], reach=6, flags=flags)

if __name__ == '__main__':
    for a in sys.argv[sys.argv.index('--')+1:]:
        n, *fl = a.split(':'); t = time.time(); ASSETS[n](fl); print(f'-- {n} {time.time()-t:.0f}s')
