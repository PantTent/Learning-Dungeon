"""Area 3: Emberpeak Volcano - basalt and lava tiles, fire creatures, Pyraxa the Lava Dragon.
Also one new monster for each older area (Cave Troll, Thistle Fox)."""
import math
from draw import Canvas
import src_tiles, src_creatures, src_forest
SPRITES = {}


def rows_of(spec):
    return spec['rows'] if isinstance(spec, dict) else spec


def recolor(rows, m):
    return [''.join(m.get(c, c) for c in r) for r in rows]


# ---------------------------------------------------------------- tiles

def basalt():
    return src_tiles.flagstones(17, [(3, 4), (11, 3), (6, 10), (14, 12), (1, 14), (9, 15.5)], 'η', 'ζ', 'θ', 'η', 'θ', 'ζ', 12)


SPRITES['tile_basalt'] = {'outline': False, 'rows': [''.join(r) for r in basalt()]}


def basalt_lava():
    g = basalt()
    # Some cracks glow with lava (hottest in the middle of the tile).
    for y in range(16):
        for x in range(16):
            if g[y][x] == 'ζ':
                d = math.hypot(x - 8, y - 8)
                g[y][x] = 'β' if d < 1.8 else 'γ' if d < 3.6 else 'δ' if d < 5.5 else 'ε' if d < 7 else 'ζ'
            elif g[y][x] in 'θ' and math.hypot(x - 8, y - 8) < 3:
                g[y][x] = 'ε'
    return g


SPRITES['tile_basalt_lava'] = {'outline': False, 'rows': [''.join(r) for r in basalt_lava()]}

WALL_MAP = {'5': 'ι', '6': 'κ', '4': 'θ', '1': 'ζ', '8': 'λ', '3': 'η', '0': 'ζ', '2': 'η'}
wall = recolor(rows_of(src_tiles.SPRITES['tile_wall']), WALL_MAP)
# A drip of lava running down the stones.
wall = [r[:11] + ('γ' if y < 9 else 'δ' if y < 12 else r[11]) + r[12:] for y, r in enumerate(wall)]
wall[9] = wall[9][:10] + 'δβδ' + wall[9][13:]
SPRITES['tile_basalt_wall'] = {'outline': False, 'rows': wall}

top = recolor(rows_of(src_tiles.SPRITES['tile_wall_top']), {'1': 'ζ', '0': 'ζ', '2': 'η', '3': 'θ'})
top = [list(r) for r in top]
for (x, y) in ((3, 9), (12, 3), (8, 13)):
    top[y][x] = 'δ'
top[9][4] = 'ε'
SPRITES['tile_basalt_top'] = {'outline': False, 'rows': [''.join(r) for r in top]}

exit_ = recolor(rows_of(src_tiles.SPRITES['tile_stairs_down']), {**WALL_MAP, '0': 'ϑ', '1': 'ε', '8': 'γ'})
SPRITES['tile_volcano_exit'] = {'outline': False, 'rows': exit_}

GATE_MAP = {'p': 'ι', 'O': 'θ', 'o': 'η', 'P': 'ζ', '5': 'ι', '6': 'κ', '8': 'λ', '4': 'θ', '3': 'η',
            'Y': 'β', 'y': 'γ', 'U': 'δ', 'G': 'γ', 'n': 'δ'}
SPRITES['tile_volcano_gate'] = {'outline': False, 'rows': recolor(rows_of(src_tiles.SPRITES['tile_door']), GATE_MAP)}

SPRITES['tile_brazier'] = {'outline': False, 'rows': recolor(rows_of(src_tiles.SPRITES['tile_torch']),
                                                         {'n': 'θ', 'G': 'κ', 'g': 'ι', 'p': 'ι', 'O': 'θ', 'o': 'η', 'P': 'ζ'})}

