"""Spell effects for battles: animated sprite sheets in a "16/32-bit" style.

The heroes and monsters stay 8-bit (16x16 drawn at 6x). Spells are drawn at
twice that pixel density (shown at 3x), with more colours and soft glow, so
they pop. Every effect is generated here from shapes and colour ramps.

Run:  python3 tools/art/gen_fx.py   ->  src/art/fx/*.png and src/art/fx/sheets.ts
"""
import math, os, random
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'art', 'fx')

def hx(c, a=255):
    c = c.lstrip('#')
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)

# Colour ramps, hottest/lightest first.
PAL = {
    'fire':   ['#ffffff', '#fff6b0', '#ffd040', '#ff9a20', '#f05a1a', '#b02a18', '#5a1a14'],
    'fel':    ['#ffffff', '#eaffb0', '#a8ff4a', '#5ae02a', '#2aa830', '#156a2a', '#0c3a1e'],
    'frost':  ['#ffffff', '#e6faff', '#b8ecff', '#7ad0ff', '#3e9ce8', '#2464b8', '#163a7a'],
    'arcane': ['#ffffff', '#f6dcff', '#e0a0ff', '#c060ff', '#9a3ae8', '#6a22b0', '#3c146e'],
    'shadow': ['#f0d8ff', '#c08aff', '#8a4ad8', '#5a2a9a', '#3a1a6a', '#241242', '#120a22'],
    'holy':   ['#ffffff', '#fffbe0', '#fff0a0', '#ffd84a', '#f0b020', '#c07a10', '#7a4a10'],
    'nature': ['#ffffff', '#eaffc8', '#b8f07a', '#7ad04a', '#4aa838', '#2a7a2e', '#164a22'],
    'lightning': ['#ffffff', '#f0faff', '#c8ecff', '#8ad0ff', '#4a9aff', '#2a5ad8', '#1a2a8a'],
    'smoke':  ['#c8c0d0', '#9a90a8', '#6e6480', '#4a4258', '#2e2838'],
    'heal':   ['#ffffff', '#f4ffd0', '#c8ff8a', '#7aee6a', '#3ac85a', '#1e8a46', '#10502e'],
    'white':  ['#ffffff', '#ffffff', '#e8e8f0', '#c8c8d8', '#a0a0b8', '#7a7a94', '#50506a'],
    'rock':   ['#a89a8a', '#857464', '#625244', '#40342c', '#2a221c'],
}

def ease_out(t):
    return 1 - (1 - t) ** 3

