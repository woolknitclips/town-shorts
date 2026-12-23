# STORY SPINE (episode 027, mood: EXCITING)  -- category: PHYSICS / SOUND (yelling tilts the whole floating island)
# RULE: in this town, every time someone yells, the whole island tilts toward them.
#   Ripples: coaches whisper team talks; "NO YELLING" signs at the football field; toddler tantrums are a weather
#   event; the mayor campaigns in mime (badly); the library sits at the EXACT CENTER, the one spot that never tips.
# HERO: Mabel, the librarian at the exact center. WANT: to stay quiet and unnoticed - Quietest Citizen every year since
#   1971 (a wall of tiny plaques). FLAW: she hides who she was (the loudest kid ever - she caused the Great Tilt of 1971)
#   and keeps grounding Tito, 9, the loudest kid in town, for being exactly what she was.
# STAKES: the town's hundred-year-old Star Ball ornament rolling off the edge of the island at Winter Fest - and Tito,
#   who is out there trying to save it alone. For Mabel personally: her quiet record and her safe, hidden life.
# THE TURN (lines 8-9): Tito's yell slows the ball, then the whole town panics and yells - the island wobbles every way
#   and the ball rolls on. More yelling makes it worse; one kid can't out-yell a town. Then Tito recognises her: she is
#   the girl in the photo.
# THE CHOICE (10-11): she gives up 55 years of quiet (and the plaque) and yells one word the whole town obeys:
#   "EVERYBODY, HUSH!" - the island swings back and the ornament rolls home (held beat).
# CHANGE: Mabel without her glasses-and-shush armour; the library now has Loud Fridays (she hands Tito a megaphone).
# PLANTS: (1) the photo "The Great Tilt of 1971" (line 4) -> "You're the girl in the photo" (line 9). (2) the mayor
#   campaigns in mime (line 1) -> the button: he wins Quietest Citizen, still miming "sorry". (3) Quietest Citizen plaque
#   (line 2) -> she lost the plaque (line 12).
# THEME (never said): the thing you were taught to hide can be exactly what everyone needs.
# SETUP/JOKE: 0 S, 1 J (whisper / mime, badly), 2 S+J (quietest since 1971), 3 J (grounded there daily), 4 S (plant),
#   5 J (the mayor forgot), 6 S (stakes), 7 S (locked in), 8 TURN + J, 9 TURN (reveal), 10 CHOICE, 11 peak + held beat,
#   12 J (lost the plaque, +1000 aura), 13 change, 14 J button (callback).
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

OUT = 'ep31'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time someone yells, the whole island tilts toward them.',
         'Coaches whisper. The mayor campaigns in mime. Badly.',
         'Mabel runs the library. Quietest Citizen since 1971.',
         'Tito, nine: loudest kid in town. Grounded there daily.',
         'He stares at one photo: "The Great Tilt of 1971."',
         'At Winter Fest, the mayor forgot: "HAPPY HOLIDAYS!"',
         'The island tipped. The giant ornament rolled for the edge.',
         'Tito locked in. Ran uphill, yelling everything.',
         'It slowed. Then the whole town panicked and yelled.',
         'Tito pointed at Mabel. "You\'re the girl in the photo."',
         'Fifty-five years of quiet. She climbed the fountain.',
         'She yelled: "EVERYBODY, HUSH!"',
         'She lost the plaque. Plus a thousand aura.',
         'Now the library has Loud Fridays.',
         'Quietest Citizen went to the mayor. Still miming "sorry."']
N = len(LINES)
SPLIT = {0: 7, 1: 2, 2: 4, 3: 6, 4: 5, 5: 6, 6: (3, 6), 7: (3, 5), 8: (2, 6), 9: 4, 10: 4, 11: 2, 12: 4, 13: 4, 14: 6}   # index = first word of the next part


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.45) * FPS) / FPS
PAUSE = {11: 0.9}                     # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
for _k, _v in PAUSE.items():
    D[_k] = round((D[_k] + _v) * FPS) / FPS


def _gaps(i):
    """silences (>= 90 ms) inside line i, seconds from the start of its speech"""
    d = load_wav(f'{OUT}/vo2/p{i}.wav'); s, e = VB[i]
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')[int(s * SR):int(e * SR)][::441] < 0.012
    out, st = [], None
    for k, q in enumerate(env):
        if q and st is None:
            st = k
        if not q and st is not None:
            if k - st >= 9 and st > 5:
                out.append((st / 100, k / 100))
            st = None
    return out


def word_times(i):
    """word (text, start, end): letters give a first guess, then sentence ends snap to the real pauses in the voice."""
    s, e = VB[i]
    words = LINES[i].split()
    w = np.array([len(x) + 2 for x in words], float)
    cum = np.concatenate([[0], np.cumsum(w)]) / w.sum() * (e - s)
    ends = [k for k, x in enumerate(words[:-1]) if x.strip("'\"")[-1] in '.,:!?']
    gaps, used, anchors = _gaps(i), -1, [(0.0, 0.0, 0.0)]
    for k in ends:
        prev = anchors[-1]
        est = prev[2] + (cum[k + 1] - prev[0]) * (e - s - prev[2]) / max(1e-6, e - s - prev[0])
        c = [(abs((g[0] + g[1]) / 2 - est), j) for j, g in enumerate(gaps) if j > used]
        if c and min(c)[0] < 0.45:
            j = min(c)[1]; used = j
            anchors.append((cum[k + 1], gaps[j][0], gaps[j][1]))
    anchors.append((e - s, e - s, e - s))
    out = []
    for k in range(len(words)):
        for (c0, _, t0), (c1, t1, _) in zip(anchors[:-1], anchors[1:]):
            if c0 - 1e-6 <= cum[k] < c1 - 1e-6:
                f = lambda c: t0 + (c - c0) / (c1 - c0) * (t1 - t0)
                out.append((words[k], LEAD + f(cum[k]), LEAD + f(min(c1, cum[k + 1])))); break
    return out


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


def splits(i):
    v = SPLIT.get(i)
    return [] if v is None else (list(v) if isinstance(v, (list, tuple)) else [v])


def part_starts(i):
    return [0.0] + [round((WT[i][w][1] - 0.05) * FPS) / FPS for w in splits(i)]


def shot_off(i, part):
    return part_starts(i)[part]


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
    sc.labels.append((tuple(sc._w(pos)), text, h, col, kind, outline))       # follows the island tilt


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
GOLD = '#f5c518'
MABEL = dict(skin='#e9b98f', shirt='#f4f1ea', jacket='#7a3b5e', pants='#4a3a5a', hat='bun', hair='#d8d6d2', glasses=True)
TITO = dict(skin='#a8693f', shirt='#ff4d4d', stripes='#ffffff', pants='#1f4fa8', hat='cap', hatcol='#ffd23f', hair='#1a1410')
MAYOR = dict(skin='#f2c9a8', shirt='#ffffff', jacket='#1c1c1e', pants='#1c1c1e', hat='tophat', hatcol='#1c1c1e', hair='#6b4226')
COACH = dict(skin='#d99a6c', shirt='#2e9d4a', jacket='#2e9d4a', pants='#1f2a44', hat='cap', hatcol='#ffffff', hair='#3b2414')
FAN = dict(skin='#f2c9a8', shirt='#1f8fff', stripes='#ffffff', pants='#2b3f5c', hat='beanie', hatcol='#ffd23f', hair='#c94d1a')
TS = 0.72                      # Tito's (kid) scale
VS = vc.VOX_SCALE


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def yaw_to(sx, sz, tx, tz):
    dx, dz = tx - sx, tz - sz
    n = math.hypot(dx, dz) + 1e-9
    for cand in (math.atan2(dx, -dz), math.atan2(-dx, -dz), math.atan2(dx, dz), math.atan2(-dx, dz)):
        f = rotm(cand, 0, 0) @ np.array([0, 0, -1.0])
        if (f[0] * dx + f[2] * dz) / n > 0.999:
            return cand
    return 0.0


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


