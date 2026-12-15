import math, sys, os
import numpy as np, cv2
import cairocffi as cairo
import yarn3d
from yarn3d import Scene, render_scene, rotm, W, H
from blocks import *
from blocks import FRONT_Z, BACK_Z, YARD_Z, LANES, ROAD_C
from r15 import avatar, town_life, WHITE, flowers, balloon, bench, car, bird, lamp, mailbox
import voxcast as vc
noob = avatar
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from knit import load_wav, boing, write_wav, finish, SR, pluck
yarn3d.RENDERER = 'block'
yarn3d.BLOOM = True

OUT = 'ep7'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time someone waves at you, you get a coin.',
         'The baker earns forty coins a day. The puppy earns three hundred.',
         'Nobody here has lowered an arm since 1987.',
         'The richest kid is Brody. He waves at mirrors for passive income.',
         'He rides a golden scooter. No hands. For business.',
         "Then there's Ollie. He picks up the trash at five in the morning.",
         'The town is asleep. His best customer is a mailbox.',
         'His truck is held together with tape and optimism.',
         'One morning, I woke up early. Do not recommend.',
         'He waved at every house. The houses did not wave back.',
         'He counted his coins. Three. One was a button.',
         'So I made a group chat called Operation Wave.',
         'Alarms at four fifty-nine. Grandma asked if robes count.',
         'Next morning, the truck turned onto our street.',
         'Every porch light came on. Like a polite ambush.',
         'Grandmas waved. Kids waved. Dogs waved, for tax reasons.',
         'Coins fell so hard, Ollie opened an umbrella.',
         "New truck. The horn plays a song. It's a little much.",
         'Now everyone waves at five. Ollie says the tears are allergies.',
         'Even Brody. In bunny slippers. Photos are extra.']
N = len(LINES)
SPLIT = {1: 7, 3: 5, 5: 8, 6: 4, 8: 6, 9: 5, 10: 4, 12: 4, 15: 4, 16: 4, 17: 2, 18: 5, 19: 2}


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




# ---------------------------------------------------------------- cast for this episode (voxel)
GOLD = '#f5c518'
ME = dict(skin='#e9b98f', shirt='#14b8a6', pants='#2b3f5c', hat='hair', hair='#6b4226')
ME_PJ = dict(ME, shirt='#9fc5e8', stripes='#ffffff', pants='#9fc5e8')
OLLIE = dict(skin='#8a5a3a', shirt='#f4f4f0', jacket='#ff8c1a', pants='#2f5a3a', hat='cap', hatcol='#2f8a45', hair='#1a1410')
BRODY = dict(skin='#f2c9a8', shirt='#f5c518', pants='#ffffff', hat='hair', hair='#e8c26a', glasses=True)
BRODY_PJ = dict(BRODY, shirt='#ff8fd1', stripes='#ffffff', pants='#ff8fd1', glasses=False, shoes='#f6b8c8')
BAKER = dict(skin='#d99a6c', shirt='#f4f2ec', pants='#2a2a30', hat='chef', hatcol='#ffffff', hair='#3b2414')
GRAN = dict(skin='#f0c8a8', shirt='#d9c7f0', stripes='#ffffff', pants='#d9c7f0', hat='bun', hair='#e9e7e3', glasses=True)
PJ_COLS = ['#9fc5e8', '#ffd6e0', '#c8f0c0', '#fff1a8', '#d9c7f0', '#ffcf9f']
VS = vc.VOX_SCALE
NIGHT = (0.42, 0.48, 0.82)         # multiply tint for the 5 a.m. shots


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def pj(rng):
    c = PJ_COLS[rng.integers(len(PJ_COLS))]
    p = rperson(rng)
    p.update(shirt=c, pants=c, stripes='#ffffff', jacket=None)
    if p['hat'] == 'cap':
        p['hat'] = 'beanie'
    return p


def coin_pop(sc, p, t, t0=0.0, s=1.3):
    """a coin that pops up above someone's head (clink!) and spins."""
    if t < t0:
        return
    k = min(1.0, (t - t0) / 0.25)
    y = p[1] + 0.5 * (1 - (1 - k) ** 2)
    coin(sc, (p[0], y, p[2] - 0.1), t, 0, s)
    sparkle(sc, (p[0], y, p[2] - 0.1), t, 5, 0.25, 0.7)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def scooter(sc, x, y, z, yaw=0.0):
    sc.push((x, y, z), rotm(yaw, 0, 0), 1.0)
    V(sc, (0, 0.14, 0), (1.2, 0.07, 0.34), GOLD, 'metal')                      # deck
    for wx in (-0.5, 0.5):
        V(sc, (wx, 0.08, 0), (0.18, 0.18, 0.12), '#2a2a30', 'ribs')
    V(sc, (0.55, 0.65, 0), (0.07, 1.05, 0.07), GOLD, 'metal')                  # column
    V(sc, (0.55, 1.18, 0), (0.07, 0.07, 0.62), GOLD, 'metal')                  # handlebar
    for sz in (-0.3, 0.3):
        V(sc, (0.55, 1.18, sz), (0.09, 0.09, 0.12), '#2a2a30')
    sc.pop()


def brody(sc, pos, s=0.9, yaw=0.0, ride=True, shades=True, **kw):
    if ride:
        scooter(sc, pos[0], pos[1] - 0.12, pos[2], yaw - math.pi / 2)
        pos = (pos[0], pos[1] + 0.08, pos[2])
    kk = dict(BRODY); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    if shades:
        V(sc, face_off(a['head'], s, yaw, (0, 0.05, -0.31)), (0.5 * s, 0.1 * s, 0.03 * s), '#1c1c22', 'metal', R=rotm(yaw, 0, 0))  # shades
    return a