class Frame:
    """One frame with a colour index buffer and alpha, turned into an image at the end."""
    def __init__(self, size):
        self.size = size
        self.img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        self.px = self.img.load()

    def put(self, x, y, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.size and 0 <= y < self.size:
            if c[3] >= 255 or self.px[x, y][3] == 0:
                self.px[x, y] = c
            else:
                o = self.px[x, y]
                a = c[3] / 255
                self.px[x, y] = tuple(round(o[i] * (1 - a) + c[i] * a) for i in range(3)) + (max(o[3], c[3]),)

    def fat(self, x, y, c, r=1):
        """A 2x2 (r=1) or bigger dot, for lines that read at game size."""
        for dy in range(r + 1):
            for dx in range(r + 1):
                self.put(x + dx - r / 2, y + dy - r / 2, c)

    def field(self, fn):
        """fn(x, y) -> rgba or None, for every pixel (writes over)."""
        for y in range(self.size):
            for x in range(self.size):
                c = fn(x + 0.5, y + 0.5)
                if c:
                    self.put(x, y, c)

def ramp_pick(ramp, v, alpha=255):
    """v 0..1: 0 = hottest colour."""
    i = min(len(ramp) - 1, max(0, int(v * len(ramp))))
    return hx(ramp[i], alpha)

def q_alpha(a):
    """Pixel-art alpha: a few clear steps only."""
    if a < 0.12:
        return 0
    if a < 0.4:
        return 110
    if a < 0.7:
        return 190
    return 255

# ---------------------------------------------------------------- shapes

def blob_field(cx, cy, r, wobble, seed, lobes=7):
    """A lumpy circle: returns heat 0..1 at (x, y) (1 = centre)."""
    rnd = random.Random(seed)
    amp = [rnd.uniform(0.6, 1.0) * wobble for _ in range(lobes)]
    ph = [rnd.uniform(0, math.tau) for _ in range(lobes)]
    def heat(x, y):
        dx, dy = x - cx, y - cy
        d = math.hypot(dx, dy)
        a = math.atan2(dy, dx)
        rr = r * (1 + sum(amp[k] * math.sin(a * (k + 2) + ph[k]) for k in range(3)) / 3)
        return max(0.0, 1 - d / max(0.5, rr))
    return heat

def fireball(size, pal, phase, seed=1):
    """A flying fireball pointing right, with a flickering tail."""
    f = Frame(size)
    ramp = PAL[pal]
    hx_, hy = size * 0.66, size * 0.5
    R = size * 0.2
    rnd = random.Random(seed * 31 + phase)
    parts = [(hx_, hy, R * 1.25, 1.0)]
    for k in range(1, 6):
        t = k / 6
        parts.append((hx_ - t * size * 0.55, hy + math.sin(phase * 1.7 + k * 1.3) * size * 0.06 * t, R * (1.15 - t * 0.85), 1 - t * 0.7))
    heats = [blob_field(x, y, r, 0.18, seed * 7 + phase * 3 + i, 5) for i, (x, y, r, _) in enumerate(parts)]
    def fn(x, y):
        h = 0.0
        for (px, py, r, w), hf in zip(parts, heats):
            h = max(h, hf(x, y) * w)
        if h <= 0:
            return None
        # Hottest at the head's front.
        front = max(0, 1 - math.hypot(x - (hx_ + R * 0.3), y - hy) / (R * 1.1))
        v = 1 - min(1, h * 1.25 + front * 0.6)
        return ramp_pick(ramp, v, 255 if h > 0.18 else 160)
    f.field(fn)
    for _ in range(4):
        f.put(hx_ - rnd.uniform(0.3, 0.8) * size * 0.7, hy + rnd.uniform(-1, 1) * size * 0.22, hx(ramp[rnd.choice([1, 2, 3])]))
    return f.img

def orb(size, pal, phase, seed=1, star=True):
    """A round magic orb with a turning ring of little stars, pointing right with a short trail."""
    f = Frame(size)
    ramp = PAL[pal]
    cx, cy, R = size * 0.6, size * 0.5, size * 0.2
    def fn(x, y):
        d = math.hypot(x - cx, y - cy) / R
        if d < 1:
            v = d * 0.75 + (0.1 if (x - cx) > 0 else 0)
            return ramp_pick(ramp, max(0, v - 0.1))
        if d < 1.7:
            return hx(ramp[3], q_alpha((1.7 - d) / 0.7 * 0.6))
        # Trail behind.
        if x < cx and abs(y - cy) < R * (1 - (cx - x) / (size * 0.6)) * 0.9:
            t = (cx - x) / (size * 0.6)
            return hx(ramp[2 + int(t * 3)], q_alpha(0.75 - t))
        return None
    f.field(fn)
    if star:
        for k in range(4):
            a = phase * 0.6 + k * math.tau / 4
            sx, sy = cx + math.cos(a) * R * 1.6, cy + math.sin(a) * R * 1.0
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                f.put(sx + dx, sy + dy, hx(ramp[0] if (dx, dy) == (0, 0) else ramp[2]))
    # Shine.
    f.put(cx - R * 0.35, cy - R * 0.4, hx('#ffffff'))
    f.put(cx - R * 0.35 + 1, cy - R * 0.4, hx('#ffffff'))
    return f.img

def shard(size, pal, phase):
    """An ice shard pointing right, glinting."""
    f = Frame(size)
    ramp = PAL[pal]
    cx, cy = size * 0.55, size * 0.5
    L, W = size * 0.42, size * 0.17
    def fn(x, y):
        u = (x - cx) / L
        if -1 <= u <= 1:
            half = W * (1 - abs(u)) if u > 0 else W * (1 - abs(u) * 0.55)
            dy = y - cy
            if abs(dy) <= half:
                top = dy < 0
                edge = abs(dy) > half - 1.2
                if edge:
                    return hx(ramp[0] if top else ramp[4])
                return hx(ramp[1 if top else 3])
        # Frost trail.
        if x < cx - L * 0.6 and abs(y - cy) < 2 and (int(x) + phase) % 3 == 0:
            return hx(ramp[2], 190)
        return None
    f.field(fn)
    glint = int(cx - L * 0.5 + (phase % 2) * L * 0.8)
    for dy in (-1, 0, 1):
        f.put(glint, cy + dy - 1, hx('#ffffff'))
    return f.img

def leaf_bolt(size, phase):
    """A spinning thorny seed / leaf for nature spells."""
    f = Frame(size)
    ramp = PAL['nature']
    cx, cy = size * 0.55, size * 0.5
    a0 = phase * math.pi / 4
    for k in range(2):
        a = a0 + k * math.pi
        for t in range(1, int(size * 0.3)):
            w = math.sin(t / (size * 0.3) * math.pi) * size * 0.08
            for s in range(-int(w), int(w) + 1):
                x = cx + math.cos(a) * t - math.sin(a) * s
                y = cy + math.sin(a) * t + math.cos(a) * s
                f.put(x, y, hx(ramp[2 if s < 0 else 4]))
            f.put(cx + math.cos(a) * t, cy + math.sin(a) * t, hx(ramp[1]))
    for t in range(int(size * 0.45)):
        if t % 2 == 0:
            f.put(cx - t - size * 0.1, cy + math.sin(t * 0.7 + phase) * 1.5, hx(ramp[3], 190))
    return f.img

# ---------------------------------------------------------------- bursts

def explosion(size, pal, n, seed=3, smoke=True):
    """Flash, a growing fireball with lumpy edges, then rings of flame and smoke."""
    frames = []
    ramp = PAL[pal]
    rnd = random.Random(seed)
    c = size / 2
    sparks = [(rnd.uniform(0, math.tau), rnd.uniform(0.5, 1.0)) for _ in range(14)]
    puffs = [(rnd.uniform(0, math.tau), rnd.uniform(0.45, 0.8), rnd.uniform(0.07, 0.12)) for _ in range(6)]
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size)
        if i == 0:
            # White-hot flash with four rays.
            def fn0(x, y):
                d = math.hypot(x - c, y - c)
                if d < size * 0.12:
                    return hx(ramp[0])
                if (abs(x - c) < 1.5 or abs(y - c) < 1.5) and d < size * 0.32:
                    return hx(ramp[1], 220)
                if d < size * 0.2:
                    return hx(ramp[2], 160)
                return None
            f.field(fn0)
            frames.append(f.img)
            continue
        R = size * 0.42 * ease_out(min(1, t * 1.6))
        heat = blob_field(c, c, R, 0.22, seed * 11 + i, 7)
        hollow = max(0, (t - 0.45) / 0.55)           # the middle burns out
        def fn(x, y):
            h = heat(x, y)
            if h <= 0:
                return None
            if hollow and h > 1 - hollow * 0.9:
                # Burnt-out middle: smoke.
                if not smoke:
                    return None
                a = q_alpha((1 - hollow) * 1.1)
                return hx(PAL['smoke'][min(4, 2 + int(hollow * 2))], a) if a else None
            temp = (1 - h) * 0.7 + t * 0.55             # cooler at the edge and over time
            a = 255 if t < 0.7 else q_alpha((1 - t) / 0.3 * 0.9)
            return ramp_pick(ramp, min(0.999, temp), a) if a else None
        f.field(fn)
        # Rising smoke puffs late on.
        if smoke and t > 0.5:
            for (a, dist, pr) in puffs:
                px = c + math.cos(a) * R * dist
                py = c + math.sin(a) * R * dist - (t - 0.5) * size * 0.25
                rr = size * pr * (0.7 + t * 0.5)
                al = q_alpha((1 - t) * 1.3)
                if not al:
                    continue
                for yy in range(int(py - rr), int(py + rr) + 1):
                    for xx in range(int(px - rr), int(px + rr) + 1):
                        if math.hypot(xx - px, yy - py) < rr:
                            sh = 2 if (xx - px) + (yy - py) < 0 else 3
                            f.put(xx, yy, hx(PAL['smoke'][sh], al))
        # Sparks flying out.
        for (a, sp) in sparks:
            dist = size * 0.48 * ease_out(t) * sp + size * 0.06
            if t < 0.85:
                x, y = c + math.cos(a) * dist, c + math.sin(a) * dist + t * t * size * 0.1
                f.put(x, y, hx(ramp[1]))
                f.put(x - math.cos(a), y - math.sin(a), hx(ramp[3], 190))
        frames.append(f.img)
    return frames