# ---------------------------------------------------------------- the rule: the whole island tilts toward a yell
def tilt_on(sc, a, piv=(0.0, 0.0, 1.0)):
    """roll the whole world by a (radians) about the z axis through piv: a > 0 lowers the -x side (screen left)."""
    R = rotm(0, 0, a)
    P = np.array(piv, float)
    sc.push(tuple(P - R @ P), R, 1.0)


def shout(sc, head, side=0.0, k=1.0):
    """mark a yelling mouth: the overlay draws expanding sound arcs around it."""
    if not hasattr(sc, 'shouts'):
        sc.shouts = []
    sc.shouts.append((tuple(head), side, k))


def wobble(t, amp=0.11, f=2.2, ph=0.0):
    return amp * math.sin(t * f * 2 * math.pi / 2 + ph)


# ---------------------------------------------------------------- props
def ornament(sc, p, r=1.05, spin=0.0, t=0.0, col='#d62839'):
    """the town's giant festival ornament (the 'Star Ball'): glossy red ball, gold bands and stars, gold cap."""
    R = rotm(0, 0, spin)
    sc.ell(p, (r, r, r), col, PLASTIC, R=R)
    sc.ell(p, (0.07 * r, 1.012 * r, 1.012 * r), GOLD, PLASTIC, R=R)                    # band that shows the roll
    sc.ell(p, (1.012 * r, 1.012 * r, 0.07 * r), GOLD, PLASTIC, R=R @ rotm(0, 0, 0))
    for k in range(8):                                                                # little gold stars
        a = k / 8 * 2 * math.pi
        d = R @ np.array([math.cos(a) * 0.72, math.sin(a) * 0.72, -0.69])
        q = np.array(p) + d * r
        sc.ell(tuple(q), (0.09 * r, 0.09 * r, 0.03 * r), '#ffe27a', PLASTIC, R=R @ rotm(0, 0, a))
    up = R @ np.array([0, 1.0, 0])
    c0 = np.array(p) + up * r * 0.98
    sc.cyl(tuple(c0 + up * 0.08 * r), 0.2 * r, 0.1 * r, GOLD, PLASTIC, round_=0.02, R=R)
    sc.ell(tuple(c0 + up * 0.26 * r), (0.1 * r, 0.1 * r, 0.04 * r), GOLD, PLASTIC, R=R)
    sc.ell((p[0] - 0.35 * r, p[1] + 0.4 * r, p[2] - 0.8 * r), (0.16 * r, 0.12 * r, 0.05 * r), '#ffffff', EMIT)   # shine


def pedestal(sc, x=0.0, z=1.0, empty=False):
    sc.cyl((x, 0.2, z), 0.95, 0.2, '#d8d2c6', SMOOTH, round_=0.04)
    sc.cyl((x, 0.47, z), 0.75, 0.08, '#b0a898', SMOOTH, round_=0.02)
    label(sc, (x, 0.22, z - 0.97), 'STAR BALL  EST. 1926', 0.1, (0.3, 0.25, 0.2))


def fountain(sc, x=-3.6, z=0.6, t=0.0):
    sc.cyl((x, 0.3, z), 1.35, 0.3, '#c9c4b8', SMOOTH, round_=0.05)
    sc.cyl((x, 0.58, z), 1.18, 0.03, '#7fd0ff', SMOOTH, round_=0.01)
    sc.cyl((x, 1.0, z), 0.24, 0.45, '#c9c4b8', SMOOTH, round_=0.03)
    sc.cyl((x, 1.48, z), 0.62, 0.09, '#c9c4b8', SMOOTH, round_=0.03)
    for k in range(10):                                                               # falling water drops
        a = k / 10 * 2 * math.pi
        y = 1.45 - ((t * 1.6 + k * 0.37) % 0.85)
        V(sc, (x + 0.66 * math.cos(a), y, z + 0.66 * math.sin(a)), (0.05, 0.14, 0.05), '#bfeaff')


def stage_set(sc, x=3.8, z=2.4):
    sc.box((x, 0.35, z), (1.7, 0.35, 0.9), '#8b5a2b', SMOOTH, round_=0.02)
    sc.box((x, 1.9, z + 0.95), (1.9, 1.6, 0.06), '#a3161a', SMOOTH, round_=0.02)
    signboard(sc, (x, 3.2, z + 0.86), 1.5, 0.28, '#1f4fa8', 'WINTER FEST', (1, 1, 1), 0.36)
    sc.box((x - 0.15, 1.05, z - 0.55), (0.3, 0.35, 0.18), '#5a3d2b', SMOOTH, round_=0.02)   # podium
    sc.cap((x - 0.15, 1.4, z - 0.6), (x - 0.15, 1.9, z - 0.72), 0.015, '#2a2a30', mat=SMOOTH)
    sc.ell((x - 0.15, 1.93, z - 0.73), (0.05, 0.06, 0.05), '#2a2a30', SMOOTH)


def string_lights(sc, t, z=3.7, x0=-9.0, x1=9.0, y=2.85):
    cols = ['#ff4d4d', '#ffd23f', '#2ecc71', '#3f7fe0', '#ff8fd1']
    n = int((x1 - x0) / 0.45)
    for k in range(n):
        x = x0 + k * 0.45
        u = ((x - x0) % 2.6) / 2.6
        yy = y - 0.35 * math.sin(u * math.pi)
        V(sc, (x, yy, z), (0.08, 0.1, 0.08), cols[k % 5], glow=((k + int(t * 4)) % 3 != 0))


def snow_patches(sc, seed=0):
    rng = np.random.default_rng(seed)
    for k in range(14):
        x, z = rng.uniform(-14, 14), rng.choice([rng.uniform(5.0, 7.0), rng.uniform(-3.2, -2.6)])
        sc.ell((x, 0.03, z), (rng.uniform(0.5, 1.1), 0.05, rng.uniform(0.3, 0.6)), '#f7fbff', SMOOTH)


def library_facade(sc, z=5.4):
    sc.box((0, 1.95, z + 1.25), (3.3, 1.95, 1.1), '#efe4cc', SMOOTH, round_=0.02)
    for k, y in enumerate((0.16, 0.3, 0.44)):
        sc.box((0, y, z - 0.3 + k * 0.22), (2.6, 0.07, 0.35), '#d8d2c6', SMOOTH, round_=0.01)
    for x in (-2.3, -1.4, 1.4, 2.3):
        sc.cyl((x, 2.0, z + 0.05), 0.17, 1.5, '#f8f4ea', SMOOTH, round_=0.03)
    sc.box((0, 3.7, z + 0.05), (3.2, 0.22, 0.25), '#e2d6bc', SMOOTH, round_=0.02)
    label(sc, (0, 3.7, z - 0.22), 'TOWN LIBRARY', 0.32, (0.35, 0.25, 0.15))
    sc.box((0, 1.25, z + 0.13), (0.55, 0.85, 0.04), '#6b4226', SMOOTH, round_=0.02)       # door
    signboard(sc, (2.9, 0.95, z - 0.75), 0.5, 0.2, '#2f6a3a', 'EXACT CENTER', (1, 1, 1), 0.13)
    sc.box((2.9, 0.4, z - 0.72), (0.04, 0.4, 0.04), '#2a2a30', SMOOTH, round_=0.01)
    signboard(sc, (-2.9, 0.95, z - 0.75), 0.42, 0.2, '#7a3b5e', 'QUIET ZONE', (1, 1, 1), 0.13)
    sc.box((-2.9, 0.4, z - 0.72), (0.04, 0.4, 0.04), '#2a2a30', SMOOTH, round_=0.01)


