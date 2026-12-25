"""Hi-res art for Whisperwood Forest (the upgraded look).

Sunny grass with blades, clover and little flowers; a thick leafy canopy seen
from above (the "walls" are trees); tree trunks where the canopy meets a
path; flowers, ferns, mushrooms, mossy rocks and logs; a sunny meadow battle
backdrop with layered trees and sunbeams.

Writes src/art/bg/forest_*.png and src/art/bg/forest.ts.
Run: python3 tools/art/gen_forest.py   (needs numpy + Pillow)
"""
from hd_lib import *

I, J = np.meshgrid(np.arange(P).astype(float), np.arange(P).astype(float))
rng = random.Random(12)


def lerp(a, b, t):
    return np.array(a, float) + (np.array(b, float) - np.array(a, float)) * t[..., None]


# ---------------------------------------------------------------- grass

light = fbm(I, J, 48, 4, 3, P)
grass = lerp((58, 128, 50), (132, 206, 84), np.clip(light * 1.2 - 0.15, 0, 1))
grass = grass + ((fbm(I, J, 3, 2, 5, P) - 0.5) * 22)[..., None]
# Clover patches (darker, rounder).
clov = fbm(I, J, 12, 3, 7, P) > 0.68
grass = np.where(clov[..., None], grass * np.array([0.82, 0.92, 0.82]), grass)
img = rgb(quant(grass, 3)).convert('RGBA')
d = ImageDraw.Draw(img)
# Grass blades (drawn with wrap-around so the sheet stays seamless).
blade_cols = [(150, 222, 96), (176, 236, 112), (64, 132, 52), (88, 160, 62)]
for k in range(1500):
    x, y = rng.uniform(0, P), rng.uniform(0, P)
    h = rng.choice([2, 3, 3, 4, 5]); lean = rng.choice([-1, 0, 0, 1])
    col = blade_cols[rng.randrange(4)] + (255,)
    for ox in (-P, 0, P):
        for oy in (-P, 0, P):
            d.line([(x + ox, y + oy), (x + ox + lean, y + oy - h)], fill=col)
# Tiny flowers here and there.
for k in range(70):
    x, y = rng.randrange(P), rng.randrange(P)
    c = rng.choice([(255, 255, 255), (255, 236, 120), (255, 170, 210), (190, 200, 255)])
    for ox in (-P, 0, P):
        for oy in (-P, 0, P):
            for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                d.point((x + ox + dx, y + oy + dy), fill=c + (255,))
            d.point((x + ox, y + oy), fill=(255, 210, 60, 255))
img.convert('RGB').save(os.path.join(OUT, 'forest_floor.png'), optimize=True)

# ---------------------------------------------------------------- canopy (seen from above)


def canopy(X, Y, period):
    # Two layers of leafy clumps; the upper (lighter) one sits on the lower.
    out = np.zeros(X.shape + (3,)) + np.array([14, 52, 32.])
    for layer, (cell, seed, dark, lit, rad) in enumerate(((13, 41, (24, 78, 40), (70, 150, 60), 0.62),
                                                       (17, 43, (36, 100, 46), (118, 196, 82), 0.48))):
        d1, d2, cid, sx, sy = voronoi(X, Y, cell, seed=seed, period=period)
        r = cell * rad * (0.85 + idrand(cid, 3) * 0.35)
        dx = ((X - sx + period / 2) % period - period / 2) if period else X - sx
        dy = ((Y - sy + period / 2) % period - period / 2) if period else Y - sy
        dd = np.hypot(dx, dy) / r
        inside = dd < 1
        lit_t = np.clip(0.55 - (dx + dy) / (r * 2.2) - dd * 0.25, 0, 1)
        col = lerp(dark, lit, lit_t)
        leaf = fbm(X, Y, 2.2, 2, seed + 9, period)
        col = col * (0.85 + leaf[..., None] * 0.3)
        col = np.where((dd > 0.86)[..., None], col * 0.7, col)
        out = np.where(inside[..., None], col, out)
    return out


top = canopy(I, J, P)
save(rgb(quant(top, 3)), 'forest_top.png')

# ---------------------------------------------------------------- tree line (canopy meeting a path, with trunks)
FI, FJ = np.meshgrid(np.arange(P).astype(float), np.arange(T).astype(float))
face = lerp((40, 92, 40), (58, 118, 48), FJ / T)                     # shaded grass under the trees
face = face + ((fbm(FI, FJ, 3, 2, 51, P) - 0.5) * 18)[..., None]
fimg = rgb(face).convert('RGBA'); fd = ImageDraw.Draw(fimg)
x = 0.0
trunks = []
while x < P - 10:
    w = rng.choice([5, 6, 7]); trunks.append((x + rng.uniform(4, 10), w)); x += rng.uniform(18, 30)