SPRITES['deco_lava_pool'] = {'outline': False, 'rows': [
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    ".....εεεεε......",
    "...εδγγγγδε.....",
    "..εδγββββγδε....",
    "..εγβααββγδε....",
    "..εδγββγγδε.....",
    "...εεδδδεε......",
    "................",
    "................",
    "................",
    "................",
]}

SPRITES['deco_obsidian'] = [
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    ".......ζ........",
    "......ζθζ...ζ...",
    "......ζλθ..ζθ...",
    "..ζ...ζλθζ.ζλζ..",
    ".ζθζ..ζκθθζλθ...",
    ".ζλθζ.ζκιθζκθ...",
    "..ηηηηηηηηηηηη..",
    "................",
    "................",
]

SPRITES['deco_ember_rock'] = [
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    ".....θθθ........",
    "...θικιθθ.......",
    "..θιδγιθθη......",
    "..ηθθδθθηη......",
    "................",
    "................",
]

# ---------------------------------------------------------------- monsters

SPRITES['enemy_magmaslime'] = recolor(rows_of(src_creatures.SPRITES['enemy_slime']),
                                      {'E': 'γ', 'e': 'δ', 'f': 'β', 'F': 'ε', 'H': 'α'})
pixie = rows_of(src_forest.SPRITES['enemy_pixie'])
SPRITES['enemy_firesprite'] = recolor(pixie, {'A': 'β', 'a': 'γ', 'i': 'δ', 'q': 'γ', 'I': 'ε', '+': 'δ', '=': 'ε',
                                              'S': 'β', 's': 'γ', 'r': 'δ', 'u': 'γ', 'Y': 'β'})
wolf = rows_of(src_creatures.SPRITES['enemy_wolf'])
SPRITES['enemy_cinderhound'] = recolor(wolf, {'G': 'ι', 'g': 'θ', 'n': 'ζ', 'W': 'γ', 'k': 'β'})
gob = recolor(rows_of(src_creatures.SPRITES['enemy_goblin']), {'E': 'T', 'e': 't', 'f': 'q'})
gob[2] = ".....yYYy......."
gob[3] = "....yYuYYy......"
SPRITES['enemy_kobold'] = gob
SPRITES['enemy_lavagolem'] = recolor(rows_of(src_forest.SPRITES['enemy_mossgolem']),
                                     {'5': 'θ', '6': 'ι', '8': 'κ', '4': 'η', '9': 'δ', 'Z': 'γ', 'X': 'ε', 'f': 'β', 'e': 'δ',
                                      'G': 'ε', 'a': 'β', 'A': 'α', 'i': 'α', 'u': 'β'})

SPRITES['enemy_salamander'] = [
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "............δδ..",
    "...........δγγδ.",
    ".β........δγkγγδ",
    "βαβ.δδδδδδγγγγβδ",
    ".γδδγγγβγγβγγδ..",
    "..δγγβγγγβγγδ...",
    "...δδεδδδδεδδ...",
    "..εε..εε.εε..εε.",
    "................",
    "................",
]

SPRITES['enemy_cindercrab'] = [
    "................",
    "................",
    "................",
    ".εδ..........δε.",
    ".δγδ........δγδ.",
    ".εδε........εδε.",
    "..ε..k....k..ε..",
    "..ε..θ....θ..ε..",
    "...ηθιιιιιιθη...",
    "..ηθιγθιιθγιθη..",
    ".ηθιθββθθββθιθη.",
    ".ηθγθθιιιιθθγθη.",
    "..ηηθθθθθθθθηη..",
    ".η.η.η....η.η.η.",
    "................",
    "................",
]

SPRITES['enemy_troll'] = [
    "................",
    "......9999......",
    ".....9ZZZZ9.....",
    "....9ZZkZZk9....",
    "....9ZZZZZZ9.oO.",
    "....9ZNZZNZ9.oO.",
    "...999ZZZZ999.O.",
    "..9ZZ9999999Z9O.",
    ".9ZZ9ZZZZZZ9ZZO.",
    ".9Z99ZZZZZZ99Z9.",
    ".99.9oooooo9.9..",
    "....9OOpOOO9....",
    "....9OOOOOO9....",
    "....99X..X99....",
    "...999X..X999...",
    "................",
]