def slippers(sc, pos, s, yaw=0.0, t=0.0):
    """pink bunny slippers over a person's shoes."""
    sc.push(pos, rotm(yaw, 0, 0), s)
    for sx in (-0.23, 0.23):
        V(sc, (sx, 0.08, -0.08), (0.5, 0.18, 0.62), '#f6b8c8', 'fur')
        for ex in (-0.09, 0.09):
            V(sc, (sx + ex, 0.3 + 0.02 * math.sin(t * 6 + sx * 9), -0.26), (0.08, 0.26, 0.05), '#f6b8c8', 'fur')
            V(sc, (sx + ex, 0.3 + 0.02 * math.sin(t * 6 + sx * 9), -0.29), (0.04, 0.18, 0.01), '#ff8fa8')
            V(sc, (sx + ex, 0.13, -0.395), (0.05, 0.06, 0.01), '#1d1d22')
        V(sc, (sx, 0.09, -0.4), (0.06, 0.04, 0.01), '#ff6f91')
    sc.pop()


def truck(sc, x, z, t, new=False, ollie_on=False, wave=0.0, honk=0.0):
    """garbage truck, cab toward +x. old = dented green with tape; new = shiny blue with sparkles."""
    sc.push((x, 0, z), None, 1.0)
    body = '#3e9a52' if not new else '#2f7fd6'
    V(sc, (-0.5, 1.15, 0), (3.0, 1.7, 1.6), body, 'plank' if not new else 'clean')
    V(sc, (-2.05, 1.15, 0), (0.12, 1.8, 1.65), '#6a6a72', 'metal')               # back hopper rim
    V(sc, (1.55, 0.95, 0), (1.1, 1.3, 1.55), '#f4f1ea' if not new else '#ffffff', 'clean')   # cab
    V(sc, (1.75, 1.3, 0), (0.7, 0.5, 1.57), '#8fc3e6', 'clean')                 # windows
    V(sc, (2.12, 0.5, 0), (0.06, 0.25, 1.6), '#2a2a30', 'metal')
    for sz in (-0.6, 0.6):
        V(sc, (2.12, 0.78, sz), (0.04, 0.16, 0.22), '#fff6c8', glow=True)
    for wx in (-1.5, -0.2, 1.5):
        for sz in (-0.82, 0.82):
            V(sc, (wx, 0.32, sz), (0.64, 0.64, 0.12), '#1c1c1e', 'ribs')
            V(sc, (wx, 0.32, sz * 1.05), (0.24, 0.24, 0.03), '#b0b0b8', 'metal')
    label(sc, (-0.5, 1.45, -0.83), 'TOWN TRASH' if not new else "OLLIE'S TRUCK", 0.24, (1, 1, 1))
    if not new:
        for k, (tx, ty) in enumerate(((-1.4, 0.8), (0.2, 1.75), (1.2, 0.55), (-0.4, 0.62))):   # tape X's
            for sg in (-1, 1):
                V(sc, (tx, ty, -0.82), (0.5, 0.09, 0.01), '#c8c8c0', 'ribs', R=rotm(0, 0, sg * 0.7))
        V(sc, (2.1, 0.32, -0.6), (0.06, 0.12, 0.3), '#c8c8c0')
        V(sc, (-1.1, 2.06, 0.2), (0.6, 0.06, 0.5), '#5a5a62', 'metal', R=rotm(0.3, 0, 0.15))   # loose lid
    else:
        V(sc, (-0.5, 0.55, -0.81), (3.0, 0.12, 0.01), '#ffd23f')
        sparkle(sc, (0.0, 1.6, -1.0), t, 8, 1.1, 1.4)
    if ollie_on:
        a = noob(sc, (-2.25, 0.35, -0.55), 0.85, 0.0, mood='smile', arm=0.2, arm2=2.0 + wave * 0.5 * math.sin(t * 10),
                 look=(0.3, 0.2), **OLLIE)
    sc.pop()


def bag(sc, p, s=1.0):
    V(sc, p, (0.36 * s, 0.42 * s, 0.32 * s), '#2a2a30', 'ribs')
    V(sc, (p[0], p[1] + 0.24 * s, p[2]), (0.12 * s, 0.1 * s, 0.1 * s), '#2a2a30')


def ollie(sc, pos, s=0.95, yaw=0.0, hold_bag=False, **kw):
    kk = dict(OLLIE); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    R = rotm(yaw, 0, 0)
    for sx in (-0.2, 0.2):                                                     # hi-vis stripes on the vest
        V(sc, tuple(np.array(pos) + R @ np.array([sx * s, 1.38 * s, -0.24 * s])), (0.1 * s, 0.9 * s, 0.01), '#f4f4c0', R=R)
    if hold_bag:
        h = a['hand1']
        bag(sc, (h[0], h[1] - 0.3, h[2]), 1.0)
    return a


def house_lights(sc, seed, on=1.0, xr=(-20, 20)):
    """warm porch lights and windows on the front-row houses of suburb(seed) (on = 0..1)."""
    if on <= 0:
        return
    rng = np.random.default_rng(seed)
    for k, x in enumerate(np.arange(-15.4, 15.5, 4.4)):
        z = HOUSE_Z + rng.uniform(-0.2, 0.3)
        if not (xr[0] < x < xr[1]):
            continue
        kk = k + seed
        dx = -0.45 if kk % 2 else 0.45
        zf = z - 1.2
        V(sc, (x - dx * 0.95, 1.15, zf - 0.055), (0.46, 0.4, 0.01), '#ffd77a', glow=True)
        V(sc, (x - dx * 0.2, 1.59, zf - 0.055), (0.3, 0.2, 0.01), '#ffd77a', glow=True)
        V(sc, (x + dx, 1.3, zf - 0.12), (0.14, 0.18, 0.14), '#fff1c0', glow=True)


