# 런보드 서울 재질 타일 0~21 (Blender 파이썬의 numpy 로 합성). 산출물: assets/tex/tiles_a.webp, tiles_n.webp
# 재질마다 색(선형), 높이(m), 거칠기를 1024 로 만들고 512 로 줄인다. 모두 사방으로 이어진다.
# 실행: Blender -b --factory-startup -P tiles.py            전부
#       Blender -b --factory-startup -P tiles.py -- 3 15    고른 번호만 다시 만들고 묶기
import sys, os, math, subprocess, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'assets', 'tex'); TMP = os.path.join(__import__('tempfile').gettempdir(), 'runboard-seoul', 'tile')
os.makedirs(TMP, exist_ok=True); n = 1024
SIZE = [1.0, 2.0, 3.0, 4.0, 2.4, 1.2, 1.2, 1.0, 1.2, 4.0, 3.0, 3.0, 3.0, 2.0, 1.0, 2.0, 1.2, 4.0, 1.0, 1.0, 1.0, .5]
NAME = 'plain metal concrete ashlar paving giwa dancheong wood brick stucco panel rubble soil lawn bark asphalt sidewalk rock planks shutter whitetile fabric'.split()
Y, X = np.mgrid[0:n, 0:n].astype(np.float32); U = (X+.5)/n; V = 1-(Y+.5)/n    # U 오른쪽, V 위쪽. 그림의 맨 윗줄이 V=1
def pn(beta, seed, ax=1.0, ay=1.0, lo=0, hi=1e9, m=n):
    """이어지는 잡음(평균 0, 표준편차 1). ay 가 작으면 세로로, ax 가 작으면 가로로 길게 늘어난다"""
    r = np.random.default_rng(seed); f = np.fft.rfft2(r.standard_normal((m, m))); q = np.hypot(np.fft.fftfreq(m)[:, None]*m/ay*min(ax, ay), np.fft.rfftfreq(m)[None]*m/ax*min(ax, ay)); q[0, 0] = 1; g = q**(-beta); g[(q < lo) | (q > hi)] = 0; g[0, 0] = 0; a = np.fft.irfft2(f*g, s=(m, m)); return ((a-a.mean())/(a.std()+1e-9)).astype(np.float32)
def sm(a, e0, e1): t = np.clip((a-e0)/(e1-e0), 0, 1); return t*t*(3-2*t)
def c3(*c): return np.array(c, np.float32)
def base(c): return np.ones((n, n, 3), np.float32)*np.array(c, np.float32)
def mul(c, a): return c*a[..., None]
def lay(c, col, a): a = np.clip(a, 0, 1)[..., None]; return c*(1-a)+np.asarray(col, np.float32)*a
def blur(a, r):
    q = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]); g = np.exp(-2*(math.pi*q*r)**2)
    return (np.fft.irfft2(np.fft.rfft2(a)*g, s=(n, n))).astype(np.float32) if a.ndim == 2 else np.stack([blur(a[..., i], r) for i in range(a.shape[2])], -1)
def worley(gx, gy, seed, jit=.9, wx=0, wy=0, asp=1.0):
    """이어지는 보로노이. 가장 가까운 거리, 둘째와의 차이(경계까지), 칸 번호, 씨앗까지의 벡터"""
    r = np.random.default_rng(seed); px = r.random((gy, gx))*jit+(1-jit)/2; py = r.random((gy, gx))*jit+(1-jit)/2; u = U*gx+wx; v = (1-V)*gy+wy; iu = np.floor(u).astype(int); iv = np.floor(v).astype(int); f1 = np.full((n, n), 9., np.float32); f2 = f1.copy(); idc = np.zeros((n, n), int); vx = np.zeros((n, n), np.float32); vy = vx.copy()
    for b in (-2, -1, 0, 1, 2):
        for a in (-2, -1, 0, 1, 2):
            i = (iu+a) % gx; j = (iv+b) % gy; dx = u-(iu+a+px[j, i]); dy = (v-(iv+b+py[j, i]))*asp; d = np.sqrt(dx*dx+dy*dy); k = d < f1; f2 = np.where(k, f1, np.minimum(f2, d)); idc = np.where(k, j*gx+i, idc); vx = np.where(k, dx, vx); vy = np.where(k, dy, vy); f1 = np.minimum(f1, d)
    return f1, f2-f1, idc, vx, vy
def rnd(seed, k, m, s=1.0): return np.random.default_rng(seed).standard_normal((k, m) if m > 1 else k).astype(np.float32)*s
def slope(h, size): d = size/n; return -(np.roll(h, -1, 1)-np.roll(h, 1, 1))/(2*d), (np.roll(h, -1, 0)-np.roll(h, 1, 0))/(2*d)
def ao(h, r, k): return np.clip(1-k*np.clip(blur(h, r)-h, 0, None), .35, 1)
def strokes(pts, cols, hs, w):
    """작은 붓질을 한꺼번에 찍는다. pts (N, P, 2) 화소 좌표, cols (N,3), hs (N,) 높이, w 굵기(화소). 높이 순서로 덮는다"""
    o = np.argsort(hs); pts = pts[o]; cols = cols[o]; hs = hs[o]; N, P, _ = pts.shape; ci = np.full((n, n), -1, int); tt = np.zeros((n, n), np.float32); t = np.broadcast_to(np.linspace(0, 1, P), (N, P)); idx = np.broadcast_to(np.arange(N)[:, None], (N, P))
    d = pts[:, 1:]-pts[:, :-1]; d = np.concatenate([d, d[:, -1:]], 1); d /= np.linalg.norm(d, axis=2, keepdims=True)+1e-6; nr = np.stack([-d[..., 1], d[..., 0]], -1); ss = np.zeros((n, n), np.float32); K = max(1, int(math.ceil(w))); ks = np.linspace(-.5, .5, K*2+1)*w
    # 획마다 순서를 지키려고 획 번호 순으로 펼친다
    allp = (pts[:, :, None, :]+nr[:, :, None, :]*ks[None, None, :, None]*(1-.75*t[:, :, None, None]**2)); q = np.round(allp).astype(int) % n; ii = np.repeat(idx[:, :, None], len(ks), 2).ravel(); T = np.repeat(t[:, :, None], len(ks), 2).ravel(); S = np.broadcast_to(ks/w*2, allp.shape[:3]).ravel(); yy = q[..., 1].ravel(); xx = q[..., 0].ravel(); ci[yy, xx] = ii; tt[yy, xx] = T; ss[yy, xx] = S; m = ci >= 0; return m, np.where(m[..., None], cols[np.maximum(ci, 0)], 0), np.where(m, hs[np.maximum(ci, 0)], 0), tt, ss

