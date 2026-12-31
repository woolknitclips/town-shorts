# STORY SPINE (episode 043, mood: EXCITING) -- category: WEATHER (applause makes wind: claps push you forward)
# RULE: in this town, when people clap for you, the wind pushes you forward. Ripples: commuters get clapped down the
#   sidewalk (tie flapping, coffee steady); birthday kids wear seatbelts; "CLAP SAFELY" signs; the mayor walks (nobody claps).
# HERO: Vera, three-time Gale Cup champion (land-sailing carts down Main Street). WANT: a fourth straight cup and to stay
#   the self-made champ. FLAW: pride - she has never clapped for anyone ("clapping is glazing"), hands in her pockets.
# OTHER SIDE: Nico, nine, zero fans, a cardboard-box cart with a bedsheet sail (rocket ships). He wants to race once.
# STAKES: her streak and the story she tells about herself (that she did it alone).
# EXCITING: race day, the whole town clapping, 60 mph, past the bakery, under bus 7, past the walking mayor.
# THE TURN (8-11): at the last turn the air goes still - no lucky gust. On the lamppost: three years of chalk, GO VERA.
#   The gust was never aura; it was Nico at that lamppost, clapping alone every year. This year he's in the race, stuck
#   at the start line with nobody clapping for him.
# THE CHOICE (12-14): one push from her fourth cup, she takes her hands out of her pockets and claps for Nico - her
#   first clap ever. The town copies her, every clap goes to Nico, he blows past her and she stops one foot short (held beat).
# CHANGE (16): she claps for everyone now (the mailman gets blown down the block).
# PLANTS: (1) hands in pockets / never clapped (2-3) -> hands out, first clap (12). (2) the lucky gust at the last turn
#   (4, with little Nico clapping at the lamppost in the background) -> no gust, chalk, it was Nico (8-10).
#   (3) the mayor walks, nobody claps (1, 7) -> button: she claps for the mayor; he moved an inch (16).
#   (4) the bedsheet (5) -> "won by a bedsheet" (15).
# THEME (never said): nobody gets anywhere on their own wind.
# SETUP/JOKE: 0 S, 1 J, 2 S, 3 J, 4 J, 5 J, 6 S, 7 J, 8 S (turn), 9 S, 10 J/reveal, 11 S, 12 CHOICE, 13 J, 14 peak + held
#   beat, 15 J, 16 J button.
# TRENDS (Dec 2026 search): "glazing" (over-praising someone - here, clapping), "aura" / aura farming.
import math, sys, os
import numpy as np, cv2
import cairocffi as cairo
import yarn3d
import bscene, rbxcast                 # Blender backend + Roblox-style cast (patches the cast functions)
from yarn3d import Scene, rotm, W, H
from bscene import render_scene
from blocks import *
from blocks import FRONT_Z, BACK_Z, YARD_Z, LANES, ROAD_C
from r15 import avatar, town_life, WHITE, flowers, balloon, bench, car, bird, lamp, mailbox
import voxcast as vc
noob = avatar
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from knit import load_wav, boing, write_wav, finish, SR, pluck
yarn3d.RENDERER = 'block'
yarn3d.BLOOM = True

OUT = 'ep47'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, when people clap for you, the wind pushes you forward.',
         'Birthday kids wear seatbelts. The mayor walks.', "Vera's a three-time Gale Cup champ. Never clapped once.", 'Clapping is glazing, she says. Hands in pockets.',
         'A lucky gust saves her at the last turn. She calls it aura.',
         'Nico, nine, zero fans. His sail is a bedsheet.',
         'Race day. The town claps. Vera hits sixty.',
         'Past the bakery, under a bus, past the mayor. Walking.',
         'Last turn. The air goes still.',
         'On the lamppost, three years of chalk. Go Vera.',
         'That gust was Nico. Clapping alone.',
         'This year, he was stuck at the start.',
         'Vera took her hands out of her pockets. And clapped.',
         'The whole town copied her. Every clap went to Nico.',
         'He blew past her. She stopped one foot short.',
         'Nico won by a bedsheet.',
         'She claps for everyone now. The mayor moved an inch.']
N = len(LINES)
SPLIT = {0: 7, 1: 3, 2: 5, 3: 4, 4: 8, 5: 3, 6: 4, 7: 5, 8: 1, 9: 2, 10: 3, 12: 7, 13: 4, 14: 3, 16: 4}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.9) * FPS) / FPS
PAUSE = {14: 1.0}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
for _k, _v in PAUSE.items():
    D[_k] = round((D[_k] + _v) * FPS) / FPS


def word_times(i):
    s, e = VB[i]
    words = LINES[i].split()
    w = np.array([len(x) + 2 for x in words], float)
    cum = np.concatenate([[0], np.cumsum(w)]) / w.sum()
    dur = e - s
    return [(words[k], LEAD + dur * cum[k], LEAD + dur * cum[k + 1]) for k in range(len(words))]


WT = [word_times(i) for i in range(N)]


# ---------------------------------------------------------------- lip-sync (mouths follow the real voice)
def _mouth_env(i):
    d = load_wav(f'{OUT}/vo2/p{i}.wav')
    d = d[int(VB[i][0] * SR):]
    hop = SR // 100
    n = len(d) // hop
    e = np.sqrt(np.array([np.mean(d[k * hop:(k + 1) * hop] ** 2) for k in range(n)]) + 1e-9)
    e = np.convolve(e, np.ones(4) / 4, 'same')                       # ~40 ms smoothing
    ref = np.percentile(e, 92) + 1e-6
    return np.clip(e / ref, 0, 1) ** 0.8


MOUTH = [_mouth_env(i) for i in range(N)]


def lipsync(i, lt):
    """mouth opening 0..1 for line i at line-time lt (seconds from the start of the line's shots)."""
    k = (lt - LEAD) * 100
    m = MOUTH[i]
    if k < 0 or k >= len(m) - 1:
        return 0.0
    k0 = int(k); f = k - k0
    return float(m[k0] * (1 - f) + m[k0 + 1] * f)


def shot_off(i, part):
    if part == 0 or i not in SPLIT:
        return 0.0
    return round((WT[i][SPLIT[i]][1] - 0.05) * FPS) / FPS


def tk(t, ph=0.0, r=19):
    return abs(math.sin(t * r + ph))


SHIRTS = ['#1f8fff', '#ff4d4d', '#ffd23f', '#7d3cff', '#2ecc71', '#ff8fd1', '#ffffff', '#222222', '#ff8c1a', '#14b8a6']
HAIRS = ['#3b2414', '#6b4226', '#111111', '#e8c26a', '#c94d1a', '#9a9a9a', '#5a3a22']
JACKETS = [None, None, '#1c1c1e', '#3a6fb0', '#5a3d2b', '#2e7d32', None]
SKINS15 = [WHITE, WHITE, WHITE, '#f5cd8f', '#a8693f', '#6e4429', WHITE]
GOLD, GOLD2 = '#f5c518', '#e0a500'
ME = dict(skin=WHITE, shirt='#14b8a6', pants='#2b3f5c', hat='hair', hair='#6b4226')
WEN = dict(skin='#e2a873', shirt='#f4f4f2', jacket=None, pants='#5a6f8a', hat='beanie', hatcol='#ffffff', hair='#9a9a9a')
CHU = dict(skin=WHITE, shirt='#ffd23f', stripes=True, pants='#7d3cff', hat='bun', hair=['#ff3b3b', '#ff8c1a', '#ff3b3b'])
GRAN = dict(skin=WHITE, shirt='#a05ad6', pants='#6a5a8a', hat='long', hair='#e9e7e3', jacket='#d9c7f0', glasses=True)


def rperson(rng):
    return dict(skin=SKINS15[rng.integers(len(SKINS15))], shirt=SHIRTS[rng.integers(len(SHIRTS))],
                pants=['#2b3f5c', '#1f2a44', '#7a2a3a', '#3a3a3a', '#5a6f8a', '#22301c'][rng.integers(6)],
                hat=['hair', 'hair', 'bun', 'long', 'hair', 'cap', 'hair'][rng.integers(7)],
                hair=HAIRS[rng.integers(len(HAIRS))], hatcol=SHIRTS[rng.integers(len(SHIRTS))],
                jacket=JACKETS[rng.integers(len(JACKETS))], stripes=bool(rng.random() < 0.3))


def laugh(t, k=0, big=1.0):
    """kwargs for a person laughing hard"""
    return dict(mood='shock', lid=0.55, talk=0.5 + 0.4 * tk(t, k, 16), jump=abs(math.sin(t * 8 + k * 1.3)) * 0.12 * big,
                arm=0.35 + 0.15 * math.sin(t * 10 + k), arm2=2.2 + 0.4 * math.sin(t * 9 + k) if k % 2 else 0.4, hold=0.1,
                look=(0, 0.5))


# ---------------------------------------------------------------- labels (signs / bubbles drawn crisply in 2D)
def label(sc, pos, text, h=0.3, col=(1, 1, 1), kind='sign', outline=None):
    if not hasattr(sc, 'labels'):
        sc.labels = []
    sc.labels.append((pos, text, h, col, kind, outline))


def signboard(sc, c, hw, hh, col, text, tcol=(1, 1, 1), th=None, z_off=-0.035):
    sc.box(c, (hw, hh, 0.03), col, SMOOTH, round_=0.02)
    label(sc, (c[0], c[1], c[2] + z_off), text, th or hh * 1.1, tcol)



def face_off(head, s, yaw, d):
    return tuple(np.array(head) + rotm(yaw, 0, 0) @ np.array(d) * s)

def coin(sc, p, t=0.0, k=0, s=1.0, flat=False):
    if flat:
        sc.cyl(p, 0.085 * s, 0.014 * s, GOLD, PLASTIC, round_=0.01 * s, R=rotm(k, 0.15 * math.sin(k * 3), 0))
    else:
        sc.cyl(p, 0.09 * s, 0.016 * s, GOLD, PLASTIC, round_=0.012 * s, R=rotm(t * 7 + k, math.pi / 2, 0.3 * math.sin(k)))


def coin_rain(sc, t, n=30, xr=(-2, 2), zr=(-1, 1), top=4.0, seed=0, sp=2.4, s=1.0):
    rng = np.random.default_rng(seed)
    for k in range(n):
        x, z, v, ph = rng.uniform(*xr), rng.uniform(*zr), rng.uniform(0.8, 1.2) * sp, rng.uniform(0, top)
        y = top - ((t * v + ph) % top)
        coin(sc, (x + 0.05 * math.sin(t * 3 + k), y, z), t, k, s)


def coin_pile(sc, x, z, r=0.6, h=0.35, y=0.0, seed=0, n=10):
    sc.ell((x, y, z), (r, h, r * 0.8), GOLD2, PLASTIC)
    rng = np.random.default_rng(seed)
    for k in range(n):
        a, rr = rng.uniform(0, 2 * math.pi), rng.uniform(0, 0.85)
        px, pz = x + r * rr * math.cos(a), z + r * 0.8 * rr * math.sin(a)
        py = y + h * math.sqrt(max(0, 1 - rr * rr)) + 0.005
        coin(sc, (px, py, pz), 0, k + seed, 1.0, flat=True)


def phone(sc, p, yaw=0.0, s=1.0, tilt=0.5):
    R = rotm(yaw, -tilt, 0)
    sc.box(p, (0.07 * s, 0.13 * s, 0.012 * s), '#1c1c22', PLASTIC, round_=0.015 * s, R=R)
    off = R @ np.array([0, 0, -0.013 * s])
    sc.box(tuple(np.array(p) + off), (0.06 * s, 0.115 * s, 0.003 * s), '#9fe3ff', EMIT, round_=0.008 * s, R=R)


def confetti(sc, t, n=40, xr=(-2, 2), zr=(-1.5, 1.5), top=4.5, seed=3):
    rng = np.random.default_rng(seed)
    cols = ['#ff3b3b', '#ffd23f', '#3f7fe0', '#2ecc71', '#ff8fd1', '#ffffff']
    for k in range(n):
        x0, z0, sp, ph = rng.uniform(*xr), rng.uniform(*zr), rng.uniform(0.7, 1.3), rng.uniform(0, top)
        y = top - ((t * sp + ph) % top)
        sc.box((x0 + 0.15 * math.sin(t * 3 + k), y, z0), (0.05, 0.035, 0.006), cols[k % 6], SMOOTH, round_=0.005,
               R=rotm(t * 4 + k, k, t * 3))