def square(sc, t, seed=0, ball=True, ball_x=0.0, spin=None, cars=False, stage=True):
    """Winter Fest in the town square (dead center of the island): plaza, library, stage, fountain, ornament."""
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=cars, kids=True, benches=True)
    snow_patches(sc, seed)
    library_facade(sc)
    string_lights(sc, t)
    fountain(sc, t=t)
    if stage:
        stage_set(sc)
    pedestal(sc)
    if ball:
        r = 1.05
        sp = -ball_x / r if spin is None else spin
        ornament(sc, (ball_x, r + 0.55 * min(1.0, max(0.0, 1 - (abs(ball_x) - 0.5) / 0.8)), 1.0), r, sp, t)


def fest_people(sc, t, seed, spots, react='idle', s=0.85, look=(0, 0), face=None, shouts=False, pets=True):
    """townspeople at fixed spots (x, z); react: idle, cheer, shock, balance, yell, hush, laugh, clap."""
    rng = np.random.default_rng(seed)
    for k, (x, z) in enumerate(spots):
        p = rperson(rng)
        yaw = 0.25 * math.sin(k * 2.1) if face is None else yaw_to(x, z, face[0], face[1])
        y0 = 0.12 if (z < -1.45 or 3.9 < z < 4.7) else 0.02
        r = react if isinstance(react, str) else react[k % len(react)]
        if r == 'cheer':
            kw = dict(mood='smile', pose='cheer', look=look)
        elif r == 'shock':
            kw = dict(mood='shock', arm=0.7 + 0.1 * math.sin(t * 9 + k), arm2=0.7, look=look)
        elif r == 'balance':
            kw = dict(mood='scared' if k % 2 else 'shock', arm=1.55 + 0.25 * math.sin(t * 7 + k),
                      arm2=1.55 + 0.25 * math.sin(t * 7 + k + 2), look=look, jump=abs(math.sin(t * 5 + k)) * 0.05)
        elif r == 'yell':
            kw = dict(mood='shock', talk=0.6 + 0.4 * tk(t, k, 13), arm=2.2 + 0.3 * math.sin(t * 10 + k),
                      arm2=2.3 + 0.3 * math.sin(t * 9 + k), look=look, jump=abs(math.sin(t * 6 + k)) * 0.08)
        elif r == 'hush':
            kw = dict(mood='shock', talk=0.0, arm=0.05, arm2=0.05, look=look)
        elif r == 'laugh':
            kw = laugh(t, k)
        elif r == 'clap':
            kw = dict(mood='smile', pose='hug' if (t * 4 + k) % 1 < 0.5 else None, arm=0.3, arm2=0.3, look=look)
        else:
            kw = dict(mood=['smile', 'smile', 'flat', 'smug'][k % 4], arm=0.1, look=look)
        a = noob(sc, (x, y0, z), s, yaw, **kw, **p)
        if shouts and r == 'yell' and k % 2 == 0:
            shout(sc, a['head'], 0.0, 0.6)
        if pets and k % 4 == 1:
            px = x + 0.65
            if k % 8 == 1:
                vc.dog(sc, (px, y0 + abs(math.sin(t * 7 + k)) * 0.12 * (r != 'idle'), z - 0.2), 0.5, yaw,
                       fur=['#c98a4b', '#f2f2f2', '#3b2a20', '#d9b27c'][k % 4], t=t * 2)
            else:
                vc.cat(sc, (px, y0, z - 0.2), 0.5, yaw, fur=['#f4f1ec', '#ff9a3c', '#555555'][k % 3], t=t)


def plaza_crowd(sc, t, seed, react='idle', **kw):
    spots = [(-6.4, -1.9), (-4.9, -2.0), (-1.9, -1.8), (1.6, -2.0), (5.2, -1.9), (6.8, -1.8),
             (-6.0, 2.9), (-0.1, 3.0), (1.9, 3.0), (6.4, 2.6), (-7.0, 4.3), (7.2, 4.3)]
    fest_people(sc, t, seed, spots, react, **kw)


def megaphone(sc, h, s=1.0, yaw=0.0):
    f = rotm(yaw, 0, 0) @ np.array([0, 0, -1.0])
    a = np.array(h) + np.array([0, 0.08, 0]) + f * 0.05
    sc.cap(tuple(a), tuple(a + f * 0.45 * s), 0.06 * s, '#ffd23f', r2=0.2 * s, mat=SMOOTH)


def plaque(sc, p, s=1.0, yaw=0.0):
    sc.box(p, (0.07 * s, 0.05 * s, 0.012 * s), '#5a3d2b', SMOOTH, round_=0.004, R=rotm(yaw, 0, 0))
    q = np.array(p) + rotm(yaw, 0, 0) @ np.array([0, 0, -0.013 * s])
    sc.box(tuple(q), (0.05 * s, 0.033 * s, 0.003 * s), GOLD, PLASTIC, round_=0.002, R=rotm(yaw, 0, 0))


def book(sc, p, col='#3f7fe0', R=None):
    sc.box(p, (0.12, 0.16, 0.035), col, SMOOTH, round_=0.01, R=R)


def great_tilt_photo(sc, c=(-2.2, 2.05, 3.08), big=True):
    """the framed sepia photo 'THE GREAT TILT OF 1971': a tilted town and a little girl with a bun, yelling."""
    x, y, z = c
    sc.box((x, y, z), (0.62, 0.5, 0.03), '#4a2e1a', SMOOTH, round_=0.01)
    sc.box((x, y, z - 0.032), (0.54, 0.42, 0.005), '#cdb48c', SMOOTH, round_=0.0)
    R = rotm(0, 0, 0.22)
    sc.box((x, y - 0.12, z - 0.04), (0.52, 0.16, 0.004), '#9a7a52', SMOOTH, round_=0.0, R=R)   # tilted ground
    for k, hx in enumerate((-0.32, -0.12, 0.3)):                                              # tilted houses
        q = np.array([x, y - 0.12, z - 0.045]) + R @ np.array([hx, 0.2, 0])
        sc.box(tuple(q), (0.07, 0.07, 0.004), '#7a5a3a', SMOOTH, round_=0.0, R=R)
    gx, gy = x + 0.12, y - 0.02                                                               # the girl
    sc.box((gx, gy, z - 0.05), (0.04, 0.06, 0.004), '#6a4a2a', SMOOTH, round_=0.0)
    sc.ell((gx, gy + 0.11, z - 0.05), (0.045, 0.05, 0.005), '#e0c8a0', SMOOTH)
    sc.ell((gx, gy + 0.18, z - 0.05), (0.03, 0.03, 0.005), '#5a3a22', SMOOTH)                 # bun
    sc.ell((gx - 0.012, gy + 0.095, z - 0.056), (0.015, 0.02, 0.003), '#2a1a10', SMOOTH)    # open mouth
    for j in range(3):                                                                         # drawn sound lines
        sc.box((gx - 0.1 - j * 0.05, gy + 0.1, z - 0.052), (0.004, 0.03 + j * 0.015, 0.002), '#3a2a1a', SMOOTH, round_=0.0)
    label(sc, (x, y - 0.6, z - 0.05), 'THE GREAT TILT OF 1971', 0.075 if big else 0.06, (0.25, 0.18, 0.1))


