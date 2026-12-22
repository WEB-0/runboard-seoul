# 런보드 서울 건물 외벽과 1층 가게 앞면 (Blender 안에서 실행)
# 창틀·유리 안쪽 방·커튼·실외기·배관을 실제 형태로 만들고 정사영으로 렌더한 뒤, numpy 로 벽 무늬와 빗물 자국을 입힌다.
# 실행: Blender -b --factory-startup -P facades.py -- 0 1 2      외벽 번호
#                                              -- shop 0 1 2 가게 번호
#       -- fin 3 4  이미 그려 둔 EXR 로 벽 무늬와 때만 다시 입히기
#       끝날 때마다 있는 장을 모아 assets/tex/fac_*.webp, shop_*.webp 를 다시 묶는다
import bpy, sys, os, math, random, subprocess, time, json
import numpy as np
import OpenImageIO as oiio
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'assets', 'tex'); TMP = os.path.join(__import__('tempfile').gettempdir(), 'runboard-seoul', 'fac')
os.makedirs(TMP, exist_ok=True)
CELL = [(1.5, 4.0), (3.6, 3.8), (4.0, 3.7), (3.0, 3.4), (3.2, 3.3), (3.6, 3.9), (3.4, 2.9), (3.2, 2.9), (3.8, 2.9), (3.8, 2.9), (3.2, 3.1), (1.6, 3.9)]
def srgb(h): h = h.lstrip('#'); return tuple((int(h[i:i+2], 16)/255/12.92 if int(h[i:i+2], 16)/255 <= .04045 else ((int(h[i:i+2], 16)/255+.055)/1.055)**2.4) for i in (0, 2, 4))
def mx(a, b, t): return tuple(a[i]+(b[i]-a[i])*t for i in range(3))