# ---------------------------------------------------------------- crowds
def crowd(sc, t, seed, n=14, xr=(-6, 6), pets=0.5, near=-2.2, far=4.5, walking=True, look_at=None, mood=None, cheer=False,
          jump=False, avoid=None, gap=1.5, laughing=False):
    rng = np.random.default_rng(seed)
    lo = xr[0] - 2
    span = xr[1] - xr[0] + 4
    slots = max(1, int(span // gap))
    lane_sp = [rng.uniform(0.75, 1.0) if walking else 0.0, rng.uniform(0.75, 1.0) if walking else 0.0, 0.0]
    lane_dir = [1, -1, 1]
    yard_z = list(YARD_Z) + [7.0]
    used = [set(), set(), set()]
    for k in range(n):
        p = rperson(rng)
        lane = int(rng.integers(3))
        slot = int(rng.integers(slots))
        row = int(rng.integers(len(yard_z))) if lane == 2 else 0
        m = mood or ['smile', 'smile', 'flat', 'smug'][rng.integers(4)]
        petr, petc, pett = rng.random(), rng.integers(4), rng.random()
        key = (slot, row)
        if key in used[lane]:
            continue
        used[lane].add(key)
        z = [FRONT_Z, BACK_Z, yard_z[row]][lane]
        if z < near or z > far + 0.7:
            continue
        dirn, sp = lane_dir[lane], lane_sp[lane]
        x = (slot * gap + (row % 2) * gap / 2 + dirn * sp * t) % span + lo
        if avoid is not None and abs(x - avoid[0]) < avoid[1] and z < avoid[2]:
            continue
        lk = (dirn * 0.8, 0) if look_at is None else look_at
        arm = 2.5 + 0.4 * math.sin(t * 12 + k) if cheer else 0.08
        j = abs(math.sin(t * 6 + k * 1.7)) * 0.4 if jump else 0.0
        yaw = dirn * 0.5 if (sp > 0 and lane < 2) else 0.0
        y0 = 0.12 if lane < 2 else 0.0
        kw = dict(mood=m, talk=0.0, arm=arm, jump=j, look=lk)
        if laughing:
            kw = laugh(t, k)
        noob(sc, (x, y0, z), 0.8, yaw, walk=t * 8 * sp + k, swing=1.0 if sp > 0 else 0.0, **kw, **p)
        if petr < pets:
            px = x + dirn * 0.62
            if pett < 0.5:
                dog(sc, (px, y0, z - 0.3), 0.55, col=['#c98a4b', '#f2f2f2', '#3b2a20', '#d9b27c'][petc], t=t,
                    talk=tk(t, k) if laughing else 0.0)
            else:
                cat(sc, (px, y0, z - 0.3), 0.55, col=['#f4f1ec', '#ff9a3c', '#555555', '#e6d3b3'][petc], t=t)


def flank(sc, t, seed, xs, z=1.9, laughing=True, s=0.82, facing=0.0, fall=False):
    """townspeople standing at fixed spots (both sides of the main characters), facing the camera, reacting."""
    rng = np.random.default_rng(seed)
    for k, x in enumerate(xs):
        p = rperson(rng)
        yaw = facing * (-1 if x > 0 else 1)
        zz = z + (0.25 if k % 2 else 0.0)
        if fall and k % 2 == 0:
            sc.push((x, 0.2, zz - 0.3), rotm(0, -1.45, 0.4 * (1 if x > 0 else -1)), 1.0)
            noob(sc, (0, 0, 0), s, 0.0, **laugh(t, k, 0.0), **p)
            sc.pop()
            continue
        kw = laugh(t, k) if laughing else dict(mood='smile', arm=0.1, look=(-x * 0.3, 0))
        noob(sc, (x, 0.12, zz), s, yaw, **kw, **p)
        if k % 3 == 1:
            dog(sc, (x + 0.55, 0.12 + abs(math.sin(t * 9 + k)) * 0.2 * laughing, zz - 0.25), 0.5, t=t * 2,
                talk=tk(t, k) if laughing else 0.0, col=['#c98a4b', '#f2f2f2', '#3b2a20'][k % 3])


def cam(c, g, t, dur, push=0.15, shake=0.012, fov=50):
    c, g = np.array(c, float), np.array(g, float)
    k = push * (t / max(dur, 0.1))
    c = c + (g - c) * k
    j = shake * np.array([math.sin(t * 13.1), math.sin(t * 17.3), 0])
    return tuple(c + j), tuple(g + j * 0.5), fov


def swoop(c0, c1, g0, g1, t, dur, fov=50, shake=0.008):
    k = min(1, t / max(dur, 0.1)); k = k * k * (3 - 2 * k)
    c = np.array(c0, float) * (1 - k) + np.array(c1, float) * k
    g = np.array(g0, float) * (1 - k) + np.array(g1, float) * k
    j = shake * np.array([math.sin(t * 13.1), math.sin(t * 17.3), 0])
    return tuple(c + j), tuple(g + j * 0.5), fov


def zoom_in(t, dur, end_c, end_g, start_c=(-7, 40, -28), start_g=(0, -1, 6), fov=50, hold=0.12):
    k = max(0.0, (t / max(dur, 0.1) - hold) / (1 - hold))
    k = 1 - (1 - min(1, k)) ** 3
    c = np.array(start_c, float) * (1 - k) + np.array(end_c, float) * k
    g = np.array(start_g, float) * (1 - k) + np.array(end_g, float) * k
    return tuple(c), tuple(g), fov


def street(sc, t, seed, cars=True, kids=True):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=cars, kids=kids)


def room(sc, wall, floor, w=3.4, d=3.0):
    sc.box((0, -0.05, 0), (w + 1, 0.05, d + 3), floor, SMOOTH, round_=0.0)
    sc.box((0, 2.2, d), (w, 2.2, 0.1), wall, SMOOTH, round_=0.0)
    sc.box((w, 2.2, 0), (0.1, 2.2, d), wall, SMOOTH, round_=0.0)
    sc.box((-w, 2.2, 0), (0.1, 2.2, d), wall, SMOOTH, round_=0.0)
    sc.box((0, 0.1, d - 0.1), (w, 0.1, 0.02), '#ffffff', SMOOTH, round_=0.0)


def audience(sc, t, seed, laughing=True):
    rng = np.random.default_rng(seed)
    for k, (x, z) in enumerate(((-2.0, 0.4), (-2.6, -0.4), (2.0, 0.4), (2.6, -0.4), (-1.6, -1.2), (1.6, -1.2), (-3.2, 0.6), (3.2, 0.6))):
        p = rperson(rng)
        yaw = 0.7 if x < 0 else -0.7
        kw = laugh(t, k) if laughing else dict(mood='smile', arm=0.1)
        noob(sc, (x, 0.0, z), 0.8, -yaw, **kw, **p)






# ---------------------------------------------------------------- cast for this episode
VERA = dict(skin='#f2c9a8', shirt='#1c1c22', jacket='#7d3cff', stripes='#ffd23f', pants='#1c1c22', hat='long', hair='#c94d1a')
NICO = dict(skin='#a8693f', shirt='#ffd23f', pants='#2b3f5c', hat='beanie', hatcol='#2ecc71', hair='#111111')
MAYOR = dict(skin='#f2c9a8', shirt='#ffffff', jacket='#1c1c1e', pants='#1c1c1e', hat='tophat', hatcol='#1c1c1e', hair='#9a9a9a')
MAIL = dict(skin='#e9b98f', shirt='#3a6fb0', pants='#2b3f5c', hat='cap', hatcol='#3a6fb0', hair='#6b4226')
SUIT = dict(skin='#8a5a3a', shirt='#ffffff', jacket='#3a6fb0', pants='#2a2a30', hat='hair', hair='#1a1410')
BAKER = dict(skin='#d99a6c', shirt='#f4f2ec', pants='#2a2a30', hat='chef', hatcol='#ffffff', hair='#3b2414')
BDAY = dict(skin='#f2c9a8', shirt='#ff8fd1', pants='#7d3cff', hat='bun', hair='#e8c26a')
PURPLE, SHEET = '#7d3cff', '#bfe3ff'
VS = vc.VOX_SCALE
START, TURN_X, FIN = -8.0, 0.5, 2.0      # start line x, the last turn (lamppost) x, the finish line x
ZV, ZN = 0.2, -0.75                     # Vera's lane, Nico's lane (closer to the camera)
LAMP = (TURN_X, -1.62)                  # the lamppost at the last turn (chalk at its foot)


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def lerp(a, b, k):
    return tuple(np.array(a, float) * (1 - k) + np.array(b, float) * k)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def aura_glow(sc, p, t, r=0.6, n=10):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 1.5
        sc.ell((p[0] + r * math.cos(a), p[1] + 0.25 * math.sin(t * 3 + k), p[2] + r * 0.6 * math.sin(a)),
               (0.05, 0.05, 0.05), '#d9a6ff', yarn3d.EMIT)


def clap(t, k=0, sp=11.0):
    """kwargs: both arms forward, hands meeting and parting (a clap)."""
    c = abs(math.sin(t * sp + k * 1.7))
    return dict(hold=0.95, arm=-0.16 + 0.24 * c, arm2=-0.16 + 0.24 * c)


def wind(sc, p, d=(1, 0, 0), amt=1.0, n=7, spread=0.9):
    """2D cartoon wind gusts drawn in the overlay around world point p, blowing along world direction d."""
    if not hasattr(sc, 'winds'):
        sc.winds = []
    sc.winds.append((tuple(p), tuple(d), amt, n, spread))


def shades(sc, a, s, yaw):
    V(sc, face_off(a['head'], s, yaw, (0, 0.0, -0.3)), (0.46 * s, 0.085 * s, 0.03 * s), '#1c1c22', 'metal', R=rotm(yaw, 0, 0))


def vera(sc, pos, s=0.95, yaw=0.0, sh=True, **kw):
    kk = dict(VERA); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    if sh:
        shades(sc, a, s, yaw)
    return a


def nico(sc, pos, s=0.74, yaw=0.0, **kw):
    kk = dict(NICO); kk.update(kw)
    return noob(sc, pos, s, yaw, **kk)


# ---------------------------------------------------------------- props
def wheel(sc, p, r=0.22, R=None):
    R0 = rotm(0, 0, math.pi / 2) if R is None else R
    sc.cyl(p, r, 0.09, '#1c1c1e', SMOOTH, round_=0.03, R=R0)
    sc.cyl(p, r * 0.45, 0.1, '#c8c8d0', SMOOTH, round_=0.01, R=R0)


def rocket(sc, p, s=1.0):
    V(sc, p, (0.06 * s, 0.16 * s, 0.012), '#ffffff')
    V(sc, (p[0], p[1] + 0.1 * s, p[2]), (0.04 * s, 0.05 * s, 0.012), '#e8322b')
    V(sc, (p[0], p[1] - 0.1 * s, p[2]), (0.1 * s, 0.04 * s, 0.012), '#e8322b')
    V(sc, (p[0], p[1] - 0.15 * s, p[2]), (0.04 * s, 0.05 * s, 0.012), '#ffb030', glow=True)


def sail_cart(sc, x, z, t, who='vera', drv=None, dkw=None, s=0.82, bulge=1.0, roll=0.0, pitch=0.0, yaw=-math.pi / 2,
              y=0.0, num='1'):
    """land-sailing cart: local forward = -z (yaw=-pi/2 drives toward +x). who='vera' (purple racer with a gold 1) or
    'nico' (a cardboard box on wheels with a bedsheet sail - rocket ships on it). bulge 0..1 fills the sail."""
    sc.push((x, y, z), rotm(yaw, pitch, roll), 1.0)
    w = 0.95
    if who == 'vera':
        V(sc, (0, 0.28, 0), (w, 0.16, 1.9), PURPLE, 'clean')
        V(sc, (0, 0.38, -0.92), (w * 0.82, 0.22, 0.34), PURPLE, 'clean')
        V(sc, (0, 0.3, -1.12), (w + 0.15, 0.08, 0.16), '#1c1c22', 'clean')
        V(sc, (0, 0.4, -0.75), (w * 0.4, 0.05, 0.3), '#ffd23f', 'clean')
        V(sc, (0, 0.66, 0.62), (w * 0.75, 0.55, 0.12), '#1c1c22', 'clean')
        scol, mast = '#f4f1ea', '#d4af37'
    else:
        V(sc, (0, 0.42, 0.05), (w * 1.02, 0.5, 1.6), '#c89a5a', 'plank')               # cardboard box
        V(sc, (0, 0.68, 0.05), (w * 1.04, 0.04, 1.62), '#a8783a')
        V(sc, (0.5, 0.45, 0.4), (0.01, 0.12, 0.3), '#8a5a2a')                              # "THIS SIDE UP" smudge
        scol, mast = SHEET, '#8a5a33'
    for sx in (-1, 1):
        for sz in (-0.68, 0.68):
            wheel(sc, (sx * (w / 2 + 0.12), 0.22, sz), 0.22 if who == 'vera' else 0.17)
    mz = -0.55
    H_ = 2.7 if who == 'vera' else 2.3
    SX = 0.42
    sc.cap((SX, 0.4, mz), (SX, H_, mz), 0.035, mast, mat=SMOOTH)                              # mast
    L = 1.75 if who == 'vera' else 1.5
    sc.cap((SX, 0.95, mz), (SX, 0.95, mz + L), 0.025, mast, mat=SMOOTH)                       # boom
    rows = 9
    for j in range(rows):
        f = (j + 0.5) / rows
        yy = 0.98 + (H_ - 0.98) * f
        wd = L * (1 - f) + 0.04
        bx = 0.03 + 0.32 * bulge * math.sin(math.pi * min(1, (j + 0.5) / rows * 1.05)) * (0.7 + 0.3 * math.sin(t * 9 + j))
        bx = bx if who == 'vera' else bx * (1.0 if bulge > 0.05 else 0.0)
        droop = (1 - bulge) * 0.25 * f if who == 'nico' else 0.0
        V(sc, (SX + bx, yy - droop, mz + wd / 2 + 0.02), (0.03, (H_ - 0.98) / rows + 0.01, wd), scol, 'clean')
    if who == 'vera':
        bx = SX + (0.03 + 0.32 * bulge) - 0.035
        V(sc, (bx, 1.25, mz + 0.62), (0.01, 0.1, 1.1), PURPLE)                           # stripe
        label(sc, sc._w((bx - 0.03, 1.75, mz + 0.42)), num, 0.55, (0.95, 0.75, 0.1))
    else:
        bx = SX + (0.04 + 0.3 * bulge) - 0.02
        for (ry, rz, rs) in ((1.3, 0.3, 1.0), (1.55, 0.75, 0.8), (1.15, 1.05, 0.9), (1.85, 0.25, 0.7), (1.35, 0.6, 0.6)):
            if rz < (1 - (ry - 0.98) / (H_ - 0.98)) * L - 0.1:
                q, k_ = (bx - 0.03, ry, mz + rz), rs * 1.6
                V(sc, q, (0.012, 0.16 * k_, 0.06 * k_), '#ffffff')
                V(sc, (q[0], q[1] + 0.1 * k_, q[2]), (0.012, 0.05 * k_, 0.04 * k_), '#e8322b')
                V(sc, (q[0], q[1] - 0.1 * k_, q[2]), (0.012, 0.04 * k_, 0.1 * k_), '#e8322b')
                V(sc, (q[0], q[1] - 0.15 * k_, q[2]), (0.012, 0.05 * k_, 0.04 * k_), '#ffb030', glow=True)
        for (ry, rz) in ((1.1, 0.75), (1.7, 0.45), (1.45, 0.15)):
            V(sc, (bx - 0.03, ry, mz + rz), (0.01, 0.05, 0.05), '#fff27a', R=rotm(0, 0, 0.78))
    for k, (d, dk) in enumerate(((drv, dkw),)):
        if d is None:
            continue
        kw = dict(d); kw.update(dict(arm=0.12, hold=0.55, mood='smile'))
        kw.update(dk or {})
        noob(sc, (0, 0.46 - 0.92 * s, 0.28), s, 0.0, sit=True, **kw)
    sc.pop()


def flag(sc, h, t, col='#2ecc71'):
    sc.cap(h, (h[0], h[1] + 0.9, h[2]), 0.02, '#2a2a30', mat=SMOOTH)
    for j in range(4):
        w = 0.08 * math.sin(t * 12 + j)
        V(sc, (h[0] + 0.12 + 0.12 * j, h[1] + 0.75, h[2] + w), (0.12, 0.3, 0.02), col)


def trophy(sc, p, s=1.0, t=0.0, spark=True):
    x, y, z = p
    V(sc, (x, y + 0.1 * s, z), (0.4 * s, 0.2 * s, 0.4 * s), '#5a3520')
    sc.cap((x, y + 0.2 * s, z), (x, y + 0.45 * s, z), 0.06 * s, '#f4c430', mat=SMOOTH)
    sc.cap((x, y + 0.5 * s, z), (x, y + 0.9 * s, z), 0.13 * s, '#f4c430', 0.27 * s, mat=SMOOTH)
    for sx in (-1, 1):
        sc.cap((x + sx * 0.22 * s, y + 0.86 * s, z), (x + sx * 0.46 * s, y + 0.74 * s, z), 0.04 * s, '#f4c430', mat=SMOOTH)
        sc.cap((x + sx * 0.46 * s, y + 0.74 * s, z), (x + sx * 0.16 * s, y + 0.5 * s, z), 0.04 * s, '#f4c430', mat=SMOOTH)
    if spark:
        sparkle(sc, (x, y + 0.75 * s, z - 0.3), t, 6, 0.55 * s, 1.2)


def hay(sc, x, z, yaw=0.0, y=0.25):
    V(sc, (x, y, z), (1.0, 0.5, 0.6), '#e3c25a', 'plank', R=rotm(yaw, 0, 0))
    for o in (-0.28, 0.28):
        c = np.array([x, y, z]) + rotm(yaw, 0, 0) @ np.array([o, 0, 0])
        V(sc, tuple(c), (0.05, 0.52, 0.62), '#b08a3a', R=rotm(yaw, 0, 0))


def bunting(sc, x0, x1, y, z, t, n=12):
    cols = ['#e8322b', '#ffd23f', '#2f7fd6', '#2ecc71', '#ff8fd1', PURPLE]
    for k in range(n):
        x = x0 + (x1 - x0) * (k + 0.5) / n
        sag = 0.25 * math.sin(math.pi * (k + 0.5) / n)
        V(sc, (x, y - sag, z), (0.24, 0.26, 0.02), cols[k % 6], R=rotm(0, 0, math.pi / 4 + 0.15 * math.sin(t * 6 + k)))


def lampfix(sc):
    """remove the suburb's front sidewalk lamps (we place our own)."""
    sc.p = [q for q in sc.p if not (abs(abs(q[4][0]) - 6.5) < 0.6 and -2.95 < q[4][2] < -2.15 and q[4][1] > 0.02)]


def chalk(sc, x, z, show=1.0):
    """three years of chalk at the lamppost: GO VERA x3 with hearts and little hands clapping."""
    cols = [(1.0, 0.55, 0.75), (0.55, 0.8, 1.0), (1.0, 0.9, 0.45)]
    for k, (dx, dz, yr) in enumerate(((-0.55, -0.12, '2023'), (0.05, -0.42, '2024'), (0.6, -0.1, '2025'))):
        label(sc, (x + dx, 0.13, z + dz), 'GO VERA!', 0.17, cols[k])
        label(sc, (x + dx, 0.13, z + dz - 0.2), yr, 0.1, cols[k])
    label(sc, (x, 0.75, z - 0.08), 'GO VERA', 0.1, (1.0, 0.95, 0.95))


def bleachers(sc, t, seed, x0=-7.0, x1=7.0, z0=4.9, rows=3, react='clap', avoid=None, sign='GALE CUP', look=(0, 0.2)):
    rng = np.random.default_rng(seed)
    for r in range(rows):
        y, z = 0.25 + 0.5 * r, z0 + 0.75 * r
        V(sc, (0.5 * (x0 + x1), y - 0.12, z), (x1 - x0 + 1.0, 0.25 + 0.5 * r * 2, 0.75), ['#e8e8ea', PURPLE, '#e8e8ea'][r % 3], 'plank')
        for k, x in enumerate(np.arange(x0 + 0.4 + 0.5 * (r % 2), x1, 1.25)):
            if avoid is not None and abs(x - avoid[0]) < avoid[1]:
                continue
            p = rperson(rng)
            kk = k + 5 * r
            yaw = 0.0
            if react == 'clap':
                kw = dict(mood=['smile', 'smile', 'shock'][kk % 3], look=look, **clap(t, kk))
            elif react == 'clapback':                       # everyone turned toward -x (the start line), clapping
                kw = dict(mood=['smile', 'shock', 'smile'][kk % 3], look=(-0.6, 0.1), **clap(t, kk)); yaw = 0.7
            elif react == 'shock':
                kw = dict(mood='shock', arm=0.3, arm2=0.3, look=(-0.4, 0.1))
            elif react == 'still':
                kw = dict(mood=['flat', 'sad', 'shock'][kk % 3], arm=0.05, look=(0.3 * math.sin(kk), 0.1))
            else:
                kw = dict(mood='smile', pose='cheer' if kk % 3 else None, arm=0.2, arm2=2.2 + 0.4 * math.sin(t * 9 + kk), look=(0, 0.2))
            noob(sc, (x, y + 0.13, z), 0.78, yaw, **kw, **p)
            if kk % 5 == 2:
                vc.dog(sc, (x + 0.55, y + 0.13 + abs(math.sin(t * 8 + kk)) * 0.12 * (react != 'still'), z - 0.2), 0.45, 0.0,
                       fur=['#c98a4b', '#f2f2f2', '#3b2a20'][kk % 3], t=t)
    if sign:
        signboard(sc, (0.5 * (x0 + x1), 0.25 + 0.5 * rows + 1.1, z0 + 0.75 * rows), 2.6, 0.42, PURPLE, sign, (1, 0.9, 0.3), 0.48)


def race_street(sc, t, seed, react='clap', finish=True, start=False, turn=True, bx=(-7.0, 9.0), crowd_n=10, chalk_on=True,
                avoid=None, look=(0, 0.2), stands=True):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=False, kids=False, benches=False)
    lampfix(sc)
    if stands:
        sc.p = [q for q in sc.p if not (2.6 < q[4][2] < 4.15 and q[4][1] > 0.14)]      # clear the tree lawn for the stands
        bleachers(sc, t, seed + 1, bx[0], bx[1], react=react, avoid=avoid, look=look)
    crowd(sc, t, seed + 2, n=crowd_n, xr=(-9, 11), pets=0.6, near=-1.0, far=4.6, walking=False,
          mood='shock' if react in ('shock', 'still') else 'smile', cheer=react in ('clap', 'cheer'),
          avoid=(TURN_X, 1.6, 0.0))
    for x in np.arange(-13, 14, 1.1):                                                   # hay along the far curb
        hay(sc, x, 3.1, 0.0, 0.2)
    bunting(sc, -12, 12, 3.4, 3.3, t, 30)
    if finish:
        for k, z in enumerate(np.arange(-1.25, 3.4, 0.3)):                              # checkered finish line
            for j in range(2):
                V(sc, (FIN + 0.15 * j, 0.025, z), (0.15, 0.01, 0.3), '#111111' if (k + j) % 2 else '#ffffff')
        for z in (-1.5, 3.55):
            V(sc, (FIN, 1.8, z), (0.12, 3.6, 0.12), '#ffffff', 'clean')
        V(sc, (FIN, 3.55, 1.0), (0.14, 0.5, 5.2), '#111111', 'clean')
        label(sc, (FIN - 0.1, 3.55, -1.0), 'FINISH', 0.32, (1, 1, 1))
    if start:
        for k, z in enumerate(np.arange(-1.25, 3.4, 0.3)):
            V(sc, (START, 0.025, z), (0.1, 0.01, 0.28), '#ffffff')
        for z in (-1.5, 3.55):
            V(sc, (START - 0.3, 1.8, z), (0.12, 3.6, 0.12), '#ffffff', 'clean')
        V(sc, (START - 0.3, 3.55, 1.0), (0.14, 0.5, 5.2), PURPLE, 'clean')
        label(sc, (START - 0.4, 3.55, -1.0), 'GALE CUP - START', 0.28, (1, 0.9, 0.3))
    if turn:
        street_lamp(sc, LAMP[0], LAMP[1])
        signboard(sc, (TURN_X - 1.5, 1.0, -1.45), 0.6, 0.15, '#ffd23f', 'LAST TURN', (0.1, 0.1, 0.1), 0.17)
        if chalk_on:
            chalk(sc, LAMP[0], LAMP[1])