def shatter(size, pal, n, seed=5):
    """Ice: a flash, shards flying outward, a frost ring and glittering crystals."""
    frames = []
    ramp = PAL[pal]
    rnd = random.Random(seed)
    c = size / 2
    shards = [(k / 9 * math.tau + rnd.uniform(-0.2, 0.2), rnd.uniform(0.7, 1.0), rnd.uniform(0.13, 0.2) * size) for k in range(9)]
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size)
        # Frost ring.
        rr = size * 0.45 * ease_out(t)
        ra = q_alpha(1 - t)
        if ra:
            for k in range(int(rr * 7)):
                a = k / (rr * 7) * math.tau
                f.fat(c + math.cos(a) * rr, c + math.sin(a) * rr * 0.85, hx(ramp[2], ra))
        # A cluster of ice crystals pops up in the middle, then breaks apart.
        if 0 < t < 0.5:
            grow = math.sin(t / 0.5 * math.pi)
            for k in range(6):
                a = k / 6 * math.tau + 0.3
                ln = size * 0.22 * grow * (1 if k % 2 else 0.7)
                for s2 in range(int(ln)):
                    w2 = 3 * (1 - s2 / max(1, ln))
                    for o in range(-int(w2), int(w2) + 1):
                        col = ramp[1] if o < 0 else ramp[3]
                        f.put(c + math.cos(a) * s2 - math.sin(a) * o, c + math.sin(a) * s2 + math.cos(a) * o, hx(col))
        # Bright core early.
        if t < 0.4:
            cr = size * 0.16 * (1 - t / 0.4)
            f.field(lambda x, y: hx(ramp[0 if math.hypot(x - c, y - c) < cr * 0.5 else 1]) if math.hypot(x - c, y - c) < cr else None)
        # Shards.
        for (a, sp, ln) in shards:
            dist = size * 0.42 * ease_out(t) * sp
            if t > 0.92:
                continue
            x0, y0 = c + math.cos(a) * dist, c + math.sin(a) * dist
            L = ln * (1 - t * 0.5)
            for s in range(int(L)):
                w = 2.6 * (1 - s / L) + 0.4
                for o in (-2, -1, 0, 1, 2):
                    if abs(o) <= w:
                        col = ramp[0] if o < 0 else ramp[2] if o == 0 else ramp[4]
                        f.put(x0 + math.cos(a) * s - math.sin(a) * o, y0 + math.sin(a) * s + math.cos(a) * o, hx(col))
        # Glitter.
        for k in range(6):
            if (k + i) % 2 == 0 and t > 0.25:
                a = rnd.uniform(0, math.tau)
                d = rnd.uniform(0.1, 0.4) * size
                x, y = c + math.cos(a) * d, c + math.sin(a) * d
                for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    f.put(x + dx, y + dy, hx(ramp[0] if (dx, dy) == (0, 0) else ramp[2], 255 if t < 0.8 else 190))
        frames.append(f.img)
    return frames