SPRITES['enemy_fox'] = [
    "................",
    "................",
    "................",
    "................",
    "...........7..7.",
    "..........77.77.",
    ".........777777.",
    ".........77k77NN",
    ".77.....T7777NNk",
    "7NN7...T777777N.",
    "7NN77TT7777777..",
    ".7777777777777..",
    "...T77777777T...",
    "...T.T....T.T...",
    "..PP.PP..PP.PP..",
    "................",
]

# ---------------------------------------------------------------- boss


def fill_poly(c, pts, col):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        for x in range(int(min(xs)), int(max(xs)) + 1):
            inside = False
            for i in range(len(pts)):
                (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
                if (y0 > y + 0.5) != (y1 > y + 0.5) and x + 0.5 < x0 + (y + 0.5 - y0) * (x1 - x0) / (y1 - y0):
                    inside = not inside
            if inside:
                c.put(x, y, col)


def dragon():
    c = Canvas(32, 32)
    # Back wing: a big bat-like membrane with ribs.
    fill_poly(c, [(15, 14), (3, 2), (7, 3), (9, 1), (13, 5), (16, 3), (19, 13)], 'ε')
    for (x, y) in ((3, 2), (9, 1), (16, 3)):
        c.line(15, 13, x, y, 'δ')
    # Tail curling to the left, with a flame tip.
    c.line(8, 23, 3, 26, 'δ', thick=2)
    c.line(3, 26, 1, 29, 'δ', thick=2)
    for (x, y, col) in ((0, 29, 'γ'), (1, 30, 'β'), (0, 30, 'γ'), (1, 31, 'γ'), (2, 30, 'α')):
        c.put(x, y, col)
    # Legs.
    c.rect(9, 24, 12, 29, 'ε'); c.rect(18, 25, 21, 29, 'ε')
    for x in (9, 11, 18, 20):
        c.put(x, 30, 'λ'); c.put(x + 1, 30, 'κ')
    # Body and glowing belly.
    c.ellipse(14, 21, 8.5, 6.2, ['γ', 'δ', 'δ', 'ε', 'ϑ'])
    c.ellipse(17, 23, 4.2, 4.0, ['α', 'β', 'β', 'γ'], mask=lambda x, y: y > 19)
    for y in (21, 23, 25):
        for x in range(15, 21):
            if c.get(x, y) in 'αβ':
                c.put(x, y, 'γ')
    # Neck and head.
    c.line(19, 18, 23, 11, 'δ', thick=3)
    c.line(20, 18, 24, 12, 'γ')
    c.ellipse(25, 9, 4.2, 3.2, ['γ', 'δ', 'δ', 'ε'])
    c.rect(27, 9, 30, 11, 'δ')
    c.line(27, 9, 30, 9, 'γ')
    c.put(30, 10, 'ϑ')
    c.put(29, 12, 'N'); c.put(27, 12, 'N')
    c.put(25, 8, 'β'); c.put(26, 8, 'k')
    # Horns and back spikes.
    c.line(23, 6, 20, 2, 'λ'); c.line(24, 6, 22, 3, 'κ')
    c.line(26, 6, 27, 3, 'λ')
    for (x, y) in ((7, 16), (10, 15), (13, 14), (17, 15)):
        c.put(x, y, 'κ'); c.put(x, y - 1, 'λ')
    # Front wing (small, over the body).
    fill_poly(c, [(13, 17), (6, 12), (8, 12), (10, 10), (14, 14)], 'δ')
    c.line(13, 17, 10, 10, 'ε')
    # Fire in its mouth.
    c.put(31, 11, 'β'); c.put(31, 10, 'γ')
    return c.rows()


SPRITES['boss_dragon'] = dragon()