def library(sc, t, loud=False, plaque_on=True):
    room(sc, '#e9dcc0', '#9a6a40', w=4.0, d=3.2)
    signboard(sc, (0.6, 3.45, 3.07), 1.2, 0.3, '#2f5a4a', 'LIBRARY', (1, 0.95, 0.85), 0.38)
    cols = ['#c0392b', '#2f5a7a', '#2f6a3a', '#d9a03a', '#7a3b5e', '#3a3a52', '#e06a2a']
    for sx in (-3.1, 3.1):                                                              # side shelves
        for row in range(4):
            V(sc, (sx, 0.5 + row * 0.62, 3.0), (1.4, 0.05, 0.36), '#6b4226', 'plank')
            for j in range(8):
                V(sc, (sx - 0.6 + j * 0.17, 0.72 + row * 0.62, 2.98), (0.13, 0.38, 0.28), cols[(j * 3 + row) % 7])
    signboard(sc, (3.1, 3.3, 3.07), 0.5, 0.22, '#c0392b', 'SHHH.', (1, 1, 1), 0.26)
    great_tilt_photo(sc)
    # the Quietest Citizen wall: 54 tiny plaques (and one gap if the newest is gone)
    signboard(sc, (1.25, 2.85, 3.07), 0.62, 0.12, '#5a3d2b', 'QUIETEST CITIZEN', (1, 0.9, 0.5), 0.1)
    for k in range(54):
        r, cc = divmod(k, 9)
        plaque(sc, (0.83 + cc * 0.105, 2.6 - r * 0.09, 3.09), 0.75)
    if plaque_on:
        plaque(sc, (0.83 + 0.105 * 5, 2.6 - 6 * 0.09, 3.09), 0.75)
    else:
        sc.ell((0.83 + 0.105 * 5, 2.6 - 6 * 0.09, 3.085), (0.008, 0.008, 0.008), '#2a2a30', SMOOTH)   # bare nail
    V(sc, (0.6, 0.55, 0.9), (2.6, 1.1, 0.6), '#7a5232', 'plank')                       # front desk
    V(sc, (0.6, 1.12, 0.9), (2.7, 0.06, 0.7), '#5a3a22', 'plank')
    for k, x in enumerate((-0.4, -0.25, 1.5)):
        book(sc, (x, 1.3, 0.85), cols[k], R=rotm(0.2 * k, 0, 0.1 if k == 2 else 0))
    sc.cyl((1.75, 1.2, 0.85), 0.08, 0.05, '#d4af37', PLASTIC, round_=0.02)               # desk bell
    sc.box((-2.2, 0.75, 1.5), (0.9, 0.04, 0.55), '#8a5a33', SMOOTH, round_=0.01)          # reading table
    for lx in (-2.9, -1.5):
        sc.box((lx, 0.37, 1.5), (0.05, 0.37, 0.05), '#6b4226', SMOOTH, round_=0.01)
    if loud:
        signboard(sc, (-1.5, 3.55, 3.07), 1.05, 0.26, '#ff4d6d', 'LOUD FRIDAYS', (1, 1, 1), 0.3)
        confetti(sc, t, 40, (-3.5, 3.5), (-0.5, 2.8), 4.4, 9)
    vc.cat(sc, (-0.35, 1.15, 1.05), 0.55, 0.3, fur='#ff9a3c', t=t, lid=0.3 if not loud else 0.0)


def field(sc, t):
    suburb(sc, t, 21)
    town_life(sc, t, 21, cars=False, kids=False)
    sc.box((0, 0.05, -0.5), (9.0, 0.04, 4.2), '#43a83a', SMOOTH, round_=0.0)
    for x in (-6.0, -2.0, 2.0, 6.0):
        sc.box((x, 0.095, -0.5), (0.9, 0.004, 4.0), '#4fb646', SMOOTH, round_=0.0)
    sc.box((0, 0.1, 1.5), (8.6, 0.005, 0.04), '#ffffff', SMOOTH, round_=0.0)
    sc.box((-4.8, 0.1, -0.5), (0.04, 0.005, 2.0), '#ffffff', SMOOTH, round_=0.0)
    for gx in (-1.2, 1.2):                                                             # goal
        sc.box((5.2 + 0, 0.7, 1.2 + gx * 0.0 + gx), (0.06, 0.7, 0.06), '#ffffff', SMOOTH, round_=0.01)
    sc.box((5.2, 1.4, 1.2), (0.06, 0.06, 1.26), '#ffffff', SMOOTH, round_=0.01)
    signboard(sc, (-3.5, 1.2, 2.9), 0.9, 0.3, '#2e9d4a', 'TOWN FC', (1, 1, 1), 0.3)
    sc.box((-3.5, 0.5, 2.93), (0.05, 0.5, 0.05), '#2a2a30', SMOOTH, round_=0.01)
    signboard(sc, (2.0, 1.2, 2.9), 1.0, 0.26, '#ffffff', 'NO YELLING', (0.8, 0.1, 0.1), 0.24)
    sc.box((2.0, 0.5, 2.93), (0.05, 0.5, 0.05), '#2a2a30', SMOOTH, round_=0.01)


TINT = {}
NIGHT = (0.42, 0.48, 0.82)
DIST = {(7, 1): 1.6, (9, 0): 1.55}
KID = [dict(skin='#f2c9a8', shirt='#2e9d4a', pants='#ffffff', hat='hair', hair='#6b4226'),
       dict(skin='#8a5a3a', shirt='#2e9d4a', pants='#ffffff', hat='long', hair='#111111'),
       dict(skin='#e9b98f', shirt='#2e9d4a', pants='#ffffff', hat='cap', hatcol='#ffffff', hair='#e8c26a')]


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.0)

    def b(t):
        sc, c, g, fov = inner(t)
        c, g = np.array(c, float), np.array(g, float)
        return sc, tuple(g + (c - g) * F), tuple(g), fov
    return b