def rune_circle(size, pal, n, spokes=8, seed=7):
    """Arcane / holy: a magic circle that spins open, with a star burst."""
    frames = []
    ramp = PAL[pal]
    c = size / 2
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size)
        R = size * 0.42 * ease_out(min(1, t * 1.4))
        a_out = q_alpha(1.2 - t)
        spin = t * 1.2
        if t < 0.65:
            inner = R * 0.78
            gl = q_alpha(0.5 - t * 0.6)
            if gl:
                f.field(lambda x, y: hx(ramp[4], gl) if math.hypot(x - c, y - c) < inner else None)
        if a_out:
            for ring, w in ((R, ramp[2]), (R * 0.78, ramp[3])):
                steps = max(8, int(ring * 7))
                for k in range(steps):
                    a = k / steps * math.tau
                    f.fat(c + math.cos(a) * ring, c + math.sin(a) * ring, hx(w, a_out))
            # Runes between the two rings.
            for k in range(spokes):
                a = spin + k / spokes * math.tau
                rx, ry = c + math.cos(a) * R * 0.89, c + math.sin(a) * R * 0.89
                for dx, dy in ((0, 0), (1, 1), (-1, 1), (0, -1)) if k % 2 else ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    f.put(rx + dx, ry + dy, hx(ramp[1], a_out))
        # Star burst in the middle.
        if t < 0.75:
            sr = size * (0.12 + 0.18 * ease_out(t / 0.75))
            for k in range(8):
                a = -spin + k / 8 * math.tau
                ln = sr * (1.0 if k % 2 == 0 else 0.55)
                for s in range(int(ln)):
                    col = ramp[0] if s < ln * 0.4 else ramp[1] if s < ln * 0.7 else ramp[3]
                    f.fat(c + math.cos(a) * s, c + math.sin(a) * s, hx(col, 255 if t < 0.5 else 190))
            cr = size * 0.09 * (1 - t / 0.75)
            f.field(lambda x, y: hx(ramp[0]) if math.hypot(x - c, y - c) < cr else None)
        frames.append(f.img)
    return frames