def bakery(sc, t):
    room(sc, '#f6d7b0', '#cfb08a')
    signboard(sc, (0, 3.2, 2.86), 1.5, 0.33, '#c0392b', 'BAKERY', (1, 0.95, 0.85), 0.4)
    for k in range(3):                                                          # bread shelves
        V(sc, (0, 1.6 + 0.55 * k, 2.75), (5.0, 0.06, 0.4), '#8a5a33', 'plank')
        for j in range(9):
            V(sc, (-2.2 + j * 0.55, 1.75 + 0.55 * k, 2.72), (0.42, 0.2, 0.26), ['#d8a05a', '#c47a3a', '#e8c27a'][(j + k) % 3], 'plain')
    V(sc, (0, 0.55, 1.2), (4.4, 1.1, 0.7), '#e8e0cc', 'tiles')                  # counter
    V(sc, (0, 1.12, 1.2), (4.5, 0.06, 0.8), '#8a5a33', 'plank')
    for k, x in enumerate((-1.6, -1.1, 1.3, 1.8)):                              # cakes / buns on the counter
        V(sc, (x, 1.27, 1.1), (0.36, 0.24, 0.36), ['#ff8fd1', '#f4f1ea', '#d8a05a', '#ffd23f'][k], 'plain')
        V(sc, (x, 1.42, 1.1), (0.08, 0.08, 0.08), '#e8322b')
    V(sc, (2.6, 0.9, 0.4), (0.6, 1.8, 0.6), '#9fc5e8', 'clean')                # fridge
    vc.cat(sc, (-2.4, 1.15, 1.3), 0.8, 0.4, fur='#ff9a3c', t=t, lid=0.4 + 0.3 * math.sin(t * 2))


def bedroom(sc, t, phone_glow=False):
    room(sc, '#3c4f7a', '#8a6a4a')
    V(sc, (-1.0, 0.3, 1.6), (2.2, 0.6, 1.4), '#7a5232', 'plank')                # bed
    V(sc, (-1.0, 0.65, 1.6), (2.1, 0.14, 1.3), '#f4f1ea')
    V(sc, (-1.0, 0.75, 1.45), (2.0, 0.12, 1.0), '#5a8ad6', 'stripe', '#3a6ab6')   # blanket
    V(sc, (-1.9, 0.8, 2.0), (0.5, 0.18, 0.4), '#ffffff')                       # pillow
    V(sc, (-1.0, 1.3, 2.25), (2.2, 1.2, 0.1), '#7a5232', 'plank')              # headboard
    V(sc, (1.6, 2.0, 2.88), (1.4, 1.2, 0.06), '#f4f2ec')                       # window
    V(sc, (1.6, 2.0, 2.84), (1.2, 1.0, 0.02), '#30406a', 'clean')
    V(sc, (1.6, 2.0, 2.82), (0.05, 1.0, 0.01), '#f4f2ec')
    for k in range(5):
        V(sc, (1.2 + 0.2 * k, 2.2 + 0.15 * (k % 2), 2.81), (0.04, 0.04, 0.01), '#fff6c8', glow=True)
    for sx in (-1, 1):
        V(sc, (1.6 + sx * 0.85, 2.0, 2.78), (0.3, 1.4, 0.04), '#c94d4d', 'ribs')    # curtains
    V(sc, (1.0, 0.4, 1.9), (0.6, 0.8, 0.6), '#8a5a33', 'plank')                # nightstand
    V(sc, (1.0, 0.92, 1.9), (0.3, 0.24, 0.16), '#e8322b')                      # alarm clock
    V(sc, (1.0, 0.92, 1.81), (0.22, 0.1, 0.01), '#7dff9a', glow=True)
    label(sc, (1.0, 0.92, 1.79), '5:00', 0.07, (0.1, 0.3, 0.1))
    vc.dog(sc, (-0.2, 0.82, 1.3), 0.6, 0.4, fur='#e8b85a', belly='#fbe6c0', ear='#c98a3a', t=t, lid=0.7 if not phone_glow else 0.0)


def wave_crowd(sc, t, seed, n=14, near=-2.2, far=4.6, xr=(-7, 7), avoid=None, pajamas=False, cheer=True):
    """townspeople waving (one arm up, swinging), walking slowly on the sidewalks."""
    rng = np.random.default_rng(seed)
    for k in range(n):
        lane = k % 3
        z = [FRONT_Z, BACK_Z, YARD_Z[k % 3]][lane]
        if z < near or z > far:
            rng.random(); continue
        x = xr[0] + (k * 1.7 + rng.uniform(0, 0.5)) % (xr[1] - xr[0])
        if avoid is not None and abs(x - avoid[0]) < avoid[1] and z < avoid[2]:
            continue
        p = pj(rng) if pajamas else rperson(rng)
        y0 = 0.12 if lane < 2 else 0.0
        noob(sc, (x, y0, z), 0.8, 0.2 * math.sin(k), mood='smile', arm=0.1,
             arm2=2.3 + 0.45 * math.sin(t * 9 + k) if cheer else 0.1, jump=abs(math.sin(t * 5 + k)) * 0.08 * cheer,
             look=(0.4 * math.sin(k), 0.2), **p)
        if k % 4 == 1:
            vc.dog(sc, (x + 0.6, y0 + abs(math.sin(t * 7 + k)) * 0.15, z - 0.3), 0.5, 0.0,
                   fur=['#c98a4b', '#f2f2f2', '#3b2a20', '#d9b27c'][k % 4], t=t * 2)


def dawn_street(sc, t, seed, lights=0.0):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=False, kids=False, benches=False)
    house_lights(sc, seed, lights)


# ---------------------------------------------------------------- shots
TINT = {}   # (line, part) -> function(t, dur) -> 0..1 night amount


def night(k=1.0):
    return lambda t, dur: k


for key in [(5, 0), (5, 1), (6, 0), (6, 1), (7, 0), (8, 0), (8, 1), (9, 0), (9, 1), (10, 0), (10, 1), (13, 0)]:
    TINT[key] = night()
TINT[(11, 0)] = night(0.8)
TINT[(14, 0)] = lambda t, dur: 1.0 if t < WT[14][3][1] else max(0.0, 1 - (t - WT[14][3][1]) / 0.25)
TINT[(19, 0)] = night(0.25)


