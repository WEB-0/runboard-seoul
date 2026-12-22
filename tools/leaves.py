# 잎과 꽃 그림판. Blender로 가지 하나씩을 실제 형태로 만들고 정면에서 찍어 색, 투명도, 법선을 얻는다 (2048 x 2048, 4 x 4 칸)
# 칸: 0,1 벚꽃 가지  2 벚꽃 성긴 가지  3 떨어지는 꽃잎 뭉치  4,5 소나무 가지  6 은행·느티나무 새잎  7 넓은잎 덤불  8 개나리  9 진달래  10 마른 풀  11 푸른 풀  12~15 멀리서 보는 나무 전체(벚나무, 소나무, 느티나무, 수풀)
import bpy, math, random, os, sys, numpy as np
from mathutils import Vector, Matrix, Euler
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'tex'); TMP = os.path.join(__import__('tempfile').gettempdir(), 'runboard-seoul', 'leaves', ''); os.makedirs(TMP, exist_ok=True)
S = 512
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices: d.use = True
    sc.cycles.device = 'GPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.render.resolution_x = sc.render.resolution_y = S; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Raw'; sc.cycles.max_bounces = 4
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); c.data.type = 'ORTHO'; c.data.ortho_scale = 2; c.location = (0, -10, 0); c.rotation_euler = (math.pi/2, 0, 0); sc.collection.objects.link(c); sc.camera = c
    vl = sc.view_layers[0]; vl.use_pass_normal = True; vl.use_pass_diffuse_color = True; return sc
class B:
    def __init__(s): s.v = []; s.f = []; s.c = []
    def poly(s, pts, col): i = len(s.v); s.v += [tuple(p) for p in pts]; s.f.append(tuple(range(i, i+len(pts)))); s.c += [col]*len(pts)
    def leaf(s, M, w, l, col, fold=.18, tip=1.0, n=3):
        """접힌 잎 또는 꽃잎: 아래에서 위로 l, 폭 w"""
        for sd in (-1, 1):
            pts = [Vector((0, 0, 0))]
            for k in range(1, n+1): t = k/(n+1); pts.append(Vector((sd*w*.5*math.sin(math.pi*t**.8), abs(fold)*w*math.sin(math.pi*t), l*t)))
            pts.append(Vector((0, 0, l*tip))); q = [M @ p for p in pts]; s.poly(q if sd > 0 else q[::-1], tuple(c*random.uniform(.9, 1.06) for c in col))
    def stick(s, a, b, r0, r1, col, n=5):
        a, b = Vector(a), Vector(b); d = (b-a).normalized(); u = d.orthogonal().normalized(); v = d.cross(u)
        for k in range(n):
            t0, t1 = 2*math.pi*k/n, 2*math.pi*(k+1)/n; f = lambda t, c, r: c+(u*math.cos(t)+v*math.sin(t))*r
            s.poly([f(t0, a, r0), f(t1, a, r0), f(t1, b, r1), f(t0, b, r1)], col)
    def obj(s, name='o'):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); a = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.array([c+(1,) for c in s.c], np.float32).ravel()); m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .8; b.inputs['Specular IOR Level'].default_value = 0; at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'c'; nt.links.new(at.outputs['Color'], b.inputs['Base Color']); me.materials.append(m); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
R = random.uniform
def flower(b, p, nrm, r, col, heart=(.55, .10, .16)):
    z = Vector(nrm).normalized(); x = z.orthogonal().normalized(); y = z.cross(x); a0 = R(0, 6.28)
    for k in range(5):
        a = a0+k*2*math.pi/5; d = x*math.cos(a)+y*math.sin(a); up = (d*.93+z*R(.18, .5)).normalized(); sx = z.cross(d).normalized(); M = Matrix((( *sx, 0), (*(up.cross(sx)), 0), (*up, 0), (0, 0, 0, 1))).transposed(); M.translation = Vector(p)
        b.leaf(M, r*.98, r, col, fold=.10, tip=.90)
    b.poly([Vector(p)+z*r*.10+(x*math.cos(t)+y*math.sin(t))*r*.17 for t in [k*1.0472 for k in range(6)]], heart)