# ---------------------------------------------------------------- 재질마다 (색, 높이 m, 거칠기)
def plain(): return mul(base((.80, .80, .795)), 1+.012*pn(1.4, 1)+.008*pn(.3, 2)), .00012*pn(.6, 3), .60+.03*pn(1.2, 4)
def metal():
    a = pn(1.5, 11); b = pn(.7, 12, .02, 1); s = sm(pn(1.2, 13), 1.2, 2.2); return mul(base((.80, .80, .80)), 1+.022*a+.018*b-.10*s), .00016*pn(1.8, 14)*3+.00002*b, .38+.05*a+.05*s+.02*b
def concrete():
    c = mul(base((.80, .795, .78)), 1+.050*pn(1.6, 21)+.028*pn(.8, 22)+.020*pn(.1, 23)); h = .0012*pn(1.2, 24)+.0004*pn(.3, 25); x = U*3; y = V*3
    for q, w in ((np.abs((x+.75) % 1.5-.75), 1), (np.abs((y+.5) % 1.0-.5), .8)): e = np.exp(-(q/.006)**2); c = mul(c, 1-.22*e*w); h -= .003*e*w; c = mul(c, 1-.05*np.exp(-q/.05))
    r = np.sqrt((x % .75-.375)**2+(y % 1.0-.25)**2); k = 1-sm(r, .012, .016); c = mul(c, 1-.45*k); h -= .008*k; f, e, i, *_ = worley(46, 46, 26); on = rnd(27, 46*46, 1)[i] > 1.55; k = on*(1-sm(f, .08, .16)); c = mul(c, 1-.42*k); h -= .003*k
    s = np.clip(pn(1.1, 28, 1, .10), 0, 3)*sm(pn(1.6, 29), -.2, 1.2); c = mul(c, 1-.050*s); return c, h, .85+.03*pn(1, 30)
def courses(rows, per, seed, jx=.22, jy=.10):
    """줄마다 돌 폭이 다른 쌓기. 돌 번호, 가장자리까지 거리(m 비율), 돌 안 좌표"""
    r = np.random.default_rng(seed); hh = 1+jy*r.uniform(-1, 1, rows); yb = np.concatenate([[0], np.cumsum(hh/hh.sum())]); idc = np.zeros((n, n), int); dx = np.zeros((n, n), np.float32); dy = dx.copy(); cx = dx.copy(); cy = dx.copy(); row = np.clip(np.searchsorted(yb, 1-V[:, 0], 'right')-1, 0, rows-1)
    for j in range(rows):
        w = 1+jx*r.uniform(-1, 1, per); xb = np.concatenate([[0], np.cumsum(w/w.sum())]); off = (j % 2)*.5/per+r.uniform(-.06, .06)/per*2; m = np.where(row == j)[0]; u = (U[0]+off) % 1; k = np.clip(np.searchsorted(xb, u, 'right')-1, 0, per-1); a = u-xb[k]; b = xb[k+1]-u; idc[m] = j*per+k; dx[m] = np.minimum(a, b); cx[m] = (a-b)/(a+b); v = (1-V[m, 0]); dy[m] = np.minimum(v-yb[j], yb[j+1]-v)[:, None]; cy[m] = ((2*v-yb[j]-yb[j+1])/(yb[j+1]-yb[j]))[:, None]
    return idc, dx, dy, cx, cy
def ashlar():
    S = 4.0; warp = .0010; i, dx, dy, cx, cy = courses(8, 4, 31, .20, .06); d = np.minimum(dx, dy)*S+.0025*pn(1.0, 32); K = 32; e = sm(d, .003, .010); R = np.random.default_rng(33); tone = 1+.10*R.standard_normal(K); tone[R.random(K) < .12] *= .80; hue = np.stack([1+.012*R.standard_normal(K), np.ones(K), 1-.020*R.standard_normal(K)], -1); warm = R.random(K) < .20; hue[warm] *= (1.035, 1.0, .91)
    c = base((.500, .468, .415))*(tone[:, None]*hue)[i]; f, ed, wi, *_ = worley(150, 150, 34, .95); pit = 1-sm(f, .10, .42); dens = sm(pn(1.2, 35), -.8, .8)*(.55+.45*R.random(K))[i]; g1 = pn(.1, 36, lo=n*.12); g2 = pn(.3, 37, lo=n*.05, hi=n*.2); c = mul(c, 1+.050*g1-.15*sm(g2, 1.5, 2.4)+.07*sm(-g2, 1.6, 2.4)); c = mul(c, 1-.20*pit*dens); lo = pn(1.5, 38); c = mul(c, 1+.045*lo+.03*pn(1.0, 39))
    st = np.clip(pn(1.2, 40, 1, .14), 0, 2.5)*sm(pn(1.7, 41), -.1, 1.4); c = lay(c, (.17, .155, .13), .16*st); bl = sm(pn(1.4, 42), 1.1, 2.3)*sm(pn(.5, 43), -.6, .8); c = lay(c, (.20, .19, .165), .45*bl); ir = sm(pn(1.3, 44, 1, .3), 1.7, 2.6); c = lay(c, (.42, .27, .15), .30*ir)
    c = c*e[..., None]+(1-e[..., None])*c3(.20, .185, .16)*(1+.10*g1)[..., None]; c = mul(c, 1-.10*np.exp(-d/.014)*e); h = .012*sm(d, .0, .030)+.006*(1-cx**4)*(1-cy**4)-.0036*pit*dens+.0014*pn(.9, 45)+.0004*g1; h += (rnd(46, K, 1, .004)[i]); h = np.where(d < .003, h-.004, h); return c, h, .80+.04*pn(1, 47)+.08*(1-e)
