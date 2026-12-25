"""Hi-res art for Emberpeak Volcano (the upgraded look).

Dark basalt flagstones with glowing lava veins that flow across tiles, basalt
walls with lava drips, rough rock flecked with embers, lava pools, obsidian
and braziers; a battle cavern with lava falls, a lava river and glowing
cracks in the floor.

Writes src/art/bg/volcano_*.png and src/art/bg/volcano.ts.
Run: python3 tools/art/gen_volcano.py   (needs numpy + Pillow)
"""
from hd_lib import *

I, J = np.meshgrid(np.arange(P).astype(float), np.arange(P).astype(float))
LAVA = [(255, 244, 176), (255, 208, 64), (255, 138, 26), (224, 74, 24), (154, 36, 20), (90, 20, 16)]


def lava_ramp(t):
    """t in 0..1 (1 = hottest) -> colour."""
    t = np.clip(t, 0, 0.999) * (len(LAVA) - 1)
    i = np.floor(t).astype(int); f = (t - i)[..., None]
    a = np.array(LAVA[::-1], float)
    return a[i] * (1 - f) + a[np.minimum(i + 1, len(LAVA) - 1)] * f


# ---------------------------------------------------------------- floor: basalt with lava veins
d1, d2, sid, sx, sy = voronoi(I, J, 12, seed=17, period=P)
edge = d2 - d1
hgt = np.clip(edge / 3, 0, 1) + fbm(I, J, 6, 2, 3, P) * 0.25
r1 = idrand(sid, 1)
floor = np.stack([46 + r1 * 14, 36 + r1 * 10, 38 + r1 * 10], -1)
floor = floor + ((fbm(I, J, 3, 2, 9, P) - 0.5) * 14)[..., None] + np.clip(emboss(hgt), -1, 1)[..., None] * 34
ash = (hash2(I.astype(int), J.astype(int), 41) > 0.975)
floor = np.where(ash[..., None], floor + 28, floor)
mortar = edge < 1.2
hot = fbm(I, J, 40, 3, 21, P)                 # where the veins glow
veins = mortar & (hot > 0.6)
heat = np.clip((hot - 0.6) / 0.18, 0, 1) * np.clip(1 - edge / 1.2, 0, 1)
floor = np.where(mortar[..., None], np.array([20, 14, 16.]), floor)
floor = np.where(veins[..., None], lava_ramp(0.35 + heat * 0.65), floor)
# Stones next to hot veins are lit orange.
near = np.clip((hot - 0.5) / 0.25, 0, 1) * np.clip(1 - edge / 5, 0, 1)
floor = np.where((~mortar)[..., None], floor + near[..., None] * np.array([60, 22, 4]), floor)
save(rgb(quant(floor, 3)), 'volcano_floor.png')
# Which floor tiles glow (for the game's lighting).
glow_frames = []
for ty in range(8):
    for tx in range(8):
        part = veins[ty * T:(ty + 1) * T, tx * T:(tx + 1) * T].mean()
        if part > 0.04:
            glow_frames.append(ty * 8 + tx)

# ---------------------------------------------------------------- rock tops with embers
r_d1, r_d2, rid, _, _ = voronoi(I, J, 16, seed=31, period=P)
rh = np.clip((r_d2 - r_d1) / 7, 0, 1) ** 0.6 + fbm(I, J, 3, 3, 33, P) * 0.35
rr = idrand(rid, 3)
top = np.stack([34 + rr * 10, 24 + rr * 6, 26 + rr * 6], -1) + np.clip(emboss(rh) * 1.6, -1, 1)[..., None] * 26
top = np.where(((r_d2 - r_d1) < 0.7)[..., None], top * 0.5, top)
emb = (hash2(I.astype(int), J.astype(int), 77) > 0.994)
top = np.where(emb[..., None], np.array([255, 140, 40.]), top)
glowc = ((r_d2 - r_d1) < 0.7) & (fbm(I, J, 30, 2, 79, P) > 0.62)
top = np.where(glowc[..., None], np.array([170, 50, 20.]), top)
save(rgb(quant(top, 3)), 'volcano_top.png')