def sparks(size, pal, n, seed=9):
    """Lightning impact: a white-blue core and jagged arcs that branch outward."""
    frames = []
    ramp = PAL[pal]
    c = size / 2
    for i in range(n):
        t = i / (n - 1)
        rnd = random.Random(seed * 13 + i)
        f = Frame(size)
        if t < 0.7:
            cr = size * 0.12 * (1 - t)
            f.field(lambda x, y: (hx(ramp[0]) if math.hypot(x - c, y - c) < cr * 0.6 else hx(ramp[2], 220)) if math.hypot(x - c, y - c) < cr else None)
        arcs = 6 if t < 0.6 else 3
        for k in range(arcs):
            a = rnd.uniform(0, math.tau)
            x, y = c, c
            reach = size * 0.45 * (0.5 + 0.5 * ease_out(min(1, t * 2)))
            steps = 6
            for s in range(steps):
                nx = x + math.cos(a) * reach / steps + rnd.uniform(-2.5, 2.5)
                ny = y + math.sin(a) * reach / steps + rnd.uniform(-2.5, 2.5)
                L = int(math.hypot(nx - x, ny - y)) + 1
                for q in range(L + 1):
                    px, py = x + (nx - x) * q / L, y + (ny - y) * q / L
                    f.fat(px - 1, py - 1, hx(ramp[4], 110), 3)
                    f.fat(px, py, hx(ramp[0] if t < 0.5 else ramp[2]))
                x, y = nx, ny
                if s == 3 and rnd.random() < 0.5:
                    a += rnd.choice([-0.8, 0.8])
        frames.append(f.img)
    return frames