def paving():
    S = 2.4; r = np.floor(V*4).astype(int) % 4; u = U*4+.5*(r % 2); k = np.floor(u).astype(int) % 4; d = np.minimum(np.minimum(u % 1, 1-u % 1), np.minimum(V*4 % 1, 1-V*4 % 1))*.6+.0008*pn(.9, 51); i = r*4+k; e = sm(d, .0022, .0055); R = np.random.default_rng(52); t = 1+.075*R.standard_normal(16); hu = np.stack([1+.014*R.standard_normal(16), np.ones(16), 1-.022*R.standard_normal(16)], -1); c = base((.430, .412, .385))*(t[:, None]*hu)[i]
    g = pn(.05, 53, lo=n*.16); g2 = pn(.2, 54, lo=n*.07, hi=n*.24); c = mul(c, 1+.055*g-.22*sm(g2, 1.35, 2.2)+.12*sm(-g2, 1.4, 2.3)); c = mul(c, 1+.05*pn(1.5, 55)+.03*pn(.9, 56)); f, ed, wi, *_ = worley(11, 11, 57); gum = (R.random(121)[wi] < .13)*(1-sm(f*(1+.25*pn(.9, 50)), .035, .075)); c = lay(c, (.15, .145, .14), .42*gum); c = c*e[..., None]+(1-e[..., None])*c3(.13, .115, .095); c = mul(c, 1-.12*np.exp(-d/.010)*e); h = .0035*sm(d, .001, .007)+.00035*pn(.6, 58)+rnd(59, 16, 1, .0012)[i]; return c, h, .76+.05*pn(1.2, 60)+.10*(1-e)-.10*gum
def giwa():
    S = 1.2; p = .3; x = (U*S) % p-p/2; y = V*S; R = np.random.default_rng(61); ku = np.floor(U*4).astype(int) % 4; a = np.abs(x); rr = .072; conv = a < rr; hs = np.where(conv, .030+np.sqrt(np.clip(rr*rr-x*x, 0, None)), 0); w = np.clip((a-rr)/(p/2-rr), 0, 1); hc = .034*(1-w)**1.8     # 암키와: 가운데(골)가 낮다
    va = (y+.0) % .3/.3; ra = np.floor(y/.3).astype(int) % 4; vs = (y+.15) % .3/.3; rs = np.floor((y+.15)/.3).astype(int) % 4; h = np.where(conv, hs+.006*(1-vs), hc+.018*(1-va)); ia = 16+ra*4+np.floor(U*4+.5).astype(int) % 4; isx = rs*4+ku; i = np.where(conv, isx, ia); t = 1+.085*R.standard_normal(32); t[R.random(32) < .12] *= 1.18; hu = np.stack([1+.010*R.standard_normal(32), np.ones(32), 1+.014*R.standard_normal(32)], -1)
    c = base((.150, .155, .160))*(t[:, None]*hu)[i]; c = mul(c, 1+.13*pn(1.3, 62)+.09*pn(.8, 63)+.05*pn(.2, 64)); li = sm(pn(1.0, 65), 1.0, 2.0)*sm(pn(.4, 66), -.5, 1); c = lay(c, (.34, .34, .31), .42*li); mo = sm(pn(1.4, 67), .9, 2.0)*(~conv); c = lay(c, (.085, .095, .06), .5*mo)
    ea = np.exp(-((va)*.3/.010)); es = np.exp(-(vs*.3/.006)); c = mul(c, np.where(conv, 1+.18*es, 1+.22*ea)); da = np.exp(-((1-va)*.3/.022)); ds = np.exp(-((1-vs)*.3/.007)); c = mul(c, np.where(conv, 1-.50*ds, 1-.55*da)); side = np.exp(-(a-rr)/.016)*(~conv); c = mul(c, 1-.50*side); c = mul(c, np.where(conv, 1.22-.45*(a/rr)**2, .60+.20*(1-w))); h += .0007*pn(1.0, 68)+.0004*pn(.4, 69); return c, h, .70+.06*pn(1, 70)+.10*li