def town_street(sc, t, seed, cars=True, n=14, avoid=None, near=1.0, look_at=None, cheer=False, walking=True, kids=True):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=cars, kids=kids)
    crowd(sc, t, seed + 1, n=n, xr=(-8, 8), pets=0.6, near=near, far=4.6, avoid=avoid, look_at=look_at, cheer=cheer,
          walking=walking)


def bus(sc, x, z, t, high=1.0):
    """town bus on big wheels (high = clearance in units) - toward -x."""
    sc.push((x, 0, z), None, 1.0)
    y0 = high
    V(sc, (0, y0 + 0.9, 0), (4.6, 1.6, 1.5), '#f4c430', 'clean')
    V(sc, (0, y0 + 1.25, -0.76), (4.2, 0.55, 0.02), '#8fc3e6', 'clean')
    for k in range(6):
        V(sc, (-1.9 + k * 0.76, y0 + 1.25, -0.775), (0.05, 0.6, 0.01), '#f4c430')
    V(sc, (0, y0 + 0.4, -0.76), (4.6, 0.12, 0.02), '#1c1c22')
    label(sc, (0.4, y0 + 0.68, -0.8), 'BUS 7', 0.26, (0.1, 0.1, 0.12))
    for wx in (-1.6, 1.6):
        sc.cap((wx, y0 * 0.5 + 0.25, -0.55), (wx, y0 + 0.2, -0.55), 0.06, '#5a5a62', mat=SMOOTH)
        sc.cap((wx, y0 * 0.5 + 0.25, 0.55), (wx, y0 + 0.2, 0.55), 0.06, '#5a5a62', mat=SMOOTH)
        for sz in (-0.7, 0.7):
            wheel(sc, (wx, 0.45, sz), 0.45, R=rotm(0, math.pi / 2, 0))
    sc.pop()