def twig(b, a, d, L, r, col, gen=2, wob=.35, spread=.7):
    """잔가지를 뻗고 끝점들을 돌려준다"""
    pts = [Vector(a)]; d = Vector(d).normalized(); n = 7
    for k in range(n): d = (d+Vector((R(-1, 1), R(-1, 1)*.5, R(-1, 1)))*wob*.25+Vector((0, 0, .02))).normalized(); pts.append(pts[-1]+d*L/n)
    for k in range(n): b.stick(pts[k], pts[k+1], r*(1-k/n*.7), r*(1-(k+1)/n*.7), col)
    out = pts[2:]
    if gen:
        for k in range(2, n+1):
            for _ in range(1 if R(0, 1) < .85 else 2):
                s = Vector((R(-1, 1), R(-.8, .8), R(-1, 1))); q = (d*.7+s*spread).normalized(); out += twig(b, pts[k], q, L*R(.35, .55), r*.5, col, gen-1, wob, spread)
    return out
def cell(i):
    random.seed(100+i); b = B()
    if i in (0, 1, 2):
        bark = (.075, .048, .042); ends = []
        for _ in range(3 if i < 2 else 2): ends += twig(b, (R(-.25, .25), 0, -.98), (R(-.5, .5), R(-.2, .2), 1), R(1.25, 1.7), .020, bark, 2, .4, .8)
        n = 560 if i < 2 else 210; ends = [e for e in ends if abs(e.x) < .84 and -.80 < e.z < .84]
        for _ in range(n):
            e = random.choice(ends); o = Vector((R(-1, 1), R(-1, 1), R(-1, 1))); o *= .085; p = e+o; nz = (o.normalized()+Vector((0, -.75, .15))).normalized(); t = R(0, 1); col = (.90, .70+.12*t, .76+.10*t) if t > .12 else (.86, .50, .60); flower(b, p, nz, R(.036, .050), col)
        for _ in range(40): e = random.choice(ends); M = Matrix.Translation(e) @ Euler((R(-1, 1), R(-3, 3), R(-1, 1))).to_matrix().to_4x4(); b.leaf(M, .022, .07, (.36, .20, .09))
    elif i == 3:
        for _ in range(46): M = Matrix.Translation((R(-.9, .9), R(-.2, .2), R(-.9, .9))) @ Euler((R(-3, 3), R(-3, 3), R(-3, 3))).to_matrix().to_4x4(); b.leaf(M, .075, .085, (.90, .74, .80), .15, .9)
    elif i in (4, 5):
        bark = (.16, .075, .045); ends = []
        for _ in range(3): ends += twig(b, (R(-.4, .4), 0, -.95), (R(-.8, .8), 0, .8), R(1.1, 1.5), .026, bark, 1, .35, 1.0)
        ends = [e for e in ends if abs(e.x) < .74 and -.78 < e.z < .70]
        for e in ends*3:
            d0 = Vector((R(-.5, .5), R(-.7, .3), 1)).normalized(); g = R(.7, 1.15)
            for _ in range(34): d = (d0*.55+Vector((R(-1, 1), R(-1, 1), R(-.6, 1))).normalized()).normalized(); L = R(.12, .20); s = d.orthogonal().normalized()*.0042; b.poly([e-s, e+s, e+d*L], (.045*g, .105*g, .036*g))
    elif i in (6, 7):
        bark = (.13, .10, .08); ends = []
        for _ in range(3): ends += twig(b, (R(-.35, .35), 0, -.95), (R(-.6, .6), 0, 1), R(1.2, 1.6), .018, bark, 2, .4, .8)
        ends = [e for e in ends if abs(e.x) < .84 and -.82 < e.z < .82]
        for _ in range(640 if i == 6 else 520):
            e = random.choice(ends)+Vector((R(-.07, .07), R(-.12, .12), R(-.07, .07))); M = Matrix.Translation(e) @ Euler((R(-.9, .9), R(-2.6, 2.6), R(-1.2, 1.2))).to_matrix().to_4x4(); g = R(.75, 1.2); b.leaf(M, .055 if i == 6 else .075, .085 if i == 6 else .125, (.20*g, .34*g, .045*g) if i == 6 else (.085*g, .18*g, .045*g), .2)
    elif i in (8, 9):
        bark = (.18, .13, .07); ends = []
        for _ in range(9): ends += twig(b, (R(-.6, .6), R(-.2, .2), -1), (R(-.6, .6), 0, 1), R(1.0, 1.75), .010, bark, 1, .4, .5)
        ends = [e for e in ends if abs(e.x) < .88 and e.z < .88]
        for _ in range(620):
            e = random.choice(ends)+Vector((R(-.045, .045), R(-.08, .08), R(-.045, .045))); flower(b, e, (R(-.6, .6), -1, R(-.3, .6)), R(.034, .046) if i == 8 else R(.05, .066), (.92, .66, .03) if i == 8 else (.74, .16, .42), (.7, .4, .02) if i == 8 else (.5, .06, .25))
    elif i in (10, 11):
        for _ in range(330 if i == 11 else 260):
            x = R(-.92, .92); h = R(.6, 1.75)*(1 if i == 10 else .72); lean = R(-.35, .35); w = R(.010, .018); g = R(.7, 1.25); col = (.36*g, .27*g, .12*g) if i == 10 else (.10*g, .20*g, .035*g); y = R(-.3, .3); P = [Vector((x+lean*t*t*h, y, -1+h*t*(1-.12*t))) for t in (0, .35, .7, 1)]
            for k in range(3): ww = w*(1-k/3); w2 = w*(1-(k+1)/3); b.poly([P[k]-Vector((ww, 0, 0)), P[k]+Vector((ww, 0, 0)), P[k+1]+Vector((w2, 0, 0)), P[k+1]-Vector((w2, 0, 0))], col)
    else:
        kind = i-12; bark = (.10, .065, .05); bx = (0, 0, -1)
        # 나무갓을 이루는 잎 뭉치들. 그림 칸 밖으로 나가지 않게 가운데를 잡는다
        if kind == 3: tips = [Vector((R(-.80, .80), R(-.3, .3), R(-.95, -.25+.42*math.sin(k*1.7)))) for k in range(60)]
        else:
            cz, rx, rz, n = [(.16, .74, .60, 30), (.52, .66, .30, 17), (.20, .60, .66, 28)][kind]; tips = []
            while len(tips) < n:
                x, z = R(-1, 1), R(-1, 1)
                if x*x+z*z < 1 and all((Vector((x*rx, 0, cz+z*rz))-t).length > .16 for t in tips): tips.append(Vector((x*rx, 0, cz+z*rz)))
            root = Vector((0, 0, -.62 if kind != 1 else .10)); b.stick((0, 0, -1), tuple(root), .058 if kind != 1 else .045, .045 if kind != 1 else .032, bark if kind != 1 else (.20, .085, .05))
            for t in tips[::2]: m = root.lerp(t, .5)+Vector((R(-.05, .05), .02, R(0, .06))); b.stick(tuple(root), tuple(m), .024, .016, bark); b.stick(tuple(m), tuple(t), .016, .006, bark)
            for t in tips: t.y = R(-.35, .35)
        pal = [((.90, .72, .78), (.80, .52, .62)), ((.040, .092, .034), (.022, .055, .022)), ((.20, .33, .05), (.10, .20, .035)), ((.10, .19, .05), (.17, .24, .06))][kind]
        for _ in range(5200):
            v = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()*R(.25, 1)**.5*(.15 if kind != 1 else .17); v.z *= .42 if kind == 1 else .85; t = random.choice(tips)+v; c = pal[0] if R(0, 1) < .45+.45*(v.z > 0) else pal[1]; g = R(.8, 1.12); M = Matrix.Translation(t) @ Euler((R(-1, 1), R(-3, 3), R(-1, 1))).to_matrix().to_4x4(); b.leaf(M, .036, .040, tuple(x*g for x in c), .2, 1, 2)
    return b