def dancheong():
    S = 1.2; Hb = .40; x = U*S; y = V*Hb; g0 = c3(.078, .270, .215); wh = c3(.60, .585, .52); bk = c3(.018, .018, .02); rd = c3(.36, .050, .028); og = c3(.50, .145, .042); ye = c3(.54, .32, .070); bl = c3(.040, .092, .27); lb = c3(.20, .37, .46); lg = c3(.16, .37, .215); pk = c3(.72, .40, .33); c = base(g0); px = .0016
    def put(d, col): nonlocal c; c = lay(c, col, sm(-d, -px, px))
    def ring(cx, cy, r): return np.hypot(x-cx, y-cy)-r
    cy = Hb/2; hw = .052                                     # 가운데 연꽃과 좌우 휘
    for cx in (.6,):
        X0 = np.abs(x-cx); q = np.hypot(X0*.92, (y-cy)*1.0)
        for r, col in ((.352, bk), (.347, wh), (.340, rd), (.314, wh), (.309, og), (.285, wh), (.280, ye), (.258, wh), (.253, lg), (.231, wh), (.226, bl), (.203, wh), (.198, g0)): put(np.maximum(q+.013*np.cos((y-cy)*2*math.pi/.112)-r, np.abs(y-cy)-.168), col)
        for ring_r, k, pr, cols in ((.128, 10, .046, (bk, wh, bl, lb)), (.092, 8, .044, (bk, wh, rd, og)), (.054, 8, .030, (bk, wh, og, ye))):
            for s, col in zip((1.10, 1.0, .84, .50), cols):
                d = np.full((n, n), 9., np.float32)
                for j in range(k): t = 2*math.pi*(j+.5*(k == 8))/k; d = np.minimum(d, ring(cx+ring_r*math.cos(t), cy+ring_r*math.sin(t), pr*s))
                put(d, col)
        put(ring(cx, cy, .038), bk); put(ring(cx, cy, .034), wh); put(ring(cx, cy, .029), lg)
        for j in range(6): t = j*math.pi/3; put(ring(cx+.016*math.cos(t), cy+.016*math.sin(t), .0055), ye)
        put(ring(cx, cy, .006), ye)
    for cx in (0., S):                                        # 이음 자리의 반쪽 꽃
        for r, col in ((.070, bk), (.066, wh), (.058, og), (.044, ye), (.028, rd), (.012, wh)): put(np.abs(x-cx)+np.abs(y-cy)*.9-r*1.25, col)
        for sx in (-1, 1):
            for r, col in ((.030, bk), (.027, wh), (.022, lb), (.012, bl)): put(np.hypot(x-cx, y-cy-sx*.105)-r, col)
    e = np.minimum(y, Hb-y)
    for w, col in ((.032, bk), (.028, wh), (.021, rd), (.0085, bk)): put(e-w, col)
    c = mul(c, 1+.07*pn(1.3, 71)+.04*pn(.6, 72)); fd = sm(pn(1.2, 73), .7, 2.2); c = lay(c, (.30, .30, .26), .28*fd); wo = sm(pn(.7, 74, .25, 1), 1.9, 2.5); c = lay(c, (.22, .15, .10), .55*wo); lu = c.mean(-1, keepdims=True); c = lu+(c-lu)*.90; return c, .0004*pn(.9, 75, .3, 1)-.0008*wo, .64+.05*pn(1, 76)
def wood():
    g = pn(1.0, 81, 1, .035)+.6*pn(.6, 82, 1, .02); c = mul(base((.80, .795, .78)), 1+.038*g+.04*pn(1.5, 83)); q = np.abs(pn(1.15, 84, 1, .045)); m = sm(pn(1.5, 85, 1, .4), .55, 1.3); k = (1-sm(q, 0, .030))*m; c = mul(c, 1-.55*k); w = sm(pn(.8, 86, 1, .2), 1.7, 2.4); c = mul(c, 1-.20*w); return c, .0005*g-.0035*k-.0003*w, .70+.05*pn(1.2, 87)+.08*k
def bricks(nx, ny, gap, off, seed, S, wob=.0008):
    r = np.floor(V*ny).astype(int) % ny; u = U*nx+off*(r % 2); k = np.floor(u).astype(int) % nx; d = np.minimum(np.minimum(u % 1, 1-u % 1)*S/nx, np.minimum(V*ny % 1, 1-V*ny % 1)*S/ny)+wob*pn(.9, seed); return r*nx+k, d
def brick():
    S = 1.2; i, d = bricks(6, 18, .01, .5, 91, S, .0011); K = 108; R = np.random.default_rng(92); e = sm(d, .0038, .0066); t = 1+.15*R.standard_normal(K); t[R.random(K) < .07] *= .55; t[R.random(K) < .05] *= 1.3; hu = np.stack([1+.05*R.standard_normal(K), 1+.07*R.standard_normal(K), 1+.09*R.standard_normal(K)], -1); c = base((.355, .140, .092))*(np.clip(t, .4, 1.6)[:, None]*hu)[i]; c = mul(c, 1+.09*pn(.9, 93)+.07*pn(.2, 94)); sp = sm(pn(.3, 95, lo=60, hi=240), 1.7, 2.4); c = mul(c, 1-.45*sp); mo = mul(base((.36, .345, .315)), 1+.07*pn(.4, 96)+.06*pn(1.4, 97)); c = c*e[..., None]+mo*(1-e[..., None]); ef = sm(pn(1.3, 98), 1.1, 2.2); c = lay(c, (.52, .47, .43), .22*ef); c = mul(c, 1+.05*pn(1.6, 99)); h = .0045*sm(d, .003, .0085)+.0005*pn(.6, 100)-.0012*sp+rnd(101, K, 1, .0009)[i]; return c, h, .86+.04*pn(1, 102)
def stucco():
    c = mul(base((.80, .795, .775)), 1+.045*pn(1.6, 111)+.022*pn(.8, 112)+.014*pn(.1, 113)); s = np.clip(pn(.9, 114, 1, .07), 0, 3); m = sm(pn(1.7, 115), -.3, 1.3); c = lay(c, (.36, .34, .30), .12*s*m); q = sm(pn(1.8, 116), 1.15, 1.22); c = mul(c, 1-.06*q); k = np.abs(pn(1.3, 117)); k = (1-sm(k, 0, .010))*sm(pn(1.8, 118), .7, 1.4); c = mul(c, 1-.5*k); return c, .0011*pn(.7, 119)+.0012*q-.002*k, .88+.03*pn(1, 120)
def panel():
    S = 3.0; x = U*3 % 1; y = V*3 % 1; d = np.minimum(np.minimum(x, 1-x), np.minimum(y, 1-y)); i = (np.floor(V*3).astype(int) % 3)*3+np.floor(U*3).astype(int) % 3; e = sm(d, .003, .008); t = 1+rnd(121, 9, 1, .022); c = mul(base((.80, .80, .80)), t[i]*(1+.018*pn(1.6, 122)+.008*pn(.4, 123))); s = np.clip(pn(1.0, 124, 1, .05), 0, 3)*np.exp(-(1-y)/.35); c = mul(c, 1-.040*s); c = c*(.22+.78*e)[..., None]; bu = (1-(2*x-1)**2)*(1-(2*y-1)**2); h = .006*sm(d, .002, .012)+.0016*bu*rnd(125, 9, 1)[i]+.0009*pn(2.3, 126); return c, h, .45+.03*pn(1.2, 127)+.2*(1-e)