def build_shot(i, part, dur):
    off = shot_off(i, part)

    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i            # idle-motion clock (breathing, sway, head turns, blinks)
        sc = Scene(); sc.labels = []; u = t / max(dur, 0.1)
        # 0 ---- hook: every time someone waves at you, you get a coin
        if i == 0:
            street(sc, t, 0); crowd(sc, t, 1, n=24, xr=(-8, 8), pets=0.7, far=6, avoid=(0.3, 2.0, 0))
            noob(sc, (-0.5, 0.12, -1.9), 0.95, 0.5, mood='smile', arm=0.1, arm2=2.3 + 0.5 * math.sin(t * 10), look=(0.7, 0), **ME)
            a = noob(sc, (1.1, 0.12, -1.8), 0.95, -0.5, mood='smile', talk=speak(t) * 0, arm=0.1, look=(-0.6, 0.2),
                     **dict(CAST_GIRL))
            vc.dog(sc, (2.0, 0.12, -2.0), 0.6, -0.5, fur='#f2f2f2', belly='#ffffff', ear='#c98a4b', t=t)
            coin_pop(sc, a['top'], t, dur * 0.72)
            return (sc,) + zoom_in(t, dur, (0.3, 2.0, -5.6), (0.3, 1.5, -1.9))
        # 1 ---- wave at the baker (clink) / wave at a puppy (clink)
        if i == 1 and part == 0:
            bakery(sc, t)
            a = noob(sc, (0.4, 0.0, 1.85), 1.0, 0.0, mood='smile', talk=0.0, arm=0.1, arm2=0.1, look=(-0.4, 0), **BAKER)
            rng = np.random.default_rng(3)
            noob(sc, (-1.7, 0.0, 0.3), 0.95, math.pi - 0.3, mood='smile', arm=0.1, arm2=2.3 + 0.5 * math.sin(t * 10),
                 **rperson(rng))
            coin_pop(sc, a['top'], t, max(0.1, dur - 0.55))
            label(sc, (0.4, 3.15, 1.85), 'thank you.', 0.17, kind='bubble')
            return (sc,) + cam((0.5, 2.2, -2.8), (-0.2, 1.8, 1.4), t, dur, 0.2, 0.008, 50)
        if i == 1 and part == 1:
            street(sc, t, 3, cars=False); crowd(sc, t, 4, n=14, xr=(-7, 7), pets=0.5, near=1.0)
            kid = dict(CAST_KID)
            noob(sc, (-0.55, 0.12, -1.9), 0.7, 0.6, mood='smile', arm=0.1, arm2=2.3 + 0.5 * math.sin(t * 11), look=(0.6, -0.3), **kid)
            jp = abs(math.sin(t * 7)) * 0.12
            vc.dog(sc, (0.45, 0.12 + jp, -2.0), 0.9, -0.5, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t * 2, talk=0.3 * abs(math.sin(t * 8)))
            coin_pop(sc, (0.5, 1.15 + jp, -2.0), t, max(0.1, dur - 0.5), 1.1)
            return (sc,) + cam((0.0, 1.5, -6.0), (-0.05, 1.0, -1.9), t, dur, 0.15, 0.008, 50)
        # 2 ---- so everybody waves at everybody, all day long
        if i == 2:
            street(sc, t, 5); wave_crowd(sc, t, 6, n=20, xr=(-7, 7))
            coin_rain(sc, t, 22, (-4, 4), (-2, 4), 4.5, 2, 2.0, 1.0)
            return (sc,) + swoop((-3.5, 2.6, -6.5), (2.5, 2.2, -6.0), (-1.0, 1.4, 0.5), (1.0, 1.3, 0.5), t, dur, 52, 0.006)
        # 3 ---- the richest kid is Brody (low angle) / a thousand waves a day
        if i == 3 and part == 0:
            street(sc, t, 7); crowd(sc, t, 8, n=14, xr=(-7, 7), pets=0.5, near=1.0, look_at=(0, 0))
            brody(sc, (0.0, 0.12, -1.9), 0.95, 0.0, mood='smug', arm=0.1, arm2=0.9, look=(0.2, 0.2))
            coin_pile(sc, 1.4, -1.9, 0.45, 0.35, 0.12, 4, 10)
            coin_pile(sc, -1.5, -1.8, 0.35, 0.25, 0.12, 6, 8)
            sparkle(sc, (0.0, 2.0, -2.3), t, 7, 0.6)
            return (sc,) + cam((0.4, 0.8, -6.2), (0.0, 1.6, -1.9), t, dur, 0.15, 0.006, 50)
        if i == 3 and part == 1:
            street(sc, t, 7, cars=False); wave_crowd(sc, t, 9, n=16, xr=(-7, 7), near=1.0)
            flank(sc, t, 10, (-2.4, 2.4), z=-1.9, laughing=False)
            brody(sc, (0.0, 0.12, -1.9), 0.95, 0.0, mood='smug', arm=2.4, arm2=2.4, look=(0, 0.3))
            coin_rain(sc, t, 20, (-1.2, 1.2), (-2.4, -1.6), 4.0, 5, 2.6, 1.0)
            return (sc,) + cam((0.0, 2.2, -7.0), (0.0, 1.5, -1.9), t, dur, 0.25, 0.01, 48)
        # 4 ---- he rides a golden scooter, waving back with both hands (tracking shot)
        if i == 4:
            street(sc, t, 11); wave_crowd(sc, t, 12, n=18, xr=(-9, 9), near=1.0)
            bx = -2.0 + 2.0 * u
            brody(sc, (bx, 0.12, -1.9), 0.95, -math.pi / 2 + 0.6, mood='smile', arm=2.3 + 0.4 * math.sin(t * 10),
                  arm2=2.3 + 0.4 * math.sin(t * 10 + 1.5), look=(-0.5, 0.2))
            coin_rain(sc, t, 14, (bx - 1, bx + 1), (-2.4, -1.4), 4.0, 7, 2.4, 1.0)
            return (sc,) + swoop((bx - 2.5, 1.7, -6.8), (bx + 1.5, 2.0, -6.4), (bx, 1.6, -1.9), (bx, 1.6, -1.9), t, dur, 50, 0.006)
        # 5 ---- but Mister Ollie picks up the trash / at five in the morning
        if i == 5 and part == 0:
            dawn_street(sc, t, 13)
            truck(sc, 1.2, LANES[0], t)
            ollie(sc, (-0.9, 0.12, -1.9), 0.95, 0.3, hold_bag=True, mood='smile', arm=0.1, arm2=0.3, look=(0.4, 0.1))
            vc.cat(sc, (-2.2, 0.12, -2.0), 0.6, 0.6, fur='#555555', t=t, lid=0.6)
            return (sc,) + zoom_in(t, dur, (-0.5, 2.0, -5.6), (-0.4, 1.5, -1.9))
        if i == 5 and part == 1:
            bedroom(sc, t)
            return (sc,) + cam((0.4, 1.3, -0.4), (1.0, 0.95, 1.9), t, dur, 0.35, 0.002, 40)
        # 6 ---- the whole town is asleep (ZZZ) / nobody waves at him (high angle, sad)
        if i == 6 and part == 0:
            dawn_street(sc, t, 14)
            for k, x in enumerate((-2.0, 1.8)):
                vc.dog(sc, (x, 0.12, BACK_Z), 0.7, 0.3, fur=['#c98a4b', '#3b2a20'][k], t=0.0, lid=1.0)
            return (sc,) + swoop((-2.0, 3.4, -3.0), (1.5, 3.2, -2.5), (-1.0, 2.0, 7.0), (1.0, 2.0, 7.0), t, dur, 50, 0.004)
        if i == 6 and part == 1:
            dawn_street(sc, t, 14)
            truck(sc, 1.5, LANES[0], t)
            ollie(sc, (-0.6, 0.12, -1.9), 0.95, -0.5, mood='sad', arm=0.1, arm2=2.1 + 0.4 * math.sin(t * 6) * (1 - u),
                  look=(0.6, -0.1))
            mailbox(sc, 0.45, -2.25)
            return (sc,) + cam((0.0, 4.0, -6.0), (-0.1, 1.2, -1.7), t, dur, 0.15, 0.004, 50)
        # 7 ---- his old truck is held together with tape
        if i == 7:
            dawn_street(sc, t, 15)
            truck(sc, 0.3, LANES[0], t)
            ollie(sc, (-1.15, 0.12, -1.9), 0.9, 0.5, mood='flat', arm=0.1, arm2=1.3 + 0.2 * math.sin(t * 8), look=(0.7, 0))
            if u > 0.55:                                                           # a hubcap falls off
                k_ = min(1, (u - 0.55) * 3)
                V(sc, (1.9 + 0.3 * k_, 0.32 - 0.2 * k_, -1.25 - 0.2 * k_), (0.24, 0.24, 0.03), '#b0b0b8', 'metal',
                  R=rotm(0, -1.4 * k_, t * 6))
            return (sc,) + cam((-1.4, 1.9, -6.8), (-0.3, 1.3, -1.0), t, dur, 0.15, 0.006, 54)
        # 8 ---- I woke up early / and looked out my window
        if i == 8 and part == 0:
            bedroom(sc, t)
            noob(sc, (-0.8, 0.62, 1.4), 0.75, 0.0, mood='flat', lid=0.55, arm=0.1, arm2=2.6, sit=True, look=(0.4, 0.2), **ME_PJ)
            return (sc,) + cam((0.5, 1.9, -2.4), (-0.6, 1.5, 1.4), t, dur, 0.15, 0.004, 48)
        if i == 8 and part == 1:
            dawn_street(sc, t, 16)
            truck(sc, -1.5 + 1.2 * u, LANES[0], t, ollie_on=True)
            return (sc,) + cam((0.5, 5.0, 7.0), (-0.5, 0.8, 0.0), t, dur, 0.15, 0.004, 52)
        # 9 ---- Ollie waved at every dark house / nobody waved back
        if i == 9 and part == 0:
            dawn_street(sc, t, 16)
            truck(sc, -0.8, LANES[0], t, ollie_on=True, wave=1.0)
            return (sc,) + cam((-5.2, 2.2, -5.6), (-2.6, 1.5, -0.3), t, dur, 0.15, 0.006, 50)
        if i == 9 and part == 1:
            dawn_street(sc, t, 16)
            return (sc,) + swoop((1.4, 1.7, 4.9), (3.6, 1.7, 4.9), (1.4, 1.4, 8.5), (3.6, 1.4, 8.5), t, dur, 54, 0.003)
        # 10 ---- he counted his coins / just three
        if i == 10 and part == 0:
            dawn_street(sc, t, 13)
            truck(sc, 1.6, LANES[0], t)
            a = ollie(sc, (0.0, 0.12, -1.9), 0.95, 0.0, mood='sad', arm=0.1, arm2=0.9, hold=0.6, look=(0.2, -0.6))
            h = a['hand1']
            for k in range(3):
                coin(sc, (h[0] - 0.08 + 0.08 * k, h[1] + 0.06, h[2] - 0.12), 0, k, 0.9, flat=True)
            return (sc,) + cam((0.2, 2.3, -5.4), (0.1, 1.7, -1.9), t, dur, 0.15, 0.004, 48)
        if i == 10 and part == 1:
            dawn_street(sc, t, 13)
            V(sc, (0.0, 1.0, -1.9), (0.7, 0.18, 0.6), '#8a5a3a', 'clean')              # open palm
            for k in range(4):
                V(sc, (-0.25 + 0.17 * k, 1.12, -2.15), (0.13, 0.12, 0.2), '#8a5a3a', 'clean')
            for k in range(3):
                coin(sc, (-0.18 + 0.18 * k, 1.13, -1.85 + 0.03 * k), 0, k * 2, 1.2, flat=True)
            return (sc,) + cam((0.0, 1.9, -3.0), (0.0, 1.05, -1.9), t, dur, 0.3, 0.003, 40)
        # 11 ---- so I texted the whole town a secret plan
        if i == 11:
            bedroom(sc, t, phone_glow=True)
            a = noob(sc, (0.2, 0.0, 0.9), 1.0, 0.0, mood='smug', arm=0.1, arm2=1.0, hold=0.8, look=(0.2, -0.4), **ME_PJ)
            h = a['hand1']
            phone(sc, (h[0], h[1] + 0.12, h[2] - 0.12), 0.0, 1.6, 0.9)
            label(sc, (0.2, 3.2, 0.9), 'OPERATION WAVE', 0.17, kind='bubble')
            return (sc,) + cam((0.4, 2.3, -2.6), (0.2, 1.8, 0.9), t, dur, 0.15, 0.004, 48)
        # 12 ---- set your alarms for five / pajamas are fine, get ready to wave
        if i == 12 and part == 0:
            street(sc, t, 17); crowd(sc, t, 18, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            rng = np.random.default_rng(19)
            for k, x in enumerate((-1.6, 0.0, 1.6)):
                a = noob(sc, (x, 0.12, -1.9), 0.9, 0.3 * (k - 1) * -1, mood=['smile', 'shock', 'smile'][k], arm=0.1, arm2=1.0,
                         hold=0.8, look=(0, -0.4), jump=abs(math.sin(t * 6 + k)) * 0.06, **rperson(rng))
                h = a['hand1']
                phone(sc, (h[0], h[1] + 0.12, h[2] - 0.12), 0.0, 1.3, 0.9)
            label(sc, (1.6, 2.75, -1.9), "I'm in.", 0.17, kind='bubble')
            return (sc,) + cam((0.0, 2.0, -8.2), (0.0, 1.5, -1.9), t, dur, 0.12, 0.008, 50)
        if i == 12 and part == 1:
            street(sc, t, 20); crowd(sc, t, 21, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            noob(sc, (-0.5, 0.12, -1.9), 0.95, 0.3, mood='smile', arm=0.1, arm2=2.5, look=(0.4, 0.2),
                 jump=abs(math.sin(t * 6)) * 0.1, **GRAN)
            label(sc, (-0.5, 2.85, -1.9), 'do robes count?', 0.17, kind='bubble')
            vc.cat(sc, (0.9, 0.12, -2.0), 0.75, -0.4, fur='#f4f1ec', t=t, talk=0.0)
            V(sc, (0.9, 0.95, -2.05), (0.26, 0.16, 0.26), '#9fc5e8', 'stripe', '#ffffff')   # tiny nightcap
            V(sc, (0.98, 1.08, -2.05), (0.08, 0.08, 0.08), '#ffffff')
            return (sc,) + cam((0.3, 1.9, -6.4), (0.2, 1.4, -1.9), t, dur, 0.15, 0.006, 48)
        # 13 ---- next morning, the old truck turned onto our street
        if i == 13:
            dawn_street(sc, t, 22)
            truck(sc, -5.5 + 4.5 * u, LANES[0], t, ollie_on=True)
            return (sc,) + zoom_in(t, dur, (-0.5, 2.6, -6.5), (-1.0, 1.2, 0.0))
        # 14 ---- every porch light flicked on at once!
        if i == 14:
            on = 1.0 if t > WT[14][3][1] else 0.0
            dawn_street(sc, t, 22, on)
            truck(sc, -1.0 + 0.6 * u, LANES[0], t, ollie_on=True)
            if on:
                wave_crowd(sc, t, 23, n=18, xr=(-7, 7), near=3.0, pajamas=True)
            return (sc,) + swoop((-1.5, 2.2, -5.0), (0.5, 3.0, -6.0), (-0.8, 1.6, 3.0), (0.2, 1.8, 4.0), t, dur, 54, 0.008)
        # 15 ---- grandmas waved, kids waved / even the dogs waved
        if i == 15 and part == 0:
            street(sc, t, 24, cars=False); house_lights(sc, 24)
            wave_crowd(sc, t, 25, n=14, xr=(-7, 7), near=1.0, pajamas=True)
            noob(sc, (-1.3, 0.12, -1.9), 0.9, 0.4, mood='smile', arm=0.1, arm2=2.3 + 0.5 * math.sin(t * 10), look=(0.5, 0.2), **GRAN)
            rng = np.random.default_rng(26)
            for k, x in enumerate((0.3, 1.5)):
                noob(sc, (x, 0.12, -1.9), 0.62, -0.3, mood='smile', arm=2.3 + 0.4 * math.sin(t * 11 + k),
                     arm2=2.3 + 0.4 * math.sin(t * 11 + k + 2), jump=abs(math.sin(t * 7 + k)) * 0.25, **pj(rng))
            return (sc,) + cam((0.0, 1.8, -7.0), (0.0, 1.3, -1.9), t, dur, 0.15, 0.01, 50)
        if i == 15 and part == 1:
            street(sc, t, 24, cars=False); house_lights(sc, 24)
            wave_crowd(sc, t, 27, n=12, xr=(-7, 7), near=1.0, pajamas=True)
            for k, (x, f) in enumerate(((-1.1, '#c98a4b'), (0.1, '#f2f2f2'), (1.3, '#3b2a20'))):
                vc.dog(sc, (x, 0.12 + abs(math.sin(t * 7 + k * 1.2)) * 0.3, -1.9), 0.85, 0.2 * (k - 1) * -1, fur=f, t=t * 2,
                       talk=0.4 * abs(math.sin(t * 9 + k)))
            return (sc,) + cam((0.1, 1.4, -5.8), (0.1, 0.8, -1.9), t, dur, 0.15, 0.012, 50)
        # 16 ---- coins rained down so hard / Ollie opened an umbrella
        if i == 16 and part == 0:
            street(sc, t, 28, cars=False); house_lights(sc, 28)
            wave_crowd(sc, t, 29, n=14, xr=(-7, 7), near=3.0, pajamas=True)
            truck(sc, 0.4, LANES[0], t, ollie_on=True, wave=1.0)
            coin_rain(sc, t, 70, (-3.5, 3.5), (-2.0, 1.2), 5.0, 8, 3.2, 1.2)
            coin_pile(sc, -2.6, -1.9, 0.5, 0.25 + 0.2 * u, 0.12, 9, 10)
            return (sc,) + cam((-1.5, 2.4, -6.8), (0.2, 1.6, -0.4), t, dur, 0.2, 0.02, 50)
        if i == 16 and part == 1:
            street(sc, t, 28, cars=False); house_lights(sc, 28)
            wave_crowd(sc, t, 30, n=12, xr=(-7, 7), near=3.0, pajamas=True)
            a = ollie(sc, (0.0, 0.12, -1.9), 0.95, 0.0, **laugh(t, 1, 0.3))
            h = (0.55, 1.4, -2.0)
            V(sc, (0.55, 2.1, -2.0), (0.05, 1.5, 0.05), '#2a2a30', 'metal')            # umbrella
            for k, (w, y) in enumerate(((2.2, 2.85), (1.6, 3.0), (0.9, 3.12))):
                V(sc, (0.55, y, -2.0), (w, 0.16, w), ['#e8322b', '#f4f1ea', '#e8322b'][k], 'stripe', '#f4f1ea')
            coin_rain(sc, t, 40, (-1.5, 2.5), (-2.8, -1.0), 5.0, 10, 3.4, 1.2)
            coin_pile(sc, -1.3, -1.9, 0.5, 0.35, 0.12, 11, 10)
            coin_pile(sc, 1.9, -1.9, 0.45, 0.3, 0.12, 12, 8)
            return (sc,) + cam((0.3, 2.6, -7.6), (0.3, 1.9, -1.9), t, dur, 0.12, 0.01, 50)
        # 17 ---- he bought a shiny new truck / with a horn that plays a song
        if i == 17 and part == 0:
            street(sc, t, 31); crowd(sc, t, 32, n=14, xr=(-7, 7), pets=0.6, near=1.0, look_at=(0, 0), cheer=True)
            truck(sc, 0.8, LANES[0], t, new=True)
            ollie(sc, (-1.1, 0.12, -1.9), 0.95, 0.4, mood='smile', arm=0.1, arm2=2.4, look=(0.6, 0.2),
                  jump=abs(math.sin(t * 6)) * 0.12)
            return (sc,) + swoop((-3.0, 1.4, -7.0), (-1.0, 1.7, -7.6), (-0.4, 1.3, -0.8), (0.2, 1.3, -0.8), t, dur, 52, 0.006)
        if i == 17 and part == 1:
            street(sc, t, 31); crowd(sc, t, 33, n=14, xr=(-7, 7), pets=0.6, near=1.0, look_at=(0, 0), cheer=True, jump=True)
            truck(sc, 0.4, LANES[0], t, new=True)
            noob(sc, (3.2, 0.12, -1.9), 0.9, -0.6, mood='smile', talk=0.6 * abs(math.sin(t * 8)), arm=0.1, arm2=2.4,
                 look=(-0.5, 0.2), **OLLIE)
            return (sc,) + cam((4.4, 2.0, -6.2), (2.2, 1.4, -0.9), t, dur, 0.15, 0.012, 50)
        # 18 ---- every morning at five / the whole town waves at Ollie
        if i == 18 and part == 0:
            street(sc, t, 34, cars=False); house_lights(sc, 34)
            wave_crowd(sc, t, 35, n=20, xr=(-8, 8), near=-2.0, pajamas=True, avoid=(0.0, 3.5, 0))
            truck(sc, -2.5 + 3.0 * u, LANES[0], t, new=True, ollie_on=True, wave=1.0)
            return (sc,) + swoop((-4.5, 3.0, -7.0), (2.0, 2.4, -6.5), (-1.5, 1.3, 0.5), (0.8, 1.3, 0.5), t, dur, 54, 0.006)
        if i == 18 and part == 1:
            street(sc, t, 34, cars=False); house_lights(sc, 34)
            wave_crowd(sc, t, 36, n=14, xr=(-7, 7), near=3.0, pajamas=True)
            a = ollie(sc, (0.0, 0.12, -1.9), 1.0, 0.0, mood='smile', lid=0.3, arm=0.1, arm2=2.3 + 0.5 * math.sin(t * 9), look=(0.1, 0.2))
            for sx in (-1, 1):                                                     # happy tears ("allergies")
                for k in range(2):
                    ph = (t * 1.6 + k * 0.5) % 1
                    V(sc, face_off(a['head'], 1.0, 0.0, (sx * 0.115, -0.03 - ph * 0.22, -0.305)), (0.04, 0.06, 0.02), '#6fd0ff', glow=True)
            return (sc,) + cam((0.15, 2.4, -5.2), (0.0, 1.9, -1.9), t, dur, 0.15, 0.004, 46)
        # 19 ---- even Brody / in his bunny slippers
        if i == 19 and part == 0:
            street(sc, t, 37, cars=False); house_lights(sc, 37)
            wave_crowd(sc, t, 38, n=14, xr=(-7, 7), near=3.0, pajamas=True)
            brody(sc, (0.0, 0.12, -1.9), 0.95, 0.0, ride=False, mood='flat', lid=0.6, arm=0.1, arm2=2.2 + 0.3 * math.sin(t * 5),
                  look=(0, 0.2), shades=False, **BRODY_PJ)
            scooter(sc, 1.5, 0.0, -1.7, -math.pi / 2 - 0.3)
            return (sc,) + cam((0.4, 2.2, -5.8), (0.3, 1.6, -1.9), t, dur, 0.15, 0.004, 48)
        if i == 19 and part == 1:
            street(sc, t, 37, cars=False); house_lights(sc, 37)
            wave_crowd(sc, t, 39, n=12, xr=(-7, 7), near=3.0, pajamas=True)
            noob(sc, (0.0, 0.12, -1.9), 0.95, 0.0, mood='flat', arm=0.1, look=(0, -0.3),
                 **BRODY_PJ)
            slippers(sc, (0.0, 0.12, -1.9), 0.95, 0.0, t)
            vc.cat(sc, (1.0, 0.12, -2.1), 0.7, -0.6, fur='#ff9a3c', t=t, look=(-0.7, -0.3))
            label(sc, (1.0, 1.0, -2.1), 'nice slippers', 0.12, kind='bubble')
            return (sc,) + cam((0.4, 1.0, -4.8), (0.3, 0.55, -1.9), t, dur, 0.15, 0.004, 46)
        raise ValueError((i, part))
    return b


CAST_GIRL = dict(skin='#c98a5c', shirt='#ff8fd1', pants='#7a2a3a', hat='bun', hair='#3b2414')
CAST_KID = dict(skin='#f2c9a8', shirt='#ffd23f', pants='#1f4fa8', hat='cap', hatcol='#e8322b', hair='#6b4226')

STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 0): [('+1', 0.66, 0.3, 2.3, 9, (1.0, 0.82, 0.1), 190, -0.12)],
    (3, 1): [('+1000', 0.5, 0.24, 0.05, 9, (1.0, 0.82, 0.1), 170, 0.08)],
    (6, 0): [('Z z z', 0.62, 0.3, 0.1, 9, (0.85, 0.9, 1.0), 140, -0.1)],
    (16, 0): [('$$$', 0.5, 0.24, 0.1, 9, (0.3, 0.95, 0.4), 200, -0.08)],
    (17, 1): [('HONK!', 0.32, 0.25, 0.05, 9, (1.0, 0.85, 0.15), 160, -0.15)],
    (18, 1): [('HEART', 0.22, 0.3, 0.1, 9, (1.0, 0.3, 0.45), 150, -0.2), ('HEART', 0.78, 0.26, 0.3, 9, (1.0, 0.45, 0.6), 120, 0.2)],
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


def overlay(i, off, build, dur):
    part = 0 if off == 0 else 1

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
        tf = TINT.get((i, part))
        if tf:
            k = tf(t, dur)
            if k > 0:
                ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY)
                ctx.set_source_rgba(1 - (1 - NIGHT[0]) * k, 1 - (1 - NIGHT[1]) * k, 1 - (1 - NIGHT[2]) * k, 1.0)
                ctx.paint(); ctx.restore()
        if (i, part) == (8, 1):
            window_frame(ctx)
        draw_labels(ctx, sc, c, g, fov, t)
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