def bakery_front(sc, x, z, t):
    """a bakery storefront behind the back sidewalk, facing the camera."""
    V(sc, (x, 1.6, z + 0.5), (3.6, 3.2, 0.8), '#f6d7b0', 'clean')
    V(sc, (x, 3.3, z + 0.1), (3.8, 0.2, 0.3), '#c0392b')
    for k in range(7):
        V(sc, (x - 1.6 + k * 0.53, 2.75, z - 0.02), (0.27, 0.5, 0.5), ['#c0392b', '#ffffff'][k % 2], R=rotm(0, -0.5, 0))
    signboard(sc, (x, 3.05, z + 0.04), 1.3, 0.22, '#7a3b1b', 'BAKERY', (1, 0.92, 0.75), 0.28)
    V(sc, (x - 0.8, 1.3, z + 0.08), (1.3, 1.2, 0.05), '#8fc3e6', 'clean')
    for j in range(4):
        V(sc, (x - 1.2 + j * 0.27, 1.0, z + 0.04), (0.2, 0.12, 0.12), ['#d8a05a', '#c47a3a', '#ff8fd1', '#ffd23f'][j])
    V(sc, (x + 0.9, 1.0, z + 0.08), (0.7, 1.9, 0.06), '#7a5232', 'plank')


def garage(sc, t):
    """Vera's garage: shelf with three trophies, GALE CUP poster, tools."""
    room(sc, '#3c4f7a', '#7a7f88', w=3.6, d=3.0)
    V(sc, (0, 1.55, 2.75), (4.8, 0.08, 0.4), '#8a5a33', 'plank')
    for k, x in enumerate((-1.5, 0.0, 1.5)):
        trophy(sc, (x, 1.6, 2.72), 0.95, t, spark=(k == 1))
        label(sc, (x, 1.35, 2.5), ['2023', '2024', '2025'][k], 0.14, (1, 0.9, 0.5))
    signboard(sc, (0, 3.05, 2.85), 1.7, 0.42, PURPLE, 'VERA  x3  CHAMP', (1, 0.9, 0.3), 0.38)
    for k in range(6):
        V(sc, (2.9, 1.2 + 0.28 * k, 2.6), (0.5, 0.06, 0.4), '#5a5a62', 'metal')
    V(sc, (-2.9, 0.6, 2.4), (0.8, 1.2, 0.7), '#e8322b', 'clean')


def party_yard(sc, t, seed):
    """backyard birthday: a table, a cake, balloons, a fence."""
    island(sc, '#2f7a2a')
    for k, x in enumerate(np.arange(-6, 6.5, 0.6)):
        V(sc, (x, 0.55, 3.2), (0.14, 1.1, 0.08), '#f4f1ea')
    V(sc, (0, 0.85, 3.2), (13, 0.08, 0.06), '#f4f1ea')
    V(sc, (0, 0.45, 3.2), (13, 0.08, 0.06), '#f4f1ea')
    vhouse(sc, -3.5, 7.0, 2)
    vhouse(sc, 3.0, 7.2, 5)
    vtree(sc, 5.6, 4.0, 1.0, 3)
    vtree(sc, -5.8, 4.4, 1.1, 1)
    bunting(sc, -4, 4, 2.9, 2.0, t, 14)
    V(sc, (0.9, 0.75, 0.55), (1.6, 0.08, 1.0), '#ffffff', 'clean')                      # table
    for sx in (-0.7, 0.7):
        for sz in (-0.4, 0.4):
            V(sc, (0.9 + sx, 0.36, 0.55 + sz), (0.08, 0.72, 0.08), '#d4d4d4')
    V(sc, (1.1, 0.95, 0.5), (0.5, 0.32, 0.5), '#ff8fd1', 'clean')                     # cake
    V(sc, (1.1, 1.13, 0.5), (0.52, 0.05, 0.52), '#ffffff')
    for k in range(5):
        V(sc, (0.92 + k * 0.09, 1.25, 0.5), (0.025, 0.14, 0.025), ['#ffd23f', '#2f7fd6'][k % 2])


def balloon_blown(sc, p, col, t, k=0, lean=0.6):
    """a balloon on a string, blown sideways by the wind (toward +x)."""
    tip = (p[0] + lean + 0.06 * math.sin(t * 7 + k), p[1] + 1.0 - 0.3 * lean, p[2])
    sc.cap(p, tip, 0.006, '#f4f4f4', mat=SMOOTH)
    sc.ell(tip, (0.17, 0.21, 0.17), col, PLASTIC)


def briefcase(sc, h, s=1.0):
    V(sc, (h[0], h[1] - 0.2 * s, h[2]), (0.4 * s, 0.3 * s, 0.12 * s), '#5a3520', 'clean')
    V(sc, (h[0], h[1] - 0.03 * s, h[2]), (0.14 * s, 0.05 * s, 0.04 * s), '#2a2a30')


def tie_flap(sc, a, s, t, amt=1.0, yaw=0.0):
    """a red tie blown out sideways (+x) from the chest."""
    base = np.array(a['head']) + np.array([0, -0.45 * s, -0.24 * s])
    for j in range(4):
        p = base + np.array([0.09 * j * amt * s, -0.06 * j * s + 0.02 * math.sin(t * 20 + j) * amt, 0])
        V(sc, tuple(p), (0.1 * s, 0.07 * s, 0.02), '#e8322b')


def pigeon(sc, p, t, k=0, yaw=0.0):
    vc.bird(sc, p, 0.5, yaw, t=t + k) if hasattr(vc, 'bird') else None


# ---------------------------------------------------------------- shot plan
TINT = {}
SEPIA = {(4, 0), (10, 0), (10, 1)}
DIST = {(0, 0): 1.0, (6, 0): 1.0, (9, 1): 1.0, (10, 1): 1.6, (13, 0): 1.0, (4, 0): 1.0, (10, 0): 1.2, (14, 1): 1.0,
        (9, 0): 1.0, (14, 0): 1.15, (7, 0): 1.2, (8, 0): 1.25, (6, 1): 1.3, (13, 1): 1.25}


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F0 = DIST.get((i, part), 1.6)

    def b(t):
        sc, c, g, fov = inner(t)
        c, g = np.array(c, float), np.array(g, float)
        F = F0
        if F > 1.0 and g[2] + (c[2] - g[2]) * F < -8.3 and c[2] < g[2]:        # never back the camera into the island rim
            F = max(1.0, (-8.3 - g[2]) / (c[2] - g[2]))
        return sc, tuple(g + (c - g) * F), tuple(g), fov
    return b