def rubble():
    S = 3.0; wx = blur(.15*pn(2.3, 131), 5); wy = blur(.15*pn(2.3, 132), 5); f, ed, i, vx, vy = worley(7, 9, 133, .74, wx, wy, .92); f2, e2, i2, *_ = worley(26, 26, 134); K = 63; R = np.random.default_rng(135); d = blur(ed, 2.5)*S/8*.5+.0012*pn(1.2, 129); e = sm(d, .008, .024); t = np.clip(1+.17*R.standard_normal(K), .5, 1.5); hu = np.stack([1+.020*R.standard_normal(K), np.ones(K), 1-.035*R.standard_normal(K)], -1); c = base((.400, .372, .325))*(t[:, None]*hu)[i]; c = mul(c, 1+.13*pn(1.2, 136)+.08*pn(.7, 137)+.06*pn(.1, 138, lo=90)); li = sm(pn(1.0, 139), 1.0, 1.8)*sm(pn(.4, 140), -.4, .8); c = lay(c, (.50, .50, .43), .45*li); st = np.clip(pn(1.1, 141, 1, .2), 0, 2.4)*sm(pn(1.6, 142), 0, 1.3); c = lay(c, (.13, .12, .10), .22*st)
    gap = base((.115, .10, .080)); gap = mul(gap, 1+.3*pn(.6, 143)); gm = sm(pn(1.3, 144), .2, 1.2)[..., None]; gap = gap*(1-gm)+c3(.085, .11, .040)*gm; pe = (e2*S/26 > .016)*(R.random(676)[i2] < .35); gap = np.where(pe[..., None], c*.62, gap); c = c*e[..., None]+gap*(1-e[..., None]); c = mul(c, 1-.22*np.exp(-d/.030)*e); tx = rnd(145, K, 1, .22)[i]; ty = rnd(146, K, 1, .22)[i]; h = .055*(1-np.exp(-np.clip(d, 0, None)/.035))+(vx*tx+vy*ty)*S/8*.55*e+.006*pn(1.25, 147)+.0016*pn(.5, 148)+.012*pe*(1-e); return c, h, .88+.03*pn(1, 149)
def scatter(seed, N, L, w, cols, bend=.3, P=16, hz=(0, 1), tone=.12):
    R = np.random.default_rng(seed); p = R.random((N, 2))*n; a = R.random(N)*2*math.pi; b = R.normal(0, bend, N); l = L*(.55+.75*R.random(N)); t = np.linspace(-.5, .5, P); th = a[:, None]+b[:, None]*t[None]; st = l[:, None]/P; pts = np.stack([p[:, :1]+np.cumsum(np.cos(th)*st, 1), p[:, 1:]+np.cumsum(np.sin(th)*st, 1)], -1); C = np.asarray(cols, np.float32)[R.integers(0, len(cols), N)]*(1+tone*R.standard_normal((N, 1))).clip(.4, 1.8); return strokes(pts, C.astype(np.float32), R.uniform(*hz, N), w)
def petals(c, h, N, seed, s=(8, 12), cols=((.72, .44, .48), (.78, .56, .58), (.80, .66, .66), (.62, .38, .40)), al=.95):
    """떨어진 벚꽃잎. 끝이 살짝 갈라진 작은 타원"""
    R = np.random.default_rng(seed); c = c.copy(); h = h.copy()
    for _ in range(N):
        q = R.uniform(*s); x0, y0 = R.random(2)*n; a = R.random()*6.283; k = int(q*1.3)+2; gy, gx = np.mgrid[-k:k+1, -k:k+1].astype(np.float32); u = gx*math.cos(a)+gy*math.sin(a); v = -gx*math.sin(a)+gy*math.cos(a); sq = R.uniform(.45, 1); d = np.sqrt((u/(q*.62*sq))**2+(v/q)**2)-1+.35*np.exp(-(u/(q*.10))**2)*np.clip(v/q-.72, 0, 1)*4; m = np.clip(.5-d*q*.35, 0, 1)*al; iy = (int(y0)+np.arange(-k, k+1)) % n; ix = (int(x0)+np.arange(-k, k+1)) % n; g = np.ix_(iy, ix); col = np.array(cols[R.integers(len(cols))], np.float32)*R.uniform(.80, 1.08); sh = np.clip(.5-(np.sqrt(((u-1.5)/(q*.62*sq))**2+((v-2)/q)**2)-1)*q*.25, 0, 1)*.30; c[g] = c[g]*(1-sh[..., None]*(1-m[..., None])); shade = 1-.16*np.clip(-v/q, 0, 1)+.05*np.clip(u/q, -1, 1); c[g] = c[g]*(1-m[..., None])+(col*shade[..., None])*m[..., None]; h[g] = h[g]*(1-m)+(h[g].mean()+.0025*(1-(d+1)**2*.6))*m
    return c, h