def tendrils(size, pal, n, seed=11):
    """Shadow: a dark orb that bursts into curling wisps."""
    frames = []
    ramp = PAL[pal]
    rnd = random.Random(seed)
    c = size / 2
    wisps = [(k / 7 * math.tau + rnd.uniform(-0.3, 0.3), rnd.choice([-1, 1]), rnd.uniform(0.7, 1.0)) for k in range(7)]
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size)
        if t < 0.5:
            cr = size * (0.1 + 0.18 * math.sin(t / 0.5 * math.pi))
            def fn(x, y):
                d = math.hypot(x - c, y - c) / max(0.5, cr)
                if d < 1:
                    return hx(ramp[6 if d < 0.6 else 4])
                if d < 1.25:
                    return hx(ramp[1])
                return None
            f.field(fn)
        for (a, turn, sp) in wisps:
            ln = size * 0.46 * ease_out(min(1, t * 1.5)) * sp
            al = q_alpha(1.25 - t)
            if not al:
                continue
            for s in range(int(ln)):
                u = s / max(1, ln)
                aa = a + turn * u * 1.6
                r = size * 0.08 + s
                x, y = c + math.cos(aa) * r, c + math.sin(aa) * r
                w = max(0, int(2.4 * (1 - u)))
                for o in range(-w, w + 1):
                    col = ramp[1] if o == -w else ramp[3] if o < w else ramp[5]
                    f.put(x - math.sin(aa) * o, y + math.cos(aa) * o, hx(col, al))
        frames.append(f.img)
    return frames

def leaves(size, n, seed=13):
    """Nature: leaves and thorns bursting outward, spinning."""
    frames = []
    ramp = PAL['nature']
    rnd = random.Random(seed)
    c = size / 2
    items = [(rnd.uniform(0, math.tau), rnd.uniform(0.6, 1.0), rnd.uniform(0, math.tau), k % 3 == 0) for k in range(12)]
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size)
        if t < 0.35:
            cr = size * 0.14 * (1 - t / 0.35)
            f.field(lambda x, y: hx(ramp[0 if math.hypot(x - c, y - c) < cr * 0.5 else 2]) if math.hypot(x - c, y - c) < cr else None)
        for (a, sp, rot, thorn) in items:
            d = size * 0.44 * ease_out(t) * sp
            x0, y0 = c + math.cos(a) * d, c + math.sin(a) * d + t * t * size * 0.08
            if t > 0.95:
                continue
            al = 255 if t < 0.7 else 190
            r = rot + t * 6
            k = max(1, size // 40)
            if thorn:
                for s in range(6 * k):
                    f.fat(x0 + math.cos(a) * s, y0 + math.sin(a) * s, hx(ramp[5 if s < 4 * k else 3], al))
            else:
                for s in range(-5 * k, 5 * k + 1):
                    w = int(2.6 * k * (1 - abs(s) / (6 * k)) + 0.5)
                    for o in range(-w, w + 1):
                        f.put(x0 + math.cos(r) * s - math.sin(r) * o, y0 + math.sin(r) * s + math.cos(r) * o, hx(ramp[2 if o < 0 else 4], al))
                    f.put(x0 + math.cos(r) * s, y0 + math.sin(r) * s, hx(ramp[1], al))
        frames.append(f.img)
    return frames

def slash_arc(size, n):
    """A white crescent smear (tinted in the game)."""
    frames = []
    ramp = PAL['white']
    c = size / 2
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size)
        sweep = math.pi * (0.35 + 0.75 * ease_out(min(1, t * 1.8)))
        thick = size * 0.12 * (1 - max(0, t - 0.4) / 0.6)
        R = size * 0.4
        a0 = -math.pi * 0.85
        for k in range(int(sweep * R * 2)):
            a = a0 + k / (R * 2)
            u = k / (sweep * R * 2)            # 0 tail .. 1 head
            w = thick * math.sin(u * math.pi * 0.9 + 0.15)
            for o in range(int(w) + 1):
                rr = R - o
                col = ramp[0] if o < w * 0.5 else ramp[2] if o < w * 0.8 else ramp[4]
                al = 255 if u > 0.3 else q_alpha(u / 0.3 + 0.2)
                if al:
                    f.put(c + math.cos(a) * rr, c + math.sin(a) * rr, hx(col, al))
        frames.append(f.img)
    return frames