def _build(i, part, dur, off):
    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        sc = Scene(); sc.labels = []; sc.winds = []; u = t / max(dur, 0.1)
        T = t + off
        # ---------------- 0: the rule (a street, people clap, a commuter slides down the sidewalk)
        if i == 0 and part == 0:
            town_street(sc, t, 0, n=16, near=1.0)
            mx = -1.4 + 0.9 * ease(u)
            a = noob(sc, (mx, 0.12, -1.9), 0.95, -0.4, mood='smug', arm=0.1, arm2=1.0, hold=0.7, look=(-0.6, 0.1), **SUIT)
            tie_flap(sc, a, 0.95, t)
            rng = np.random.default_rng(4)
            for k, x in enumerate((-3.2, 1.6, 3.0)):
                noob(sc, (x, 0.12, -1.75 - 0.2 * (k % 2)), 0.88, 0.5 if x < 0 else -0.5, mood='smile', look=(-0.4 if x > 0 else 0.4, 0.1),
                     **clap(t, k), **rperson(rng))
            wind(sc, (mx - 0.8, 1.3, -1.9), (1, 0, 0), 0.9, 6)
            return (sc,) + zoom_in(t, dur, (-0.7, 2.4, -7.4), (-0.5, 1.3, -1.9))
        if i == 0 and part == 1:
            town_street(sc, t, 0, n=12, near=1.0)
            mx = -0.4 + 1.4 * u
            sc.push((mx, 0.12, -1.9), rotm(0, 0, -0.12), 1.0)
            a = noob(sc, (0, 0, 0), 0.95, -0.5, mood='flat', lid=0.3, arm=0.1, arm2=1.0, hold=0.7, look=(-0.7, 0.1), **SUIT)
            sc.pop()
            tie_flap(sc, a, 0.95, t)
            h = a['hand1']
            V(sc, (h[0], h[1] + 0.12, h[2] - 0.08), (0.12, 0.2, 0.12), '#ffffff', 'clean')        # coffee cup
            V(sc, (h[0], h[1] + 0.23, h[2] - 0.08), (0.13, 0.04, 0.13), '#7a5232')
            rng = np.random.default_rng(6)
            for k, x in enumerate((-2.2, -3.4)):
                noob(sc, (x, 0.12, -1.8 - 0.25 * k), 0.88, 0.6, mood='smile', look=(0.5, 0.1), **clap(t, k), **rperson(rng))
            wind(sc, (mx - 0.9, 1.4, -1.9), (1, 0, 0), 1.0, 7)
            V(sc, (-4.6, 1.2, -1.6), (0.06, 2.0, 0.06), '#2a2a30', 'metal')
            signboard(sc, (-4.6, 2.3, -1.62), 0.55, 0.28, '#2f7fd6', 'CLAP SAFELY', (1, 1, 1), 0.15)
            return (sc,) + swoop((mx - 1.0, 1.9, -5.2), (mx + 0.6, 1.8, -4.8), (mx, 1.5, -1.9), (mx + 0.3, 1.5, -1.9), t, dur, 50, 0.01)
        # ---------------- 1: birthday kid in a seatbelt / the mayor walks
        if i == 1 and part == 0:
            party_yard(sc, t, 2)
            V(sc, (-0.5, 0.45, 0.6), (0.7, 0.08, 0.7), '#2f7fd6', 'clean')                       # chair
            V(sc, (-0.5, 0.85, 0.92), (0.7, 0.8, 0.08), '#2f7fd6', 'clean')
            for sx in (-0.3, 0.3):
                for sz in (0.3, 0.9):
                    V(sc, (-0.5 + sx, 0.22, sz), (0.06, 0.44, 0.06), '#1c5fa8')
            a = noob(sc, (-0.5, 0.0, 0.62), 0.72, 0.0, sit=True, mood='shock', arm=0.4, arm2=0.4, look=(0, 0.2), **BDAY)
            V(sc, (-0.5, 1.12, 0.45), (0.62, 0.09, 0.03), '#1c1c22', R=rotm(0, 0, 0.55))        # seatbelt strap
            V(sc, (-0.5, 1.02, 0.44), (0.12, 0.1, 0.04), '#c8c8d0', 'metal')
            rng = np.random.default_rng(8)
            for k, (x, z) in enumerate(((-2.4, 0.2), (1.9, -0.3), (2.9, 0.8), (-3.4, 1.4))):
                noob(sc, (x, 0.0, z), 0.88, 0.7 if x < 0 else -0.7, mood='smile', look=(0.4 if x < 0 else -0.4, 0.1),
                     **clap(t, k), **rperson(rng))
            for k, col in enumerate(('#ff4d6d', '#ffd23f', '#2f7fd6')):
                balloon_blown(sc, (0.2 + 0.2 * k, 0.95, 0.75 + 0.1 * k), col, t, k, 0.75)
            vc.dog(sc, (-1.4, 0.0, -0.2), 0.6, 0.6, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t, look=(0.7, 0.2))
            wind(sc, (-1.2, 1.4, 0.4), (1, 0.05, 0), 1.0, 7)
            label(sc, (-0.5, 2.75, 0.62), 'happy birthday!!', 0.15, kind='bubble')
            return (sc,) + cam((0.1, 2.1, -3.9), (-0.2, 1.2, 0.6), t, dur, 0.18, 0.008, 48)
        if i == 1 and part == 1:
            town_street(sc, t, 3, cars=True, n=10, near=1.0)
            mx = 0.6 - 0.6 * u
            a = noob(sc, (mx, 0.12, -1.9), 0.95, math.pi / 2 - 0.4, mood='flat', lid=0.35, walk=t * 6, swing=0.7,
                     arm=0.1, arm2=0.05, look=(0.3, 0), **MAYOR)
            briefcase(sc, a['hand1'])
            vc.bird(sc, (mx + 0.8, 0.12, -2.2), 0.5, math.pi / 2, t=t) if hasattr(vc, 'bird') else None
            return (sc,) + cam((mx - 0.6, 2.0, -5.3), (mx, 1.5, -1.9), t, dur, 0.12, 0.004, 46)
        # ---------------- 2-3: Vera, champ, never clapped; "clapping is glazing"
        if i == 2 and part == 0:
            garage(sc, t)
            sail_cart(sc, 1.4, 0.6, t, 'vera', bulge=0.4, yaw=-math.pi / 2 - 0.4)
            vera(sc, (-0.9, 0.0, 0.4), 1.0, 0.3, mood='smug', arm=0.05, arm2=0.05, look=(0.3, 0.2))
            return (sc,) + cam((-0.4, 1.0, -3.0), (-0.3, 1.9, 1.5), t, dur, 0.15, 0.004, 50)
        if i == 2 and part == 1:
            town_street(sc, t, 5, cars=False, n=10, near=1.0, kids=False)
            vera(sc, (0.2, 0.12, -1.9), 0.95, 0.0, mood='smug', arm=0.02, arm2=0.02, look=(0, 0.15), lid=0.2)
            rng = np.random.default_rng(12)
            for k, x in enumerate((-1.6, 1.9, -2.9, 3.1)):
                noob(sc, (x, 0.12, -1.7 - 0.2 * (k % 2)), 0.88, 0.5 if x < 0 else -0.5, mood='smile', look=(0.5 if x < 0 else -0.5, 0.1),
                     **clap(t, k), **rperson(rng))
            wind(sc, (-0.8, 1.4, -1.9), (1, 0, 0), 0.5, 4, 0.5)
            return (sc,) + cam((0.4, 1.7, -5.8), (0.2, 1.5, -1.9), t, dur, 0.18, 0.006, 48)
        if i == 3 and part == 0:
            town_street(sc, t, 5, cars=False, n=8, near=1.0, kids=False)
            vera(sc, (0.0, 0.12, -1.9), 0.95, 0.15, mood='smug', talk=speak(t), arm=0.02, arm2=0.02, look=(0.15, 0.1))
            label(sc, (0.0, 2.95, -1.9), 'clapping is glazing.', 0.15, kind='bubble')
            return (sc,) + cam((0.35, 2.1, -4.2), (0.0, 1.95, -1.9), t, dur, 0.15, 0.004, 44)
        if i == 3 and part == 1:
            town_street(sc, t, 9, cars=True, n=10, near=1.0)
            vx = -0.6 + 0.9 * u
            vera(sc, (vx, 0.12, -1.9), 0.95, -math.pi / 2 + 0.5, mood='smug', walk=t * 7, swing=0.5, arm=-0.02, arm2=-0.02,
                 hold=-0.05, look=(-0.4, 0.1))
            noob(sc, (1.9, 0.12, -1.85), 0.9, -0.7, mood='sad', arm=0.1, arm2=1.3, hold=0.4, look=(-0.6, 0.1),
                 **rperson(np.random.default_rng(14)))
            return (sc,) + cam((vx - 0.3, 1.8, -5.6), (vx, 1.4, -1.9), t, dur, 0.12, 0.006, 46)
        # ---------------- 4: last year's race - the lucky gust (FLASHBACK; little Nico clapping at the lamppost)
        if i == 4 and part == 0:
            race_street(sc, t, 21, react='cheer', finish=True, chalk_on=False, crowd_n=8)
            nico(sc, (LAMP[0] - 0.55, 0.12, LAMP[1] - 0.25), 0.66, 0.15, mood='smile', look=(-0.4, 0.2), **clap(t, 0, 13))
            vx = -2.6 + 4.6 * ease(u)
            sail_cart(sc, vx, ZV, t, 'vera', drv=VERA, dkw=dict(mood='smug', look=(0.3, 0)), bulge=1.0)
            wind(sc, (vx - 1.4, 1.6, ZV), (1, 0, 0), 1.2, 8)
            return (sc,) + cam((0.3, 2.4, -6.6), (0.6, 1.3, 0.0), t, dur, 0.12, 0.006, 52)
        if i == 4 and part == 1:
            garage(sc, t)
            a = vera(sc, (0.0, 0.0, 0.6), 1.0, 0.0, mood='smug', arm=0.05, arm2=0.05, look=(0.0, 0.25), lid=0.25)
            aura_glow(sc, (0.0, 1.3, 0.6), t, 0.85, 12)
            return (sc,) + cam((0.3, 1.2, -2.0), (0.0, 1.95, 0.6), t, dur, 0.2, 0.004, 46)
        # ---------------- 5: Nico, nine, zero fans, bedsheet sail
        if i == 5 and part == 0:
            town_street(sc, t, 30, cars=False, n=6, near=3.0, kids=False)
            sail_cart(sc, 0.9, -1.75, t, 'nico', bulge=0.0, yaw=-math.pi / 2 + 0.35)
            nico(sc, (-0.6, 0.12, -1.95), 0.74, 0.4, mood='smile', look=(0.5, 0.1), arm=0.1, arm2=0.1)
            vc.cat(sc, (-1.6, 0.12, -2.1), 0.6, 0.5, fur='#555555', t=t, lid=0.5) if hasattr(vc, 'cat') else None
            return (sc,) + cam((-0.6, 1.6, -5.4), (-0.1, 1.2, -1.9), t, dur, 0.15, 0.004, 48)
        if i == 5 and part == 1:
            town_street(sc, t, 30, cars=False, n=6, near=3.0, kids=False)
            bul = 0.3 * ease(u * 2)
            sail_cart(sc, 0.5, -1.6, t, 'nico', bulge=bul, yaw=-math.pi / 2 + 0.25)
            nico(sc, (-0.85, 0.12, -2.0), 0.74, 0.45, pose='cheer' if u > 0.4 else None, mood='smile', arm=0.1,
                 arm2=2.0, look=(0.5, 0.25))
            return (sc,) + cam((-1.1, 1.6, -4.6), (-0.15, 1.35, -1.7), t, dur, 0.18, 0.004, 50)
        # ---------------- 6: race day; the town claps; Vera hits sixty
        if i == 6 and part == 0:
            race_street(sc, t, 40, react='clap', finish=False, start=True, turn=False, bx=(-12.0, -2.0), crowd_n=10)
            sail_cart(sc, START + 1.3, ZV, t, 'vera', drv=VERA, dkw=dict(mood='smug', look=(0.4, 0)), bulge=0.4)
            sail_cart(sc, START + 1.3, ZN, t, 'nico', drv=NICO, dkw=dict(mood='smile', look=(0.4, 0.1)), s=0.64, bulge=0.0)
            sail_cart(sc, START + 1.3, 1.6, t, 'vera', drv=rperson(np.random.default_rng(3)), bulge=0.3, num='4')
            return (sc,) + zoom_in(t, dur, (START + 3.6, 2.4, -5.8), (START + 1.6, 1.3, 0.0))
        if i == 6 and part == 1:
            race_street(sc, t, 41, react='clap', finish=False, turn=False, bx=(-12.0, 4.0), crowd_n=8)
            vx = -6.0 + 3.0 * u
            sail_cart(sc, vx, ZV, t, 'vera', drv=VERA, dkw=dict(mood='smug', look=(0.4, 0)), bulge=1.0)
            wind(sc, (vx - 1.6, 1.6, ZV), (1, 0, 0), 1.3, 9)
            return (sc,) + swoop((vx - 2.4, 1.6, -3.6), (vx + 1.4, 1.9, -3.8), (vx, 1.4, ZV), (vx + 0.3, 1.4, ZV), t, dur, 52, 0.012)
        # ---------------- 7: past the bakery, under a bus, past the mayor (walking)
        if i == 7 and part == 0:
            suburb(sc, t, 50); town_life(sc, t, 50, cars=False, kids=False, benches=False); lampfix(sc)
            sc.p = [q for q in sc.p if not (2.6 < q[4][2] < 4.15 and q[4][1] > 0.14 and abs(q[4][0]) < 6)]
            bakery_front(sc, -2.0, 4.9, t)
            noob(sc, (-3.2, 0.12, 4.25), 0.9, 0.0, mood='smile', look=(0.4, 0.1), **clap(t, 1), **BAKER)
            bus(sc, 1.4, 1.0, t, high=1.25)
            vx = -3.6 + 6.0 * u
            sail_cart(sc, vx, ZV - 0.25, t, 'vera', drv=VERA, dkw=dict(mood='shock', look=(0, 0.3)), bulge=1.0,
                      roll=-1.05 * max(0.0, 1 - abs(vx - 1.4) / 1.6))
            wind(sc, (vx - 1.5, 0.9, ZV), (1, 0, 0), 1.2, 8)
            return (sc,) + cam((vx * 0.5, 1.7, -5.6), (vx * 0.6, 1.3, ZV), t, dur, 0.0, 0.014, 54)
        if i == 7 and part == 1:
            town_street(sc, t, 52, cars=False, n=8, near=1.0, kids=False)
            a = noob(sc, (0.2, 0.12, -1.9), 0.95, math.pi / 2 - 0.3, mood='flat', lid=0.35, walk=t * 6, swing=0.6,
                     arm=0.1, arm2=0.05, look=(-0.3, 0), **MAYOR)
            briefcase(sc, a['hand1'])
            vx = -3.5 + 7.5 * u
            sail_cart(sc, vx, -0.4, t, 'vera', drv=VERA, dkw=dict(mood='smug', look=(0, 0)), bulge=1.0)
            wind(sc, (vx - 1.5, 1.6, -0.4), (1, 0, 0), 1.2, 8)
            return (sc,) + cam((-0.6, 1.9, -5.8), (0.2, 1.4, -1.6), t, dur, 0.12, 0.006, 50)
        # ---------------- 8: last turn, the air goes still
        if i == 8 and part == 0:
            race_street(sc, t, 60, react='clap', crowd_n=8, chalk_on=False)
            vx = TURN_X - 2.6 + 2.2 * ease(u)
            sail_cart(sc, vx, ZV, t, 'vera', drv=VERA, dkw=dict(mood='smug', look=(0.3, 0)), bulge=1.0, yaw=-math.pi / 2 + 0.15)
            wind(sc, (vx - 1.4, 1.6, ZV), (1, 0, 0), 1.1, 8)
            return (sc,) + swoop((TURN_X - 4.0, 2.2, -4.8), (TURN_X - 1.4, 2.0, -5.0), (vx, 1.4, ZV), (vx + 0.4, 1.4, ZV), t, dur, 52, 0.01)
        if i == 8 and part == 1:
            race_street(sc, t, 60, react='still', crowd_n=8, chalk_on=False)
            vx = TURN_X + 0.05 + 0.35 * (1 - (1 - u) ** 3)
            sail_cart(sc, vx, ZV, t, 'vera', drv=VERA, dkw=dict(mood='shock', look=(0.0, 0.5), arm=0.4, hold=0.3),
                      bulge=max(0.0, 0.8 - 1.6 * u), yaw=-math.pi / 2 + 0.15)
            label(sc, (-2.2, 2.75, 4.95), "where's the gust?", 0.15, kind='bubble')
            return (sc,) + cam((vx + 2.4, 1.8, ZV - 2.0), (vx, 1.3, ZV), t, dur, 0.25, 0.002, 48)
        # ---------------- 9: the lamppost, three years of chalk
        if i == 9 and part == 0:
            race_street(sc, t, 60, react='still', crowd_n=8, chalk_on=True)
            sail_cart(sc, TURN_X + 0.4, ZV, t, 'vera', drv=VERA, dkw=dict(mood='sad', look=(-0.2, -0.6), arm=0.1), bulge=0.0,
                      yaw=-math.pi / 2 + 0.15)
            return (sc,) + cam((TURN_X + 1.4, 2.6, -4.0), (TURN_X + 0.2, 0.8, -0.7), t, dur, 0.18, 0.003, 50)
        if i == 9 and part == 1:
            race_street(sc, t, 60, react='still', crowd_n=4, chalk_on=True)
            return (sc,) + cam((LAMP[0] + 0.1, 2.05, LAMP[1] + 1.6), (LAMP[0], 0.25, LAMP[1] - 0.15), t, dur, 0.28, 0.002, 46)
        # ---------------- 10: FLASHBACK - that gust was Nico, clapping alone
        if i == 10 and part == 0:
            race_street(sc, t, 70, react='cheer', crowd_n=6, chalk_on=False)
            nico(sc, (LAMP[0] - 0.55, 0.12, LAMP[1] - 0.25), 0.66, 0.2, mood='smile', look=(-0.4, 0.25), **clap(t, 0, 13))
            vx = TURN_X - 1.0 + 2.6 * u
            sail_cart(sc, vx, ZV, t, 'vera', drv=VERA, dkw=dict(mood='smug', look=(0.3, 0)), bulge=1.0)
            wind(sc, (LAMP[0] - 0.2, 1.0, LAMP[1] + 0.6), (0.6, 0, 0.8), 1.0, 6, 0.5)
            return (sc,) + cam((LAMP[0] - 1.8, 1.4, LAMP[1] - 3.2), (LAMP[0] - 0.2, 1.0, LAMP[1] + 0.6), t, dur, 0.12, 0.004, 52)
        if i == 10 and part == 1:
            race_street(sc, t, 70, react='cheer', crowd_n=4, chalk_on=False)
            nico(sc, (LAMP[0] - 0.55, 0.12, LAMP[1] - 0.25), 0.66, 0.2, mood='smile', look=(-0.2, 0.3), **clap(t, 0, 13))
            vc.bird(sc, (LAMP[0] - 1.2, 0.12, LAMP[1] - 0.35), 0.5, 0.4, t=t) if hasattr(vc, 'bird') else None
            wind(sc, (LAMP[0] + 0.1, 1.0, LAMP[1] + 0.6), (0.6, 0, 0.8), 0.7, 5, 0.4)
            return (sc,) + cam((LAMP[0] - 0.4, 1.35, LAMP[1] - 2.3), (LAMP[0] - 0.5, 1.05, LAMP[1] - 0.2), t, dur, 0.2, 0.002, 46)
        # ---------------- 11: this year he's stuck at the start
        if i == 11:
            race_street(sc, t, 80, react='still', finish=False, start=True, turn=False, bx=(-4.0, 9.0), crowd_n=0)
            sail_cart(sc, START + 1.3, ZN, t, 'nico', drv=NICO, dkw=dict(mood='sad', look=(0.3, -0.3), arm=0.1, hold=0.5), s=0.64,
                      bulge=0.0)
            vc.cat(sc, (START + 2.6, 0.12, -1.9), 0.6, -0.4, fur='#555555', t=t, lid=0.6) if hasattr(vc, 'cat') else None
            return (sc,) + cam((START + 3.4, 1.6, -4.3), (START + 1.2, 1.2, ZN), t, dur, 0.2, 0.003, 48)
        # ---------------- 12: Vera takes her hands out of her pockets... and claps
        if i == 12 and part == 0:
            race_street(sc, t, 60, react='still', crowd_n=6, chalk_on=False)
            sail_cart(sc, TURN_X + 0.4, ZV, t, 'vera', bulge=0.0, yaw=-math.pi / 2 + 0.15)
            k = ease(u * 1.4)
            vera(sc, (TURN_X - 1.0, 0.12, -1.9), 0.95, -0.25, mood='sad' if u < 0.6 else 'flat', look=(-0.6, 0.1),
                 arm=0.02 + 0.1 * k, arm2=0.02 + 0.1 * k, hold=0.6 * k)
            return (sc,) + cam((TURN_X - 1.5, 2.0, -4.6), (TURN_X - 0.8, 1.7, -1.9), t, dur, 0.3, 0.002, 46)
        if i == 12 and part == 1:
            race_street(sc, t, 60, react='still', crowd_n=6, chalk_on=False)
            sail_cart(sc, TURN_X + 0.4, ZV, t, 'vera', bulge=0.0, yaw=-math.pi / 2 + 0.15)
            vera(sc, (TURN_X - 1.0, 0.12, -1.9), 0.95, -0.25, mood='smile', look=(-0.6, 0.1), **clap(t, 0, 10))
            wind(sc, (TURN_X - 2.0, 1.4, -1.7), (-1, 0, 0), 0.8, 5, 0.5)
            return (sc,) + cam((TURN_X - 1.9, 2.0, -4.2), (TURN_X - 0.9, 1.75, -1.9), t, dur, 0.25, 0.006, 46)
        # ---------------- 13: the whole town copies her; every clap goes to Nico
        if i == 13 and part == 0:
            race_street(sc, t, 61, react='clapback', crowd_n=6, chalk_on=False)
            label(sc, (-1.5, 2.9, 4.95), 'clap for the kid!', 0.15, kind='bubble')
            return (sc,) + cam((-3.0, 2.6, -2.0), (-0.5, 1.6, 4.6), t, dur, 0.15, 0.008, 54)
        if i == 13 and part == 1:
            race_street(sc, t, 80, react='clapback', finish=False, start=True, turn=False, bx=(-12.0, -1.0), crowd_n=0)
            nx = START + 1.3 + 1.6 * u * u
            sail_cart(sc, nx, ZN, t, 'nico', drv=NICO, dkw=dict(mood='shock' if u < 0.45 else 'smile', look=(0.3, 0.2), arm=0.1,
                      hold=0.5), s=0.64, bulge=min(1.0, u * 3))
            wind(sc, (nx - 1.5, 1.5, ZN), (1, 0, 0), 0.5 + 1.0 * u, 9)
            return (sc,) + cam((START + 3.6, 1.6, -4.4), (nx, 1.3, ZN), t, dur, 0.1, 0.012, 50)
        # ---------------- 14: he blows past her; she stops one foot short (held beat)
        if i == 14 and part == 0:
            race_street(sc, t, 62, react='clapback', crowd_n=6, chalk_on=False)
            sail_cart(sc, TURN_X + 0.4, ZV, t, 'vera', bulge=0.0, yaw=-math.pi / 2 + 0.15)
            vera(sc, (TURN_X - 1.0, 0.12, -1.9), 0.95, -0.25 + 0.6 * ease(u * 1.3), mood='smile', look=(-0.4 + 0.9 * u, 0.1), **clap(t, 0, 10))
            nx = TURN_X - 3.8 + 9.0 * u
            sail_cart(sc, nx, ZN, t, 'nico', drv=NICO, dkw=dict(mood='smile', pose='cheer'), s=0.64, bulge=1.0)
            wind(sc, (nx - 1.5, 1.4, ZN), (1, 0, 0), 1.4, 10)
            return (sc,) + swoop((TURN_X - 2.4, 1.9, -5.6), (TURN_X + 0.6, 1.9, -5.4), (TURN_X - 1.0, 1.4, -1.4),
                                 (TURN_X + 1.2, 1.3, -1.0), t, dur, 54, 0.012)
        if i == 14 and part == 1:
            race_street(sc, t, 63, react='cheer', crowd_n=8, turn=False, chalk_on=False, bx=(-4.0, 12.0))
            sc.p = [q for q in sc.p if not (abs(q[4][0] - FIN) < 0.2 and abs(q[4][2] + 1.5) < 0.2 and q[4][1] > 0.3)]   # front post
            sail_cart(sc, TURN_X + 0.4, ZV, t, 'vera', bulge=0.0, yaw=-math.pi / 2 + 0.15)
            vera(sc, (TURN_X - 1.0, 0.12, -1.9), 0.95, -0.35, mood='smile', look=(0.6, 0.1), **clap(t, 0, 10))
            nx = FIN + 1.3 + 0.8 * ease(u * 2)
            sail_cart(sc, nx, ZN, t, 'nico', drv=NICO, dkw=dict(mood='smile', pose='cheer'), s=0.64, bulge=0.5)
            confetti(sc, t, 40, (FIN - 2, FIN + 3), (-1.8, 1.2), 4.5, 5)
            return (sc,) + cam((TURN_X - 0.2, 2.2, -7.6), (TURN_X + 0.1, 1.2, -0.9), t, dur, 0.15, 0.003, 50)
        # ---------------- 15: Nico won by a bedsheet
        if i == 15:
            race_street(sc, t, 64, react='cheer', crowd_n=8, turn=False, bx=(-4.0, 12.0))
            V(sc, (FIN + 1.5, 0.35, -1.0), (1.2, 0.7, 0.9), '#ffd23f', 'clean')                   # podium
            label(sc, (FIN + 1.5, 0.45, -1.47), '1', 0.4, (0.15, 0.1, 0.05))
            a = nico(sc, (FIN + 1.5, 0.7, -1.0), 0.74, 0.0, pose='cheer', mood='smile', look=(0, 0.3))
            for j in range(4):                                                                         # bedsheet cape
                V(sc, (FIN + 1.5 + 0.12 * math.sin(t * 8 + j), 1.85 - 0.25 * j, -0.72 + 0.05 * j), (0.7, 0.26, 0.02), SHEET)
            rocket(sc, (FIN + 1.5, 1.4, -0.66), 1.4)
            trophy(sc, (FIN + 2.6, 0.02, -1.25), 1.1, t)
            vera(sc, (FIN + 0.4, 0.02, -1.4), 0.95, 0.6, mood='smile', look=(0.6, 0.1), **clap(t, 0, 10))
            confetti(sc, t, 40, (FIN - 2, FIN + 4), (-2.0, 1.0), 4.5, 7)
            return (sc,) + cam((FIN + 1.9, 1.7, -4.4), (FIN + 1.2, 1.4, -1.0), t, dur, 0.15, 0.006, 50)
        # ---------------- 16: she claps for everyone now; the mayor moved an inch
        if i == 16 and part == 0:
            town_street(sc, t, 90, cars=False, n=10, near=1.0)
            vera(sc, (-1.1, 0.12, -1.9), 0.95, 0.55, mood='smile', look=(0.6, 0.1), **clap(t, 0, 10))
            mx = 0.6 + 2.6 * u * u
            noob(sc, (mx, 0.12, -1.9), 0.92, -0.4, mood='flat', lid=0.3, arm=0.05, arm2=1.2, hold=0.5, look=(-0.6, 0.1),
                 jump=0.08, **MAIL)
            V(sc, (mx + 0.35, 1.1, -2.1), (0.4, 0.3, 0.3), '#c89a5a')                             # parcel
            wind(sc, (mx - 0.8, 1.3, -1.9), (1, 0, 0), 1.3, 8)
            label(sc, (mx, 2.8, -1.9), 'not again', 0.15, kind='bubble')
            return (sc,) + cam((-0.2, 1.8, -5.6), (0.0 + 0.5 * u, 1.5, -1.9), t, dur, 0.1, 0.006, 50)
        if i == 16 and part == 1:
            town_street(sc, t, 92, cars=True, n=10, near=1.0)
            vera(sc, (-1.0, 0.12, -1.9), 0.95, 0.5, mood='smile', look=(0.6, 0.1), **clap(t, 0, 10))
            mx = 0.6 + 0.03 * ease((u - 0.35) * 3)
            a = noob(sc, (mx, 0.12, -1.9), 0.95, -0.35, mood='flat' if u < 0.6 else 'smile', lid=0.25, arm=0.1, arm2=0.05,
                     look=(-0.5, 0.15), **MAYOR)
            briefcase(sc, a['hand1'])
            if u > 0.35:
                wind(sc, (mx - 0.5, 1.4, -1.9), (1, 0, 0), 0.25, 2, 0.3)
            return (sc,) + cam((-0.3, 1.9, -5.2), (-0.2, 1.5, -1.9), t, dur, 0.2, 0.004, 50)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (4, 1): [('+1000 AURA', 0.5, 0.2, 0.3, 9, (0.78, 0.5, 1.0), 120, -0.06)],
    (5, 0): [('0 FANS', 0.5, 0.22, 0.3, 9, (0.6, 0.6, 0.65), 140, 0.06)],
    (6, 1): [('60 MPH', 0.5, 0.2, 0.15, 9, (1.0, 0.35, 0.3), 140, -0.08)],
    (14, 1): [('1 FT', 0.5, 0.2, 0.25, 9, (1.0, 0.85, 0.3), 170, -0.06)],
    (12, 1): [('FIRST CLAP', 0.5, 0.2, 0.1, 9, (0.3, 0.95, 0.5), 120, -0.05)],
    (15, 0): [('W', 0.78, 0.22, 0.3, 9, (0.3, 0.95, 0.5), 260, 0.12)],
}