def soil():
    S = 3.0; c = mul(base((.185, .132, .086)), 1+.16*pn(1.2, 151)+.12*pn(.5, 152)+.08*pn(.05, 153)); dk = sm(pn(1.4, 154), .3, 1.6); c = lay(c, (.10, .072, .048), .5*dk); h = .010*pn(1.4, 155)+.0026*pn(.7, 156)
    for g, s, hh in ((44, 157, .006), (96, 158, .003)): f, e, i, vx, vy = worley(g, g, s, .95); R = np.random.default_rng(s+50); on = R.random(g*g)[i] < .12; rr = (.18+.22*R.random(g*g))[i]; m = on*(1-sm(f, rr*.8, rr)); col = c3(.215, .185, .150)*(1+.22*R.standard_normal((g*g, 1)))[i]*np.array((1, .98, .94)); c = c*(1-m[..., None])+col*m[..., None]; h += hh*m*np.sqrt(np.clip(1-(f/rr)**2, 0, 1)); c = mul(c, 1-.25*on*(1-sm(np.abs(f-rr), 0, .10)))
    for sd, N, L, w, cols in ((160, 900, 34, 1.7, [(.20, .13, .075), (.13, .085, .05), (.27, .19, .11)]), (161, 210, 26, 9, [(.26, .15, .065), (.19, .10, .045), (.32, .21, .09), (.15, .095, .055)]), (162, 700, 24, 1.6, [(.13, .17, .045), (.19, .23, .07)])): m, col, hz, t, s = scatter(sd, N, L, w, cols, .8); col = mul(col, 1-.25*np.abs(s)); c = np.where(m[..., None], col, c); h = np.where(m, blur(h, 5)+.003+.003*hz, h)
    c, h = petals(c, h, 84, 163, (6.0, 8.5)); return c, h, .95+.02*pn(1, 164)
def lawn():
    c = mul(base((.060, .062, .026)), 1+.2*pn(1, 171)); h = .004*pn(1.3, 172); cols = [(.105, .185, .040), (.135, .225, .050), (.17, .26, .070), (.085, .15, .034), (.21, .27, .085)]; dry = [(.29, .25, .125), (.24, .195, .095)]
    lo = pn(1.6, 173)
    for k, (N, L, w) in enumerate(((16000, 42, 2.4), (15000, 46, 2.5), (12000, 48, 2.6), (7000, 44, 2.6))): m, col, hz, t, s = scatter(174+k, N, L, w, cols+dry*(3 if k < 2 else 2 if k < 3 else 1)+(cols if k > 1 else []), 1.0, tone=.20); col = mul(col, (.62+.13*k)*(.72+.42*t)*(1-.12*np.abs(s))); c = np.where(m[..., None], col, c); h = np.where(m, .004*k+.010*hz+.006*t, h)
    c = mul(c, 1+.10*lo); c *= 1.12*np.array((1, 1, 1), np.float32); c, h = petals(c, h, 60, 180, (8, 11)); return c, h, .93+.02*pn(1, 181)
def bark():
    S = 1.0; wx = .5*pn(1.5, 191, 1, .5); f, ed, i, vx, vy = worley(11, 4, 192, .85, wx, .5*pn(1.5, 193), .55); r1 = np.abs(pn(1.05, 194, 1, .20)); fis = np.exp(-(r1/.16)**2); cr = np.exp(-(ed/.10)**2); f2 = np.clip(.75*fis+.65*cr, 0, 1); R = np.random.default_rng(195); t = 1+.16*R.standard_normal(44); g = pn(.9, 196, 1, .30); c = base((.185, .150, .122))*(t[i])[..., None]; c = mul(c, 1+.15*g+.08*pn(.3, 197)); c = lay(c, (.045, .034, .026), .74*f2); ln = sm(pn(1.0, 198, .10, 1), 1.55, 2.3); c = lay(c, (.29, .225, .165), .5*ln*(1-f2)); li = sm(pn(1.2, 199), 1.0, 1.9)*sm(pn(.4, 200), -.3, 1); c = lay(c, (.27, .29, .235), .42*li); h = -.013*f2+.0028*g+.0013*pn(.5, 201, 1, .5)+.0018*ln; return c, h, .92+.02*pn(1, 202)
def asphalt():
    S = 2.0; c = mul(base((.052, .051, .050)), 1+.14*pn(.6, 211)+.10*pn(.05, 212)); h = .0004*pn(.7, 213)
    for g, sd, p, rr, hh, tone in ((116, 214, .62, (.30, .50), .0024, .115), (180, 215, .55, (.26, .46), .0015, .105), (270, 216, .55, (.24, .44), .0008, .095)):
        f, e, i, vx, vy = worley(g, g, sd, .95, 0, 0, 1.0); R = np.random.default_rng(sd+90); K = g*g; on = R.random(K)[i] < p; r = R.uniform(*rr, K)[i]; ang = np.arctan2(vy, vx); fac = 1+.16*np.sin(ang*3+R.random(K)[i]*6.28)+.10*np.sin(ang*5+R.random(K)[i]*6.28); q = f/(r*fac); m = on*(1-sm(q, .72, 1.02)); L = tone*np.exp(.42*R.standard_normal(K)); hue = np.stack([1+.05*R.standard_normal(K), np.ones(K), 1-.05*R.standard_normal(K)], -1); warm = R.random(K) < .10; hue[warm] *= (1.22, 1.02, .82); L[R.random(K) < .03] *= 1.7; col = (np.clip(L, .035, .30)[:, None]*hue)[i]; c = c*(1-m[..., None])+col*m[..., None]; tx = R.normal(0, .5, K)[i]; ty = R.normal(0, .5, K)[i]; h = np.where(m > .5, h.mean()+hh*(1-q**2*.55)+(vx*tx+vy*ty)*S/g*.35, h); ri = on*np.exp(-((q-1.05)/.12)**2); c = mul(c, 1-.25*ri)
    c = mul(c, 1+.045*pn(1.5, 217)+.03*pn(.9, 218)); c *= .093/c.mean(); return c, h, .86+.03*pn(.8, 219)-.05*sm(c.mean(-1), .1, .25)