def _build(i, part, dur, off):
    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        sc = Scene(); sc.labels = []; sc.shouts = []; u = t / max(dur, 0.1)
        # ---------------- 0: the rule
        if (i, part) == (0, 0):                     # whole island -> the square, Mabel on the library steps
            square(sc, t, 0)
            plaza_crowd(sc, t, 1, 'idle')
            noob(sc, (-1.4, 0.12, 4.35), 0.92, 0.0, mood='flat', arm=0.1, arm2=0.9, hold=0.6, look=(0.1, 0.1), **MABEL)
            book(sc, (-1.05, 1.2, 4.05), '#2f5a7a', R=rotm(0, -0.4, 0))
            vc.dog(sc, (-0.6, 0.12, -1.6), 0.6, 0.6, fur='#d9b27c', t=t)
            return (sc,) + zoom_in(t, dur, (-1.6, 2.2, 0.4), (-1.4, 1.7, 4.35), start_c=(-6, 40, -30), start_g=(0, 0, 5))
        if (i, part) == (0, 1):                     # a fan yells "GOAL" - the island tips toward him
            a_t = 0.1 * ease(u * 2.2)
            tilt_on(sc, a_t, (-1.2, 0, -1.9))
            square(sc, t, 2)
            fest_people(sc, t, 3, [(-3.6, -1.9), (1.0, -1.9), (2.6, -2.0), (4.2, -1.8), (-4.8, 2.8), (3.0, 2.7), (0.2, 2.9)],
                        'balance')
            a = noob(sc, (-1.2, 0.12, -1.9), 0.92, 0.3, mood='shock', talk=0.7 + 0.3 * tk(t, 0, 12), pose='cheer', **FAN)
            shout(sc, a['head'], 0.0, 1.0)
            label(sc, (-1.2, 2.75, -1.9), 'GOAL!!', 0.17, kind='bubble')
            label(sc, (2.6, 2.6, -2.0), 'not again', 0.15, kind='bubble')
            vc.dog(sc, (1.8 - 1.6 * ease(u * 1.5), 0.12, -2.25), 0.6, -0.9, fur='#f2f2f2', t=t, look=(0.6, 0))
            sc.pop()
            return (sc,) + cam((-0.5, 2.0, -8.0), (-0.7, 1.4, -1.9), t, dur, 0.1, 0.01, 50)
        # ---------------- 1: ripple effects
        if (i, part) == (1, 0):                     # the coach whispers his team talk
            field(sc, t)
            noob(sc, (-0.9, 0.09, -1.2), 0.95, -0.9, mood='smug', talk=0.25 * tk(t, 0, 8), pose='point', look=(0.5, -0.2), **COACH)
            for k, x in enumerate((0.55, 1.35, 2.15)):
                noob(sc, (x, 0.09, -1.0 + 0.15 * k), 0.7, 0.6, mood='flat', arm=0.1, look=(-0.7, 0.0), lid=0.2, **KID[k])
            sc.ell((0.0, 0.2, -2.1), (0.11, 0.11, 0.11), '#ffffff', PLASTIC)
            label(sc, (-0.9, 2.85, -1.2), '(psst. win.)', 0.15, kind='bubble')
            return (sc,) + cam((0.5, 2.2, -8.4), (0.5, 1.2, -1.1), t, dur, 0.15, 0.006, 50)
        if (i, part) == (1, 1):                     # the mayor campaigns in mime
            square(sc, t, 4, ball=True)
            signboard(sc, (3.65, 1.12, 1.62), 0.3, 0.1, '#ffffff', 'VOTE ME', (0.75, 0.1, 0.1), 0.1)
            a = noob(sc, (3.55, 0.7, 2.3), 0.92, 0.0, mood='smug', pose='knock' if u < 0.5 else 'shrug',
                     look=(0, 0.1), **MAYOR)
            rbxcast.KNOCK = abs(math.sin(t * 9))
            fest_people(sc, t, 5, [(1.6, 0.9), (5.6, 0.9), (1.1, -0.3), (6.1, -0.1)], ['shock', 'idle'],
                        face=(3.6, 2.3), look=(0, 0.3))
            label(sc, (3.55, 3.05, 2.3), '. . .', 0.18, kind='bubble')
            return (sc,) + cam((3.5, 1.6, -3.8), (3.6, 1.9, 2.0), t, dur, 0.15, 0.008, 46)
        # ---------------- 2: Mabel
        if (i, part) == (2, 0):                     # Mabel on the library steps, dead center
            square(sc, t, 6)
            fest_people(sc, t, 7, [(0.6, 3.1), (2.9, 2.6), (-5.2, 4.3), (5.4, 4.3)], 'idle')
            noob(sc, (-1.4, 0.12, 4.35), 0.92, 0.0, mood='flat', arm=0.1, arm2=0.9, hold=0.6, look=(0.0, 0.0), **MABEL)
            book(sc, (-1.05, 1.2, 4.05), '#2f5a7a', R=rotm(0, -0.4, 0))
            label(sc, (-1.4, 2.95, 4.35), 'shh.', 0.15, kind='bubble')
            vc.cat(sc, (-2.4, 0.12, 4.3), 0.55, 0.3, fur='#555555', t=t)
            return (sc,) + cam((-1.5, 2.0, 0.2), (-1.4, 1.9, 4.4), t, dur, 0.2, 0.004, 50)
        if (i, part) == (2, 1):                     # behind her desk with a tiny plaque, the plaque wall behind
            library(sc, t)
            a = noob(sc, (0.95, 0.0, 1.7), 0.95, 0.0, mood='smug', arm=0.1, arm2=1.2, hold=0.9, look=(0.2, 0.0),
                     talk=0.0, **MABEL)
            h = a['hand1']
            plaque(sc, (h[0], h[1] + 0.1, h[2] - 0.12), 1.0)
            return (sc,) + cam((1.0, 2.3, -1.9), (1.05, 2.1, 1.9), t, dur, 0.25, 0.004, 44)
        # ---------------- 3: Tito
        if (i, part) == (3, 0):                     # Tito yells hello across the street: the street tips
            tilt_on(sc, 0.09 * ease(u * 2.0), (-0.6, 0, -1.9))
            street(sc, t, 8, cars=True)
            fest_people(sc, t, 9, [(1.9, -1.9), (3.6, -2.0), (-3.2, -1.9), (0.4, 4.3), (2.6, 4.3), (-2.4, 4.3)],
                        ['balance', 'balance', 'shock'])
            a = noob(sc, (-0.6, 0.12, -1.9), TS, 0.2, mood='shock', talk=0.75 + 0.25 * tk(t, 0, 14), pose='wave', **TITO)
            shout(sc, a['head'], 0.0, 1.0)
            label(sc, (-0.6, 2.2, -1.9), 'HI GRANDMA!', 0.15, kind='bubble')
            noob(sc, (-1.6, 0.0, 6.0), 0.85, 0.0, mood='smile', pose='wave', **dict(GRAN_X))
            return (sc,) + cam((-0.5, 1.7, -7.4), (-0.5, 1.1, -1.9), t, dur, 0.15, 0.01, 48)
        if (i, part) == (3, 1):                     # grounded at the library table again, Mabel watching
            library(sc, t)
            noob(sc, (-2.2, 0.0, 2.15), TS, 0.15, mood='sad', arm=0.1, arm2=0.1, look=(0.3, -0.3), **TITO)
            noob(sc, (0.3, 0.0, 1.75), 0.95, -0.5, mood='angry', arm=0.1, look=(-0.7, 0.0), **MABEL)
            sc.box((-2.2, 0.8, 1.35), (0.22, 0.01, 0.16), '#f4f1ea', SMOOTH, round_=0.005)   # worksheet
            return (sc,) + cam((-1.0, 2.2, -4.2), (-1.0, 1.5, 1.8), t, dur, 0.15, 0.004, 48)
        # ---------------- 4: the photo (PLANT)
        if (i, part) == (4, 0):                     # over Tito's shoulder: one photo on the wall
            library(sc, t)
            noob(sc, (-1.95, 0.0, 1.95), TS, math.pi + 0.15, mood='flat', arm=0.1, look=(0, 0.3), **TITO)
            return (sc,) + cam((-1.3, 2.2, -0.9), (-2.15, 1.95, 3.0), t, dur, 0.25, 0.003, 46)
        if (i, part) == (4, 1):                     # close on the photo
            library(sc, t)
            return (sc,) + cam((-2.2, 1.85, -0.1), (-2.2, 1.8, 3.1), t, dur, 0.3, 0.002, 44)
        # ---------------- 5: Winter Fest, the mayor forgets
        if (i, part) == (5, 0):                     # zoom onto the fest: the mayor at the mic, the Star Ball
            square(sc, t, 10)
            plaza_crowd(sc, t, 11, ['cheer', 'idle', 'cheer'], face=(3.8, 2.4))
            noob(sc, (3.65, 0.7, 2.25), 0.92, 0.0, mood='smile', pose='wave', look=(0, 0.1), **MAYOR)
            return (sc,) + zoom_in(t, dur, (3.3, 2.3, -2.6), (3.6, 1.9, 2.2), start_c=(-8, 38, -30), start_g=(0, 0, 4))
        if (i, part) == (5, 1):                     # "HAPPY HOLIDAYS!" - the island tips toward the stage
            tilt_on(sc, -0.1 * ease(u * 1.6), (3.6, 0, 2.3))
            square(sc, t, 10)
            a = noob(sc, (3.65, 0.7, 2.25), 0.92, 0.2, mood='shock', talk=max(speak(t), 0.5), pose='cheer', look=(0, 0.2), **MAYOR)
            shout(sc, a['head'], 0.0, 1.3)
            fest_people(sc, t, 12, [(2.0, -0.2), (5.4, 0.1), (1.0, 0.9)], 'shock', face=(3.6, 2.3))
            label(sc, (1.0, 2.6, 0.9), 'bro.', 0.15, kind='bubble')
            return (sc,) + cam((3.2, 1.1, -1.4), (3.7, 2.1, 2.2), t, dur, 0.15, 0.014, 50)
        # ---------------- 6: the island tips, the ornament rolls
        if (i, part) == (6, 0):                     # the whole square tilted: everyone grabbing for balance
            tilt_on(sc, -0.16 - 0.02 * math.sin(t * 5), (0, 0, 1.0))
            square(sc, t, 13)
            plaza_crowd(sc, t, 14, 'balance')
            noob(sc, (3.65, 0.7, 2.25), 0.92, 0.0, mood='scared', arm=1.6, arm2=1.6, **MAYOR)
            vc.dog(sc, (-1.0 + 2.0 * u, 0.12, -2.2), 0.6, -1.4, fur='#c98a4b', t=t * 2, look=(0.5, 0))
            sc.pop()
            return (sc,) + swoop((-2.5, 3.6, -8.4), (0.5, 3.0, -8.2), (0.0, 1.2, 1.0), (0.5, 1.2, 1.0), t, dur, 52, 0.014)
        if (i, part) == (6, 1):                     # the Star Ball leaves its pedestal
            tilt_on(sc, -0.13, (0, 0, 1.0))
            bx = 1.6 * ease(u) ** 1.4 + 0.2 * u
            square(sc, t, 13, ball_x=bx)
            fest_people(sc, t, 15, [(-1.9, -1.8), (2.4, -1.9), (-2.6, 2.8)], 'shock', face=(0, 1.0))
            sc.pop()
            return (sc,) + cam((-0.6, 0.9, -3.8), (0.6, 1.4, 1.0), t, dur, 0.12, 0.012, 54)
        if (i, part) == (6, 2):                     # it rolls down the boulevard for the edge
            tilt_on(sc, -0.13, (0, 0, 1.0))
            bx = 4.0 + 4.2 * u
            square(sc, t, 16, ball_x=bx)
            fest_people(sc, t, 17, [(5.4, 2.8), (7.6, 3.0), (9.6, 2.8), (8.4, 4.3), (10.6, 4.3)],
                        ['shock', 'balance'], face=(bx, 1.0))
            sc.pop()
            return (sc,) + swoop((bx - 5.6, 1.8, -1.2), (bx - 4.6, 1.5, -1.0), (bx, 1.0, 1.0), (bx + 0.6, 1.0, 1.0),
                                 t, dur, 52, 0.016)
        # ---------------- 7: Tito locks in and runs uphill, yelling
        if (i, part) == (7, 0):                     # LOCKED IN close-up
            tilt_on(sc, -0.12, (-1.0, 0, -1.9))
            square(sc, t, 18, ball_x=8.5)
            fest_people(sc, t, 19, [(-3.2, 2.8), (1.6, 2.7), (-4.8, -1.9)], 'balance')
            noob(sc, (-1.0, 0.12, -1.9), TS, 0.25, mood='angry', arm=0.15, arm2=0.15, look=(0.3, 0.1), **TITO)
            sc.pop()
            return (sc,) + cam((-0.75, 1.35, -4.3), (-0.95, 1.4, -1.9), t, dur, 0.3, 0.008, 44)
        if (i, part) == (7, 1):                     # running uphill (toward -x)
            tilt_on(sc, -0.12, (0, 0, -1.9))
            tx = -1.0 - 2.4 * u
            square(sc, t, 20, ball_x=9.6)
            fest_people(sc, t, 21, [(-5.6, -1.6), (-7.2, 2.8), (-3.2, 3.0), (1.4, 3.0)], 'balance')
            noob(sc, (tx, 0.12, -1.9), TS, -math.pi / 2 + 0.25, mood='angry', walk=t * 13, swing=1.2,
                 talk=0.6, **TITO)
            sc.pop()
            return (sc,) + swoop((tx + 0.4, 1.4, -5.4), (tx - 0.2, 1.4, -5.3), (tx, 1.1, -1.9), (tx - 0.4, 1.1, -1.9),
                                 t, dur, 50, 0.016)
        if (i, part) == (7, 2):                     # yelling everything he has: the tilt eases
            tilt_on(sc, -0.12 + 0.07 * ease(u), (-4.0, 0, -1.9))
            square(sc, t, 20, ball_x=9.8)
            fest_people(sc, t, 22, [(-6.0, 2.8), (-2.2, 2.9), (-6.8, -1.9)], 'shock', face=(-4, -1.9))
            a = noob(sc, (-4.0, 0.12, -1.9), TS, 0.3, mood='angry', talk=0.75 + 0.25 * tk(t, 0, 15), pose='lunge', **TITO)
            shout(sc, a['head'], 0.0, 1.1)
            sc.pop()
            return (sc,) + cam((-3.9, 1.3, -5.6), (-4.0, 1.2, -1.9), t, dur, 0.2, 0.016, 50)
        # ---------------- 8: it slowed... then the whole town yelled
        if (i, part) == (8, 0):                     # the Star Ball slows at the rim
            tilt_on(sc, -0.06, (0, 0, 1.0))
            bx = 13.4 + 0.8 * (1 - (1 - u) ** 2)
            square(sc, t, 23, ball_x=bx)
            return (sc,) + cam((9.2, 1.4, -3.4), (14.6, 1.0, 1.2), t, dur, 0.15, 0.01, 52)
        if (i, part) == (8, 1):                     # the town turns, panicking
            tilt_on(sc, -0.06 + wobble(t, 0.03), (0, 0, 1.0))
            square(sc, t, 24, ball=False)
            plaza_crowd(sc, t, 25, ['shock', 'balance'])
            sc.pop()
            return (sc,) + cam((0.2, 2.6, -8.4), (0.3, 1.3, 0.6), t, dur, 0.15, 0.014, 52)
        if (i, part) == (8, 2):                     # everybody yells: the island wobbles every way
            tilt_on(sc, wobble(t, 0.12, 2.6), (0, 0, 1.0))
            square(sc, t, 24, ball=False)
            plaza_crowd(sc, t, 26, 'yell', shouts=True)
            label(sc, (-1.9, 2.55, -1.8), "WE'RE COOKED", 0.15, kind='bubble')
            sc.pop()
            return (sc,) + cam((0.4, 2.3, -7.4), (0.3, 1.3, 0.0), t, dur, 0.2, 0.02, 50)
        # ---------------- 9: the reveal (PAYOFF of the photo)
        if (i, part) == (9, 0):                     # Tito points at Mabel, who has been standing quietly
            tilt_on(sc, wobble(t, 0.07, 2.2), (-2.0, 0, -1.9))
            square(sc, t, 27, ball=False)
            fest_people(sc, t, 28, [(-5.4, 2.8), (0.8, 2.8), (2.6, -1.9)], 'yell')
            noob(sc, (-0.9, 0.12, -1.9), TS, -0.9, mood='shock', pose='point', look=(-0.6, 0.2), **TITO)
            noob(sc, (-3.0, 0.12, -1.9), 0.92, 0.5, mood='flat', arm=0.1, arm2=0.8, hold=0.5, look=(0.6, 0), **MABEL)
            sc.pop()
            return (sc,) + cam((-1.6, 1.7, -6.0), (-1.9, 1.4, -1.9), t, dur, 0.18, 0.012, 48)
        if (i, part) == (9, 1):                     # "You're the girl in the photo." - Mabel, caught
            tilt_on(sc, wobble(t, 0.05, 2.0), (-3.0, 0, -1.9))
            square(sc, t, 27, ball=False)
            fest_people(sc, t, 29, [(-5.6, 2.8), (-1.2, 3.0)], 'yell')
            noob(sc, (-1.7, 0.12, -2.4), TS, -1.1, mood='smile', talk=speak(t), pose='point', look=(-0.5, 0.3), **TITO)
            noob(sc, (-3.0, 0.12, -1.9), 0.92, 0.25, mood='shock', arm=0.1, arm2=0.5, look=(0.4, -0.1), **MABEL)
            sc.pop()
            return (sc,) + cam((-2.3, 1.95, -5.6), (-2.6, 1.8, -1.9), t, dur, 0.25, 0.006, 46)
        # ---------------- 10: the choice
        if (i, part) == (10, 0):                    # fifty-five years of quiet: she takes off her glasses
            tilt_on(sc, wobble(t, 0.05, 2.0), (-3.0, 0, -1.9))
            square(sc, t, 30, ball=False)
            fest_people(sc, t, 31, [(-5.4, 2.8), (-0.6, 2.9)], 'yell')
            mk = dict(MABEL); mk['glasses'] = u < 0.55
            a = noob(sc, (-3.0, 0.12, -1.9), 0.92, 0.1, mood='flat' if u < 0.55 else 'angry', arm=0.1,
                     arm2=1.3 if u > 0.35 else 0.4, hold=0.6, look=(0, 0), **mk)
            if u > 0.55:
                h = a['hand1']
                sc.box((h[0], h[1] + 0.05, h[2] - 0.08), (0.12, 0.03, 0.01), '#1c1c22', SMOOTH, round_=0.01)
            sc.pop()
            return (sc,) + cam((-2.95, 2.1, -4.4), (-3.0, 2.05, -1.9), t, dur, 0.4, 0.004, 44)
        if (i, part) == (10, 1):                    # she climbs the fountain (low angle)
            tilt_on(sc, wobble(t, 0.09, 2.4), (-3.6, 0, 0.6))
            square(sc, t, 30, ball=False)
            fest_people(sc, t, 32, [(-6.4, -0.6), (-1.0, -0.4), (-5.8, 2.6), (-1.6, 2.6)], 'yell', face=(-3.6, 0.6))
            yclimb = 0.6 + 0.97 * ease(u * 1.4)
            mk = dict(MABEL); mk['glasses'] = False
            noob(sc, (-3.6, yclimb, 0.6), 0.92, 0.0, mood='angry', walk=t * 6 * (u < 0.7), swing=0.6 * (u < 0.7),
                 arm=0.3, arm2=0.3, look=(0, 0.2), **mk)
            sc.pop()
            return (sc,) + cam((-3.4, 1.2, -5.0), (-3.6, 2.6, 0.6), t, dur, 0.15, 0.012, 54)
        # ---------------- 11: the yell (the peak) + held beat
        if (i, part) == (11, 0):                    # "She yelled:" - one deep breath
            tilt_on(sc, wobble(t, 0.09, 2.4), (-3.6, 0, 0.6))
            square(sc, t, 33, ball=False)
            mk = dict(MABEL); mk['glasses'] = False
            noob(sc, (-3.6, 1.57, 0.6), 0.92, 0.0, mood='angry', arm=0.6 + 0.4 * u, arm2=0.6 + 0.4 * u, look=(0, 0.3), **mk)
            sc.pop()
            return (sc,) + cam((-3.55, 2.6, -2.2), (-3.6, 3.4, 0.6), t, dur, 0.35, 0.004, 46)
        if (i, part) == (11, 1):                    # "EVERYBODY, HUSH!" - the island swings back, the ball rolls home
            k1 = ease(u * 2.2)
            a_t = -0.09 * (1 - k1) + 0.07 * k1 * (1 - ease((u - 0.45) * 2.0))
            tilt_on(sc, a_t, (-3.6, 0, 0.6))
            bx = 14.0 * (1 - ease((u - 0.25) / 0.75)) if u > 0.25 else 14.0
            square(sc, t, 33, ball_x=max(0.0, bx))
            fest_people(sc, t, 34, [(-6.6, 2.9), (-1.0, 2.9), (1.8, 3.1), (5.6, 2.8), (-7.4, 4.3), (4.2, -1.9), (6.2, -1.8)],
                        'hush', face=(-3.6, 0.6))
            mk = dict(MABEL); mk['glasses'] = False
            yell = max(speak(t), 0.0)
            a = noob(sc, (-3.6, 1.57, 0.6), 0.92, 0.0, mood='shock' if yell > 0.05 or u < 0.5 else 'smile',
                     talk=yell, pose='cheer' if u < 0.55 else None, arm=0.15, look=(0, 0.2), **mk)
            if u < 0.6:
                shout(sc, a['head'], 0.0, 2.2)
            sc.pop()
            return (sc,) + swoop((-3.5, 2.9, -2.4), (-1.4, 4.2, -8.2), (-3.6, 3.3, 0.6), (-2.2, 1.6, 1.0), t, dur, 50, 0.006)
        # ---------------- 12: what it cost / what she got
        if (i, part) == (12, 0):                    # the plaque is gone, she doesn't mind
            library(sc, t, plaque_on=False)
            mk = dict(MABEL); mk['glasses'] = False
            noob(sc, (0.4, 0.0, 2.25), 0.95, 0.35, mood='smile', pose='shrug', look=(-0.3, 0), **mk)
            return (sc,) + cam((0.6, 2.3, -2.2), (0.5, 2.0, 2.4), t, dur, 0.22, 0.004, 48)
        if (i, part) == (12, 1):                    # the town cheers her: +1000 aura
            square(sc, t, 35)
            fest_people(sc, t, 36, [(-5.4, -1.2), (-1.8, -1.2), (-6.4, 1.8), (-0.8, 1.9), (-2.4, 2.9), (-4.8, 2.9)],
                        'cheer', face=(-3.6, 0.6))
            mk = dict(MABEL); mk['glasses'] = False
            noob(sc, (-3.6, 1.57, 0.6), 0.92, 0.0, mood='smile', pose='wave', **mk)
            noob(sc, (-2.6, 0.62, 0.0), TS, -0.3, mood='smile', pose='cheer', **TITO)
            confetti(sc, t, 40, (-6, -1), (-1.5, 2.0), 4.6, 4)
            return (sc,) + cam((-3.2, 1.8, -6.0), (-3.3, 2.5, 0.6), t, dur, 0.15, 0.01, 50)
        # ---------------- 13: Loud Fridays (CHANGE)
        if (i, part) == (13, 0):
            library(sc, t, loud=True)
            mk = dict(MABEL); mk['glasses'] = True
            a = noob(sc, (0.9, 0.0, 1.7), 0.95, 0.0, mood='smile', arm=0.1, arm2=1.2, hold=0.9, talk=0.6 + 0.3 * tk(t, 0, 9), **mk)
            megaphone(sc, a['hand1'], 1.0)
            for k, (x, z) in enumerate(((-2.6, 2.1), (-1.6, 1.9), (2.6, 2.1))):
                noob(sc, (x, 0.0, z), 0.7, 0.2 * (k - 1), mood='smile', pose='dance', **KID[k])
            return (sc,) + cam((0.0, 2.3, -3.8), (-0.1, 1.7, 2.0), t, dur, 0.18, 0.006, 52)
        if (i, part) == (13, 1):
            tilt_on(sc, wobble(t, 0.035, 2.2), (0, 0, 1.0))
            library(sc, t, loud=True)
            a = noob(sc, (-1.2, 0.0, 1.9), TS, 0.15, mood='smile', arm=0.1, arm2=1.2, hold=0.9,
                     talk=0.75 + 0.25 * tk(t, 0, 12), jump=abs(math.sin(t * 6)) * 0.1, **TITO)
            megaphone(sc, a['hand1'], 0.8)
            shout(sc, a['head'], 0.0, 0.8)
            for k, (x, z) in enumerate(((-2.8, 2.3), (0.4, 2.2), (1.6, 2.4))):
                noob(sc, (x, 0.0, z), 0.7, 0.2 * (k - 1), mood='smile', pose='cheer', **KID[k])
            label(sc, (-1.2, 2.25, 1.9), 'GOOD MORNING!!', 0.15, kind='bubble')
            sc.pop()
            return (sc,) + cam((-0.9, 1.5, -1.9), (-0.9, 1.4, 2.0), t, dur, 0.2, 0.01, 50)
        # ---------------- 14: the button (callback to the mime)
        if (i, part) == (14, 0):                    # the mayor gets Quietest Citizen
            square(sc, t, 37)
            a = noob(sc, (3.65, 0.7, 2.25), 0.92, 0.0, mood='smug', arm=0.1, arm2=1.3, hold=0.8, look=(0, 0.1), **MAYOR)
            h = a['hand1']
            plaque(sc, (h[0], h[1] + 0.1, h[2] - 0.12), 1.3)
            fest_people(sc, t, 38, [(1.6, 0.9), (5.8, 0.9), (6.4, -0.2)], 'clap', face=(3.6, 2.3))
            return (sc,) + cam((3.3, 1.4, -1.6), (3.65, 2.1, 2.2), t, dur, 0.2, 0.006, 48)
        if (i, part) == (14, 1):                    # still miming "sorry"
            square(sc, t, 37)
            noob(sc, (3.65, 0.7, 2.25), 0.92, 0.0, mood='sad', pose='knock' if (t % 1.2) < 0.6 else 'shrug', look=(0, 0.1),
                 **MAYOR)
            rbxcast.KNOCK = abs(math.sin(t * 8))
            mk = dict(MABEL); mk['glasses'] = True
            noob(sc, (4.55, 0.02, 0.9), TS, 0.8, **laugh(t, 2), **TITO)
            label(sc, (3.65, 3.1, 2.25), '(sorry)', 0.16, kind='bubble')
            return (sc,) + cam((3.3, 1.9, -4.4), (3.3, 1.9, 1.8), t, dur, 0.18, 0.006, 48)
        raise ValueError((i, part))
    return b


