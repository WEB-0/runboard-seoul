#!/usr/bin/env python3
# 런보드 서울 간판 모음 (시스템 python3 + PIL). 산출물: assets/tex/signs.webp, signs_m.webp, signs.json
# 간판마다 2배 크기로 그린 뒤 줄인다. 색 그림과 발광 마스크를 함께 만든다.
# 실행: python3 tools/signs.py            전부 만들어 저장
#       python3 tools/signs.py 64 65 120  번호만 골라 미리보기(저장하지 않음)
import os, sys, glob, json, math, random, time
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageOps, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'assets', 'tex')
TMP = os.path.join(__import__('tempfile').gettempdir(), 'runboard-seoul', 'signs'); os.makedirs(TMP, exist_ok=True)
A = '/System/Library/AssetsV2/com_apple_MobileAsset_Font8/*/AssetData/'
SDN = '/System/Library/Fonts/AppleSDGothicNeo.ttc'
FN = {'DH': ('BMDoHyeon-Regular.otf', 0), 'JUA': ('BMJua-Regular.otf', 0), 'HN': ('BMHanna11yrs-Regular.otf', 0), 'HNP': ('BMHannaPro-Regular.otf', 0), 'HNA': ('BMHannaAir-Regular.otf', 0),
      'YS': ('BMYeongSung-Regular.otf', 0), 'KR': ('BMKirangHaerang-Regular.otf', 0), 'NG': ('NanumGothic.ttc', 2), 'NGB': ('NanumGothic.ttc', 1), 'NM': ('NanumMyeongjo.ttc', 2), 'NMB': ('NanumMyeongjo.ttc', 1),
      'BR': ('NanumScript.ttc', 0), 'PN': ('NanumScript.ttc', 1), 'HL': ('HeadlineA.ttf', 0), 'GS': ('Gungseouche.ttf', 0), 'PG': ('Pilgiche.ttf', 0), 'PC': ('PCmyoungjo.ttf', 0),
      'WB': ('WeibeiTC-Bold.otf', 0), 'KT': ('Kaiti.ttc', 6), 'SDR': (SDN, 0), 'SDM': (SDN, 2), 'SDS': (SDN, 4), 'SDB': (SDN, 6), 'SDL': (SDN, 8), 'SDE': (SDN, 14), 'SDH': (SDN, 16)}
_p = {}; _f = {}
def F(k, size):
    if (k, size) not in _f:
        n, i = FN[k]
        if n not in _p: _p[n] = n if n[0] == '/' else glob.glob(A+n)[0]
        _f[k, size] = ImageFont.truetype(_p[n], size, index=i)
    return _f[k, size]
SS = 2
BL = ImageFilter.GaussianBlur
def cl(v, a=0, b=1): return max(a, min(b, v))
def lut(m, f): return m.point([int(cl(f(i/255))*255+.5) for i in range(256)])
def hx(s):
    if not isinstance(s, str): return s
    s = s.lstrip('#'); return tuple(int(s[i:i+2], 16) for i in (0, 2, 4))
def mix(a, b, t): a = hx(a); b = hx(b); return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
def grad(w, h, a, b, horiz=False):
    g = Image.linear_gradient('L')
    if horiz: g = g.transpose(Image.ROTATE_90)
    return Image.composite(Image.new('RGB', (w, h), hx(b)), Image.new('RGB', (w, h), hx(a)), g.resize((w, h), Image.BILINEAR))
def multi(w, h, stops):
    """세로 그러데이션. stops=[(0,색),(.4,색),(1,색)]"""
    s = Image.new('RGB', (1, 256))
    for y in range(256):
        t = y/255
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if a <= t <= b: s.putpixel((0, y), mix(ca, cb, (t-a)/max(1e-6, b-a))); break
    return s.resize((w, h), Image.BICUBIC)
def noise(w, h, cell, r, o=3, an=1.0):
    out = None; amp = 1; tot = 0
    for _ in range(o):
        nx = cl(int(w/cell)+2, 2, w); ny = cl(int(h/(cell*an))+2, 2, h)
        n = Image.frombytes('L', (nx, ny), r.randbytes(nx*ny)).resize((w, h), Image.BICUBIC)
        out = n if out is None else Image.blend(out, n, amp/(tot+amp)); tot += amp; amp *= .6; cell /= 2.1
    return ImageOps.autocontrast(out, 1)
_h = {}
def has(font, ch):
    """글꼴에 없는 글자(네모로 나오는 것)를 가려낸다"""
    if (font, ch) not in _h: f = F(font, 40); _h[font, ch] = ch == ' ' or bytes(f.getmask(ch)) not in (bytes(f.getmask('\uffff')), bytes(f.getmask('\u0378')), b'')
    return _h[font, ch]
def T(s, font, size=160, track=0.0, stroke=0):
    f = F(font, size); alt = F('SDH', size); fs = [f if has(font, ch) else alt for ch in s]; W = int(sum(q.getlength(ch) for q, ch in zip(fs, s))+abs(track)*size*len(s)+size+stroke*2); H = int(size*2+stroke*2)
    im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); x = size//2; y = size//3
    if track or alt in fs:
        for q, ch in zip(fs, s): d.text((x, y+(size*.02 if q is alt else 0)), ch, font=q, fill=255, stroke_width=stroke); x += q.getlength(ch)*(.8 if q is alt and ch == '·' else 1)+track*size
    else: d.text((x, y), s, font=f, fill=255, stroke_width=stroke)
    b = im.getbbox(); return im.crop(b) if b else im.crop((0, 0, 4, 4))