def sidewalk():
    S = 1.2; a = 12; x = np.floor(U*a).astype(int); y = np.floor(V*a).astype(int); k = (x-y) % 4; bx = np.where(k == 1, x-1, x) % a; by = np.where(k == 2, y-1, y) % a; hor = k < 2; i = by*a+bx; u = U*a % 1; v = V*a % 1; lx = np.where(hor, np.where(k == 0, u, u+1), u); ly = np.where(hor, v, np.where(k == 3, v, v+1)); W = np.where(hor, 2, 1); H = np.where(hor, 1, 2); d = np.minimum(np.minimum(lx, W-lx), np.minimum(ly, H-ly))*S/a+.0005*pn(.8, 221); e = sm(d, .0014, .0034); R = np.random.default_rng(222); K = a*a; tn = np.array([(.40, .385, .36), (.32, .31, .295), (.235, .23, .225), (.44, .405, .355)], np.float32)[R.choice(4, K, p=[.42, .30, .16, .12])]; tn = tn*(1+.05*R.standard_normal((K, 1))); c = tn[i].astype(np.float32)
    g = pn(.05, 223, lo=n*.13); g2 = pn(.2, 224, lo=n*.06, hi=n*.2); c = mul(c, 1+.09*g-.20*sm(g2, 1.4, 2.3)+.16*sm(-g2, 1.5, 2.4)); c = mul(c, 1+.07*pn(1.3, 225)+.04*pn(.7, 226)); f, ed, wi, *_ = worley(6, 6, 227); gum = (R.random(36)[wi] < .16)*(1-sm(f*(1+.25*pn(.9, 233)), .03, .065)); c = lay(c, (.12, .118, .115), .42*gum); sand = mul(base((.17, .15, .12)), 1+.2*pn(.4, 228)); ms = sm(pn(1.4, 229), .9, 1.7)[..., None]; sand = sand*(1-ms)+c3(.075, .10, .035)*ms; c = c*e[..., None]+sand*(1-e[..., None]); c = mul(c, 1-.14*np.exp(-d/.006)*e); h = .0032*sm(d, .0008, .0065)+.00035*pn(.4, 230)+rnd(231, K, 1, .0007)[i]; return c, h, .82+.04*pn(1, 232)+.1*(1-e)-.12*gum
def rock():
    S = 4.0; a = pn(1.55, 241); r1 = np.abs(pn(1.9, 242)); f, ed, i, vx, vy = worley(9, 7, 246, .95, .42*pn(1.9, 247), .42*pn(1.9, 248)); cr = np.exp(-(r1/.018)**2)*sm(pn(1.6, 244), -.4, .6)+.9*np.exp(-(ed/.035)**2)*sm(pn(1.6, 245), -.5, .5); tx = rnd(249, 63, 1, .30)[i]; ty = rnd(250, 63, 1, .30)[i]; c = mul(base((.385, .352, .305)), 1+.13*a+.09*pn(1.0, 251)+.07*pn(.3, 252)+.05*pn(.05, 253, lo=120)); c = mul(c, (1+rnd(254, 63, 1, .11))[i]); c = lay(c, (.10, .088, .072), .72*np.clip(cr, 0, 1)); bk = np.clip(pn(1.1, 255, 1, .22), 0, 2.5)*sm(pn(1.6, 256), 0, 1.4); c = lay(c, (.12, .11, .095), .30*bk); li = sm(pn(1.0, 257), 1.0, 1.9)*sm(pn(.35, 258), -.4, .9); c = lay(c, (.50, .50, .42), .42*li); mo = sm(pn(1.5, 259), 1.2, 2.2); c = lay(c, (.10, .125, .05), .55*mo); h = .050*a+(vx*tx+vy*ty)*S/8*.35-.022*np.clip(cr, 0, 1)+.007*pn(.95, 260)+.0018*pn(.4, 261); return c, h, .88+.03*pn(1, 262)
def planks():
    S = 1.0; r = np.floor(V*6).astype(int) % 6; u = U+.5*(r % 2); du = np.minimum(u % 1, 1-u % 1)*S; dv = np.minimum(V*6 % 1, 1-V*6 % 1)*S/6; d = np.minimum(du, dv); e = sm(d, .0015, .0045); R = np.random.default_rng(271); sh = R.integers(0, n, 6); g = pn(1.05, 272, .035, 1)+.6*pn(.6, 273, .02, 1); g = np.stack([np.roll(g[y], sh[r[y, 0]]) for y in range(n)]); t = 1+.065*R.standard_normal(6); c = mul(base((.80, .79, .77)), t[r]*(1+.060*g+.03*pn(1.5, 274))); q = np.abs(pn(1.1, 275, .04, 1)); k = (1-sm(q, 0, .028))*sm(pn(1.5, 276), .4, 1.2); c = mul(c, 1-.45*k); x = (u % 1)*S; nl = np.minimum(np.abs(x-.03), np.abs(x-.97)); y1 = (V*6 % 1)*S/6; nr_ = np.minimum(np.hypot(nl, y1-.035), np.hypot(nl, y1-.132)); nm = 1-sm(nr_, .0030, .0048); c = c*(.16+.84*e)[..., None]; c = lay(c, (.22, .20, .18), .8*nm); h = .005*sm(d, .001, .006)+.0006*g-.003*k-.0008*nm+rnd(277, 6, 1, .0008)[r]; return c, h, .75+.05*pn(1.2, 278)+.1*(1-e)
def shutter():
    y = V*10 % 1; i = np.floor(V*10).astype(int) % 10; pr = np.where(y < .84, np.sqrt(np.clip(1-((y-.42)/.46)**2, 0, 1)), 0); h = .013*pr; gr = np.exp(-((y-.92)/.05)**2); t = 1+rnd(281, 10, 1, .018); c = mul(base((.80, .80, .80)), t[i]*(1+.022*pn(1.4, 282)+.018*pn(.8, 283, .1, 1))); c = mul(c, 1-.46*gr); s = np.clip(pn(1.0, 284, 1, .08), 0, 3); c = mul(c, 1-.045*s); dt = sm(pn(1.3, 285), 1.2, 2.2)*(.4+.6*(y < .25)); c = mul(c, 1-.16*dt); h += .0010*pn(1.9, 286); return c, h, .50+.05*pn(1.2, 287)+.18*gr