GRAN_X = dict(skin='#f0c8a8', shirt='#d9c7f0', stripes='#ffffff', pants='#d9c7f0', hat='bun', hair='#e9e7e3', glasses=True)

CD = (1.0, 0.85, 0.2)
STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 1): [('TILT', 0.72, 0.27, 0.3, 9, (0.3, 0.8, 1.0), 170, 0.18)],
    (2, 1): [('55 YEARS', 0.5, 0.2, 0.15, 9, (1.0, 0.85, 0.2), 130, -0.06)],
    (3, 1): [('DAY 212', 0.5, 0.22, 0.1, 9, (1.0, 0.35, 0.35), 130, 0.07)],
    (6, 2): [('00:10', 0.5, 0.18, 0.05, 9, CD, 150, 0.0)],
    (7, 0): [('LOCKED IN', 0.5, 0.2, 0.05, 9, (0.3, 0.95, 0.5), 130, -0.05)],
    (7, 2): [('00:07', 0.5, 0.18, 0.05, 9, CD, 150, 0.0)],
    (8, 0): [('00:05', 0.5, 0.18, 0.05, 9, CD, 150, 0.0)],
    (8, 2): [('00:03', 0.5, 0.18, 0.05, 9, CD, 150, 0.0)],
    (10, 1): [('00:01', 0.5, 0.18, 0.05, 9, CD, 150, 0.0)],
    (12, 1): [('+1000 AURA', 0.5, 0.2, 0.05, 9, (0.78, 0.5, 1.0), 120, -0.06)],
    (13, 1): [('W', 0.78, 0.25, 0.2, 9, (0.3, 0.95, 0.5), 240, 0.12)],
}