def shots():
    out = []
    for i in range(N):
        if i in SPLIT:
            ts = WT[i][SPLIT[i]][1] - 0.05
            ts = round(ts * FPS) / FPS
            out += [(i, 0, 0.0, ts), (i, 1, ts, D[i] - ts)]
        else:
            out.append((i, 0, 0.0, D[i]))
    return out


# ---------------------------------------------------------------- 2D overlays
def word_caption(ctx, i, t):
    cur = None
    for wd, a, b in WT[i]:
        if a <= t < b + 0.1:
            cur = (wd, a)
    if cur is None:
        return
    wd, a = cur
    pop = min(1, (t - a) / 0.06)
    size = 128 * (0.8 + 0.2 * pop)
    ctx.select_font_face('Poppins', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    ext = ctx.text_extents(wd)
    while ext[4] > W - 80:
        size *= 0.9; ctx.set_font_size(size); ext = ctx.text_extents(wd)
    x, y = (W - ext[4]) / 2, H * 0.7
    ctx.move_to(x, y); ctx.text_path(wd)
    ctx.set_source_rgb(0, 0, 0); ctx.set_line_width(18); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
    ctx.set_source_rgb(1, 1, 1); ctx.fill()


def project(p, c, g, fov):
    c = np.array(c, float)
    fw = np.array(g, float) - c; fw /= np.linalg.norm(fw)
    rt = np.cross([0, 1, 0], fw); rt /= np.linalg.norm(rt); up = np.cross(fw, rt)
    th = math.tan(math.radians(fov) / 2)
    d = np.array(p, float) - c; z = d @ fw
    return ((d @ rt / z) / (th * W / H) + 1) / 2 * W, (1 - (d @ up / z) / th) / 2 * H, z


def bubble(ctx, x, y, text, size=40):
    ctx.select_font_face('Poppins', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    e = ctx.text_extents(text)
    w, h = e[4] + size * 1.0, size * 1.55
    x = min(max(x, w / 2 + 20), W - w / 2 - 20)
    bx, by = x - w / 2, y - h - size * 0.45
    r = h / 2.2
    ctx.new_sub_path()
    ctx.arc(bx + w - r, by + r, r, -math.pi / 2, 0); ctx.arc(bx + w - r, by + h - r, r, 0, math.pi / 2)
    ctx.line_to(x + size * 0.3, by + h); ctx.line_to(x, by + h + size * 0.4); ctx.line_to(x - size * 0.3, by + h)
    ctx.arc(bx + r, by + h - r, r, math.pi / 2, math.pi); ctx.arc(bx + r, by + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()
    ctx.set_source_rgba(1, 1, 1, 0.95); ctx.fill_preserve()
    ctx.set_source_rgba(0, 0, 0, 0.25); ctx.set_line_width(3); ctx.stroke()
    ctx.move_to(x - e[4] / 2, by + h / 2 + e[3] / 2 - 2)
    ctx.set_source_rgb(0.12, 0.12, 0.14); ctx.show_text(text)



def occluders(sc):
    """arrays of the small primitives (people, props) used to hide sign text that is behind them."""
    if hasattr(sc, '_occ'):
        return sc._occ
    bx, el = [], []
    for (t, m, c, fr, a, b, r, R) in sc.p:
        if t == 2 and max(r) < 1.2:
            bx.append((a, np.array(r) + r[0] * 0, R))
        elif t == 0 and max(r) < 1.2:
            el.append((a, np.array(r), R))
        elif t == 1:
            mid = (np.array(a) + np.array(b)) / 2; hl = np.linalg.norm(np.array(b) - np.array(a)) / 2 + max(r[0], r[1])
            if hl < 1.2:
                el.append((mid, np.array([max(r[0], r[1])] * 3) + 0, np.eye(3)))
        elif t == 3 and max(r[0], r[1]) < 1.2:
            el.append((a, np.array([r[0], r[1], r[0]]), R))
    def pack(L):
        if not L:
            return None
        return (np.array([x[0] for x in L], float), np.array([x[1] for x in L], float), np.array([np.asarray(x[2]) for x in L], float))
    sc._occ = (pack(bx), pack(el))
    return sc._occ


def blocked(sc, o, p):
    """is the segment camera->p hit by a small primitive before reaching p?"""
    bx, el = occluders(sc)
    o = np.array(o, float); d = np.array(p, float) - o
    for kind, pk in (('b', bx), ('e', el)):
        if pk is None:
            continue
        C, Hh, R = pk
        lo = np.einsum('nji,nj->ni', R, o[None] - C)          # R^T (o - c)
        ld = np.einsum('nji,j->ni', R, d)
        if kind == 'b':
            with np.errstate(divide='ignore', invalid='ignore'):
                t1 = (-Hh - lo) / ld; t2 = (Hh - lo) / ld
            tn = np.nanmax(np.minimum(t1, t2), axis=1); tf = np.nanmin(np.maximum(t1, t2), axis=1)
            hit = (tn <= tf) & (tf > 0) & (tn < 0.97)
        else:
            lo2, ld2 = lo / Hh, ld / Hh
            A = (ld2 * ld2).sum(1); B = 2 * (lo2 * ld2).sum(1); Cc = (lo2 * lo2).sum(1) - 1
            disc = B * B - 4 * A * Cc
            tn = (-B - np.sqrt(np.maximum(disc, 0))) / (2 * A)
            hit = (disc > 0) & (tn > 0) & (tn < 0.97)
        if hit.any():
            return True
    return False


def draw_labels(ctx, sc, c, g, fov, t):
    for pos, text, h, col, kind, outline in getattr(sc, 'labels', []):
        px, py, z = project(pos, c, g, fov)
        if z < 0.2:
            continue
        size = h / (2 * z * math.tan(math.radians(fov) / 2)) * H
        if kind == 'bubble':
            k = min(1, t / 0.15)
            bubble(ctx, px, py, text, size=max(34, min(62, size * 1.0)) * (0.6 + 0.4 * k))
            continue
        if size < 6:
            continue
        ctx.select_font_face('Poppins', 0, 1)
        ctx.set_font_size(size)
        e = ctx.text_extents(text)
        # hide the parts of the sign text that are behind people/props
        cc = np.array(c, float); fw = np.array(g, float) - cc; fw /= np.linalg.norm(fw)
        rt = np.cross([0, 1, 0], fw); rt /= np.linalg.norm(rt)
        wworld = e[4] / H * 2 * z * math.tan(math.radians(fov) / 2)
        ns = 14
        ctx.save(); ctx.new_path(); any_vis = False
        for j in range(ns):
            sx = (j + 0.5) / ns - 0.5
            p = np.array(pos, float) + rt * sx * wworld
            if not blocked(sc, cc, p):
                x0 = px - e[4] / 2 + j * e[4] / ns
                ctx.rectangle(x0 - 1, py - size * 1.2, e[4] / ns + 2, size * 2.4); any_vis = True
        if any_vis:
            ctx.clip()
            ctx.move_to(px - e[4] / 2 - e[0], py + e[3] / 2)
            ctx.set_source_rgb(*col); ctx.show_text(text)
        ctx.restore()


def heart_path(ctx, s):
    ctx.move_to(0, s * 0.35)
    ctx.curve_to(-s * 1.0, -s * 0.3, -s * 0.45, -s * 0.95, 0, -s * 0.45)
    ctx.curve_to(s * 0.45, -s * 0.95, s * 1.0, -s * 0.3, 0, s * 0.35)
    ctx.close_path()


def sticker(ctx, text, x, y, age, life, col, size, ang):
    if age < 0:
        return
    k = min(1.0, age / 0.22)
    sc_ = 1 + 1.70158 * (k - 1) ** 3 + 0.70158 * (k - 1) ** 2 * 1.0 if k < 1 else 1.0   # ease-out-back
    sc_ = max(0.05, sc_)
    alpha = 1.0 if life > 0.25 else max(0.0, life / 0.25)
    ctx.save()
    ctx.translate(x * W, y * H - (age * 30 if text == 'HEART' else 0))
    ctx.rotate(ang + 0.07 * math.sin(age * 9))
    ctx.scale(sc_, sc_)
    ctx.push_group()
    if text == 'HEART':
        heart_path(ctx, size)
        ctx.set_source_rgb(0, 0, 0); ctx.set_line_width(16); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
        ctx.set_source_rgb(*col); ctx.fill()
    else:
        ctx.select_font_face('Poppins', 0, 1); ctx.set_font_size(size)
        e = ctx.text_extents(text)
        ctx.move_to(-e[4] / 2 - e[0], e[3] / 2); ctx.text_path(text)
        ctx.set_source_rgb(0, 0, 0); ctx.set_line_width(size * 0.16); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
        ctx.set_source_rgb(*col); ctx.fill()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)
    ctx.restore()


def window_frame(ctx):
    ctx.save()
    ctx.set_source_rgb(0.95, 0.94, 0.9)
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    ctx.rectangle(0, 0, W, H); ctx.rectangle(90, 260, W - 180, H - 640); ctx.fill()
    ctx.rectangle(W / 2 - 14, 260, 28, H - 640); ctx.fill()
    ctx.rectangle(90, 260 + (H - 640) / 2 - 14, W - 180, 28); ctx.fill()
    ctx.set_source_rgb(0.62, 0.22, 0.24)
    ctx.rectangle(0, 0, 150, H); ctx.fill(); ctx.rectangle(W - 150, 0, 150, H); ctx.fill()
    ctx.set_source_rgba(0, 0, 0, 0.18)
    for x in range(20, 150, 40):
        ctx.rectangle(x, 0, 6, H); ctx.fill(); ctx.rectangle(W - x, 0, 6, H); ctx.fill()
    ctx.restore()


def draw_wind(ctx, sc, c, g, fov, t):
    """cartoon gusts: wavy white strokes with a curl at the tip, streaming along the wind direction."""
    for (p, d, amt, n, spread) in getattr(sc, 'winds', []):
        x0, y0, z0 = project(p, c, g, fov)
        if z0 < 0.3:
            continue
        x1, y1, z1 = project(tuple(np.array(p) + np.array(d) * 0.5), c, g, fov)
        dv = np.array([x1 - x0, y1 - y0]); ln = np.linalg.norm(dv)
        if ln < 1e-3:
            continue
        dv /= ln; nv = np.array([-dv[1], dv[0]])
        px_per = H / (2 * z0 * math.tan(math.radians(fov) / 2))
        rng = np.random.default_rng(int(abs(p[0] * 7 + p[2] * 13)) % 1000)
        for k in range(n):
            o = rng.uniform(-1, 1) * spread * px_per
            ph = (t * (1.6 + 0.8 * rng.random()) * amt + rng.random()) % 1.0
            L = (0.5 + 0.5 * rng.random()) * px_per * 0.9 * min(1.5, amt + 0.3)
            ctr = np.array([x0, y0]) + nv * o + dv * (ph - 0.5) * px_per * 1.6
            a = math.sin(math.pi * ph) * min(1.0, amt + 0.2)
            if a < 0.05:
                continue
            pts = []
            for j in range(12):
                f = j / 11
                q = ctr + dv * (f - 0.5) * L + nv * math.sin(f * 2 * math.pi + t * 8 + k) * 0.06 * L
                pts.append(q)
            ctx.save()
            ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            for lw, col in ((10, (0.2, 0.35, 0.55, 0.35 * a)), (5, (1, 1, 1, 0.9 * a))):
                ctx.new_path(); ctx.move_to(*pts[0])
                for q in pts[1:]:
                    ctx.line_to(*q)
                tip = pts[-1]; r = 0.09 * L
                ang0 = math.atan2(dv[1], dv[0]) - math.pi / 2
                ctx.arc(tip[0] - nv[0] * r, tip[1] - nv[1] * r, r, ang0 + math.pi, ang0 + math.pi + 4.2) if False else None
                ctx.set_line_width(lw * max(0.6, min(1.4, px_per / 300))); ctx.set_source_rgba(*col); ctx.stroke()
            ctx.restore()


def overlay(i, off, build, dur):
    part = 0 if off == 0 else 1

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
        if (i, part) in SEPIA:                                   # flashback: warm sepia, vignette, LAST YEAR tag
            ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY)
            ctx.set_source_rgba(1.0, 0.86, 0.66, 1.0); ctx.paint(); ctx.restore()
            rg = cairo.RadialGradient(W / 2, H / 2, H * 0.3, W / 2, H / 2, H * 0.62)
            rg.add_color_stop_rgba(0, 0, 0, 0, 0); rg.add_color_stop_rgba(1, 0.15, 0.08, 0.02, 0.55)
            ctx.set_source(rg); ctx.paint()
        draw_wind(ctx, sc, c, g, fov, t)
        draw_labels(ctx, sc, c, g, fov, t)
        if (i, part) in SEPIA:
            ctx.select_font_face('Poppins', 0, 1); ctx.set_font_size(58)
            ctx.move_to(60, 150); ctx.text_path('LAST YEAR')
            ctx.set_source_rgb(0, 0, 0); ctx.set_line_width(10); ctx.stroke_preserve()
            ctx.set_source_rgb(1.0, 0.92, 0.7); ctx.fill()
        for (txt, x, y, t0, t1, col, size, ang) in STICKERS.get((i, part), []):
            if t0 <= t < min(t1, dur):
                sticker(ctx, txt, x, y, t - t0, min(t1, dur) - t, col, size, ang)
        word_caption(ctx, i, tl)
    return f


# ---------------------------------------------------------------- audio
def whoosh(dur=0.25, vol=0.12):
    n = int(SR * dur); t = np.arange(n) / SR
    noise = np.random.default_rng(1).normal(0, 1, n)
    k = np.exp(-((t - dur * 0.4) / (dur * 0.25)) ** 2)
    a = np.convolve(noise, np.ones(8) / 8, 'same') - np.convolve(noise, np.ones(40) / 40, 'same')
    return (a * k * vol).astype(np.float32)


def pad_note(freq, dur, vol):
    n = int(SR * dur); t = np.arange(n) / SR
    env = np.minimum(1, t / 0.35) * np.minimum(1, (dur - t) / 0.5)
    x = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2.003 * t) + 0.15 * np.sin(2 * np.pi * freq * 0.5 * t)
    x *= 1 + 0.08 * np.sin(2 * np.pi * 4.5 * t)
    return (x * env * vol).astype(np.float32)


