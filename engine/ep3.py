import math, sys, os
import numpy as np, cv2
import cairocffi as cairo
import yarn3d
from yarn3d import Scene, render_scene, rotm, W, H
from blocks import *
from r15 import avatar, town_life, WHITE
noob = avatar
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from knit import load_wav, boing, write_wav, finish, SR, pluck
yarn3d.RENDERER = 'block'
yarn3d.BLOOM = True

OUT = 'ep3'
FPS = 30
LINES = ["In this town, every pet can talk.", "Grandma's goldfish gives stock tips.",
         "The mailman's dog does stand-up comedy.", "And Mochi the cat runs a podcast.",
         "Every pet talks. Except mine.", "This is Kevin. Kevin is a rock.",
         "Kevin has never said a single word.",
         "So when the town held a contest to see who could keep a secret, I entered Kevin.",
         "The goldfish blabbed in three seconds.", "The dog turned it into a joke.",
         "Mochi sold it on her podcast.", "Kevin? Kevin still hasn't told anyone.", "Today, Kevin is the mayor."]
N = len(LINES)
SPLIT = {0: 3, 2: 4, 4: 3, 5: 3, 7: 14, 11: 1}   # word index where a second camera angle starts


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.14) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 1.4) * FPS) / FPS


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


SHIRTS = ['#1f8fff', '#ff4d4d', '#ffd23f', '#7d3cff', '#2ecc71', '#ff8fd1', '#ffffff', '#222222', '#ff8c1a', '#14b8a6']
PANTS = ['#3d9a3d', '#2c3e66', '#222222', '#5a3d2b', '#7a7a80', '#1f4fa8']
HATS = [None, 'hair', 'cap', 'beanie', 'bun', 'hair', 'hair']
GRANNY = dict(skin=WHITE, shirt='#a05ad6', pants='#6a5a8a', hat='long', hair='#e9e7e3', jacket='#d9c7f0', glasses=True, denim=False)
MAIL = dict(skin='#a8693f', shirt='#3f7fd8', pants='#22325a', hat='mail', denim=False)
ME = dict(skin=WHITE, shirt='#2f7fd6', jacket='#1c1c1e', pants='#2b3f5c', hat='hair', hair='#b5541e')


JACKETS = [None, None, '#1c1c1e', '#3a6fb0', '#5a3d2b', '#2e7d32', None]
SKINS15 = [WHITE, WHITE, WHITE, '#f5cd8f', '#a8693f', '#6e4429', WHITE]