for (tx, w) in trunks:
    for ox in (-P, 0, P):
        X0 = tx + ox
        fd.rectangle([X0, 6, X0 + w, 21], fill=(104, 66, 40, 255))
        fd.line([(X0, 6), (X0, 21)], fill=(146, 100, 62, 255))
        fd.line([(X0 + w, 6), (X0 + w, 21)], fill=(62, 38, 26, 255))
        for k in range(2):
            lx = X0 + 2 + k * (w - 3) / 1.0
            fd.line([(lx, 9 + k * 3), (lx, 13 + k * 4)], fill=(78, 48, 30, 255))
        # Roots flaring out at the bottom.
        fd.polygon([(X0 - 3, 23), (X0, 18), (X0 + w, 18), (X0 + w + 3, 23)], fill=(92, 58, 36, 255))
        fd.line([(X0 - 3, 23), (X0 + 1, 19)], fill=(140, 96, 60, 255))
fa = np.asarray(fimg).astype(float)[..., :3]
cano = canopy(FI, FJ + 40, P)
edge_y = 4 + fbm(FI, FJ * 0, 5, 3, 57, P) * 6
cmask = FJ < edge_y
fa = np.where(cmask[..., None], cano, fa)
fa = np.where(((FJ >= edge_y) & (FJ < edge_y + 3))[..., None], fa * 0.6, fa)   # shadow under the leaves
save(rgb(quant(fa, 3)), 'forest_face.png')

# ---------------------------------------------------------------- edges
ti, tj = np.meshgrid(np.arange(T).astype(float), np.arange(T).astype(float))
rims, aos = [], []
for dist in (ti, T - 1 - ti, tj, T - 1 - tj):
    a = tile_rgba()
    w = 2.5 + fbm(ti * 3, tj * 3, 9, 2, 61) * 2.5
    a[..., :3] = np.where((dist < 1.2)[..., None], np.array([200, 240, 120.]), np.array([150, 210, 96.]))
    a[..., 3] = np.where(dist < w, 200 * (1 - dist / (w + 1)), 0)
    rims.append(a)
for dist, s_ in ((tj, 0.6), (ti, 0.45), (T - 1 - ti, 0.45), (T - 1 - tj, 0.35)):
    a = tile_rgba()
    a[..., 3] = np.clip(1 - dist / 12, 0, 1) ** 1.5 * 255 * s_
    a[..., :3] = np.array([10, 40, 20.])
    aos.append(a)
rgba_img(np.concatenate(rims + aos, 1)).save(os.path.join(OUT, 'forest_edges.png'), optimize=True)

# ---------------------------------------------------------------- props (24x24)
props = Image.new('RGBA', (T * 8, T), (0, 0, 0, 0))