def draw_shouts(ctx, sc, c, g, fov, t):
    """expanding sound arcs around every yelling mouth (white with a dark outline, like a meme edit)."""
    th = 2 * math.tan(math.radians(fov) / 2)
    for p, side, k in getattr(sc, 'shouts', []):
        px, py, z = project(p, c, g, fov)
        if z < 0.3:
            continue
        base = 0.35 / (z * th) * H
        for j in range(3):
            ph = ((t * 2.4 + j / 3) % 1.0)
            R = base * (0.9 + 2.2 * ph) * k
            a = (1 - ph) * 0.95
            for sgn in (-1, 1):
                a0 = (0 if sgn > 0 else math.pi) - 0.55
                ctx.new_path(); ctx.arc(px, py, R, a0, a0 + 1.1)
                ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                ctx.set_source_rgba(0, 0, 0, a * 0.6); ctx.set_line_width(max(6, R * 0.09)); ctx.stroke()
                ctx.new_path(); ctx.arc(px, py, R, a0, a0 + 1.1)
                ctx.set_source_rgba(1, 1, 1, a); ctx.set_line_width(max(3, R * 0.05)); ctx.stroke()


def shots():
    out = []
    for i in range(N):
        st = part_starts(i) + [D[i]]
        for p in range(len(st) - 1):
            out.append((i, p, st[p], st[p + 1] - st[p]))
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
    part = part_starts(i).index(off)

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
        draw_shouts(ctx, sc, c, g, fov, t)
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