# ---------------------------------------------------------------- basalt wall faces with lava drips
FI, FJ = np.meshgrid(np.arange(P).astype(float), np.arange(T).astype(float))
row = np.floor(FJ / 8).astype(int)
off = np.where(row % 2 == 1, 7, 0)
bxk = np.floor(((FI + off) % P) / 12).astype(int)
bl = ((FI + off) % P) - bxk * 12
by = FJ - row * 8
br = hash2(bxk * 31 + row * 7, bxk, 8)
face = np.stack([70 + br * 18, 54 + br * 12, 54 + br * 12], -1)
face = face + (fbm(FI, FJ, 3, 2, 44, P) - 0.5)[..., None] * 16
face = np.where(((by < 1.5) | (bl < 1.5))[..., None], face + 26, face)
face = np.where(((by > 6.2) | (bl > 10.5))[..., None], face * 0.6, face)
face = np.where(((by > 7.2) | (bl > 11.4))[..., None], np.array([20, 14, 16.]), face)
face = face * (1.05 - (FJ / 24) * 0.3)[..., None]
face = face + (np.clip((FJ - 14) / 10, 0, 1) * 30)[..., None] * np.array([1, 0.35, 0.1])   # lava light from below
face = np.where((FJ < 2)[..., None], np.array([104, 84, 80.]), face)
drip_x = fbm(FI, FJ * 0, 4, 2, 55, P) > 0.72
drip_len = 6 + fbm(FI, FJ * 0, 9, 2, 56, P) * 16
drip = drip_x & (FJ < drip_len) & (FJ >= 1)
face = np.where(drip[..., None], lava_ramp(0.9 - FJ / drip_len * 0.5), face)
save(rgb(quant(face, 3)), 'volcano_face.png')

# ---------------------------------------------------------------- edges
ti, tj = np.meshgrid(np.arange(T).astype(float), np.arange(T).astype(float))
rims, aos = [], []
for dist in (ti, T - 1 - ti, tj, T - 1 - tj):
    a = tile_rgba()
    w = 3 + fbm(ti * 3, tj * 3, 9, 2, 61) * 2.5
    a[..., :3] = np.where((dist < 1)[..., None], np.array([255, 150, 70.]), np.array([150, 70, 40.]) * (1 - dist / 9)[..., None])
    a[..., 3] = np.where(dist < w, 230, 0)
    rims.append(a)
for dist, s_ in ((tj, 0.8), (ti, 0.55), (T - 1 - ti, 0.55), (T - 1 - tj, 0.45)):
    a = tile_rgba()
    a[..., 3] = np.clip(1 - dist / 11, 0, 1) ** 1.6 * 255 * s_
    a[..., :3] = np.array([8, 2, 2.])
    aos.append(a)
rgba_img(np.concatenate(rims + aos, 1)).save(os.path.join(OUT, 'volcano_edges.png'), optimize=True)

# ---------------------------------------------------------------- props (24x24)
props = Image.new('RGBA', (T * 8, T), (0, 0, 0, 0))