class B:
    """면을 쌓아 한 덩어리로 만든다. 면마다 색, 거칠기, 금속성, 유리 안쪽 여부, 벽 무늬 여부, 발광"""
    def __init__(b, seed): b.v = []; b.f = []; b.c = []; b.d = []; b.e = []; b.uv = []; b.r = random.Random(seed); b.glass = 0; b.wall = 0; b.o = (0, 0, 0); b.sm = []
    def quad(b, p, c, ro=.7, me=0, em=0, uv=None, sm=0):
        n = len(b.v); ox, oy, oz = b.o; b.v += [(x+ox, y+oy, z+oz) for x, y, z in p]; b.f.append(tuple(range(n, n+len(p)))); b.c.append(tuple(c)); b.d.append((b.glass, me, ro, b.wall)); b.e.append(em); b.uv += uv or [(0, 0)]*len(p); b.sm.append(sm)
    def box(b, x0, x1, y0, y1, z0, z1, c, ro=.7, me=0, em=0, skip='k'):
        """y0 이 앞(카메라 쪽). skip: f앞 k뒤 l왼 r오 t위 b아래"""
        q = b.quad
        if 'f' not in skip: q([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], c, ro, me, em)
        if 'k' not in skip: q([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], c, ro, me, em)
        if 'l' not in skip: q([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], c, ro, me, em)
        if 'r' not in skip: q([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], c, ro, me, em)
        if 't' not in skip: q([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], c, ro, me, em)
        if 'b' not in skip: q([(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], c, ro, me, em)
    def tube(b, pts, r, c, ro=.5, me=0, n=8, em=0):
        rings = []
        for i, p in enumerate(pts):
            a = np.array(pts[max(0, i-1)], float); z = np.array(pts[min(len(pts)-1, i+1)], float); t = (z-a)/max(1e-9, np.linalg.norm(z-a)); u = np.cross(t, (0, 1, 0) if abs(t[1]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(t, u); rings.append([tuple(np.array(p)+r*(math.cos(k*2*math.pi/n)*u+math.sin(k*2*math.pi/n)*w)) for k in range(n)])
        for a, z in zip(rings, rings[1:]):
            for k in range(n): b.quad([a[k], a[(k+1) % n], z[(k+1) % n], z[k]], c, ro, me, em, sm=1)
    def disc(b, x, y, z, r, c, ro=.6, me=0, n=20, em=0, r0=0):
        for k in range(n):
            a = k*2*math.pi/n; e = (k+1)*2*math.pi/n; P = lambda q, t: (x+q*math.cos(t), y, z+q*math.sin(t)); b.quad([P(r0, a), P(r, a), P(r, e), P(r0, e)] if r0 else [(x, y, z), P(r, a), P(r, e)], c, ro, me, em)
    def ball(b, x, y, z, rx, ry, rz, c, ro=.7, n=12, m=7, em=0):
        P = lambda i, j: (x+rx*math.sin(math.pi*j/m)*math.cos(2*math.pi*i/n), y+ry*math.sin(math.pi*j/m)*math.sin(2*math.pi*i/n), z+rz*math.cos(math.pi*j/m))
        for j in range(m):
            for i in range(n): b.quad([P(i, j+1), P(i+1, j+1), P(i+1, j), P(i, j)], c, ro, 0, em, sm=1)
    def hole(b, x0, x1, z0, z1, hs, dep, c, ro=.8, y=0, rc=None):
        """구멍 뚫린 벽. hs=[(x0,x1,z0,z1)] 서로 겹치지 않는 창 구멍"""
        b.wall = 1; xs = sorted({x0, x1, *[h[0] for h in hs], *[h[1] for h in hs]}); zs = sorted({z0, z1, *[h[2] for h in hs], *[h[3] for h in hs]})
        for a, e in zip(xs, xs[1:]):
            for s, t in zip(zs, zs[1:]):
                mxx = (a+e)/2; mz = (s+t)/2
                if not any(h[0] < mxx < h[1] and h[2] < mz < h[3] for h in hs): b.quad([(a, y, s), (e, y, s), (e, y, t), (a, y, t)], c, ro)
        b.wall = 0
        for h in hs:
            a, e, s, t = h; d = y+dep; k = rc or c
            b.quad([(a, y, s), (a, d, s), (a, d, t), (a, y, t)], k, ro); b.quad([(e, d, s), (e, y, s), (e, y, t), (e, d, t)], k, ro); b.quad([(a, y, t), (a, d, t), (e, d, t), (e, y, t)], k, ro); b.quad([(a, d, s), (a, y, s), (e, y, s), (e, d, s)], k, ro)
    # ---- 창 안쪽
    def room(b, x0, x1, z0, z1, y, kind=None, dep=2.2, wallc=None, z_floor=None, plan=False):
        r = b.r; b.glass = 1; wc = wallc or r.choice([(.42, .40, .36), (.34, .34, .33), (.50, .47, .40), (.28, .30, .31)]); a = x0-.5; e = x1+.5; s = (z_floor if z_floor is not None else z0-.7); t = z1+.35; Y = y+dep
        b.quad([(a, Y, s), (e, Y, s), (e, Y, t), (a, Y, t)], wc); (None if plan else (b.quad([(a, Y, s), (a, y, s), (a, y, t), (a, Y, t)][::-1], wc), b.quad([(e, y, s), (e, Y, s), (e, Y, t), (e, y, t)][::-1], wc))); b.quad([(a, y, s), (e, y, s), (e, Y, s), (a, Y, s)], (.16, .13, .10)); b.quad([(a, Y, t), (e, Y, t), (e, y, t), (a, y, t)], (.62, .62, .60)); w = x1-x0; h = z1-z0
        kind = kind or r.choice(['sheer', 'blind', 'roll', 'open', 'open', 'half', 'dark'])
        def cloth(p, q, u, v, c, am=.028, step=.016):
            n = max(3, int((q-p)/step)); ph = r.random()*9; f = r.uniform(55, 80); Yk = lambda k: y+.07+am*math.sin(f*(p+(q-p)*k/n)+ph+.8*math.sin(k*.21))
            for k in range(n): b.quad([(p+(q-p)*k/n, Yk(k), u), (p+(q-p)*(k+1)/n, Yk(k+1), u), (p+(q-p)*(k+1)/n, Yk(k+1), v), (p+(q-p)*k/n, Yk(k), v)], c)
        white = r.choice([(.74, .72, .66), (.68, .66, .60), (.60, .62, .62), (.66, .56, .44), (.42, .50, .48), (.55, .40, .36)])
        if kind == 'sheer': cloth(x0-.02, x1+.02, z0-.05, z1+.02, white)
        elif kind == 'half': q = r.uniform(.2, .45)*w; cloth(x0-.02, x0+q, z0-.05, z1+.02, white); (cloth(x1-r.uniform(.15, .4)*w, x1+.02, z0-.05, z1+.02, white) if r.random() < .7 else None)
        elif kind == 'blind':
            b0 = z1-h*r.choice([1, 1, .75, .55, .35]); n = max(2, int((z1-b0)/.045)); tl = r.uniform(.006, .02)
            for k in range(n): z = b0+(z1-b0)*k/n; b.quad([(x0, y+.05-tl*.3, z), (x1, y+.05-tl*.3, z), (x1, y+.05+tl, z+.041), (x0, y+.05+tl, z+.041)], white)
        elif kind == 'roll': b0 = z1-h*r.uniform(.25, 1); b.quad([(x0, y+.05, b0), (x1, y+.05, b0), (x1, y+.05, z1), (x0, y+.05, z1)], white); b.box(x0, x1, y+.04, y+.06, b0-.02, b0, mx(white, (0, 0, 0), .3))
        elif kind == 'stuff':
            x = x0+.05
            while x < x1-.15: bw = r.uniform(.12, .42); bh = r.uniform(.12, .55)*min(1, h/1.4); b.box(x, min(x+bw, x1), y+.06, y+.32, z0, z0+bh, r.choice([(.36, .24, .13), (.40, .28, .16), (.52, .50, .46), (.10, .22, .34), (.34, .08, .06), (.22, .30, .16), (.62, .60, .55)])); x += bw+r.uniform(.01, .2)
        elif kind == 'plant':
            for _ in range(r.randint(2, 4)): x = r.uniform(x0+.1, x1-.1); b.box(x-.08, x+.08, y+.10, y+.26, z0, z0+.15, (.30, .13, .08)); [b.ball(x+r.gauss(0, .07), y+.18+r.gauss(0, .04), z0+.22+abs(r.gauss(0, .13)), .07, .05, .07, (.07, .15, .05), n=6, m=4) for _ in range(9)]
        elif kind == 'laundry':
            for k in range(int(w/.32)): x = x0+.1+k*.32; b.quad([(x, y+.4, z1-.15-r.uniform(.5, .9)), (x+.26, y+.4, z1-.15-r.uniform(.5, .9)), (x+.26, y+.4, z1-.15), (x, y+.4, z1-.15)], r.choice([(.7, .7, .68), (.12, .18, .32), (.5, .14, .14), (.6, .5, .4), (.2, .2, .22)]))
        elif kind == 'film': cf = r.choice([(.10, .20, .42), (.42, .07, .06), (.62, .60, .56), (.08, .26, .16), (.50, .34, .05)]); zf = z0+h*r.choice([1, .55, .4]); b.quad([(x0, y+.004, z0), (x1, y+.004, z0), (x1, y+.004, zf), (x0, y+.004, zf)], cf)
        if kind in ('open', 'half', 'stuff', 'plant') and r.random() < .6:   # 방 안의 가구와 등
            b.box(x0+w*r.uniform(0, .6), x0+w*r.uniform(.65, 1.1), Y-.5, Y, s, s+r.uniform(1.2, 2.2), r.choice([(.20, .13, .08), (.45, .44, .42), (.10, .10, .11)])); b.box(x0+w*.3, x0+w*.7, y+.8, y+1.1, t-.05, t-.01, (.9, .9, .86))
        b.glass = 0
    def win(b, x0, x1, z0, z1, y, fc=(.50, .51, .52), fw=.05, nx=2, nz=(), kinds=None, slide=True, me=.6, ro=.4, dep=2.2, opened=.12, z_floor=None, rk=None, mw=None):
        """창틀과 유리. nx 짝 미서기창, nz 는 가로대 높이 비율"""
        r = b.r; F = lambda *q: b.box(*q, fc, ro, me); w = x1-x0; h = z1-z0; mw = mw or fw*.9
        F(x0, x1, y-.04, y+.10, z1-fw, z1); F(x0, x1, y-.05, y+.10, z0, z0+fw); F(x0, x0+fw, y-.04, y+.10, z0, z1); F(x1-fw, x1, y-.04, y+.10, z0, z1)
        for q in nz: z = z0+h*q; F(x0, x1, y-.03, y+.08, z-mw/2, z+mw/2)
        sw = (w-2*fw)/nx; op = r.randrange(nx) if (slide and nx > 1 and r.random() < opened) else -1
        for k in range(nx):
            a = x0+fw+sw*k; e = a+sw; yy = y+(.0 if k % 2 else .035) if slide else y; tz = z0+h*nz[-1] if nz and slide else z1-fw
            if k == op: s = r.uniform(.4, .85)*sw*(1 if k == 0 else -1); a += s; e += s
            m = .038 if slide else mw*.5
            F(a, a+m, yy, yy+.03, z0+fw, tz); F(e-m, e, yy, yy+.03, z0+fw, tz)
            if slide: F(a, e, yy, yy+.03, z0+fw, z0+fw+m*1.2); F(a, e, yy, yy+.03, tz-m, tz); b.box(a+m*.2, a+m*.7, yy-.012, yy, z0+h*.42, z0+h*.42+.09, (.12, .12, .12))
        b.room(x0+fw*.5, x1-fw*.5, z0+fw*.5, z1-fw*.5, y+.10, r.choice(kinds) if kinds else None, dep, z_floor=z_floor, wallc=rk)
    # ---- 벽에 붙는 것
    def aircon(b, x, z, y=0, w=.80, h=.56, d=.30, c=None, rack=True, hose=None):
        r = b.r; c = c or r.choice([(.62, .61, .56), (.55, .54, .49), (.60, .60, .58), (.50, .47, .40)]); Y = y-d-.07; b.box(x, x+w, Y, y-.07, z, z+h, c, .55); R_ = h*.42; cx = x+w*.40; cz = z+h*.5
        b.disc(cx, Y-.002, cz, R_, (.055, .055, .055)); b.disc(cx, Y-.012, cz, R_*1.05, mx(c, (0, 0, 0), .2), r0=R_*.95, n=28); b.disc(cx, Y-.016, cz, R_*.24, mx(c, (0, 0, 0), .1))
        for q in (.42, .58, .74, .88): b.disc(cx, Y-.014, cz, R_*q+.004, mx(c, (0, 0, 0), .25), r0=R_*q-.004, n=24)
        for k in range(4): t = k*math.pi/4+.3; b.tube([(cx-R_*math.cos(t), Y-.016, cz-R_*math.sin(t)), (cx+R_*math.cos(t), Y-.016, cz+R_*math.sin(t))], .004, mx(c, (0, 0, 0), .25), n=4)
        for k in range(3): t = k*2.094+r.random(); b.quad([(cx, Y+.03, cz), (cx+R_*.8*math.cos(t), Y+.03, cz+R_*.8*math.sin(t)), (cx+R_*.8*math.cos(t+.7), Y+.05, cz+R_*.8*math.sin(t+.7))], (.12, .12, .12))
        for k in range(6): b.box(x+w*.80, x+w*.95, Y-.006, Y, z+h*(.18+.05*k), z+h*(.20+.05*k), mx(c, (0, 0, 0), .5))
        b.box(x+w*.80, x+w*.95, Y-.004, Y, z+h*.66, z+h*.80, r.choice([(.08, .16, .34), (.30, .05, .05), (.5, .5, .5)]))
        if rack:
            k = (.36, .35, .34)
            for u in (x+.06, x+w-.09): b.box(u, u+.03, Y-.05, y, z-.04, z, k, .5, .6); b.tube([(u+.015, Y+.02, z-.03), (u+.015, y, z-.32)], .012, k, .5, .6, 5)
            b.box(x-.03, x+w+.03, Y-.06, Y-.03, z-.04, z-.005, k, .5, .6)
        X = x+w-.05; b.tube([(X, y-.12, z+.12), (X+.10, y-.09, z+.10), (X+.13, y-.05, z+.3), (X+.13, y-.04, z+(hose or .75))], .026, (.60, .58, .52), .7, 0, 7)
    def pipe(b, x, z0, z1, y=-.07, r=.045, c=(.52, .51, .48), me=0, joint=1.6):
        b.tube([(x, y, z0), (x, y, z1)], r, c, .55, me, 10); z = z0+b.r.uniform(.3, .9)
        while z < z1: b.tube([(x, y, z), (x, y, z+.07)], r*1.22, mx(c, (0, 0, 0), .1), .55, me, 10); b.box(x-r*1.8, x+r*1.8, y-.01, 0, z+.16, z+.185, (.35, .34, .33), .5, .5); z += joint
    def rail(b, x0, x1, z0, h, y, c=(.62, .62, .62), step=.115, me=.9, ro=.3, d=.0):
        b.tube([(x0, y, z0+h), (x1, y, z0+h)], .022, c, ro, me, 8); b.tube([(x0, y, z0+.06), (x1, y, z0+.06)], .014, c, ro, me, 6); n = int((x1-x0)/step)
        for k in range(n+1): x = x0+(x1-x0)*k/n; b.tube([(x, y, z0+.06), (x, y, z0+h)], .0085 if k % 6 else .017, c, ro, me, 6)
        if d: [b.tube([(x, y, z0+zz), (x, y+d, z0+zz)], .014, c, ro, me, 6) for x in (x0, x1) for zz in (.08, h)]
    def cable(b, x0, z0, x1, z1, y=-.05, sag=.1, r=.007, c=(.03, .03, .03)): b.tube([(x0+(x1-x0)*t/10, y, z0+(z1-z0)*t/10-sag*4*(t/10)*(1-t/10)) for t in range(11)], r, c, .6, 0, 4)

# ================================================================ 외벽 12종. 칸마다 (x, z) 왼쪽 아래가 원점
OFFICE = ['open', 'open', 'blind', 'blind', 'roll', 'roll', 'dark']
def f0(b, i, j, w, h, tint=(.42, .43, .45), span=(.085, .115, .135), kinds=OFFICE):
    m = .035; al = tint
    b.quad([(0, .02, 0), (w, .02, 0), (w, .02, .86), (0, .02, .86)], mx(span, (0, 0, 0), b.r.uniform(0, .18)), .10); b.quad([(0, .02, 3.22), (w, .02, 3.22), (w, .02, h), (0, .02, h)], mx(span, (0, 0, 0), b.r.uniform(0, .18)), .10)
    b.room(0, w, .86, 3.22, .06, b.r.choice(kinds), 4.5, wallc=(.24, .24, .235), z_floor=.10, plan=True); b.glass = 1; b.box(w*.2, w*.8, 1.2, 1.5, 3.50, 3.55, (.95, .95, .92)); b.box(w*.2, w*.8, 2.6, 2.9, 3.50, 3.55, (.95, .95, .92)); (b.box(w*.1, w*.1+.6, 2.6, 3.2, .10, 3.6, (.20, .20, .19)) if (i+j*2) % 5 == 0 else None); (b.box(w*b.r.uniform(0, .4), w*b.r.uniform(.6, 1), .5, 1.2, .1, b.r.uniform(1.1, 1.5), b.r.choice([(.10, .08, .06), (.13, .13, .13), (.05, .06, .08)])) if b.r.random() < .5 else None); b.glass = 0; b.box(-m, m, -.13, .05, 0, h, al, .38, .8, skip='ktb'); 
    for z, q in ((.86, .035), (3.22, .035), (0, .02)): b.box(m, w-m, -.045, .05, z-q, z+q, al, .38, .8)
    if b.r.random() < .16: a = .07; b.box(a, w-a, -.055, .0, .93, .97, al, .38, .8); b.box(a, w-a, -.055, .0, 1.72, 1.76, al, .38, .8); b.box(a, a+.04, -.055, 0, .93, 1.76, al, .38, .8); b.box(w-a-.04, w-a, -.055, 0, .93, 1.76, al, .38, .8)
def f11(b, i, j, w, h): f0(b, i, j, w, h, (.085, .060, .040), (.030, .021, .015), ['open', 'blind', 'roll', 'dark', 'half'])
def f1(b, i, j, w, h):
    c = (.50, .475, .43); X0 = .78; X1 = w-.78; Z0 = .92; Z1 = 3.0; b.hole(0, w, 0, h, [(X0, X1, Z0, Z1)], .34, c); b.wall = 1; b.box(-.24, .24, -.12, 0, 0, h, c, .8, skip='ktb'); b.wall = 0; b.box(X0-.10, X1+.10, -.10, .30, Z0-.13, Z0, mx(c, (1, 1, 1), .10), .75); b.box(X0-.05, X1+.05, -.05, .0, Z1, Z1+.16, mx(c, (1, 1, 1), .06), .75)
    b.win(X0, X1, Z0, Z1, .30, (.10, .10, .105), .055, 3, (.30,), ['blind', 'blind', 'roll', 'open', 'dark', 'sheer'], False, .5, .45); b.wall = 1; b.box(0, w, -.05, 0, h-.24, h-.06, c, .8, skip='klr'); b.wall = 0
def f2(b, i, j, w, h):
    c = (.27, .105, .070); Z0 = 1.02; Z1 = 2.72; b.hole(0, w, 0, h, [(0, w, Z0, Z1)], .16, c); b.box(0, w, -.05, .16, Z0-.07, Z0, (.42, .41, .39), .6, .3, skip='klr'); b.box(0, w, -.03, .0, Z1, Z1+.05, (.38, .37, .36), .6, .3, skip='klr'); sw = w/4
    for k in range(4): b.win(k*sw+.01, (k+1)*sw-.01, Z0, Z1, .10, (.46, .46, .47), .042, 1, (.68,), OFFICE+['half', 'stuff'], False, .7, .4, 2.6)
    if b.r.random() < .30: b.aircon(b.r.uniform(.4, 2.6), .28)
    if i == 2: b.pipe(.10, 0, h, c=(.30, .22, .19))
def f3(b, i, j, w, h):
    r = b.r; c = (.46, .44, .37); X0 = .34; X1 = w-.34; Z0 = .98; Z1 = 2.72; b.hole(0, w, 0, h, [(X0, X1, Z0, Z1)], .13, c); b.box(X0-.07, X1+.07, -.07, .12, Z0-.07, Z0, (.44, .43, .40), .8); b.wall = 0; b.box(0, w, -.09, 0, h-.26, h-.10, (.40, .385, .35), .85, skip='klr')
    b.win(X0, X1, Z0, Z1, .08, r.choice([(.50, .50, .50), (.42, .42, .43), (.30, .24, .18)]), .045, r.choice([2, 3, 4]), (.72,) if r.random() < .6 else (), ['film', 'film', 'stuff', 'half', 'blind', 'sheer', 'open', 'plant'], True, .7, .42, opened=.25)
    if r.random() < .50: b.aircon(r.uniform(.3, w-1.3), r.choice([.22, .26, .30]), hose=r.uniform(.6, .9))
    if r.random() < .16: b.aircon(X0+.1, Z0+.02, y=-.05, w=.72, h=.50)
    if r.random() < .30: b.rail(X0-.03, X1+.03, Z0-.02, .55, -.14, (.40, .40, .40), .14, .6, .5, .14)
    if r.random() < .35: x = r.uniform(.1, .22); b.disc(x+.02, -.06, Z1-.2, .10, (.30, .30, .30), r0=.075); b.disc(x+.02, -.04, Z1-.2, .08, (.06, .06, .06))
    if i == 1: b.pipe(.06, 0, h, c=(.44, .42, .37)); b.pipe(.20, 0, h, r=.022, c=(.40, .38, .33))
    if i == 3: b.pipe(w-.10, 0, h, r=.030, c=(.36, .35, .33))
    b.cable(0, h-.45, w, h-.45, sag=[.10, .16, .07, .13][j], y=-.11); b.cable(0, h-.36, w, h-.36, sag=.06, y=-.10, r=.010)
def f4(b, i, j, w, h):
    r = b.r; c = (.56, .52, .42); k = (i*7+j*3) % 5
    hs = [[(.45, 2.55, .95, 2.45)], [(.35, 1.45, 1.0, 2.3), (1.95, 2.85, 1.35, 2.25)], [(.7, 2.3, .8, 2.5)], [(.4, 2.8, 1.05, 2.35)], [(.5, 1.3, .95, 2.4), (1.75, 2.65, .95, 2.4)]][k]
    b.hole(0, w, 0, h, hs, .15, c, .9)
    for a, e, s, t in hs:
        b.box(a-.06, e+.06, -.06, .12, s-.08, s, (.46, .44, .40), .85); (b.box(a-.12, e+.12, -.32, 0, t+.10, t+.16, (.42, .40, .37), .85) if r.random() < .45 else None); col = r.choice([(.48, .48, .48), (.62, .62, .60), (.28, .19, .12), (.24, .30, .34)]); b.win(a, e, s, t, .09, col, .05, 2 if e-a > 1 else 1, (.70,) if r.random() < .5 else (), ['half', 'sheer', 'stuff', 'blind', 'open', 'film', 'dark', 'plant'], True, .5 if col[0] < .6 else 0, .5, opened=.3)
        if r.random() < .34: b.rail(a-.02, e+.02, s-.02, t-s+.04, -.05, (.34, .33, .31), .13, .5, .6, .06)
    if r.random() < .5: b.aircon(r.uniform(.2, w-1.1), .18)
    if i in (0, 2): b.pipe(.10 if i == 0 else w-.16, 0, h, r=.05, c=(.40, .36, .30) if i else (.50, .47, .39))
    if i == 3: b.pipe(.16, 0, h, r=.018, c=(.50, .37, .08)); b.box(.08, .30, -.16, -.02, 1.3, 1.62, (.46, .45, .42), .6)
    b.box(0, w, -.055, 0, h-.16, h-.04, (.48, .45, .38), .9, skip='klr'); b.cable(0, h-.30, w, h-.30, sag=.12, y=-.06); b.cable(0, .5+.1*(j % 2), w, .5+.1*(j % 2), sag=.05, y=-.03, r=.006)
def f5(b, i, j, w, h):
    c = (.44, .45, .46); X0 = .30; X1 = w-.30; Z0 = .55; Z1 = 3.18; b.hole(0, w, 0, h, [(X0, X1, Z0, Z1)], .22, c, .42, rc=(.10, .10, .11)); b.win(X0, X1, Z0, Z1, .16, (.045, .046, .05), .05, 3, (.24,), ['open', 'roll', 'blind', 'open', 'half', 'dark'], False, .6, .4, 3.0, rk=(.44, .42, .38))
    for x in (.0, X0-.012, X1): b.box(x, x+.012, -.012, .0, 0, h, (.10, .10, .10), .6)
    b.box(X0, X1, -.06, .16, Z0-.03, Z0, (.30, .30, .31), .4, .8)
    if (i+j) % 3 == 0: [b.box(X0+(X1-X0)*k/11, X0+(X1-X0)*k/11+.035, -.10, .02, Z0, Z1, (.36, .26, .17), .5) for k in range(8, 12)]
def f6(b, i, j, w, h):
    r = b.r; c = (.33, .125, .080); big = i % 2 == 0
    hs = [(.42, 2.98, .92, 2.42)] if big else [(.40, 1.70, 1.02, 2.32), (2.25, 2.85, 1.55, 2.25)]; b.hole(0, w, 0, h, hs, .16, c, .88); b.box(0, w, -.035, 0, h-.17, h, (.47, .45, .41), .85, skip='klr')
    for a, e, s, t in hs:
        b.box(a-.08, e+.08, -.07, .12, s-.09, s, (.50, .48, .44), .8); b.box(a-.06, e+.06, -.03, 0, t, t+.12, (.48, .46, .42), .85); b.win(a, e, s, t, .09, (.74, .74, .72), .055, 2 if e-a > 1 else 1, (), ['sheer', 'half', 'blind', 'open', 'plant', 'laundry', 'stuff'] if e-a > 1 else ['dark', 'roll', 'film'], True, 0, .45, opened=.22)
        if e-a > 1: b.rail(a-.05, e+.05, s-.05, .62 if big else .50, -.20, step=.12, d=.20)
    if big and r.random() < .5: b.aircon(r.uniform(.5, 2.0), .16)
    if not big: b.disc(2.05, -.05, 2.38, .075, (.60, .60, .60), r0=.05, me=.8); b.disc(2.05, -.03, 2.38, .055, (.05, .05, .05)); b.pipe(1.98, 0, h, r=.018, c=(.52, .38, .07)); b.pipe(w-.10, 0, h, r=.05, c=(.44, .42, .38))
    b.cable(0, h-.28, w, h-.28, sag=.05, y=-.04)
def f7(b, i, j, w, h):
    r = b.r; c = (.56, .50, .39); big = i % 2 == 1
    hs = [(.36, 2.84, .86, 2.40)] if big else [(.55, 2.05, 1.0, 2.35)]; b.hole(0, w, 0, h, hs, .15, c, .55)
    for a, e, s, t in hs:
        b.box(a-.09, e+.09, -.05, .10, s-.07, s, (.44, .42, .38), .7); b.win(a, e, s, t, .08, (.72, .72, .71) if big else (.20, .15, .11), .055, 2, (), ['sheer', 'half', 'blind', 'open', 'plant', 'laundry', 'roll'], True, 0, .45, opened=.2)
        if big: b.box(a-.10, e+.10, -.34, -.02, s-.18, s-.09, (.50, .47, .41), .8); b.rail(a-.06, e+.06, s-.10, .74, -.31, (.16, .16, .17), .12, .5, .5, .30)
    if big and r.random() < .55: b.aircon(r.uniform(.5, 1.7), .68, y=-.04, h=.54)
    if not big: b.pipe(2.62, 0, h, r=.018, c=(.52, .38, .07)); b.pipe(2.86, 0, h, r=.045, c=(.60, .57, .49)); (b.aircon(.7, .22) if r.random() < .5 else None)
    b.box(0, w, -.03, 0, h-.10, h, (.42, .39, .33), .7, skip='klr')
def f8(b, i, j, w, h):
    r = b.r; c = (.66, .64, .58); Z0 = 1.08; Z1 = 2.62; b.hole(0, w, 0, h, [(.10, w-.10, Z0, Z1)], .10, c, .85); b.box(0, w, -.09, 0, h-.17, h, (.70, .68, .63), .85, skip='klr'); b.box(0, w, -.04, 0, .10, .16, (.60, .58, .53), .85, skip='klr'); b.box(-.10, .10, -.13, 0, 0, h, (.62, .60, .55), .85, skip='ktb')
    b.win(.10, w-.10, Z0, Z1, .05, (.70, .70, .69) if (i*3+j) % 4 else (.44, .44, .44), .05, 4, (), ['laundry', 'plant', 'stuff', 'sheer', 'open', 'half', 'blind', 'open'], True, .2, .45, 1.5, opened=.28); b.tube([(.12, -.03, Z0+.34), (w-.12, -.03, Z0+.34)], .015, (.6, .6, .6), .3, .9, 6)
    if r.random() < .30: b.aircon(r.uniform(.3, 2.6), .30, y=-.02, h=.52)
    if i % 2 == 0: b.pipe(.17, 0, h, r=.04, c=(.62, .60, .55), y=-.10)
def f9(b, i, j, w, h):
    r = b.r; c = (.64, .625, .57); hs = [[(.55, 1.75, 1.05, 2.30), (2.55, 3.10, 1.50, 2.20)], [(.70, 2.20, 1.00, 2.30)], [(.60, 1.15, 1.50, 2.20), (1.95, 3.15, 1.05, 2.30)], [(1.10, 2.70, .95, 2.30)]][i]; b.hole(0, w, 0, h, hs, .14, c, .88)
    for a, e, s, t in hs: b.box(a-.05, e+.05, -.04, .10, s-.06, s, (.58, .56, .51), .85); b.win(a, e, s, t, .08, (.70, .70, .69), .05, 2 if e-a > .8 else 1, (), ['sheer', 'half', 'blind', 'open', 'roll', 'stuff', 'dark'], True, .1, .45, opened=.2); (b.rail(a, e, s, .42, -.05, (.42, .42, .42), .13, .7, .4, .05) if e-a > .8 and r.random() < .5 else None)
    if i in (1, 3) and r.random() < .6: b.aircon(r.uniform(.8, 1.9), .24)
    if i == 0: b.pipe(2.15, 0, h, r=.02, c=(.56, .42, .10)); b.pipe(2.30, 0, h, r=.05, c=(.60, .585, .53))
    if i == 2: b.pipe(1.55, 0, h, r=.05, c=(.60, .585, .53)); b.pipe(1.40, 0, h, r=.018, c=(.56, .42, .10)); [b.box(1.38, 1.62, -.10, 0, z, z+.02, (.4, .4, .4), .5) for z in (.6, 1.9)]
    b.wall = 0; b.box(0, w, -.004, .0, h-.035, h, (.36, .35, .32), .9, skip='klr')
def f10(b, i, j, w, h):
    c = (.62, .61, .58); X0 = .22; X1 = 2.28; Z0 = .52; Z1 = 2.72; b.hole(0, w, 0, h, [(X0, X1, Z0, Z1), (2.44, 2.98, Z0, Z1)], .30, c, .6, rc=(.40, .39, .37)); b.win(X0, X1, Z0, Z1, .24, (.12, .12, .125), .05, 2, (.26,), ['sheer', 'sheer', 'half', 'roll', 'open', 'blind'], False, .5, .45, 2.6, rk=(.50, .44, .36))
    n = 24; [b.box(2.44, 2.98, .06, .10, Z0+(Z1-Z0)*k/n, Z0+(Z1-Z0)*(k+.55)/n, (.20, .20, .205), .5, .6) for k in range(n)]; b.quad([(2.44, .16, Z0), (2.98, .16, Z0), (2.98, .16, Z1), (2.44, .16, Z1)], (.03, .03, .03)); b.box(X0-.02, X1+.02, -.03, .24, Z0-.05, Z0, (.52, .51, .49), .6)
    for x in (0,): b.box(x-.008, x+.008, -.002, 0, 0, h, (.14, .14, .14), .7, skip='k')
FAC = [f0, f1, f2, f3, f4, f5, f6, f7, f8, f9, f10, f11]
GT = {0: ((.25, .345, .40), (.012, .020, .026)), 11: ((.17, .125, .082), (.013, .009, .006))}   # 유리 투과색, 바탕색

# ================================================================ 렌더
def scene(up=1.22, mid=1.0, dn=.55):
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices: d.use = d.type == 'METAL'
    c = S.cycles; c.device = 'GPU'; c.samples = 64; c.use_denoising = True; c.max_bounces = 5; c.diffuse_bounces = 5; c.use_adaptive_sampling = False; c.caustics_reflective = False; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.4
    w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N = nt.nodes.new; o = N('ShaderNodeOutputWorld'); bg = N('ShaderNodeBackground'); tc = N('ShaderNodeTexCoord'); sx = N('ShaderNodeSeparateXYZ'); cr = N('ShaderNodeValToRGB'); mr = N('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1; e = cr.color_ramp.elements; e[0].color = (dn, dn*.98, dn*.95, 1); e[1].color = (up*.98, up, up*1.03, 1); m = cr.color_ramp.elements.new(.5); m.color = (mid, mid, mid, 1)
    L = nt.links.new; L(tc.outputs['Generated'], sx.inputs[0]); L(sx.outputs['Z'], mr.inputs['Value']); L(mr.outputs[0], cr.inputs['Fac']); L(cr.outputs['Color'], bg.inputs['Color']); L(bg.outputs[0], o.inputs['Surface']); return S
def material(img=None, alpha=False):
    m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; o = N('ShaderNodeOutputMaterial'); d = N('ShaderNodeBsdfDiffuse'); em = N('ShaderNodeEmission'); ad = N('ShaderNodeAddShader')
    a = N('ShaderNodeAttribute'); a.attribute_name = 'Col'; t = N('ShaderNodeAttribute'); t.attribute_name = 'Dat'; e = N('ShaderNodeAttribute'); e.attribute_name = 'Em'; col = a.outputs['Color']
    if img: ti = N('ShaderNodeTexImage'); ti.image = img; ti.interpolation = 'Linear'; mm = N('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs['Factor'].default_value = 1; L(ti.outputs['Color'], mm.inputs[6]); L(col, mm.inputs[7]); col = mm.outputs[2]
    L(col, d.inputs['Color']); L(col, em.inputs['Color']); L(e.outputs['Fac'], em.inputs['Strength']); L(d.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); L(ad.outputs[0], o.inputs['Surface'])
    if alpha: tr = N('ShaderNodeBsdfTransparent'); ms = N('ShaderNodeMixShader'); L(ti.outputs['Alpha'], ms.inputs[0]); L(tr.outputs[0], ms.inputs[1]); L(ad.outputs[0], ms.inputs[2]); L(ms.outputs[0], o.inputs['Surface'])
    A = N('ShaderNodeOutputAOV'); A.aov_name = 'dat'; L(t.outputs['Color'], A.inputs['Color']); A2 = N('ShaderNodeOutputAOV'); A2.aov_name = 'wal'; L(t.outputs['Alpha'], A2.inputs['Value']); A3 = N('ShaderNodeOutputAOV'); A3.aov_name = 'emi'; L(e.outputs['Fac'], A3.inputs['Value']); return m
def mesh(b, name, mat):
    me = bpy.data.meshes.new(name); me.from_pydata(b.v, [], b.f); nf = len(b.f); at = me.attributes.new('Col', 'FLOAT_COLOR', 'FACE'); c = np.ones((nf, 4), np.float32); c[:, :3] = b.c; at.data.foreach_set('color', c.ravel()); at = me.attributes.new('Dat', 'FLOAT_COLOR', 'FACE'); at.data.foreach_set('color', np.array(b.d, np.float32).ravel()); at = me.attributes.new('Em', 'FLOAT', 'FACE'); at.data.foreach_set('value', np.array(b.e, np.float32)); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.array(b.uv, np.float32).ravel()); me.materials.append(mat); me.update(); return me
def shoot(S, W, H, rx, ry, path, samples=64):
    cam = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', cam); S.collection.objects.link(o); S.camera = o; cam.type = 'ORTHO'; cam.sensor_fit = 'HORIZONTAL'; cam.ortho_scale = W; o.location = (W/2, -30, H/2); o.rotation_euler = (math.pi/2, 0, 0); cam.clip_end = 100
    # Blender 5.1 은 화소 비율이 1이 아니면 여러 층 EXR 을 쓰지 못한다. 정사각 화소로 그린 뒤 크기를 맞춘다
    R = S.render; a = max(rx, rx*.78*max(1, H/W*rx/ry)) if H/W*rx/ry < 1.3 else rx*.80; R.resolution_x = int(a); R.resolution_y = round(int(a)*H/W); R.resolution_percentage = 100; V = S.view_layers[0]; V.use_pass_normal = True; V.use_pass_combined = True; S.cycles.samples = samples
    for n, t in (('dat', 'COLOR'), ('wal', 'VALUE'), ('emi', 'VALUE')): a = V.aovs.add(); a.name = n; a.type = t
    I = R.image_settings
    try: I.media_type = 'MULTI_LAYER_IMAGE'
    except Exception: pass
    I.file_format = 'OPEN_EXR_MULTILAYER'; I.color_depth = '16'; R.filepath = path; bpy.ops.render.render(write_still=True); return [fit(q, rx, ry) for q in read(path)]
def fit(a, w, h):
    def M(n, m):
        s = max(1, n/m); x = (np.arange(m)+.5)*n/m-.5; k = np.maximum(0, 1-np.abs(np.arange(n)[None]-x[:, None])/s); return (k/k.sum(1, keepdims=True)).astype(np.float32)
    d = a.ndim; a = (a if d == 3 else a[..., None]).astype(np.float32); a = np.tensordot(M(a.shape[0], h), a, (1, 0)) if a.shape[0] != h else a; a = np.swapaxes(np.tensordot(M(a.shape[1], w), a, (1, 1)), 0, 1) if a.shape[1] != w else a; return a if d == 3 else a[..., 0]
def read(path):
    i = oiio.ImageInput.open(path); D = {}; k = 0
    while i.seek_subimage(k, 0):
        s = i.spec(); a = i.read_image(k, 0, 0, s.nchannels, 'float'); a = np.asarray(a).reshape(s.height, s.width, s.nchannels)
        for n, c in enumerate(s.channelnames): D[c] = a[:, :, n]
        k += 1
    i.close(); g = lambda key, ch: np.stack([next(D[c] for c in D if ('.'+key+'.' in '.'+c or c.endswith(key+'.'+q)) and c.endswith('.'+q)) for q in ch], -1)
    return g('Combined', 'RGB'), g('Normal', 'XYZ'), g('dat', 'RGB'), next(D[c] for c in D if '.wal.' in c or c.endswith('wal')), next(D[c] for c in D if '.emi.' in c or c.endswith('emi'))

# ================================================================ numpy 무늬
def pn(h, w, beta, seed, ax=1.0, ay=1.0, lo=0, hi=1e9):
    """사방 이어지는 잡음 (평균 0, 표준편차 1). ax, ay 가 작을수록 그 방향으로 길게 늘어난다"""
    r = np.random.default_rng(seed); f = np.fft.rfft2(r.standard_normal((h, w))); q = np.hypot(np.fft.fftfreq(h)[:, None]*h/ay*min(ax, ay), np.fft.rfftfreq(w)[None]*w/ax*min(ax, ay)); q[0, 0] = 1; g = q**(-beta); g[(q < lo) | (q > hi)] = 0; g[0, 0] = 0; a = np.fft.irfft2(f*g, s=(h, w)); return ((a-a.mean())/(a.std()+1e-9)).astype(np.float32)
def sm(a, e0, e1): t = np.clip((a-e0)/(e1-e0), 0, 1); return t*t*(3-2*t)
def dn2(a): return (a[0::2, 0::2]+a[1::2, 0::2]+a[0::2, 1::2]+a[1::2, 1::2])/4
def slope(h, W, H): return -(np.roll(h, -1, 1)-np.roll(h, 1, 1))/(2*W/h.shape[1]), (np.roll(h, -1, 0)-np.roll(h, 1, 0))/(2*H/h.shape[0])   # 오른쪽 +, 위쪽 +
def blocks(W, H, bw, bh, gap, seed, off=.5, n=2048, tint=.10, depth=.004, rough_h=.0006, odd=.03, lin=(.55, .53, .50), ctint=.02, wob=0, oddk=(.66, 1.25)):
    """벽돌·타일. 색 배율 (n,n,3), 높이(m) 를 돌려준다"""
    nb = max(1, round(W/bw)); nr = max(1, round(H/bh)); nr += nr % 2 if off else 0; bw = W/nb; bh = H/nr; y, x = np.mgrid[0:n, 0:n].astype(np.float32); x = (x+.5)/n*W; y = (y+.5)/n*H
    if wob: x += pn(n, n, 1.6, seed+5)*wob; y += pn(n, n, 1.6, seed+6)*wob
    r = np.floor(y/bh).astype(int); u = x/bw+off*(r % 2); c = np.floor(u).astype(int) % nb; r %= nr; dx = np.minimum(u % 1, 1-u % 1)*bw; dy = np.minimum(y/bh % 1, 1-y/bh % 1)*bh; d = np.minimum(dx, dy); e = sm(d, gap*.35, gap*.75); R = np.random.default_rng(seed); t = 1+tint*R.standard_normal((nr, nb)); q_ = R.random((nr, nb)); t[q_ < odd*.6] *= oddk[0]; t[q_ > 1-odd*.4] *= oddk[1]; ct = 1+ctint*R.standard_normal((nr, nb, 3)); m = (t[r, c][..., None]*ct[r, c]); m = m*e[..., None]+(1-e[..., None])*np.array(lin, np.float32); hgt = depth*sm(d, gap*.3, gap*1.4)+pn(n, n, .6, seed+1)*rough_h; m *= (1+.035*pn(n, n, .5, seed+2))[..., None]; return m.astype(np.float32), hgt.astype(np.float32), e
def granite(W, H, pw, ph, seed, gap=.008, off=0, n=2048):
    m, h, e = blocks(W, H, pw, ph, gap, seed, off, n, .035, .003, .00012, .05, (.30, .29, .27), .010, 0, (.86, 1.08)); f = pn(n, n, .15, seed+3, lo=n*.10); g = pn(n, n, .2, seed+4, lo=n*.05, hi=n*.22); m *= (1+.07*f-.22*sm(g, 1.4, 2.2)+.12*sm(-g, 1.5, 2.3))[..., None]; return m, h, e
def paint(W, H, seed, n=2048, stain=.07, patch=True):
    a = pn(n, n, 1.5, seed); b = pn(n, n, .9, seed+1); m = np.ones((n, n, 3), np.float32)*(1+stain*a+.03*b)[..., None]; h = .0010*pn(n, n, .75, seed+2)
    if patch: q = sm(pn(n, n, 1.9, seed+3), 1.05, 1.12); m = m*(1-q[..., None])+m*q[..., None]*np.array((.86, .85, .84)); h += q*.0012
    c = np.abs(pn(n, n, 1.25, seed+4)); k = (1-sm(c, .0, .012))*sm(pn(n, n, 1.8, seed+5), .5, 1.1); m *= (1-.55*k)[..., None]; h -= k*.002; return m, h, np.ones((n, n), np.float32)
def pattern(k, W, H):
    s = 100+k*17
    if k == 1: return granite(W, H, .9, .633, s)
    if k == 2: return blocks(W, H, .19, .058, .007, s, .5, tint=.13, depth=.0025, lin=(.95, 1.5, 1.9), ctint=.05, odd=.05)
    if k == 3: return blocks(W, H, .10, .10, .007, s, 0, tint=.075, depth=.002, lin=(.62, .61, .60), ctint=.02, odd=.035)
    if k == 4: return paint(W, H, s, stain=.09)
    if k == 5: m, h, e = blocks(W, H, 1.8, .975, .014, s, 0, tint=.03, depth=.006, rough_h=.00008, odd=0, lin=(.16, .16, .16), ctint=.008); return m, h+.0009*pn(2048, 2048, 2.4, s), e
    if k == 6: return blocks(W, H, .20, .0667, .011, s, .5, tint=.15, depth=.005, rough_h=.0009, lin=(1.15, 2.1, 2.7), ctint=.07, odd=.06, wob=.0012)
    if k == 7: return blocks(W, H, .20, .10, .007, s, .5, tint=.07, depth=.0022, lin=(.66, .66, .68), ctint=.022, odd=.02)
    if k == 8: return paint(W, H, s, stain=.05, patch=False)
    if k == 9:
        m, h, e = paint(W, H, s, stain=.055, patch=True); y = np.arange(2048)/2048*H; g = np.exp(-(((y % 1.45)-.72)/.012)**2)[:, None]; m *= (1-.35*g)[..., None]; x = np.arange(2048)/2048*W; q = np.exp(-(((x % 3.8)-.02)/.012)**2)[None]; m *= (1-.35*q)[..., None]; return m, h-.006*g-.006*q, e
    if k == 10: m, h, e = blocks(W, H, 3.2, 1.55, .012, s, 0, tint=.025, depth=.004, rough_h=.00015, odd=0, lin=(.35, .35, .35), ctint=.006); return m*(1+.04*pn(2048, 2048, .9, s+1))[..., None], h, e
    return np.ones((2048, 2048, 3), np.float32), np.zeros((2048, 2048), np.float32), np.ones((2048, 2048), np.float32)
def drip(src, H, seed, L=(.5, 1.6), p=2.2, beta=.35):
    """위에 걸린 것(창대, 실외기, 띠) 아래로 흐르는 빗물 자국"""
    h, w = src.shape; n = np.clip(.5+.30*pn(1, w, beta, seed)[0], 0, 1)**p*(.22+1.05*np.clip(.5+.34*pn(1, w, 1.25, seed+5)[0], 0, 1)**1.6); ln = L[0]+(L[1]-L[0])*np.random.default_rng(seed+1).random(w); dec = np.exp(-(H/h)/ln); s = np.zeros(w, np.float32); out = np.zeros_like(src)
    for _ in range(2):
        for y in range(h): s = np.maximum(s*dec, src[y]*n); out[y] = s
    return out*np.clip(1+.35*pn(h, w, .9, seed+2, 1, .10), 0, 1.5)
GR = {0: .15, 1: .55, 2: .55, 3: 1.0, 4: 1.15, 5: .30, 6: .75, 7: .70, 8: .65, 9: .85, 10: .40, 11: .15}   # 때 묻은 정도
def finish(k, C, N, D, wal, W, H):
    n = C.shape[0]; gl = np.clip(D[..., 0], 0, 1); me = np.clip(D[..., 1], 0, 1); ro = np.clip(D[..., 2], 0, 1); wal = np.clip(wal, 0, 1); s = 300+k*31; m, h, e = pattern(k, W, H); sx, sy = slope(h, W, H); m = np.stack([dn2(m[..., i]) for i in range(3)], -1); sx = dn2(sx); sy = dn2(sy); q = GR[k]
    C = np.clip(C, 0, 4); out = C*(1-wal[..., None])+C*m*wal[..., None]; src = np.clip(np.roll(1-wal, 1, 0)*wal*3, 0, 1)*(1-np.roll(gl, 1, 0)); dr = drip(src, H, s); dr2 = drip(src, H, s+9, (.18, .85), 1.0, 1.0); a = np.clip((.66*dr+.42*dr2)*q, 0, .75)*(.25*(1-gl)*(1-wal)*0+wal); lum = out.mean(-1, keepdims=True); grime = lum*.30+np.array((.045, .038, .030)); out = out*(1-a[..., None])+grime*a[..., None]
    lo = pn(n, n, 1.7, s+3); mi = pn(n, n, 1.0, s+4); out *= (1+(.055*lo+.030*mi)*q*(1-gl))[..., None]*np.array((1, 1, 1)); st = sm(pn(n, n, 1.3, s+5, 1, .18), .9, 2.0)*wal*q; out *= (1-.22*st)[..., None]
    T, base = GT.get(k, ((.50, .55, .565), (.014, .019, .023))); haze = 1+.45*np.clip(pn(n, n, 1.5, s+6), -1.5, 2); gg = C*np.array(T)+np.array(base)*haze[..., None]; out = out*(1-gl[..., None])+gg*gl[..., None]
    nx = N[..., 0]; nz = N[..., 2]; fl = 1-gl; ny = np.maximum(.25, np.sqrt(np.clip(1-nx**2-nz**2, 0, 1))); tx = nx/ny*fl+sx*wal; ty = nz/ny*fl+sy*wal
    if k in (0, 11): R = np.random.default_rng(s); t = R.normal(0, .012, (4, 4, 2)).repeat(n//4, 0).repeat(n//4, 1); pil = np.sin(np.linspace(0, 8*math.pi, n))[None]*.006; tx += (t[..., 0]+pil)*(1-me); ty += t[..., 1]*(1-me)
    else: tx += gl*.010*pn(n, n, 2.0, s+7); ty += gl*.010*pn(n, n, 2.0, s+8)
    L = np.sqrt(tx**2+ty**2+1); nr = np.stack([tx/L, ty/L], -1); ro = ro*(1-wal)+(ro+.05*mi*wal+.12*a)*wal; ro = ro*(1-gl)+.07*gl; nrm = np.concatenate([nr*.5+.5, np.clip(ro, .04, 1)[..., None]], -1); mk = np.stack([gl, me*(1-gl), gl*0], -1); return out, nrm, mk
def enc(a): a = np.clip(a, 0, 1); return (np.where(a <= .0031308, a*12.92, 1.055*a**(1/2.4)-.055)*255+.5).astype(np.uint8)
def u8(a): return (np.clip(a, 0, 1)*255+.5).astype(np.uint8)
def keep(name, k, a): a.tofile(os.path.join(TMP, f'{name}_{k}.raw'))
PACK = r'''
import sys, os, math; from PIL import Image
T, O, w, h, n = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); c = math.ceil(math.sqrt(n*h/w)); r = -(-n//c)      # 왼쪽 위부터 가로 c 장씩
for s in sys.argv[6:]:
    name, q, gray = s.split(':'); z = os.path.join(O, name+'.webp'); im = Image.open(z).convert('RGB') if os.path.exists(z) else None; im = im if im and im.size == (w*c, h*r) else Image.new('RGB', (w*c, h*r), tuple(int(gray[i:i+2], 16) for i in (0, 2, 4))); got = []
    for k in range(n):
        p = os.path.join(T, f'{name}_{k}.raw')
        if os.path.exists(p): im.paste(Image.frombytes('RGB', (w, h), open(p, 'rb').read()), (w*(k % c), h*(k//c))); got.append(k)
    z = os.path.join(O, name+'.webp'); im.save(z+'.part', 'WEBP', quality=int(q), method=4); os.replace(z+'.part', z); print(name, got, os.path.getsize(os.path.join(O, name+'.webp'))//1024, 'KB')
'''
def pack(w, h, n, *names): subprocess.run(['/usr/bin/env', '-u', 'PYTHONHOME', '-u', 'PYTHONPATH', 'python3', '-c', PACK, TMP, OUT, str(w), str(h), str(n), *names])
def facade(k, samples=64):
    t0 = time.time(); w, h = CELL[k]; W, H = w*4, h*4; b = B(1000+k)
    for j in range(4):
        for i in range(4): b.o = (i*w, 0, j*h); FAC[k](b, i, j, w, h)
    b.o = (0, 0, 0); S = scene(); me = mesh(b, 'f', material())
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1): o = bpy.data.objects.new('f', me); o.location = (dx*W, 0, dz*H); S.collection.objects.link(o)
    done(k, shoot(S, W, H, 1024, 1024, os.path.join(TMP, f'f{k}.exr'), samples), W, H, t0)
def done(k, r, W, H, t0): a, n, m = finish(k, *r[:4], W, H); keep('fac_a', k, enc(a)); keep('fac_n', k, u8(n)); keep('fac_m', k, u8(m)); print(f'외벽 {k}: 평균 {a.mean():.3f}, 유리 {m[..., 0].mean():.2f}, {time.time()-t0:.1f}s')
def again(k): t0 = time.time(); w, h = CELL[k]; done(k, [fit(q, 1024, 1024) for q in read(os.path.join(TMP, f'f{k}.exr'))], w*4, h*4, t0)   # 그려 둔 EXR 로 벽 무늬와 때만 다시
# ================================================================ 1층 가게 앞면 12종 (폭 10 m x 높이 5 m)
STRIPS = r"""
import sys; sys.path.insert(0, sys.argv[1]); from signs import *
S = [('순대국 · 머리국밥 · 술국 · 모둠순대', 'HL', '#f7efe0', '#8f1d16'), ('24시간 영업 · 택배 · 현금인출', 'SDH', '#ffffff', '#1c7f86'), ('처방조제 · 건강식품 · 의료기기', 'SDH', '#ffffff', '#12703a'), ('번호이동 · 기기변경 · 액정수리', 'SDH', '#ffe14a', '#b5121c'), ('한우 · 삼겹살 · 오늘 들어온 고기', 'HL', '#ffffff', '#a01219'), ('매매 · 전세 · 월세 · 상가 · 사무실', 'HL', '#12357f', '#f2c91c'),
     ('COFFEE    TEA    BAKE', 'SDS', '#efe9dc', None), ('떡볶이 · 순대 · 튀김 · 김밥', 'JUA', '#ffffff', '#c22a1c'), ('생맥주 · 노가리 · 골뱅이 · 두부김치', 'HN', '#ffcf7a', None), ('봄 신상품 들어왔습니다', 'SDB', '#f4f1ea', None), ('공구 · 철물 · 배관 · 전기 · 페인트', 'HL', '#ffe14a', '#1d5a44'), ('책 한 권 읽고 가세요 · 헌책 삽니다', 'NM', '#f6ecd4', '#5a3a22')]
W, H = 1400, 100; im = Image.new('RGBA', (W, H*len(S)+560), (0, 0, 0, 0))
for i, (t, f, fg, bg) in enumerate(S):
    im.paste(hx(bg)+(240,) if bg else hx(fg)+(0,), (0, i*H, W, (i+1)*H)); m = ft(t, f, W*.94, H*.60, .7, 1.25); im.paste(hx(fg)+(255,), (W//2-m.width//2, i*H+H//2-m.height//2), m)
P = [('번호이동/봄맞이', '#f3d9e2', '#b01850', '#e87aa0'), ('약정 할인/25%', '#d6e6f7', '#134a9c', '#5a9ae0'), ('효도폰/특가', '#fbeec2', '#b3261e', '#e8b030'), ('액정 수리/30분', '#dff0e4', '#13603a', '#5ab884'), ('중고폰/삽니다', '#e6def4', '#4a2a86', '#9a7ad0')]
for i, (t, bg, fg, c2) in enumerate(P):
    w, h = 280, 560; c = C(w//2, h//2, 900+i); c.fill((bg, c2)); q = IC('phone', int(c.w*.92)); c.mid(q, c.w*.5, c.h*.66, '#16181c'); c.rect((c.w*.36, c.h*.545, c.w*.64, c.h*.755), (mix(c2, '#ffffff', .4), c2)); a, b = t.split('/'); c.mid(ft(a, 'SDH', c.w*.84, c.h*.13, .7, 1.2), c.w/2, c.h*.12, fg); c.mid(ft(b, 'DH', c.w*.84, c.h*.18, .7, 1.2), c.w/2, c.h*.29, fg); c.mid(ft('02-000-0190', 'SDB', c.w*.7, c.h*.05), c.w/2, c.h*.945, fg); im.paste(c.im.resize((w, h)).convert('RGBA'), (i*w, H*len(S)))
im.save(sys.argv[2])
"""
def strips():
    """간판 모음을 고정해 두고(다른 작업과 겹치지 않게) 창문 글자 그림을 만든다"""
    import shutil
    for q in ('signs.webp', 'signs.json'): shutil.copy(os.path.join(OUT, q), os.path.join(TMP, q))
    subprocess.run(['/usr/bin/env', '-u', 'PYTHONHOME', '-u', 'PYTHONPATH', 'python3', '-c', STRIPS, HERE, os.path.join(TMP, 'strips.png')], check=True); load_sig()
def load_sig():
    global SIG, SID
    SIG = json.load(open(os.path.join(TMP, 'signs.json'))); SID = {q['name']: q for q in SIG['items']}
SIG = None; SID = {}; NST = 12
WOODS = [(.30, .17, .09), (.40, .25, .14), (.20, .11, .06)]
CLO = [(.05, .06, .10), (.35, .34, .32), (.10, .16, .30), (.32, .08, .07), (.18, .22, .14), (.55, .52, .46), (.06, .06, .06), (.42, .28, .14), (.20, .30, .40), (.60, .42, .44)]
GOODS = [(.46, .09, .07), (.52, .32, .07), (.10, .22, .38), (.10, .29, .15), (.58, .56, .51), (.56, .47, .13), (.32, .10, .23), (.07, .08, .12), (.42, .21, .08), (.17, .35, .38), (.52, .25, .26), (.30, .22, .15)]
class Shop:
    """b = 앞면과 실내, t = 간판 모음 그림을 붙인 면"""
    def __init__(s, k): s.b = B(2000+k); s.t = B(1); s.g = B(2); s.r = s.b.r; s.floor()
    def txt(s, i, x0, x1, z, h, y=.112, em=0, c=(1, 1, 1)): s.g.glass = 1; v1 = 1-i*100/(NST*100+560); v0 = 1-(i+1)*100/(NST*100+560); s.g.quad([(x0, y, z), (x1, y, z), (x1, y, z+h), (x0, y, z+h)], c, .5, 0, em, [(0, v0), (1, v0), (1, v1), (0, v1)])
    def ad(s, i, x, z, w, h, y, em=0): s.g.glass = 1; v1 = 560/(NST*100+560); s.g.quad([(x, y, z), (x+w, y, z), (x+w, y, z+h), (x, y, z+h)], (1, 1, 1), .5, 0, em, [(i*.2, 0), (i*.2+.2, 0), (i*.2+.2, v1), (i*.2, v1)])
    def floor(s): s.b.quad([(-1, -3, 0), (11, -3, 0), (11, .25, 0), (-1, .25, 0)], (.30, .29, .28), .9)
    def pic(s, name, x, z, w, y, h=None, em=0, glass=1, c=(1, 1, 1)):
        q = SID.get(name)
        if not q: return
        S = SIG['size'][0]; h = h or w*q['h']/q['w']; u0 = q['x']/S; u1 = (q['x']+q['w'])/S; v1 = 1-q['y']/S; v0 = 1-(q['y']+q['h'])/S; s.t.glass = glass; s.t.quad([(x, y, z), (x+w, y, z), (x+w, y, z+h), (x, y, z+h)], c, .6, 0, em, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    def shell(s, wall, band, base=.0, side=.22, zt=3.35, bc=None):
        """기둥, 아래 턱, 간판 자리"""
        b = s.b; hr = getattr(s, 'h', 3.3); b.glass = 1; b.quad([(.1, .23, hr-.03), (9.9, .23, hr-.03), (9.9, .23, 3.42), (.1, .23, 3.42)], (.20, .19, .18)); b.quad([(.1, .23, hr-.03), (9.9, .23, hr-.03), (9.9, .5, hr-.03), (.1, .5, hr-.03)], (.4, .39, .37)); b.glass = 0; b.box(0, side, -.02, .4, 0, zt, wall, .8); b.box(10-side, 10, -.02, .4, 0, zt, wall, .8); b.box(0, 10, -.03, .4, zt, 5, band, .7); b.box(0, 10, -.05, 0, 3.72, 3.76, mx(band, (0, 0, 0), .4), .6); b.box(0, 10, -.05, 0, 4.92, 5.0, mx(band, (0, 0, 0), .25), .6)
        if base: b.box(side, 10-side, .0, .4, 0, base, bc or mx(wall, (0, 0, 0), .3), .8)
    def glazing(s, x0, x1, z0, z1, n, c, y=.12, f=.055, mid=None, door=None, me=.5):
        b = s.b; F = lambda *q: b.box(*q, c, .45, me); F(x0, x1, y-.03, y+.06, z1-f, z1); F(x0, x1, y-.03, y+.06, z0, z0+f); w = (x1-x0)/n
        for k in range(n+1): x = x0+w*k; F(x-f/2, x+f/2, y-.03, y+.06, z0, z1)
        for m in (mid or []): F(x0, x1, y-.03, y+.05, m-f/2, m+f/2)
        for k in (door or []): a = x0+w*k; b.box(a+f*.5, a+f*1.7, y-.05, y-.02, z0+.02, 2.25, mx(c, (1, 1, 1), .08), .4, me); b.box(a+w-f*1.7, a+w-f*.5, y-.05, y-.02, z0+.02, 2.25, mx(c, (1, 1, 1), .08), .4, me); b.box(a+f*.5, a+w-f*.5, y-.05, y-.02, z0+.02, z0+.22, mx(c, (1, 1, 1), .08), .4, me); b.box(a+f*.5, a+w-f*.5, y-.05, y-.02, 2.18, 2.28, mx(c, (1, 1, 1), .08), .4, me); b.tube([(a+w-f*3, y-.12, .95), (a+w-f*3, y-.12, 1.45)], .016, (.6, .6, .6), .25, .9)
    def room(s, dep=4.2, wall=(.62, .58, .50), fl=(.34, .30, .25), ceil=(.62, .62, .60), h=3.0, lamp=11, warm=(1, .93, .80), n=(5, 2), x0=.15, x1=9.85, size=(1.15, .16)):
        b = s.b; b.glass = 1; b.quad([(x0, dep, 0), (x1, dep, 0), (x1, dep, h), (x0, dep, h)], wall); b.quad([(x0, .2, 0), (x0, dep, 0), (x0, dep, h), (x0, .2, h)], wall); b.quad([(x1, dep, 0), (x1, .2, 0), (x1, .2, h), (x1, dep, h)], wall); b.quad([(x0, .2, .01), (x1, .2, .01), (x1, dep, .01), (x0, dep, .01)], fl); b.quad([(x0, dep, h), (x1, dep, h), (x1, .2, h), (x0, .2, h)], ceil); s.dep = dep; s.h = h
        for i in range(n[0]):
            for j in range(n[1]): x = x0+(x1-x0)*(i+.5)/n[0]; y = .8+(dep-1.2)*(j+.5)/n[1]; b.box(x-size[0]/2, x+size[0]/2, y-size[1]/2, y+size[1]/2, h-.07, h-.03, warm, .5, 0, lamp, skip='')
    def person(s, x, y, sit=False, c=None, face=1, yaw=None, em=0):
        """작은 인물. yaw 0 이면 길 쪽을 보고, 90 이면 오른쪽을 본다"""
        b = s.b; r = s.r; c = c or r.choice(CLO); z = .47 if sit else .86; sk = r.choice([(.50, .31, .215), (.45, .27, .185), (.55, .36, .26)]); hair = r.choice([(.018, .014, .012), (.026, .018, .014), (.07, .04, .025)]); pt = r.choice([(.04, .045, .07), (.10, .10, .11), (.16, .13, .10)]); q = r.uniform(.93, 1.05); yaw = (0 if face > 0 else 180) if yaw is None else yaw; yaw = math.radians(yaw+r.uniform(-22, 22)); ca = math.cos(yaw); sa = math.sin(yaw); long_ = r.random() < .45; c = mx(c, (.018, .018, .024), .52); sk = mx(sk, (.06, .035, .025), .40); pt = mx(pt, (.012, .012, .015), .5)
        P = lambda u, v, w: (x+u*ca-v*sa, y+u*sa+v*ca, w)                                   # v 음수가 앞
        def ball(u, v, w, rx, ry, rz, col, n=12, m=8):
            i0 = len(b.v); X, Y, Z = P(u, v, w); b.ball(0, 0, 0, rx, ry, rz, col, n=n, m=m); b.v[i0:] = [(X+p*ca-o*sa, Y+p*sa+o*ca, Z+t) for p, o, t in b.v[i0:]]
        tube = lambda pts, rad, col, n=8: b.tube([P(*p) for p in pts], rad, col, .8, 0, n)
        lean = r.uniform(.0, .10) if sit else r.uniform(-.02, .03); ball(0, -lean*.4, z+.30*q, .158, .105, .27*q, c); ball(0, -lean*.8, z+.45*q, .190, .100, .125, c); ball(0, 0, z+.10*q, .150, .108, .15, c); ball(0, 0, z-.02, .148, .108, .13, pt); tube([(0, -lean, z+.50*q), (0, -lean*1.2, z+.62*q)], .050, sk); H = z+.70*q; hx = r.uniform(-.02, .02); hy = -lean*1.3-.015
        ball(hx, hy, H, .076, .092, .108, sk); ball(hx, hy+.022, H+.030, .088, .098, .100, hair); ball(hx, hy-.040, H+.072, .072, .052, .036, hair); [ball(hx+d*.076, hy+.012, H+(.0 if not long_ else -.05), .018, .05, .055 if not long_ else .13, hair, 7, 5) for d in (-1, 1)]; (ball(hx, hy+.055, H-.10, .085, .05, .16, hair) if long_ else None)
        [ball(hx+d*.030, hy-.088, H+.008, .012, .006, .006, (.03, .02, .02), 6, 4) for d in (-1, 1)]; ball(hx, hy-.092, H-.048, .020, .006, .006, (.26, .10, .08), 6, 4); ball(hx, hy-.098, H-.018, .012, .012, .020, mx(sk, (.2, .1, .06), .25), 6, 4)
        for d in (-1, 1):
            up = r.random(); el = (d*(.225+.05*r.random()), -.05-.05*r.random(), z+.23*q); hd = (d*(.12+.10*r.random()), -.28-.08*r.random(), z+(.29 if up < .75 else .52)) if sit else ((d*.20, -.04, z+.02) if up < .6 else (d*.10, -.24, z+.30)); tube([(d*.180, -lean*.7, z+.49*q), el, hd], .043, c, 7); ball(*hd, .036, .04, .04, sk, 7, 5)
            if sit: tube([(d*.09, .02, z+.03), (d*.10, -.38, z+.02), (d*.10, -.38, .06)], .068, pt)
            else: tube([(d*.085, 0, z+.06), (d*.095, r.uniform(-.06, .06), .46), (d*.095, r.uniform(-.08, .08), .06)], .072, pt); ball(d*.095, -.05, .05, .045, .11, .045, (.05, .05, .05), 7, 4)
    def table(s, x, y, w=.95, d=.65, c=(.40, .25, .14), food=True, seats=2, col=None):
        b = s.b; r = s.r; b.box(x-w/2, x+w/2, y-d/2, y+d/2, .70, .74, c, .5, skip=''); [b.tube([(x+u*(w/2-.06), y+v*(d/2-.06), 0), (x+u*(w/2-.06), y+v*(d/2-.06), .70)], .018, (.12, .12, .12), n=5) for u in (-1, 1) for v in (-1, 1)]
        if food:
            for _ in range(r.randint(3, 6)): u = x+r.uniform(-w*.4, w*.4); v = y+r.uniform(-d*.35, d*.35); q = r.uniform(.05, .10); b.tube([(u, v, .74), (u, v, .74+q*.6)], q, r.choice([(.62, .60, .55), (.08, .06, .05), (.55, .56, .57)]), n=10); b.disc(u, v-q, .74+q*.3, q*.1, (.5, .2, .1), n=6)
            for _ in range(r.randint(0, 3)): u = x+r.uniform(-w*.4, w*.4); v = y+r.uniform(-d*.3, d*.3); k = r.choice([(.03, .26, .10), (.24, .11, .03), (.50, .52, .50)]); b.tube([(u, v, .74), (u, v, .90)], .033, k, n=8); b.tube([(u, v, .90), (u, v, .98)], .013, k, n=6)
        for i in range(seats):
            sx = x+(-1 if i % 2 == 0 else 1)*(w/2+.16); k = col or r.choice([(.40, .06, .05), (.10, .10, .11), (.42, .27, .15)]); b.tube([(sx, y, .42), (sx, y, .47)], .17, k, n=14); b.tube([(sx, y, 0), (sx, y, .42)], .022, (.3, .3, .3), n=6)
            if r.random() < .72: s.person(sx, y, True, yaw=78 if i % 2 == 0 else -78)
    def goods(s, x0, x1, y, z, h, cols=None, dens=1, em=0, d=.22):
        b = s.b; r = s.r; x = x0
        while x < x1-.03:
            w = r.uniform(.05, .16)/dens; k = r.randint(1, 4); c = r.choice(cols or GOODS); hh = h*r.uniform(.45, .92); kind = r.random()
            for _ in range(k):
                if x+w > x1: break
                if kind < .72: b.box(x+.004, x+w-.004, y-d, y, z, z+hh, mx(c, (r.random(),)*3, .10), .5, 0, em); b.quad([(x+w*.15, y-d-.003, z+hh*.35), (x+w*.85, y-d-.003, z+hh*.35), (x+w*.85, y-d-.003, z+hh*.72), (x+w*.15, y-d-.003, z+hh*.72)], r.choice([(.75, .74, .70), mx(c, (1, 1, 1), .5), (.75, .62, .12)]), .5, 0, em)
                else: b.tube([(x+w/2, y-d+.05, z), (x+w/2, y-d+.05, z+hh*.72)], w*.42, c, n=8, em=em); b.tube([(x+w/2, y-d+.05, z+hh*.72), (x+w/2, y-d+.05, z+hh*.92)], w*.16, mx(c, (1, 1, 1), .4), n=6, em=em)
                x += w
            x += r.uniform(0, .02)
    def shelf(s, x0, x1, y, z0, z1, rows, c=(.62, .62, .60), cols=None, dens=1, back=(.5, .5, .48), em=0, d=.26):
        b = s.b; b.quad([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], back); h = (z1-z0)/rows
        for k in range(rows+1): b.box(x0, x1, y-d-.03, y, z0+h*k-.015, z0+h*k+.012, c, .5)
        for x in (x0, x1): b.box(x-.02, x+.02, y-d-.03, y, z0, z1, c, .5)
        for k in range(rows): s.goods(x0+.03, x1-.03, y, z0+h*k+.012, h-.03, cols, dens, em, d)
    def fridge(s, x0, x1, y, cols=None, em=.55, h=2.1):
        b = s.b; n = max(1, round((x1-x0)/.7)); b.box(x0, x1, y-.06, y+.55, 0, h, (.55, .56, .57), .4, .3); b.box(x0, x1, y-.08, y-.05, h-.24, h, (.70, .72, .72), .4, 0, .9)
        for k in range(n): a = x0+(x1-x0)*k/n; w = (x1-x0)/n; b.box(a+.04, a+w-.04, y-.065, y-.055, .18, h-.28, (.70, .74, .76), .4, 0, .35); [s.goods(a+.07, a+w-.07, y-.07, .22+.31*j, .27, cols, 1.1, em, .02) for j in range(5)]; b.box(a+w-.05, a+w-.02, y-.11, y-.07, .6, 1.4, (.3, .3, .3), .3, .8)
    def counter(s, x0, x1, y, h=1.0, c=(.35, .22, .13), top=(.55, .53, .50)): s.b.box(x0, x1, y, y+.6, 0, h, c, .5, skip=''); s.b.box(x0-.03, x1+.03, y-.04, y+.63, h, h+.05, top, .4, skip='')
    def bulbs(s, xs, y, z, r=.07, em=26, c=(1, .72, .38), shade=None, top=3.0):
        for x in xs:
            s.b.tube([(x, y, z), (x, y, top)], .006, (.02, .02, .02), n=4); s.b.ball(x, y, z-r*.4, r, r, r, c, n=10, m=6, em=em)
            if shade: s.b.tube([(x, y, z), (x, y, z+.05)], r*2.0, shade, n=14); s.b.tube([(x, y, z+.05), (x, y, z+.16)], r*1.1, shade, n=14)
    def paper(s, x, y, z, w, h, c, lines=5, ink=(.08, .08, .09), glass=1):
        b = s.b; b.glass = glass; b.quad([(x, y, z), (x+w, y, z), (x+w, y, z+h), (x, y, z+h)], c); r = s.r
        for k in range(lines): zz = z+h*(.86-.72*k/lines); b.quad([(x+w*.10, y-.002, zz-h*.045), (x+w*r.uniform(.55, .9), y-.002, zz-h*.045), (x+w*r.uniform(.55, .9), y-.002, zz+h*.03), (x+w*.10, y-.002, zz+h*.03)], ink if k else r.choice([(.55, .06, .05), (.06, .14, .42), ink]))
    def film(s, x0, x1, z0, z1, c, y=.115): s.b.glass = 0; s.b.quad([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], c, .4)

def s0(s):   # 국밥집
    b = s.b; s.room(4.4, (.60, .52, .40), (.30, .25, .20), lamp=12); [b.box(0.15, 9.85, 4.36, 4.40, 0, 1.0, (.34, .20, .11))]
    for x, y in ((1.5, 1.3), (3.9, 1.5), (6.4, 1.25), (8.6, 1.5), (2.6, 2.9), (5.2, 3.0), (7.6, 2.9)): s.table(x, y)
    s.person(4.8, 2.2, c=(.42, .07, .06)); s.pic('차림표 순대국', 1.0, 1.35, .9, 4.33); s.pic('차림표 고기', 6.0, 1.35, .9, 4.33); s.pic('포스터 봄밤 콘서트', 3.4, 1.5, .5, 4.33); s.fridge(8.2, 9.6, 3.7); b.glass = 0
    s.shell((.34, .26, .19), (.42, .39, .34), .42, bc=(.36, .33, .29)); s.glazing(.22, 9.78, .42, 3.3, 6, (.33, .20, .11), mid=(2.35,), door=None, me=0, f=.075); b.box(3.45, 6.55, .02, .12, 0, .42, (.33, .20, .11)); s.glazing(3.40, 6.60, .02, 2.35, 4, (.36, .22, .12), y=.04, door=(1, 2), me=0, f=.06); s.txt(0, .30, 3.36, 1.02, .30); s.txt(0, 6.66, 9.72, 1.02, .30); s.txt(0, 3.0, 5.8, 2.45, .27, 4.3, .2); s.pic('포스터 야시장', .5, 1.5, .4, 4.33); s.pic('차림표 국수', 7.2, 1.4, .8, 4.33); s.pic('메뉴', 0, 0, 1, 1); s.pic('배너 냉면', 7.1, 1.38, .36, .10, glass=0); s.pic('시트지 영업중', 5.05, 1.35, .42, .0, glass=1, em=.1)
def s1(s):   # 편의점
    b = s.b; s.room(5.2, (.72, .73, .72), (.55, .55, .53), (.78, .78, .77), 3.05, 15, (1, 1, .98), (6, 3), size=(1.35, .20)); s.fridge(.4, 6.0, 4.6)
    for k, y in enumerate((1.5, 2.6, 3.6)): s.shelf(.8, 6.3, y, .12, 1.35, 4, dens=1.0); s.shelf(.8, 6.3, y-.32, .12, 1.35, 4, dens=1.0) if k == 0 else None
    s.counter(7.2, 9.6, 1.5, 1.0, (.10, .42, .44)); s.shelf(7.2, 9.6, 3.1, .9, 2.4, 4, dens=1.4, cols=GOODS); s.person(8.2, 2.5, c=(.08, .36, .38)); s.person(6.7, 1.1, c=(.10, .10, .12)); s.person(3.2, 2.1); s.goods(7.3, 8.0, 1.62, 1.05, .28); b.box(8.5, 8.9, 1.6, 1.9, 1.05, 1.4, (.08, .08, .09)); b.glass = 0
    s.shell((.66, .67, .66), (.72, .73, .72), .10); s.glazing(.22, 9.78, .10, 3.3, 6, (.58, .59, .60), mid=(2.45,), door=(3,), f=.05); s.txt(1, .28, 4.95, .22, .36); s.film(.28, 4.95, .60, .64, (.60, .28, .10)); s.txt(1, 6.6, 9.72, .22, .30); s.film(6.6, 9.72, .54, .58, (.60, .28, .10)); s.pic('배너 치킨', 8.9, .66, .55, .10, em=.1); s.pic('배너 냉면', 7.2, .66, .55, .10, em=.1)
    for i, n in enumerate(('포스터 야시장', '포스터 벚꽃 산책', '포스터 통기타 교실')): s.pic(n, .5+i*.62, .95, .5, .10, glass=1, em=.15)
def s2(s):   # 카페
    b = s.b; s.room(4.6, (.44, .34, .25), (.28, .20, .13), (.16, .15, .14), 3.1, 15, (1, .80, .56), (6, 2), size=(.55, .55)); b.box(.2, 6.2, 4.5, 4.56, 0, 3.1, (.30, .22, .16)); s.counter(1.2, 5.6, 3.1, 1.05, (.30, .19, .11), (.60, .58, .54)); s.shelf(1.4, 5.4, 4.5, 1.35, 2.25, 2, (.30, .19, .11), [(.62, .60, .56), (.20, .12, .07), (.10, .10, .10), (.50, .40, .28)], back=(.26, .19, .13))
    s.pic('칠판 메뉴 커피', 5.75, 1.3, .55, 4.45); s.txt(6, 1.5, 5.0, 2.66, .22, .10, .25); b.box(2.0, 2.9, 3.2, 3.6, 1.10, 1.55, (.55, .55, .56), .3, .8); s.person(3.6, 3.95, c=(.06, .06, .06)); s.person(4.6, 3.95, c=(.10, .16, .13)); s.bulbs([1.6, 3.0, 4.4], 2.9, 2.15, .075, 22, shade=(.05, .05, .05), top=3.1); s.bulbs([6.6, 7.6, 8.6, 9.3], 1.4, 2.2, .06, 22, shade=(.45, .30, .10), top=3.1)
    for x, y in ((7.0, 1.9), (8.9, 2.1), (7.9, 3.3)): s.table(x, y, .62, .62, (.42, .27, .16), seats=2, col=(.20, .12, .07))
    b.box(.5, 4.6, .52, .85, .98, 1.03, (.42, .27, .16), skip=''); [s.person(x, .95, True, face=1) for x in (1.2, 2.5, 3.7)]; [b.ball(x+s.r.gauss(0, .10), .6+s.r.gauss(0, .05), z+s.r.gauss(0, .10), .09, .05, .08, (.05, .12, .04), n=7, m=4) for x, z in ((9.35, 1.0), (9.2, 1.3), (.45, 2.3), (.5, 2.0)) for _ in range(12)]; b.glass = 0
    s.shell((.055, .055, .058), (.060, .060, .063), .50, bc=(.055, .055, .058)); s.glazing(.22, 6.3, .5, 3.3, 5, (.03, .03, .032), mid=(1.25, 2.55), f=.045); s.glazing(6.3, 7.5, .02, 3.3, 1, (.26, .15, .08), door=(0,), mid=(2.4,), me=0, f=.09); s.glazing(7.5, 9.78, .5, 3.3, 2, (.03, .03, .032), mid=(1.25, 2.55), f=.045); b.box(6.3, 7.5, .0, .1, 0, .04, (.2, .2, .2))
def s3(s):   # 약국
    b = s.b; s.room(4.0, (.72, .74, .72), (.56, .55, .50), (.76, .76, .75), 3.0, 14, (1, 1, .96), (5, 2)); wh = [(.72, .72, .70), (.60, .70, .74), (.70, .52, .16), (.18, .42, .56), (.62, .20, .18), (.40, .58, .36), (.74, .74, .74)]; s.shelf(.5, 9.5, 3.9, 1.05, 2.75, 5, (.70, .72, .70), wh, 1.5); s.counter(1.5, 8.5, 2.6, 1.05, (.66, .70, .67), (.72, .72, .70)); s.goods(1.7, 4.2, 2.7, 1.10, .20, wh, 1.5); s.goods(6.4, 8.2, 2.7, 1.10, .24, wh, 1.5); s.person(5.3, 3.3, c=(.76, .77, .76)); s.person(4.6, 1.9, c=(.24, .12, .10)); s.shelf(.4, 2.6, 1.1, .2, 1.5, 4, (.70, .72, .70), wh, 1.4)
    b.box(8.2, 9.4, .8, 1.3, .40, .48, (.12, .34, .22), skip=''); s.person(8.8, 1.1, True); b.glass = 0; s.shell((.64, .66, .63), (.66, .68, .65), .45, bc=(.52, .52, .50)); s.glazing(.22, 9.78, .45, 3.3, 5, (.60, .61, .60), mid=(2.5,), f=.06); b.box(4.05, 5.95, .02, .12, 0, .45, (.6, .61, .6)); s.glazing(4.05, 5.95, .02, 2.5, 2, (.62, .63, .62), y=.05, door=(0, 1)); s.txt(2, .28, 3.98, .98, .26); s.txt(2, 6.02, 9.72, .98, .26); s.pic('배너 헬스장', .4, 1.3, .5, .11, h=1.05); s.pic('포스터 사진전', 6.3, 1.4, .5, .11)
    for x in (1.6, 8.9): s.film(x-.085, x+.085, 1.75, 2.27, (.03, .33, .14)); s.film(x-.26, x+.26, 1.925, 2.095, (.03, .33, .14))
def s4(s):   # 휴대폰 가게
    b = s.b; s.room(3.6, (.76, .76, .77), (.62, .62, .62), (.80, .80, .80), 3.05, 18, (1, 1, 1), (6, 3), size=(1.3, .22))
    for x in (1.6, 4.6, 7.6): s.counter(x-.9, x+.9, 1.6, .95, (.74, .74, .75), (.70, .71, .72)); [b.box(x-.75+.30*k, x-.62+.30*k, 1.68, 1.72, 1.02, 1.22, (.03, .03, .05), .2, 0, 0) or b.quad([(x-.74+.30*k, 1.675, 1.03), (x-.63+.30*k, 1.675, 1.03), (x-.63+.30*k, 1.675, 1.21), (x-.74+.30*k, 1.675, 1.21)], s.r.choice([(.2, .4, .9), (.8, .3, .5), (.9, .7, .3), (.3, .8, .7)]), .2, 0, 1.6) for k in range(6)]
    for i in range(7): s.ad(i % 5, .45+i*1.33, 1.0, 1.0, 1.95, 3.5, .1)
    s.person(3.1, 2.4, c=(.05, .06, .10)); s.person(6.1, 1.2); s.person(6.6, 2.4, c=(.05, .06, .10)); b.glass = 0; s.shell((.70, .70, .71), (.72, .72, .73), .12); s.glazing(.22, 9.78, .12, 3.3, 6, (.70, .70, .71), mid=(2.5,), door=(2,), f=.05)
    b.glass = 1; [b.box(*q, .06, .09, *z, (1, .96, .90), .5, 0, 3) for q, z in (((.25, 9.75), (3.22, 3.28)), ((.25, .31), (.2, 3.28)), ((9.69, 9.75), (.2, 3.28)))]; b.glass = 0; s.pic('광고판 나루 9', 5.1, 1.05, 2.9, .10, em=.35); s.txt(3, .32, 3.36, .42, .40); s.txt(3, 5.04, 9.68, .42, .44); s.ad(1, .45, 1.0, .78, 1.45, .10, .1); s.ad(3, 8.75, 1.0, .78, 1.45, .10, .1)
def s5(s):   # 정육점
    b = s.b; s.room(3.8, (.70, .70, .67), (.50, .48, .45), (.72, .72, .70), 3.0, 11, (1, .93, .88), (5, 2)); red = (1, .30, .22)
    for x0 in (.6, 3.4):
        b.box(x0, x0+2.6, 1.1, 2.0, 0, .62, (.62, .62, .62), .4, .3, skip=''); b.box(x0, x0+2.6, 1.1, 2.0, 1.34, 1.40, (.60, .60, .60), .4, .3, skip=''); b.box(x0+.1, x0+2.5, 1.22, 1.32, 1.28, 1.32, red, .5, 0, 9, skip=''); b.quad([(x0+.04, 1.2, .64), (x0+2.56, 1.2, .64), (x0+2.56, 1.95, 1.02), (x0+.04, 1.95, 1.02)], (.60, .60, .59))
        for j in range(3):
            for i in range(6):
                x = x0+.27+.41*i; y = 1.30+.24*j; z = .70+.125*j; b.quad([(x-.18, y-.10, z-.045), (x+.18, y-.10, z-.045), (x+.18, y+.10, z+.055), (x-.18, y+.10, z+.055)], s.r.choice([(.62, .62, .60), (.05, .05, .05), (.10, .28, .14)])); mc = s.r.choice([(.44, .055, .045), (.52, .12, .09), (.58, .22, .18), (.36, .04, .035)])
                for q in range(6): b.ball(x-.13+.052*q, y-.02+s.r.uniform(-.02, .02), z+.03, .040, .075, .030, mx(mc, (.75, .6, .55), s.r.random()*.45), n=7, m=4)
                if j == 0: s.paper(x-.08, y-.14, z-.05, .17, .075, (.72, .68, .20), 2)
    s.fridge(6.9, 9.4, 3.1, [(.46, .06, .05), (.56, .14, .11), (.60, .28, .22), (.62, .60, .56)], .35); s.counter(6.8, 9.3, 1.9, .95, (.60, .60, .58), (.55, .44, .30)); s.person(4.0, 2.7, c=(.66, .66, .64)); s.person(8.0, 2.7, c=(.40, .05, .05)); s.person(5.9, .85, c=(.18, .20, .24), face=-1); s.pic('차림표 고기', 1.3, 1.55, .85, 3.74); s.pic('포스터 야시장', 2.6, 1.6, .5, 3.74); s.pic('차림표 순대국', 4.9, 1.55, .8, 3.74); b.glass = 0
    s.shell((.60, .58, .54), (.52, .50, .47), .35, bc=(.60, .60, .57)); s.glazing(.22, 6.5, .35, 3.3, 4, (.55, .55, .55), mid=(2.5,), f=.06); s.glazing(6.5, 9.78, .02, 3.3, 3, (.55, .55, .55), mid=(2.5,), door=(1,), f=.06); s.txt(4, .28, 6.44, 2.08, .36); s.pic('시트지 영업중', 8.95, 1.3, .55, .10, em=.1)
def s6(s):   # 포차, 호프
    b = s.b; s.room(4.4, (.40, .25, .15), (.20, .14, .10), (.14, .11, .08), 3.0, 17, (1, .62, .32), (5, 2), size=(.8, .22)); s.bulbs([1+.95*i for i in range(9)], 1.0, 2.35+.0, .055, 26, (1, .60, .26), top=3.0); s.bulbs([1.5+1.6*i for i in range(5)], 2.7, 2.2, .07, 24, (1, .55, .22), (.42, .05, .03), 3.0)
    for x, y in ((1.3, 1.25), (3.3, 1.4), (5.3, 1.2), (7.2, 1.45), (9.0, 1.2), (2.3, 2.7), (4.4, 2.9), (6.4, 2.75), (8.3, 2.9)): s.table(x, y, .72, .62, (.36, .10, .06), seats=3 if s.r.random() < .4 else 2, col=(.38, .05, .04))
    for i, n in enumerate(('칠판 메뉴 안주', '포스터 해거름 라이브', '차림표 순대국', '포스터 야시장', '칠판 점심')): s.pic(n, .8+1.75*i, 1.45, .62, 4.34)
    s.txt(8, .5, 3.9, 1.0, .30, .09, .5); s.txt(8, 6.1, 9.5, 1.0, .30, .09, .5)
    s.person(6.0, 3.6, c=(.05, .05, .05)); b.glass = 0; s.shell((.17, .10, .065), (.15, .095, .065), .55, bc=(.20, .12, .075)); s.glazing(.22, 9.78, .55, 3.3, 5, (.10, .065, .045), me=0, f=.10, mid=(2.55,)); b.box(4.1, 5.9, .0, .12, 0, .55, (.1, .065, .045)); s.glazing(4.1, 5.9, .02, 2.55, 2, (.12, .075, .05), y=.04, door=(0, 1), me=0, f=.09)
    for i in range(3): [b.box(8.2+.02*j, 8.62+.02*j, -.42, -.10, .30*j+.01, .30*j+.29, [(.50, .30, .03), (.05, .22, .10), (.42, .05, .04)][(i+j) % 3], .5, skip='') for j in range(3)] if i == 0 else None
    for i in range(12): b.quad([(.35+.78*i, -.06, 3.02), (.35+.78*i+.70, -.06, 3.02), (.35+.78*i+.70, -.03, 3.36), (.35+.78*i, -.03, 3.36)], (.44, .045, .035) if i % 2 else (.50, .42, .32), .8)
def s7(s):   # 셔터 내린 가게
    b = s.b; s.shell((.42, .40, .36), (.46, .45, .42), .0); r = s.r
    for x0, x1, c in ((.22, 4.9, (.40, .42, .43)), (5.2, 8.6, (.24, .34, .42))):
        n = 38
        for k in range(n): z = .06+3.2*k/n; h = 3.2/n; b.quad([(x0, .16, z), (x1, .16, z), (x1, .125, z+h*.45), (x0, .125, z+h*.45)], mx(c, (0, 0, 0), .10*r.random()), .5, .5); b.quad([(x0, .125, z+h*.45), (x1, .125, z+h*.45), (x1, .16, z+h), (x0, .16, z+h)], c, .5, .5)
        b.box(x0, x1, .08, .2, 0, .08, mx(c, (0, 0, 0), .35), .5, .5); b.box((x0+x1)/2-.09, (x0+x1)/2+.09, .06, .1, .02, .10, (.4, .38, .3), .4, .8); b.box(x0-.05, x0+.03, .02, .2, 0, 3.35, (.34, .34, .34), .5, .6); b.box(x1-.03, x1+.05, .02, .2, 0, 3.35, (.34, .34, .34), .5, .6)
    b.box(4.9, 5.2, -.02, .3, 0, 3.35, (.42, .40, .36)); b.box(8.6, 9.78, .1, .3, 0, 3.35, (.40, .38, .34)); b.box(8.75, 9.65, .05, .12, .05, 2.15, (.26, .29, .28), .5, .4); b.box(8.85, 9.55, .035, .05, 1.2, 2.0, (.20, .23, .22), .5, .4); b.disc(9.52, .03, 1.02, .035, (.55, .5, .4), .3, .9); s.pic('벽보 과외', 5.6, 1.35, .42, .115, glass=0); s.pic('포스터 강아지', 6.15, 1.30, .42, .115, glass=0); s.pic('포스터 단편영화제', 1.0, 1.25, .5, .115, glass=0); s.pic('포스터 연극 옥탑방의 달', 1.55, 1.28, .5, .115, glass=0); s.pic('시트지 임대', 2.9, 1.2, .8, .115, glass=0); s.paper(8.95, .03, 1.45, .3, .42, (.70, .68, .62), 6, glass=0); b.glass = 0
def s8(s):   # 치킨, 분식. 열린 주방
    b = s.b; s.room(3.6, (.66, .62, .55), (.42, .38, .34), (.60, .60, .58), 2.95, 13, (1, .92, .76), (5, 2)); b.box(.5, 5.2, 3.0, 3.5, 0, .9, (.56, .57, .58), .3, .8, skip=''); b.box(.6, 5.0, 2.7, 3.5, 2.0, 2.7, (.52, .53, .54), .3, .8, skip=''); s.person(2.0, 2.5, c=(.50, .06, .05)); s.person(3.9, 2.5, c=(.72, .70, .66)); s.counter(.4, 5.3, 1.2, 1.02, (.56, .06, .05), (.60, .60, .60))
    for i in range(7): x = .8+.62*i; b.box(x-.26, x+.26, 1.28, 1.7, 1.07, 1.13, (.62, .63, .64), .3, .7, skip=''); [b.ball(x+s.r.uniform(-.2, .2), 1.42+s.r.uniform(-.1, .15), 1.16, .055, .05, .035, [(.62, .10, .03), (.62, .36, .10), (.66, .50, .28), (.56, .30, .08)][i % 4], n=6, m=4) for _ in range(12)]
    b.box(.3, 5.3, 1.05, 1.09, 2.35, 2.85, (.9, .5, .1), .5, 0, 1.2); [s.pic(n, .4+1.25*i, 2.36, 1.15, 1.03, h=.47, em=1.0) for i, n in enumerate(('황금치킨', '은영이네 분식', '돌돌김밥', '왕만두 찐빵'))]
    for x, y in ((6.6, 1.3), (8.7, 1.5), (7.6, 2.7)): s.table(x, y, .8, .6, (.66, .62, .50), col=(.62, .30, .05))
    s.txt(7, 5.5, 6.75, .9, .2); s.txt(7, 8.45, 9.7, .9, .2); s.pic('차림표 분식', 6.2, 1.3, .85, 3.54); s.pic('포스터 통기타 교실', 8.3, 1.45, .5, 3.54); b.glass = 0; s.shell((.60, .57, .50), (.58, .07, .05), .0); b.box(.22, 5.4, .02, .3, 0, .98, (.58, .56, .50)); [b.box(.22+.37*i, .22+.37*(i+.5), .015, .02, 0, .92, (.52, .05, .04)) for i in range(14)]; s.glazing(5.4, 9.78, .10, 3.3, 3, (.56, .56, .56), mid=(2.45,), door=(1,), f=.055); b.box(5.35, 5.5, .0, .3, 0, 3.35, (.5, .5, .5))
    for i in range(14): b.quad([(.1+.38*i, -.62, 2.92), (.1+.38*(i+1), -.62, 2.92), (.1+.38*(i+1), 0, 3.35), (.1+.38*i, 0, 3.35)], (.58, .05, .04) if i % 2 else (.70, .68, .62), .85); b.quad([(.1+.38*i, -.62, 2.74), (.1+.38*(i+1), -.62, 2.74), (.1+.38*(i+1), -.62, 2.92), (.1+.38*i, -.62, 2.92)], (.52, .045, .035) if i % 2 else (.64, .62, .56), .85)
def s9(s):   # 옷가게
    b = s.b; r = s.r; s.room(4.0, (.70, .68, .64), (.44, .34, .25), (.72, .72, .70), 3.1, 9, (1, .90, .76), (6, 2), size=(.22, .22))
    for x0, x1, y in ((.8, 3.6, 2.6), (5.6, 9.2, 2.8), (1.0, 3.2, 3.6), (6.0, 9.0, 3.7)):
        b.tube([(x0, y, 1.55), (x1, y, 1.55)], .016, (.1, .1, .1), n=6); x = x0+.05
        while x < x1: c = r.choice(CLO+[(.62, .60, .55), (.55, .45, .34), (.30, .36, .42)]); h = r.uniform(.65, 1.05); b.box(x, x+.035, y-.21, y+.21, 1.50-h, 1.48, c, .9, skip=''); x += r.uniform(.05, .085)
    for x, c in ((1.3, (.52, .40, .26)), (2.4, (.10, .13, .22)), (3.5, (.60, .57, .50)), (7.6, (.42, .12, .12)), (8.7, (.18, .22, .20))):
        b.tube([(x, .85, .0), (x, .85, .85)], .02, (.3, .3, .3), n=6); b.disc(x, .85, .02, .18, (.3, .3, .3)); b.ball(x, .85, 1.18, .17, .11, .30, c); b.ball(x, .85, 1.40, .20, .10, .10, c); [b.tube([(x+d*.18, .85, 1.42), (x+d*.24, .83, 1.10), (x+d*.20, .76, .85)], .042, c, n=7) for d in (-1, 1)]; b.tube([(x, .85, 1.48), (x, .85, 1.62)], .042, (.66, .62, .56), n=8); b.ball(x, .84, 1.71, .075, .09, .11, (.66, .62, .56)); [b.tube([(x+d*.08, .85, .92), (x+d*.09, .85, .12)], .07, r.choice([(.08, .09, .14), (.30, .26, .20)]), n=8) for d in (-1, 1)]
    s.txt(9, .6, 3.8, 2.72, .24, .10, .15); s.person(5.0, 2.0, c=(.10, .10, .11)); s.counter(4.2, 5.4, 3.0, 1.0, (.66, .64, .60)); b.glass = 0; s.shell((.60, .57, .52), (.62, .60, .55), .32, bc=(.50, .47, .42)); s.glazing(.22, 4.2, .32, 3.3, 1, (.10, .10, .10), f=.05); s.glazing(4.2, 5.8, .02, 3.3, 1, (.10, .10, .10), door=(0,), mid=(2.5,), f=.06); s.glazing(5.8, 9.78, .32, 3.3, 1, (.10, .10, .10), f=.05)
def s10(s):  # 공구상, 종이 가게
    b = s.b; r = s.r; s.room(3.8, (.42, .40, .36), (.24, .23, .22), (.40, .40, .38), 3.1, 13, (.94, 1, .96), (3, 1), size=(1.2, .10)); card = [(.40, .27, .15), (.46, .32, .19), (.34, .22, .12), (.56, .54, .50), (.10, .22, .40), (.50, .08, .06), (.55, .38, .06), (.16, .30, .20)]; s.shelf(.3, 4.6, 3.6, .1, 2.9, 7, (.34, .36, .38), card, .8, (.2, .2, .2)); s.shelf(5.4, 9.7, 3.6, .1, 2.9, 7, (.34, .36, .38), card, .8, (.2, .2, .2))
    for x0, x1, y in ((.4, 2.6, 1.5), (7.0, 9.6, 1.6)): z = .02; [(b.box(x0+r.uniform(0, .2), x1-r.uniform(0, .3), y-.4, y+.3, z+.25*k, z+.25*k+.24, r.choice(card), .8, skip='')) for k in range(r.randint(3, 6))]
    for i in range(15): x = 5.6+.09*i; b.tube([(x, 1.0, .05), (x+r.uniform(-.05, .05), 1.5, 2.3+r.uniform(-.3, .3))], .035, r.choice([(.55, .55, .53), (.62, .60, .10), (.12, .24, .40), (.45, .20, .08)]), n=8)
    for i in range(16): x = 2.9+.13*i; b.tube([(x, .75, 1.9+r.uniform(-.1, .1)), (x, .75, 2.75)], .045, r.choice(card), n=8)
    s.counter(3.2, 5.0, 2.2, .95, (.36, .30, .22)); s.person(4.2, 2.95, c=(.20, .24, .22)); s.pic('벽보 과외', 4.75, 1.5, .4, 3.7); s.txt(10, 2.2, 7.8, 3.36, .34, -.06); b.glass = 0; s.shell((.44, .43, .40), (.36, .40, .38), .0); n = 13; [b.quad([(.24, .16, 2.62+.055*k), (9.76, .16, 2.62+.055*k), (9.76, .12, 2.65+.055*k), (.24, .12, 2.65+.055*k)], (.36, .38, .39), .5, .5) or b.quad([(.24, .12, 2.65+.055*k), (9.76, .12, 2.65+.055*k), (9.76, .16, 2.675+.055*k), (.24, .16, 2.675+.055*k)], (.42, .44, .45), .5, .5) for k in range(n)]
    b.box(.22, 9.78, .08, .2, 2.55, 2.63, (.26, .27, .28), .5, .5, skip=''); [b.box(x, x+w, -.55, -.1, 0, h, c, .8, skip='') for x, w, h, c in ((.5, .8, .5, (.42, .29, .17)), (1.4, .6, .8, (.12, .24, .42)), (8.2, .9, .42, (.40, .27, .15)), (8.3, .7, .8, (.52, .50, .46)))]; [b.tube([(7.2+.1*i, -.35, .02), (7.2+.1*i, -.12, 1.5)], .04, (.60, .58, .54), n=8) for i in range(6)]
def s11(s):  # 부동산, 작은 책방
    b = s.b; r = s.r; s.room(3.6, (.64, .60, .52), (.40, .33, .26), (.70, .70, .68), 2.95, 12, (1, .95, .84), (4, 2)); s.shelf(.4, 5.0, 3.5, .1, 2.6, 6, (.42, .28, .17), [(.50, .10, .08), (.10, .20, .38), (.60, .56, .46), (.16, .32, .20), (.62, .46, .14), (.30, .16, .28), (.68, .66, .60)], 2.2, (.3, .2, .12), d=.2); b.box(5.8, 8.8, 2.0, 2.7, .70, .75, (.44, .30, .19), skip=''); b.box(5.9, 6.0, 2.1, 2.6, 0, .7, (.3, .3, .3), skip=''); b.box(8.6, 8.7, 2.1, 2.6, 0, .7, (.3, .3, .3), skip=''); b.box(6.8, 7.4, 2.3, 2.34, .82, 1.20, (.04, .04, .05), skip=''); s.person(7.1, 2.95, True, face=1, c=(.35, .34, .32)); s.person(6.0, 1.5, True, face=-1); b.box(7.2, 9.3, 3.54, 3.56, 1.3, 2.4, (.60, .60, .56)); b.quad([(7.24, 3.532, 1.33), (9.26, 3.532, 1.33), (9.26, 3.532, 1.44), (7.24, 3.532, 1.52)], (.26, .40, .50)); z0 = 1.56
    for hz in (.17, .14, .21, .16):
        x0 = 7.24
        while x0 < 9.20: w_ = min(r.uniform(.10, .30), 9.26-x0); t = r.uniform(-.012, .012); b.quad([(x0, 3.53, z0), (x0+w_-.022, 3.53, z0), (x0+w_-.022+t, 3.53, z0+hz-.025), (x0+t, 3.53, z0+hz-.025)], r.choice([(.62, .54, .38), (.62, .54, .38), (.60, .48, .44), (.40, .52, .34), (.52, .52, .50)])); x0 += w_
        z0 += hz+.02
    for i in range(12):
        for j in range(4):
            if r.random() < .88: s.paper(.42+.325*i+r.uniform(-.01, .01), .19, .98+.42*j+r.uniform(-.01, .01), .28, .38, r.choice([(.74, .73, .68), (.74, .73, .68), (.72, .66, .22), (.52, .68, .50), (.70, .50, .52)]), r.randint(4, 7))
    s.pic('배너 커피', 6.6, 1.2, .01, .1, h=.01); b.glass = 0; s.shell((.50, .44, .34), (.52, .48, .40), .50, bc=(.44, .38, .29)); s.glazing(.22, 4.5, .5, 3.3, 3, (.50, .50, .50), mid=(2.75,), f=.06); s.glazing(4.5, 5.8, .02, 3.3, 1, (.50, .50, .50), door=(0,), mid=(2.4,), f=.07); s.glazing(5.8, 9.78, .5, 3.3, 3, (.50, .50, .50), mid=(2.75,), f=.06); s.txt(5, 5.88, 9.72, .60, .36); s.txt(5, .28, 4.44, .58, .36); s.txt(5, .28, 4.44, 2.82, .40)
SHOPS = [s0, s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11]
SG = [.95, .55, .35, .55, .45, .6, .8, 1.3, .9, .4, 1.1, .8]
def gb(a, r):
    h, w = a.shape[:2]; q = np.fft.fftfreq(h)[:, None]**2+np.fft.rfftfreq(w)[None]**2; g = np.exp(-2*(math.pi*r)**2*q); return np.stack([np.fft.irfft2(np.fft.rfft2(a[..., i])*g, s=(h, w)) for i in range(a.shape[2])], -1).astype(np.float32)
def shop(k, samples=128):
    t0 = time.time(); s = Shop(k); SHOPS[k](s); S = scene(1.05, .85, .35); im = bpy.data.images.load(os.path.join(TMP, 'signs.webp')); ig = bpy.data.images.load(os.path.join(TMP, 'strips.png'))
    for q, nm, i in ((s.b, 'b', None), (s.t, 't', im), (s.g, 'g', ig)):
        if q.f: o = bpy.data.objects.new(nm, mesh(q, nm, material(i, nm == 'g'))); S.collection.objects.link(o)
    S.cycles.sample_clamp_indirect = 6; C, N, D, wal, emi = shoot(S, 10, 5, 1024, 512, os.path.join(TMP, f's{k}.exr'), samples); gl = np.clip(D[..., 0], 0, 1)[..., None]; h, w = C.shape[:2]; C = np.clip(C, 0, 30); e = SG[k]
    inn = C*gl; inn = np.where(inn > .55, .55+(1-np.exp(-(inn-.55)*1.15))*.42, inn); bloom = gb(np.clip(C-.8, 0, 6)*gl, 5)*.10+gb(np.clip(C-.8, 0, 6)*gl, 18)*.10
    z = (1-(np.arange(h)+.5)/h)[:, None, None]*5; refl = .012+.020*np.clip(pn(h, w, 1.6, 900+k), 0, 2)[..., None]*np.clip(z/3.3, 0, 1); rr = np.random.default_rng(970+k); sky = np.ones((h, w), np.float32); xx = (np.arange(w)+.5)/w*10
    for _ in range(11): x0 = rr.uniform(-1, 10); ww = rr.uniform(.5, 2.0); top = rr.uniform(1.5, 3.2); sky = np.minimum(sky, 1-((np.abs(xx-x0-ww/2) < ww/2)[None]*(z[..., 0] < top))*rr.uniform(.6, .95))
    sky = gb(sky[..., None]*np.clip((z-.9)/2.4, 0, 1), 3.0); inn = gb(inn, .55)*(1+.045*pn(h, w, .8, 975+k)[..., None]); inn = inn*np.array((.90, .92, .91))+(refl+.052*sky)*np.array((.82, .95, 1.08)); ext = C*(1+(.05*pn(h, w, 1.4, 910+k)+.035*pn(h, w, .5, 920+k))[..., None]); dr = drip(np.clip((np.roll(z, 0)[..., 0] > 3.32)*(z[..., 0] < 3.36), 0, 1)*np.ones((h, w)), 5, 930+k, (.2, .9), 2.2)
    dirt = np.clip(np.exp(-z[..., 0]/.28)*(.55+.25*pn(h, w, 1.0, 940+k))+.40*dr+.16*sm(pn(h, w, 1.1, 950+k, 1, .2), .8, 2), 0, .8)*e; ext = ext*(1-dirt[..., None]*.62)+np.array((.075, .062, .048))*dirt[..., None]*.62; out = ext*(1-gl)+inn*gl+bloom*(.35+.65*gl)
    m = np.clip(gl[..., 0]*(.55+.60*np.clip(inn.max(-1)*1.5, 0, 1))*(.10 if k == 7 else 1)+np.clip(emi, 0, 1)*.5*(1-gl[..., 0])+np.clip(bloom.mean(-1)*1.2, 0, .4), 0, 1); mk = np.stack([m, m*0, m*0], -1); keep('shop_a', k, enc(out)); keep('shop_m', k, u8(mk)); print(f'가게 {k}: 면 {len(s.b.f)}, 안쪽 {float((inn*gl).sum()/max(1, gl.sum())/3):.3f}, {time.time()-t0:.1f}s')
if __name__ == '__main__':
    av = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; ids = [int(x) for x in av if x.isdigit()]
    if 'shop' in av:
        strips()
        for k in ids or range(12): shop(k)
        pack(1024, 512, 12, 'shop_a:90:808080', 'shop_m:85:000000')
    else:
        for k in ids or range(12): (again if 'fin' in av else facade)(k)
        pack(1024, 1024, 12, 'fac_a:90:808080', 'fac_n:90:8080c0', 'fac_m:85:000000')
