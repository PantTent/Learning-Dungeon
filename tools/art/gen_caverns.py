"""Hi-res art for Mossfang Caverns (the upgraded look).

Tiles are drawn at 24x24 "art pixels" and shown at 2x (48 px, one map tile),
so they are twice as detailed as the 8-bit tiles while heroes and monsters
stay 8-bit. Big sheets are seamless (they wrap), and each map tile shows the
part of the sheet under it, so flagstones and rock flow across tiles.

Writes src/art/bg/*.png and src/art/bg/sheets.ts.
Run: python3 tools/art/gen_caverns.py   (needs numpy + Pillow)
"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'art', 'bg')
os.makedirs(OUT, exist_ok=True)
T = 24          # art px per map tile
P = 8 * T       # sheet size (8x8 tiles), everything wraps at P


# ---------------------------------------------------------------- noise (optionally periodic)

def hash2(ix, iy, seed=0):
    h = (ix * 374761393 + iy * 668265263 + seed * 2147483647) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffffff) / float(0xffffff)


def vnoise(X, Y, scale, seed=0, period=None):
    x = X / scale; y = Y / scale
    ix = np.floor(x).astype(np.int64); iy = np.floor(y).astype(np.int64)
    fx = x - ix; fy = y - iy
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    n = None if period is None else max(1, round(period / scale))
    w = (lambda v: v % n) if n else (lambda v: v)
    a = hash2(w(ix), w(iy), seed); b = hash2(w(ix + 1), w(iy), seed)
    c = hash2(w(ix), w(iy + 1), seed); d = hash2(w(ix + 1), w(iy + 1), seed)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(X, Y, scale, octaves=4, seed=0, period=None):
    t = 0; amp = 1; tot = 0
    for o in range(octaves):
        t = t + vnoise(X, Y, scale / (2 ** o), seed + o * 17, period) * amp
        tot += amp; amp *= 0.5
    return t / tot


def voronoi(X, Y, cell, seed=0, jitter=0.9, period=None):
    cx = np.floor(X / cell).astype(np.int64); cy = np.floor(Y / cell).astype(np.int64)
    n = None if period is None else round(period / cell)
    d1 = np.full(X.shape, 1e9); d2 = np.full(X.shape, 1e9); idv = np.zeros(X.shape, np.int64)
    sxv = np.zeros(X.shape); syv = np.zeros(X.shape)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            gx = cx + ox; gy = cy + oy
            hx_, hy_ = (gx % n, gy % n) if n else (gx, gy)
            px = (gx + 0.5 + (hash2(hx_, hy_, seed) - 0.5) * jitter) * cell
            py = (gy + 0.5 + (hash2(hx_, hy_, seed + 5) - 0.5) * jitter) * cell
            d = np.hypot(X - px, Y - py)
            closer = d < d1
            d2 = np.where(closer, d1, np.minimum(d2, d))
            idv = np.where(closer, hx_ * 100003 + hy_, idv)
            sxv = np.where(closer, px, sxv); syv = np.where(closer, py, syv)
            d1 = np.where(closer, d, d1)
    return d1, d2, idv, sxv, syv


def idrand(idv, seed):
    return hash2(idv, idv * 7 + 3, seed)


def emboss(h):
    """Light from the top-left, wrapping."""
    return h - np.roll(np.roll(h, 1, 0), 1, 1)


def quant(a, step=4):
    return np.round(a / step) * step


def rgb(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB')


def save(img, name):
    img.save(os.path.join(OUT, name), optimize=True)


I, J = np.meshgrid(np.arange(P).astype(float), np.arange(P).astype(float))

# ---------------------------------------------------------------- floor: mossy flagstones

d1, d2, sid, sx, sy = voronoi(I, J, 12, seed=11, period=P)
edge = d2 - d1
hgt = np.clip(edge / 3.2, 0, 1) + fbm(I, J, 6, 2, 3, P) * 0.25
r1 = idrand(sid, 1); r2 = idrand(sid, 2)
base = np.stack([62 + r1 * 16, 62 + r1 * 14 + r2 * 4, 80 + r1 * 16 - r2 * 6], -1)
warm = idrand(sid, 7) > 0.8
base = np.where(warm[..., None], base * np.array([1.12, 1.0, 0.82]), base)
floor = base + ((fbm(I, J, 3, 2, 9, P) - 0.5) * 18)[..., None] + np.clip(emboss(hgt), -1, 1)[..., None] * 42
mortar = edge < 1.15
floor = np.where(mortar[..., None], np.array([26, 24, 34.]), floor)
spk = (hash2(I.astype(int), J.astype(int), 41) > 0.985) & ~mortar
floor = np.where(spk[..., None], floor * 0.7, floor)
ang = idrand(sid, 6) * math.pi
dx = (I - sx + P / 2) % P - P / 2; dy = (J - sy + P / 2) % P - P / 2
line = np.abs(dx * np.sin(ang) - dy * np.cos(ang) + np.sin((dx * np.cos(ang) + dy * np.sin(ang)) * 1.3) * 0.8)
crack = (idrand(sid, 5) > 0.86) & (line < 0.55) & (d1 < 6)
floor = np.where(crack[..., None], np.array([40, 36, 50.]), floor)
mn = fbm(I, J, 24, 4, 21, P)
mossy = (mn > 0.66) | (mortar & (mn > 0.6))
mg = fbm(I, J, 1.5, 2, 23, P)
mossc = np.where((mg > 0.55)[..., None], np.array([92, 140, 62.]), np.array([52, 94, 50.]))
mossc = np.where((mg < 0.3)[..., None], np.array([34, 64, 40.]), mossc)
floor = np.where(mossy[..., None], mossc, floor)
edge_m = mossy & ~np.roll(mossy, 1, 0) & ~mortar
floor = np.where(edge_m[..., None], np.array([124, 176, 84.]), floor)
save(rgb(quant(floor)), 'cave_floor.png')

# ---------------------------------------------------------------- wall tops: rough dark rock

r_d1, r_d2, rid, _, _ = voronoi(I, J, 16, seed=31, period=P)
rh = np.clip((r_d2 - r_d1) / 7, 0, 1) ** 0.6 + fbm(I, J, 3, 3, 33, P) * 0.35
rr = idrand(rid, 3)
top = np.stack([44 + rr * 10, 36 + rr * 8, 42 + rr * 8], -1) + np.clip(emboss(rh) * 1.6, -1, 1)[..., None] * 30
top = np.where(((r_d2 - r_d1) < 0.7)[..., None], top * 0.55, top)
save(rgb(quant(top * 0.85)), 'cave_top.png')

# ---------------------------------------------------------------- wall faces: stone blocks + dripping moss

FI, FJ = np.meshgrid(np.arange(P).astype(float), np.arange(T).astype(float))
row = np.floor(FJ / 8).astype(int)
off = np.where(row % 2 == 1, 7, 0)
bxk = np.floor(((FI + off) % P) / 12).astype(int)
bl = ((FI + off) % P) - bxk * 12
by = FJ - row * 8
bid = bxk * 31 + row * 7
br = hash2(bid, bid, 8)
face = np.stack([84 + br * 24, 76 + br * 18, 98 + br * 22], -1)
face = face + (fbm(FI, FJ, 3, 2, 44, P) - 0.5)[..., None] * 20
face = np.where(((by < 1.5) | (bl < 1.5))[..., None], face + 34, face)
face = np.where(((by > 6.2) | (bl > 10.5))[..., None], face * 0.62, face)
face = np.where(((by > 7.2) | (bl > 11.4))[..., None], np.array([26, 22, 34.]), face)
face = face * (1.08 - (FJ / 24) * 0.35)[..., None]
face = np.where((FJ < 2)[..., None], np.array([120, 110, 136.]), face)
drip = (fbm(FI, np.zeros_like(FJ), 3, 2, 55, P) * 9 + 1) > FJ
drip &= fbm(FI, FJ * 0, 12, 2, 57, P) > 0.48
dcol = np.where(((FJ > 4) & (hash2(FI.astype(int), 1, 3) > .5))[..., None], np.array([60, 110, 52.]), np.array([92, 150, 66.]))
face = np.where((drip & (FJ >= 2))[..., None], dcol, face)
save(rgb(quant(face)), 'cave_face.png')

# ---------------------------------------------------------------- overlays (RGBA, one tile each)

def tile_rgba():
    return np.zeros((T, T, 4))


ti, tj = np.meshgrid(np.arange(T).astype(float), np.arange(T).astype(float))
# Rim light where a rock top meets the floor: left, right, top, bottom edges.
rims = []
for d in (ti, T - 1 - ti, tj, T - 1 - tj):
    w = 3.2 + fbm(ti * 3, tj * 3, 9, 2, 61) * 2.5
    a = tile_rgba()
    m = d < w
    col = np.where((d < 1)[..., None], np.array([150, 140, 166.]), np.array([104, 96, 120.]) * (1 - d / 8)[..., None])
    a[..., :3] = col; a[..., 3] = np.where(m, 255, 0)
    rims.append(a)
# Soft shadows on the floor next to walls: under a wall face (strong), left, right, below.
aos = []
for d, strength in ((tj, 0.8), (ti, 0.55), (T - 1 - ti, 0.55), (T - 1 - tj, 0.45)):
    a = tile_rgba()
    a[..., 3] = np.clip(1 - d / 11, 0, 1) ** 1.6 * 255 * strength
    a[..., :3] = np.array([6, 4, 12.])
    aos.append(a)
sheet = np.concatenate(rims + aos, 1)
Image.fromarray(np.clip(sheet, 0, 255).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'cave_edges.png'), optimize=True)

# ---------------------------------------------------------------- props (24x24 frames)
rng = random.Random(4)
props = Image.new('RGBA', (T * 8, T), (0, 0, 0, 0))


def frame(k):
    im = Image.new('RGBA', (T, T), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def mushrooms(col, hi, seed):
    im, d = frame(0)
    r = random.Random(seed)
    for k in range(3):
        mx = 6 + k * 6 + r.randint(-1, 1); my = 20 + r.randint(-2, 1); s = r.choice([3, 3, 4, 5])
        d.rectangle([mx, my - s, mx + 1, my], fill=(214, 222, 200, 255))
        d.ellipse([mx - s, my - s - s // 2 - 2, mx + s + 1, my - s + 1], fill=col + (255,))
        d.point([(mx - 1, my - s - s // 2 - 1), (mx + 1, my - s - 1)], fill=hi + (255,))
    return im


def crystals(seed):
    im, d = frame(0)
    r = random.Random(seed)
    for k in range(4):
        cx = 12 + r.randint(-6, 6); hh = r.randint(8, 16); w = r.randint(2, 3); lean = r.randint(-3, 3)
        pts = [(cx - w, 22), (cx + lean, 22 - hh), (cx + w, 22)]
        d.polygon(pts, fill=(170, 110, 255, 255))
        d.line([(cx, 22), (cx + lean, 22 - hh)], fill=(235, 210, 255, 255))
    return im


def pebbles(seed):
    im, d = frame(0)
    r = random.Random(seed)
    for k in range(5):
        x, y, s = r.randint(3, 20), r.randint(4, 20), r.choice([1, 2, 2, 3])
        d.ellipse([x - s, y - s, x + s, y + s * 0.7], fill=(70, 66, 84, 255))
        d.point([(x - s + 1, y - s + 1)], fill=(130, 124, 146, 255))
    return im


def bone():
    im, d = frame(0)
    d.line([(7, 13), (17, 11)], fill=(222, 214, 196, 255), width=2)
    for (x, y) in ((6, 12), (6, 14), (18, 10), (18, 12)):
        d.ellipse([x - 1, y - 1, x + 1, y + 1], fill=(232, 226, 210, 255))
    return im


def bracket():
    im, d = frame(0)
    ax, ay = 12, 12
    d.rectangle([ax - 1, ay - 1, ax + 1, ay + 7], fill=(58, 46, 40, 255))
    d.rectangle([ax - 3, ay + 5, ax + 3, ay + 6], fill=(40, 36, 44, 255))
    d.polygon([(ax - 3, ay - 1), (ax + 3, ay - 1), (ax + 2, ay + 1), (ax - 2, ay + 1)], fill=(86, 70, 60, 255))
    return im


def fire_ring():
    im, d = frame(0)
    fx_, fy_ = 12, 13
    d.ellipse([fx_ - 9, fy_ - 1, fx_ + 9, fy_ + 8], fill=(30, 24, 30, 255))
    for a in range(10):
        t = a / 10 * math.tau
        x, y = fx_ + math.cos(t) * 9.5, fy_ + 4 + math.sin(t) * 5.5
        d.ellipse([x - 2.5, y - 2, x + 2.5, y + 2], fill=(40, 36, 46, 255))
        d.ellipse([x - 2, y - 2, x + 2, y + 1], fill=(84, 78, 94, 255))
        d.point([(x - 1, y - 1)], fill=(140, 132, 152, 255))
    d.line([(fx_ - 7, fy_ + 6), (fx_ + 7, fy_ + 1)], fill=(110, 66, 36, 255), width=3)
    d.line([(fx_ - 7, fy_ + 1), (fx_ + 7, fy_ + 6)], fill=(132, 80, 44, 255), width=3)
    return im


for k, im in enumerate([mushrooms((90, 240, 220), (200, 255, 250), 1), mushrooms((120, 200, 255), (220, 240, 255), 2),
                        crystals(3), crystals(9), pebbles(5), bone(), bracket(), fire_ring()]):
    props.paste(im, (k * T, 0))
props.save(os.path.join(OUT, 'cave_props.png'), optimize=True)

# ---------------------------------------------------------------- battle backdrop (480x270, shown at 2x)
AW, AH = 480, 270
BI, BJ = np.meshgrid(np.arange(AW).astype(float), np.arange(AH).astype(float))
HZ = 127
xs = np.arange(AW).astype(float)


def falloff(X, Y, x, y, r):
    d = np.hypot(X - x, Y - y) / r
    return np.clip(1 - d * d, 0, 1) ** 2


def ridge(x, base, amp, scale, seed, spikes=0, sw=(6, 16), sh=(10, 40), up=True):
    y = base + (fbm(x, np.zeros_like(x) + seed * 13, scale, 3, seed) - 0.5) * amp * 2
    r = random.Random(seed)
    for k in range(spikes):
        cx = r.uniform(-20, AW + 20); w = r.uniform(*sw); hh = r.uniform(*sh)
        t = np.clip(1 - np.abs(x - cx) / w, 0, 1)
        y = y - t ** 1.4 * hh if up else y + t ** 1.4 * hh
    return y


t = BJ / HZ
col = np.stack([12 + t * 30, 10 + t * 28, 24 + t * 50], -1) + falloff(BI, BJ, 300, 112, 190)[..., None] * np.array([30, 44, 62])


def layer(top_line, bot_line, color, tex_seed, rim, tex):
    global col
    m = (BJ >= top_line[None, :]) & (BJ <= bot_line[None, :])
    n = fbm(BI, BJ, tex, 3, tex_seed)
    c = np.array(color, float)[None, None, :] * (0.82 + n[..., None] * 0.36)
    col = np.where(m[..., None], c, col)
    e = m & ~np.roll(m, 1, 0) | m & ~np.roll(m, 1, 1)
    col = np.where(((e | np.roll(e, 1, 0)) & m)[..., None], np.array(rim, float), col)


layer(ridge(xs, HZ - 10, 10, 60, 3, 14, (5, 12), (14, 46)), np.full(AW, HZ + 2.0), (60, 58, 96), 5, (96, 100, 140), 8)
layer(np.zeros(AW), ridge(xs, 18, 10, 50, 4, 16, (4, 10), (10, 40), False), (52, 48, 86), 6, (88, 90, 130), 8)
layer(ridge(xs, HZ - 2, 8, 40, 9, 7, (10, 22), (20, 60)), np.full(AW, HZ + 4.0), (40, 34, 62), 11, (120, 110, 170), 6)
layer(np.zeros(AW), ridge(xs, 8, 6, 40, 10, 9, (6, 16), (16, 52), False), (34, 28, 52), 12, (110, 96, 160), 6)
layer(np.zeros(AW), ridge(xs, -6, 4, 30, 14, 6, (8, 20), (22, 70), False), (18, 14, 28), 15, (70, 60, 104), 5)
# Ground: flagstones in perspective, fading into haze.
g = BJ - HZ + 5
U = (BI - 240) / np.maximum(g, 1) * 40
V = 2600 / np.maximum(g, 1)
gd1, gd2, gsid, _, _ = voronoi(U, V, 11, seed=21)
gedge = gd2 - gd1
gh = np.clip(gedge / 3, 0, 1)
gemb = np.zeros_like(gh); gemb[1:, 1:] = gh[1:, 1:] - gh[:-1, :-1]
gr = idrand(gsid, 1)
gc = np.stack([60 + gr * 18, 58 + gr * 16, 76 + gr * 16], -1) + np.clip(gemb * 2.2, -1, 1)[..., None] * 34
gc = gc + (fbm(BI, BJ, 2, 2, 31) - 0.5)[..., None] * 14
gmort = gedge < 0.35 + 0.006 * (BJ - HZ)
gc = np.where(gmort[..., None], np.array([24, 22, 32.]), gc)
gmn = fbm(U, V, 60, 4, 41)
gmossy = (gmn > 0.64) | (gmort & (gmn > 0.56))
gmg = fbm(BI, BJ, 1.5, 2, 43)
gc = np.where(gmossy[..., None], np.where((gmg > 0.55)[..., None], np.array([84, 128, 62.]), np.array([48, 84, 50.])), gc)
fade = np.clip((BJ - HZ - 4) / 70, 0, 1) ** 0.8
gc = gc * (0.25 + 0.75 * fade)[..., None] + (1 - fade)[..., None] * np.array([44, 40, 66])
col = np.where((BJ > HZ)[..., None], gc, col)
# Rocky, mossy ledge along the horizon.
ld_top = ridge(xs, HZ - 6, 3, 14, 51, 18, (5, 10), (2, 7))
ld_bot = np.full(AW, HZ + 8.0) + (fbm(xs, np.zeros(AW) + 3, 9, 2, 52) - 0.5) * 6
lm = (BJ >= ld_top[None, :]) & (BJ <= ld_bot[None, :])
l1, l2, lid, _, _ = voronoi(BI, BJ * 1.6, 9, seed=53)
lh = np.clip((l2 - l1) / 4, 0, 1)
lemb = np.zeros_like(lh); lemb[1:, 1:] = lh[1:, 1:] - lh[:-1, :-1]
lc = np.stack([70 + idrand(lid, 2) * 18, 62 + idrand(lid, 2) * 14, 82 + idrand(lid, 2) * 14], -1) + np.clip(lemb * 2, -1, 1)[..., None] * 40
lc = np.where(((l2 - l1) < 0.8)[..., None], np.array([26, 22, 34.]), lc)
lc = lc * (1.05 - (BJ - ld_top[None, :]) / 22)[..., None]
topmoss = (BJ - ld_top[None, :] < 2.5 + fbm(BI, BJ, 4, 2, 54) * 3) & (fbm(BI, BJ, 14, 2, 55) > 0.42)
lc = np.where(topmoss[..., None], np.where((BJ - ld_top[None, :] < 1.2)[..., None], np.array([130, 180, 86.]), np.array([70, 120, 58.])), lc)
col = np.where(lm[..., None], lc, col)
shm = (BJ > ld_bot[None, :]) & (BJ < ld_bot[None, :] + 8)
col = np.where(shm[..., None], col * (0.5 + (BJ - ld_bot[None, :]) / 16)[..., None], col)

bprops = Image.new('RGBA', (AW, AH), (0, 0, 0, 0)); pd = ImageDraw.Draw(bprops)
emis = Image.new('RGB', (AW, AH), (0, 0, 0)); ed = ImageDraw.Draw(emis)
lights = []
brng = random.Random(7)


def bcrystals(cx, byy, n, scale, colr):
    hi = tuple(min(255, c + 90) for c in colr)
    for k in range(n):
        x = cx + brng.uniform(-6, 6) * scale; hh = brng.uniform(7, 16) * scale; w = brng.uniform(2, 3.5) * scale; lean = brng.uniform(-4, 4) * scale
        pts = [(x - w, byy), (x - w * 0.6 + lean * 0.7, byy - hh * 0.75), (x + lean, byy - hh), (x + w, byy)]
        pd.polygon(pts, fill=colr + (255,)); pd.line([(x, byy), (x + lean, byy - hh)], fill=hi + (255,))
        ed.polygon(pts, fill=tuple(int(c * 0.7) for c in colr))
    lights.append((cx, byy - 8 * scale, tuple(c / 255 for c in colr), 70 * scale, 0.6))


for (cx, byy, n, sc, c) in ((40, 104, 3, 0.7, (170, 110, 255)), (350, 110, 4, 0.8, (90, 230, 240)), (205, 96, 2, 0.5, (90, 230, 240)),
                            (440, 118, 3, 0.9, (170, 110, 255)), (118, 124, 3, 0.6, (90, 230, 240))):
    bcrystals(cx, byy, n, sc, c)
for (mx, my, s) in ((60, 132, 3), (66, 133, 2), (290, 131, 3), (296, 132, 2), (412, 131, 2), (14, 258, 6), (24, 262, 4), (456, 200, 5), (466, 204, 3)):
    pd.rectangle([mx, my - s, mx + max(1, s // 2), my], fill=(214, 222, 200, 255))
    pd.ellipse([mx - s, my - s * 2, mx + s + 1, my - s + 1], fill=(90, 240, 220, 255))
    pd.point([(mx - s // 2, my - s * 2 + 1), (mx + s // 2, my - s - 1)], fill=(220, 255, 250, 255))
    ed.ellipse([mx - s, my - s * 2, mx + s + 1, my - s + 1], fill=(40, 110, 100))
    lights.append((mx, my - s, (0.35, 1.0, 0.92), 20 + s * 6, 0.45))
for (rx, ry, rw, rh_) in ((-10, 250, 50, 26), (440, 236, 60, 30), (200, 262, 30, 12)):
    pd.ellipse([rx, ry, rx + rw, ry + rh_], fill=(22, 18, 30, 255))
    pd.ellipse([rx + 4, ry + 2, rx + rw - 8, ry + rh_ * 0.6], fill=(40, 34, 52, 255))
# Iron torch stands (the flames are animated in the game) at x = 150, 480, 810.
for tx in (150, 480, 810):
    ax, ay = tx / 2, 245 / 2
    pd.rectangle([ax - 1, ay - 2, ax + 1, ay + 10], fill=(54, 42, 36, 255))
    pd.polygon([(ax - 4, ay - 3), (ax + 4, ay - 3), (ax + 2, ay), (ax - 2, ay)], fill=(90, 74, 62, 255))
    pd.line([(ax - 4, ay + 10), (ax + 4, ay + 10)], fill=(40, 34, 40, 255), width=2)
    lights.append((ax, ay - 8, (1.0, 0.6, 0.3), 150, 1.05))
pa = np.asarray(bprops).astype(float)
col = col * (1 - pa[..., 3:4] / 255) + pa[..., :3] * pa[..., 3:4] / 255
L = np.zeros((AH, AW, 3)) + np.array([0.34, 0.34, 0.48])
for (ax, ay, c, r, it) in lights:
    L += falloff(BI, BJ, ax, ay, r)[..., None] * np.array(c) * it
L += falloff(BI, BJ, 240, 165, 260)[..., None] * np.array([0.35, 0.33, 0.36])
out = col * L
out = 255 * (1 - np.exp(-out / 255 * 1.4)) / (1 - math.exp(-1.4))
em = np.asarray(emis).astype(float)
out = out + np.asarray(rgb(em).filter(ImageFilter.GaussianBlur(8))).astype(float) * 0.9 + np.asarray(rgb(em).filter(ImageFilter.GaussianBlur(2.5))).astype(float) * 0.5
v = np.hypot((BI - 240) / 260, (BJ - 135) / 170)
out = out * np.clip(1.15 - v * 0.5, 0.4, 1)[..., None]
save(rgb(quant(out, 3)), 'cave_battle.png')

# Light shafts from cracks in the ceiling (white, alpha = brightness; animated in the game).
shaft = Image.new('L', (AW, AH), 0); sdw = ImageDraw.Draw(shaft)
for (x0, w0, a_, al) in ((125, 20, 0.42, 70), (165, 11, 0.42, 50), (310, 17, 0.38, 46)):
    sdw.polygon([(x0, 0), (x0 + w0, 0), (x0 + w0 + AH * a_ + 30, AH), (x0 + AH * a_ - 10, AH)], fill=al)
sa = np.asarray(shaft.filter(ImageFilter.GaussianBlur(8))).astype(float) * np.clip(1.2 - BJ / 210, 0, 1) * 1.6
sh_img = np.zeros((AH, AW, 4)); sh_img[..., 0] = 200; sh_img[..., 1] = 220; sh_img[..., 2] = 255; sh_img[..., 3] = np.clip(sa, 0, 255)
Image.fromarray(sh_img.astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'cave_shafts.png'), optimize=True)

# Drifting fog (wraps sideways and up-down), white with soft alpha.
FW, FH = 256, 128
fi, fj = np.meshgrid(np.arange(FW).astype(float), np.arange(FH).astype(float))
fog = fbm(fi, fj * 2, 64, 4, 91, period=None)
fog = (vnoise(fi, fj, 64, 91, 256) * 0.5 + vnoise(fi, fj, 32, 92, 256) * 0.3 + vnoise(fi, fj, 16, 93, 256) * 0.2)
fa = np.clip(fog - 0.42, 0, 1) * 300
fimg = np.zeros((FH, FW, 4)); fimg[..., 0] = 150; fimg[..., 1] = 170; fimg[..., 2] = 230; fimg[..., 3] = np.clip(fa, 0, 120)
Image.fromarray(fimg.astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'cave_fog.png'), optimize=True)

# Vignette (dark corners), shown at 2x over the whole screen.
va = np.clip((v - 0.62) * 1.1, 0, 0.62) * 255
vimg = np.zeros((AH, AW, 4)); vimg[..., :3] = np.array([4, 2, 10]); vimg[..., 3] = va
Image.fromarray(vimg.astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'cave_vignette.png'), optimize=True)

# ---------------------------------------------------------------- sheets.ts
sheets = [
    ('cave_floor', 'cave_floor.png', T), ('cave_top', 'cave_top.png', T), ('cave_face', 'cave_face.png', T),
    ('cave_edges', 'cave_edges.png', T), ('cave_props', 'cave_props.png', T),
]
images = [('cave_battle', 'cave_battle.png'), ('cave_shafts', 'cave_shafts.png'), ('cave_fog', 'cave_fog.png'), ('cave_vignette', 'cave_vignette.png')]
camel = lambda n: n.split('.')[0].replace('cave_', 'cave_').title().replace('_', '')
lines = ['// Generated by tools/art/gen_caverns.py - hi-res Mossfang Caverns art.']
for key, f, _ in sheets:
    lines.append(f"import {camel(f)} from './{f}';")
for key, f in images:
    lines.append(f"import {camel(f)} from './{f}';")
lines += ['', '/** Sheets of square frames (24 px, shown at 2x = one map tile). */',
          'export const BG_SHEETS: { key: string; url: string; size: number }[] = [']
for key, f, s in sheets:
    lines.append(f"  {{ key: '{key}', url: {camel(f)}, size: {s} }},")
lines += ['];', '', '/** Single images. */', 'export const BG_IMAGES: { key: string; url: string }[] = [']
for key, f in images:
    lines.append(f"  {{ key: '{key}', url: {camel(f)} }},")
lines += ['];', '']
open(os.path.join(OUT, 'sheets.ts'), 'w').write('\n'.join(lines))
total = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT) if f.endswith('.png'))
print('wrote caverns art,', total // 1024, 'KB')