def whitetile():
    S = 1.0; i, d = bricks(5, 10, .004, 0, 291, S, .0002); K = 50; e = sm(d, .0014, .0030); t = 1+rnd(292, K, 1, .022); c = mul(base((.80, .81, .795)), t[i]*(1+.012*pn(1.3, 293))); g = mul(base((.44, .43, .40)), 1+.12*pn(1.2, 294)); c = c*e[..., None]+g*(1-e[..., None]); s = np.clip(pn(1.0, 295, 1, .10), 0, 3)*sm(pn(1.5, 296), -.2, 1.3); c = lay(c, (.36, .33, .28), .09*s); tx = rnd(297, K, 1, .006)[i]; ty = rnd(298, K, 1, .006)[i]; h = .0016*sm(d, .001, .0045)+(U*tx+V*ty)*0+.00012*pn(1.8, 299); return c, h, .25+.04*pn(1.2, 300)+.5*(1-e)+.06*np.clip(s, 0, 1)
def fabric():
    k = 128; a = np.sin(U*k*2*math.pi); b = np.sin(V*k*2*math.pi); w = np.where(np.sin((U+V)*k*math.pi)*np.sin((U-V)*k*math.pi) > 0, np.abs(a), np.abs(b)); c = mul(base((.80, .795, .785)), .90+.12*w+.03*pn(1.3, 301)+.025*pn(.4, 302, .1, 1)+.025*pn(.4, 303, 1, .1)); return c, .00010*w+.0032*pn(2.2, 304), .92+.02*pn(1, 305)
FN = [globals()[q] for q in NAME]; # 넓게 깔았을 때 같은 얼룩이 되풀이되어 보이지 않도록 큰 얼룩을 눌러 주는 정도
FL = {'asphalt': .72, 'soil': .5, 'lawn': .5, 'sidewalk': .5, 'paving': .35, 'rubble': .45, 'rock': .45, 'concrete': .45, 'stucco': .3, 'giwa': .45, 'ashlar': .35, 'bark': .3}
NS = dict(giwa=.80, rubble=.85, rock=.80, soil=.75, lawn=.55, bark=.85, asphalt=.9)    # 법선 세기
def down(a): return (a[0::2, 0::2]+a[1::2, 0::2]+a[0::2, 1::2]+a[1::2, 1::2])/4
def make(k):
    t0 = time.time(); c, h, r = FN[k](); S = SIZE[k]
    if NAME[k] == 'dancheong': sx, sy = slope(h, S); sy *= 1
    else: sx, sy = slope(h, S)
    if NAME[k] in ('rubble', 'rock', 'bark', 'soil', 'lawn', 'asphalt', 'ashlar', 'brick'): lv = {'rubble': (10, 10), 'rock': (14, 5), 'bark': (8, 40), 'soil': (5, 50), 'lawn': (6, 26), 'asphalt': (3, 160), 'ashlar': (5, 34), 'brick': (4, 40)}[NAME[k]]; c = mul(c, ao(h, *lv))
    if NAME[k] in FL: l = c.mean(-1); c = mul(c, 1/(1+FL[NAME[k]]*(blur(l, 80)/l.mean()-1)))
    q = NS.get(NAME[k], 1.0); sx = sx*q; sy = sy*q; L = np.sqrt(sx*sx+sy*sy+1); nx = down(sx/L); ny = down(sy/L); c = down(np.clip(c, 0, 1)); r = down(np.clip(r*np.ones((n, n), np.float32), .04, 1)); r = np.clip(r+.35*np.clip(1-np.sqrt(np.clip(nx*nx+ny*ny+down(1/L)**2, 0, 1)), 0, .4), .04, 1)
    e = np.where(c <= .0031308, c*12.92, 1.055*c**(1/2.4)-.055); (np.clip(e, 0, 1)*255+.5).astype(np.uint8).tofile(f'{TMP}/tiles_a_{k}.raw'); (np.clip(np.stack([nx*.5+.5, ny*.5+.5, r], -1), 0, 1)*255+.5).astype(np.uint8).tofile(f'{TMP}/tiles_n_{k}.raw'); print(f'타일 {k:2d} {NAME[k]:10s} 평균 {c.mean((0, 1)).round(3)}  기울기 {np.sqrt((nx**2+ny**2).mean()):.3f}  {time.time()-t0:.1f}s')
PACK = r'''
import sys, os, math; from PIL import Image
T, O, w, h, n = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); c = math.ceil(math.sqrt(n*h/w)); r = -(-n//c)      # 왼쪽 위부터 가로 c 장씩
for s in sys.argv[6:]:
    name, q, gray = s.split(':'); z = os.path.join(O, name+'.webp'); im = Image.open(z).convert('RGB') if os.path.exists(z) else None; im = im if im and im.size == (w*c, h*r) else Image.new('RGB', (w*c, h*r), tuple(int(gray[i:i+2], 16) for i in (0, 2, 4)))
    for k in range(n):
        p = os.path.join(T, f'{name}_{k}.raw')
        if os.path.exists(p): im.paste(Image.frombytes('RGB', (w, h), open(p, 'rb').read()), (w*(k % c), h*(k//c)))
    z = os.path.join(O, name+'.webp'); im.save(z+'.part', 'WEBP', quality=int(q), method=4); os.replace(z+'.part', z); print(name, os.path.getsize(os.path.join(O, name+'.webp'))//1024, 'KB')
'''
if __name__ == '__main__':
    av = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; ids = [int(x) for x in av if x.isdigit()] or range(22)
    for k in ids: make(k)
    subprocess.run(['/usr/bin/env', '-u', 'PYTHONHOME', '-u', 'PYTHONPATH', 'python3', '-c', PACK, TMP, OUT, '512', '512', '22', 'tiles_a:90:808080', 'tiles_n:90:8080c0'])