def VT(s, font, size=160, gap=.10, stroke=0):
    ms = [T(ch, font, size, stroke=stroke) if ch != ' ' else None for ch in s]; w = max(m.width for m in ms if m); g = int(gap*size)
    h = sum((m.height+g) if m else int(size*.3) for m in ms)-g; im = Image.new('L', (w, h)); y = 0
    for m in ms:
        if m is None: y += int(size*.3); continue
        im.paste(m, ((w-m.width)//2, y)); y += m.height+g
    return im
def rs(m, bw, bh, a=.75, b=1.25):
    """글자 그림을 상자에 맞춘다. 가로세로 비를 a..b 배까지만 바꾼다"""
    bw = max(4, bw); bh = max(4, bh); sx = bw/m.width; sy = bh/m.height
    if sx/sy > b: sx = sy*b
    elif sx/sy < a: sy = sx/a
    return m.resize((max(2, int(m.width*sx)), max(2, int(m.height*sy))), Image.LANCZOS)
def ft(s, font, bw, bh, a=.75, b=1.25, track=0.0, bold=0): sz = int(cl(bh*1.15, 28, 620)); return rs(T(s, font, sz, track, int(sz*bold)), bw, bh, a, b)
def vft(s, font, bw, bh, a=.75, b=1.3, gap=.10, bold=0): sz = int(cl(bw*1.1, 28, 420)); return rs(VT(s, font, sz, gap, int(sz*bold)), bw, bh, a, b)

# ---------------------------------------------------------------- 그림 기호
def IC(name, n=256):
    im = Image.new('L', (256, 256)); d = ImageDraw.Draw(im); W = 255; e = d.ellipse; p = d.polygon; R = d.rectangle; rr = d.rounded_rectangle
    ln = lambda q, w=12, c=W: d.line(q, fill=c, width=w, joint='curve')
    if name == 'coffee':
        rr((46, 92, 176, 206), 34, W); R((46, 92, 176, 130), W); d.arc((146, 104, 224, 184), -100, 105, W, 17); rr((30, 212, 196, 228), 8, W)
        for x in (82, 112, 142): ln([(x, 78), (x+9, 62), (x-6, 46), (x+5, 28)], 9)
    elif name == 'beer':
        rr((58, 84, 160, 226), 14, W); d.arc((138, 108, 214, 200), -90, 90, W, 18)
        for q in ((42, 50, 98, 106), (78, 34, 138, 96), (120, 48, 176, 106)): e(q, W)
        for x in (84, 106, 128): rr((x, 118, x+9, 208), 4, 0)
    elif name == 'chicken':
        e((104, 26, 226, 150), W); p([(112, 100), (150, 146), (78, 204), (58, 186)], W); e((36, 178, 78, 220), W); e((56, 192, 96, 234), W); d.arc((128, 48, 204, 124), 200, 290, 0, 9)
    elif name in ('bowl', 'noodle'):
        d.pieslice((26, 40, 230, 236), 0, 180, W); R((86, 226, 170, 240), W); rr((16, 126, 240, 142), 8, W)
        if name == 'bowl':
            for x in (84, 126, 168): ln([(x, 112), (x+12, 92), (x-8, 70), (x+6, 44)], 11)
        else:
            for x in (74, 94, 114, 134): d.arc((x, 60, x+44, 160), 180, 300, W, 7)
            ln([(150, 118), (228, 22)], 9); ln([(170, 120), (244, 40)], 9)
    elif name == 'pig':
        p([(48, 40), (112, 60), (62, 110)], W); p([(208, 40), (144, 60), (194, 110)], W); e((36, 50, 220, 226), W); e((86, 122, 170, 188), 0); e((94, 129, 162, 181), W); e((106, 142, 122, 168), 0); e((134, 142, 150, 168), 0); e((72, 98, 92, 118), 0); e((164, 98, 184, 118), 0)
    elif name == 'cow':
        d.arc((26, 10, 110, 96), 60, 200, W, 16); d.arc((146, 10, 230, 96), -20, 120, W, 16); p([(18, 96), (78, 84), (74, 126)], W); p([(238, 96), (178, 84), (182, 126)], W); rr((66, 62, 190, 196), 46, W); e((70, 144, 186, 236), W); e((98, 182, 118, 206), 0); e((138, 182, 158, 206), 0); e((88, 102, 106, 122), 0); e((150, 102, 168, 122), 0)
    elif name == 'fish':
        e((20, 66, 190, 190), W); p([(168, 128), (240, 62), (226, 128), (240, 194)], W); e((52, 106, 72, 126), 0); d.arc((50, 70, 120, 186), -60, 60, 0, 8)
        for x in (112, 138): d.arc((x-20, 96, x+20, 160), -70, 70, 0, 6)
    elif name == 'shrimp':
        d.arc((44, 40, 216, 212), 150, 400, W, 46); p([(196, 176), (240, 214), (196, 232), (166, 210)], W); ln([(70, 78), (20, 30), (60, 24)], 6); e((72, 78, 88, 94), 0)
    elif name == 'tooth':
        e((44, 30, 136, 150), W); e((120, 30, 212, 150), W); p([(50, 100), (206, 100), (184, 200), (164, 232), (146, 170), (128, 154), (110, 170), (92, 232), (72, 200)], W); d.arc((92, 14, 164, 74), 30, 150, 0, 8)
    elif name == 'glasses':
        for x in (18, 142): e((x, 84, x+96, 180), W); e((x+14, 98, x+82, 166), 0)
        d.arc((102, 98, 154, 150), 200, 340, W, 13); ln([(26, 112), (8, 92)], 12); ln([(230, 112), (248, 92)], 12)
    elif name == 'scissors':
        ln([(70, 24), (160, 178)], 18); ln([(186, 24), (96, 178)], 18)
        for x in (54, 142): e((x, 166, x+62, 230), W); e((x+16, 182, x+46, 214), 0)
        e((121, 108, 135, 122), 0)
    elif name == 'note':
        e((38, 166, 104, 220), W); e((146, 142, 212, 196), W); R((90, 50, 105, 194), W); R((198, 26, 213, 170), W); p([(90, 50), (213, 26), (213, 66), (90, 90)], W)
    elif name == 'mic':
        e((114, 20, 220, 126), W); p([(122, 92), (152, 122), (62, 222), (36, 200)], W)
        for i in range(4): ln([(128+i*20, 34+i*2), (212, 58+i*18)], 4, 0)
        ln([(46, 214), (30, 238), (110, 238)], 9)
    elif name == 'ball':
        e((28, 28, 228, 228), W); e((82, 64, 174, 156), 0); m = rs(T('8', 'SDH', 120), 60, 66); im.paste(W, (128-m.width//2, 110-m.height//2), m)
    elif name == 'balls':
        for x, y in ((22, 118), (130, 118), (76, 24)): e((x, y, x+104, y+104), W); e((x+22, y+18, x+44, y+40), 0)
    elif name == 'pc':
        rr((24, 40, 232, 178), 14, W); R((42, 58, 214, 160), 0); R((110, 178, 146, 206), W); rr((74, 204, 182, 220), 7, W); p([(108, 82), (108, 136), (156, 109)], W)
    elif name == 'pad':
        rr((22, 78, 234, 176), 48, W); e((24, 110, 96, 214), W); e((160, 110, 232, 214), W); R((60, 104, 74, 146), 0); R((46, 118, 88, 132), 0); e((160, 98, 178, 116), 0); e((184, 116, 202, 134), 0); e((160, 134, 178, 152), 0); e((136, 116, 154, 134), 0)
    elif name == 'book':
        p([(20, 56), (120, 76), (120, 216), (20, 194)], W); p([(236, 56), (136, 76), (136, 216), (236, 194)], W)
        for y in (98, 124, 150): ln([(40, y), (104, y+12)], 7, 0); ln([(216, y), (152, y+12)], 7, 0)
    elif name == 'moon':
        e((30, 30, 214, 214), W); e((82, 10, 246, 174), 0)
        for x, y, s in ((170, 70, 34), (206, 128, 18), (132, 122, 14)): p([(x+(s if i % 2 == 0 else s*.4)*math.sin(i*math.pi/5), y-(s if i % 2 == 0 else s*.4)*math.cos(i*math.pi/5)) for i in range(10)], W)
    elif name == 'star': p([(128+(112 if i % 2 == 0 else 46)*math.sin(i*math.pi/5), 134-(112 if i % 2 == 0 else 46)*math.cos(i*math.pi/5)) for i in range(10)], W)
    elif name == 'ring':
        e((44, 88, 212, 244), W); e((66, 110, 190, 222), 0); p([(84, 50), (108, 22), (148, 22), (172, 50), (128, 100)], W); ln([(84, 50), (172, 50)], 5, 0); ln([(112, 50), (128, 96), (144, 50)], 5, 0)
    elif name == 'camera':
        rr((20, 76, 236, 212), 20, W); p([(88, 78), (104, 46), (152, 46), (168, 78)], W); e((80, 94, 176, 190), 0); e((94, 108, 162, 176), W); e((196, 90, 214, 108), 0)
    elif name == 'key':
        e((22, 78, 122, 178), W); e((48, 104, 90, 146), 0); R((112, 118, 236, 140), W); R((196, 138, 212, 172), W); R((220, 138, 236, 180), W)
    elif name == 'phone':
        rr((74, 16, 182, 240), 20, W); R((86, 44, 170, 200), 0); e((118, 208, 138, 228), 0)
    elif name == 'tel':
        d.arc((40, 40, 330, 330), 172, 278, W, 50); p([(30, 170), (84, 160), (100, 214), (52, 236)], W); p([(168, 28), (222, 48), (214, 100), (160, 84)], W)
    elif name == 'cross': R((92, 24, 164, 232), W); R((24, 92, 232, 164), W)
    elif name == 'leaf':
        p([(40, 216), (44, 120), (110, 50), (220, 30), (212, 130), (150, 206), (66, 200)], W); ln([(30, 236), (90, 160), (184, 66)], 8, 0); ln([(112, 138), (108, 92)], 6, 0); ln([(120, 130), (172, 132)], 6, 0)
    elif name == 'house':
        p([(128, 22), (240, 124), (16, 124)], W); R((44, 116, 212, 226), W); R((106, 150, 150, 226), 0); R((174, 40, 198, 90), W)
    elif name == 'flower':
        for i in range(5): a = i*2*math.pi/5-math.pi/2; x = 128+62*math.cos(a); y = 128+62*math.sin(a); e((x-50, y-50, x+50, y+50), W)
        e((98, 98, 158, 158), 0); e((108, 108, 148, 148), W)
    elif name == 'guitar':
        e((22, 134, 126, 236), W); e((66, 98, 150, 182), W); e((70, 142, 108, 180), 0); ln([(108, 148), (212, 44)], 18); p([(198, 40), (220, 16), (242, 38), (218, 60)], W)
    elif name == 'pen': p([(40, 216), (56, 156), (176, 36), (220, 80), (100, 200)], W); ln([(154, 58), (198, 102)], 8, 0); p([(40, 216), (48, 188), (68, 208)], 0)
    elif name == 'gimbap': e((22, 22, 234, 234), W); e((42, 42, 214, 214), 0); e((50, 50, 206, 206), W); [e(q, 0) for q in ((92, 82, 128, 118), (128, 90, 164, 126), (88, 122, 124, 158), (126, 130, 166, 170))]
    elif name == 'clover':
        for x, y in ((80, 80), (176, 80), (80, 164), (176, 164)): e((x-50, y-50, x+50, y+50), W)
        ln([(128, 128), (150, 240)], 13)
    elif name == 'bolt': p([(150, 14), (56, 142), (118, 142), (96, 242), (204, 100), (138, 100)], W)
    elif name == 'iron': p([(24, 190), (232, 190), (214, 96), (120, 96), (52, 128)], W); d.arc((92, 48, 226, 140), 180, 360, W, 18); rr((20, 198, 236, 214), 6, W)
    elif name == 'paw':
        e((74, 118, 182, 222), W); [e(q, W) for q in ((24, 78, 78, 146), (74, 28, 126, 102), (132, 28, 184, 102), (180, 78, 234, 146))]
    elif name == 'steam':
        d.arc((36, 118, 220, 236), 0, 360, W, 18)
        for x in (88, 128, 168): ln([(x, 188), (x+16, 150), (x-14, 104), (x+4, 40)], 17)
    elif name == 'walk':
        e((112, 14, 156, 58), W); ln([(130, 70), (122, 140)], 34); ln([(122, 138), (150, 180), (160, 236)], 21); ln([(120, 138), (96, 186), (56, 228)], 21); ln([(134, 78), (168, 112), (196, 122)], 15); ln([(126, 78), (92, 100), (76, 136)], 15)
    elif name == 'bus':
        rr((28, 36, 228, 208), 22, W); R((44, 60, 212, 132), 0); e((52, 152, 80, 180), 0); e((176, 152, 204, 180), 0); R((50, 204, 86, 232), W); R((170, 204, 206, 232), W)
    elif name == 'bike':
        for x in (14, 142): e((x, 110, x+100, 210), W); e((x+13, 123, x+87, 197), 0)
        ln([(64, 160), (104, 84), (168, 84), (192, 160)], 11); ln([(104, 84), (126, 160), (168, 84)], 11); ln([(64, 160), (126, 160)], 11); ln([(168, 84), (160, 58), (188, 54)], 11); ln([(90, 78), (120, 78)], 13)
    elif name == 'cable':
        ln([(10, 52), (246, 18)], 8); ln([(128, 34), (128, 82)], 10); rr((40, 80, 216, 214), 30, W); R((58, 104, 118, 154), 0); R((138, 104, 198, 154), 0)
    elif name == 'tower':
        ln([(128, 8), (128, 90)], 9); e((92, 76, 164, 112), W); R((84, 108, 172, 128), W); p([(112, 126), (144, 126), (154, 240), (102, 240)], W)
    elif name == 'wave':
        for y in (90, 134, 178): ln([(16+i*8, y+14*math.sin(i*.72)) for i in range(29)], 15)
    elif name == 'dog':
        e((62, 52, 194, 196), W); e((28, 60, 84, 164), W); e((172, 60, 228, 164), W); e((96, 104, 112, 122), 0); e((144, 104, 160, 122), 0); e((112, 136, 144, 160), 0); d.arc((100, 142, 156, 184), 20, 160, 0, 7)
    elif name == 'heart': e((34, 46, 138, 150), W); e((118, 46, 222, 150), W); p([(46, 122), (210, 122), (128, 224)], W)
    elif name == 'hanja': m = rs(T('醫', 'KT', 200), 220, 220); im.paste(W, (18, 18), m)
    elif name in ('up', 'left', 'right', 'down'):
        p([(128, 14), (222, 118), (160, 118), (160, 242), (96, 242), (96, 118), (34, 118)], W)
        if name != 'up': im = im.rotate({'left': 90, 'right': -90, 'down': 180}[name])
    elif name == 'turnr': ln([(70, 244), (70, 140), (100, 110), (160, 110)], 42); p([(152, 44), (244, 110), (152, 176)], W)
    elif name == 'turnl': im = ImageOps.mirror(IC('turnr'))
    return im if n == 256 else im.resize((n, n), Image.LANCZOS)

# ---------------------------------------------------------------- 음식 사진 흉내 (위에서 본 그릇)
def food(kind, n, r):
    N = 420; im = Image.new('RGB', (N, N), (60, 48, 40)); d = ImageDraw.Draw(im); C0 = N/2
    def disc(q, c): d.ellipse((C0-q, C0-q, C0+q, C0+q), fill=c)
    def ell(x, y, a, b, t, c):
        d.polygon([(x+a*math.cos(k*.5236)*math.cos(t)-b*math.sin(k*.5236)*math.sin(t), y+a*math.cos(k*.5236)*math.sin(t)+b*math.sin(k*.5236)*math.cos(t)) for k in range(12)], fill=c)
    def bl(num, cols, s, asp, rad=140, hi=.35):
        for _ in range(num):
            q = rad*math.sqrt(r.random()); t = r.random()*6.28; x = C0+q*math.cos(t); y = C0+q*math.sin(t); a = s*r.uniform(.75, 1.25); th = r.random()*3.14; c = mix(r.choice(cols), (20, 10, 5), r.random()*.18)
            ell(x+3, y+4, a, a*asp, th, mix(c, (15, 8, 4), .6)); ell(x, y, a, a*asp, th, c); ell(x-a*.12, y-a*.14, a*.6, a*asp*.5, th, mix(c, (255, 250, 235), hi))
    def broth(a, b, q=158):
        t = noise(N, N, 60, r, 4); m = Image.new('L', (N, N)); ImageDraw.Draw(m).ellipse((C0-q, C0-q, C0+q, C0+q), fill=255); im.paste(Image.composite(Image.new('RGB', (N, N), a), Image.new('RGB', (N, N), b), t), (0, 0), m)
    def noodles(cols, num=46, rad=118):
        for _ in range(num):
            q = r.uniform(18, rad); a = r.random()*360; cx = C0+r.uniform(-28, 28); cy = C0+r.uniform(-28, 28); L = r.uniform(80, 250); c = r.choice(cols)
            d.arc((cx-q+2, cy-q+3, cx+q+2, cy+q+3), a, a+L, fill=mix(c, (30, 20, 10), .5), width=7); d.arc((cx-q, cy-q, cx+q, cy+q), a, a+L, fill=c, width=5)
    green = [(96, 148, 52), (128, 172, 74), (70, 120, 44)]
    steel = kind in ('naeng', 'kal'); disc(206, (150, 150, 152) if steel else (52, 38, 31)); disc(196, (214, 214, 216) if steel else (92, 70, 58)); disc(180, (120, 120, 124) if steel else (38, 27, 22))
    if kind == 'haejang': broth((176, 52, 18), (128, 28, 10)); bl(16, [(84, 26, 22), (66, 20, 18)], 26, .8); bl(60, [(238, 222, 160), (226, 200, 120)], 22, .16); bl(70, green, 11, .5); bl(80, [(200, 36, 20)], 4, .8); bl(26, [(238, 150, 70)], 7, 1)
    elif kind == 'sundae': broth((232, 218, 194), (206, 184, 154)); bl(11, [(66, 42, 38), (82, 54, 46)], 32, .86, 120); bl(12, [(212, 170, 150)], 24, .5, 130); bl(80, green, 9, .5); bl(30, [(178, 40, 22)], 5, .8)
    elif kind == 'naeng': broth((214, 200, 176), (186, 164, 134)); noodles([(120, 92, 76), (142, 112, 92), (98, 74, 62)]); bl(12, [(160, 196, 116), (184, 212, 140)], 30, .22, 96); bl(8, [(244, 238, 214)], 32, .26, 90); ell(C0+22, C0-34, 40, 31, .4, (252, 250, 242)); ell(C0+22, C0-34, 21, 19, .4, (246, 184, 52)); bl(9, [(232, 240, 246)], 20, .8, 150, .7); bl(6, [(204, 58, 40)], 18, .4, 70)
    elif kind == 'kal': broth((240, 228, 198), (222, 202, 162)); noodles([(250, 243, 222), (240, 228, 196)], 60); bl(18, [(128, 168, 76), (232, 140, 50)], 20, .24, 120); bl(8, [(92, 78, 70), (120, 104, 92)], 25, .72, 130); bl(40, green, 8, .5)
    elif kind == 'jeon':
        disc(206, (226, 222, 212)); disc(192, (240, 237, 228)); broth((214, 158, 66), (150, 88, 28), 172); bl(150, [(206, 142, 50), (226, 170, 80), (170, 98, 34)], 15, .7, 160); bl(46, green, 30, .16, 150); bl(14, [(200, 50, 30)], 12, .5)
    elif kind == 'meat':
        disc(206, (44, 43, 43)); disc(190, (26, 25, 25))
        for k in range(-7, 8): d.line([(C0-190, C0+k*26), (C0+190, C0+k*26)], fill=(96, 94, 92), width=6)
        for _ in range(9):
            q = 112*math.sqrt(r.random()); t = r.random()*6.28; x = C0+q*math.cos(t); y = C0+q*math.sin(t); th = r.uniform(-.5, .5); ell(x+4, y+6, 66, 26, th, (18, 10, 8)); ell(x, y, 64, 25, th, (168, 84, 54)); ell(x, y-7, 60, 8, th, (238, 206, 172)); ell(x, y+8, 58, 6, th, (226, 186, 148)); ell(x+8, y, 40, 4, th, (110, 48, 30))
        bl(14, [(244, 232, 196)], 13, .7); bl(10, green, 18, .5)
    elif kind == 'chicken': disc(206, (236, 232, 222)); disc(190, (222, 214, 198)); bl(46, [(196, 116, 38), (178, 94, 26), (212, 138, 56)], 40, .72, 140, .28); bl(240, [(226, 164, 82), (150, 76, 22)], 7, .8, 165, .3); bl(14, green, 9, .5)
    elif kind == 'tteok': broth((206, 48, 16), (160, 24, 8)); bl(24, [(232, 96, 44), (222, 78, 30)], 38, .32, 136, .5); bl(12, [(214, 160, 84)], 34, .5, 130); bl(34, green, 13, .4); bl(40, [(250, 240, 210)], 3, 1)
    elif kind == 'gimbap':
        disc(206, (232, 230, 222)); disc(192, (244, 242, 236))
        for a, b in [(0, 0)]+[(104*math.cos(k*1.047), 104*math.sin(k*1.047)) for k in range(6)]:
            x = C0+a; y = C0+b; ell(x+4, y+6, 52, 52, 0, (150, 146, 138)); ell(x, y, 50, 50, 0, (24, 32, 26)); ell(x, y, 45, 45, 0, (248, 246, 238))
            for c, u, v in (((240, 190, 40), -12, -12), ((236, 120, 40), 12, -10), ((70, 130, 50), -12, 12), ((214, 120, 120), 12, 12), ((120, 78, 40), 0, 2)): ell(x+u, y+v, 12, 10, .4, c)
    elif kind == 'latte':
        disc(206, (236, 234, 228)); disc(178, (250, 249, 245)); disc(150, (120, 70, 34)); broth((176, 116, 62), (140, 84, 40), 148); d.polygon([(C0, C0+82), (C0-78, C0-10), (C0-70, C0-52), (C0-34, C0-64), (C0, C0-34), (C0+34, C0-64), (C0+70, C0-52), (C0+78, C0-10)], fill=(240, 222, 192))
    elif kind == 'mandu':
        disc(206, (176, 132, 78)); disc(192, (206, 164, 104)); bl(10, [(244, 236, 216), (236, 226, 204)], 58, .66, 126, .5); bl(40, [(214, 200, 172)], 13, .12, 130)
    elif kind == 'hoe':
        disc(206, (30, 34, 40)); disc(192, (48, 54, 62)); bl(24, [(74, 134, 60), (104, 160, 76)], 40, .5, 150); bl(26, [(246, 196, 176), (250, 226, 214), (238, 140, 104)], 36, .4, 130, .5); bl(4, [(250, 222, 90)], 26, .9, 120)
    im = im.filter(BL(1.3)); g = noise(N, N, 9, r, 2); im = Image.blend(im, ImageChops.multiply(im, Image.merge('RGB', (g,)*3)), .16)
    hl = Image.new('L', (N, N)); ImageDraw.Draw(hl).ellipse((60, 30, 250, 190), fill=90); im.paste((255, 250, 240), (0, 0, N, N), hl.filter(BL(46)))
    m = Image.new('L', (N, N)); ImageDraw.Draw(m).ellipse((4, 4, N-4, N-4), fill=255); return im.resize((n, n), Image.LANCZOS), m.resize((n, n), Image.LANCZOS)

# ---------------------------------------------------------------- 그리는 판
class C:
    def __init__(c, w, h, seed): c.r = random.Random(seed*7919+13); c.w = w*SS; c.h = h*SS; c.im = Image.new('RGB', (c.w, c.h), (128, 128, 128)); c.g = Image.new('L', (c.w, c.h)); c.k = min(c.w, c.h)/100; c.wx = dict(amt=.45)
    @property
    def d(c): return ImageDraw.Draw(c.im)
    @property
    def gd(c): return ImageDraw.Draw(c.g)
    def fill(c, a, glow=None):
        if isinstance(a, Image.Image): c.im.paste(a.resize((c.w, c.h)) if a.size != (c.w, c.h) else a)
        elif isinstance(a, tuple) and isinstance(a[0], (tuple, str)): c.im.paste(grad(c.w, c.h, *a))
        else: c.im.paste(hx(a), (0, 0, c.w, c.h))
        if glow is not None: c.g.paste(int(glow*255), (0, 0, c.w, c.h))
    def rect(c, q, col, glow=None, rad=0):
        q = [int(v) for v in q]
        if q[2]-q[0] < 1 or q[3]-q[1] < 1: return
        m = Image.new('L', (q[2]-q[0], q[3]-q[1])); ImageDraw.Draw(m).rounded_rectangle((0, 0, m.width-1, m.height-1), rad, fill=255); c.put(m, q[0], q[1], col, glow)
    def put(c, m, x, y, col, glow=None, al=1.0):
        x = int(x); y = int(y); q = (x, y, x+m.width, y+m.height)
        if al < 1: m = lut(m, lambda v: v*al)
        if isinstance(col, (tuple, list)) and isinstance(col[0], (tuple, str, list)): col = grad(m.width, m.height, *col)
        if isinstance(col, Image.Image): c.im.paste(col if col.size == m.size else col.resize(m.size), (x, y), m)
        else: c.im.paste(hx(col), q, m)
        if glow is not None: c.g.paste(int(glow*255), q, m)
    def mid(c, m, cx, cy, col, glow=None, al=1.0): c.put(m, cx-m.width/2, cy-m.height/2, col, glow, al)
    def full(c, m, x, y): f = Image.new('L', (c.w, c.h)); f.paste(m, (int(x), int(y))); return f
    def mul(c, m): c.im = ImageChops.multiply(c.im, Image.merge('RGB', (m, m, m)))
    def shade(c, q=.10):
        """위가 밝고 아래가 어두운 아주 약한 명암"""
        c.mul(lut(Image.linear_gradient('L').resize((c.w, c.h)), lambda v: 1-q*v))
    # ---- 글자 붙이는 방식
    def vinyl(c, m, cx, cy, col, glow=None, ol=None, olw=.05, sh=None, shd=.05, ol2=None):
        """시트지·실사 출력 글자. ol 테두리색, sh 인쇄된 그림자색"""
        x = cx-m.width/2; y = cy-m.height/2; base = min(m.height, m.width) if min(m.height, m.width) > 30 else m.height
        if ol:
            p = max(2, int(base*olw)); big = ImageOps.expand(m, p*3); o = big.filter(BL(p*.8)); 
            if ol2: q = lut(big.filter(BL(p*1.7)), lambda v: (v-.05)*12); c.put(q, x-p*3, y-p*3, ol2, glow)
            o = lut(o, lambda v: (v-.09)*9)
            if sh: s = int(base*shd); c.put(o, x-p*3+s, y-p*3+s, sh, glow)
            c.put(o, x-p*3, y-p*3, ol, glow)
        elif sh: s = max(1, int(base*shd)); c.put(m, x+s, y+s, sh, glow)
        c.put(m, x, y, col, glow)
    def led(c, m, cx, cy, face, side=(70, 70, 72), hc=None, halo=.6, g=1.0, cap=None, dep=None, base=None):
        """불 들어오는 입체 글자"""
        face = hx(face); hc = hx(hc or face); x = int(cx-m.width/2); y = int(cy-m.height/2); b = base or min(m.width, m.height, c.h*.6, c.w*.6); dep = dep or max(2, int(b*.05)); f = c.full(m, x, y)
        if halo:
            hal = ImageChops.lighter(lut(f.filter(BL(b*.09)), lambda v: v*halo), lut(f.filter(BL(b*.26)), lambda v: v*.75*halo)); c.im.paste(hc, (0, 0, c.w, c.h), lut(hal, lambda v: v*.45)); c.g = ImageChops.lighter(c.g, lut(hal, lambda v: v*.55))
        c.im.paste((6, 6, 8), (0, 0, c.w, c.h), lut(c.full(m, x+dep*.8, y+dep*2).filter(BL(dep)), lambda v: v*.55))
        for i in range(dep, 0, -1): c.put(m, x+i*.3, y+i, mix(side, (0, 0, 0), .35*i/dep), .10)
        c.put(m, x, y, mix(face, (0, 0, 0), .20), g*.75); core = ImageChops.multiply(m, lut(m.filter(BL(max(1.5, b*.035))), lambda v: (v-.42)*2.2)); c.put(core, x, y, mix(face, (255, 255, 255), .22)); c.g.paste(int(g*255), (x, y, x+m.width, y+m.height), core)
        if cap: k = 3; e = ImageChops.subtract(m, m.filter(ImageFilter.MinFilter(k))); c.put(e, x, y, cap, .25)
    def back(c, m, cx, cy, metal, hc, halo=1.0, dep=None):
        """글자 뒤에서 벽으로 비치는 후광 글자"""
        x = int(cx-m.width/2); y = int(cy-m.height/2); b = min(m.width, m.height, c.h*.6); f = c.full(m, x, y); hal = ImageChops.lighter(lut(f.filter(BL(b*.075)), lambda v: v*1.9*halo), lut(f.filter(BL(b*.24)), lambda v: v*1.1*halo))
        c.im.paste(hx(hc), (0, 0, c.w, c.h), lut(hal, lambda v: v*.62)); c.g = ImageChops.lighter(c.g, lut(hal, lambda v: v*1.05)); dep = dep or max(2, int(b*.04))
        for i in range(dep, 0, -1): c.put(m, x, y+i, mix(metal, (0, 0, 0), .55), .04)
        c.put(m, x, y, (mix(metal, (255, 255, 255), .22), mix(metal, (0, 0, 0), .25)), .04)
    def neon(c, m, cx, cy, col, w=None, outline=False, g=1.0):
        """유리관 네온. outline 이면 글자 윤곽을 따라 관을 두른다"""
        x = int(cx-m.width/2); y = int(cy-m.height/2); w = w or max(2, int(min(m.width, m.height)*.03))
        if outline: p = w*2+2; big = ImageOps.expand(m, p); k = w*2+1; m = ImageChops.subtract(big.filter(ImageFilter.MaxFilter(3)), big.filter(ImageFilter.MinFilter(k))); x -= p; y -= p
        f = c.full(m, x, y); hal = ImageChops.lighter(lut(f.filter(BL(w*2.2)), lambda v: v*1.5), lut(f.filter(BL(w*8)), lambda v: v*1.5)); c.im.paste(hx(col), (0, 0, c.w, c.h), lut(hal, lambda v: v*.5)); c.g = ImageChops.lighter(c.g, lut(hal, lambda v: v*.55))
        c.put(m, x, y, col, g); core = ImageChops.multiply(m, lut(m.filter(BL(w*.35)), lambda v: (v-.55)*2.4)); c.put(core, x, y, mix(col, (255, 255, 255), .72), g)
    # ---- 바탕
    def frame(c, t=None, col=(150, 152, 154), glow=0):
        t = int(t or max(3, c.k*3.2)); W, H = c.w, c.h; col = hx(col); d = c.d; hi = mix(col, (255, 255, 255), .34); lo = mix(col, (0, 0, 0), .42)
        d.polygon([(0, 0), (W, 0), (W-t, t), (t, t)], fill=hi); d.polygon([(0, H), (W, H), (W-t, H-t), (t, H-t)], fill=lo); d.polygon([(0, 0), (t, t), (t, H-t), (0, H)], fill=mix(col, (255, 255, 255), .1)); d.polygon([(W, 0), (W-t, t), (W-t, H-t), (W, H)], fill=mix(col, (0, 0, 0), .16))
        d.rectangle((t, t, W-t-1, H-t-1), outline=mix(col, (0, 0, 0), .62), width=max(1, t//4)); g = c.gd; [g.rectangle(q, fill=int(glow*255)) for q in ((0, 0, W, t), (0, H-t, W, H), (0, 0, t, H), (W-t, 0, W, H))]
        m = Image.new('L', (W, H)); ImageDraw.Draw(m).rectangle((t, t, W-t, H-t), outline=255, width=max(2, t//2)); c.im.paste((20, 18, 16), (0, 0, W, H), lut(m.filter(BL(t*.6)), lambda v: v*.30)); return t
    def lamps(c, lit=.7, n=2, vert=False, var=.16):
        """판 안쪽 형광등 줄무늬"""
        s = Image.new('L', (1, 64)); [s.putpixel((0, y), int(255*lit*(1-var+var*(.5-.5*math.cos(2*math.pi*n*(y+.5)/64))))) for y in range(64)]
        if vert: s = s.transpose(Image.ROTATE_90)
        c.g.paste(s.resize((c.w, c.h), Image.BICUBIC)); 
        if n and c.r.random() < .22 and getattr(c, 'old', False):   # 나간 형광등 (골목 가게 간판에만)
            a = c.r.uniform(.1, .7); q = (int(c.w*a), 0, int(c.w*(a+.25)), c.h) if not vert else (0, int(c.h*a), c.w, int(c.h*(a+.2))); m = Image.new('L', (c.w, c.h)); ImageDraw.Draw(m).rectangle(q, fill=255); c.g = ImageChops.multiply(c.g, lut(m.filter(BL(c.k*9)), lambda v: 1-.42*v))
    def tex(c, kind, col, sc=1.0):
        col = hx(col); W, H = c.w, c.h; r = c.r; c.im.paste(col, (0, 0, W, H)); k = c.k*sc
        if kind == 'flat':
            c.mul(lut(noise(W, H, W/4, r, 3), lambda v: .88+.12*v)); n = max(1, round(W/H/1.6)) if W > H else 1
            for i in range(1, n): x = int(W*i/n); c.d.line([(x, 0), (x, H)], fill=mix(col, (0, 0, 0), .5), width=2); c.d.line([(x+2, 0), (x+2, H)], fill=mix(col, (255, 255, 255), .12), width=1)
        elif kind in ('slat', 'vslat'):
            p = max(6, int(11*k)); L = H if kind == 'slat' else W; s = Image.new('L', (1, L))
            for i in range(L): t = (i % p)/p; s.putpixel((0, i), int(255*(.16 if t < .14 else (1.0 if t < .24 else .92-.25*t))))
            s = s.resize((W, H)) if kind == 'slat' else s.transpose(Image.ROTATE_90).resize((W, H)); c.mul(s); c.mul(lut(noise(W, H, W/5, r, 3), lambda v: .85+.15*v))
        elif kind in ('wood', 'woodv'):
            w, h = (W, H) if kind == 'wood' else (H, W); g = noise(w, h, h*.9, r, 5, .045); g2 = noise(w, h, h*2.4, r, 2, .5); im = Image.new('RGB', (w, h), col); im = ImageChops.multiply(im, Image.merge('RGB', (lut(g, lambda v: .55+.45*v),)*3)); im = ImageChops.multiply(im, Image.merge('RGB', (lut(g2, lambda v: .78+.22*v),)*3)); n = max(1, int(round(h/(34*k)))); d = ImageDraw.Draw(im)
            for i in range(1, n): d.line([(0, h*i/n), (w, h*i/n)], fill=mix(col, (0, 0, 0), .75), width=3); d.line([(0, h*i/n+3), (w, h*i/n+3)], fill=mix(col, (255, 255, 255), .12), width=1)
            c.im.paste(im if kind == 'wood' else im.transpose(Image.ROTATE_90))
        elif kind == 'galva':
            c.mul(lut(noise(W, H, 9*c.k, r, 4, .02), lambda v: .80+.20*v)); c.mul(lut(noise(W, H, W/3, r, 2), lambda v: .84+.16*v))
        elif kind == 'stone':
            c.mul(lut(noise(W, H, 3, r, 2), lambda v: .78+.22*v)); c.mul(lut(noise(W, H, H/2, r, 4), lambda v: .84+.16*v))
        elif kind == 'brick':
            bh = max(8, int(15*k)); bw = int(bh*2.9); d = c.d
            for j in range(H//bh+1):
                for i in range(-1, W//bw+1): x = i*bw+(bw//2 if j % 2 else 0); d.rectangle((x+1, j*bh+1, x+bw-2, j*bh+bh-2), fill=mix(col, r.choice([(0, 0, 0), (120, 70, 50)]), r.random()*.35))
            c.mul(lut(noise(W, H, 8, r, 2), lambda v: .8+.2*v))
        elif kind == 'cloth':
            g = noise(W, H, W/9, r, 3, 2.6); c.mul(lut(g, lambda v: .80+.20*v)); c.mul(lut(noise(W, H, 3, r, 1), lambda v: .95+.05*v))
    # ---- 낡음
    def weather(c, amt=.45, fade=0, yel=0, rust=0, streak=1.0, tint=(66, 58, 48), grain=.05):
        W, H, r = c.w, c.h, c.r; A_ = (0, 0, W, H); n = noise(W, H, max(W, H)/5, r, 4)
        if yel: c.im = ImageChops.multiply(c.im, Image.new('RGB', (W, H), mix((255, 255, 255), (246, 224, 168), yel)))
        if fade: c.im = ImageEnhance.Color(c.im).enhance(1-.35*fade); c.im.paste((202, 197, 187), A_, lut(n, lambda v: (.16+.34*v)*fade)); q = noise(W, H, c.k*3.2, r, 3); c.im.paste((214, 208, 196), A_, lut(q, lambda v: (v-.80)*3*fade))
        c.mul(lut(n, lambda v: 1-.20*amt*(1-v))); k = max(4, int(W/(5*SS))); s = Image.frombytes('L', (k, 5), r.randbytes(k*5)).resize((W, H), Image.BICUBIC); s = lut(s, lambda v: (v-.60)*2.6); s = ImageChops.multiply(s, lut(Image.linear_gradient('L').resize((W, H)), lambda v: 1-.8*v)); a = lut(s, lambda v: v*.40*amt*streak); c.im.paste(hx(tint), A_, a); c.g = ImageChops.multiply(c.g, lut(a, lambda v: 1-.7*v))
        b = max(3, int(c.k*4)); e = Image.new('L', (W, H), 255); ImageDraw.Draw(e).rectangle((b, b, W-b, H-b), fill=0); e = ImageChops.multiply(e.filter(BL(b*1.1)), lut(noise(W, H, c.k*16, r, 3), lambda v: .15+.85*v)); a = lut(e, lambda v: v*.50*amt); c.im.paste(hx(tint), A_, a); c.g = ImageChops.multiply(c.g, lut(a, lambda v: 1-.6*v))
        if rust:
            q = ImageChops.multiply(lut(noise(W, H, c.k*9, r, 5), lambda v: (v-.50)*4), lut(e, lambda v: v*2.2)); c.im.paste((112, 58, 28), A_, lut(q, lambda v: v*.9*rust)); c.g = ImageChops.multiply(c.g, lut(q, lambda v: 1-v*rust))
            for _ in range(int(5*rust)): x = r.randrange(W); L = int(H*r.uniform(.2, .8)); w = max(2, int(c.k*r.uniform(.8, 2.4))); m = Image.new('L', (w*4, L)); ImageDraw.Draw(m).rectangle((w, 0, w*3, L), fill=200); m = ImageChops.multiply(m, Image.linear_gradient('L').resize(m.size).transpose(Image.FLIP_TOP_BOTTOM)).filter(BL(w*.8)); c.put(m, x, 0, (126, 72, 38), None, .55*rust)
        if grain: g = Image.frombytes('L', (W//SS, H//SS), r.randbytes((W//SS)*(H//SS))).resize((W, H), Image.BILINEAR); c.mul(lut(g, lambda v: 1-grain*(1-v)))
    def done(c): c.weather(**c.wx); return c.im.resize((c.w//SS, c.h//SS), Image.LANCZOS), c.g.resize((c.w//SS, c.h//SS), Image.LANCZOS)

# ================================================================ 가게 간판 틀
def side_info(c, x0, x1, y0, y1, tel, floor, fg, bg, glow):
    """오른쪽 끝에 층수 상자와 전화번호"""
    w = x1-x0; h = y1-y0; cx = (x0+x1)/2
    if floor and tel: a = y0+h*.10; b = y0+h*.58; m = ft(floor, 'SDH', w*.62, (b-a)*.66, .8, 1.15); c.rect((cx-w*.42, a, cx+w*.42, b), fg, glow, int(h*.07)); c.mid(m, cx, (a+b)/2, bg, glow); m = ft(tel, 'SDB', w*.94, h*.20, .7, 1.1); c.mid(m, cx, y0+h*.77, fg, glow)
    elif floor: m = ft(floor, 'SDH', w*.66, h*.42, .8, 1.2); c.rect((cx-w*.45, y0+h*.18, cx+w*.45, y0+h*.82), fg, glow, int(h*.08)); c.mid(m, cx, y0+h*.5, bg, glow)
    elif tel:
        a, b = tel.rsplit('-', 1); a = ft(a, 'SDB', w*.80, h*.22, .7, 1.1); b = ft(b, 'SDH', w*.95, h*.40, .7, 1.1); c.mid(a, cx, y0+h*.27, fg, glow); c.mid(b, cx, y0+h*.64, fg, glow)

def flex(c, main, bg, fg, font='HL', sub=None, sfg=None, sfont='SDE', tel=None, floor=None, icon=None, ic=None, ibg=None, food_=None, bands=(), ol=None, olw=.05, sh=None, ol2=None, lit=.72, fr=(158, 160, 162), n=2, wx=None, sm=(.72, 1.25), subpos='top', bold=0, track=0, right=None, seam=True):
    """실사 출력 천이나 아크릴을 씌운 등박스. 판 전체가 빛난다"""
    c.fill(bg); c.lamps(lit, n); t = int(max(4, c.k*3.4)); H, W = c.h, c.w; sfg = sfg or fg; tg = min(1, lit+.18)
    for a, b, col in bands: c.rect((0, H*a, W, H*b), col, lit*.95)
    if right: rx = W*(1-right[0]); c.rect((rx, 0, W, H), right[1], lit)
    c.mul(lut(noise(W, H, W/5, c.r, 2), lambda v: .95+.05*v)); x0 = t+H*.10; x1 = W-t-H*.10
    if food_: im, m = food(food_, int(H*.90), c.r); c.put(ImageChops.multiply(m, lut(m, lambda v: v)), x0-H*.04, H*.05, im, lit*.9); x0 += H*.92
    if icon:
        q = H*.70; cy = H*.5
        if ibg: c.rect((x0, cy-q/2, x0+q, cy+q/2), ibg, lit, int(q*.5)); c.mid(IC(icon, int(q*.66)), x0+q/2, cy, ic or bg if not isinstance(ic or bg, tuple) or not isinstance((ic or bg)[0], (tuple, str)) else '#ffffff', tg)
        else: c.mid(IC(icon, int(q*.95)), x0+q/2, cy, ic or fg, tg)
        x0 += q+H*.12
    if tel or floor:
        w = min(W*.24, H*1.25) if not right else W*right[0]-t-H*.18; x1 = x1 if not right else W-t-H*.09; side_info(c, x1-w, x1, H*.08, H*.92, tel, floor, right[2] if right else sfg, right[1] if right else (bg if not isinstance(bg, tuple) or not isinstance(bg[0], (tuple, str)) else bg[0]), tg); x1 -= w+H*.14
    cx = (x0+x1)/2; w = x1-x0
    if sub:
        a, b = (.13, .33) if subpos == 'top' else (.72, .89); m = ft(sub, sfont, w*.92, H*(b-a), .7, 1.15, track=.02); c.mid(m, cx, H*(a+b)/2, sfg, tg); y0, y1 = (.38, .90) if subpos == 'top' else (.11, .67)
    else: y0, y1 = .15, .85
    m = ft(main, font, w, H*(y1-y0), *sm, track=track, bold=bold); c.vinyl(m, cx, H*(y0+y1)/2, fg, tg, ol, olw, sh, ol2=ol2)
    if seam and W/H > 4.2 and c.r.random() < .7: x = int(W*c.r.uniform(.3, .7)); c.d.line([(x, t), (x, H-t)], fill=(120, 116, 108), width=1)
    c.shade(.06); c.frame(t, fr); c.wx = wx or dict(amt=c.r.uniform(.35, .75), yel=c.r.choice([0, 0, .2, .35]))

def channel(c, main, bg, face, font='DH', sub=None, sface=None, tex='flat', icon=None, iface=None, hc=None, side=(72, 72, 74), cap=None, fr=None, halo=.6, sfont='SDE', right=None, rface=None, sm=(.78, 1.22), subpos='bottom', align='c', wx=None, line=None, icon2=None, bold=0, track=0):
    """어두운 판에 LED 채널 글자. 글자와 번짐만 빛난다"""
    c.tex(tex, bg); H, W = c.h, c.w; t = c.frame(max(3, c.k*2.4), fr or mix(bg, (120, 120, 124), .3)); x0 = t+H*.18; x1 = W-t-H*.18; sface = sface or face
    if line: g = t+H*.055; ln = Image.new('L', (W, H)); ImageDraw.Draw(ln).rounded_rectangle((g, g, W-g, H-g), H*.08, outline=255, width=max(3, int(H*.022))); c.neon(ln, W/2, H/2, line, w=max(2, int(H*.018)))
    if right: w = min(W*.2, H*1.0); m = ft(right, 'SDH', w, H*.34, .8, 1.15); c.led(m, x1-w/2, H*.5, rface or sface, side, halo=halo*.7); x1 -= w+H*.2
    if icon: q = int(H*.60); c.led(IC(icon, q), x0+q/2, H*.5, iface or face, side, hc, halo, cap=cap, dep=max(2, int(H*.02))); x0 += q+H*.20
    if icon2: q = int(H*.60); c.led(IC(icon2, q), x1-q/2, H*.5, iface or face, side, hc, halo, cap=cap, dep=max(2, int(H*.02))); x1 -= q+H*.20
    w = x1-x0; cx = (x0+x1)/2
    if sub:
        a, b = (.74, .87) if subpos == 'bottom' else (.13, .27); m = ft(sub, sfont, w*.94, H*(b-a), .75, 1.15, track=.06); c.led(m, cx if align == 'c' else x0+m.width/2, H*(a+b)/2, sface, side, halo=halo*.5, dep=2); y0, y1 = (.16, .66) if subpos == 'bottom' else (.35, .84)
    else: y0, y1 = .20, .80
    m = ft(main, font, w, H*(y1-y0), *sm, bold=bold, track=track); c.led(m, cx if align == 'c' else x0+m.width/2, H*(y0+y1)/2, face, side, hc, halo, cap=cap); c.wx = wx or dict(amt=c.r.uniform(.25, .5), streak=.8)

def backlit(c, main, bg, metal, hc=(255, 206, 140), font='SDM', sub=None, tex='stone', icon=None, sm=(.85, 1.15), sfont='SDS', track=.08, wx=None):
    c.tex(tex, bg); H, W = c.h, c.w; x0 = H*.35; x1 = W-H*.35
    if icon: q = int(H*.52); c.back(IC(icon, q), x0+q/2, H*.5, metal, hc); x0 += q+H*.24
    m = ft(main, font, x1-x0, H*(.44 if sub else .54), *sm, track=track); c.back(m, (x0+x1)/2, H*(.42 if sub else .5), metal, hc)
    if sub: m = ft(sub, sfont, (x1-x0)*.8, H*.12, .85, 1.1, track=.22); c.back(m, (x0+x1)/2, H*.80, metal, hc, .7, dep=1)
    c.shade(.12); c.frame(max(2, c.k*1.3), mix(bg, (0, 0, 0), .35)); c.wx = wx or dict(amt=.35, streak=.7)

def spots(c, n, col=(255, 214, 150), g=.95):
    """위에서 비추는 갓등"""
    H, W = c.h, c.w; m = Image.new('L', (W, H)); d = ImageDraw.Draw(m)
    for i in range(n): x = W*(i+.5)/n; d.polygon([(x-H*.16, 0), (x+H*.16, 0), (x+H*.85, H*1.0), (x-H*.85, H*1.0)], fill=255)
    m = ImageChops.lighter(m.filter(BL(H*.13)), Image.new('L', (W, H), 96)); m = ImageChops.multiply(m, lut(Image.linear_gradient('L').resize((W, H)), lambda v: 1-.45*v)); c.im.paste(col, (0, 0, W, H), lut(m, lambda v: v*.15)); c.g = ImageChops.lighter(c.g, lut(m, lambda v: v*g))
    for i in range(n): x = W*(i+.5)/n; c.d.polygon([(x-H*.05, 0), (x+H*.05, 0), (x+H*.11, H*.085), (x-H*.11, H*.085)], fill=(38, 36, 34)); c.gd.rectangle((x-H*.11, 0, x+H*.11, H*.085), fill=0); c.rect((x-H*.09, H*.082, x+H*.09, H*.105), (255, 236, 200), 1)

def board(c, main, col, fg, font='GS', sub=None, tex='wood', lamps=3, carve=True, icon=None, seal=None, sm=(.75, 1.2), sfont='NM', wx=None, fr=None, sfg=None, ol=None, bold=0, subpos='top', food_=None):
    """나무나 철판에 새기거나 칠한 글자. 갓등이 비춘다"""
    c.tex(tex, col, .9); H, W = c.h, c.w; x0 = H*.22; x1 = W-H*.22
    if food_: im, m = food(food_, int(H*.8), c.r); c.put(m, x0-H*.08, H*.10, im); x0 += H*.86
    if icon: q = int(H*.58); c.mid(IC(icon, q), x0+q/2, H*.53, fg); x0 += q+H*.16
    if seal: q = int(H*.40); c.rect((x1-q, H*.5-q/2, x1, H*.5+q/2), (168, 34, 26), None, int(q*.12)); m = VT(seal, 'GS', 100, .04) if len(seal) < 3 else T(seal, 'GS', 100); c.mid(rs(m, q*.66, q*.80), x1-q/2, H*.5, (246, 236, 220)); x1 -= q+H*.16
    if sub: a, b = (.15, .31) if subpos == 'top' else (.74, .88); m = ft(sub, sfont, (x1-x0)*.8, H*(b-a), .8, 1.1, track=.08); c.mid(m, (x0+x1)/2, H*(a+b)/2, sfg or fg); y0, y1 = (.36, .88) if subpos == 'top' else (.16, .70)
    else: y0, y1 = .19, .86
    m = ft(main, font, x1-x0, H*(y1-y0), *sm, bold=bold); cx = (x0+x1)/2; cy = H*(y0+y1)/2
    if carve: c.mid(m, cx-2, cy-3, (12, 8, 5), None, .7); c.mid(m, cx+2, cy+2, (250, 240, 220), None, .22)
    c.vinyl(m, cx, cy, fg, None, ol); n = noise(m.width, m.height, 5, c.r, 3); c.mid(ImageChops.multiply(m, lut(n, lambda v: (v-.66)*2)), cx, cy, col, None, .8); c.shade(.10); c.frame(max(3, c.k*3), fr or mix(col, (0, 0, 0), .45))
    if lamps: spots(c, lamps)
    c.wx = wx or dict(amt=.5)

def tin(c, main, bg, fg, font='HL', sub=None, tel=None, icon=None, bands=(), sfg=None, fade=.6, rust=.6, yel=.2, ol=None, sm=(.75, 1.2), sfont='SDE', left=None, bold=0):
    """불이 안 들어오는 오래된 칠 간판"""
    c.fill(bg); H, W = c.h, c.w; x0 = H*.16; x1 = W-H*.16; sfg = sfg or fg
    for a, b, col in bands: c.rect((0, H*a, W, H*b), col)
    if left: q = H*.78; m = VT(left[0], 'HL', 100, .06); c.rect((x0, H*.11, x0+q*.62, H*.89), left[1], None, int(H*.04)); c.mid(rs(m, q*.46, H*.66), x0+q*.31, H*.5, left[2]); x0 += q*.62+H*.14
    if icon: q = int(H*.64); c.mid(IC(icon, q), x0+q/2, H*.5, sfg); x0 += q+H*.12
    if tel: w = min(W*.26, H*1.35); side_info(c, x1-w, x1, H*.1, H*.9, tel, None, sfg, bg, None); x1 -= w+H*.12
    if sub: m = ft(sub, sfont, (x1-x0)*.95, H*.17, .75, 1.1, track=.05); c.mid(m, (x0+x1)/2, H*.80, sfg); y0, y1 = .13, .66
    else: y0, y1 = .16, .84
    m = ft(main, font, x1-x0, H*(y1-y0), *sm, bold=bold); c.vinyl(m, (x0+x1)/2, H*(y0+y1)/2, fg, None, ol)
    for x in (H*.09, W-H*.09):
        for y in (H*.09, H*.91): c.d.ellipse((x-3, y-3, x+3, y+3), fill=(120, 112, 100)); c.d.ellipse((x-2, y-3, x+1, y), fill=(190, 186, 176))
    c.shade(.08); c.frame(max(2, c.k*2.2), mix(bg if isinstance(bg, str) else bg[0], (110, 104, 96), .55)); c.wx = dict(amt=.95, fade=fade, rust=rust, yel=yel, streak=1.3)

def neonsign(c, items, bg='#15161a', tex='flat', wx=None, fr=None, border=None):
    """네온 줄글씨. items=(글 또는 기호, 글꼴 또는 'icon', 색, 중심x, 중심y, 폭, 높이, 윤곽여부)"""
    c.tex(tex, bg); H, W = c.h, c.w; c.frame(max(2, c.k*1.8), fr or (44, 44, 48))
    if border: g = c.k*7; ln = Image.new('L', (W, H)); ImageDraw.Draw(ln).rounded_rectangle((g, g, W-g, H-g), c.k*10, outline=255, width=max(3, int(c.k*2.2))); c.neon(ln, W/2, H/2, border, w=max(2, int(c.k*1.6)))
    for s, f, col, x, y, bw, bh, out in items: m = IC(s, int(min(bw*W, bh*H))) if f == 'icon' else (vft(s[1:], f, bw*W, bh*H) if s[0] == '|' else ft(s, f, bw*W, bh*H, .8, 1.2)); c.neon(m, W*x, H*y, col, w=max(2, int(c.k*(1.5 if out else 1.8))), outline=out)
    c.wx = wx or dict(amt=.3, streak=.6)

def dots(c, rows, p, bg=(14, 14, 15), off=(34, 32, 31)):
    """LED 전광판. rows=(글, 글꼴, 색, x점, y점, 높이점)"""
    c.fill(bg); nx = c.w//p; ny = c.h//p; low = Image.new('RGB', (nx, ny)); 
    for s, f, col, x, y, h in rows:
        m = T(s, f, 200, .03) if f != 'icon' else IC(s); m = m.resize((max(1, int(m.width*h/m.height)), h), Image.BOX); m = lut(m, lambda v: 1 if v > .42 else 0); low.paste(hx(col), (int(x), int(y), int(x)+m.width, int(y)+h), m)
    big = low.resize((nx*p, ny*p), Image.NEAREST); lum = ImageOps.grayscale(big).point(lambda v: 255 if v > 20 else 0); dot = Image.new('L', (p*4, p*4)); ImageDraw.Draw(dot).ellipse((p*.5, p*.5, p*3.5, p*3.5), fill=255); dot = dot.resize((p, p), Image.LANCZOS); g = Image.new('L', (nx*p, ny*p))
    row = Image.new('L', (nx*p, p)); [row.paste(dot, (i*p, 0)) for i in range(nx)]; [g.paste(row, (0, j*p)) for j in range(ny)]
    ox = (c.w-nx*p)//2; oy = (c.h-ny*p)//2; c.im.paste(off, (ox, oy, ox+nx*p, oy+ny*p), g); on = ImageChops.multiply(g, lum); c.im.paste(big, (ox, oy), on); f = Image.new('L', (c.w, c.h)); f.paste(on, (ox, oy)); hal = f.filter(BL(p*1.1)); bf = Image.new('RGB', (c.w, c.h)); bf.paste(big, (ox, oy)); c.im = ImageChops.lighter(c.im, ImageChops.multiply(bf.filter(BL(p*1.2)), Image.new('RGB', bf.size, (120, 120, 120)))); c.g = ImageChops.lighter(f, lut(hal, lambda v: v*.6))

def led_run(c): p = max(4, c.h//25); q = c.w//p; dots(c, [('어서오세요', 'NG', '#ff3a24', 4, 5, 15), ('24시', 'NG', '#5cff5c', q-55, 5, 15), ('☆', 'SDH', '#ffc23a', q-14, 7, 11)], p); c.frame(int(c.h*.05), (60, 60, 62)); c.wx = dict(amt=.35)
def split(c, parts, lit=.72, fr=(150, 152, 154), wx=None):
    """색이 다른 칸을 이어 붙인 간판. parts=(폭 비율, 바탕, 글, 글자색, 글꼴, 세로여부, 테두리색)"""
    W, H = c.w, c.h; x = 0; c.fill('#ffffff'); c.lamps(lit, 2)
    for f, bg, s, fg, font, vert, ol in parts:
        w = W*f; c.rect((x, 0, x+w+1, H), bg, lit)
        if s.startswith('@'): im, m = food(s[1:], int(H*.86), c.r); c.put(m, x+w/2-m.width/2, H*.07, im, lit)
        elif s.startswith('#'): c.mid(IC(s[1:], int(min(w, H)*.66)), x+w/2, H/2, fg, .9)
        else:
            ls = s.split('/'); 
            for i, q in enumerate(ls): m = vft(q, font, w*.62, H*.74) if vert else ft(q, font, w*.88, H*(.62 if len(ls) == 1 else .74/len(ls)), .72, 1.25); c.vinyl(m, x+w/2, H*(.5 if len(ls) == 1 else .16+.68*(i+.5)/len(ls)), fg, .92, ol)
        x += w
    c.shade(.06); c.frame(None, fr); c.wx = wx or dict(amt=c.r.uniform(.4, .8), yel=c.r.choice([0, .25]))

def awning(c, main, a, b, fg, font='JUA', sub=None, glow=.12):
    """줄무늬 차양 앞단에 쓴 글자"""
    W, H = c.w, c.h; n = 22; c.fill(a)
    for i in range(0, n, 2): c.d.rectangle((W*i/n, 0, W*(i+1)/n, H*.52), fill=hx(b))
    c.im.paste(grad(W, int(H*.52), '#ffffff', '#8c8c8c'), (0, 0), Image.new('L', (W, int(H*.52)), 0)); c.mul(lut(Image.linear_gradient('L').resize((W, H)), lambda v: .74+.5*v if v < .52 else 1)); c.rect((0, H*.52, W, H), a)
    c.im.paste((20, 14, 10), (0, int(H*.52), W, int(H*.55)), None); m = ft(main, font, W*.66, H*.34, .8, 1.3); c.mid(m, W*.5 if not sub else W*.40, H*.765, fg)
    if sub: m = ft(sub, 'SDE', W*.24, H*.15, .8, 1.1); c.mid(m, W*.84, H*.77, fg)
    c.g.paste(int(255*glow), (0, 0, W, H)); g = noise(W, H, W/14, c.r, 3, 4); c.mul(lut(g, lambda v: .78+.22*v)); c.wx = dict(amt=.7, fade=.25, streak=1.2)

# ---------------------------------------------------------------- 세로 돌출간판
def vflex(c, main, bg, fg, font='HL', icon=None, ic=None, ibg=None, top=None, tfg=None, bot=None, bfg=None, bbg=None, floor=None, ol=None, ol2=None, sh=None, lit=.72, fr=(158, 160, 162), sm=(.72, 1.35), bands=(), food_=None, wx=None, sub=None, sfg=None, gap=.10, arrow=False, bold=0, tbg=None, edge=None):
    c.fill(bg); W, H = c.w, c.h; c.lamps(lit, 2, True); t = int(max(4, c.k*3.6)); tg = min(1, lit+.18); y0 = t+W*.10; y1 = H-t-W*.10
    for a, b, col in bands: c.rect((0, H*a, W, H*b), col, lit)
    if edge: q = int(W*.075); [c.rect(r_, edge, lit) for r_ in ((0, 0, W*.13, H), (W*.87, 0, W, H))]
    c.mul(lut(noise(W, H, H/6, c.r, 2), lambda v: .95+.05*v))
    if food_: im, m = food(food_, int(W*.86), c.r); c.put(m, W*.07, y0-W*.03, im, lit*.9); y0 += W*.88
    if icon:
        q = W*.68; cy = y0+q/2
        if ibg: c.rect((W/2-q/2, cy-q/2, W/2+q/2, cy+q/2), ibg, lit, int(q/2)); c.mid(IC(icon, int(q*.66)), W/2, cy, ic or '#ffffff', tg)
        else: c.mid(IC(icon, int(q*.96)), W/2, cy, ic or fg, tg)
        y0 += q+W*.10
    if top:
        h = W*.27; m = ft(top, 'SDH', W*.76, h*.80, .7, 1.2)
        if tbg: c.rect((W*.08, y0, W*.92, y0+h*1.25), tbg, lit, int(W*.04)); c.mid(m, W/2, y0+h*.625, tfg or bg, tg); y0 += h*1.25+W*.10
        else: c.mid(m, W/2, y0+h*.5, tfg or fg, tg); y0 += h+W*.08
    if floor:
        h = W*.42; c.rect((W*.10, y1-h, W*.90, y1), bbg or fg, lit, int(W*.05)); m = ft(floor, 'SDH', W*(.66 if not arrow else .46), h*.60, .75, 1.15); c.mid(m, W*(.5 if not arrow else .37), y1-h/2, bfg or (bg if isinstance(bg, str) else '#ffffff'), tg)
        if arrow: q = IC('up', int(h*.62)).rotate(180); c.mid(q, W*.75, y1-h/2, bfg or (bg if isinstance(bg, str) else '#ffffff'), tg)
        y1 -= h+W*.10
    if bot: m = ft(bot, 'SDE', W*(.82 if not edge else .66), W*.17, .7, 1.15); c.mid(m, W/2, y1-W*.09, bfg if (bfg and not floor) else (sfg or fg), tg); y1 -= W*.26
    if sub: m = vft(sub, 'SDE', W*.17, (y1-y0)*.86, .7, 1.3, .16); c.mid(m, W*.82, (y0+y1)/2, sfg or fg, tg); m = vft(main, font, W*.56, y1-y0, *sm, gap, bold); c.vinyl(m, W*.38, (y0+y1)/2, fg, tg, ol, .05, sh, ol2=ol2)
    else: m = vft(main, font, W*.76, y1-y0, *sm, gap, bold); c.vinyl(m, W/2, (y0+y1)/2, fg, tg, ol, .05, sh, ol2=ol2)
    c.shade(.05); c.frame(t, fr); c.wx = wx or dict(amt=c.r.uniform(.4, .8), yel=c.r.choice([0, 0, .25, .4]))

def vchannel(c, main, bg, face, font='DH', icon=None, iface=None, sub=None, sface=None, tex='flat', line=None, floor=None, halo=.6, hc=None, side=(72, 72, 74), sm=(.75, 1.3), cap=None, wx=None, fr=None, bulbs=None, gap=.12, bold=0):
    c.tex(tex, bg); W, H = c.w, c.h; t = c.frame(max(3, c.k*2.6), fr or mix(bg, (120, 120, 124), .3)); y0 = t+W*.16; y1 = H-t-W*.16; sface = sface or face
    if line: g = t+W*.055; ln = Image.new('L', (W, H)); ImageDraw.Draw(ln).rounded_rectangle((g, g, W-g, H-g), W*.09, outline=255, width=max(3, int(W*.026))); c.neon(ln, W/2, H/2, line, w=max(2, int(W*.02))); y0 += W*.04; y1 -= W*.04
    if bulbs:
        q = W*.055; g = t+q*.9; n = int((H-2*g)/(q*2.1)); pts = [(g, g+(H-2*g)*i/n) for i in range(n+1)]+[(W-g, g+(H-2*g)*i/n) for i in range(n+1)]+[(g+(W-2*g)*i/5, y) for i in range(1, 5) for y in (g, H-g)]; m = Image.new('L', (W, H)); d = ImageDraw.Draw(m)
        for i, (x, y) in enumerate(pts): d.ellipse((x-q*.42, y-q*.42, x+q*.42, y+q*.42), fill=255 if i % 3 else 120)
        hal = m.filter(BL(q*.9)); c.im.paste(hx(bulbs), (0, 0, W, H), lut(hal, lambda v: v*.5)); c.g = ImageChops.lighter(c.g, lut(hal, lambda v: v*.6)); c.im.paste(mix(bulbs, (255, 255, 255), .45), (0, 0, W, H), m); c.g = ImageChops.lighter(c.g, m); y0 += W*.06; y1 -= W*.06
    if icon: q = int(W*.58); c.led(IC(icon, q), W/2, y0+q/2, iface or face, side, halo=halo, dep=max(2, int(W*.02)), cap=cap); y0 += q+W*.14
    if floor: m = ft(floor, 'SDH', W*.62, W*.24, .75, 1.15); c.led(m, W/2, y1-W*.12, sface, side, halo=halo*.7, dep=2); y1 -= W*.40
    if sub: m = ft(sub, 'SDE', W*.70, W*.15, .75, 1.15, track=.04); c.led(m, W/2, y1-W*.06, sface, side, halo=halo*.6, dep=2); y1 -= W*.28
    m = vft(main, font, W*.66, y1-y0, *sm, gap, bold); c.led(m, W/2, (y0+y1)/2, face, side, hc, halo, cap=cap, base=W*.5); c.wx = wx or dict(amt=c.r.uniform(.25, .5), streak=.8)

def vrot(c, main, bg, fg, font='SDH', ko=None, lit=.0, mode='led', tex='flat', icon=None, ofg=None, floor=None, track=.05, wx=None, line=None):
    """로마자를 눕혀 쓴 돌출간판"""
    W, H = c.w, c.h
    if mode == 'flex': c.fill(bg); c.lamps(lit or .72, 2, True); t = int(c.k*3.4)
    else: c.tex(tex, bg); t = c.frame(max(3, c.k*2.4), mix(bg, (120, 120, 124), .3))
    y0 = t+W*.16; y1 = H-t-W*.16; ofg = ofg or fg; p = (lambda m, x, y, col: c.led(m, x, y, col, base=W*.4)) if mode == 'led' else ((lambda m, x, y, col: c.neon(m, x, y, col, w=max(2, int(W*.022)))) if mode == 'neon' else (lambda m, x, y, col: c.vinyl(m, x, y, col, .92)))
    if icon: q = int(W*.62); p(IC(icon, q), W/2, y0+q/2, ofg); y0 += q+W*.16
    if floor: m = ft(floor, 'SDH', W*.62, W*.26, .8, 1.1); p(m, W/2, y1-W*.13, ofg); y1 -= W*.42
    m = ft(main, font, y1-y0, W*(.50 if ko else .60), .72, 1.35, track=track).transpose(Image.ROTATE_270); p(m, W*(.60 if ko else .5), (y0+y1)/2, fg)
    if ko: m = ft(ko, 'SDE', (y1-y0)*.8, W*.15, .8, 1.15, track=.16).transpose(Image.ROTATE_270); p(m, W*.20, (y0+y1)/2, ofg)
    if mode == 'flex': c.shade(.05); c.frame(t)
    c.wx = wx or dict(amt=.45)

def vmulti(c, rows, bg='#e8e6df', lit=.7, dark=False, fr=(120, 122, 124), head=None, wx=None):
    """층별 안내 간판. rows=(층, 상호, 바탕, 글자색, 글꼴)"""
    W, H = c.w, c.h; c.fill(bg); c.lamps(lit if not dark else .04, 1, True); t = int(c.k*3.2); y = t
    if head: h = W*.36; c.rect((t, y, W-t, y+h), head[1], lit); c.mid(ft(head[0], 'SDH', W*.78, h*.56, .75, 1.2), W/2, y+h/2, head[2], .9); y += h
    h = (H-t-y)/len(rows)
    for fl, s, b, f, font in rows:
        g = lit*c.r.choice([1, 1, 1, .92, .30]) if not dark else .04; c.rect((t, y, W-t, y+h), b, g); vert = h > W*1.25; tg = min(1, g+.2) if not dark else .95; ls = s.split('/')
        if vert: m = vft(s, font, W*.60, h*.72, .75, 1.3); c.mid(m, W/2, y+h*.58, f, tg); m = ft(fl, 'SDH', W*.40, W*.16, .8, 1.1); c.mid(m, W/2, y+W*.15, f, tg)
        else:
            m = ft(fl, 'SDH', W*.30, h*.17, .8, 1.15); c.mid(m, t+W*.07+m.width/2, y+h*.17, f, tg)
            for i, q in enumerate(ls): m = ft(q, font, W*.80, h*(.48 if len(ls) == 1 else .30), .72, 1.25); c.mid(m, W/2, y+h*(.62 if len(ls) == 1 else .46+.33*i), f, tg)
        c.d.line([(t, y+h), (W-t, y+h)], fill=(70, 70, 70), width=3); c.gd.line([(t, y+h), (W-t, y+h)], fill=0, width=3); c.d.line([(t, y+2), (W-t, y+2)], fill=mix(b, (255, 255, 255), .5), width=1); y += h
    c.frame(t, fr); c.wx = wx or dict(amt=.7, yel=.15)

def vold(c, main, bg, fg, font='HL', top=None, bot=None, fade=.8, rust=.7, lit=.35, icon=None, bands=(), bfg=None, tfg=None, yel=.5):
    c.fill(bg); W, H = c.w, c.h; c.lamps(lit, 2, True); y0 = W*.16; y1 = H-W*.16
    for a, b, col in bands: c.rect((0, H*a, W, H*b), col, lit)
    if icon: q = int(W*.62); c.mid(IC(icon, q), W/2, y0+q/2, tfg or fg, lit); y0 += q+W*.10
    if top: m = ft(top, 'HL', W*.74, W*.22, .75, 1.2); c.mid(m, W/2, y0+W*.11, tfg or fg, lit); y0 += W*.34
    if bot: m = ft(bot, 'HL', W*.78, W*.20, .7, 1.2); c.mid(m, W/2, y1-W*.10, bfg or fg, lit); y1 -= W*.34
    m = vft(main, font, W*.70, y1-y0, .72, 1.35); c.vinyl(m, W/2, (y0+y1)/2, fg, lit)
    c.shade(.05); c.frame(None, (128, 122, 112)); c.wx = dict(amt=1.0, fade=fade, rust=rust, yel=yel, streak=1.3)

# ---------------------------------------------------------------- 네모·동그라미 돌출간판
def sq(c, bg, fg, icon=None, text=None, font='HL', ring=None, round_=True, mode='flex', sub=None, sfg=None, lit=.72, wx=None, ol=None, vt=None, ifg=None, edge=(140, 142, 144)):
    W = c.w; H = c.h; R_ = W/2
    if mode == 'flex': c.fill(bg); c.lamps(lit, 2)
    else: c.tex('flat', bg)
    if ring: m = Image.new('L', (W, H)); d = ImageDraw.Draw(m); w = int(W*.055); g = W*.045; (d.ellipse if round_ else d.rectangle)((g, g, W-g, H-g), outline=255, width=w); (c.put(m, 0, 0, ring, lit) if mode == 'flex' else c.neon(m, W/2, H/2, ring, w=max(2, int(W*.03))))
    def p(m, x, y, col):
        if mode == 'flex': c.vinyl(m, x, y, col, .92, ol)
        elif mode == 'neon': c.neon(m, x, y, col, w=max(2, int(W*.018)), outline=m.width > W*.25 and m.height > H*.25)
        else: c.led(m, x, y, col, dep=max(2, int(W*.018)))
    ifg = ifg or fg
    if icon and text: p(IC(icon, int(W*.44)), W/2, H*.37, ifg); p(ft(text, font, W*(.66 if not (round_ and ring) else .56), H*(.21 if not (round_ and ring) else .19), .75, 1.25), W/2, H*(.72 if not (round_ and ring) else .70), fg)
    elif icon: p(IC(icon, int(W*.62)), W/2, H*.5, ifg)
    elif vt: a, b = vt; p(ft(a, font, W*.64, H*.32, .75, 1.3), W/2, H*.35, fg); p(ft(b, font, W*.64, H*.32, .75, 1.3), W/2, H*.67, fg)
    elif text: p(ft(text, font, W*(.62 if not sub else .60), H*(.56 if not sub else .42), .75, 1.3), W/2, H*(.5 if not sub else .44), fg)
    if sub: p(ft(sub, 'SDE', W*.52, H*.11, .75, 1.15), W/2, H*(.75 if not icon else .88), sfg or fg)
    if round_:
        m = Image.new('L', (W, H), 255); ImageDraw.Draw(m).ellipse((W*.012, H*.012, W*.988, H*.988), fill=0); c.im.paste((58, 58, 60), (0, 0, W, H), m); c.g.paste(0, (0, 0, W, H), m); e = Image.new('L', (W, H)); ImageDraw.Draw(e).ellipse((W*.008, H*.008, W*.992, H*.992), outline=255, width=max(4, int(W*.022))); c.im.paste(grad(W, H, mix(edge, (255, 255, 255), .4), mix(edge, (0, 0, 0), .5)), (0, 0), e); c.g.paste(0, (0, 0, W, H), e)
    else: c.frame(max(4, W*.026), edge)
    c.wx = wx or dict(amt=c.r.uniform(.35, .75), yel=c.r.choice([0, .2]))

# ---------------------------------------------------------------- 입간판·메뉴판·시트지
def chalk(c, title, rows, foot=None, col='#23302b', fr='#6b4a2e', icon=None, tcol='#f3e6b0'):
    c.fill(col); W, H = c.w, c.h; c.im.paste((190, 196, 190), (0, 0, W, H), lut(noise(W, H, W/2, c.r, 5, .6), lambda v: (v-.45)*.36)); r = c.r
    def w(s, f, x, y, bw, bh, cc, left=False):
        m = ft(s, f, bw, bh, .85, 1.15); n = noise(m.width, m.height, 3, r, 2); m = ImageChops.multiply(m, lut(n, lambda v: .35+1.1*v)); c.put(m, x if left else x-m.width/2, y-m.height/2, cc)
    y = H*.13; w(title, 'BR', W*.5, y, W*.78, H*.11, tcol); c.d.line([(W*.14, H*.215), (W*.5, H*.208), (W*.86, H*.217)], fill=(214, 214, 204), width=3)
    if icon: c.mid(IC(icon, int(W*.34)), W*.5, H*.34, (232, 226, 206), None, .85); y0 = .48
    else: y0 = .28
    y1 = .86 if foot else .92
    for i, (a, b) in enumerate(rows): y = H*(y0+(y1-y0)*(i+.5)/len(rows)); w(a, 'PN', W*.12, y, W*.52, H*.055, (238, 236, 226), True); m = ft(b, 'PN', W*.24, H*.05, .85, 1.15); c.put(m, W*.88-m.width, y-m.height/2, r.choice([(250, 214, 150), (244, 190, 190), (238, 236, 226)]))
    if foot: w(foot, 'BR', W*.5, H*.915, W*.74, H*.055, '#f2b8a8')
    c.frame(W*.045, fr); c.g.paste(18, (0, 0, W, H)); c.wx = dict(amt=.5)

def price(c, title, rows, bg='#f6f1e4', tbg='#8c1f16', tfg='#ffffff', fg='#2a211b', font='HL', lit=.62, foot=None, food_=None, alt=None):
    c.fill(bg); W, H = c.w, c.h; c.lamps(lit, 2, True); c.rect((0, 0, W, H*.15), tbg, lit); c.mid(ft(title, font, W*.76, H*.09, .75, 1.25), W/2, H*.078, tfg, .9); y0 = .18; y1 = .95
    if food_:
        for i, k in enumerate(food_): q = int(W/len(food_)*.86); im, m = food(k, q, c.r); c.put(m, W*(i+.5)/len(food_)-q/2, H*.175, im, lit*.9)
        y0 = .19+W/len(food_)*.88/H
    if foot: c.rect((0, H*.92, W, H), tbg, lit); c.mid(ft(foot, 'SDE', W*.84, H*.042, .75, 1.15), W/2, H*.96, tfg, .9); y1 = .90
    for i, (a, b) in enumerate(rows):
        h = (y1-y0)/len(rows); y = H*(y0+h*(i+.5))
        if alt and i % 2: c.rect((0, y-H*h/2, W, y+H*h/2), alt, lit)
        m = ft(a, 'SDE', W*.54, H*min(.05, h*.62), .8, 1.1); c.put(m, W*.09, y-m.height/2, fg, .8); m = ft(b, 'SDH', W*.26, H*min(.045, h*.56), .8, 1.1); c.put(m, W*.91-m.width, y-m.height/2, tbg, .8); c.d.line([(W*.08, y+H*h/2), (W*.92, y+H*h/2)], fill=mix(fg, bg, .72), width=1)
    c.frame(W*.03, (150, 148, 142)); c.wx = dict(amt=.6, yel=.2)

def xban(c, bg, top, main, mfg, sub, food_=None, icon=None, foot=None, fbg='#ffffff', ffg='#222222', tfg=None, font='DH', ol=None):
    """접이식 배너와 입간판"""
    c.fill(bg); W, H = c.w, c.h; ls = main.split('/'); c.mid(ft(top, 'SDE', W*.80, H*.035, .75, 1.1), W/2, H*.065, tfg or mfg)
    for i, s in enumerate(ls): c.vinyl(ft(s, font, W*.84, H*.125, .72, 1.3), W/2, H*(.165+.135*i), mfg, None, ol)
    y = .12+.135*len(ls)
    if food_: q = int(min(W*.94, H*(.80-y))); im, m = food(food_, q, c.r); c.put(m, W/2-q/2, H*(y+.80)/2-q/2+H*.01, im)
    if icon: q = int(min(W*.62, H*(.74-y))); c.mid(IC(icon, q), W/2, H*(y+.78)/2, mfg)
    c.rect((0, H*.82, W, H), fbg)
    for i, s in enumerate(sub): c.mid(ft(s, 'SDE' if i else 'SDH', W*.84, H*(.05 if i == 0 else .032), .75, 1.12), W/2, H*(.865+.06*i), ffg)
    c.mul(lut(noise(W, H, W/2, c.r, 3, 2), lambda v: .86+.14*v)); c.g.paste(12, (0, 0, W, H)); c.wx = dict(amt=.6, fade=.2)

def sheet(c, rows, bg=((26, 32, 36), (44, 50, 52)), glass=.18, icon=None, ifg=None):
    """유리창에 붙인 시트지 글씨. 유리는 어둡게, 밤에는 안쪽 불빛이 조금 비친다. rows=(글, 글꼴, 색, 중심y, 폭, 높이, 세로)"""
    c.fill(bg); W, H = c.w, c.h; b = noise(W, H, W/1.6, c.r, 3, 1.5); c.im.paste((98, 104, 104), (0, 0, W, H), lut(b, lambda v: (v-.5)*.8)); c.g = lut(b, lambda v: glass*(.6+.6*v)); d = c.d
    for k in range(3): x = W*c.r.uniform(-.2, .9); c.put(Image.new('L', (int(W*.10), H), 26), x, 0, (190, 206, 214))
    if icon: c.mid(IC(icon, int(W*.4)), W/2, H*.22, ifg or '#ffffff', .05)
    for s, f, col, y, bw, bh, v in rows: m = vft(s, f, W*bw, H*bh) if v else ft(s, f, W*bw, H*bh, .75, 1.25); c.vinyl(m, W/2, H*y, col, .06)
    c.frame(W*.04, (134, 136, 138)); c.wx = dict(amt=.6)

def cloth(c, bg, parts, fr=None, bands=(), glow=0, rope=True, wr=1.0, wx=None):
    """현수막. parts=(글, 글꼴, 색, 중심x, 중심y, 폭, 높이, 테두리)"""
    c.fill(bg); W, H = c.w, c.h
    for a, b, col in bands: c.rect((0, H*a, W, H*b), col)
    for s, f, col, x, y, bw, bh, ol in parts:
        m = IC(s[1:], int(min(bw*W, bh*H))) if s[0] == '#' else ft(s, f, bw*W, bh*H, .72, 1.25); c.vinyl(m, x*W, y*H, col, None, ol, .06)
    g = noise(W, H, W/16, c.r, 3, 1.8); c.mul(lut(g, lambda v: 1-.22*wr*(1-v))); f = noise(W, H, W/7, c.r, 2, 6); c.mul(lut(f, lambda v: 1-.16*wr*(1-v)))
    for x in (.006, .994): c.put(Image.new('L', (int(W*.014), H), 255), W*x-W*.007, 0, (108, 78, 48))
    if glow: c.g.paste(int(255*glow), (0, 0, W, H))
    c.wx = wx or dict(amt=.6, fade=.12, streak=.8)

# ================================================================ 1~63 정해진 그림
def plaque(c, s, vert=False, ink=((250, 220, 140), (196, 142, 56)), font='WB', bold=.012):
    """현판. 검은 옻칠 바탕에 해서, 둘레는 단청 테"""
    W, H = c.w, c.h; c.tex('woodv' if vert else 'wood', (40, 35, 32), 3); c.im = Image.blend(c.im, Image.new('RGB', (W, H), (20, 17, 16)), .5); d = c.d; t = int(min(W, H)*.125)
    for q in ((0, 0, W, t), (0, H-t, W, H), (0, 0, t, H), (W-t, 0, W, H)): d.rectangle(q, fill=(20, 74, 60))
    def mot(x, y, q, i):
        a, b = [((178, 52, 30), (232, 176, 60)), ((30, 70, 140), (214, 226, 226))][i % 2]
        for k in range(6): u = x+q*.52*math.cos(k*1.047); v = y+q*.52*math.sin(k*1.047); d.ellipse((u-q*.34, v-q*.34, u+q*.34, v+q*.34), fill=a, outline=(236, 228, 206), width=max(1, int(q*.07)))
        d.ellipse((x-q*.36, y-q*.36, x+q*.36, y+q*.36), fill=b); d.ellipse((x-q*.16, y-q*.16, x+q*.16, y+q*.16), fill=(140, 30, 22))
    q = t*.40; n = int((W-t)/(t*1.25)); m = int((H-t)/(t*1.25))
    for i in range(n+1): [mot(t/2+(W-t)*i/n, y, q, i) for y in (t/2, H-t/2)]
    for i in range(1, m): [mot(x, t/2+(H-t)*i/m, q, i+1) for x in (t/2, W-t/2)]
    for g, col, w in ((0, (92, 24, 18), 5), (t-7, (226, 214, 184), 3), (t-3, (150, 38, 24), 5)): d.rectangle((g, g, W-g-1, H-g-1), outline=col, width=w)
    sh = Image.new('L', (W, H)); ImageDraw.Draw(sh).rectangle((t, t, W-t, H-t), outline=255, width=t//3); c.im.paste((0, 0, 0), (0, 0, W, H), lut(sh.filter(BL(t*.25)), lambda v: v*.5)); iw = W-2*t; ih = H-2*t; k = len(s)
    for i, ch in enumerate(s):
        m = ft(ch, font, iw*.74 if vert else iw/k*.80, ih/k*.84 if vert else ih*.80, .85, 1.2, bold=bold); x, y = (W/2, t+ih*(i+.5)/k) if vert else (t+iw*(i+.5)/k, H/2)
        c.mid(m.filter(BL(3)), x+3, y+5, (0, 0, 0), None, .8); c.mid(m, x-1, y-2, (255, 244, 214), None, .8); c.mid(m, x+1, y+2, mix(ink[1], (0, 0, 0), .5)); c.mid(m, x, y, ink); nn = noise(m.width, m.height, 9, c.r, 3); c.mid(ImageChops.multiply(m, lut(nn, lambda v: (v-.55)*1.4)), x, y, mix(ink[1], (60, 30, 10), .4), None, .5)
    c.g.paste(20, (0, 0, W, H)); c.wx = dict(amt=.4, streak=.5)
def f_taxi(c): c.fill(((255, 236, 176), (246, 206, 112)), .82); W, H = c.w, c.h; c.lamps(.85, 1); c.mid(ft('택시', 'SDH', W*.56, H*.60), W*.5, H*.42, '#16243c', .5); c.mid(ft('TAXI', 'SDH', W*.36, H*.17, track=.2), W*.5, H*.84, '#16243c', .5); c.frame(int(H*.045), (226, 226, 222)); c.wx = dict(amt=.2)
def f_busled(c): dots(c, [('402', 'SDH', '#ffb02e', 5, 4, 24), ('남산', 'NG', '#ffe9b0', 72, 6, 20), ('광화문', 'NG', '#ffe9b0', 121, 6, 20)], 6)
def f_busside(c):
    W, H = c.w, c.h; c.fill('#f2f3f0', .35); c.rect((0, 0, W*.20, H), '#1d5fb0', .35); c.mid(ft('402', 'SDH', W*.155, H*.46), W*.10, H*.5, '#ffffff', .4); c.mid(ft('남산 ↔ 광화문'.replace('↔', '-'), 'SDH', W*.62, H*.30), W*.60, H*.27, '#16202c', .3); y = H*.60; c.d.line([(W*.24, y), (W*.97, y)], fill=(29, 95, 176), width=5); st = ['남산공원', '소월로', '숭례문', '시청', '광화문']
    for i, s in enumerate(st): x = W*(.28+.65*i/4); c.d.ellipse((x-8, y-8, x+8, y+8), fill=(255, 255, 255), outline=(29, 95, 176), width=4); c.mid(ft(s, 'SDB', W*.13, H*.14, .9, 1.05), x, H*.80, '#28323c', .3)
    c.frame(int(H*.03), (190, 192, 194)); c.wx = dict(amt=.3)
def plate(c, bg, fg, a, b, left=None, band=None, tag=None):
    W, H = c.w, c.h; c.fill(bg); c.d.rounded_rectangle((3, 3, W-4, H-4), H*.12, outline=hx(fg), width=max(3, int(H*.028))); x0 = W*.045
    if band: c.rect((W*.02, H*.07, W*.085, H*.93), band, None, int(H*.06)); c.mid(ft('KOR', 'SDB', W*.05, H*.14), W*.053, H*.80, '#ffffff'); c.d.ellipse((W*.040, H*.24, W*.066, H*.40), outline=(255, 255, 255), width=2); x0 = W*.105
    if left: m = VT(left, 'SDH', 120, .05); c.put(rs(m, W*.09, H*.72, .8, 1.2), x0, H*.14, fg); x0 += W*.10
    c.vinyl(ft(a+' '+b, 'SDH', W*.965-x0, H*.70, .62, 1.0), (x0+W*.965)/2, H*.51, fg, None); 
    for x in (W*.23, W*.77): c.d.ellipse((x-5, H*.06, x+5, H*.06+10), fill=(120, 120, 120))
    c.g.paste(24, (0, 0, W, H)); c.wx = dict(amt=.5)
def f_tunnel(c): channel(c, '남산3호터널', '#23302e', '#f4f6f0', 'SDH', tex='flat', halo=.35, sm=(.8, 1.1)); W, H = c.w, c.h
def f_tunnel(c):
    c.tex('galva', '#2c3a38', 4); W, H = c.w, c.h; m = ft('남산3호터널', 'SDH', W*.50, H*.60, .85, 1.1, track=.04); c.led(m, W*.30, H*.5, '#fbf6e6', (90, 92, 92), halo=.5); m = ft('Namsan 3 Tunnel', 'SDB', W*.36, H*.40, .85, 1.1); c.led(m, W*.77, H*.52, '#fbf6e6', (90, 92, 92), halo=.4); c.frame(int(H*.045), (120, 126, 124)); c.wx = dict(amt=.7, streak=1.4)
def f_subway(c):
    W, H = c.w, c.h; c.fill('#f3f4f2', .85); c.lamps(.85, 1); c.rect((W*.80, 0, W, H), '#f7c60f', .9); c.mid(ft('3', 'SDH', W*.12, H*.62), W*.90, H*.5, '#111111', .5); c.rect((0, 0, W*.035, H), '#16357f', .8); q = H*.56; c.rect((W*.07, H*.22, W*.07+q, H*.22+q), '#16357f', .8, int(q/2)); c.mid(ft('1', 'SDH', q*.4, q*.58), W*.07+q/2, H*.5, '#ffffff', .95); m = ft('종각역', 'SDH', W*.36, H*.44); c.put(m, W*.25, H*.16, '#15181c', .5); m = ft('Jonggak Station', 'SDB', W*.36, H*.17); c.put(m, W*.253, H*.68, '#3a4048', .5); c.frame(int(H*.035), (96, 100, 104)); c.wx = dict(amt=.35)
def petals(c, n, s0, s1, cols=('#f6c3cf', '#fbdde4', '#f0a9bb', '#ffffff'), y0=0, y1=1, al=.9, x0=0, x1=1):
    r = c.r; ly = Image.new('RGBA', (c.w, c.h)); d = ImageDraw.Draw(ly)
    for _ in range(n):
        x = c.w*r.uniform(x0, x1); y = c.h*r.uniform(y0, y1); s = r.uniform(s0, s1)*c.k; t = r.random()*6.28; q = [(0, -1), (.42, -.62), (.52, -.05), (.24, .62), (0, .9), (-.24, .62), (-.52, -.05), (-.42, -.62), (-.1, -.86)]; d.polygon([(x+s*(u*math.cos(t)-v*math.sin(t)), y+s*(u*math.sin(t)+v*math.cos(t))) for u, v in q], fill=hx(r.choice(cols))+(int(255*al*r.uniform(.6, 1)),))
    c.im.paste(ly, (0, 0), ly)
def branch(c, pts, n, s, flip=False):
    """벚꽃 가지"""
    d = c.d; d.line([(c.w*x, c.h*y) for x, y in pts], fill=(92, 66, 58), width=int(c.k*1.6), joint='curve'); r = c.r
    for _ in range(n):
        i = r.randrange(len(pts)-1); t = r.random(); x = c.w*(pts[i][0]*(1-t)+pts[i+1][0]*t)+r.gauss(0, 5)*c.k; y = c.h*(pts[i][1]*(1-t)+pts[i+1][1]*t)+r.gauss(0, 5)*c.k; q = s*c.k*r.uniform(.6, 1.2); a0 = r.random()*6; col = r.choice([(248, 206, 216), (252, 226, 232), (242, 180, 196)])
        for k in range(5): u = x+q*.6*math.cos(a0+k*1.257); v = y+q*.6*math.sin(a0+k*1.257); d.ellipse((u-q*.5, v-q*.5, u+q*.5, v+q*.5), fill=col)
        d.ellipse((x-q*.24, y-q*.24, x+q*.24, y+q*.24), fill=(206, 92, 112))
def f_glyph(c):
    """12번 글판. 새로 지은 문장"""
    W, H = c.w, c.h; c.fill(multi(W, H, [(0, '#cfe3ea'), (.55, '#eef0e2'), (1, '#e9e6bf')])); n = noise(W, H, W/5, c.r, 4); c.im.paste((255, 255, 250), (0, 0, W, H), lut(n, lambda v: (v-.45)*.8)); d = c.d
    for k, (y, col) in enumerate(((.80, '#b9cf8c'), (.87, '#9dbd6c'), (.94, '#86ab58'))): d.polygon([(0, H)]+[(W*i/40, H*(y+.035*math.sin(i*.22+k*2)+.02*math.sin(i*.5+k))) for i in range(41)]+[(W, H)], fill=hx(col))
    branch(c, [(1.02, .06), (.90, .13), (.80, .10), (.70, .20)], 74, 3.4); branch(c, [(1.02, .30), (.93, .30), (.86, .40)], 40, 3.0); petals(c, 46, 1.2, 2.6, y0=.1, y1=.95)
    for i, (s, x) in enumerate((('접어 둔 마음을 펴면', .37), ('골목마다 봄이 앉아 있다', .44))): m = ft(s, 'BR', W*.70, H*.215, .9, 1.1); c.mid(m, W*x, H*(.33+.27*i), '#2f3b34')
    c.g.paste(30, (0, 0, W, H)); c.mul(lut(noise(W, H, W/12, c.r, 2, 3), lambda v: .93+.07*v)); c.wx = dict(amt=.35)
def f_pojang(c):
    W, H = c.w, c.h; c.fill(('#d9481a', '#b93410'), .32); its = [('우동', '#fff3d0'), ('잔치국수', '#ffe14a'), ('꼼장어', '#fff3d0'), ('닭발', '#ffe14a'), ('소주', '#fff3d0')]; x = .02; ws = (.15, .27, .22, .15, .15)
    for (s, col), w in zip(its, ws): c.vinyl(ft(s, 'HN', W*w*.90, H*.60, .75, 1.2), W*(x+w/2), H*.5, col, .55, None, sh='#5e1505', shd=.05); x += w+.01
    g = noise(W, H, W/15, c.r, 3, 4); c.mul(lut(g, lambda v: .74+.26*v)); c.g = ImageChops.multiply(c.g, lut(g, lambda v: .7+.3*v)); c.wx = dict(amt=.9, streak=1.3)
def f_busstop(c):
    W, H = c.w, c.h; c.fill('#23272b', .05); c.rect((0, H*.80, W, H), '#2f7fc4', .8); c.led(ft('종로2가', 'SDH', W*.70, H*.42, .85, 1.15), W*.5, H*.31, '#ffffff', (60, 60, 62), halo=.35); c.mid(ft('Jongno 2-ga', 'SDB', W*.44, H*.13), W*.5, H*.665, '#d7dde2', .8); c.mid(ft('종각 · 광화문 방면', 'SDB', W*.62, H*.11), W*.5, H*.90, '#ffffff', .95); c.frame(int(H*.03), (120, 124, 128)); c.wx = dict(amt=.3)
def hills(c, cols, y0, y1, amp=.06, seed=0):
    for k, col in enumerate(cols): y = y0+(y1-y0)*k/max(1, len(cols)-1); c.d.polygon([(0, c.h)]+[(c.w*i/60, c.h*(y+amp*(math.sin(i*.11+k*2.1+seed)+.45*math.sin(i*.29+k*1.3+seed)+.2*math.sin(i*.8+k)))) for i in range(61)]+[(c.w, c.h)], fill=hx(col))
def city(c, y, hmax, col, win=None, n=46, x0=0, x1=1, tower=False, g=.8):
    r = c.r; x = c.w*x0; d = c.d; gd = c.gd
    while x < c.w*x1:
        w = c.w*(x1-x0)/n*r.uniform(.6, 1.7); h = c.h*hmax*r.uniform(.25, 1)**1.4; d.rectangle((x, c.h*y-h, x+w, c.h*y), fill=mix(col, (0, 0, 0), r.random()*.25))
        if win:
            p = max(3, int(c.k*.9)); yy = c.h*y-h+p
            while yy < c.h*y-p:
                xx = x+p*.6
                while xx < x+w-p:
                    if r.random() < .5: q = (xx, yy, xx+p*.55, yy+p*.6); d.rectangle(q, fill=mix(win, (255, 160, 80), r.random()*.6)); gd.rectangle(q, fill=int(255*g))
                    xx += p*1.1
                yy += p*1.3
        x += w*1.04
    if tower: X = c.w*(x0+(x1-x0)*.72); Y = c.h*y; h = c.h*hmax*2.1; d.polygon([(X-c.w*.022, Y), (X-c.w*.016, Y-h*.6), (X-c.w*.004, Y-h), (X+c.w*.004, Y-h), (X+c.w*.016, Y-h*.6), (X+c.w*.022, Y)], fill=mix(col, (150, 170, 200), .25))
def f_stopad(c):
    W, H = c.w, c.h; c.fill(multi(W, H, [(0, '#f7d9a8'), (.4, '#f3a87c'), (.7, '#a3708c'), (1, '#3b3d5c')])); d = c.d; d.ellipse((W*.55, H*.30, W*.79, H*.46), fill=(255, 240, 200)); hills(c, ['#9d7288', '#6d5a78', '#3e4460', '#262b40'], .50, .74, .035); d.polygon([(W*.36, H), (W*.70, H), (W*.565, H*.74), (W*.535, H*.74)], fill=(226, 206, 190)); petals(c, 70, 1.2, 3.2); c.mid(ft('서울을 걷는 밤', 'NM', W*.78, H*.075), W*.5, H*.13, '#3a2430'); c.mid(ft('봄 산책 지도 12곳', 'SDB', W*.5, H*.034), W*.5, H*.205, '#5a3440'); c.mid(ft('동네 도서관에서 무료로 나눠 드립니다', 'SDB', W*.74, H*.026), W*.5, H*.93, '#f5e6d8'); c.lamps(.8, 3, True); c.frame(int(W*.03), (90, 94, 98)); c.wx = dict(amt=.2)

WHITE = (240, 243, 239)
def rbase(c, bg, bw=.018, inset=.032, rad=.07, gw=.15):
    W, H = c.w, c.h; c.fill(bg, gw); c.mul(lut(noise(W, H, W/3, c.r, 3), lambda v: .93+.07*v)); p = max(4, int(c.k*1.15)); hx_ = Image.new('L', (p*2, p*2), 255); dd = ImageDraw.Draw(hx_); dd.line([(0, 0), (p*2, p*2)], fill=236); dd.line([(0, p*2), (p*2, 0)], fill=236); tl = Image.new('L', (W, H))
    for y in range(0, H, p*2):
        for x in range(0, W, p*2): tl.paste(hx_, (x, y))
    c.mul(tl); d = c.d; g = H*inset if W > H else W*inset; q = (g, g, W-g-1, H-g-1); w = max(3, int(min(W, H)*bw)); d.rounded_rectangle(q, H*rad, outline=WHITE, width=w); c.gd.rounded_rectangle(q, H*rad, outline=125, width=w); c.wx = dict(amt=.42, streak=.7)
def rseam(c, n=3):
    for i in range(1, n): y = int(c.h*i/n); c.d.line([(0, y), (c.w, y)], fill=(0, 0, 0), width=1); c.im = Image.blend(c.im, c.im, 0)
def rt(c, ko, en, cx, cy, bw, hk, left=False, col=WHITE):
    """한글 크게, 아래 로마자 작게"""
    a = ft(ko, 'SDH', bw, hk, .80, 1.06); b = ft(en, 'SDB', bw, hk*.40, .80, 1.06) if en else None; tot = a.height+(b.height+hk*.22 if b else 0); y = cy-tot/2; x = (lambda m: cx if left else cx-m.width/2); c.put(a, x(a), y, col, .5)
    if b: c.put(b, x(b), y+a.height+hk*.22, col, .5)
def rarrow(c, name, cx, cy, q): c.mid(IC(name, int(q)), cx, cy, WHITE, .5)
def rfork(c, up, left=None, right=None, bg='#00704a', no=None, dist=None):
    """교차로 예고 표지"""
    rbase(c, bg); W, H = c.w, c.h; d = c.d; x = W*.5; w = H*.062
    for dd, f in ((d, WHITE), (c.gd, 128)):
        dd.rectangle((x-w/2, H*.50, x+w/2, H*.93), fill=f); dd.polygon([(x, H*.40), (x+w*1.5, H*.52), (x-w*1.5, H*.52)], fill=f)
        for s, on in ((-1, left), (1, right)):
            if on: X = x+s*W*.105; dd.rectangle((min(x, X), H*.70-w/2, max(x, X), H*.70+w/2), fill=f); dd.polygon([(X+s*w*1.6, H*.70), (X-s*w*.2, H*.70-w*1.4), (X-s*w*.2, H*.70+w*1.4)], fill=f)
            else: X = x+s*W*.05; dd.rectangle((min(x, X), H*.70-w*.3, max(x, X), H*.70+w*.3), fill=f)
    rt(c, up[0], up[1], W*.5, H*.215, W*.80, H*.175)
    for s, q in ((-1, left), (1, right)):
        if q: rt(c, q[0], q[1], W*(.5+s*.305), H*.70, W*.27, H*.165)
        elif s < 0 and no or s > 0 and dist:
            X = W*(.5+s*.30)
            if s < 0: h = H*.23; c.rect((X-h*.78, H*.70-h/2, X+h*.78, H*.70+h/2), WHITE, .5, int(h*.22)); c.rect((X-h*.71, H*.70-h*.43, X+h*.71, H*.70+h*.43), '#1b4fa0', .2, int(h*.17)); c.mid(ft(no, 'SDH', h*1.0, h*.52), X, H*.70, WHITE, .5)
            else: c.mid(ft(dist, 'SDB', W*.18, H*.12), X, H*.70, WHITE, .5)
def rlist(c, arrow, items, bg='#00704a', side='l', dist=None, no=None):
    """화살표 하나에 행선지 하나나 둘"""
    rbase(c, bg); W, H = c.w, c.h; ax = W*(.15 if side == 'l' else .85); tx = W*(.60 if side == 'l' else .42); rarrow(c, arrow, ax, H*(.5 if not dist else .42), H*.46)
    if dist: c.mid(ft(dist, 'SDB', W*.18, H*.11), ax, H*.82, WHITE, .5)
    n = len(items)
    for i, (k, e) in enumerate(items): rt(c, k, e, tx, H*(.5 if n == 1 else .28+.44*i), W*.64, H*(.27 if n == 1 else .185))
    if n == 2: c.d.line([(tx-W*.32, H*.5), (tx+W*.32, H*.5)], fill=WHITE, width=2)
def rname(c, ko, en, a, b, bg='#0a4c9c'):
    """도로명판"""
    rbase(c, bg, .02); W, H = c.w, c.h; c.mid(ft(ko, 'SDH', W*.80, H*.38, .8, 1.1), W*.5, H*.33, WHITE, .5); c.mid(ft(en, 'SDB', W*.60, H*.135, .8, 1.06), W*.5, H*.655, WHITE, .5); m = ft(a, 'SDB', W*.2, H*.12); c.put(m, W*.09, H*.80, WHITE, .5); m2 = ft(b, 'SDB', W*.2, H*.12); c.put(m2, W*.91-m2.width, H*.80, WHITE, .5); y = H*.86; x0 = W*.09+m.width+W*.04; x1 = W*.91-m2.width-W*.04; c.d.line([(x0, y), (x1-10, y)], fill=WHITE, width=max(3, int(H*.02))); c.d.polygon([(x1, y), (x1-H*.09, y-H*.05), (x1-H*.09, y+H*.05)], fill=WHITE)
def speed(c, x, y, q, s, fg='#111111'): c.rect((x-q, y-q, x+q, y+q), '#c8161d', .3, int(q)); r = q*.80; c.rect((x-r, y-r, x+r, y+r), '#f4f4f0', .5, int(r)); c.mid(ft(s, 'SDH', q*1.16, q*.86, .8, 1.1), x, y, fg, .1)
def f_speed(c): c.fill('#e9eae6', .3); speed(c, c.w/2, c.h/2, c.w*.495, '50'); c.wx = dict(amt=.35)
def wbase(c, bg='#f7c300', line='#141414'): W, H = c.w, c.h; c.fill(bg, .3); c.mul(lut(noise(W, H, W/3, c.r, 3), lambda v: .94+.06*v)); g = H*.035; c.d.rounded_rectangle((g, g, W-g, H-g), H*.07, outline=hx(line), width=max(4, int(H*.028))); c.wx = dict(amt=.45)
def f_school(c):
    wbase(c, '#f8cf00', '#141414'); W, H = c.w, c.h; speed(c, W*.19, H*.52, H*.33, '30'); c.mid(ft('어린이', 'SDH', W*.30, H*.25, .8, 1.15), W*.55, H*.26, '#c0121a', .3); c.mid(ft('보호구역', 'SDH', W*.36, H*.25, .8, 1.15), W*.55, H*.57, '#141414', .1); c.mid(ft('SCHOOL ZONE', 'SDH', W*.36, H*.11), W*.55, H*.82, '#141414', .1); c.mid(IC('walk', int(H*.58)), W*.83, H*.52, '#141414', .1); c.mid(IC('walk', int(H*.40)), W*.915, H*.62, '#141414', .1)
def f_curve(c):
    wbase(c); W, H = c.w, c.h; m = Image.new('L', (256, 256)); d = ImageDraw.Draw(m); d.line([(150, 246), (150, 190), (142, 160), (110, 130), (84, 112), (76, 90), (76, 62)], fill=255, width=42, joint='curve'); d.polygon([(20, 76), (76, 8), (132, 76)], fill=255); c.mid(m.resize((int(H*.72),)*2, Image.LANCZOS), W*.22, H*.5, '#141414', .1); c.mid(ft('급커브', 'SDH', W*.50, H*.38, .8, 1.15), W*.66, H*.40, '#141414', .1); c.mid(ft('SHARP CURVE', 'SDH', W*.44, H*.12), W*.66, H*.75, '#141414', .1)
def f_down(c):
    wbase(c); W, H = c.w, c.h; m = Image.new('L', (256, 256)); d = ImageDraw.Draw(m); d.polygon([(16, 84), (16, 214), (240, 214)], fill=255); d.line([(92, 60), (184, 124)], fill=255, width=22); d.polygon([(214, 146), (160, 142), (192, 98)], fill=255); c.mid(m.resize((int(H*.70),)*2, Image.LANCZOS), W*.22, H*.48, '#141414', .1); c.mid(ft('내리막', 'SDH', W*.50, H*.36, .8, 1.15), W*.66, H*.36, '#141414', .1); c.mid(ft('10% · 500 m', 'SDH', W*.42, H*.17), W*.66, H*.73, '#c0121a', .1)
def f_slow(c): wbase(c, '#f8cf00'); W, H = c.w, c.h; c.mid(ft('천천히', 'SDH', W*.80, H*.50, .8, 1.25), W*.5, H*.42, '#141414', .1); c.mid(ft('SLOW', 'SDH', W*.40, H*.16, track=.2), W*.5, H*.82, '#c0121a', .1)
def f_buslane(c): rbase(c, '#0a4c9c'); W, H = c.w, c.h; c.mid(IC('bus', int(H*.56)), W*.18, H*.48, WHITE, .5); c.mid(ft('버스전용차로', 'SDH', W*.60, H*.25, .75, 1.1), W*.635, H*.33, WHITE, .5); c.mid(ft('BUS LANE', 'SDB', W*.36, H*.11), W*.635, H*.58, WHITE, .5); c.mid(ft('07:00 - 21:00', 'SDH', W*.42, H*.13), W*.635, H*.79, '#f8d640', .5)
def f_nopark(c):
    W, H = c.w, c.h; c.fill('#eef0ec', .35); q = H*.40; x = W*.24; y = H*.5; c.rect((x-q, y-q, x+q, y+q), '#c8161d', .3, int(q)); r = q*.80; c.rect((x-r, y-r, x+r, y+r), '#1553a6', .25, int(r)); k = q*.62
    for s in (-1, 1): c.d.line([(x-k, y-s*k), (x+k, y+s*k)], fill=(200, 22, 29), width=int(q*.17))
    c.mid(ft('주·정차 금지', 'SDH', W*.46, H*.22, .75, 1.1), W*.70, H*.33, '#c8161d', .3); c.mid(ft('견인지역', 'SDH', W*.34, H*.20), W*.70, H*.66, '#1a1a1a', .1); c.frame(int(H*.02), (170, 172, 174)); c.wx = dict(amt=.5)
def f_cross(c):
    rbase(c, '#0a4c9c'); W, H = c.w, c.h; x = W*.24; m = Image.new('L', (256, 256)); ImageDraw.Draw(m).polygon([(128, 14), (250, 236), (6, 236)], fill=255); q = int(H*.80); c.mid(m.resize((q, q), Image.LANCZOS), x, H*.48, WHITE, .5); c.mid(IC('walk', int(q*.60)), x, H*.55, '#101820', .05)
    for i in range(5): c.rect((x-q*.36+i*q*.16, H*.815, x-q*.28+i*q*.16, H*.865), '#101820', .05)
    c.mid(ft('횡단보도', 'SDH', W*.46, H*.30, .8, 1.15), W*.70, H*.42, WHITE, .5); c.mid(ft('CROSSWALK', 'SDB', W*.36, H*.12), W*.70, H*.71, WHITE, .5)
def gate(c, main, sub, night):
    W, H = c.w, c.h; st = [(0, '#1b2350'), (.5, '#43356e'), (1, '#a34f6a')] if night else [(0, '#f6b45c'), (.55, '#ea7046'), (1, '#8c3350')]; c.fill(multi(W, H, st), .55 if night else None); q = H/6
    for i in range(6):
        for j in range(5):
            for x in (j*q, W-(j+1)*q): c.rect((x, i*q, x+q+1, i*q+q+1), '#f4f1ea' if (i+j) % 2 else '#17171c', .55 if night else None)
    m = Image.new('L', (W, H)); ImageDraw.Draw(m).ellipse((W*.35-H*.62, H*.22, W*.35+H*.62, H*1.46), fill=255); c.im.paste((255, 226, 160) if not night else (246, 214, 190), (0, 0, W, H), lut(m, lambda v: v*(.85 if not night else .25))); fg = '#fffaf0'; g = 1 if night else None
    c.vinyl(ft('런보드 서울', 'DH', W*.33, H*.60, .8, 1.2), W*.335, H*.5, fg, g, '#4a1830' if not night else '#141838', .06); c.vinyl(ft(main, 'DH', W*.26, H*.44, .8, 1.2), W*.725, H*.42, fg, g, '#4a1830' if not night else '#141838', .06); c.mid(ft(sub, 'SDH', W*.25, H*.13, track=.14), W*.725, H*.81, '#ffe9c0', g)
    c.mul(lut(noise(W, H, W/18, c.r, 3, 2.4), lambda v: .80+.20*v)); c.wx = dict(amt=.3)
def f_cable(c): W, H = c.w, c.h; c.fill(('#e8e6dc', '#d8d4c8')); c.rect((0, H*.72, W, H), '#c2342a'); c.rect((0, H*.66, W, H*.70), '#1f3f7a'); c.mid(IC('cable', int(H*.52)), W*.13, H*.35, '#c2342a'); c.mid(ft('남산 케이블카', 'DH', W*.68, H*.40, .8, 1.2), W*.59, H*.34, '#1f2f58'); c.mid(ft('NAMSAN CABLE CAR', 'SDH', W*.62, H*.12, track=.08), W*.59, H*.86, '#ffffff'); c.wx = dict(amt=.5)
def lampban(c, top, main, sub, st, fg, pet=True, icon=None):
    W, H = c.w, c.h; c.fill(multi(W, H, st))
    if icon == 'lake': [c.d.ellipse((W*(.5-.75), H*(.80+.035*i), W*1.25, H*(.90+.035*i)), fill=mix(st[-1][1], (255, 255, 255), .16+.1*i)) for i in range(3)]
    if icon == 'hill': hills(c, [mix(st[-1][1], (255, 255, 255), .18), mix(st[-1][1], (0, 0, 0), .15)], .78, .88, .03); c.mid(IC('tower', int(W*.56)), W*.62, H*.69, mix(st[-1][1], (0, 0, 0), .25))
    if pet: branch(c, [(1.05, .02), (.72, .07), (.42, .04), (.12, .10)], 74, 9); branch(c, [(-.05, .90), (.3, .94), (.7, .92), (1.05, .97)], 60, 9); petals(c, 34, 3, 6, y0=.12, y1=.9)
    c.mid(ft(top, 'SDH', W*.62, H*.028, track=.06), W/2, H*.185, fg); c.vinyl(vft(main, 'DH', W*.50, H*.46, .8, 1.25), W/2, H*.46, fg, None); c.mid(ft(sub, 'SDH', W*.72, H*.030), W/2, H*.745, fg); c.mul(lut(noise(W, H, W/2.4, c.r, 3, 3), lambda v: .84+.16*v)); c.g.paste(14, (0, 0, W, H)); c.wx = dict(amt=.5)
def f_bike(c):
    W, H = c.w, c.h; c.fill('#f0f2ec', .3); c.rect((0, 0, W, H*.30), '#1c8a5a', .35); c.mid(IC('bike', int(W*.60)), W/2, H*.135, '#ffffff', .6); c.mid(ft('공공자전거', 'SDH', W*.76, H*.052), W/2, H*.265, '#ffffff', .6); c.mid(ft('대여소 1147', 'SDH', W*.62, H*.04), W/2, H*.35, '#1c8a5a', .3); c.rect((W*.09, H*.39, W*.91, H*.68), '#dfe6da', .3); r = c.r; d = c.d
    for _ in range(9): x = W*r.uniform(.1, .9); y = H*r.uniform(.4, .67); d.line([(x, H*.39), (x, H*.68)] if r.random() < .5 else [(W*.09, y), (W*.91, y)], fill=(255, 255, 255), width=r.choice([5, 8, 12]))
    d.line([(W*.09, H*.60), (W*.45, H*.57), (W*.91, H*.62)], fill=(150, 190, 220), width=16); d.ellipse((W*.46, H*.50, W*.56, H*.55), fill=(206, 40, 36))
    for i, s in enumerate(('1. 앱에서 이용권을 고릅니다', '2. 자물쇠 번호를 찍습니다', '3. 타고 나서 대여소에 세웁니다')): m = ft(s, 'SDB', W*.80, H*.022); c.put(m, W*.09, H*(.725+.05*i), '#2a322c', .1)
    c.rect((0, H*.90, W, H), '#1c8a5a', .35); c.mid(ft('안전모를 꼭 써 주세요', 'SDB', W*.76, H*.028), W/2, H*.95, '#ffffff', .6); c.frame(int(W*.025), (150, 154, 156)); c.wx = dict(amt=.5)
def f_vms(c): dots(c, [('광화문', 'NG', '#ffb640', 5, 8, 24), ('right', 'icon', '#ffb640', 77, 12, 17), ('잠실', 'NG', '#ffb640', 97, 8, 24), ('원활', 'NG', '#4cff6a', 150, 8, 24)], c.h//40, off=(40, 38, 36)); c.frame(int(c.h*.03), (120, 122, 124))

FIX = []
def fx(i, name, kind, w, h, m, glow, fn, *a, **k): FIX.append((i, name, kind, w, h, m, glow, fn, a, k))
fx(0, '빈칸', 'blank', 48, 48, (1, 1), 0, lambda c: None)
fx(1, '光化門 현판', 'plaque', 888, 240, (4.28, 1.16), 0, plaque, '門化光')
fx(2, '崇禮門 현판', 'plaque', 224, 493, (1.5, 3.3), 0, plaque, '崇禮門', vert=True, ink=((244, 240, 226), (206, 198, 178)))
fx(3, '普信閣 현판', 'plaque', 468, 180, (2.6, 1.0), 0, plaque, '閣信普', ink=((244, 240, 226), (206, 198, 178)))
fx(4, '택시 지붕등', 'vehicle', 208, 80, (.52, .2), .8, f_taxi)
fx(5, '버스 앞 전광판', 'vehicle', 576, 96, (1.8, .3), .9, f_busled)
fx(6, '버스 옆 노선판', 'vehicle', 448, 112, (1.2, .3), .3, f_busside)
fx(7, '택시 번호판', 'plate', 312, 66, (.52, .11), .1, plate, '#f3c21b', '#16181c', '33바', '4821', left='서울')
fx(8, '승용차 번호판', 'plate', 312, 66, (.52, .11), .1, plate, '#eef0ee', '#16181c', '217가', '5836', band='#1c4f9c')
fx(9, '전기차 번호판', 'plate', 312, 66, (.52, .11), .1, plate, '#a9d4ea', '#122a4a', '304나', '1927', band='#1c6fb4')
fx(10, '남산3호터널', 'tunnel', 1216, 152, (12, 1.5), .8, f_tunnel)
fx(11, '종각역 3번 출구', 'station', 608, 152, (3.2, .8), .85, f_subway)
fx(12, '광화문 글판', 'glyph', 800, 320, (20, 8), .1, f_glyph)
fx(13, '포장마차 글씨', 'tent', 720, 120, (3, .5), .35, f_pojang)
fx(14, '종로2가 정류장', 'station', 384, 128, (1.8, .6), .8, f_busstop)
fx(15, '정류장 광고판', 'station', 312, 468, (1.2, 1.8), .8, f_stopad)
RW, RH = 456, 228; RM = (4.4, 2.2)
def rd(i, name, fn, *a, **k): fx(i, name, 'road', RW, RH, RM, .3, fn, *a, **k)
rd(16, '광화문 서울역', rfork, ('광화문', 'Gwanghwamun'), left=('서울역', 'Seoul Stn.'), dist='300 m')
rd(17, '숭례문 남대문시장', rfork, ('숭례문', 'Sungnyemun'), right=('남대문시장', 'Namdaemun Mkt.'), no='30')
rd(18, '시청 광화문', rlist, 'up', [('시청', 'City Hall'), ('광화문', 'Gwanghwamun')])
rd(19, '경복궁 안국동', rfork, ('경복궁', 'Gyeongbokgung'), right=('안국동', 'Anguk-dong'), no='48')
rd(20, '종로 동대문', rlist, 'right', [('종로', 'Jongno'), ('동대문', 'Dongdaemun')], side='r')
rd(21, '종각 인사동', rfork, ('종각', 'Jonggak'), left=('인사동', 'Insa-dong'), dist='200 m')
rd(22, '남산3호터널 한남대교', rfork, ('남산3호터널', 'Namsan 3 Tunnel'), right=('한남대교', 'Hannamdaegyo'), no='61')
rd(23, '한강대교 여의도', rlist, 'up', [('한강대교', 'Hangangdaegyo Br.'), ('여의도', 'Yeouido')], dist='1 km')
rd(24, '여의도 노량진', rfork, ('노량진', 'Noryangjin'), right=('여의도', 'Yeouido'), no='88')
rd(25, '여의서로(윤중로)', rname, '여의서로', 'Yeouiseo-ro (Yunjung-ro)', '1', '330')
rd(26, '국회의사당', rlist, 'up', [('국회의사당', 'National Assembly')], dist='500 m')
rd(27, '올림픽대로 잠실', rlist, 'right', [('올림픽대로', 'Olympic-daero'), ('잠실', 'Jamsil')], bg='#0a4c9c', side='r')
rd(28, '잠실 롯데월드타워', rlist, 'up', [('잠실', 'Jamsil'), ('롯데월드타워', 'Lotte World Tower')])
rd(29, '석촌호수', rlist, 'right', [('석촌호수', 'Seokchon Lake')], side='r', dist='200 m')
rd(30, '남산공원길', rname, '남산공원길', 'Namsangongwon-gil', '105', '627')
rd(31, '소월로', rname, '소월로', 'Sowol-ro', '1', '389')
fx(32, '제한속도 50', 'road', 228, 228, (.9, .9), .3, f_speed)
rd(33, '어린이보호구역 30', f_school); rd(34, '급커브', f_curve); rd(35, '내리막', f_down); rd(36, '천천히', f_slow); rd(37, '버스전용차로', f_buslane); rd(38, '주정차금지', f_nopark); rd(39, '횡단보도', f_cross)
fx(40, '출발 현수막', 'gate', 1440, 180, (12, 1.5), 0, gate, '남산 출발', 'NAMSAN START', False)
fx(41, '결승 현수막', 'gate', 1440, 180, (12, 1.5), .8, gate, '잠실 도착', 'JAMSIL FINISH', True)
fx(42, '남산 케이블카', 'vehicle', 512, 128, (3.2, .8), 0, f_cable)
fx(43, '여의도 봄꽃', 'pole', 228, 593, (.6, 1.56), .05, lampban, '봄꽃이 온 길', '여의도봄꽃', '4. 3 - 4. 12', [(0, '#fbe4ea'), (.55, '#f4a9bd'), (1, '#d86a8e')], '#6a1f3c')
fx(44, '석촌호수 벚꽃', 'pole', 228, 593, (.6, 1.56), .05, lampban, '호수에 핀 봄', '석촌호수벚꽃', '4. 4 - 4. 12', [(0, '#dff0f6'), (.5, '#9fcfe4'), (1, '#3b86b4')], '#103a5c', icon='lake')
fx(45, '서울', 'pole', 228, 593, (.6, 1.56), .05, lampban, '저녁이 예쁜 도시', '서울', 'SEOUL', [(0, '#f7c77e'), (.5, '#ee8656'), (1, '#7c3a63')], '#fff6e6', pet=False, icon='hill')
fx(46, '공공자전거 안내판', 'info', 256, 512, (.9, 1.8), .3, f_bike)
fx(47, '도로 전광판', 'vms', 800, 160, (7.5, 1.5), .9, f_vms)
def bn(i, name, bg, parts, **k): fx(i, name, 'banner', 660, 110, (5.4, .9), 0, cloth, bg, parts, **k)
bn(48, '남산 벚꽃길 걷기', '#fdf3f5', [('남산 벚꽃길 걷기 대회', 'HL', '#c22a5a', .43, .40, .74, .52, None), ('4월 12일(일) 오전 9시 · 남산공원 광장', 'SDE', '#33302e', .43, .82, .66, .20, None), ('#flower', '', '#f08fae', .91, .5, .14, .74, None)])
bn(49, '종로 야시장', '#1c2452', [('종로 야시장', 'DH', '#ffe14a', .30, .48, .48, .70, '#0c1030'), ('금·토 저녁 6시', 'SDH', '#ffffff', .76, .32, .40, .32, None), ('4월부터 10월까지', 'SDE', '#f2b8c8', .76, .72, .36, .24, None)])
bn(50, '한강 봄밤 음악회', ('#2c3f86', '#8d4d86'), [('한강 봄밤 음악회', 'YS', '#ffffff', .37, .47, .64, .62, None), ('4. 18(토) 19:30', 'SDH', '#ffe9b0', .85, .34, .24, .24, None), ('무료 관람', 'SDH', '#ffe9b0', .85, .70, .18, .22, None)])
bn(51, '봄맞이 대청소', '#ffffff', [('우리 동네', 'SDH', '#1d6fb8', .13, .50, .18, .34, None), ('봄맞이 대청소의 날', 'HL', '#157a3c', .56, .44, .62, .56, None), ('4월 첫째 주 수요일 · 주민 여러분을 기다립니다', 'SDE', '#333333', .56, .86, .56, .16, None)], bands=[(0, .05, '#157a3c'), (.95, 1, '#157a3c')])
bn(52, '수강생 모집', '#ffe100', [('수강생 모집', 'HL', '#d0121b', .29, .50, .50, .64, None), ('통기타 · 드럼 · 피아노', 'SDH', '#1a1a1a', .78, .28, .36, .24, None), ('02-000-0193', 'SDH', '#1b3f9c', .78, .70, .34, .32, None)])
bn(53, '임대 문의', '#ffffff', [('임대', 'HL', '#d0121b', .14, .50, .22, .76, None), ('1층 상가 · 2층 사무실', 'SDH', '#1a1a1a', .60, .30, .60, .30, None), ('주인 직접 02-000-0118', 'SDH', '#1b3f9c', .60, .72, .62, .34, None)])
bn(54, '점포정리', '#d3141c', [('점포정리', 'HL', '#fff000', .27, .50, .46, .76, '#6a0408'), ('전 품목', 'SDH', '#ffffff', .62, .30, .18, .32, None), ('마지막 세일', 'SDH', '#ffffff', .64, .72, .22, .32, None), ('50%', 'SDH', '#fff000', .87, .50, .20, .60, None)])
bn(55, '신장개업', ('#fff8d8', '#ffe88a'), [('신장개업', 'GS', '#c0161c', .30, .50, .48, .72, None), ('첫 손님께 식혜를 드립니다', 'SDE', '#5a2a16', .77, .32, .38, .24, None), ('4월 2일 문을 엽니다', 'SDH', '#5a2a16', .77, .70, .36, .28, None)])
bn(56, '합격을 축하합니다', '#ffffff', [('축', 'GS', '#d0121b', .07, .50, .10, .74, None), ('합격을 축하합니다', 'HL', '#14387f', .47, .48, .64, .58, None), ('이웃 일동', 'SDH', '#333333', .91, .66, .13, .24, None)], bands=[(0, .07, '#14387f'), (.93, 1, '#d0121b')])
bn(57, '무단투기 금지', '#fff36a', [('쓰레기 무단투기 금지', 'HL', '#d0121b', .44, .42, .80, .54, None), ('이곳은 CCTV로 촬영하고 있습니다', 'SDE', '#1a1a1a', .44, .84, .56, .18, None), ('#camera', '', '#1a1a1a', .92, .48, .12, .70, None)])
bn(58, '장수사진 촬영', '#e9f4e4', [('어르신 장수사진 찍어 드립니다', 'HL', '#1f6a3a', .46, .40, .84, .48, None), ('4월 매주 목요일 · 주민센터 2층', 'SDE', '#2c2c2c', .46, .82, .54, .20, None)])
bn(59, '전통시장', '#f58a1f', [('장은 가까운 시장에서', 'JUA', '#ffffff', .38, .48, .68, .56, '#a8480a'), ('주차 1시간', 'SDH', '#fff3c0', .87, .32, .18, .24, None), ('무료', 'SDH', '#fff3c0', .87, .68, .14, .28, None)])
bn(60, '문화강좌', '#1f7f8c', [('봄학기 문화강좌', 'DH', '#ffffff', .34, .46, .58, .62, None), ('서예 · 우쿨렐레 · 사진', 'SDH', '#ffe9a8', .82, .32, .30, .24, None), ('접수 3월 23일부터', 'SDE', '#ffffff', .82, .70, .26, .22, None)])
bn(61, '교통안전', '#ffffff', [('횡단보도 앞에서는 멈춰 주세요', 'HL', '#14387f', .50, .42, .90, .50, None), ('사람이 먼저입니다', 'SDH', '#d0121b', .50, .84, .34, .20, None)], bands=[(0, .06, '#ffd400'), (.94, 1, '#ffd400')])
bn(62, '봄꽃길 교통통제', '#d3141c', [('교통통제', 'HL', '#ffffff', .20, .50, .34, .66, None), ('4월 4일(토) - 12일(일) 여의서로', 'SDH', '#fff000', .68, .30, .58, .28, None), ('버스와 지하철을 이용해 주세요', 'SDH', '#ffffff', .68, .72, .52, .24, None)])
bn(63, '헌책 장터', '#f4ecd8', [('청계천 헌책 장터', 'PC', '#5a2c18', .35, .48, .62, .58, None), ('책 한 권 이천 원', 'BR', '#a83a1e', .84, .50, .26, .40, None)])

# ================================================================ 64번부터 가게 간판
SHOP = []
def sh_(kind, name, w, h, m, glow, fn, *a, **k): SHOP.append((64+len(SHOP), name, kind, int(w), int(h), m, glow, fn, a, k))
def H(name, ratio, fn, *a, w=None, mw=4.0, glow=None, **k):
    w = w or (520 if ratio >= 4 else 420 if ratio >= 3.5 else 372); g = glow if glow is not None else (.85 if fn in (flex, split) else .9 if fn in (channel, neonsign, led_run) else .7 if fn is backlit else .5 if fn is board else 0 if fn is tin else .15); sh_('h', name, w, w/ratio, (mw, round(mw/ratio, 2)), g, fn, *a, **k)
def V(name, ratio, fn, *a, hh=None, mh=3.2, glow=None, **k):
    hh = hh or 432; g = glow if glow is not None else (.85 if fn in (vflex, vmulti) else .9 if fn in (vchannel, vrot, neonsign) else .35); sh_('v', name, hh/ratio, hh, (round(mh/ratio, 2), mh), g, fn, *a, **k)
def Q(name, *a, glow=None, **k): sh_('sq', name, 168, 168, (.9, .9), glow if glow is not None else .85, sq, *a, **k)

H('종로약국', 4.4, flex, '종로약국', '#f3f4ee', '#0a7a3c', 'HL', icon='cross', ic='#ffffff', ibg='#0a8a44', tel='02-000-0142', sub='처방조제 · 영양제 · 한방', bands=[(.93, 1, '#0a8a44')])
H('원조 닭한마리', 4.6, channel, '원조 닭한마리', '#17181b', '#ffd27a', 'DH', sub='SINCE 1978 · 종로 골목 그 집', sface='#ffffff', icon='chicken', iface='#ff8a3c')
H('24시 해장국', 4.0, flex, '24시 해장국', '#ffd400', '#c8141b', 'HL', food_='haejang', sub='선지 · 콩나물 · 황태', sfg='#2a1a10', tel='02-000-0107', ol='#fff8d0')
H('청진동 순대국', 5.0, board, '청진동 순대국', '#3e2618', '#f2e6c8', 'GS', sub='가마솥에 끓인', lamps=4)
H('종로 빈대떡', 4.2, flex, '종로 빈대떡', '#efe2c0', '#231710', 'BR', food_='jeon', sub='녹두 · 해물 · 김치', sfg='#8a2a18', sfont='NM', wx=dict(amt=.8, yel=.4), bold=.012)
H('노래연습장', 4.0, neonsign, [('mic', 'icon', '#ff4fa0', .13, .5, .2, .64, False), ('노래연습장', 'HNP', '#ffe14a', .58, .40, .66, .44, True), ('2F · 새벽 2시까지', 'SDS', '#4fd8ff', .58, .80, .48, .14, False)], border='#ff3f8f')
H('은하수 PC방', 4.6, channel, '은하수 PC방', '#0c1016', '#5fe0ff', 'DH', icon='pad', iface='#ff5aa8', right='2F', rface='#ffffff', sub='24시간 · 최신 그래픽', sface='#ffffff', line='#2f7dff')
H('종각 당구장', 4.4, flex, '종각 당구장', '#0b6b3a', '#ffffff', 'HL', icon='balls', ic='#ffd83c', floor='3F', sfg='#ffd83c', sub='대대 · 중대 · 포켓')
H('구름책방 만화카페', 5.0, channel, '구름책방 만화카페', '#2f7f8f', '#ffffff', 'JUA', tex='slat', icon='book', iface='#ffe680', sub='뒹굴뒹굴 만화 3만 권 · 라면 됩니다')
H('모퉁이 호프', 4.0, channel, '모퉁이 호프', '#1a1210', '#ff9a2e', 'HN', icon='beer', iface='#ffe08a', tex='brick', sub='생맥주 · 노가리 · 골뱅이', sface='#ffe9c4')
H('황금치킨', 3.6, flex, '황금치킨', ('#c5161d', '#96090f'), '#ffe23a', 'JUA', food_='chicken', ol='#4a0406', olw=.07, sub='가마솥 통닭 · 포장 배달', sfg='#ffffff', tel='02-000-0133')
H('솥뚜껑 삼겹살', 4.4, flex, '솥뚜껑 삼겹살', '#b3151b', '#ffffff', 'DH', food_='meat', icon='pig', ic='#ffd9d0', sub='국내산 생삼겹 · 목살', sfg='#ffe14a')
H('골목 곱창', 4.0, channel, '골목 곱창', '#120f0f', '#ff4a2c', 'BR', sub='한우 곱창 · 대창 · 염통', sface='#ffffff', bold=.02, hc='#ff3a1c', line=None, icon='cow', iface='#ffffff')
H('함흥식 냉면', 4.6, flex, '함흥식 냉면', ('#f4f8fa', '#cfe6f2'), '#1c4c9c', 'HL', food_='naeng', sub='회냉면 · 물냉면 · 만두', sfg='#c8141b', tel='02-000-0171')
H('손칼국수', 3.6, board, '손칼국수', '#d2a566', '#1c0f07', 'BR', sub='날마다 미는 반죽', lamps=3, seal='원조', bold=.014, food_='kal')
H('은영이네 분식', 4.6, awning, '은영이네 분식', '#f6f1e6', '#d4232b', '#b3131b', sub='떡볶이·순대·튀김')
H('돌돌김밥', 4.0, flex, '돌돌김밥', '#ff8a1c', '#ffffff', 'JUA', icon='gimbap', ic='#3a1f10', ibg='#ffffff', sub='한 줄도 정성껏', sfg='#4a2206', ol='#8a3c04', right=(.27, '#ffffff', '#d85a00'), tel='02-000-0126')
H('커피 볕', 5.0, backlit, '커피 볕', '#cfc8bb', '#3c3630', font='SDS', sub='COFFEE ROASTERS', icon='coffee')
H('은하다방', 3.8, tin, '은하다방', '#5a1c22', '#f4d47a', 'GS', icon='coffee', sub='커피 · 쌍화차 · 냉차', tel='지하-1층', fade=.3, rust=.6)
H('바른이 치과의원', 5.0, flex, '바른이 치과의원', '#f6f8f8', '#1764a8', 'SDH', icon='tooth', ic='#ffffff', ibg='#1f8fc8', sub='임플란트 · 교정 · 보철', sfg='#1f8fc8', floor='3F')
H('청계한의원', 4.4, flex, '청계한의원', '#f2ead6', '#5a3018', 'GS', icon='hanja', ic='#ffffff', ibg='#7a3f1c', sub='침 · 뜸 · 추나 · 한약', tel='02-000-0159')
H('또렷안경', 4.4, channel, '또렷안경', '#123c86', '#ffffff', 'DH', icon='glasses', sub='시력검사 · 누진렌즈 · 선글라스', sface='#ffe14a', tex='flat')
H('한빛 금은방', 4.2, flex, '한빛 금은방', ('#6d0f1c', '#48060f'), '#f4cf6a', 'GS', icon='ring', ic='#f4cf6a', sub='금 삽니다 · 예물 · 시계 수리', sfg='#ffffff', tel='02-000-0188', ol='#2c0308')
H('우리동네 부동산', 5.0, flex, '우리동네 부동산', '#ffdf00', '#14409a', 'HL', icon='house', ic='#ffffff', ibg='#14409a', sub='매매 · 전세 · 월세 · 상가', sfg='#c8141b', tel='02-000-0164')
H('봄날 미용실', 4.4, flex, '봄날 미용실', ('#fbe3e8', '#f3b7c6'), '#8c2450', 'YS', icon='scissors', ic='#8c2450', sub='커트 · 파마 · 염색', floor='2F', bold=.01)
H('가온 수학학원', 5.0, flex, '가온 수학학원', '#1a3f94', '#ffffff', 'HL', sub='중등 · 고등 · 재수 종합', sfg='#ffe14a', floor='4F', bands=[(.93, 1, '#ffd400')])
H('햇살 고시원', 4.0, flex, '햇살 고시원', '#ffffff', '#d0121b', 'HL', sub='방 있음 · 개인 욕실 · 밥 김치 무료', sfg='#1a3f94', tel='02-000-0175', bands=[(.92, 1, '#1a3f94')], subpos='bottom')
H('한양 전당포', 3.8, flex, '한양 전당포', '#ffe600', '#cc0f18', 'HL', sub='귀금속 · 시계 · 가방 · 카메라', sfg='#111111', icon='ring', ic='#ffe600', ibg='#cc0f18', tel='02-000-0111')
H('낙원악기', 4.4, tin, '낙원악기', '#1d4d86', '#f3f0e4', 'HL', icon='guitar', sub='기타 · 색소폰 · 아코디언 수리', tel='02-000-0136', fade=.35)
H('을지 인쇄소', 5.0, tin, '을지 인쇄소', '#d9d5c6', '#222a34', 'HL', sub='명함 · 전단 · 스티커 · 책자', tel='02-000-0129', left=('인쇄', '#b3261e', '#f7f2e4'), rust=.8, fade=.4)
H('새싹문구', 4.0, flex, '새싹문구', '#9bcf3a', '#ffffff', 'JUA', icon='pen', ic='#ffffff', ibg='#e8662a', ol='#3a6a10', olw=.08, sub='학용품 · 완구 · 복사', sfg='#25480a')
H('장터 족발보쌈', 4.6, channel, '장터 족발보쌈', '#201613', '#ffffff', 'HN', tex='woodv', icon='pig', iface='#ff6a4a', sub='매일 삶는 앞다리 · 02-000-0184', sface='#ffcf6a')
H('밥집 달항아리', 5.0, backlit, '달항아리', '#b9ae9c', '#2a241e', font='NMB', sub='제철 밥상', tex='stone')
H('선술집 골목등', 4.4, board, '골목등', '#241a14', '#f4e3bd', 'PG', sub='숯불 꼬치 · 어묵탕 · 정종', lamps=3, carve=False, bold=.012, seal='술집', tex='woodv')
H('포차 별밤', 3.8, neonsign, [('포차', 'HNP', '#ff3b30', .24, .5, .36, .56, True), ('별밤', 'HNP', '#ffd23a', .64, .5, .36, .56, True), ('star', 'icon', '#ffd23a', .91, .30, .1, .26, False)], tex='slat', bg='#1b1d22')
H('영업중 전광판', 6.6, led_run)
H('구름세탁소', 4.0, flex, '구름세탁소', '#ffffff', '#1573c4', 'JUA', icon='iron', ic='#ffffff', ibg='#1573c4', sub='당일 완성 · 수선 · 운동화', sfg='#e0402c', bands=[(0, .07, '#1573c4'), (.93, 1, '#1573c4')])
H('열쇠 도장 구두수선', 5.6, tin, '열쇠 · 도장 · 구두수선', '#f2c400', '#1a1a1a', 'HL', icon='key', fade=.55, rust=.5, sfg='#b3131b')
H('방앗간 떡집', 4.2, flex, '방앗간 떡집', '#f7ead6', '#7a2f22', 'GS', sub='이바지 · 돌떡 · 맞춤떡', sfg='#3a7a34', tel='02-000-0151', bands=[(0, .06, '#d86a7e'), (.94, 1, '#3a7a34')])
H('바다횟집', 4.0, channel, '바다횟집', '#0b2a5c', '#ffffff', 'HL', icon='fish', iface='#ffcf4a', sub='활어 · 조개구이 · 매운탕', sface='#7fe0ff', line='#38c4ff', hc='#58b8ff')
H('왕만두 찐빵', 3.6, flex, '왕만두 찐빵', '#c5161d', '#ffffff', 'HN', food_='mandu', ol='#5c060a', sub='김이 모락모락', sfg='#ffe14a')
H('하루편의점', 5.4, flex, '하루편의점', '#f7f7f3', '#1a7f86', 'SDH', right=(.20, '#1a7f86', '#ffffff'), floor='24H', bands=[(0, .12, '#f0803c'), (.88, 1, '#1a7f86')], lit=.85, wx=dict(amt=.25))
H('번개 휴대폰 수리', 4.8, flex, '번개 휴대폰수리', '#141414', '#ffe600', 'DH', icon='bolt', ic='#141414', ibg='#ffe600', sub='액정 · 배터리 30분 완성', sfg='#ffffff', tel='02-000-0190', lit=.62)
H('흑백사진관 찰나', 5.2, channel, '흑백사진관 찰나', '#e4e1da', '#fff7e6', 'NMB', tex='stone', icon='camera', side=(40, 40, 42), cap='#2a2a2c', halo=.7, hc='#ffe2b0')
H('찻집 솔바람', 4.6, board, '찻집 솔바람', '#23382c', '#efe6c8', 'PN', tex='woodv', icon='leaf', lamps=3, carve=False, bold=.012)
H('멸치국수', 3.8, flex, '멸치국수', '#fff2c4', '#17457c', 'HN', food_='kal', sub='진한 국물 · 주먹밥', sfg='#b3261e', tel='02-000-0168', fr=(120, 84, 50))
H('할머니 감자탕', 5.6, split, [(.16, '#c5161d', '원/조', '#ffffff', 'HL', False, None), (.52, '#ffd400', '할머니 감자탕', '#a30d14', 'HL', False, '#fff6c0'), (.14, '#fff6da', '@haejang', '', '', False, None), (.18, '#1d1a18', '24시/간영업'.replace('/간', '간/'), '#ffe14a', 'SDH', False, None)])
H('한우 정육식당', 4.4, flex, '한우 정육식당', '#ffffff', '#c8101a', 'HL', icon='cow', ic='#ffffff', ibg='#c8101a', sub='상차림 1인 4,000원', sfg='#222222', tel='02-000-0146', bands=[(.90, 1, '#c8101a')])
H('볼링장 스트라이크', 4.6, neonsign, [('ROCK 볼링', 'SDH', '#37e0ff', .40, .42, .66, .46, True), ('스트라이크', 'HNP', '#ff4fa0', .40, .80, .44, .18, False), ('balls', 'icon', '#ffd23a', .86, .5, .24, .66, False)], bg='#10121c')
H('모범 이발관', 4.0, tin, '모범 이발관', '#eef0ea', '#1c3f86', 'HL', bands=[(0, .10, '#c8202a'), (.90, 1, '#1c3f86')], sub='조발 · 면도 · 염색', icon='scissors', fade=.3, rust=.5, yel=.45)
H('행운 복권방', 4.4, flex, '행운 복권방', '#fff27a', '#1a8a3c', 'HL', icon='clover', ic='#1a8a3c', sub='즉석복권 · 담배 · 음료', sfg='#d0121b', floor='명당')
H('꽃집 오월', 4.4, backlit, '꽃집 오월', '#5b6b52', '#f3ece0', font='YS', icon='flower', tex='vslat', hc=(255, 214, 170), sub='꽃다발 · 화분')
H('책방 한 장', 4.6, backlit, '책방 한 장', '#22304a', '#e8dcc0', font='NM', icon='book', tex='flat', hc=(255, 220, 160), sub='BOOKS & TEA')
H('초록 스터디카페', 5.0, channel, '초록 스터디카페', '#f1f1ec', '#2fae62', 'SDH', tex='flat', side=(24, 90, 50), sub='24시간 · 1인실 · 5층', sface='#2fae62', halo=.35)
H('환전 EXCHANGE', 4.4, flex, '환전 換錢 EXCHANGE', '#0d4a9a', '#ffe14a', 'SDH', sub='USD · JPY · CNY · EUR', sfg='#ffffff', right=(.20, '#ffe14a', '#0d4a9a'), floor='환율')
H('국밥 한 그릇', 3.8, board, '국밥 한 그릇', '#1f1c1a', '#f7f0de', 'BR', lamps=3, food_='sundae', carve=False, tex='flat', bold=.016, seal='돼지')
H('주꾸미 볶음', 4.0, flex, '주꾸미볶음', ('#ff5a1c', '#c9240c'), '#ffffff', 'HN', food_='tteok', ol='#5c1204', olw=.06, sub='불맛 · 볶음밥은 꼭', sfg='#ffe14a', tel='02-000-0122')
H('동네빵집 밀밭', 4.6, board, '동네빵집 밀밭', '#6e4626', '#fff1d8', 'JUA', lamps=3, carve=False, sub='아침 8시 첫 빵', sfont='SDE', subpos='bottom', fr='#5a3a20')
H('내과의원', 5.0, flex, '서린 내과의원', '#f4f8f4', '#17803c', 'SDH', icon='cross', ic='#17803c', sub='건강검진 · 예방접종 · 내시경', sfg='#45524a', floor='2F')
H('노포 설렁탕', 4.8, board, '노포 설렁탕', '#5a2f18', '#fbe9b8', 'HL', lamps=0, sub='1962년부터 한자리', sfont='NM', wx=dict(amt=.9, fade=.35), glow=0)
H('LP바 한밤', 4.2, neonsign, [('LP Bar', 'PN', '#ff9a3c', .30, .5, .42, .66, False), ('한밤', 'PN', '#ffe6b0', .72, .46, .32, .56, False), ('B1', 'SDS', '#ff4f5e', .92, .80, .08, .16, False)], bg='#201512', tex='wood')
H('철물점', 5.0, tin, '종로철물 공구', '#2a6a4a', '#ffffff', 'HL', sub='배관 · 전기 · 페인트', tel='02-000-0115', sfg='#ffe14a', fade=.35, rust=.9)

V('종로약국', 4.0, vflex, '종로약국', '#f4f6f0', '#0a7a3c', 'HL', icon='cross', ic='#ffffff', ibg='#0a8a44', bot='1층')
V('노래연습장', 4.4, vchannel, '노래연습장', '#1a0d22', '#ffe14a', 'HN', icon='mic', iface='#ff4fa0', floor='2F', bulbs='#ff9a3c', sface='#ffffff')
V('PC방', 3.4, vchannel, 'PC방', '#0c1016', '#ffffff', 'DH', icon='pad', iface='#5fe0ff', floor='2F', line='#2f7dff', sub='24시간', sface='#5fe0ff')
V('당구장', 3.6, vflex, '당구장', '#0b6b3a', '#ffffff', 'HL', icon='balls', ic='#ffd83c', floor='3F', bbg='#ffd83c', bfg='#0b3f22')
V('층별 안내 A', 3.2, vmulti, [('5F', '햇살/고시원', '#ffffff', '#1a3f94', 'HL'), ('4F', '사주/타로', '#5a2a86', '#ffe9a0', 'HL'), ('3F', '당구장', '#0b6b3a', '#ffffff', 'HL'), ('2F', '호프/치킨', '#ffcf1a', '#a8121a', 'HN'), ('1F', '약국', '#ffffff', '#0a7a3c', 'HL')], hh=460, mh=4.2)
V('COFFEE', 4.2, vrot, 'COFFEE', '#2a2320', '#fff1d6', 'SDH', icon='coffee', ko=None)
V('치과', 3.0, vflex, '치과', '#ffffff', '#1764a8', 'HL', icon='tooth', ic='#ffffff', ibg='#1f8fc8', floor='3F', bbg='#1764a8', bfg='#ffffff', bot=None)
V('한의원', 3.6, vflex, '한의원', '#f2ead6', '#5a3018', 'GS', icon='hanja', ic='#ffffff', ibg='#7a3f1c', floor='4F', bbg='#7a3f1c', bfg='#ffffff')
V('삼겹살', 3.4, vflex, '삼겹살', '#b3151b', '#ffffff', 'DH', food_='meat', bot='숯불구이', sfg='#ffe14a')
V('곱창', 3.2, vchannel, '곱창', '#141010', '#ff4a2c', 'BR', icon='cow', iface='#ffffff', sub='24시', sface='#ffcf6a', bold=.02)
V('호프 치킨', 4.2, vflex, '호프치킨', '#ffcf1a', '#a8121a', 'HN', icon='beer', ic='#a8121a', bot='02-000-0133', ol='#fff6c8')
V('봄날미용실', 4.4, vflex, '봄날미용실', ('#fbe3e8', '#f3b7c6'), '#8c2450', 'YS', icon='scissors', floor='2F', bbg='#8c2450', bfg='#ffffff', bold=.01)
V('전당포', 3.4, vflex, '전당포', '#ffe600', '#cc0f18', 'HL', top='귀금속', tbg='#cc0f18', tfg='#ffe600', bot='시계·명품', sfg='#111111')
V('귀금속', 3.6, vflex, '귀금속', ('#6d0f1c', '#48060f'), '#f4cf6a', 'GS', icon='ring', ic='#f4cf6a', top='금 삽니다', tfg='#ffffff')
V('사주타로', 4.0, vflex, '사주타로', ('#3a1c6a', '#7a3a94'), '#ffe9a0', 'YS', icon='moon', ic='#ffe14a', floor='지하1층', bbg='#ffe9a0', bfg='#3a1c6a', bold=.012)
V('부동산', 3.4, vflex, '부동산', '#ffdf00', '#14409a', 'HL', top='매매 전세', tbg='#c8141b', tfg='#ffffff', bot='02-000-0164', sfg='#c8141b')
V('은하다방', 3.8, vold, '은하다방', '#6a1f26', '#f4d47a', 'GS', icon='coffee', bot='지하 1층', fade=.7)
V('해장국', 3.4, vflex, '해장국', '#c5161d', '#ffffff', 'HL', food_='haejang', floor='24시', bbg='#ffe14a', bfg='#a30d14', ol='#5c060a')
V('냉면', 3.0, vflex, '냉면', ('#f4f8fa', '#bfe0f0'), '#1c4c9c', 'HL', food_='naeng', bot='함흥식')
V('횟집', 3.0, vchannel, '횟집', '#0b2a5c', '#ffffff', 'HL', icon='fish', iface='#ffcf4a', line='#38c4ff', sub='활어', sface='#7fe0ff')
V('만화카페', 4.0, vflex, '만화카페', '#ffe14a', '#1c1c1c', 'JUA', icon='book', ic='#ffffff', ibg='#e8482a', floor='5F', bbg='#1c1c1c', bfg='#ffe14a')
V('고시원', 3.6, vflex, '고시원', '#ffffff', '#1a3f94', 'HL', top='방 있음', tbg='#d0121b', tfg='#ffffff', bot='02-000-0175', sfg='#d0121b')
V('영어회화', 4.0, vflex, '영어회화', '#1a3f94', '#ffffff', 'HL', top='TALK', tbg='#ffd400', tfg='#1a3f94', floor='6F', bbg='#ffffff', bfg='#1a3f94')
V('목욕탕', 3.6, vold, '목욕탕', '#e9ecea', '#1b5fa8', 'HL', icon='steam', tfg='#c8202a', bot='남탕 여탕', bfg='#c8202a', fade=.5)
V('포차', 3.0, neonsign, [('|포차', 'HNP', '#ff3b30', .5, .60, .62, .56, True), ('star', 'icon', '#ffd23a', .5, .17, .5, .16, False), ('심야', 'HNP', '#ffd23a', .5, .92, .5, .06, False)], border='#ffd23a')
V('선술집', 4.0, vchannel, '선술집', '#2a1a12', '#ffd9a0', 'PG', tex='woodv', icon='beer', iface='#ffd9a0', sub='2층', bold=.015, halo=.8)
V('층별 안내 병원', 3.0, vmulti, [('7F', '정형외과', '#ffffff', '#1764a8', 'SDH'), ('6F', '피부과', '#fff5f2', '#c0466a', 'SDH'), ('5F', '치과', '#ffffff', '#1f8fc8', 'SDH'), ('4F', '한의원', '#f2ead6', '#6a3a1c', 'SDH'), ('3F', '안과', '#ffffff', '#1a8a5a', 'SDH'), ('1F', '약국', '#0a8a44', '#ffffff', 'SDH')], head=('서린빌딩', '#2c3640', '#ffffff'), hh=460, mh=4.6)
V('안경', 3.0, vflex, '안경', '#123c86', '#ffffff', 'DH', icon='glasses', ic='#ffe14a', bot='시력검사', sfg='#ffe14a')
V('BILLIARDS', 5.0, vrot, 'BILLIARDS', '#0d2a1c', '#7dffb0', 'SDH', ko='당구클럽', floor='3F', icon='ball', ofg='#ffffff')
V('KARAOKE', 4.6, vrot, 'KARAOKE', '#180c1e', '#ff5ab0', 'SDH', ko='노래방', mode='neon', icon='note', ofg='#4fd8ff')
V('분식', 3.0, vflex, '분식', '#ffffff', '#d0121b', 'JUA', food_='tteok', bot='떡볶이·김밥', edge='#d0121b')
V('족발보쌈', 4.2, vflex, '족발보쌈', '#1c1513', '#ffffff', 'HN', icon='pig', ic='#ff8a6a', bot='02-000-0184', sfg='#ffe14a', lit=.62, bands=[(.90, .93, '#c8141b')])
V('BAR 지하', 4.4, neonsign, [('|BAR', 'SDH', '#ff3f6a', .5, .36, .50, .46, True), ('지하 1층', 'HNA', '#7fe8ff', .5, .70, .66, .06, False), ('down', 'icon', '#7fe8ff', .5, .86, .4, .10, False)], bg='#121216')
V('낙원악기', 4.0, vflex, '낙원악기', '#16417a', '#ffffff', 'HL', icon='guitar', ic='#ffd83c', floor='2F', bbg='#ffd83c', bfg='#16417a')
V('인쇄 명함', 4.2, vold, '인쇄명함', '#d8d3bf', '#23303c', 'HL', top='당일', tfg='#b3261e', bot='02-000-0129', fade=.5, rust=.9)
V('복사 제본', 4.0, vflex, '복사제본', '#ffffff', '#101010', 'HL', top='COPY', tbg='#e0402c', tfg='#ffffff', bot='컬러 100원', sfg='#e0402c')
V('볼링', 3.0, vchannel, '볼링', '#10121c', '#37e0ff', 'DH', icon='balls', iface='#ff4fa0', floor='B2', line='#ff4fa0', sface='#ffffff')
V('사진관', 3.6, vflex, '사진관', '#f0ece4', '#1c1c1c', 'NM', icon='camera', ic='#ffffff', ibg='#1c1c1c', bot='증명·여권', lit=.8)
V('떡집', 3.0, vflex, '떡집', '#f7ead6', '#7a2f22', 'GS', icon='flower', ic='#d86a7e', bot='맞춤떡', sfg='#3a7a34')
V('층별 안내 B', 3.4, vmulti, [('6F', '스터디룸', '#17191c', '#9fe8b8', 'SDH'), ('5F', '만화카페', '#17191c', '#ffe14a', 'SDH'), ('4F', '보드게임', '#17191c', '#ff9ac0', 'SDH'), ('3F', '방탈출', '#17191c', '#ff6a5a', 'SDH'), ('2F', '호프', '#17191c', '#ffc46a', 'SDH'), ('B1', '코인노래', '#17191c', '#8fd8ff', 'SDH')], bg='#101112', dark=True, hh=460, mh=4.4)
V('발마사지', 4.2, vflex, '발마사지', '#0f7f7a', '#ffffff', 'HL', icon='leaf', ic='#c8f0a0', floor='4F', bbg='#ffffff', bfg='#0f7f7a')
V('요가 필라테스', 4.6, vflex, '요가필라테스', ('#e9f0ea', '#b8d4c4'), '#2f5a4a', 'SDE', icon='flower', ic='#2f5a4a', floor='5F', bbg='#2f5a4a', bfg='#ffffff')
V('기원', 3.0, vold, '기원', '#e2c88a', '#1a1614', 'GS', top='바둑', bot='3층', fade=.55, rust=.5)
V('환전', 3.0, vflex, '환전', '#0d4a9a', '#ffe14a', 'HL', top='EXCHANGE', tbg='#ffffff', tfg='#0d4a9a', bot='USD JPY CNY', sfg='#ffffff')
V('하루편의점', 4.4, vflex, '하루편의점', '#f7f7f3', '#1a7f86', 'SDH', floor='24H', bbg='#f0803c', bfg='#ffffff', bands=[(0, .05, '#f0803c')], lit=.85, wx=dict(amt=.25))
V('커피 볕', 3.8, vchannel, '커피볕', '#e2dccf', '#fff4de', 'SDS', tex='stone', icon='coffee', iface='#fff4de', side=(44, 40, 36), cap='#3a332c', hc='#ffdfae', halo=.8)
V('동물병원', 4.0, vflex, '동물병원', '#ffffff', '#2f8f4a', 'JUA', icon='paw', ic='#ffffff', ibg='#ff9a3c', bot='24시 응급', sfg='#e0402c')
V('구름세탁', 4.0, vflex, '구름세탁', '#1573c4', '#ffffff', 'JUA', icon='iron', ic='#1573c4', ibg='#ffffff', bot='운동화 세탁')
V('순대국', 3.4, vflex, '순대국', '#3e2618', '#f6e4b8', 'GS', food_='sundae', bot='청진동 골목', sfg='#ffcf6a', lit=.6)
V('게스트하우스', 5.0, vrot, 'GUEST HOUSE', '#f2f0ea', '#2a4a7a', 'SDH', ko='외국인 관광 숙박', mode='flex', icon='house', ofg='#e0702c')
V('타이어 카센터', 4.4, vflex, '카센터', '#1c1c1e', '#ffd400', 'HL', top='타이어', tbg='#d0121b', tfg='#ffffff', bot='엔진오일', sfg='#ffffff', lit=.6)

Q('커피잔', '#f4ead8', '#4a2c1a', icon='coffee', ring='#4a2c1a')
Q('약', '#ffffff', '#0a8a44', text='약', ring='#0a8a44')
Q('생맥주', '#16110e', '#ffc04a', icon='beer', text='생맥주', font='HN', round_=False, mode='led', ring='#ff8a2e')
Q('치킨', '#ffd400', '#c8141b', icon='chicken', text='치킨', font='JUA')
Q('미용실', '#ffffff', '#b8326a', icon='scissors', text='미용실', font='SDH', ring='#b8326a')
Q('안경', '#123c86', '#ffffff', icon='glasses', text='안경', font='HL', round_=False)
Q('노래방', '#170c20', '#ff5ab0', icon='mic', text='노래방', font='HNP', mode='neon', ring='#4fd8ff', ifg='#ffe14a')
Q('당구 8번 공', '#0b6b3a', '#ffffff', icon='ball', ring='#ffd83c')
Q('치과', '#f6fafc', '#1764a8', icon='tooth', text='치과', font='SDH', round_=False)
Q('횟집', '#0b3a78', '#ffffff', icon='fish', text='횟집', font='HL', ring='#7fd0ff')
Q('돼지구이', '#c5161d', '#ffffff', icon='pig', text='돼지구이', font='HN')
Q('24시', '#ffe600', '#d0121b', text='24', sub='시간 영업', font='SDH', round_=False)
Q('열쇠', '#f2c400', '#1a1a1a', icon='key', text='열쇠', font='HL', round_=False, wx=dict(amt=.9, fade=.4, rust=.5), lit=.4)
Q('사진', '#1c1c1e', '#f6f0e4', icon='camera', mode='led', ring='#f6f0e4')
Q('책방', '#22304a', '#f0e2c0', icon='book', text='책방', font='NM', ring='#f0e2c0')
Q('국수', '#fbf3dc', '#a3201a', icon='noodle', text='국수', font='BR', ring='#a3201a')
Q('금은방', '#5a0c18', '#f4cf6a', icon='ring', text='금·은', font='GS', round_=False)
Q('타로', '#3a1c6a', '#ffe9a0', icon='moon', ring='#ffe9a0')
Q('꽃집', '#fbe6ea', '#c43a68', icon='flower', text='꽃집', font='YS')
Q('환전', '#ffe14a', '#0d4a9a', vt=('환', '전'), font='HL', round_=False)
Q('막걸리', '#e9dcb8', '#3a2416', vt=('막걸', '리집'), font='GS', ring='#7a4a24', wx=dict(amt=.8, yel=.4))

def Mn(name, w, h, m, glow, fn, *a, **k): sh_('menu', name, w, h, m, glow, fn, *a, **k)
Mn('칠판 메뉴 커피', 196, 304, (.6, .93), .1, chalk, '오늘의 커피', [('아메리카노', '4,000'), ('라테', '4,800'), ('아인슈페너', '5,500'), ('자몽차', '5,300')], '테이크아웃 1,000원 할인', icon='coffee')
Mn('칠판 메뉴 안주', 196, 304, (.6, .93), .1, chalk, '오늘 안주', [('골뱅이무침', '18,000'), ('두부김치', '16,000'), ('해물파전', '19,000'), ('어묵탕', '17,000'), ('노가리', '9,000')], '비 오는 날엔 파전', col='#1c1f24', fr='#2c2420')
Mn('칠판 점심', 196, 304, (.6, .93), .1, chalk, '점심특선', [('제육볶음', '9,000'), ('김치찌개', '8,500'), ('고등어구이', '10,000')], '11시 - 2시', icon='bowl', col='#2c2620', tcol='#ffcf8a')
Mn('차림표 순대국', 200, 300, (.7, 1.05), .6, price, '차 림 표', [('순대국', '9,000'), ('머리국밥', '10,000'), ('모둠순대', '22,000'), ('술국', '18,000'), ('소주·맥주', '5,000')], foot='포장됩니다')
Mn('차림표 분식', 200, 300, (.7, 1.05), .6, price, '분식 메뉴', [('떡볶이', '4,500'), ('김밥', '3,500'), ('라면', '4,500'), ('튀김', '4,000'), ('어묵', '3,000')], tbg='#d85a00', bg='#fff8ea', food_=['tteok', 'gimbap'], font='JUA', alt='#ffeccc')
Mn('차림표 고기', 200, 300, (.7, 1.05), .6, price, '고기 한 판', [('생삼겹살', '17,000'), ('목살', '17,000'), ('갈매기살', '18,000'), ('된장찌개', '3,000')], tbg='#1c1513', bg='#f3e4c8', tfg='#ffcf6a', food_=['meat'], font='HN')
Mn('차림표 국수', 200, 300, (.7, 1.05), .55, price, '국수 한 그릇', [('멸치국수', '7,000'), ('비빔국수', '8,000'), ('콩국수', '10,000'), ('주먹밥', '3,000')], tbg='#17457c', bg='#fbf6e6', food_=['kal', 'naeng'], font='HN')
Mn('배너 냉면', 168, 380, (.6, 1.36), .05, xban, ('#eaf5fa', '#a9d6ea'), '여름보다 먼저 온', '물냉면/개시', '#164a94', ['살얼음 동동', '물 11,000 · 비빔 12,000'], food_='naeng', ol='#ffffff')
Mn('배너 치킨', 168, 380, (.6, 1.36), .05, xban, ('#ffd400', '#ff9a1c'), '바삭하게 두 번 튀긴', '통닭/한 마리', '#a30d14', ['16,000원', '포장하면 2,000원 할인'], food_='chicken', fbg='#a30d14', ffg='#ffffff', font='JUA')
Mn('배너 커피', 168, 380, (.6, 1.36), .05, xban, ('#6a3f24', '#2c1810'), '걷다가 한 잔', '라테/4,800', '#fff0d8', ['2층으로 올라오세요', '밤 11시까지'], food_='latte', fbg='#f4ead8', ffg='#3a2214', font='SDE')
Mn('배너 헬스장', 168, 380, (.6, 1.36), .05, xban, ('#1c1f26', '#3a4050'), '3개월 등록하면', '한 달/더!', '#c8ff3a', ['지하 1층 헬스장', '02-000-0177'], icon='bolt', fbg='#c8ff3a', ffg='#15181c')
Mn('시트지 당구장', 200, 264, (1.0, 1.32), .3, sheet, [('당구', 'HL', '#f4f4ee', .60, .74, .26, False), ('3F', 'SDH', '#ffd83c', .85, .3, .13, False)], icon='balls', ifg='#f4f4ee')
Mn('시트지 임대', 200, 264, (1.0, 1.32), .05, sheet, [('임대', 'HL', '#e8352c', .32, .76, .34, False), ('02-000-0118', 'SDH', '#f4f4ee', .62, .80, .11, False), ('실평 24평 · 권리금 없음', 'SDE', '#f4f4ee', .78, .78, .07, False)], glass=.02)
Mn('시트지 학원', 200, 264, (1.0, 1.32), .4, sheet, [('수학', 'HL', '#ffffff', .25, .70, .26, False), ('영어', 'HL', '#ffe14a', .54, .70, .26, False), ('개별 지도', 'SDH', '#ffffff', .82, .74, .12, False)], glass=.4)
Mn('시트지 영업중', 200, 264, (1.0, 1.32), .4, sheet, [('영업중', 'JUA', '#ffffff', .40, .80, .24, False), ('OPEN 11:00 - 23:00', 'SDH', '#ffcf6a', .66, .78, .08, False), ('매월 첫째 월요일은 쉽니다', 'SDE', '#e4e4de', .80, .78, .065, False)], glass=.45)
Mn('시트지 뜨개', 200, 264, (1.0, 1.32), .4, sheet, [('뜨개방', 'YS', '#fbe6ea', .56, .74, .22, False), ('실 · 바늘 · 수업', 'SDE', '#fbe6ea', .80, .68, .075, False)], icon='heart', glass=.5, ifg='#fbe6ea')

# ---------------------------------------------------------------- 옥상 광고판 (2:1)
def soft(c, x, y, rx, ry, col, al, blur): m = Image.new('L', (c.w//4, c.h//4)); ImageDraw.Draw(m).ellipse(((x-rx)/4, (y-ry)/4, (x+rx)/4, (y+ry)/4), fill=int(255*al)); c.im.paste(hx(col), (0, 0, c.w, c.h), m.filter(BL(blur/4)).resize((c.w, c.h), Image.BICUBIC))
def bbend(c, lit=.75, n=3): c.lamps(lit, n) if n else None; c.d.line([(c.w/3, 0), (c.w/3, c.h)], fill=(60, 60, 60), width=1); c.d.line([(c.w*2/3, 0), (c.w*2/3, c.h)], fill=(60, 60, 60), width=1); c.frame(max(4, c.k*1.4), (96, 98, 102)); c.wx = dict(amt=.35, streak=.7)
def bb_river(c):
    W, H = c.w, c.h; c.fill(multi(W, H, [(0, '#131a45'), (.42, '#4a3a7e'), (.66, '#d9708a'), (.72, '#f6b38a')])); city(c, .70, .24, '#1c1f42', '#ffd890', 70, g=0); up = c.im.crop((0, int(H*.40), W, int(H*.70))).transpose(Image.FLIP_TOP_BOTTOM).filter(BL(3)).resize((W, H-int(H*.70))); c.im.paste(Image.blend(up, Image.new('RGB', up.size, (28, 30, 74)), .42), (0, int(H*.70)))
    for _ in range(160): x = c.r.random()*W; y = H*(.71+.28*c.r.random()); c.d.line([(x, y), (x+c.r.uniform(8, 50), y)], fill=mix((246, 190, 150), (40, 40, 90), c.r.random()), width=2)
    for x in range(9): X = W*(.02+x*.12); c.d.rectangle((X, H*.665, X+W*.012, H*.735), fill=(40, 38, 70))
    c.rect((0, H*.655, W, H*.672), '#38345f'); c.mid(ft('봄밤, 한강', 'YS', W*.52, H*.28, bold=.01), W*.33, H*.25, '#ffffff'); c.mid(ft('강바람 음악회  4. 18 - 4. 26', 'SDH', W*.44, H*.065), W*.33, H*.425, '#ffe3c0'); petals(c, 50, .9, 2.2, y1=.8); bbend(c)
def bb_soju(c):
    W, H = c.w, c.h; c.fill(multi(W, H, [(0, '#0d5f5a'), (.6, '#3fae98'), (1, '#c9efe0')])); soft(c, W*.76, H*.5, H*.5, H*.6, '#f2fff4', .8, 90)
    x = W*.77; b = H*.105; p = [(x-b*.42, H*.10), (x+b*.42, H*.10), (x+b*.44, H*.30), (x+b, H*.44), (x+b, H*.94), (x-b, H*.94), (x-b, H*.44), (x-b*.44, H*.30)]; m = Image.new('L', (W, H)); ImageDraw.Draw(m).polygon(p, fill=255); m = lut(m.filter(BL(5)), lambda v: (v-.3)*2.5); g = grad(int(2*b), H, '#0b5a34', '#3fc47a', True); gg = Image.new('RGB', (W, H)); gg.paste(g, (int(x-b), 0)); c.im.paste(gg, (0, 0), m); c.rect((x-b*.34, H*.33, x-b*.16, H*.90), (190, 250, 214), None, 6); c.rect((x-b*.5, H*.07, x+b*.5, H*.15), '#d8dcd8', None, 6); c.rect((x-b*.93, H*.53, x+b*.93, H*.80), '#f7f8f0', None, 4); c.mid(ft('달맞이', 'BR', b*1.5, H*.12), x, H*.64, '#0b5a44'); c.mid(ft('소주', 'SDH', b*.6, H*.05), x, H*.75, '#0b5a44')
    r = c.r
    for _ in range(90): u = r.uniform(x-b, x+b); v = r.uniform(H*.32, H*.93); s = r.uniform(1, 4); c.d.ellipse((u-s, v-s, u+s, v+s*1.4), fill=(226, 255, 240))
    c.vinyl(ft('오늘은 달이 밝다', 'BR', W*.54, H*.26, bold=.01), W*.34, H*.37, '#ffffff', None); c.mid(ft('맑게 거른 한 잔, 달맞이 소주', 'SDB', W*.42, H*.07), W*.34, H*.62, '#eafff4'); c.mid(ft('지나친 음주는 건강을 해칩니다 · 19세 미만 판매 금지', 'SDM', W*.42, H*.032), W*.34, H*.90, '#0b4a44'); bbend(c)
def bb_apt(c):
    W, H = c.w, c.h; c.fill(multi(W, H, [(0, '#2d5f9e'), (.5, '#9cc4de'), (.8, '#fbe0b8')])); n = noise(W, H, W/5, c.r, 5, .35); c.im.paste((255, 255, 255), (0, 0, W, H), lut(n, lambda v: (v-.55)*1.4)); r = c.r
    for i, (x, h) in enumerate(((.52, .52), (.60, .66), (.69, .60), (.78, .74), (.87, .64), (.95, .50))):
        w = W*.062; X = W*x; Y = H*.90; c.rect((X-w/2, Y-H*h, X+w/2, Y), ('#e9e4da', '#c9c2b6')); c.rect((X+w*.22, Y-H*h, X+w/2, Y), '#8f8a84')
        for k in range(int(h*34)): y = Y-H*h+H*.03*k+8; c.d.rectangle((X-w*.40, y, X+w*.12, y+H*.014), fill=mix((90, 120, 150), (255, 220, 160), r.random()*.7))
    hills(c, ['#5f8a4a', '#3f6a38'], .87, .93, .015); c.rect((0, 0, W*.44, H), '#f7f3ea', None); c.im.paste((247, 243, 234), (0, 0, W, H), lut(Image.linear_gradient('L').transpose(Image.ROTATE_90).resize((W, H)), lambda v: (.52-v)*12 if v > .42 else 1)); c.mid(ft('강이 보이는 아침', 'NM', W*.38, H*.14), W*.22, H*.24, '#24406a'); c.mid(ft('새봄마을', 'NM', W*.32, H*.24), W*.22, H*.48, '#8a5a24'); c.mid(ft('3차 분양 · 84㎡ 512세대', 'SDB', W*.34, H*.06), W*.22, H*.69, '#3a3a3a'); c.mid(ft('02-000-0100', 'SDH', W*.28, H*.085), W*.22, H*.83, '#24406a'); bbend(c)
def bb_cream(c):
    W, H = c.w, c.h; c.fill(multi(W, H, [(0, '#f7d3cf'), (.7, '#f3b6b0'), (1, '#e59a94')])); soft(c, W*.28, H*.45, H*.6, H*.5, '#fff4ee', .8, 100); x = W*.27; y = H*.60; a = H*.36
    soft(c, x+20, y+H*.26, a*1.1, H*.05, '#a85a58', .6, 26); c.rect((x-a, y-H*.05, x+a, y+H*.25), grad(int(2*a), int(H*.30), '#ffffff', '#d8b4ac', True), None, int(H*.05)); c.d.ellipse((x-a, y-H*.13, x+a, y+H*.06), fill=(250, 240, 234)); c.d.ellipse((x-a*.88, y-H*.115, x+a*.88, y+H*.035), fill=(255, 252, 246))
    for k in range(5): c.d.arc((x-a*(.7-.13*k), y-H*(.10-.012*k), x+a*(.7-.13*k), y+H*(.02-.006*k)), 20+k*50, 300+k*50, fill=(238, 214, 204), width=6)
    c.mid(ft('이슬', 'NM', a*.7, H*.10), x, y+H*.14, '#8a3f3c'); r = c.r
    for _ in range(40): u = r.uniform(0, W*.55); v = r.uniform(H*.05, H*.95); s = r.uniform(4, 15); c.d.ellipse((u-s, v-s, u+s, v+s), fill=(252, 226, 220)); c.d.ellipse((u-s*.5, v-s*.6, u, v-s*.1), fill=(255, 255, 255))
    c.mid(ft('피부에 앉은 아침', 'NMB', W*.40, H*.17), W*.74, H*.34, '#6a2a2c'); c.mid(ft('이슬 수분크림', 'SDB', W*.24, H*.08), W*.74, H*.55, '#8a3f3c'); c.mid(ft('72시간 촉촉하게', 'SDM', W*.20, H*.05), W*.74, H*.68, '#8a3f3c'); bbend(c)
def bb_musical(c):
    W, H = c.w, c.h; c.fill(multi(W, H, [(0, '#1a0608'), (.6, '#5a0d14'), (1, '#1a0608')])); m = Image.new('L', (W, H)); ImageDraw.Draw(m).polygon([(W*.24, 0), (W*.28, 0), (W*.42, H*.9), (W*.12, H*.9)], fill=150); c.im.paste((255, 214, 150), (0, 0, W, H), m.filter(BL(16))); soft(c, W*.27, H*.88, W*.15, H*.06, '#ffe6b0', .9, 16)
    x = W*.27; c.d.ellipse((x-H*.045, H*.36, x+H*.045, H*.46), fill=(14, 8, 10)); c.d.polygon([(x-H*.05, H*.46), (x+H*.05, H*.46), (x+H*.13, H*.88), (x-H*.13, H*.88)], fill=(14, 8, 10)); c.d.line([(x+H*.04, H*.50), (x+H*.17, H*.62)], fill=(14, 8, 10), width=int(H*.03)); c.rect((x+H*.13, H*.62, x+H*.28, H*.84), (30, 18, 14), None, 6)
    c.mid(ft('뮤지컬', 'SDB', W*.12, H*.08), W*.70, H*.20, '#f4cf8a'); c.vinyl(ft('막차', 'PC', W*.42, H*.38, bold=.012), W*.70, H*.44, '#fff2d6', None); c.mid(ft('"다음 역은, 당신이 내릴 곳"', 'NM', W*.36, H*.07), W*.70, H*.71, '#f4cf8a'); c.mid(ft('4. 3 - 6. 28  종로 달빛극장', 'SDH', W*.36, H*.065), W*.70, H*.85, '#ffffff'); bbend(c)
def bb_phone(c):
    W, H = c.w, c.h; c.fill(multi(W, H, [(0, '#04060f'), (.7, '#101c46'), (1, '#3a3f86')])); r = c.r
    for _ in range(500): x = r.random()*W; y = r.random()*H; s = r.choice([1, 1, 1, 2, 3]); c.d.ellipse((x, y, x+s, y+s), fill=mix((255, 255, 255), (120, 150, 255), r.random()))
    n = noise(W, H, W/4, r, 5); c.im.paste((120, 90, 200), (0, 0, W, H), lut(n, lambda v: (v-.55)*.9)); x0 = W*.62; sc = Image.new('RGB', (int(W*.16), int(H*.82))); c.rect((x0-10, H*.08-10, x0+W*.16+10, H*.90+10), '#c9ccd4', None, 34); c.rect((x0-4, H*.08-4, x0+W*.16+4, H*.90+4), '#0a0a0c', None, 28); sc.paste(multi(sc.width, sc.height, [(0, '#1b2a7a'), (.5, '#c04a8a'), (.75, '#ffb46a'), (1, '#2a1a3a')])); d = ImageDraw.Draw(sc); d.polygon([(0, sc.height)]+[(sc.width*i/20, sc.height*(.74+.05*math.sin(i*.7)+.03*math.sin(i*1.9))) for i in range(21)]+[(sc.width, sc.height)], fill=(24, 16, 40)); d.ellipse((sc.width*.55, sc.height*.14, sc.width*.8, sc.height*.25), fill=(255, 248, 226)); m = Image.new('L', sc.size); ImageDraw.Draw(m).rounded_rectangle((0, 0, sc.width-1, sc.height-1), 22, fill=255); c.im.paste(sc, (int(x0), int(H*.08)), m)
    x1 = W*.82; c.rect((x1, H*.14, x1+W*.13, H*.96), ('#3a3f4c', '#20232c'), None, 30); [c.rect((x1+W*.018, H*(.19+.13*i), x1+W*.018+H*.10, H*(.19+.13*i)+H*.10), '#0b0c10', None, int(H*.05)) for i in range(3)]
    c.mid(ft('밤이 더 선명하게', 'SDH', W*.46, H*.18), W*.31, H*.38, '#ffffff'); c.mid(ft('나루 9', 'SDL', W*.22, H*.16), W*.31, H*.63, '#cfd8ff'); c.mid(ft('사전 예약 3. 27부터', 'SDS', W*.22, H*.05), W*.31, H*.80, '#cfd8ff'); bbend(c, .7, 0); c.g = lut(ImageOps.grayscale(c.im), lambda v: .22+v*.9)
def bb_coffee(c):
    W, H = c.w, c.h; c.tex('wood', '#6a4028', 6); soft(c, W*.7, H*.4, W*.3, H*.4, '#f4c890', .35, 140); im, m = food('latte', int(H*1.02), c.r); sh = Image.new('L', (W, H)); sh.paste(m, (int(W*.60), int(H*.06))); c.im.paste((16, 8, 4), (0, 0, W, H), lut(sh.filter(BL(26)), lambda v: v*.7)); c.put(m, W*.58, -H*.02, im); r = c.r
    for _ in range(46): x = r.choice([r.uniform(0, W*.55), r.uniform(W*.9, W)]); y = r.choice([r.uniform(H*.86, H), r.uniform(0, H*.10)]); a = r.uniform(12, 20); c.d.ellipse((x-a, y-a*.7, x+a, y+a*.7), fill=(48, 24, 12)); c.d.line([(x-a*.8, y), (x+a*.8, y)], fill=(20, 8, 4), width=3)
    c.vinyl(ft('하루의 절반은 향기', 'SDH', W*.50, H*.17), W*.29, H*.40, '#fff1d8', None, None, sh='#2a140a', shd=.04); c.mid(ft('커피 볕  종로 · 정동 · 연남', 'SDS', W*.36, H*.065), W*.29, H*.62, '#ffd9a0'); bbend(c)
def bb_safe(c):
    W, H = c.w, c.h; c.fill('#ffcf12'); 
    for i in range(9): c.d.polygon([(W*(.60+i*.055), H), (W*(.625+i*.055), H), (W*(.70+i*.030), H*.50), (W*(.686+i*.030), H*.50)], fill=(250, 250, 244))
    c.im.paste((60, 62, 68), (int(W*.58), int(H*.44), W, int(H*.50)), None); c.mid(IC('walk', int(H*.70)), W*.80, H*.42, '#16233f'); c.mid(IC('walk', int(H*.44)), W*.89, H*.54, '#16233f'); c.mid(ft('천천히', 'SDH', W*.46, H*.36, .8, 1.2), W*.29, H*.33, '#16233f'); c.mid(ft('사람이 먼저 건넙니다', 'SDH', W*.46, H*.12), W*.29, H*.65, '#c8141b'); c.mid(ft('도심 제한속도 50 · 골목 30', 'SDB', W*.36, H*.06), W*.29, H*.84, '#16233f'); bbend(c)
for n_, f_ in (('광고판 강바람 음악회', bb_river), ('광고판 달맞이 소주', bb_soju), ('광고판 새봄마을', bb_apt), ('광고판 이슬 크림', bb_cream), ('광고판 뮤지컬 막차', bb_musical), ('광고판 나루 9', bb_phone), ('광고판 커피 볕', bb_coffee), ('광고판 천천히', bb_safe)): sh_('bb', n_, 560, 280, (12, 6), .75, f_)

def Bn(name, bg, parts, w=528, h=96, **k): sh_('banner', name, w, h, (4.4, .8), 0, cloth, bg, parts, **k)
Bn('현수막 임대', '#ffffff', [('임 대', 'HL', '#d0121b', .19, .50, .30, .70, None), ('02-000-0118', 'SDH', '#14387f', .68, .34, .52, .40, None), ('즉시 입주 · 주차 1대', 'SDH', '#222222', .68, .78, .44, .22, None)])
Bn('현수막 회식 환영', '#c5161d', [('단체 회식 환영', 'JUA', '#ffffff', .36, .48, .62, .62, '#5c060a'), ('80석 완비', 'SDH', '#ffe14a', .84, .34, .24, .30, None), ('02-000-0184', 'SDH', '#ffffff', .84, .72, .26, .24, None)])
Bn('현수막 겨울옷 정리', '#ffe100', [('겨울옷 다 팝니다', 'HL', '#111111', .36, .50, .62, .62, None), ('1만 원부터', 'SDH', '#d0121b', .84, .50, .24, .40, None)])
Bn('현수막 점심 뷔페', '#1a7a3c', [('점심 한식뷔페', 'HL', '#ffffff', .33, .48, .58, .58, None), ('8,000원', 'SDH', '#ffe14a', .82, .38, .26, .44, None), ('11:30 - 14:00', 'SDH', '#ffffff', .82, .80, .22, .18, None)])
Bn('현수막 악기 연습실', '#20242c', [('악기 연습실', 'DH', '#ffffff', .30, .48, .48, .62, None), ('시간당 5,000원', 'SDH', '#ffd24a', .76, .34, .36, .30, None), ('지하 1층 · 24시간', 'SDE', '#ffffff', .76, .74, .30, .20, None)])
Bn('현수막 영어 무료 강좌', ('#dff0ff', '#a9d0f4'), [('무료 영어 강좌', 'HL', '#14387f', .33, .48, .56, .60, None), ('첫 달은 그냥 오세요', 'SDH', '#d0121b', .80, .34, .32, .26, None), ('4층 학원 상담실', 'SDE', '#14387f', .80, .74, .28, .20, None)])
Bn('현수막 새 메뉴', '#ff8a1c', [('새 메뉴 냉이된장국', 'JUA', '#ffffff', .40, .48, .70, .60, '#8a3a04'), ('봄에만', 'YS', '#fff3c0', .89, .48, .16, .50, None)])
Bn('현수막 방음 공사', '#e9e4d6', [('공사 중 불편을 드려 죄송합니다', 'HL', '#1c1c1c', .50, .40, .92, .48, None), ('외벽 보수 3. 16 - 5. 8', 'SDH', '#b3261e', .50, .82, .40, .22, None)], bands=[(0, .07, '#f2b400'), (.94, 1, '#f2b400')])

def poster(c, st, main, mf, fg, top=None, bot=(), art=None, sub=None, y=.30, bh=.17, bw=.84, tfg=None, ol=None):
    W, H = c.w, c.h; c.fill(multi(W, H, st)) if isinstance(st, list) else c.fill(st); r = c.r
    if art == 'moon': soft(c, W*.66, H*.56, W*.24, W*.24, '#fff3cf', 1, 3); hills(c, ['#3a3a66', '#23264a', '#14162e'], .70, .86, .03)
    elif art == 'stage': [soft(c, W*x, H*.62, W*.10, H*.24, col, .55, 60) for x, col in ((.25, '#ff4fa0'), (.5, '#ffd24a'), (.75, '#4fd8ff'))]; [c.d.ellipse((W*(i+.5)/9-W*.055, H*(.80+.02*r.random()), W*(i+.5)/9+W*.055, H*.92), fill=(10, 8, 14)) for i in range(9)]; [c.d.line([(W*(i+.5)/9, H*.82), (W*(i+.5)/9+r.uniform(-20, 20), H*.70)], fill=(10, 8, 14), width=int(W*.025)) for i in range(0, 9, 2)]
    elif art == 'photo': 
        q = (int(W*.10), int(H*.36), int(W*.90), int(H*.74)); sub_ = C(1, 1, 5); sub_.w = q[2]-q[0]; sub_.h = q[3]-q[1]; sub_.k = min(sub_.w, sub_.h)/100; sub_.im = multi(sub_.w, sub_.h, [(0, '#cfcac0'), (1, '#8f8a80')]); sub_.g = Image.new('L', (sub_.w, sub_.h)); sub_.r = r; city(sub_, .82, .6, '#4a4640', '#d8d2c4', 26); sub_.rect((0, sub_.h*.82, sub_.w, sub_.h), '#6a655c'); pic = ImageOps.grayscale(sub_.im).convert('RGB'); gg = noise(sub_.w, sub_.h, 3, r, 2); pic = ImageChops.multiply(pic, Image.merge('RGB', (lut(gg, lambda v: .75+.25*v),)*3)); c.im.paste(pic, q[:2])
    elif art == 'dog': c.rect((W*.12, H*.28, W*.88, H*.66), ('#c9b48a', '#8f7a52')); c.mid(IC('dog', int(W*.56)), W*.5, H*.48, '#5a3a20')
    elif art == 'lantern':
        for i in range(12): x = W*r.uniform(.08, .92); y0 = H*r.uniform(.42, .80); s = W*r.uniform(.05, .10); soft(c, x, y0, s*1.6, s*1.8, '#ff9a4a', .35, 16); c.d.ellipse((x-s, y0-s*1.1, x+s, y0+s*1.1), fill=r.choice([(255, 120, 60), (255, 190, 80), (240, 80, 70)])); c.d.rectangle((x-s*.4, y0-s*1.25, x+s*.4, y0-s), fill=(40, 20, 16))
    elif art == 'film': [c.d.ellipse((W*.5-W*q, H*.64-W*q, W*.5+W*q, H*.64+W*q), outline=hx(fg), width=int(W*.012)) for q in (.10, .165, .23, .295)]; c.d.polygon([(W*.45, H*.60), (W*.45, H*.68), (W*.57, H*.64)], fill=hx(fg))
    elif art == 'guitar': c.mid(IC('guitar', int(W*.80)), W*.52, H*.60, fg)
    elif art == 'flower': branch(c, [(-.05, .52), (.3, .60), (.62, .56), (1.05, .66)], 90, 9); petals(c, 40, 3, 6, y0=.4, y1=.9)
    elif art == 'bars': [c.d.rectangle((W*(.08+.105*i), H*(.78-.34*abs(math.sin(i*1.3+.6))), W*(.15+.105*i), H*.78), fill=mix(fg, (255, 90, 60), i/8)) for i in range(8)]
    ls = main.split('/'); n = len(ls)
    if n > 1: y = max(y, .262); bh = min(bh, .145)
    if top: c.mid(ft(top, 'SDB', W*.76, H*.036), W/2, H*(.075 if n > 1 else .09), tfg or fg)
    for i, s in enumerate(ls): c.vinyl(ft(s, mf, W*bw, H*bh/n**.35, .75, 1.25), W/2, H*(y+(i-(n-1)/2)*bh*1.08), fg, None, ol)
    if sub: c.mid(ft(sub, 'SDS', W*.72, H*.032), W/2, H*(y+bh*(.55*n+.32)), tfg or fg)
    for i, s in enumerate(bot): c.mid(ft(s, 'SDH' if i == 0 else 'SDB', W*.80, H*(.044 if i == 0 else .032)), W/2, H*(.965-.052*(len(bot)-1-i)), tfg or fg)
    fold = Image.new('L', (W, H), 255); d = ImageDraw.Draw(fold); d.line([(0, H*.5), (W, H*.5)], fill=196, width=4); d.line([(W*.5, 0), (W*.5, H)], fill=206, width=4); c.mul(fold.filter(BL(2))); c.mul(lut(noise(W, H, W/3, r, 4), lambda v: .82+.18*v)); c.wx = dict(amt=.6, fade=.12)
def Po(name, *a, **k): sh_('poster', name, 168, 238, (.6, .85), 0, poster, *a, **k)
Po('포스터 봄밤 콘서트', [(0, '#2a1a4a'), (.6, '#7a2f6a'), (1, '#1a1024')], '봄밤/콘서트', 'DH', '#ffe9a0', top='다섯 밴드가 이어서', bot=['4. 18 (토) 19:00', '종로 지하공연장'], art='stage', y=.24)
Po('포스터 연극 옥탑방의 달', [(0, '#1b2350'), (.7, '#5a5a92'), (1, '#1a1c38')], '옥탑방의/달', 'PC', '#fff3d6', top='연극', bot=['3. 20 - 5. 3', '달빛극장 소극장'], art='moon', y=.24)
Po('포스터 사진전', '#e9e4d8', '종로, 천구백칠십', 'NM', '#23201c', top='골목 사진전', bot=['4. 1 - 4. 30  무료', '서린 작은 전시실'], art='photo', y=.22, bh=.09)
Po('포스터 강아지', '#fff27a', '강아지를 찾습니다', 'HL', '#c8141b', top=None, bot=['02-000-0137', '갈색 털 · 이름은 보리', '4월 5일 낙원상가 앞'], art='dog', y=.15, bh=.10, tfg='#1c1c1c')
Po('포스터 야시장', [(0, '#13183a'), (1, '#4a1f3a')], '종로/야시장', 'JUA', '#ffd24a', top='금요일 밤마다', bot=['18:00 - 23:00', '먹거리 60곳'], art='lantern', y=.24)
Po('포스터 단편영화제', '#d8412f', '단편/영화제', 'SDH', '#fbf0dc', top='봄 · 상영작 24편', bot=['4. 9 - 4. 13', '낙원 작은 영화관'], art='film', y=.22, bh=.13)
Po('포스터 통기타 교실', '#f0c33c', '통기타 교실', 'HN', '#3a2010', top='손가락이 굵어도 됩니다', bot=['매주 화·목 저녁', '낙원상가 4층'], art='guitar', y=.21, bh=.13)
Po('포스터 벚꽃 산책', [(0, '#e6f1f4'), (1, '#f8dfe4')], '벚꽃 산책', 'BR', '#7a2f48', top='남산에서 석촌호수까지', bot=['4월 첫째 주말', '걷기 모임 열두 명'], art='flower', y=.26, bh=.15)
Po('포스터 해거름 라이브', '#141416', '해거름/라이브', 'DH', '#ff8a4a', top='LP바 한밤', bot=['매달 마지막 금요일', '입장료 20,000원'], art='bars', y=.24, bh=.15)
Po('벽보 과외', '#f4f2ea', '수학 과외', 'HL', '#14387f', top='중등 · 고등', bot=['02-000-0149', '첫 수업 무료', '성적표 가져오세요'], y=.34, bh=.18, tfg='#1c1c1c', sub='15년 가르쳤습니다')

ALL = FIX+SHOP
# ================================================================ 모으기
def render(j):
    i, name, kind, w, h, m, glow, fn, a, k = j; c = C(w, h, i); c.old = kind in ('h', 'v')
    try:
        if i == 0: c.fill('#c9c8c4'); c.wx = dict(amt=.2)
        else: fn(c, *a, **k)
        im, g = c.done()
    except Exception as e:
        import traceback; print('!!', i, name, repr(e)); traceback.print_exc(); im = Image.new('RGB', (w, h), (255, 0, 255)); g = Image.new('L', (w, h))
    return i, im.tobytes(), g.tobytes(), im.size
def job(q): return render(ALL[q[0]][:3]+q[1]+ALL[q[0]][5:])
def pack(sizes, S, pad, order=None):
    """아래에서부터 빈 높이가 낮은 곳에 채우기 (skyline)"""
    sky = [(0, 0, S)]; pos = {}
    for i, (w, h) in sorted(sizes.items(), key=order or (lambda t: (-t[1][1], -t[1][0]))):
        w += pad*2; h += pad*2; best = None
        for k, (x, y, _) in enumerate(sky):
            if x+w > S: break
            yy = 0; j = k; r = w
            while r > 0: yy = max(yy, sky[j][1]); r -= sky[j][2]-(max(0, x-sky[j][0]) if j == k else 0); j += 1
            waste = yy+h
            if yy+h <= S and (best is None or (waste, x) < best[:2]): best = (waste, x, yy)
        if best is None: return None
        _, x, y = best; pos[i] = (x+pad, y+pad); n = []
        for a, b, l in sky:
            if a+l <= x or a >= x+w: n.append((a, b, l)); continue
            if a < x: n.append((a, b, x-a))
            if a+l > x+w: n.append((x+w, b, a+l-x-w))
        n.append((x, y+h, w)); n.sort(); sky = []
        for q in n:
            if sky and sky[-1][1] == q[1] and sky[-1][0]+sky[-1][2] == q[0]: sky[-1] = (sky[-1][0], q[1], sky[-1][2]+q[2])
            else: sky.append(q)
    return pos
def main():
    t0 = time.time(); assert [q[0] for q in ALL] == list(range(len(ALL))) and len(ALL) <= 256, len(ALL); S = 4096; PAD = 4
    pick = [int(x) for x in sys.argv[1:] if x.isdigit()]
    if pick:
        ims = []
        with Pool(5) as p:
            for i, b, g, sz in p.map(job, [(i, ALL[i][3:5]) for i in pick]): ims.append((i, Image.frombytes('RGB', sz, b), Image.frombytes('L', sz, g)))
        W = 1400; x = y = rh = 0; sheet_ = Image.new('RGB', (W, 6000), (70, 72, 76))
        for i, im, g in ims:
            q = [im, ImageChops.multiply(im, Image.merge('RGB', (g, g, g)))] if '-m' in sys.argv else [im]
            for z in q:
                if x+z.width > W: x = 0; y += rh+6; rh = 0
                sheet_.paste(z, (x, y)); x += z.width+6; rh = max(rh, z.height)
        sheet_.crop((0, 0, W, min(6000, y+rh))).save(os.path.join(TMP, 'pick.png')); print('pick', len(ims), f'{time.time()-t0:.1f}s'); return
    sc = 1.0
    while True:
        sizes = {q[0]: (q[3], q[4]) if q[0] < 64 else (max(8, round(q[3]*sc)), max(8, round(q[4]*sc))) for q in ALL}; pos = None; R_ = random.Random(5)
        for tr in range(40):
            j = {i: R_.random()*(.0 if tr == 0 else .06+.02*(tr % 8)) for i in sizes}; pw = [1, .8, .9][tr % 3]; pos = pack(sizes, S, PAD, lambda t: -(t[1][1]**pw*(1+j[t[0]])*(1 if tr % 2 == 0 else (t[1][0]/300)**.12)))
            if pos: break
        if pos: break
        sc -= .01
    print(f'간판 {len(ALL)}개, 가게 간판 배율 {sc:.2f}, 채움 {sum(w*h for w, h in sizes.values())/S/S:.2f}')
    big = Image.new('RGB', (S, S), (60, 60, 60)); bm = Image.new('L', (S, S))
    with Pool(6) as p:
        for i, b, g, sz in p.imap_unordered(job, [(i, sizes[i]) for i in sizes], 4):
            im = Image.frombytes('RGB', sz, b); g = Image.frombytes('L', sz, g); x, y = pos[i]
            for A_, B in ((big, im), (bm, g)):   # 테두리를 늘려 밉맵에서 옆 그림이 번지지 않게 한다
                w, h = sz; A_.paste(B.crop((0, 0, w, 1)).resize((w, PAD)), (x, y-PAD)); A_.paste(B.crop((0, h-1, w, h)).resize((w, PAD)), (x, y+h)); A_.paste(B.crop((0, 0, 1, h)).resize((PAD, h)), (x-PAD, y)); A_.paste(B.crop((w-1, 0, w, h)).resize((PAD, h)), (x+w, y)); A_.paste(B, (x, y))
    os.makedirs(OUT, exist_ok=True); [(A_.save(os.path.join(OUT, n+'.part'), 'WEBP', quality=q, method=4), os.replace(os.path.join(OUT, n+'.part'), os.path.join(OUT, n))) for A_, n, q in ((big, 'signs.webp', 90), (bm.convert('RGB'), 'signs_m.webp', 85))]
    items = [{'id': q[0], 'name': q[1], 'kind': q[2], 'x': pos[q[0]][0], 'y': pos[q[0]][1], 'w': sizes[q[0]][0], 'h': sizes[q[0]][1], 'm': list(q[5]), 'glow': q[6]} | ({'round': 1} if q[7] is sq and q[9].get('round_', True) else {}) for q in ALL]
    with open(os.path.join(OUT, 'signs.json.part'), 'w') as f: json.dump({'size': [S, S], 'items': items}, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(os.path.join(OUT, 'signs.json.part'), os.path.join(OUT, 'signs.json'))
    n = {}; [n.__setitem__(q[2], n.get(q[2], 0)+1) for q in SHOP]; print('가게 간판', n, f'{time.time()-t0:.1f}s'); big.resize((1400, 1400), Image.LANCZOS).save(os.path.join(TMP, 'signs_all.png'))
if __name__ == '__main__': main()