def _env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def _hp(x, k=6):
    return x - np.convolve(x, np.ones(k) / k, 'same')


def _kick(vol=0.55):
    n = int(SR * 0.45); t = np.arange(n) / SR
    f = 46 + 110 * np.exp(-t * 32)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.16)
    x += 0.25 * np.tanh(4 * x)
    return (x * vol).astype(np.float32)


def _clap(vol=0.16, seed=0):
    n = int(SR * 0.3); rng = np.random.default_rng(seed)
    x = _hp(rng.normal(0, 1, n), 4) * 0.7 + np.sin(2 * np.pi * 210 * np.arange(n) / SR) * 0.3
    e = np.zeros(n)
    for k, o in enumerate((0.0, 0.011, 0.022)):              # three quick hand hits
        s = int(o * SR); e[s:] += _env(n - s, 0.001, 0.012 if k < 2 else 0.09)
    return (x * e * vol).astype(np.float32)


def _hat(vol=0.05, d=0.025, seed=1):
    n = int(SR * 0.12); rng = np.random.default_rng(seed)
    return (_hp(rng.normal(0, 1, n), 2) * _env(n, 0.0005, d) * vol).astype(np.float32)


def _bass808(f0, dur, vol=0.22, glide_from=None):
    n = int(SR * dur); t = np.arange(n) / SR
    f = np.full(n, f0, float)
    if glide_from:
        f = f0 + (glide_from - f0) * np.exp(-t * 18)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    x = np.tanh(1.6 * x) * np.minimum(1, t / 0.005) * np.exp(-t / (dur * 0.9)) * np.minimum(1, (dur - t) / 0.03)
    return (x * vol).astype(np.float32)