def rperson(rng, hair=None):
    return dict(skin=SKINS15[rng.integers(len(SKINS15))], shirt=SHIRTS[rng.integers(len(SHIRTS))],
                pants=['#2b3f5c', '#1f2a44', '#7a2a3a', '#3a3a3a', '#5a6f8a', '#22301c'][rng.integers(6)],
                hat=['hair', 'hair', 'bun', 'long', 'cap', 'beanie', 'hair'][rng.integers(7)],
                hair=hair or ['#b5541e', '#d94a1a', '#3b2414', '#111111', '#e8c26a', '#7a3b1b'][rng.integers(6)],
                hatcol=SHIRTS[rng.integers(len(SHIRTS))], jacket=JACKETS[rng.integers(len(JACKETS))],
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


def town_square(sc, t, seed):
    suburb_l(sc, t, seed, cars=False)
    stage(sc, 1.2)


def build_shot(i, part, dur):
    def b(t):
        sc = Scene()
        if i == 0 and part == 0:
            suburb_l(sc, t, 0); crowd(sc, t, 1, n=26, xr=(-8, 8), pets=0.6, far=6)
            return (sc,) + zoom_in(t, dur, (0, 2.2, -7.5), (0, 1.0, 0.5))   # far-away town view zooming in
        if i == 0 and part == 1:
            suburb_l(sc, t, 0); crowd(sc, t, 2, n=18, xr=(-4, 4), pets=1.0, near=-1.0)
            dog(sc, (-0.6, 0.12, -1.9), 0.75, talk=tk(t), t=t); cat(sc, (0.7, 0.12, -1.9), 0.7, talk=tk(t, 1), t=t)
            return (sc,) + cam((0, 1.4, -6.0), (0, 0.8, 0), t, dur, 0.2)
        if i == 1:
            suburb_l(sc, t, 2); crowd(sc, t, 3, n=16, xr=(-5, 5), pets=0.5, near=1.0)
            a = noob(sc, (-0.55, 0.12, -1.9), 0.95, mood='flat', look=(1, 0), arm=0.1, arm2=0.5, **GRANNY)
            sc.box((0.45, 0.45, -1.9), (0.3, 0.33, 0.3), '#8b5a2b', SMOOTH, round_=0.02)
            fishbowl(sc, (0.45, 0.78, -1.9), 0.8, talk=tk(t), t=t)
            return (sc,) + cam((0, 1.55, -5.4), (0, 1.15, -1.9), t, dur, 0.3)
        if i == 2:
            suburb_l(sc, t, 4)
            sc.box((0.2, 0.32, -1.6), (0.4, 0.2, 0.35), '#8b5a2b', SMOOTH, round_=0.02)
            dog(sc, (0.2, 0.52, -1.7), 0.85, talk=tk(t), t=t, look=(-0.5, 0.3))
            mic(sc, (-0.25, 1.35, -1.95), 1.0)
            rng = np.random.default_rng(9)
            for k in range(9):
                ang = -2.4 + k * 0.6
                px, pz = 0.2 + 2.0 * math.cos(ang), -1.6 + 1.6 * math.sin(ang) + 1.6
                if pz < -1.8:
                    continue
                noob(sc, (px, 0.0, pz), 0.8, mood='shock' if part else 'smile', arm=2.4 + 0.3 * math.sin(t * 14 + k) if part else 0.1,
                     look=(-(px - 0.2), 0), **(MAIL if k == 4 else rperson(rng)))
            crowd(sc, t, 5, n=10, xr=(-6, 6), pets=0.4, near=3.0)
            if part == 0:
                return (sc,) + cam((0, 1.3, -5.0), (0, 0.9, -1.6), t, dur, 0.2)
            return (sc,) + cam((0.2, 3.2, -6.0), (0.2, 1.1, 0.6), t, dur, 0.2, 0.02)
        if i in (3, 10):
            if i == 3:
                suburb_l(sc, t, 1)
                crowd(sc, t, 6, n=18, xr=(-5, 5), pets=0.6, near=-1.0)
                sc.box((0.1, 0.62, -1.3), (0.55, 0.03, 0.4), '#f2f2f2', SMOOTH, round_=0.02)
                sc.cap((0.1, 0, -1.3), (0.1, 0.6, -1.3), 0.05, '#333333', mat=PLASTIC)
                cat(sc, (0.25, 0.65, -1.3), 0.8, talk=tk(t), phones=True, lid=0.3, t=t)
                mic(sc, (-0.25, 1.25, -1.55), 0.6)
                return (sc,) + cam((0, 1.4, -4.4), (0, 1.0, -1.3), t, dur, 0.25)
            town_square(sc, t, 5)
            crowd(sc, t, 7, n=0)
            cat(sc, (0.15, 0.6, 1.7), 0.95, talk=tk(t), phones=True, lid=0.3, t=t)
            mic(sc, (-0.3, 1.3, 1.45), 0.75)
            return (sc,) + cam((0, 1.5, -1.7), (0, 1.0, 1.7), t, dur, 0.3, 0.015)
        if i == 4 and part == 0:
            suburb_l(sc, t, 3); crowd(sc, t, 8, n=28, xr=(-6, 6), pets=1.0, near=-2.2)
            return (sc,) + cam((0, 2.4, -7.5), (0, 0.8, 0.5), t, dur, 0.25)
        if i == 4 and part == 1:
            suburb_l(sc, t, 3); crowd(sc, t, 8, n=20, xr=(-6, 6), pets=1.0, near=1.0)
            a = noob(sc, (0, 0.12, -1.9), 1.0, mood='flat', look=(0, -1), hold=1.0, arm=-0.3, lid=0.4, **ME)
            h = (np.array(a['hand-1']) + np.array(a['hand1'])) / 2
            rock(sc, (h[0], h[1] - 0.14, h[2] - 0.05), 0.6)
            return (sc,) + cam((0, 1.6, -5.3), (0, 1.2, -1.9), t, dur, 0.25)
        if i == 5:
            suburb_l(sc, t, 3); crowd(sc, t, 10, n=12, xr=(-5, 5), pets=0.6, near=2.0)
            rock(sc, (0, 0.13, -1.9), 0.9)
            if part == 0:
                return (sc,) + cam((0, 0.9, -3.6), (0, 0.45, -1.9), t, dur, 0.2)
            return (sc,) + cam((0.1, 0.6, -3.25), (0, 0.38, -1.9), t, dur, 0.2, 0.0, 44)
        if i == 6:
            suburb_l(sc, t, 6); crowd(sc, t, 11, n=22, xr=(-6, 6), pets=1.0, near=0.0)
            noob(sc, (-0.45, 0.12, -1.9), 0.9, mood='flat', look=(1, -0.6), lid=0.1 + 0.4 * min(1, t / dur), arm=0.08, **ME)
            rock(sc, (0.45, 0.13, -2.05), 0.65, look=(-1, 0))
            return (sc,) + cam((0, 1.3, -4.8), (0, 0.9, -1.9), t, dur, 0.25)
        if i == 7:
            town_square(sc, t, 7)
            fishbowl(sc, (-1.5, 0.6, 1.9), 0.6, t=t); dog(sc, (-0.6, 0.6, 1.9), 0.65, t=t)
            cat(sc, (0.3, 0.6, 1.9), 0.6, phones=True, t=t)
            rng = np.random.default_rng(12)
            for r in range(3):
                for k in range(9):
                    x = -3.2 + k * 0.8 + 0.4 * (r % 2)
                    noob(sc, (x, 0.0, -0.6 - r * 0.9), 0.75, yaw=math.pi, mood='smile', arm=0.1 + 0.3 * abs(math.sin(t * 5 + k)), **rperson(rng))
            if part == 0:
                return (sc,) + cam((0, 3.4, -6.5), (0, 1.3, 1.0), t, dur, 0.15, 0.0, 52)
            a = noob(sc, (1.0, 0.6, 1.6), 0.85, mood='smile', look=(-0.6, 0), hold=1.0, arm=-0.3, **ME)
            h = (np.array(a['hand-1']) + np.array(a['hand1'])) / 2
            rock(sc, (h[0], h[1] - 0.12, h[2] - 0.05), 0.5)
            return (sc,) + cam((0.6, 1.9, 0.0), (0.95, 1.35, 1.6), t, dur, 0.2, 0.015)
        if i == 8:
            town_square(sc, t, 7)
            fishbowl(sc, (0, 0.6, 1.5), 1.0, talk=tk(t, 0, 26), t=t * 2, shake=1.0)
            return (sc,) + cam((0, 1.15, -0.6), (0, 0.95, 1.5), t, dur, 0.35, 0.025)
        if i == 9:
            town_square(sc, t, 7)
            dog(sc, (0.2, 0.6, 1.6), 1.0, talk=tk(t), t=t, look=(-0.4, 0.2))
            mic(sc, (-0.3, 1.45, 1.3), 1.0)
            return (sc,) + cam((0, 1.35, -1.0), (0, 1.1, 1.6), t, dur, 0.3, 0.015)
        if i == 11 and part == 0:
            town_square(sc, t, 7)
            spotlight(sc, 0, 0.6, 1.5, 0.5)
            rock(sc, (0, 0.61, 1.5), 1.0)
            return (sc,) + cam((0, 1.0, -0.3), (0, 0.75, 1.5), t, dur, 0.3, 0.0)
        if i == 11 and part == 1:
            town_square(sc, t, 7)
            spotlight(sc, 0, 0.6, 1.5, 0.5)
            rock(sc, (0, 0.61, 1.5), 0.8)
            rng = np.random.default_rng(12)
            for r in range(3):
                for k in range(9):
                    x = -3.2 + k * 0.8 + 0.4 * (r % 2)
                    noob(sc, (x, 0.0, -0.6 - r * 0.9), 0.75, yaw=math.pi, mood='shock', **rperson(rng))
            return (sc,) + cam((0, 2.1, 2.6), (0, 0.9, -1.5), t, dur, 0.15, 0.0, 52)
        if i == 12:
            suburb_l(sc, t, 0, cars=False)
            sc.box((0, 0.45, 0.4), (0.5, 0.45, 0.35), '#1f4fa8', SMOOTH, round_=0.03)
            sc.box((0, 0.95, 0.4), (0.55, 0.05, 0.4), '#f4c430', PLASTIC, round_=0.02)
            rock(sc, (0, 1.0, 0.35), 0.9, hat=True, sash=True, mood='smug')
            noob(sc, (-0.95, 0.0, -0.4), 0.85, mood='smile', arm=2.5 + 0.3 * math.sin(t * 12), arm2=2.6, look=(1, 0), **ME)
            a = noob(sc, (1.0, 0.0, -0.2), 0.85, mood='shock', arm=2.5, arm2=2.7, look=(-1, 0), **GRANNY)
            noob(sc, (-1.7, 0.0, 0.5), 0.85, mood='smile', arm=2.4 + 0.3 * math.sin(t * 11), look=(1, 0), **MAIL)
            crowd(sc, t, 14, n=44, xr=(-6, 6), pets=0.5, near=-0.5, walking=False, look_at=(0, 0), mood='smile', cheer=True)
            rng = np.random.default_rng(3)
            cols = ['#ff3b3b', '#ffd23f', '#3f7fe0', '#2ecc71', '#ff8fd1', '#ffffff']
            for k in range(40):
                x0, z0, sp, ph = rng.uniform(-2.0, 2.0), rng.uniform(-1.5, 1.5), rng.uniform(0.7, 1.3), rng.uniform(0, 4.5)
                y = 4.5 - ((t * sp + ph) % 4.5)
                sc.box((x0 + 0.15 * math.sin(t * 3 + k), y, z0), (0.05, 0.035, 0.006), cols[k % 6], SMOOTH, round_=0.005,
                       R=rotm(t * 4 + k, k, t * 3))
            return (sc,) + cam((0, 2.3, -6.0), (0, 1.15, 0.3), t, dur, 0.2, 0.0)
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
    (0, 1): [((-0.6, 1.0, -1.9), 'Morning!!', 0.0, 9), ((0.7, 1.0, -1.9), 'lovely day :)', 0.15, 9)],
    (1, 0): [((0.45, 1.75, -1.9), 'BUY LOW!!', 0.2, 9)],
    (2, 0): [((0.2, 1.5, -1.7), 'so a cat walks into a bar...', 0.1, 9)],
    (3, 0): [((0.25, 1.75, -1.3), 'welcome back to the pod', 0.1, 9)],
    (4, 0): [((-2.0, 2.0, -1.9), 'yo', 0.1, 9), ((1.6, 2.0, -1.9), 'hey!!', 0.25, 9)],
    (5, 1): [((0.0, 0.95, -1.9), '...', 0.3, 9)],
    (6, 0): [((0.45, 0.85, -2.05), '...', 0.5, 9)],
    (8, 0): [((0.0, 1.75, 1.5), 'THE SECRET IS', 0.0, 9)],
    (9, 0): [((0.2, 1.75, 1.6), 'knock knock, who has a secret', 0.05, 9)],
    (10, 0): [((0.15, 1.85, 1.7), 'this episode: THE SECRET', 0.05, 9)],
    (11, 0): [((0.0, 1.45, 1.5), '...', 0.4, 9)],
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
        if i in (7, 8, 9, 10, 11):
            sc, c, g, fov = build(t)
            px, py, z = project((0, 2.85, 1.2 + 1.6), c, g, fov)
            if z > 0.3:
                ctx.select_font_face('Poppins', 0, 1)
                ctx.set_font_size(max(8, 0.42 / (2 * z * math.tan(math.radians(fov) / 2)) * H))
                txt = 'SECRET CONTEST'
                e = ctx.text_extents(txt)
                ctx.move_to(px - e[4] / 2, py + e[3] / 2); ctx.set_source_rgb(.7, .1, .1); ctx.show_text(txt)
        bl = BUBBLES.get((i, 0 if off == 0 else 1), [])
        if bl:
            sc, c, g, fov = build(t)
            for wp, txt, t0, t1 in bl:
                if t0 <= t < t1:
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
        for bt in (sum(D[:12]) + 0.05,):
            bb = boing(); s = int(bt * SR); a[s:s + len(bb)] += bb * 0.6
        a /= max(1, np.abs(a).max() / 0.95)
        write_wav(f'{OUT}/audio.wav', a)
        finish(files, f'{OUT}/audio.wav', f'{OUT}/final.mp4')