def fr():
    im = Image.new('RGBA', (T, T), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def flowers(col, hi, seed):
    im, d = fr(); r = random.Random(seed)
    for k in range(5):
        x, y = r.randint(4, 19), r.randint(8, 20)
        d.line([(x, y), (x, y + 3)], fill=(60, 130, 50, 255))
        for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            d.point((x + dx, y + dy), fill=col + (255,))
        d.point((x, y), fill=hi + (255,))
    return im


def fern():
    im, d = fr()
    for a in (-1.1, -0.6, -0.15, 0.3, 0.8):
        ex, ey = 12 + math.sin(a) * 10, 20 - math.cos(a) * 11
        d.line([(12, 21), (ex, ey)], fill=(48, 120, 50, 255), width=1)
        for k in range(1, 5):
            t = k / 5; px, py = 12 + (ex - 12) * t, 21 + (ey - 21) * t
            d.line([(px, py), (px - 2, py - 1)], fill=(96, 176, 70, 255)); d.line([(px, py), (px + 2, py - 1)], fill=(72, 150, 60, 255))
    return im


def red_mushrooms():
    im, d = fr()
    for (x, y, s) in ((9, 19, 4), (15, 20, 3), (12, 21, 2)):
        d.rectangle([x - 1, y - s, x, y], fill=(236, 228, 210, 255))
        d.ellipse([x - s - 1, y - s - s, x + s, y - s + 1], fill=(220, 50, 50, 255))
        d.point([(x - 2, y - s - s + 2), (x + 1, y - s - 1)], fill=(255, 255, 255, 255))
    return im


def moss_rock():
    im, d = fr()
    d.ellipse([3, 9, 21, 21], fill=(90, 92, 104, 255)); d.ellipse([5, 10, 17, 17], fill=(124, 126, 140, 255))
    d.chord([3, 6, 21, 18], 180, 360, fill=(82, 150, 64, 255)); d.point([(8, 9), (12, 8)], fill=(140, 210, 90, 255))
    return im


def log_():
    im, d = fr()
    d.rounded_rectangle([2, 12, 21, 19], 3, fill=(112, 72, 42, 255)); d.line([(4, 13), (19, 13)], fill=(150, 104, 64, 255))
    d.ellipse([18, 11, 23, 20], fill=(196, 150, 96, 255)); d.ellipse([19, 13, 22, 18], fill=(160, 116, 70, 255))
    d.point([(8, 11), (12, 11)], fill=(90, 170, 70, 255))
    return im


def tall_grass():
    im, d = fr(); r = random.Random(8)
    for k in range(14):
        x = r.randint(4, 20); h = r.randint(6, 13); lean = r.randint(-3, 3)
        d.line([(x, 22), (x + lean, 22 - h)], fill=r.choice([(110, 190, 70), (150, 220, 90), (70, 140, 54)]) + (255,))
    return im


for k, im in enumerate([flowers((255, 160, 200), (255, 230, 120), 1), flowers((255, 230, 90), (255, 140, 40), 2), fern(), red_mushrooms(),
                        moss_rock(), log_(), tall_grass(), flowers((150, 180, 255), (255, 255, 255), 3)]):
    props.paste(im, (k * T, 0))
props.save(os.path.join(OUT, 'forest_props.png'), optimize=True)

# ---------------------------------------------------------------- battle backdrop
BI, BJ = np.meshgrid(np.arange(AW).astype(float), np.arange(AH).astype(float))
xs = np.arange(AW).astype(float)
HZ = 138
col = lerp((140, 206, 255), (226, 246, 214), np.clip(BJ / HZ, 0, 1))
col = col + falloff(BI, BJ, 360, 40, 220)[..., None] * np.array([40, 36, 10])     # the sun's glow


def bumpy(base, amp, cell, seed):
    """A tree-line silhouette made of round crowns."""
    r = random.Random(seed); y = np.full(AW, 999.0)
    x = -20.0
    while x < AW + 20:
        rad = r.uniform(cell * 0.6, cell); cy = base + r.uniform(-amp, amp)
        t = np.clip(1 - ((xs - x) / rad) ** 2, 0, 1)
        y = np.minimum(y, np.where(t > 0, cy - np.sqrt(t) * rad, 999))
        x += rad * r.uniform(0.8, 1.3)
    return y


def fill_layer(top_y, colr, seed, tex=6, lit=None):
    global col
    m = BJ >= top_y[None, :]
    n = fbm(BI, BJ, tex, 3, seed)
    c = np.array(colr, float)[None, None, :] * (0.85 + n[..., None] * 0.3)
    if lit is not None:
        e = m & ~np.roll(m, 2, 0)
        c = np.where(e[..., None], np.array(lit, float), c)
    col = np.where(m[..., None], c, col)


fill_layer(bumpy(HZ - 34, 8, 16, 1), (150, 196, 186), 2)
fill_layer(bumpy(HZ - 20, 7, 14, 3), (96, 156, 110), 4, lit=(140, 200, 140))
fill_layer(bumpy(HZ - 6, 5, 12, 5), (52, 112, 60), 6, lit=(110, 180, 90))
# Meadow in perspective.
g = BJ - HZ + 4
U = (BI - 240) / np.maximum(g, 1) * 40
V = 2400 / np.maximum(g, 1)
mg = fbm(U * 0.5, V * 0.5, 40, 4, 21)
gc = lerp((70, 140, 52), (150, 214, 92), np.clip(mg * 1.3 - 0.2, 0, 1))
stripe = (np.sin(V * 0.12) * 0.5 + 0.5) * 12
gc = gc + stripe[..., None] * np.array([0.6, 0.8, 0.3])
gc = gc + ((fbm(BI, BJ, 1.6, 2, 23) - 0.5) * 26 * np.clip((BJ - HZ) / 80, 0.2, 1))[..., None]
fade = np.clip((BJ - HZ) / 60, 0, 1) ** 0.7
gc = gc * (0.6 + 0.4 * fade)[..., None] + (1 - fade)[..., None] * np.array([60, 80, 50])
col = np.where((BJ > HZ)[..., None], gc, col)
bimg = rgb(col).convert('RGBA'); bd = ImageDraw.Draw(bimg)
brng = random.Random(9)
# Grass tufts and flowers, bigger closer to the camera.
for k in range(900):
    y = brng.uniform(HZ + 4, AH); s = 1 + (y - HZ) / 40
    x = brng.uniform(0, AW)
    c = brng.choice([(150, 222, 96), (90, 160, 62), (176, 236, 112)])
    bd.line([(x, y), (x + brng.choice([-1, 0, 1]) * s * 0.5, y - s * 2.2)], fill=c + (255,))
for k in range(160):
    y = brng.uniform(HZ + 6, AH); s = max(1, int((y - HZ) / 50))
    x = brng.uniform(0, AW); c = brng.choice([(255, 255, 255), (255, 236, 120), (255, 170, 210), (190, 200, 255)])
    bd.ellipse([x - s, y - s, x + s, y + s], fill=c + (255,))
# Bushes along the edge of the meadow.
for k in range(14):
    x = brng.uniform(0, AW); y = HZ + brng.uniform(-2, 6); w = brng.uniform(14, 26)
    bd.ellipse([x - w, y - w * 0.6, x + w, y + w * 0.3], fill=(44, 102, 52, 255))
    bd.ellipse([x - w * 0.7, y - w * 0.62, x + w * 0.4, y - w * 0.1], fill=(80, 150, 70, 255))
col = np.asarray(bimg.convert('RGB')).astype(float)
# Big trees framing the scene and leaves hanging from above.
for (tx, w) in ((-6, 30), (452, 34)):
    m = (BI > tx) & (BI < tx + w) & (BJ > 0)
    bark = np.array([92, 60, 38.]) * (0.8 + fbm(BI * 3, BJ * 0.4, 3, 2, 31)[..., None] * 0.4)
    bark = np.where(((BI - tx) < 3)[..., None], bark * 1.35, bark)
    col = np.where(m[..., None], bark, col)
over = canopy(BI, BJ, None)
over_edge = 20 + fbm(BI, BJ * 0, 24, 3, 61) * 34 - np.clip(1 - np.abs(BI - 240) / 200, 0, 1) * 18
col = np.where((BJ < over_edge)[..., None], over, col)
L = np.zeros((AH, AW, 3)) + np.array([0.9, 0.92, 0.86])
L += falloff(BI, BJ, 300, 180, 280)[..., None] * np.array([0.25, 0.22, 0.1])
out = tone(col * L, 1.2)
v = np.hypot((BI - 240) / 260, (BJ - 135) / 170)
out = out * np.clip(1.12 - v * 0.35, 0.6, 1)[..., None]
save(rgb(quant(out, 3)), 'forest_battle.png')

# Sunbeams (warm, animated in the game).
sh = Image.new('L', (AW, AH), 0); sd = ImageDraw.Draw(sh)
for (x0, w0, al) in ((150, 26, 80), (210, 14, 60), (300, 22, 70), (370, 12, 50)):
    sd.polygon([(x0, 0), (x0 + w0, 0), (x0 + w0 - AH * 0.35 - 20, AH), (x0 - AH * 0.35 - 40, AH)], fill=al)
sa = np.asarray(sh.filter(ImageFilter.GaussianBlur(7))).astype(float) * np.clip(1.15 - BJ / 260, 0, 1) * 1.4
simg = np.zeros((AH, AW, 4)); simg[..., :3] = np.array([255, 246, 190]); simg[..., 3] = np.clip(sa, 0, 255)
rgba_img(simg).save(os.path.join(OUT, 'forest_shafts.png'), optimize=True)

# Soft morning mist (battle) and dappled leaf shadows (map), both wrap.
FW, FH = 256, 128
fi, fj = np.meshgrid(np.arange(FW).astype(float), np.arange(FH).astype(float))
mist = vnoise(fi, fj, 64, 91, 256) * 0.5 + vnoise(fi, fj, 32, 92, 256) * 0.3 + vnoise(fi, fj, 16, 93, 256) * 0.2
m_img = np.zeros((FH, FW, 4)); m_img[..., :3] = np.array([240, 255, 236]); m_img[..., 3] = np.clip((mist - 0.45) * 260, 0, 90)
rgba_img(m_img).save(os.path.join(OUT, 'forest_fog.png'), optimize=True)
DW = 256
di, dj = np.meshgrid(np.arange(DW).astype(float), np.arange(DW).astype(float))
dap = vnoise(di, dj, 32, 71, 256) * 0.6 + vnoise(di, dj, 16, 72, 256) * 0.4
d_img = np.zeros((DW, DW, 4)); d_img[..., :3] = np.array([10, 40, 24]); d_img[..., 3] = np.where(dap > 0.56, 70, 0)
rgba_img(d_img).filter(ImageFilter.GaussianBlur(1.5)).save(os.path.join(OUT, 'forest_dapple.png'), optimize=True)
va = np.clip((v - 0.7) * 0.9, 0, 0.4) * 255
vimg = np.zeros((AH, AW, 4)); vimg[..., :3] = np.array([10, 30, 16]); vimg[..., 3] = va
rgba_img(vimg).save(os.path.join(OUT, 'forest_vignette.png'), optimize=True)

write_manifest('forest',
               [('forest_floor', T), ('forest_top', T), ('forest_face', T), ('forest_edges', T), ('forest_props', T)],
               [('forest_battle', 0), ('forest_shafts', 0), ('forest_fog', 0), ('forest_dapple', 0), ('forest_vignette', 0)])
print('wrote forest art')