def hit_spark(size, n):
    """A quick white impact star (tinted in the game)."""
    frames = []
    ramp = PAL['white']
    c = size / 2
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size)
        ln = size * (0.25 + 0.25 * ease_out(t))
        th = 2.2 * (1 - t)
        for k in range(8):
            a = k / 8 * math.tau + 0.2
            L = ln * (1 if k % 2 == 0 else 0.6)
            start = L * t * 0.6
            for s in range(int(start), int(L)):
                w = th * (1 - s / L)
                for o in (-1, 0, 1):
                    if abs(o) <= w:
                        f.put(c + math.cos(a) * s - math.sin(a) * o, c + math.sin(a) * s + math.cos(a) * o, hx(ramp[0 if o == 0 else 2]))
        if t < 0.5:
            cr = size * 0.12 * (1 - t * 2)
            f.field(lambda x, y: hx(ramp[0]) if math.hypot(x - c, y - c) < cr else None)
        frames.append(f.img)
    return frames

def heal_aura(size, n, seed=17):
    """Rising sparkles and little plus signs over a glowing ring."""
    frames = []
    ramp = PAL['heal']
    rnd = random.Random(seed)
    c = size / 2
    motes = [(rnd.uniform(0.15, 0.85) * size, rnd.uniform(0.55, 1.0), rnd.random() < 0.4, rnd.uniform(0, 0.4)) for _ in range(14)]
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size)
        # Ring at the feet.
        rr = size * 0.42 * ease_out(min(1, t * 2))
        al = q_alpha(1 - t)
        if al:
            for k in range(int(rr * 6) + 1):
                a = k / (rr * 6 + 1) * math.tau
                f.put(c + math.cos(a) * rr, size * 0.82 + math.sin(a) * rr * 0.28, hx(ramp[2], al))
        for (x, sp, plus, delay) in motes:
            u = (t - delay) / (1 - delay)
            if not 0 <= u <= 1:
                continue
            y = size * 0.85 - u * size * 0.75 * sp
            a = 255 if u < 0.7 else 190
            if plus:
                for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)):
                    f.put(x + dx, y + dy, hx(ramp[0] if (dx, dy) == (0, 0) else ramp[3], a))
            else:
                f.put(x, y, hx(ramp[0], a))
                f.put(x, y + 1, hx(ramp[2], a))
        frames.append(f.img)
    return frames

def meteor(size, n):
    """A flaming rock falling down-left (drawn pointing right, rotated in the game)."""
    frames = []
    for i in range(n):
        base = fireball(size, 'fire', i, seed=21)
        f = Frame(size)
        f.img = base
        f.px = base.load()
        cx, cy, R = size * 0.68, size * 0.5, size * 0.13
        rock = PAL['rock']
        for y in range(int(cy - R) - 1, int(cy + R) + 2):
            for x in range(int(cx - R) - 1, int(cx + R) + 2):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy) / R
                if d < 1:
                    v = d * 0.5 + (0.35 if (x - cx) + (y - cy) > 0 else 0)
                    f.put(x, y, ramp_pick(rock, v))
        frames.append(f.img)
    return frames

# ---------------------------------------------------------------- build