def music(total, swell_at, bpm=92):
    """soft original backing track: warm pads + gentle arpeggio, swells at the payoff."""
    out = np.zeros(int(SR * (total + 2)), np.float32)
    bar = 4 * 60 / bpm
    prog = [[0, 4, 7], [-5, -1, 2], [-3, 0, 4], [-7, -3, 0]]       # C  G  Am  F
    base = 261.63
    t, b = 0.0, 0
    while t < total:
        ch = prog[b % 4]
        g = 1.0 if t < swell_at else 1.25
        for n_ in ch:
            s = pad_note(base * 2 ** (n_ / 12) / 2, bar + 0.4, 0.035 * g)
            a = int(t * SR); out[a:a + len(s)] += s[:len(out) - a]
        bs = pad_note(base * 2 ** (ch[0] / 12) / 4, bar, 0.06 * g)
        a = int(t * SR); out[a:a + len(bs)] += bs[:len(out) - a]
        arp = ch + [ch[1] + 12, ch[2], ch[1] + 12, ch[0] + 12, ch[1]]
        for k in range(8):
            s = pluck(base * 2 ** (arp[k % len(arp)] / 12), bar / 4, 0.045 * g)
            a = int((t + k * bar / 8) * SR); out[a:a + len(s)] += s[:len(out) - a]
        if t >= swell_at:            # sparkle bells on the payoff
            for k in (0, 3, 6):
                s = pluck(base * 4 * 2 ** (arp[k % len(arp)] / 12), bar / 2, 0.03)
                a = int((t + k * bar / 8) * SR); out[a:a + len(s)] += s[:len(out) - a]
        t += bar; b += 1
    out = out[:int(SR * total)]
    fade = np.minimum(1, (len(out) - np.arange(len(out))) / (SR * 1.0))
    return out * fade


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    mode = sys.argv[1]
    SH = shots()
    print('total', round(sum(D), 2), 'shots', len(SH))
    if mode == 'stills':
        rw = int(sys.argv[2]) if len(sys.argv) > 2 else 270
        only = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else None
        os.environ['SPP'] = '1'
        ims = []
        for n_, (i, part, off, dur) in enumerate(SH):
            if only and n_ not in only:
                continue
            b = build_shot(i, part, dur)
            st = render_scene(f'{OUT}/st.png', 0, b, overlay(i, off, b, dur), rw=rw, rh=rw * 16 // 9, times=[dur * 0.6])
            im = cv2.resize(st[0], (270, 480))
            cv2.putText(im, str(n_), (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
            ims.append(im)
        while len(ims) % 8:
            ims.append(np.zeros_like(ims[0]))
        cv2.imwrite(f'{OUT}/sheet.jpg', np.vstack([np.hstack(ims[k:k + 8]) for k in range(0, len(ims), 8)]))
    else:
        os.environ['SPP'] = os.environ.get('SPP', '2')
        files = []
        for n_, (i, part, off, dur) in enumerate(SH):
            f = f'{OUT}/shot{n_:02d}.mp4'
            if not os.path.exists(f):
                b = build_shot(i, part, dur)
                render_scene(f, dur, b, overlay(i, off, b, dur), rw=576, rh=1024, fps=RFPS)
                print('shot', n_, 'done', flush=True)
            files.append(f)
        total = sum(D)
        a = music(total, sum(D[:14]) + 0.5) * 0.9
        st = 0.0
        for i in range(N):
            v = load_wav(f'{OUT}/vo2/p{i}.wav'); s0 = int(VB[i][0] * SR)
            v = v[s0:]
            p = int((st + LEAD) * SR); a[p:p + len(v)] += v[:len(a) - p] * 1.15
            st += D[i]
        # no whooshes on cuts (user: no loud/noisy sound effects)
        a /= max(1, np.abs(a).max() / 0.95)
        write_wav(f'{OUT}/audio.wav', a)
        finish(files, f'{OUT}/audio.wav', f'{OUT}/final.mp4')
