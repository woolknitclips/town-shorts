import math, sys, os
import numpy as np, cv2
import cairocffi as cairo
import yarn3d
from yarn3d import Scene, render_scene, rotm, W, H
from blocks import *
from r15 import avatar, town_life, WHITE, flowers, balloon, bench
noob = avatar
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from knit import load_wav, boing, write_wav, finish, SR, pluck
yarn3d.RENDERER = 'block'
yarn3d.BLOOM = True

OUT = 'ep4'
FPS = 30
LINES = ["In this town, everybody's hair changes color with their mood.", "Happy? Yellow. Angry? Bright red.",
         "Mister Pickles turns blue every single Monday.", "Grandma goes pink whenever she sees a puppy.",
         "Everybody's hair changes. Except mine.", "Mine stays plain brown. All the time.",
         "So when the town planned a surprise party for the mayor,",
         "everyone got so excited, their hair turned bright yellow.", "The mayor took one look and got suspicious.",
         "So they sent the only one he couldn't read. Me.", "Plain brown hair. Total poker face.",
         "Surprise! The mayor's hair went every color at once.", "Then I saw the cake, and mine finally went rainbow."]
N = len(LINES)
SPLIT = {0: 5, 1: 2, 2: 3, 3: 4, 4: 3, 5: 4, 6: 8, 7: 4, 8: 4, 9: 9, 10: 3, 11: 1, 12: 5}   # word index where a second camera angle starts


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.9) * FPS) / FPS


def word_times(i):
    s, e = VB[i]
    words = LINES[i].split()
    w = np.array([len(x) + 2 for x in words], float)
    cum = np.concatenate([[0], np.cumsum(w)]) / w.sum()
    dur = e - s
    return [(words[k], LEAD + dur * cum[k], LEAD + dur * cum[k + 1]) for k in range(len(words))]


WT = [word_times(i) for i in range(N)]


def tk(t, ph=0.0, r=19):
    return abs(math.sin(t * r + ph))


def wtime(i, k):
    """time (within line i) when word k starts"""
    return WT[i][k][1]


SHIRTS = ['#1f8fff', '#ff4d4d', '#ffd23f', '#7d3cff', '#2ecc71', '#ff8fd1', '#ffffff', '#222222', '#ff8c1a', '#14b8a6']
YEL, RED, BLUE, PINK, GREEN, PURP, ORNG, TEAL = '#ffd21f', '#ff2a2a', '#2f6dff', '#ff5fc4', '#33d17a', '#9b4dff', '#ff8c1a', '#18d6c8'
PAL = [YEL, RED, BLUE, PINK, GREEN, PURP, ORNG, TEAL]
RAINBOW = [RED, ORNG, YEL, GREEN, BLUE, PURP, PINK]
BROWN = '#6b4226'
GRANNY = dict(skin=WHITE, shirt='#a05ad6', pants='#6a5a8a', hat='long', hair='#e9e7e3', jacket='#d9c7f0', glasses=True, denim=False)
PICKLES = dict(skin='#f5cd8f', shirt='#ffffff', jacket='#2e5d3a', pants='#3a3a3a', hat='hair', hair=BLUE, glasses=True, denim=False)
ME = dict(skin=WHITE, shirt='#2f7fd6', jacket='#1c1c1e', pants='#2b3f5c', hat='hair')
MAYOR = dict(skin='#a8693f', shirt='#ffffff', jacket='#1c1c1e', pants='#1c1c1e', hat='hair', denim=False)
JACKETS = [None, None, '#1c1c1e', '#3a6fb0', '#5a3d2b', '#2e7d32', None]
SKINS15 = [WHITE, WHITE, WHITE, '#f5cd8f', '#a8693f', '#6e4429', WHITE]


def rainbow(t, sp=10):
    k = int(t * sp)
    return RAINBOW[k % 7:] + RAINBOW[:k % 7]


def rperson(rng, hair=None):
    return dict(skin=SKINS15[rng.integers(len(SKINS15))], shirt=SHIRTS[rng.integers(len(SHIRTS))],
                pants=['#2b3f5c', '#1f2a44', '#7a2a3a', '#3a3a3a', '#5a6f8a', '#22301c'][rng.integers(6)],
                hat=['hair', 'hair', 'bun', 'long', 'hair', 'bun', 'hair'][rng.integers(7)],
                hair=hair or PAL[rng.integers(len(PAL))],
                jacket=JACKETS[rng.integers(len(JACKETS))],
                stripes=bool(rng.random() < 0.3), denim=bool(rng.random() < 0.7))