sel = [int(a) for a in sys.argv[sys.argv.index('--')+1:]] if '--' in sys.argv else range(16)
for i in sel:
    sc = scene(); cell(i).obj(); sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'; sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; sc.render.image_settings.color_depth = '16'; sc.render.filepath = TMP+f'{i}.exr'; bpy.ops.render.render(write_still=True)
# 모으기
import OpenImageIO as oiio
W = S*4; col = np.zeros((W, W, 3), np.float32); al = np.zeros((W, W), np.float32); nr = np.zeros((W, W, 3), np.float32); nr[:] = (.5, .5, 1)
for i in range(16):
    f = TMP+f'{i}.exr'
    if not os.path.exists(f): continue
    im = oiio.ImageInput.open(f); C = {}; k = 0      # 패스마다 따로 담긴 그림을 모두 읽는다
    while im.seek_subimage(k, 0):
        sp = im.spec(); px = im.read_image(k, 0, 0, sp.nchannels, 'float'); C.update({c.split('.', 1)[1] if '.' in c else c: px[..., j] for j, c in enumerate(sp.channelnames)}); k += 1
    im.close(); ch = C; g = lambda n: C[n]
    a = np.clip(g('Combined.A'), 0, 1); s = lambda n: np.stack([g(n+c) for c in ('.R', '.G', '.B')], -1); lit = s('Combined'); base = s('Diffuse Color') if 'Diffuse Color.R' in ch else s('DiffCol'); N = np.stack([g('Normal.X'), g('Normal.Y'), g('Normal.Z')], -1)
    e = np.maximum(a, 1e-3)[..., None]; c = base/e; ao = np.clip((lit/np.maximum(base, 1e-3)).mean(-1), .35, 1)[..., None]; c = np.clip(c*(.45+.55*ao), 0, 1); n = N/e; q = np.stack([n[..., 0]*.5+.5, n[..., 2]*.5+.5, -n[..., 1]*.5+.5], -1)
    # 투명한 곳에 가까운 색을 번지게 해 테두리가 검어지지 않게
    m = (a > .5).astype(np.float32); cc = c*m[..., None]; ww = m.copy(); fill = c.copy()
    for k in (2, 4, 8, 16, 32, 64):
        for ax in (0, 1): cc = cc+np.roll(cc, k//2, ax)+np.roll(cc, -(k//2), ax); ww = ww+np.roll(ww, k//2, ax)+np.roll(ww, -(k//2), ax)
        z = (m < .5) & (ww > 0) & (fill.sum(-1) == c.sum(-1)); fill[z] = (cc/np.maximum(ww, 1e-6)[..., None])[z]; m = np.where(z, 1, m)
    y, x = divmod(i, 4); sl = (slice(y*S, y*S+S), slice(x*S, x*S+S)); col[sl] = fill; al[sl] = a; nr[sl] = np.where(a[..., None] > .3, np.clip(q, 0, 1), (.5, .5, 1))
enc = lambda c: np.where(c <= .0031308, c*12.92, 1.055*np.clip(c, 1e-8, 1)**(1/2.4)-.055)
def save(a, name):
    H, W_, _ = a.shape; o = oiio.ImageOutput.create(name); o.open(name, oiio.ImageSpec(W_, H, 3, 'uint8')); o.write_image((np.clip(a, 0, 1)*255+.5).astype(np.uint8)); o.close()
save(enc(col), TMP+'leaf_a.png'); save(np.stack([al, nr[..., 0], nr[..., 1]], -1), TMP+'leaf_m.png')
import subprocess                                                    # 블렌더에는 WebP 로 줄여 담는 도구가 없어 바깥 파이썬(PIL)에 맡긴다
subprocess.run(['/usr/bin/env', '-u', 'PYTHONHOME', '-u', 'PYTHONPATH', 'python3', '-c', "import sys; from PIL import Image; [Image.open(sys.argv[1]+n+'.png').save(sys.argv[2]+'/'+n+'.webp', quality=q) for n, q in (('leaf_a', 88), ('leaf_m', 90))]", TMP, OUT], check=True); print('모음 저장')