def fr():
    im = Image.new('RGBA', (T, T), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def lava_pool():
    im, d = fr()
    d.ellipse([2, 7, 22, 21], fill=(40, 26, 28, 255))
    d.ellipse([4, 8, 20, 19], fill=LAVA[4] + (255,))
    d.ellipse([5, 9, 19, 18], fill=LAVA[3] + (255,))
    d.ellipse([7, 10, 17, 16], fill=LAVA[2] + (255,))
    d.ellipse([9, 11, 14, 14], fill=LAVA[1] + (255,))
    d.point([(10, 12), (15, 15), (8, 15)], fill=LAVA[0] + (255,))
    return im


def obsidian(seed):
    im, d = fr(); r = random.Random(seed)
    for k in range(4):
        cx = 12 + r.randint(-6, 6); hh = r.randint(7, 15); w = r.randint(2, 3); lean = r.randint(-3, 3)
        pts = [(cx - w, 22), (cx + lean, 22 - hh), (cx + w, 22)]
        d.polygon(pts, fill=(30, 20, 34, 255))
        d.line([(cx, 22), (cx + lean, 22 - hh)], fill=(150, 110, 170, 255))
        d.point((cx + lean, 22 - hh + 2), fill=(255, 140, 60, 255))
    return im


def ember_rock():
    im, d = fr()
    d.ellipse([4, 11, 20, 21], fill=(52, 38, 38, 255)); d.ellipse([6, 12, 15, 17], fill=(84, 64, 60, 255))
    d.line([(9, 16), (12, 18), (15, 15)], fill=LAVA[2] + (255,)); d.point((12, 18), fill=LAVA[1] + (255,))
    return im


def bones():
    im, d = fr()
    d.line([(6, 15), (16, 12)], fill=(222, 210, 190, 255), width=2)
    d.line([(9, 9), (14, 18)], fill=(200, 190, 170, 255), width=2)
    for (x, y) in ((5, 14), (5, 16), (17, 11), (17, 13)):
        d.ellipse([x - 1, y - 1, x + 1, y + 1], fill=(232, 222, 204, 255))
    return im


def brazier():
    im, d = fr()
    d.rectangle([11, 13, 13, 21], fill=(60, 46, 44, 255))
    d.polygon([(6, 10), (18, 10), (16, 14), (8, 14)], fill=(84, 66, 62, 255))
    d.line([(6, 10), (18, 10)], fill=(130, 104, 96, 255))
    d.line([(8, 11), (16, 11)], fill=LAVA[2] + (255,))
    d.rectangle([9, 21, 15, 22], fill=(44, 34, 34, 255))
    return im


def fire_ring():
    im, d = fr()
    fx_, fy_ = 12, 13
    d.ellipse([fx_ - 9, fy_ - 1, fx_ + 9, fy_ + 8], fill=(26, 16, 16, 255))
    for a in range(10):
        t = a / 10 * math.tau
        x, y = fx_ + math.cos(t) * 9.5, fy_ + 4 + math.sin(t) * 5.5
        d.ellipse([x - 2.5, y - 2, x + 2.5, y + 2], fill=(40, 28, 28, 255))
        d.ellipse([x - 2, y - 2, x + 2, y + 1], fill=(80, 62, 58, 255))
    d.ellipse([fx_ - 5, fy_ + 1, fx_ + 5, fy_ + 6], fill=LAVA[3] + (255,))
    return im


for k, im in enumerate([lava_pool(), obsidian(3), obsidian(9), ember_rock(), bones(), ember_rock(), brazier(), fire_ring()]):
    props.paste(im, (k * T, 0))
props.save(os.path.join(OUT, 'volcano_props.png'), optimize=True)

# ---------------------------------------------------------------- battle backdrop
BI, BJ = np.meshgrid(np.arange(AW).astype(float), np.arange(AH).astype(float))
xs = np.arange(AW).astype(float)
HZ = 127
t = BJ / HZ
col = np.stack([20 + t * 40, 10 + t * 14, 12 + t * 10], -1)


def layer(top_line, bot_line, color, seed, rim, tex):
    global col
    m = (BJ >= top_line[None, :]) & (BJ <= bot_line[None, :])
    n = fbm(BI, BJ, tex, 3, seed)
    c = np.array(color, float)[None, None, :] * (0.8 + n[..., None] * 0.4)
    col = np.where(m[..., None], c, col)
    e = m & ~np.roll(m, 1, 0) | m & ~np.roll(m, 1, 1)
    col = np.where(((e | np.roll(e, 1, 0)) & m)[..., None], np.array(rim, float), col)


# Far wall with lava falls pouring down.
lava_falls = [(70, 7), (200, 5), (330, 9), (420, 4)]
for (fx_, w) in lava_falls:
    m = (np.abs(BI - fx_ - np.sin(BJ * 0.08) * 1.5) < w) & (BJ < HZ)
    hot_t = 0.35 + 0.4 * (1 - np.abs(BI - fx_) / w) + (fbm(BI * 1.5, BJ * 0.12, 3, 2, 71) - 0.5) * 0.6
    col = np.where(m[..., None], lava_ramp(hot_t), col)
layer(ridge(xs, HZ - 12, 10, 60, 3, 10, (6, 14), (12, 40)), np.full(AW, HZ + 2.0), (56, 34, 32), 5, (150, 70, 40), 8)
layer(np.zeros(AW), ridge(xs, 16, 10, 50, 4, 16, (4, 10), (10, 40), False), (44, 26, 26), 6, (120, 56, 34), 8)
layer(ridge(xs, HZ - 2, 8, 40, 9, 6, (10, 22), (20, 56)), np.full(AW, HZ + 4.0), (32, 20, 22), 11, (190, 80, 36), 6)
layer(np.zeros(AW), ridge(xs, -6, 4, 30, 14, 7, (8, 20), (22, 66), False), (16, 10, 12), 15, (110, 40, 24), 5)
# Redraw the lava falls in front of the far rock where they were covered (they pour from the top).
for (fx_, w) in lava_falls:
    m = (np.abs(BI - fx_ - np.sin(BJ * 0.08) * 1.5) < w * 0.7) & (BJ < HZ - 4) & (BJ > 20)
    col = np.where(m[..., None], lava_ramp(0.45 + 0.35 * (1 - np.abs(BI - fx_) / w) + (fbm(BI * 1.5, BJ * 0.12, 3, 2, 71) - 0.5) * 0.6), col)
# The lava river along the horizon.
river = (BJ > HZ - 4) & (BJ < HZ + 7)
flow = fbm(BI * 0.5, BJ * 2, 6, 3, 81)
col = np.where(river[..., None], lava_ramp(0.55 + flow * 0.4 + np.clip(1 - np.abs(BJ - HZ - 1) / 6, 0, 1) * 0.15), col)
# Ground: basalt flagstones in perspective with a few glowing cracks.
g = BJ - HZ - 3
U = (BI - 240) / np.maximum(g, 1) * 40
V = 2600 / np.maximum(g, 1)
gd1, gd2, gsid, _, _ = voronoi(U, V, 11, seed=21)
gedge = gd2 - gd1
gh = np.clip(gedge / 3, 0, 1)
gemb = np.zeros_like(gh); gemb[1:, 1:] = gh[1:, 1:] - gh[:-1, :-1]
gr = idrand(gsid, 1)
gc = np.stack([40 + gr * 14, 30 + gr * 9, 32 + gr * 9], -1) + np.clip(gemb * 2.2, -1, 1)[..., None] * 30
gmort = gedge < 0.35 + 0.006 * (BJ - HZ)
ghot = (fbm(U, V, 70, 3, 41) > 0.58) & (BJ - HZ > 34)
gc = np.where(gmort[..., None], np.where(ghot[..., None], lava_ramp(np.clip(0.6 + 0.3 * (1 - gedge / 0.6), 0, 1)), np.array([18, 12, 14.])), gc)
fade = np.clip((BJ - HZ - 8) / 70, 0, 1) ** 0.8
gc = gc * (0.35 + 0.65 * fade)[..., None] + (1 - fade)[..., None] * np.array([50, 22, 16])
col = np.where((BJ > HZ + 6)[..., None], gc, col)
bimg = rgb(col).convert('RGBA'); pd = ImageDraw.Draw(bimg)
brng = random.Random(7)
for (cx, byy) in ((30, 250), (455, 230), (120, 200)):
    for k in range(4):
        x = cx + brng.uniform(-8, 8); hh = brng.uniform(10, 22); w = brng.uniform(3, 5); lean = brng.uniform(-4, 4)
        pd.polygon([(x - w, byy), (x + lean, byy - hh), (x + w, byy)], fill=(30, 20, 34, 255))
        pd.line([(x, byy), (x + lean, byy - hh)], fill=(150, 110, 170, 255))
for (rx, ry, rw, rh_) in ((-10, 250, 50, 26), (440, 238, 60, 30)):
    pd.ellipse([rx, ry, rx + rw, ry + rh_], fill=(20, 12, 14, 255))
    pd.ellipse([rx + 4, ry + 2, rx + rw - 8, ry + rh_ * 0.6], fill=(44, 30, 30, 255))
# Stone braziers at the torch spots (the flames are animated in the game).
for tx in (150, 480, 810):
    ax, ay = tx / 2, 245 / 2
    pd.rectangle([ax - 1.5, ay, ax + 1.5, ay + 12], fill=(54, 40, 38, 255))
    pd.polygon([(ax - 6, ay - 3), (ax + 6, ay - 3), (ax + 4, ay + 1), (ax - 4, ay + 1)], fill=(86, 66, 60, 255))
    pd.line([(ax - 6, ay - 3), (ax + 6, ay - 3)], fill=(140, 110, 100, 255))
    pd.line([(ax - 4, ay + 12), (ax + 4, ay + 12)], fill=(36, 26, 26, 255), width=2)
col = np.asarray(bimg.convert('RGB')).astype(float)
L = np.zeros((AH, AW, 3)) + np.array([0.45, 0.34, 0.36])
for (fx_, w) in lava_falls:
    L += falloff(BI, BJ, fx_, HZ - 30, 90)[..., None] * np.array([0.9, 0.4, 0.15])
L += np.exp(-((BJ - HZ) / 26) ** 2)[..., None] * np.array([0.8, 0.32, 0.1])
for tx in (150, 480, 810):
    L += falloff(BI, BJ, tx / 2, 112, 140)[..., None] * np.array([0.9, 0.5, 0.2])
L += falloff(BI, BJ, 240, 170, 260)[..., None] * np.array([0.3, 0.22, 0.2])
lava_mask = (col.max(-1) > 200) & (col[..., 0] > col[..., 2] + 80)
out = np.where(lava_mask[..., None], col, tone(col * L, 1.3))
em = np.where(lava_mask[..., None], col, 0)
out = out + np.asarray(rgb(em).filter(ImageFilter.GaussianBlur(7))).astype(float) * 0.7
v = np.hypot((BI - 240) / 260, (BJ - 135) / 170)
out = out * np.clip(1.15 - v * 0.5, 0.4, 1)[..., None]
save(rgb(quant(out, 3)), 'volcano_battle.png')

# Pulsing glow of the lava falls and river (orange, additive in the game).
gl = np.zeros((AH, AW))
for (fx_, w) in lava_falls:
    gl += falloff(BI, BJ, fx_, HZ - 40, 70) * 0.8
gl += np.exp(-((BJ - HZ) / 18) ** 2) * 0.7
gimg = np.zeros((AH, AW, 4)); gimg[..., :3] = np.array([255, 120, 40]); gimg[..., 3] = np.clip(gl * 110, 0, 160)
rgba_img(gimg).save(os.path.join(OUT, 'volcano_shafts.png'), optimize=True)

# Drifting smoke (wraps).
FW, FH = 256, 128
fi, fj = np.meshgrid(np.arange(FW).astype(float), np.arange(FH).astype(float))
smoke = vnoise(fi, fj, 64, 91, 256) * 0.5 + vnoise(fi, fj, 32, 92, 256) * 0.3 + vnoise(fi, fj, 16, 93, 256) * 0.2
s_img = np.zeros((FH, FW, 4)); s_img[..., :3] = np.array([110, 70, 64]); s_img[..., 3] = np.clip((smoke - 0.45) * 280, 0, 110)
rgba_img(s_img).save(os.path.join(OUT, 'volcano_fog.png'), optimize=True)
va = np.clip((v - 0.62) * 1.1, 0, 0.62) * 255
vimg = np.zeros((AH, AW, 4)); vimg[..., :3] = np.array([12, 2, 2]); vimg[..., 3] = va
rgba_img(vimg).save(os.path.join(OUT, 'volcano_vignette.png'), optimize=True)

write_manifest('volcano',
               [('volcano_floor', T), ('volcano_top', T), ('volcano_face', T), ('volcano_edges', T), ('volcano_props', T)],
               [('volcano_battle', 0), ('volcano_shafts', 0), ('volcano_fog', 0), ('volcano_vignette', 0)],
               extra=f"/** Floor frames with glowing lava veins (they light up the dark). */\nexport const VOLCANO_GLOW_FRAMES = {glow_frames};")
print('wrote volcano art,', len(glow_frames), 'glowing floor tiles')