def music(total, swell_at, bpm=102):  # EXCITING: full energy, busier hats
    """original hip-hop / trap-style beat (user request: "make the music more hip"): kick, clap, swung hats with
    trap rolls, gliding 808, electric-piano chords and a plucky hook. Sits under the narration; a little busier
    (extra hat rolls, a high hook) after the payoff."""
    out = np.zeros(int(SR * (total + 2)), np.float32)
    beat = 60 / bpm; bar = 4 * beat; s16 = beat / 4
    root = 130.81                                               # C
    prog = [(8, [0, 4, 7, 11]), (5, [0, 3, 7, 10]), (10, [0, 4, 7, 9]), (7, [0, 4, 7, 10])]   # Abmaj7 Fm7 Bb6 G7 (C minor)
    hook = [12, 15, 19, 17, 15, 12, 10, 12]
    def put(x, t, g=1.0):
        a = int(t * SR)
        if a < len(out):
            out[a:a + len(x)] += x[:len(out) - a] * g
    def sw(k):                                                  # swing the off 16ths
        return k * s16 + (0.28 * s16 if k % 2 else 0.0)
    t0, b = 0.0, 0
    while t0 < total:
        late = t0 >= swell_at
        g = 1.0 if not late else 1.25
        rt, ch = prog[b % 4]
        f_root = root * 2 ** ((rt - 12) / 12)
        # drums
        for k in (0, 7, 10):                                     # kick: 1, the "a" of 2, 3&
            put(_kick(), t0 + k * s16, 0.85 * g)
        if b % 2 == 1:
            put(_kick(0.4), t0 + 14 * s16, 0.8 * g)
        for k in (4, 12):
            put(_clap(seed=b + k), t0 + k * s16, g)
        for k in range(16):
            if k % 2 == 0 or (k in (3, 11, 15)) or (k % 4 == 3):
                put(_hat(0.045 if k % 4 == 0 else 0.032, seed=k), t0 + sw(k), g)
        if True:                                                 # trap roll into the next bar
            for j in range(6):
                put(_hat(0.022 + 0.004 * j, 0.012, seed=40 + j), t0 + 14 * s16 + j * s16 / 3, g)
        # 808
        put(_bass808(f_root, beat * 1.7, 0.2), t0, g)
        put(_bass808(f_root * 1.5, beat * 0.9, 0.16, glide_from=f_root), t0 + 10 * s16, g)
        # chords
        for n_ in ch:
            put(_keys(root * 2 ** ((rt + n_) / 12), bar * 0.95, 0.03), t0 + 0.02, g)
        # hook every other bar (and every bar after the payoff)
        if b % 2 == 1 or late:
            for k, n_ in enumerate(hook):
                put(pluck(root * 2 ** (n_ / 12), s16 * 1.8, 0.035), t0 + sw(2 * k), g)
        t0 += bar; b += 1
    out = out[:int(SR * total)]
    fade = np.minimum(1, (len(out) - np.arange(len(out))) / (SR * 1.0)) * np.minimum(1, np.arange(len(out)) / (SR * 0.05))
    out = out * fade
    return (out / max(1e-6, np.abs(out).max()) * 0.22).astype(np.float32)   # music peak well under the voice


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
        a = music(total, sum(D[:11]) + 0.9) * 0.9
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