def _keys(freq, dur, vol):
    """soft electric-piano: sine + bell partial, tremolo, gentle decay."""
    n = int(SR * dur); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t * 6) + \
        0.12 * np.sin(2 * np.pi * freq * 7.0 * t) * np.exp(-t * 18)
    x *= (1 + 0.15 * np.sin(2 * np.pi * 5.0 * t)) * np.minimum(1, t / 0.01) * np.exp(-t / 1.2) * np.minimum(1, (dur - t) / 0.08)
    return (x * vol).astype(np.float32)


def music(total, swell_at, still_at=None, still_end=None, bpm=100):
    """EXCITING version of the template's original hip-hop beat (C minor, 100 bpm, busier hats and rolls every bar).
    When the air goes still (still_at .. still_end) the beat drops out: only a held low pad and a soft ticking hat.
    Her first clap brings the beat back; after the payoff (swell_at) it swells gently (x1.25) with the hook every bar."""
    n_tot = int(SR * (total + 2))
    out = np.zeros(n_tot, np.float32)
    beat = 60 / bpm; bar = 4 * beat; s16 = beat / 4
    root = 130.81
    prog = [(8, [0, 4, 7, 11]), (5, [0, 3, 7, 10]), (10, [0, 4, 7, 9]), (7, [0, 4, 7, 10])]
    hook = [12, 15, 19, 17, 15, 12, 10, 12]
    def put(buf, x, t, g=1.0):
        a = int(t * SR)
        if a < len(buf):
            buf[a:a + len(x)] += x[:len(buf) - a] * g
    def sw(k):
        return k * s16 + (0.22 * s16 if k % 2 else 0.0)
    t0, b = 0.0, 0
    while t0 < total:
        late = t0 >= swell_at - 0.05
        g = 1.25 if late else 1.0
        rt, ch = prog[b % 4]
        f_root = root * 2 ** ((rt - 12) / 12)
        for k in (0, 7, 10):
            put(out, _kick(), t0 + k * s16, 0.85 * g)
        put(out, _kick(0.4), t0 + 14 * s16, 0.8 * g)
        for k in (4, 12):
            put(out, _clap(seed=b + k), t0 + k * s16, g)
        for k in range(16):
            put(out, _hat(0.045 if k % 4 == 0 else 0.03, seed=k), t0 + sw(k), g)
        for j in range(6):
            put(out, _hat(0.022 + 0.004 * j, 0.012, seed=40 + j), t0 + 14 * s16 + j * s16 / 3, g)
        put(out, _bass808(f_root, beat * 1.7, 0.2), t0, g)
        put(out, _bass808(f_root * 1.5, beat * 0.9, 0.16, glide_from=f_root), t0 + 10 * s16, g)
        for n_ in ch:
            put(out, _keys(root * 2 ** ((rt + n_) / 12), bar * 0.95, 0.03), t0 + 0.02, g)
        if b % 2 == 1 or late:
            for k, n_ in enumerate(hook):
                put(out, pluck(root * 2 ** (n_ / 12), s16 * 1.8, 0.035), t0 + sw(2 * k), g)
        t0 += bar; b += 1
    if still_at is not None:
        still = np.zeros(n_tot, np.float32)
        tt = still_at
        while tt < still_end:                                        # soft ticking (a held breath)
            put(still, _hat(0.02, 0.02, seed=3), tt)
            tt += beat
        put(still, pad_note(root * 2 ** (-12 / 12), still_end - still_at + 0.6, 0.06), still_at)
        put(still, pad_note(root * 2 ** (-5 / 12), still_end - still_at + 0.6, 0.035), still_at + 0.1)
        tm = np.arange(n_tot) / SR
        r = 0.18
        e_in = np.clip((tm - still_at) / r, 0, 1) * np.clip((still_end - tm) / r, 0, 1)
        out = out * (1 - e_in) + still * 4.0 * e_in
    out = out[:int(SR * total)]
    fade = np.minimum(1, (len(out) - np.arange(len(out))) / (SR * 1.0)) * np.minimum(1, np.arange(len(out)) / (SR * 0.05))
    out = out * fade
    return (out / max(1e-6, np.abs(out).max()) * 0.22).astype(np.float32)


def check_cam(build, dur, n=7):
    """POLISH: sample the camera across the whole shot and flag cameras that are underground, past the island rim,
    or right on top of their target (they show up as brown/blurry frames that a single mid-shot still misses)."""
    out = []
    for k in range(n):
        t = dur * k / (n - 1)
        _, c, g, _ = build(t)
        c, g = np.array(c, float), np.array(g, float)
        if c[1] < 0.3:
            out.append(f't={t:.2f}s camera height {c[1]:.2f} (underground / in the grass)')
        if c[2] < -8.6 or abs(c[0]) > 16.0:
            out.append(f't={t:.2f}s camera at x={c[0]:.1f} z={c[2]:.1f} is at the island rim (cliff rocks)')
        if np.linalg.norm(c - g) < 0.9:
            out.append(f't={t:.2f}s camera only {np.linalg.norm(c - g):.2f} from its target')
    return sorted(set(out))[:4]


def duck(music_track, voice_track, depth=0.45):
    """POLISH: dip the music ~5 dB under the narration and let it swell back in the gaps (smooth, ~0.25 s)."""
    hop = SR // 50
    n = len(voice_track) // hop
    env = np.array([np.abs(voice_track[k * hop:(k + 1) * hop]).max() if k * hop < len(voice_track) else 0 for k in range(n)])
    on = (env > 0.02).astype(float)
    on = np.convolve(on, np.ones(13) / 13, 'same')
    g = 1 - depth * np.clip(on * 1.5, 0, 1)
    g = np.interp(np.arange(len(music_track)), np.arange(n) * hop, g, right=1.0)
    return (music_track * g).astype(np.float32)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    mode = sys.argv[1]
    SH = shots()
    print('total', round(sum(D), 2), 'shots', len(SH))
    if mode == 'stills':
        rw = int(sys.argv[2]) if len(sys.argv) > 2 else 270
        only = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else None
        os.environ['SPP'] = '1'
        ims, ends = [], []
        for n_, (i, part, off, dur) in enumerate(SH):
            if only and n_ not in only:
                continue
            b = build_shot(i, part, dur)
            for w in check_cam(b, dur):
                print(f'CAMERA WARN shot {n_} (line {i} part {part}): {w}')
            st = render_scene(f'{OUT}/st.png', 0, b, overlay(i, off, b, dur), rw=rw, rh=rw * 16 // 9,
                              times=[dur * 0.6, min(0.08, dur * 0.1), dur * 0.95])
            im = cv2.resize(st[0], (270, 480))
            cv2.putText(im, str(n_), (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
            ims.append(im)
            pair = [cv2.resize(x, (135, 240)) for x in st[1:3]]
            e = np.hstack(pair)
            cv2.putText(e, f'{n_} start|end', (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            ends.append(e)
        while len(ims) % 8:
            ims.append(np.zeros_like(ims[0])); ends.append(np.zeros_like(ends[0]))
        cv2.imwrite(f'{OUT}/sheet.jpg', np.vstack([np.hstack(ims[k:k + 8]) for k in range(0, len(ims), 8)]))
        # POLISH: the first and last frame of every shot (a pushing camera can start inside a tree or a cliff)
        cv2.imwrite(f'{OUT}/sheet_ends.jpg', np.vstack([np.hstack(ends[k:k + 8]) for k in range(0, len(ends), 8)]))
    else:
        os.environ['SPP'] = os.environ.get('SPP', '2')
        files = []
        half = os.environ.get('HALF')                            # HALF=0/1: render only every other shot (two processes)
        for n_, (i, part, off, dur) in enumerate(SH):
            f = f'{OUT}/shot{n_:02d}.mp4'
            if half and n_ % 2 != int(half):
                continue
            if not os.path.exists(f):
                b = build_shot(i, part, dur)
                render_scene(f, dur, b, overlay(i, off, b, dur), rw=576, rh=1024, fps=RFPS)
                print('shot', n_, 'done', flush=True)
            files.append(f)
        if half:
            sys.exit(0)
        total = sum(D)
        a = music(total, sum(D[:14]) + shot_off(14, 1) + 0.2, still_at=sum(D[:8]) + shot_off(8, 1),
                  still_end=sum(D[:12]) + shot_off(12, 1)) * 0.9
        st = 0.0
        vt = np.zeros_like(a)
        for i in range(N):
            v = load_wav(f'{OUT}/vo2/p{i}.wav'); s0 = int(VB[i][0] * SR)
            v = v[s0:]
            p = int((st + LEAD) * SR); vt[p:p + len(v)] += v[:len(vt) - p] * 1.15
            st += D[i]
        a = duck(a, vt) * 1.25 + vt          # music sits under the voice, swells in the pauses
        # no whooshes on cuts (user: no loud/noisy sound effects)
        a /= max(1, np.abs(a).max() / 0.95)
        write_wav(f'{OUT}/audio.wav', a)
        finish(files, f'{OUT}/audio.wav', f'{OUT}/final.mp4')