def crowd(sc, t, seed, n=14, xr=(-6, 6), pets=0.5, near=-2.2, far=4.5, walking=True, look_at=None, mood=None, cheer=False,
          hair=None, jump=False, avoid=None, gap=1.5):
    """Townspeople on both sidewalks and in the yards, many with pets. Everyone gets their own slot at least
    `gap` apart (people on a sidewalk all walk the same way at the same speed), so nobody overlaps.
    avoid=(x, half_width, z_max) keeps a clear space around the main characters."""
    rng = np.random.default_rng(seed)
    lo = xr[0] - 2
    span = xr[1] - xr[0] + 4
    slots = max(1, int(span // gap))
    lane_sp = [rng.uniform(0.75, 1.0) if walking else 0.0, rng.uniform(0.75, 1.0) if walking else 0.0, 0.0]
    lane_dir = [1, -1, 1]
    yard_z = [2.75, 3.55, 4.35, 5.15]
    used = [set(), set(), set()]
    for k in range(n):
        p = rperson(rng, hair)
        lane = int(rng.integers(3))
        slot = int(rng.integers(slots))
        row = int(rng.integers(len(yard_z))) if lane == 2 else 0
        m = mood or ['smile', 'smile', 'flat', 'smug'][rng.integers(4)]
        petr, petc, pett = rng.random(), rng.integers(4), rng.random()
        key = (slot, row)
        if key in used[lane]:
            continue
        used[lane].add(key)
        z = [-1.9, 1.9, yard_z[row]][lane]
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
        noob(sc, (x, y0, z), 0.8, yaw, mood=m, talk=0.0, arm=arm, jump=j,
             look=lk, walk=t * 8 * sp + k, swing=1.0 if sp > 0 else 0.0, **p)
        if petr < pets:
            px = x + dirn * 0.62
            if pett < 0.5:
                dog(sc, (px, y0, z - 0.3), 0.55, col=['#c98a4b', '#f2f2f2', '#3b2a20', '#d9b27c'][petc], t=t)
            else:
                cat(sc, (px, y0, z - 0.3), 0.55, col=['#f4f1ec', '#ff9a3c', '#555555', '#e6d3b3'][petc], t=t)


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
    """Far-away establishing shot: starts high above the whole island town and zooms down onto the characters.
    Holds the wide view for `hold` of the shot, then eases in (fast in the middle, gentle landing)."""
    k = max(0.0, (t / max(dur, 0.1) - hold) / (1 - hold))
    k = 1 - (1 - min(1, k)) ** 3
    c = np.array(start_c, float) * (1 - k) + np.array(end_c, float) * k
    g = np.array(start_g, float) * (1 - k) + np.array(end_g, float) * k
    return tuple(c), tuple(g), fov


def suburb_l(sc, t, seed, cars=True):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=cars)


def sash(sc, pos, s=0.85, yaw=0.0, jump=0.0):
    sc.push((pos[0], pos[1] + jump * s, pos[2]), rotm(yaw, 0, 0), s)
    sc.box((0, 1.45, -0.235), (0.46, 0.06, 0.015), '#d62828', SMOOTH, round_=0.01, R=rotm(0, 0, -0.6))
    sc.cap((0.12, 1.36, -0.25), (0.12, 1.36, -0.27), 0.07, '#f4c430', mat=PLASTIC)
    sc.pop()


def mayor(sc, pos, s=0.85, hair='#d9d9d9', **kw):
    a = noob(sc, pos, s, hair=hair, **dict(MAYOR, **kw))
    sash(sc, pos, s, kw.get('yaw', 0.0), kw.get('jump', 0.0))
    return a


def icecream(sc, p, s=1.0):
    x, y, z = p
    sc.cap((x, y - 0.22 * s, z), (x, y, z), 0.01 * s, '#d9a35b', r2=0.07 * s, mat=SMOOTH)
    sc.sph((x, y + 0.06 * s, z), 0.09 * s, '#ff9fc9', SMOOTH)
    sc.sph((x, y + 0.16 * s, z), 0.07 * s, '#fff2d8', SMOOTH)


def confetti(sc, t, n=40, xr=(-2, 2), zr=(-1.5, 1.5), top=4.5):
    rng = np.random.default_rng(3)
    cols = ['#ff3b3b', '#ffd23f', '#3f7fe0', '#2ecc71', '#ff8fd1', '#ffffff']
    for k in range(n):
        x0, z0, sp, ph = rng.uniform(*xr), rng.uniform(*zr), rng.uniform(0.7, 1.3), rng.uniform(0, top)
        y = top - ((t * sp + ph) % top)
        sc.box((x0 + 0.15 * math.sin(t * 3 + k), y, z0), (0.05, 0.035, 0.006), cols[k % 6], SMOOTH, round_=0.005,
               R=rotm(t * 4 + k, k, t * 3))


def cake(sc, pos, s=1.0, t=0.0):
    x, y, z = pos
    sc.box((x, y + 0.02 * s, z), (0.62 * s, 0.02 * s, 0.5 * s), '#f2f2f2', PLASTIC, round_=0.02)
    yy = y + 0.04 * s
    for k, (col, r) in enumerate(zip(RAINBOW[:6], (0.5, 0.45, 0.4, 0.34, 0.28, 0.22))):
        sc.cyl((x, yy + 0.07 * s, z), r * s, 0.07 * s, col, SMOOTH, round_=0.03 * s)
        yy += 0.14 * s
    for k in range(5):
        a = k / 5 * 2 * math.pi
        cx, cz = x + 0.12 * s * math.cos(a), z + 0.12 * s * math.sin(a)
        sc.cap((cx, yy, cz), (cx, yy + 0.14 * s, cz), 0.015 * s, '#ffffff', mat=SMOOTH)
        sc.ell((cx, yy + 0.19 * s + 0.01 * math.sin(t * 20 + k), cz), (0.02 * s, 0.04 * s, 0.02 * s), '#ffcf40', EMIT)


def table(sc, x, y, z, w=0.8, d=0.5):
    sc.box((x, y, z), (w, 0.04, d), '#ffffff', SMOOTH, round_=0.02)
    sc.box((x, y - 0.12, z - d), (w, 0.12, 0.01), '#ff8fd1', SMOOTH, round_=0.01)
    for dx in (-w + 0.08, w - 0.08):
        sc.box((x + dx, y / 2, z), (0.04, y / 2, 0.04), '#8a5a33', SMOOTH, round_=0.01)


def party(sc, t, seed=7):
    suburb_l(sc, t, seed, cars=False)
    stage(sc, 1.2)
    for k, x in enumerate((-2.2, -1.6, 1.6, 2.2)):
        for j in range(3):
            balloon(sc, x + 0.18 * j, 2.6 + 0.15 * j, 1.9, RAINBOW[(k + j) % 7], t, k * 3 + j)
    # bunting
    for k in range(14):
        x = -2.4 + k * 0.37
        sc.box((x, 3.25 - 0.08 * math.sin(k / 13 * math.pi), 2.7), (0.1, 0.1, 0.01), RAINBOW[k % 7], SMOOTH, round_=0.01,
               R=rotm(0, 0, math.pi / 4))


def bus_stop(sc, x, z):
    sc.cap((x, 0, z), (x, 2.3, z), 0.04, '#5a5a60', mat=PLASTIC)
    sc.box((x, 2.35, z), (0.3, 0.18, 0.02), '#1f6fd6', PLASTIC, round_=0.03)


def build_shot(i, part, dur):
    def b(t):
        sc = Scene()
        # ---- 0: in this town, everybody's hair changes color with their mood
        if i == 0 and part == 0:
            suburb_l(sc, t, 0); crowd(sc, t, 1, n=30, xr=(-8, 8), pets=0.6, far=6)
            return (sc,) + zoom_in(t, dur, (0.6, 2.1, -6.8), (0, 1.3, -1.9))
        if i == 0 and part == 1:
            suburb_l(sc, t, 0); crowd(sc, t, 2, n=18, xr=(-5, 5), pets=0.8, near=1.0)
            k = int(t * 5)
            noob(sc, (0, 0.12, -1.9), 0.95, mood=['smile', 'shock', 'smug', 'flat'][k % 4], hair=PAL[k % 8], arm=0.3 + 0.2 * (k % 2),
                 arm2=2.3 if k % 2 else 0.2, look=(0, 0), **{kk: v for kk, v in rperson(np.random.default_rng(40)).items() if kk != 'hair' and kk != 'hat'}, hat='hair')
            dog(sc, (0.75, 0.12, -2.0), 0.6, talk=tk(t), t=t, look=(-0.5, 0.3))
            flowers(sc, -1.6, -2.4, seed=3)
            return (sc,) + cam((0.3, 1.9, -6.4), (0, 1.5, -1.9), t, dur, 0.25)
        # ---- 1: happy yellow / angry red
        if i == 1 and part == 0:
            suburb_l(sc, t, 2); crowd(sc, t, 3, n=16, xr=(-5, 5), pets=0.6, near=1.0)
            j = abs(math.sin(t * 7)) * 0.3
            a = noob(sc, (-0.2, 0.12, -1.9), 0.95, mood='smile', hair=YEL, hat='bun', shirt='#ff8fd1', pants='#2c3e66',
                     arm=2.6, arm2=0.3, hold=0.0, jump=j, look=(0.4, 0.3))
            icecream(sc, a['hand-1'], 1.2)
            noob(sc, (1.1, 0.12, -1.7), 0.8, mood='smile', hair=YEL, arm=2.4 + 0.3 * math.sin(t * 12), look=(-1, 0),
                 shirt='#2ecc71', jump=abs(math.sin(t * 7 + 1)) * 0.25)
            balloon(sc, -1.0, 1.9, -1.6, '#ffd23f', t, 1)
            return (sc,) + cam((0.2, 2.0, -6.8), (0.2, 1.6, -1.9), t, dur, 0.2, 0.02)
        if i == 1 and part == 1:
            suburb_l(sc, t, 2); crowd(sc, t, 4, n=16, xr=(-5, 5), pets=0.6, near=1.0, look_at=(-0.6, -0.3))
            noob(sc, (0.1, 0.12, -1.9), 0.95, mood='flat', lid=0.45, hair=RED, hat='hair', shirt='#ffd23f', jacket='#3a6fb0',
                 arm=0.6 + 0.2 * math.sin(t * 25), arm2=0.6 + 0.2 * math.sin(t * 25 + 1), look=(-0.3, -0.8))
            sc.ell((-0.55, 0.15, -2.2), (0.16, 0.03, 0.12), '#ff9fc9', SMOOTH)
            sc.cap((-0.4, 0.15, -2.25), (-0.25, 0.17, -2.3), 0.05, '#d9a35b', r2=0.01, mat=SMOOTH)
            dog(sc, (-0.75, 0.12, -1.95), 0.6, talk=tk(t, 0, 25), t=t * 2, look=(0.3, -0.5))
            return (sc,) + cam((-0.2, 2.0, -6.4), (-0.1, 1.45, -1.9), t, dur, 0.25, 0.03)
        # ---- 2: Mister Pickles turns blue every Monday
        if i == 2:
            suburb_l(sc, t, 4); crowd(sc, t, 5, n=16, xr=(-6, 6), pets=0.5, near=1.0)
            bus_stop(sc, 1.2, -2.1)
            bench(sc, 0.0, -2.05)
            noob(sc, (0.05, -0.24, -2.05), 0.78, sit=True, mood='flat', lid=0.55, arm=0.05, look=(0, -0.5), **PICKLES)
            sc.box((0.4, 0.55, -2.15), (0.08, 0.08, 0.08), '#ffffff', PLASTIC, round_=0.03)  # coffee
            noob(sc, (-1.3, 0.12, -1.9), 0.8, mood='smile', hair=YEL, walk=t * 8, swing=1.0, yaw=-0.6, look=(1, 0), shirt='#ff8c1a')
            if part == 0:
                return (sc,) + swoop((-1.6, 1.8, -6.4), (0.3, 1.6, -5.4), (0, 1.2, -2.0), (0.1, 1.15, -2.0), t, dur, 50, 0.01)
            return (sc,) + cam((0.5, 1.8, -4.9), (0.05, 1.5, -2.05), t, dur, 0.25, 0.005, 46)
        # ---- 3: Grandma goes pink whenever she sees a puppy
        if i == 3 and part == 0:
            suburb_l(sc, t, 1); crowd(sc, t, 6, n=18, xr=(-5, 5), pets=0.5, near=1.0)
            pk = t > wtime(3, 2)
            noob(sc, (-0.3, 0.12, -1.9), 0.95, mood='shock' if pk else 'smile', look=(1, -0.3), arm=2.3 if pk else 0.1,
                 arm2=2.3 if pk else 0.4, **dict(GRANNY, hair=PINK if pk else '#e9e7e3'))
            dog(sc, (0.65, 0.12, -1.95), 0.5, col='#f2f2f2', talk=0.0, t=t, look=(-0.6, 0.4))
            return (sc,) + cam((0.1, 2.0, -6.6), (0.1, 1.55, -1.9), t, dur, 0.2)
        if i == 3 and part == 1:
            suburb_l(sc, t, 1); crowd(sc, t, 7, n=14, xr=(-5, 5), pets=0.5, near=1.0, look_at=(0.2, -0.5), mood='smile')
            noob(sc, (-0.55, 0.12, -1.6), 0.95, mood='shock', look=(0.6, -0.8), arm=2.5 + 0.3 * math.sin(t * 14), arm2=2.5,
                 jump=abs(math.sin(t * 8)) * 0.2, **dict(GRANNY, hair=PINK))
            dog(sc, (0.35, 0.12 + abs(math.sin(t * 9)) * 0.15, -2.1), 0.7, col='#f2f2f2', talk=tk(t), t=t * 2, look=(-0.3, 0.3))
            return (sc,) + cam((0.2, 1.9, -6.4), (0.0, 1.45, -1.9), t, dur, 0.15, 0.015)
        # ---- 4: everybody's hair changes. except mine.
        if i == 4 and part == 0:
            suburb_l(sc, t, 3); crowd(sc, t, 8, n=30, xr=(-6, 6), pets=0.8, near=-2.2, jump=True)
            return (sc,) + swoop((2.5, 2.2, -8.5), (-1.0, 2.6, -7.0), (0, 1.0, 0.5), (0, 1.0, 0.0), t, dur, 50)
        if i == 4 and part == 1:
            suburb_l(sc, t, 3); crowd(sc, t, 9, n=20, xr=(-6, 6), pets=0.8, near=1.0)
            noob(sc, (0, 0.12, -1.9), 1.0, mood='flat', look=(0, 0), arm=0.08, hair=BROWN, **ME)
            noob(sc, (-1.2, 0.12, -1.7), 0.85, mood='smile', hair=PINK, arm=2.4 + 0.3 * math.sin(t * 12), look=(1, 0),
                 shirt='#14b8a6', hat='bun')
            noob(sc, (1.2, 0.12, -1.7), 0.85, mood='smug', hair=GREEN, arm=0.2, look=(-1, 0), shirt='#ff4d4d',
                 walk=t * 6, swing=0.6)
            return (sc,) + cam((0, 2.0, -6.6), (0, 1.6, -1.9), t, dur, 0.2)
        # ---- 5: mine stays plain brown. all the time.
        if i == 5 and part == 0:
            suburb_l(sc, t, 6); crowd(sc, t, 10, n=16, xr=(-5, 5), pets=0.6, near=1.0)
            noob(sc, (0, 0.12, -1.9), 1.0, mood='flat', look=(0, 0), lid=0.25, arm=0.08, hair=BROWN, **ME)
            return (sc,) + cam((0, 2.0, -4.3), (0, 1.95, -1.9), t, dur, 0.35, 0.006, 44)
        if i == 5 and part == 1:
            suburb_l(sc, t, 6); crowd(sc, t, 11, n=18, xr=(-5, 5), pets=0.8, near=1.0, jump=True, cheer=True)
            noob(sc, (0, 0.12, -1.9), 1.0, mood='flat', look=(0, 0), lid=0.25, arm=0.08, hair=BROWN, **ME)
            for k, x in enumerate((-1.1, 1.1)):
                j = abs(math.sin(t * 7 + k)) * 0.5
                noob(sc, (x, 0.12, -1.7), 0.7, mood='smile', jump=j, arm=2.5, hair=[YEL, ORNG][k], shirt=['#ff8fd1', '#2ecc71'][k])
            dog(sc, (0.6, 0.12 + abs(math.sin(t * 9)) * 0.3, -2.2), 0.55, talk=tk(t), t=t * 2)
            balloon(sc, -0.6, 2.9, -1.5, '#ff4d6d', t, 0); balloon(sc, -0.4, 3.0, -1.5, '#2f7fd6', t, 2)
            return (sc,) + cam((0, 2.0, -6.8), (0, 1.6, -1.9), t, dur, 0.12, 0.035)
        # ---- 6: surprise party planned
        if i == 6 and part == 0:
            suburb_l(sc, t, 5); crowd(sc, t, 12, n=12, xr=(-6, 6), pets=0.5, near=2.0)
            rng = np.random.default_rng(21)
            for k in range(8):
                a = k / 8 * 2 * math.pi + 0.3
                px, pz = 1.15 * math.cos(a), -1.3 + 1.15 * math.sin(a)
                yaw = math.atan2(-math.cos(a), math.sin(a)) if False else -a - math.pi / 2
                p = ME if k == 2 else rperson(rng)
                noob(sc, (px, 0.12, pz), 0.8, yaw=yaw, mood='smug' if k % 2 else 'smile', arm=0.4 + 0.2 * math.sin(t * 6 + k),
                     hair=BROWN if k == 2 else p.get('hair'), look=(0, -0.5), **{kk: v for kk, v in p.items() if kk != 'hair'})
            ang = 0.6 * t / max(dur, .1) - 0.3
            c = (4.0 * math.sin(ang), 4.2, -1.3 - 4.0 * math.cos(ang))
            return (sc,) + swoop(c, c, (0, 0.8, -1.3), (0, 0.8, -1.3), t, dur, 52, 0.0)
        if i == 6 and part == 1:
            suburb_l(sc, t, 5); crowd(sc, t, 13, n=18, xr=(-6, 6), pets=0.6, near=1.0, look_at=(-0.8, 0))
            mx = -1.0 + 0.9 * t
            mayor(sc, (mx, 0.12, -1.9), 0.95, mood='smile', arm=2.6 + 0.3 * math.sin(t * 10), walk=t * 8, swing=0.8,
                  look=(0, 0), yaw=0.0)
            return (sc,) + cam((mx + 0.4, 2.0, -6.6), (mx, 1.6, -1.9), t, dur, 0.15)
        # ---- 7: everyone so excited, hair turned bright yellow
        if i == 7 and part == 0:
            party(sc, t); crowd(sc, t, 14, n=34, xr=(-5, 5), pets=0.4, near=-2.2, walking=False, look_at=(0, 0.3),
                                mood='smile', cheer=True, hair=YEL, jump=True)
            confetti(sc, t, 30, (-3, 3), (-1.5, 2.0))
            return (sc,) + swoop((0, 3.8, -8.0), (0.6, 2.6, -6.2), (0, 1.3, 1.0), (0, 1.2, 0.5), t, dur, 52)
        if i == 7 and part == 1:
            party(sc, t); crowd(sc, t, 15, n=14, xr=(-5, 5), pets=0.4, near=1.0, walking=False, mood='smile', cheer=True, hair=YEL, jump=True)
            for k, x in enumerate((-0.85, 0.0, 0.85)):
                rng = np.random.default_rng(50 + k)
                p = rperson(rng, YEL); p['hat'] = 'hair'
                noob(sc, (x, 0.12, -1.9 - 0.2 * (k == 1)), 0.85, mood=['shock', 'smile', 'shock'][k], jump=abs(math.sin(t * 7 + k * 2)) * 0.3,
                     arm=2.5 + 0.3 * math.sin(t * 12 + k), arm2=2.5, look=(0, 0.2), **p)
            return (sc,) + cam((0, 2.1, -6.8), (0, 1.7, -1.9), t, dur, 0.18, 0.025)
        # ---- 8: mayor suspicious
        if i == 8:
            suburb_l(sc, t, 5); crowd(sc, t, 16, n=16, xr=(-5, 5), pets=0.5, near=1.0, walking=False, hair=YEL, mood='smug',
                                      look_at=(0.8, 0.6))
            sus = part == 1
            mayor(sc, (0, 0.12, -1.9), 1.0, mood='flat', lid=0.55 if sus else 0.0, look=(0.8, 0) if sus else (-0.6, 0),
                  hair=PURP if sus else '#d9d9d9', arm=0.1, arm2=1.4 if sus else 0.1)
            for k, x in enumerate((-1.2, 1.25)):
                rng = np.random.default_rng(60 + k)
                p = rperson(rng, YEL); p['hat'] = 'hair'
                noob(sc, (x, 0.12, -1.6), 0.85, mood='smug', look=(-x, 0.8), arm=0.1, hold=0.4 + 0.1 * math.sin(t * 9), **p)
            if part == 0:
                return (sc,) + swoop((1.8, 2.4, -6.0), (0.6, 2.0, -5.4), (0, 1.5, -1.9), (0, 1.5, -1.9), t, dur, 50)
            return (sc,) + cam((0.15, 2.05, -4.4), (0, 1.95, -1.9), t, dur, 0.35, 0.006, 46)
        # ---- 9: so they sent ... me
        if i == 9 and part == 0:
            suburb_l(sc, t, 5)
            crowd(sc, t, 17, n=14, xr=(-5, 5), pets=0.5, near=2.0, walking=False, hair=YEL, look_at=(0, -0.3))
            noob(sc, (0, 0.12, -1.9 - 0.3 * min(1, t / dur)), 0.95, mood='flat', look=(0, 0), arm=0.08, hair=BROWN, **ME)
            rng = np.random.default_rng(70)
            for k, x in enumerate((-1.3, -0.6, 0.6, 1.3)):
                p = rperson(rng, YEL); p['hat'] = 'hair'
                noob(sc, (x, 0.12, -1.0 - 0.3 * abs(x)), 0.85, mood='smile', hold=1.0, arm=0.1, look=(-x * 0.6, -0.2), **p)
            return (sc,) + cam((0, 2.2, -6.2), (0, 1.3, -1.6), t, dur, 0.3, 0.015)
        if i == 9 and part == 1:
            suburb_l(sc, t, 5); crowd(sc, t, 18, n=10, xr=(-5, 5), pets=0.5, near=2.0, walking=False, hair=YEL)
            noob(sc, (0, 0.12, -2.2), 1.0, mood='flat', look=(0, 0), arm=0.08, hair=BROWN, **ME)
            return (sc,) + cam((0, 2.05, -4.1), (0, 1.98, -2.2), t, dur, 0.3, 0.0, 42)
        # ---- 10: plain brown hair, total poker face
        if i == 10 and part == 0:
            suburb_l(sc, t, 8); crowd(sc, t, 19, n=18, xr=(-6, 6), pets=0.6, near=1.0, hair=YEL)
            x0 = -0.5 + 0.8 * t
            noob(sc, (x0 - 0.55, 0.12, -1.9), 0.9, yaw=0.25, mood='flat', look=(0, 0), walk=t * 8, swing=0.8, hair=BROWN, **ME)
            mayor(sc, (x0 + 0.55, 0.12, -1.85), 0.95, yaw=-0.25, mood='smug', lid=0.4, look=(-1, 0), walk=t * 8 + 1, swing=0.8,
                  hair=PURP)
            return (sc,) + cam((x0 + 0.2, 2.0, -7.2), (x0, 1.6, -1.9), t, dur, 0.15)
        if i == 10 and part == 1:
            suburb_l(sc, t, 8); crowd(sc, t, 20, n=12, xr=(-6, 6), pets=0.6, near=1.0, hair=YEL)
            mayor(sc, (0.95, 0.12, -1.6), 0.95, mood='smug', lid=0.5, look=(-1, 0), hair=PURP)
            noob(sc, (-0.15, 0.12, -1.95), 1.0, mood='flat', look=(0, 0), lid=0.3, hair=BROWN, **ME)
            return (sc,) + cam((0.0, 2.05, -4.3), (0.1, 1.95, -1.95), t, dur, 0.3, 0.006, 44)
        # ---- 11: SURPRISE! mayor's hair every color
        if i == 11 and part == 0:
            party(sc, t)
            crowd(sc, t, 21, n=30, xr=(-4.5, 4.5), pets=0.4, near=-0.5, walking=False, look_at=(0, -0.4), mood='smile',
                  cheer=True, hair=YEL, jump=True, avoid=(0, 1.3, 0.5))
            mayor(sc, (0, 0.12, -1.9), 0.95, yaw=math.pi, mood='shock', arm=1.0, arm2=1.0, hair=rainbow(t, 14))
            confetti(sc, t, 50, (-3, 3), (-2.5, 2.0))
            return (sc,) + swoop((-1.2, 2.0, -5.4), (0.6, 2.6, -6.4), (0, 1.4, 0.8), (0, 1.3, 0.5), t, dur, 54)
        if i == 11 and part == 1:
            party(sc, t)
            crowd(sc, t, 22, n=16, xr=(-4, 4), pets=0.4, near=1.0, walking=False, mood='smile', cheer=True, hair=YEL, jump=True)
            mayor(sc, (0, 0.12, -1.9), 1.0, mood='shock', arm=2.2 + 0.2 * math.sin(t * 20), arm2=2.2, hair=rainbow(t, 14),
                  jump=abs(math.sin(t * 9)) * 0.1)
            confetti(sc, t, 40, (-1.5, 1.5), (-2.6, -0.5))
            return (sc,) + cam((0, 2.1, -5.6), (0, 1.8, -1.9), t, dur, 0.25, 0.03)
        # ---- 12: then I saw the cake... rainbow
        if i == 12 and part == 0:
            party(sc, t)
            crowd(sc, t, 23, n=16, xr=(-4, 4), pets=0.4, near=1.0, walking=False, mood='smile', cheer=True, hair=YEL, jump=True)
            table(sc, 0, 0.75, -1.6)
            cake(sc, (0, 0.79, -1.6), 0.9, t)
            mayor(sc, (1.3, 0.12, -1.2), 0.85, mood='smile', arm=0.6, look=(-1, -0.4), hair=rainbow(t, 6))
            return (sc,) + swoop((0, 1.6, -4.8), (0.2, 1.35, -3.6), (0, 1.0, -1.6), (0, 1.05, -1.6), t, dur, 50)
        if i == 12 and part == 1:
            party(sc, t)
            crowd(sc, t, 24, n=24, xr=(-4.5, 4.5), pets=0.5, near=1.0, walking=False, mood='shock', cheer=True, hair=YEL,
                  jump=True, look_at=(0, -0.3))
            noob(sc, (0, 0.12, -1.9), 1.0, mood='smile', arm=2.6 + 0.2 * math.sin(t * 12), arm2=2.6, look=(0, 0.2),
                 jump=abs(math.sin(t * 6)) * 0.25, hair=rainbow(t, 12), **ME)
            mayor(sc, (1.25, 0.12, -1.55), 0.85, mood='shock', arm=2.3, arm2=2.3, look=(-1, 0), hair=rainbow(t + 0.3, 12))
            noob(sc, (-1.25, 0.12, -1.55), 0.85, mood='shock', arm=2.4, arm2=2.4, look=(1, 0), **dict(GRANNY, hair=PINK))
            confetti(sc, t, 60, (-2.2, 2.2), (-2.6, 0.5))
            return (sc,) + swoop((0, 2.6, -7.0), (0.3, 2.1, -5.4), (0, 1.5, -1.9), (0, 1.5, -1.9), t, dur, 52, 0.02)
        raise ValueError((i, part))
    return b


def shots():
    """list of (line, part, start_in_line, dur)"""
    out = []
    for i in range(N):
        if i in SPLIT:
            ts = WT[i][SPLIT[i]][1] - 0.05
            ts = round(ts * FPS) / FPS
            out += [(i, 0, 0.0, ts), (i, 1, ts, D[i] - ts)]
        else:
            out.append((i, 0, 0.0, D[i]))
    return out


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


BUBBLES = {  # (line, part): [(world pos, text, t0, t1)] times are within the shot
    (2, 0): [((0.05, 1.75, -2.05), 'ugh... monday', 0.25, 9)],
    (8, 1): [((0.0, 2.75, -1.9), 'hmmm...', 0.15, 9)],
    (10, 0): [(None, 'nice weather, huh?', 0.2, 9)],
    (12, 1): [((-1.2, 2.5, 1.0), 'NO WAY!!', 0.1, 9), ((1.2, 2.5, 1.0), 'FINALLY!', 0.35, 9)],
}


def bubble(ctx, x, y, text, size=40):
    ctx.select_font_face('Poppins', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    e = ctx.text_extents(text)
    w, h = e[4] + size * 1.0, size * 1.55
    bx, by = x - w / 2, y - h - size * 0.45
    r = h / 2.2
    ctx.new_sub_path()
    ctx.arc(bx + w - r, by + r, r, -math.pi / 2, 0); ctx.arc(bx + w - r, by + h - r, r, 0, math.pi / 2)
    ctx.line_to(x + size * 0.3, by + h); ctx.line_to(x, by + h + size * 0.4); ctx.line_to(x - size * 0.3, by + h)
    ctx.arc(bx + r, by + h - r, r, math.pi / 2, math.pi); ctx.arc(bx + r, by + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()
    ctx.set_source_rgba(1, 1, 1, 0.94); ctx.fill_preserve()
    ctx.set_source_rgba(0, 0, 0, 0.18); ctx.set_line_width(3); ctx.stroke()
    ctx.move_to(x - e[4] / 2, by + h / 2 + e[3] / 2 - 2)
    ctx.set_source_rgb(0.12, 0.12, 0.14); ctx.show_text(text)


def overlay(i, off, build):
    def f(ctx, t):
        tl = t + off
        part = 0 if off == 0 else 1
        if i in (7, 11, 12):
            sc, c, g, fov = build(t)
            px, py, z = project((0, 2.85, 1.2 + 1.6), c, g, fov)
            if z > 0.3:
                ctx.select_font_face('Poppins', 0, 1)
                ctx.set_font_size(max(8, 0.48 / (2 * z * math.tan(math.radians(fov) / 2)) * H))
                txt = 'SURPRISE!'
                e = ctx.text_extents(txt)
                ctx.move_to(px - e[4] / 2, py + e[3] / 2); ctx.set_source_rgb(.85, .1, .45); ctx.show_text(txt)
        bl = BUBBLES.get((i, part), [])
        if bl:
            sc, c, g, fov = build(t)
            for wp, txt, t0, t1 in bl:
                if t0 <= t < t1:
                    if wp is None:  # mayor walking beside me (line 10)
                        wp = (-0.5 + 0.8 * t + 0.55, 2.55, -1.85)
                    px, py, z = project(wp, c, g, fov)
                    if z > 0.2:
                        bubble(ctx, px, py, txt, size=46)
        word_caption(ctx, i, tl)
    return f


def whoosh(dur=0.25, vol=0.18):
    n = int(SR * dur); t = np.arange(n) / SR
    noise = np.random.default_rng(1).normal(0, 1, n)
    k = np.exp(-((t - dur * 0.4) / (dur * 0.25)) ** 2)
    # crude band-pass via moving average difference
    a = np.convolve(noise, np.ones(8) / 8, 'same') - np.convolve(noise, np.ones(40) / 40, 'same')
    return (a * k * vol).astype(np.float32)


def beat(total, bpm=140):
    out = np.zeros(int(SR * (total + 1)), np.float32)
    b = 60 / bpm
    t = 0.0; i = 0
    notes = [0, 4, 7, 12, 7, 4, 9, 5]
    while t < total:
        a = int(t * SR)
        kick = np.sin(2 * np.pi * np.cumsum(np.linspace(120, 45, int(SR * 0.12))) / SR) * np.exp(-np.arange(int(SR * 0.12)) / (SR * 0.04)) * 0.35
        if i % 2 == 0:
            out[a:a + len(kick)] += kick[:len(out) - a]
        else:
            hh = np.random.default_rng(i).normal(0, 0.05, int(SR * 0.04)) * np.exp(-np.arange(int(SR * 0.04)) / (SR * 0.01))
            out[a:a + len(hh)] += hh[:len(out) - a]
        s = pluck(523.25 * 2 ** (notes[i % 8] / 12), b, 0.07)
        out[a:a + len(s)] += s[:len(out) - a]
        t += b / 2; i += 1
    return out[:int(SR * total)]


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    mode = sys.argv[1]
    SH = shots()
    print('total', round(sum(D), 2), 'shots', len(SH))
    if mode == 'stills':
        rw = int(sys.argv[2]) if len(sys.argv) > 2 else 270
        os.environ['SPP'] = '1'
        ims = []
        for (i, part, off, dur) in SH:
            b = build_shot(i, part, dur)
            st = render_scene(f'{OUT}/st.png', 0, b, overlay(i, off, b), rw=rw, rh=rw * 16 // 9, times=[dur * 0.6])
            ims.append(cv2.resize(st[0], (216, 384)))
        while len(ims) % 10:
            ims.append(np.zeros_like(ims[0]))
        cv2.imwrite(f'{OUT}/sheet.jpg', np.vstack([np.hstack(ims[k:k + 10]) for k in range(0, len(ims), 10)]))
    else:
        os.environ['SPP'] = os.environ.get('SPP', '2')
        files = []
        for n_, (i, part, off, dur) in enumerate(SH):
            f = f'{OUT}/shot{n_:02d}.mp4'
            if not os.path.exists(f):
                b = build_shot(i, part, dur)
                render_scene(f, dur, b, overlay(i, off, b), rw=576, rh=1024, fps=FPS)
            files.append(f)
        total = sum(D)
        a = beat(total) * 0.5
        st = 0.0
        for i in range(N):
            v = load_wav(f'{OUT}/vo2/p{i}.wav'); s0 = int(VB[i][0] * SR)
            v = v[s0:]
            p = int((st + LEAD) * SR); a[p:p + len(v)] += v[:len(a) - p] * 1.15
            st += D[i]
        t0 = 0.0
        for (i, part, off, dur) in SH[1:]:
            pass
        cut = 0.0
        for (i, part, off, dur) in SH:
            if cut > 0:
                w = whoosh(); s = int(max(0, cut - 0.1) * SR); a[s:s + len(w)] += w[:len(a) - s]
            cut += dur
        for bt in (sum(D[:11]) + WT[11][1][1],):
            bb = boing(); s = int(bt * SR); a[s:s + len(bb)] += bb * 0.6
        a /= max(1, np.abs(a).max() / 0.95)
        write_wav(f'{OUT}/audio.wav', a)
        finish(files, f'{OUT}/audio.wav', f'{OUT}/final.mp4')