def sheet(frames):
    w, h = frames[0].size
    s = Image.new('RGBA', (w * len(frames), h), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        s.paste(fr, (i * w, 0))
    return s

def build():
    os.makedirs(OUT, exist_ok=True)
    sheets = {}   # key -> (frames, size, fps, loop)
    def add(key, frames, fps, loop=False):
        sheets[key] = (frames, frames[0].size[0], fps, loop)
    # Projectiles (point right; the game turns them toward the target).
    add('fx_fire_bolt', [fireball(32, 'fire', p) for p in range(4)], 14, True)
    add('fx_fel_bolt', [fireball(32, 'fel', p, seed=4) for p in range(4)], 14, True)
    add('fx_frost_bolt', [shard(32, 'frost', p) for p in range(2)], 10, True)
    add('fx_arcane_bolt', [orb(32, 'arcane', p) for p in range(4)], 14, True)
    add('fx_shadow_bolt', [orb(32, 'shadow', p, star=False) for p in range(4)], 14, True)
    add('fx_holy_bolt', [orb(32, 'holy', p) for p in range(4)], 14, True)
    add('fx_nature_bolt', [leaf_bolt(32, p) for p in range(4)], 16, True)
    add('fx_meteor', meteor(64, 4), 14, True)
    # Impacts.
    add('fx_fire_boom', explosion(64, 'fire', 9), 18)
    add('fx_fel_boom', explosion(64, 'fel', 9, seed=8), 18)
    add('fx_frost_boom', shatter(64, 'frost', 8), 16)
    add('fx_arcane_boom', rune_circle(64, 'arcane', 8), 16)
    add('fx_holy_boom', rune_circle(64, 'holy', 8, spokes=12, seed=3), 16)
    add('fx_lightning_boom', sparks(64, 'lightning', 7), 18)
    add('fx_shadow_boom', tendrils(64, 'shadow', 8), 16)
    add('fx_nature_boom', leaves(64, 8), 16)
    add('fx_slash', slash_arc(64, 6), 24)
    add('fx_hit', hit_spark(32, 5), 24)
    add('fx_heal', heal_aura(64, 10), 14)
    # Ultimates: the same kinds of burst, much bigger.
    add('fx_big_fire', explosion(128, 'fire', 11, seed=12), 16)
    add('fx_big_fel', explosion(128, 'fel', 11, seed=14), 16)
    add('fx_big_frost', shatter(128, 'frost', 10, seed=6), 15)
    add('fx_big_arcane', rune_circle(128, 'arcane', 10, spokes=12), 15)
    add('fx_big_holy', rune_circle(128, 'holy', 10, spokes=16, seed=4), 15)
    add('fx_big_lightning', sparks(128, 'lightning', 9, seed=10), 16)
    add('fx_big_shadow', tendrils(128, 'shadow', 10, seed=15), 15)
    add('fx_big_nature', leaves(128, 10, seed=16), 15)
    lines = [
        '// Generated by tools/art/gen_fx.py - spell effect sprite sheets.',
        '// Each sheet is one row of square frames.',
    ]
    entries = []
    for key, (frames, size, fps, loop) in sheets.items():
        name = key[3:]
        sheet(frames).save(os.path.join(OUT, f'{name}.png'), optimize=True)
        var = ''.join(p.capitalize() if i else p for i, p in enumerate(name.split('_')))
        lines.append(f"import {var} from './{name}.png';")
        entries.append(f"  {{ key: '{key}', url: {var}, size: {size}, frames: {len(frames)}, fps: {fps}, loop: {str(loop).lower()} }},")
    lines += ['', 'export interface FxSheet { key: string; url: string; size: number; frames: number; fps: number; loop: boolean }', '', 'export const FX_SHEETS: FxSheet[] = [', *entries, '];', '']
    open(os.path.join(OUT, 'sheets.ts'), 'w').write('\n'.join(lines))
    print('wrote', len(sheets), 'effect sheets')

if __name__ == '__main__':
    build()
