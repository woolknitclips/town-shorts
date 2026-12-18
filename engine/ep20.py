# STORY SPINE (episode 016, mood: WARMING)
# HERO: Milo, the narrator's teenage grandson. WANT: to make it right with his little sister Pip before Saturday's sled
#   race (she needs snow and a sled that works).
# FLAW: flaky people-pleaser - says "bet" to everything, texts "omw" from bed, never follows through.
# STAKES: Pip has stopped asking him for anything (she asks the dog now); their yard is the only green one on the block.
# THE TURN (line 8): his "speedrun" of tiny promises (pass the salt, blink) earns a sandwich of snow - then it melts.
#   The Snow Office rules easy promises don't count. Pip: "It's fine. You always say tomorrow."
# THE CHOICE (line 10): he tells his friends "can't" (first time ever) and takes apart his own skateboard to fix the
#   sled he promised in March - it costs him his board and his plans.
# CHANGE: he keeps the old promise; the late promise snows with eight months of interest; Pip wins the race. In the
#   last shot his "omw" is real - it snows on his friends.
# PLANTS: (1) "omw" from bed -> the final "omw" that comes true. (2) the broken sled + "In March" -> "Eight months late",
#   "March had a lot of interest". (3) "she asks the dog. Better record." -> "The dog came second."
# THEME (never said): a promise only counts when keeping it costs you something.
import math, sys, os
import numpy as np, cv2
import cairocffi as cairo
import yarn3d
import bscene, rbxcast                 # Blender backend + Roblox-style cast (patches the cast functions)
from yarn3d import Scene, rotm, W, H
from bscene import render_scene
from blocks import *
from blocks import FRONT_Z, BACK_Z, YARD_Z, LANES, ROAD_C, HOUSE_Z, ROAD_Z0, ROAD_Z1
from r15 import avatar, town_life, WHITE, flowers, balloon, bench, car, bird, lamp, mailbox
import voxcast as vc
noob = avatar
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from knit import load_wav, boing, write_wav, finish, SR, pluck
yarn3d.RENDERER = 'block'
yarn3d.BLOOM = True

OUT = 'ep20'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time you keep a promise, it snows on whoever you promised.',
         "The mailman needs shovels. The mayor's office is a beach.",
         'Our yard is grass. My grandson Milo texts "omw" from bed.',
         'In March, his sister Pip asked him to fix her sled.',
         'Now she asks the dog. Better record.',
         'Sled race Saturday. Zero snow, half a sled.',
         'Milo locked in. "I promise to pass the salt." One flake.',
         'Ninety promises: snow the size of a sandwich.',
         "It melted. Snow office: easy promises don't count.",
         'Pip said, "It\'s fine. You always say tomorrow."',
         'Milo told his friends, "can\'t." Then took apart his skateboard.',
         'Eight months late, he handed her the sled.',
         'Late promises snow with interest. March had a lot of interest.',
         'Pip won. The dog came second.',
         'He texted his friends "omw." It snowed on all four.']
N = len(LINES)
SPLIT = {0: 9, 1: 4, 2: 4, 3: 5, 4: 5, 5: 3, 6: [3, 9], 7: 2, 8: 2, 9: 4, 10: 5, 11: -1, 12: 5, 13: 2, 14: 5}   # index of the first word of the next shot (-1: after the last word)


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.6) * FPS) / FPS
PAUSE = {11: 1.0}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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
    sp = SPLIT[i] if isinstance(SPLIT[i], (list, tuple)) else [SPLIT[i]]
    k = sp[part - 1]
    if k == -1:
        return round((WT[i][-1][2] + 0.05) * FPS) / FPS
    return round((WT[i][k][1] - 0.05) * FPS) / FPS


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
VS = vc.VOX_SCALE
SNOW = '#f2f6ff'
SNOW2 = '#dfe8f6'
OX = -6.6                      # our house (front-row house #2 of suburb())
MILO = dict(skin='#e9b98f', shirt='#ffffff', jacket='#2f7fd6', pants='#2b2b33', hat='hair', hair='#3b2414')
PIP = dict(skin='#e9b98f', shirt='#ffffff', jacket='#ff5fa2', pants='#7d3cff', hat='beanie', hatcol='#ffd23f', hair='#3b2414')
MAIL = dict(skin='#a8693f', shirt='#9fc5e8', pants='#2d5fb8', hat='mail', hatcol='#2d5fb8', hair='#111111')
MAYOR = dict(skin='#f2c9a8', shirt='#ffd23f', stripes='#ff8fd1', pants='#2ecc71', hat='tophat', hatcol='#1c1c1e', hair='#9a9a9a')
CLERK = dict(skin='#d99a6c', shirt='#f4f2ec', jacket='#5a6f8a', pants='#2a2a30', hat='bun', hair='#6b4226', glasses=True)
FRIENDS = [dict(skin='#a8693f', shirt='#ffd23f', pants='#1f2a44', hat='cap', hatcol='#e8322b', hair='#111111'),
           dict(skin='#f2c9a8', shirt='#2ecc71', pants='#3a3a3a', hat='hair', hair='#e8c26a'),
           dict(skin='#6e4429', shirt='#ff8c1a', jacket='#1c1c1e', pants='#2b3f5c', hat='beanie', hatcol='#7d3cff', hair='#111111'),
           dict(skin='#f5cd8f', shirt='#7d3cff', pants='#22301c', hat='long', hair='#c94d1a')]
DOGF = dict(fur='#e8b85a', belly='#fbe6c0', ear='#c98a3a')
PS = 0.72                      # Pip is little


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def Ry(yaw):
    return rotm(yaw, 0, 0)


def fwd(yaw):
    return Ry(yaw) @ np.array([0.0, 0.0, -1.0])


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def milo(sc, pos, s=0.95, yaw=0.0, **kw):
    kk = dict(MILO); kk.update(kw)
    return noob(sc, pos, s, yaw, **kk)


def pip(sc, pos, s=PS, yaw=0.0, **kw):
    kk = dict(PIP); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    R = Ry(yaw)                                                               # scarf
    sc.box(tuple(np.array(pos) + R @ np.array([0, 1.88, 0]) * s * VS), (0.27 * s, 0.05 * s, 0.15 * s), '#ffd23f', SMOOTH,
           round_=0.02, R=R)
    return a


def pup(sc, pos, s=0.75, yaw=0.0, t=0.0, **kw):
    return vc.dog(sc, pos, s, yaw, t=t, **DOGF, **kw)


def phone(sc, p, yaw=0.0, s=1.0, tilt=0.5):
    R = rotm(yaw, -tilt, 0)
    sc.box(p, (0.07 * s, 0.13 * s, 0.012 * s), '#1c1c22', PLASTIC, round_=0.015 * s, R=R)
    off = R @ np.array([0, 0, -0.013 * s])
    sc.box(tuple(np.array(p) + off), (0.06 * s, 0.115 * s, 0.003 * s), '#9fe3ff', EMIT, round_=0.008 * s, R=R)


def hold_phone(sc, a, s=1.3, tilt=0.9):
    h = a['hand1']
    phone(sc, (h[0], h[1] + 0.12, h[2] - 0.12), 0.0, s, tilt)


def shades(sc, a, s, yaw):
    V(sc, face_off(a['head'], s, yaw, (0, 0.05, -0.27)), (0.46 * s, 0.1 * s, 0.03 * s), '#1c1c22', 'metal', R=Ry(yaw))


# ---------------------------------------------------------------- snow
def flakes(sc, t, c, rx=1.5, rz=1.0, n=40, top=3.4, bot=0.0, sp=0.55, seed=0, s=1.0, grow=None):
    """gently falling snowflakes over c=(x, z). grow=(t0, t1): flakes start falling from the top over that window."""
    rng = np.random.default_rng(seed)
    hh = top - bot
    for k in range(n):
        x, z, v, ph = rng.uniform(-rx, rx), rng.uniform(-rz, rz), rng.uniform(0.75, 1.25) * sp, rng.uniform(0, hh)
        if grow is not None:
            t0 = grow[0] + (grow[1] - grow[0]) * k / n
            if t < t0:
                continue
            fall = (t - t0) * v
            if fall < hh:
                y = top - fall
            else:
                y = top - ((fall + ph) % hh)
        else:
            y = top - ((t * v + ph) % hh)
        sc.ell((c[0] + x + 0.12 * math.sin(t * 1.7 + k), y, c[1] + z), (0.035 * s, 0.035 * s, 0.035 * s), SNOW, SMOOTH)


def drift(sc, x0, x1, z0, z1, h=0.12, y=0.0, seed=0, lumps=6):
    """a soft snow blanket on the ground (box with rounded lumps)."""
    sc.box(((x0 + x1) / 2, y + h / 2, (z0 + z1) / 2), ((x1 - x0) / 2, h / 2, (z1 - z0) / 2), SNOW, SMOOTH, round_=min(0.08, h / 2))
    rng = np.random.default_rng(seed)
    for k in range(lumps):
        x, z = rng.uniform(x0 + 0.3, x1 - 0.3), rng.uniform(z0 + 0.2, z1 - 0.2)
        r = rng.uniform(0.25, 0.55)
        sc.ell((x, y + h, z), (r, r * 0.35, r * 0.8), SNOW, SMOOTH)


def pile(sc, x, z, r=0.5, h=0.35, y=0.0):
    sc.ell((x, y, z), (r, h, r * 0.85), SNOW, SMOOTH)


def snowman(sc, x, z, s=1.0, t=0.0, yaw=0.0):
    sc.push((x, 0, z), Ry(yaw), s)
    sc.ell((0, 0.32, 0), (0.34, 0.32, 0.34), SNOW, SMOOTH)
    sc.ell((0, 0.82, 0), (0.25, 0.23, 0.25), SNOW, SMOOTH)
    sc.ell((0, 1.18, 0), (0.18, 0.17, 0.18), SNOW, SMOOTH)
    for sx in (-0.06, 0.06):
        sc.ell((sx, 1.23, -0.16), (0.025, 0.025, 0.02), '#1c1c22', SMOOTH)
    sc.cyl((0, 1.17, -0.22), 0.025, 0.08, '#ff8c1a', SMOOTH, round_=0.01, R=rotm(0, math.pi / 2, 0))
    sc.box((0, 1.0, 0), (0.2, 0.04, 0.2), '#e8322b', SMOOTH, round_=0.02)
    sc.pop()


def house_z(seed):
    rng = np.random.default_rng(seed)
    return {round(float(x), 1): HOUSE_Z + rng.uniform(-0.2, 0.3) for x in np.arange(-15.4, 15.5, 4.4)}


def roof_snow(sc, seed, xs):
    """snow caps on the roofs of the front-row houses at xs (matches suburb(seed))."""
    hz = house_z(seed)
    W2, D2, Hh = 1.3, 1.2, 1.7
    top = 0.24 + Hh
    for x in xs:
        z = hz[round(x, 1)]
        for sgn in (-1, 1):
            sc.box((x, top + 0.47, z + sgn * D2 * 0.52 - sgn * 0.05), (W2 + 0.18, 0.05, D2 * 0.64), SNOW, SMOOTH, round_=0.04,
                   R=rotm(0, sgn * 0.52, 0))
        sc.box((x, top + 0.8, z), (W2 + 0.18, 0.06, 0.12), SNOW, SMOOTH, round_=0.05)


def yard_snow(sc, x, seed, k=0, deep=0.14, man=True):
    """a neighbour's snowy front yard (someone keeps promises to them)."""
    hz = house_z(seed)[round(x, 1)]
    drift(sc, x - 2.05, x + 2.05, 4.95, hz - 1.25, deep, seed=k + 3, lumps=5)
    for sx in (-1, 1):
        pile(sc, x + sx * 1.6, hz - 1.4, 0.35, 0.3, deep)
    if man:
        snowman(sc, x + (0.9 if k % 2 else -1.0), 5.9, 0.75, yaw=0.3 * (1 if k % 2 else -1))


def tree_caps(sc, xs, z=3.7, s=1.0):
    for x in xs:
        sc.ell((x, 2.15 * s, z), (0.62 * s, 0.14 * s, 0.62 * s), SNOW, SMOOTH)
        sc.ell((x + 0.08 * s, 2.47 * s, z - 0.05 * s), (0.4 * s, 0.1 * s, 0.4 * s), SNOW, SMOOTH)


# ---------------------------------------------------------------- props
def sled(sc, p, yaw=0.0, s=1.0, broken=True, note=False, new=False):
    """wooden sled. broken: one runner missing, propped crooked. new: shiny skateboard-steel runners."""
    sc.push(p, Ry(yaw), s)
    tilt = 0.12 if broken else 0.0
    sc.push((0, 0, 0), rotm(0, 0, tilt), 1.0)
    for k in range(4):
        sc.box((0, 0.2, -0.42 + 0.28 * k), (0.3, 0.025, 0.11), '#c0392b' if new else '#b5652e', SMOOTH, round_=0.015)
    sc.box((0, 0.17, 0), (0.24, 0.02, 0.55), '#8a4a22', SMOOTH, round_=0.01)
    for sx in ((-0.27,) if broken else (-0.27, 0.27)):
        sc.box((sx, 0.05, 0.0), (0.025, 0.025, 0.62), '#b0b0b8' if new else '#6a6a72', PLASTIC, round_=0.02)
        for zz in (-0.35, 0.35):
            sc.box((sx, 0.11, zz), (0.02, 0.06, 0.02), '#6a6a72', PLASTIC, round_=0.01)
        sc.cyl((sx, 0.12, -0.62), 0.07, 0.025, '#b0b0b8' if new else '#6a6a72', PLASTIC, round_=0.01, R=rotm(0, 0, math.pi / 2))
    if new:
        for sz in (-0.4, 0.4):                                                  # skateboard wheels on the runners
            sc.cyl((0.27, 0.03, sz), 0.045, 0.03, '#ffd23f', SMOOTH, round_=0.01, R=rotm(0, 0, math.pi / 2))
    sc.pop()
    if note:
        sc.box((0.05, 0.24, 0.1), (0.13, 0.005, 0.13), '#fff176', SMOOTH, round_=0.005)
        label(sc, (0.05, 0.255, 0.1), 'FIX SLED', 0.06, (0.2, 0.2, 0.25))
    sc.pop()


def skateboard(sc, p, yaw=0.0, s=1.0, flip=True, wheels=True):
    sc.push(p, Ry(yaw), s)
    sc.box((0, 0, 0), (0.12, 0.012, 0.42), '#1c1c22', SMOOTH, round_=0.01)
    sc.box((0, -0.014 if flip else 0.014, 0), (0.11, 0.003, 0.36), '#7d3cff', SMOOTH, round_=0.003)
    if wheels:
        for zz in (-0.27, 0.27):
            for sx in (-0.1, 0.1):
                sc.cyl((sx, 0.05 if flip else -0.05, zz), 0.035, 0.025, '#ffd23f', SMOOTH, round_=0.01, R=rotm(0, 0, math.pi / 2))
    sc.pop()


def shovel(sc, h, yaw=0.0):
    sc.cyl((h[0], h[1] - 0.15, h[2] - 0.1), 0.025, 0.55, '#8a5a33', SMOOTH, round_=0.01, R=rotm(yaw, 0.35, 0))
    sc.box((h[0], h[1] - 0.7, h[2] - 0.32), (0.16, 0.02, 0.14), '#e8322b', SMOOTH, round_=0.02, R=rotm(yaw, 0.35, 0))


def mailbag(sc, pos, s, yaw):
    R = Ry(yaw)
    sc.box(tuple(np.array(pos) + R @ np.array([0.32, 1.0, -0.05]) * s), (0.1 * s, 0.2 * s, 0.2 * s), '#7a4a22', SMOOTH,
           round_=0.04, R=R)


def chair(sc, x, y, z, yaw=0.0, col='#c0392b', beach=False):
    sc.push((x, y, z), Ry(yaw), 1.0)
    if beach:
        for k in range(4):
            sc.box((0, 0.42, -0.2 + 0.13 * k), (0.3, 0.015, 0.05), ['#2f7fd6', '#ffffff'][k % 2], SMOOTH, round_=0.01)
        sc.box((0, 0.75, 0.32), (0.3, 0.32, 0.03), '#2f7fd6', SMOOTH, round_=0.02, R=rotm(0, -0.3, 0))
    else:
        sc.box((0, 0.52, 0), (0.3, 0.04, 0.28), col, SMOOTH, round_=0.02)
        sc.box((0, 0.95, 0.27), (0.3, 0.4, 0.035), col, SMOOTH, round_=0.02)
    for sx in (-0.25, 0.25):
        for sz in (-0.22, 0.22):
            sc.box((sx, 0.22, sz), (0.025, 0.22, 0.025), '#2a2a30', SMOOTH, round_=0.01)
    sc.pop()


def seated(sc, fn, x, y, z, yaw, s=0.9, col='#3a6fb0', chair_on=True, seat=0.56, beach=False, **kw):
    if chair_on:
        chair(sc, x, y, z, yaw, col, beach=beach)
    p = np.array([x, y + seat - 3 * 0.23 * s + 0.02, z]) - fwd(yaw) * 0.05
    return fn(sc, tuple(p), s, yaw, sit=True, **kw)


def umbrella(sc, x, z, col='#ff4d6d'):
    sc.cyl((x, 1.2, z), 0.03, 1.2, '#f4f2ec', SMOOTH, round_=0.01)
    sc.ell((x, 2.35, z), (1.0, 0.28, 1.0), col, SMOOTH)
    sc.ell((x, 2.36, z), (1.01, 0.12, 0.35), '#ffffff', SMOOTH)


# ---------------------------------------------------------------- sets
def home(sc, t, seed=4, cars=False, crowd_n=10, avoid=None, snow_ours=0.0, near=-2.2, look_at=None, cheer=False,
         buried=0.0, kids=False):
    """our block: green yard between two snowy neighbour yards."""
    suburb(sc, t, seed)
    town_life(sc, t, seed, xr=(OX - 6, OX + 6), cars=cars, kids=False, benches=True, sky=True)
    for k, x in enumerate((OX - 4.4, OX + 4.4)):
        yard_snow(sc, x, seed, k)
    roof_snow(sc, seed, (OX - 4.4, OX + 4.4, OX - 8.8))
    if buried > 0:
        hz = house_z(seed)[round(OX, 1)]
        drift(sc, OX - 2.05, OX + 2.05, 4.95, hz - 1.25, 0.08 + 0.5 * buried, seed=31, lumps=7)
        roof_snow(sc, seed, (OX,))
        drift(sc, OX - 9, OX + 9, ROAD_Z0 + 0.1, ROAD_Z1 - 0.1, 0.05 + 0.25 * buried, seed=32, lumps=10)
        tree_caps(sc, (-5.2, 0.0, -10.4))
    if crowd_n:
        crowd(sc, t, seed + 1, n=crowd_n, xr=(OX - 7, OX + 7), pets=0.6, near=near, far=4.6, avoid=avoid, look_at=look_at,
              cheer=cheer, jump=cheer)


def town_hall_beach(sc, t, seed=9):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, xr=(-7, 7), cars=False, kids=False, benches=True, sky=True)
    V(sc, (0, 0.07, 1.2), (7.0, 0.1, 3.6), '#f2d98a', 'fur')                   # sand
    for k, (x, z) in enumerate(((-2.6, 0.2), (2.8, 1.8), (-1.2, 2.5))):
        sc.ell((x, 0.13, z), (0.35, 0.08, 0.3), '#e8c86a', SMOOTH)
    V(sc, (0, 1.9, 5.2), (6.6, 3.8, 0.4), '#e8e2d4', 'brick', '#d8d0c0')       # town hall facade
    for x in (-2.6, -1.3, 1.3, 2.6):
        V(sc, (x, 1.5, 4.95), (0.36, 3.0, 0.36), '#f8f6f0', 'ribs')
    V(sc, (0, 4.05, 5.1), (7.0, 0.5, 0.6), '#c9c1b0', 'clean')
    signboard(sc, (0, 3.35, 4.88), 1.7, 0.32, '#2f5a7a', 'TOWN HALL', (1, 1, 1), 0.42)
    umbrella(sc, 0.8, 1.9)
    sc.box((-1.4, 0.32, 1.6), (0.35, 0.2, 0.25), '#2f7fd6', SMOOTH, round_=0.04)        # cooler
    sc.box((-1.4, 0.53, 1.6), (0.36, 0.03, 0.26), '#ffffff', SMOOTH, round_=0.02)
    sc.ell((1.9, 0.2, 0.5), (0.18, 0.18, 0.18), '#ff4d6d', SMOOTH)                     # beach ball
    sc.ell((1.9, 0.2, 0.5), (0.185, 0.06, 0.185), '#ffffff', SMOOTH)


def bedroom(sc, t):
    room(sc, '#3c4f7a', '#8a6a4a')
    V(sc, (-0.6, 0.3, 1.6), (2.2, 0.6, 1.4), '#7a5232', 'plank')
    V(sc, (-0.6, 0.65, 1.6), (2.1, 0.14, 1.3), '#f4f1ea')
    V(sc, (-0.6, 1.3, 2.25), (2.2, 1.2, 0.1), '#7a5232', 'plank')
    V(sc, (1.6, 2.0, 2.88), (1.4, 1.2, 0.06), '#f4f2ec')                       # window: sunny afternoon
    V(sc, (1.6, 2.0, 2.84), (1.2, 1.0, 0.02), '#9fd3f5', 'clean')
    V(sc, (1.6, 2.0, 2.82), (0.05, 1.0, 0.01), '#f4f2ec')
    for sx in (-1, 1):
        V(sc, (1.6 + sx * 0.85, 2.0, 2.78), (0.3, 1.4, 0.04), '#2f7fd6', 'ribs')
    V(sc, (1.2, 0.4, 1.5), (0.6, 0.8, 0.6), '#8a5a33', 'plank')
    V(sc, (1.2, 0.92, 1.5), (0.34, 0.24, 0.16), '#e8322b')
    V(sc, (1.2, 0.92, 1.41), (0.26, 0.1, 0.01), '#7dff9a', glow=True)
    label(sc, (1.2, 0.92, 1.39), '2:14 PM', 0.06, (0.1, 0.3, 0.1))
    signboard(sc, (-2.2, 2.6, 2.86), 0.5, 0.35, '#1c1c22', 'SKATE', (1.0, 0.85, 0.2), 0.22)
    skateboard(sc, (-2.4, 0.7, 2.6), 0.0, 1.0, flip=False)
    for k in range(4):                                                         # laundry piles
        sc.ell((-2.4 + 0.5 * k, 0.12, 0.6 - 0.2 * k), (0.3, 0.12, 0.25), ['#ff8c1a', '#2ecc71', '#ffffff', '#3a3a3a'][k], SMOOTH)


def living(sc, t, march=True):
    room(sc, '#f0d9b5', '#a8805a')
    V(sc, (-0.4, 0.3, 1.9), (2.6, 0.6, 0.9), '#2f8a7a', 'fur')                 # couch
    V(sc, (-0.4, 0.85, 2.3), (2.6, 0.7, 0.3), '#2f8a7a', 'fur')
    for sx in (-1.8, 1.0):
        V(sc, (sx, 0.55, 1.9), (0.3, 0.5, 0.9), '#287a6a', 'fur')
    signboard(sc, (1.9, 2.4, 2.86), 0.55, 0.45, '#ffffff', 'MARCH' if march else 'DEC', (0.8, 0.2, 0.2), 0.24)
    for r in range(3):
        for c in range(5):
            V(sc, (1.55 + 0.17 * c, 2.25 - 0.17 * r, 2.82), (0.12, 0.12, 0.01), '#e8e8e8')
    V(sc, (-2.4, 2.1, 2.88), (1.2, 1.0, 0.06), '#f4f2ec')
    V(sc, (-2.4, 2.1, 2.84), (1.0, 0.8, 0.02), '#9fd3f5', 'clean')
    sc.ell((1.8, 0.05, 0.6), (1.1, 0.02, 0.7), '#c94d4d', SMOOTH)              # rug
    vc.cat(sc, (-1.4, 0.68, 1.85), 0.55, 0.3, fur='#555555', t=t, lid=0.5)


def kitchen(sc, t):
    room(sc, '#f6e7b0', '#cfb08a')
    V(sc, (0.4, 0.5, 2.6), (4.6, 1.0, 0.7), '#ffffff', 'tiles')
    V(sc, (0.4, 1.03, 2.6), (4.7, 0.06, 0.8), '#8a5a33', 'plank')
    for k in range(5):
        V(sc, (-1.4 + 0.8 * k, 2.3, 2.85), (0.6, 0.5, 0.2), '#d9c7a0', 'plank')
    V(sc, (2.6, 0.95, 2.4), (0.8, 1.9, 0.7), '#cfe8f5', 'clean')
    signboard(sc, (-1.9, 3.15, 2.86), 0.8, 0.22, '#c0392b', 'FAMILY DINNER', (1, 1, 1), 0.2)
    V(sc, (0.0, 0.62, 0.9), (2.0, 0.08, 1.1), '#c47a3a', 'plank')             # table
    for sx in (-0.85, 0.85):
        for sz in (0.45, 1.35):
            V(sc, (sx, 0.3, sz), (0.08, 0.6, 0.08), '#8a5a33', 'plank')
    for k, (x, z) in enumerate(((-0.55, 0.9), (0.55, 0.9))):
        sc.cyl((x, 0.68, z), 0.2, 0.012, '#ffffff', SMOOTH, round_=0.01)
        sc.ell((x, 0.7, z), (0.12, 0.04, 0.1), ['#e8c27a', '#7cc96a'][k], SMOOTH)


def salt(sc, p):
    sc.cyl(p, 0.035, 0.07, '#f4f4f2', SMOOTH, round_=0.02)
    sc.cyl((p[0], p[1] + 0.08, p[2]), 0.036, 0.015, '#b0b0b8', PLASTIC, round_=0.01)


def snow_office(sc, t, stamp=0.0):
    room(sc, '#cfdcea', '#8a96a6')
    signboard(sc, (0, 3.2, 2.86), 1.4, 0.3, '#2f5a7a', 'SNOW OFFICE', (1, 1, 1), 0.36)
    signboard(sc, (-2.2, 2.2, 2.86), 0.75, 0.5, '#ffffff', 'RULE 4B', (0.2, 0.25, 0.35), 0.18)
    label(sc, (-2.2, 2.0, 2.82), 'EASY = 0', 0.13, (0.75, 0.2, 0.2))
    for k in range(3):
        V(sc, (2.4, 0.7 + 0.6 * k, 2.6), (1.2, 0.06, 0.5), '#8a5a33', 'plank')
        for j in range(4):
            V(sc, (2.0 + 0.25 * j, 0.85 + 0.6 * k, 2.6), (0.18, 0.26, 0.4), ['#f4f2ec', '#e8e0cc'][j % 2])
    V(sc, (0, 0.5, 1.2), (2.4, 1.0, 0.8), '#6b4226', 'plank')                 # desk
    V(sc, (0, 1.02, 1.2), (2.5, 0.06, 0.9), '#8a5a33', 'plank')
    for k in range(6):
        V(sc, (-0.85, 1.08 + 0.025 * k, 1.1), (0.4, 0.02, 0.5), '#f4f4f2')
    sc.ell((1.0, 1.13, 0.9), (0.08, 0.08, 0.08), '#9fd3f5', SMOOTH)               # snow globe
    sc.cyl((1.0, 1.06, 0.9), 0.07, 0.02, '#6b4226', SMOOTH)


def garage(sc, t):
    room(sc, '#b8bcc4', '#7a7e86')
    signboard(sc, (0.0, 3.2, 2.86), 1.0, 0.25, '#e8322b', 'GARAGE', (1, 1, 1), 0.3)
    V(sc, (-1.6, 2.1, 2.86), (2.0, 1.2, 0.04), '#c8a46a', 'plank')            # pegboard
    for k, (x, y) in enumerate(((-2.2, 2.3), (-1.8, 2.0), (-1.3, 2.35), (-1.0, 1.9))):
        V(sc, (x, y, 2.82), (0.08, 0.45, 0.04), ['#e8322b', '#2a2a30', '#2f7fd6', '#2a2a30'][k], 'metal')
    V(sc, (0.0, 0.5, 1.2), (3.0, 1.0, 0.9), '#6b4226', 'plank')               # workbench
    V(sc, (0.0, 1.02, 1.2), (3.1, 0.06, 1.0), '#8a5a33', 'plank')
    sc.box((2.4, 0.6, 2.4), (0.4, 0.6, 0.3), '#2f7fd6', SMOOTH, round_=0.03)    # bins
    sc.box((2.4, 1.3, 2.4), (0.4, 0.1, 0.3), '#2f7fd6', SMOOTH, round_=0.03)


def arcade(sc, t, seed=21):
    suburb(sc, t, seed)
    town_life(sc, t, seed, xr=(-7, 7), cars=False, kids=False, benches=False, sky=True)
    V(sc, (0, 1.8, -1.05), (6.0, 3.6, 0.3), '#3a2a5a', 'brick', '#2a1f44')     # storefront on the front sidewalk edge
    V(sc, (0, 1.1, -1.22), (2.6, 1.6, 0.04), '#9fd3f5', 'clean')
    V(sc, (-2.2, 1.0, -1.22), (0.9, 2.0, 0.04), '#2a2a30', 'plank')
    sc.box((0, 3.0, -1.24), (1.6, 0.32, 0.03), '#ff4fd8', EMIT, round_=0.04)
    label(sc, (0, 3.0, -1.28), 'ARCADE', 0.42, (0.15, 0.05, 0.25))
    for k in range(3):
        sc.box((-0.8 + 0.8 * k, 1.0, -1.2), (0.22, 0.5, 0.02), ['#ffd23f', '#2ecc71', '#ff4d6d'][k], SMOOTH, round_=0.03)


def race_banner(sc, x, z, text='FINISH'):
    for sx in (-1, 1):
        V(sc, (x + sx * 2.0, 1.3, z), (0.1, 2.6, 0.1), '#2a2a30', 'metal')
    signboard(sc, (x, 2.45, z), 2.0, 0.28, '#ffffff', text, (0.85, 0.15, 0.15), 0.34)


def poster(sc, x, y, z, w=0.55, h=0.75):
    sc.box((x, y, z), (w, h, 0.02), '#fff7e0', SMOOTH, round_=0.01)
    label(sc, (x, y + 0.42, z - 0.03), 'SLED RACE', 0.17, (0.85, 0.15, 0.15))
    label(sc, (x, y + 0.15, z - 0.03), 'SATURDAY', 0.13, (0.15, 0.2, 0.35))
    label(sc, (x, y - 0.12, z - 0.03), 'ELM ST HILL', 0.1, (0.15, 0.2, 0.35))
    sled(sc, (x, y - 0.55, z - 0.04), 0.0, 0.35, broken=False)


def ribbon(sc, p, s=1.0):
    sc.cyl(p, 0.09 * s, 0.015 * s, '#c0c0c8', PLASTIC, round_=0.01, R=rotm(0, math.pi / 2, 0))
    label(sc, (p[0], p[1], p[2] - 0.03), '2ND', 0.06 * s, (0.2, 0.2, 0.3))
    for sx in (-0.04, 0.04):
        sc.box((p[0] + sx, p[1] - 0.14 * s, p[2]), (0.03 * s, 0.08 * s, 0.005), '#2f7fd6', SMOOTH, round_=0.005)


TINT = {}


def wt_local(i, w, off):
    return WT[i][w][1] - off


DIST = {(0, 0): 1.0, (0, 1): 1.7, (1, 0): 1.9, (1, 1): 1.6, (14, 1): 2.0, (12, 1): 1.0, (13, 0): 1.7, (13, 1): 1.6,
        (2, 0): 1.4, (12, 0): 1.5, (7, 1): 1.5, (8, 0): 1.7, (11, 0): 2.5, (11, 1): 1.35}


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 2.1)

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
        sc = Scene(); sc.labels = []; u = t / max(dur, 0.1)
        key = (i, part)
        AV = (OX, 2.6, 8.0)
        # ---------------- 0: the rule
        if key == (0, 0):
            home(sc, t, crowd_n=16, avoid=AV)
            m = milo(sc, (OX + 0.7, 0.0, 5.8), 0.95, -0.4, mood='flat', lid=0.35, arm=0.1, arm2=1.0, hold=0.8, look=(0, -0.4))
            hold_phone(sc, m, 1.3)
            pip(sc, (OX - 0.7, 0.0, 5.7), PS, 0.4, mood='sad', look=(-0.6, 0.3), hold=0.6, arm=0.4, arm2=0.4)
            sled(sc, (OX - 0.7, 0.0, 5.25), 0.4, 0.9, broken=True)
            pup(sc, (OX - 1.6, 0.0, 5.5), 0.7, 0.6, t=t)
            return (sc,) + zoom_in(t, dur, (OX, 2.1, 1.2), (OX, 1.15, 5.8))
        if key == (0, 1):
            street(sc, t, 2, cars=True); crowd(sc, t, 3, n=14, xr=(-7, 7), pets=0.5, near=1.0)
            g = noob(sc, (-0.75, 0.12, -1.9), 0.92, 0.6, mood='smile', arm=0.3, arm2=0.3, hold=0.9, look=(0.5, 0.1),
                     skin='#f5cd8f', shirt='#ff8c1a', pants='#2b3f5c', hat='long', hair='#6b4226', talk=0.5 * tk(t) if t < 0.8 else 0)
            h = g['hand1']
            sc.box((h[0] + 0.15, h[1] + 0.05, h[2] - 0.1), (0.2, 0.14, 0.14), '#e8322b', SMOOTH, round_=0.02)
            sc.box((h[0] + 0.15, h[1] + 0.05, h[2] - 0.1), (0.21, 0.03, 0.15), '#ffd23f', SMOOTH, round_=0.01)
            r = noob(sc, (0.85, 0.12, -1.9), 0.92, -0.6, mood='shock' if t < 0.6 else 'smile', look=(-0.4, 0.5),
                     skin='#e2a873', shirt='#5a6f8a', jacket='#3a6fb0', pants='#3a3a3a', hat='beanie', hatcol='#c0392b', hair='#9a9a9a',
                     arm=0.6, arm2=0.6)
            flakes(sc, t, (0.85, -1.9), 0.7, 0.4, n=34, top=3.6, sp=0.7, seed=5, grow=(0.0, 0.7))
            if t > 0.3:
                label(sc, (-0.75, 2.75, -1.9), 'as promised.', 0.17, kind='bubble')
            return (sc,) + cam((0.1, 1.9, -6.3), (0.1, 1.45, -1.9), t, dur, 0.15, 0.006, 48)
        # ---------------- 1: ripples
        if key == (1, 0):
            street(sc, t, 5, cars=False); crowd(sc, t, 6, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            drift(sc, -8, 8, -2.35, -1.45, 0.55, y=0.1, seed=7, lumps=12)
            for x in (-2.2, 2.6):
                mailbox(sc, x, -2.4)
                pile(sc, x, -2.4, 0.3, 0.2, 1.05)
            mx = -0.6 + 0.5 * u
            a = noob(sc, (mx, -0.28, -1.9), 0.95, 1.1, walk=t * 5, swing=0.5, mood='flat', lid=0.3, arm=0.2, arm2=0.5, hold=0.9,
                     look=(-0.6, 0.1), **MAIL)
            mailbag(sc, (mx, -0.28, -1.9), 0.95, 1.1)
            shovel(sc, a['hand1'], 1.1)
            pile(sc, mx, -1.9, 0.12, 0.06, a['top'][1] - 0.1)
            flakes(sc, t, (mx, -1.9), 1.2, 0.6, n=40, top=3.4, sp=0.7, seed=8)
            return (sc,) + cam((1.0, 1.7, -5.6), (0.0, 1.05, -1.9), t, dur, 0.15, 0.006, 48)
        if key == (1, 1):
            town_hall_beach(sc, t)
            crowd(sc, t, 10, n=10, xr=(-7, 7), pets=0.5, near=3.0, mood='flat')
            a = seated(sc, noob, 0.6, 0.12, 1.6, -0.2, s=0.92, beach=True, seat=0.45, mood='smug', lid=0.2, arm=0.6, arm2=0.6,
                       look=(0.2, 0.2), **MAYOR)
            shades(sc, a, 0.92 * VS, -0.2)
            bird(sc, -1.0 + 0.8 * math.sin(t), 2.6 + 0.1 * math.sin(t * 4), 1.5, t, 1)
            return (sc,) + cam((1.2, 1.7, -3.4), (0.5, 1.05, 1.4), t, dur, 0.18, 0.006, 48)
        # ---------------- 2: our yard / Milo
        if key == (2, 0):
            home(sc, t, crowd_n=14, avoid=AV)
            pip(sc, (OX - 0.3, 0.0, 5.9), PS, 0.9, mood='sad', look=(0.8, 0.2), arm=0.1)
            pup(sc, (OX + 0.6, 0.0, 5.8), 0.7, -0.8, t=t, look=(-0.5, 0))
            return (sc,) + swoop((OX - 1.5, 3.0, 0.4), (OX + 0.8, 2.4, 0.9), (OX, 1.0, 5.9), (OX, 1.0, 5.9), t, dur, 55)
        if key == (2, 1):
            bedroom(sc, t)
            a = seated(sc, milo, -0.6, 0.0, 1.55, 0.0, s=0.95, chair_on=False, seat=0.72, mood='flat', lid=0.45, arm=0.1,
                       arm2=1.0, hold=0.8, look=(0, -0.4))
            hold_phone(sc, a, 1.4)
            V(sc, (-0.6, 0.9, 1.25), (2.0, 0.18, 1.0), '#5a8ad6', 'stripe', '#3a6ab6')
            if t > wt_local(2, 7, off):
                label(sc, (-0.6, 3.15, 1.55), 'omw', 0.2, kind='bubble')
            return (sc,) + cam((0.4, 2.0, -1.6), (-0.5, 1.45, 1.5), t, dur, 0.2, 0.004, 48)
        # ---------------- 3: the sled (March)
        if key == (3, 0):
            living(sc, t)
            pip(sc, (0.7, 0.0, 0.9), PS, -0.5, mood='smile', talk=0.0, look=(-0.6, 0.4), arm=0.3, arm2=0.3, hold=1.0)
            sled(sc, (0.55, 0.55, 0.55), -0.5 + math.pi / 2, 0.8, broken=True, note=True)
            seated(sc, milo, -0.6, 0.0, 1.95, 0.25, s=0.95, chair_on=False, seat=0.62, mood='flat', lid=0.5, arm=0.1, arm2=1.0,
                   hold=0.8, look=(0, -0.4))
            return (sc,) + cam((1.6, 1.35, -1.6), (0.5, 1.0, 1.2), t, dur, 0.2, 0.004, 48)
        if key == (3, 1):
            living(sc, t)
            a = seated(sc, milo, -0.6, 0.0, 1.95, 0.25, s=0.95, chair_on=False, seat=0.62, mood='smile', lid=0.4, arm=0.1,
                       arm2=1.0, hold=0.8, look=(0.4, -0.2))
            hold_phone(sc, a, 1.3)
            if t > 0.4:
                label(sc, (-0.6, 2.85, 1.95), 'bet.', 0.18, kind='bubble')
            pip(sc, (0.55, 0.0, 0.55), PS, -0.7 + math.pi, mood='smile', look=(0, 0.4), talk=speak(t), arm=0.3, arm2=0.3, hold=1.0)
            return (sc,) + cam((0.9, 1.4, -0.9), (-0.45, 1.25, 1.9), t, dur, 0.2, 0.004, 46)
        # ---------------- 4: the dog
        if key == (4, 0):
            home(sc, t, crowd_n=10, avoid=AV)
            pip(sc, (OX - 0.45, 0.0, 5.8), PS, 0.95, mood='flat', look=(0.6, -0.3), talk=0.4 * tk(t, 0, 9), arm=0.3, arm2=0.3, hold=1.0)
            sled(sc, (OX - 0.05, 0.5, 5.7), math.pi / 2 + 0.9, 0.7, broken=True, note=True)
            pup(sc, (OX + 0.55, 0.0, 5.75), 0.75, -1.2, t=t, look=(-0.4, 0.3 * math.sin(t * 7)))
            return (sc,) + cam((OX - 0.1, 1.35, 3.1), (OX, 0.75, 5.75), t, dur, 0.2, 0.004, 48)
        if key == (4, 1):
            home(sc, t, crowd_n=8, avoid=AV)
            pup(sc, (OX + 0.4, 0.0, 5.7), 0.85, -0.25, t=t, look=(0, 0.3), mood='smile')
            return (sc,) + cam((OX + 0.25, 0.95, 4.1), (OX + 0.4, 0.6, 5.7), t, dur, 0.2, 0.004, 46)
        # ---------------- 5: race / no snow
        if key == (5, 0):
            home(sc, t, crowd_n=10, avoid=(-7.8, 2.0, 4.0))
            poster(sc, -7.8, 1.55, 3.6)
            pip(sc, (-7.0, 0.0, 3.35), PS, -0.75, mood='smile', look=(-0.6, 0.5), arm=0.1, pose='point' if t > 0.5 else None)
            return (sc,) + cam((-7.3, 1.55, 1.6), (-7.35, 1.3, 3.5), t, dur, 0.2, 0.004, 48)
        if key == (5, 1):
            home(sc, t, crowd_n=10, avoid=AV)
            sled(sc, (OX, 0.0, 5.8), 0.3, 1.0, broken=True)
            seated(sc, pip, OX, 0.0, 5.85, 0.3, s=PS, chair_on=False, seat=0.3, mood='sad', look=(0, -0.3), arm=0.1)
            pup(sc, (OX + 0.85, 0.0, 5.9), 0.7, -0.6, t=t, look=(-0.6, 0.1), lid=0.3)
            return (sc,) + cam((OX + 0.6, 1.5, 3.2), (OX + 0.2, 0.6, 5.85), t, dur, 0.18, 0.004, 48)
        # ---------------- 6: dinner, salt
        if key[0] == 6:
            kitchen(sc, t)
            reach = key == (6, 1)
            pa = seated(sc, pip, -0.55, 0.0, 1.6, 0.25 if reach else 0.0, s=PS * 1.05, col='#8a5a33',
                        mood='shock' if key == (6, 2) and t < 0.9 else 'smile',
                        look=(0, 0.6) if key == (6, 2) else (0.6, 0.2), arm=0.1)
            ma = seated(sc, milo, 0.6, 0.0, 1.6, -0.45 if reach else 0.0, s=0.92, col='#8a5a33',
                        mood='angry' if key == (6, 0) else 'smile', lid=0.25 if key == (6, 0) else 0.0,
                        talk=speak(t) if reach else 0.0, arm=0.1, arm2=1.3 if reach else 0.1, hold=0.9 if reach else 0.0,
                        look=(-0.6, 0) if reach else (0, 0))
            if reach:
                h = ma['hand1']
                salt(sc, (h[0], h[1] + 0.05, h[2] - 0.05))
            else:
                salt(sc, (0.0, 0.74, 0.9))
            if key == (6, 0):
                return (sc,) + cam((0.75, 1.5, -0.6), (0.6, 1.35, 1.6), t, dur, 0.22, 0.004, 46)
            if key == (6, 1):
                return (sc,) + cam((0.1, 1.6, -1.7), (0.0, 1.15, 1.5), t, dur, 0.15, 0.004, 48)
            top = pa['top']
            fy = max(top[1] - 0.05, top[1] + 1.4 - 1.4 * min(1, t / (dur * 0.75)))
            sc.ell((top[0] + 0.1 * math.sin(t * 2), fy, top[2] - 0.05), (0.06, 0.06, 0.06), SNOW, SMOOTH)
            if t > dur * 0.75:
                sparkle(sc, (top[0], top[1] + 0.05, top[2] - 0.1), t, 5, 0.18, 0.6)
            return (sc,) + cam((-0.6, 1.45, -0.45), (-0.55, 1.3, 1.6), t, dur, 0.2, 0.004, 46)
        # ---------------- 7: ninety promises
        if key == (7, 0):
            home(sc, t, crowd_n=10, avoid=AV)
            milo(sc, (OX + 0.6, 0.0, 6.0), 0.95, -0.6, mood='smile', talk=0.6 * tk(t, 0, 11), look=(-0.5, -0.1), arm=0.1, pose='point')
            pip(sc, (OX - 0.55, 0.0, 5.9), PS, 0.6, mood='flat', look=(0.5, 0.4), arm=0.1)
            flakes(sc, t, (OX - 0.55, 5.9), 0.35, 0.25, n=6, top=2.6, sp=0.5, seed=12)
            label(sc, (OX + 0.6, 2.95, 6.0), 'i promise to blink', 0.15, kind='bubble')
            return (sc,) + cam((OX, 1.55, 3.3), (OX, 1.15, 5.95), t, dur, 0.2, 0.004, 48)
        if key == (7, 1):
            home(sc, t, crowd_n=6, avoid=AV)
            pile(sc, OX, 5.6, 0.16, 0.08)
            milo(sc, (OX + 0.6, 0.0, 6.0), 0.95, -0.5, mood='flat', look=(-0.4, -0.8), arm=0.1)
            pip(sc, (OX - 0.55, 0.0, 5.95), PS, 0.5, mood='flat', look=(0.4, -0.8), arm=0.1)
            pup(sc, (OX - 0.15, 0.0, 5.25), 0.6, 0.4, t=t, look=(0.3, -0.6))
            return (sc,) + cam((OX - 0.3, 3.0, 2.6), (OX, 0.7, 5.7), t, dur, 0.15, 0.004, 48)
        # ---------------- 8: melted, snow office
        if key == (8, 0):
            home(sc, t, crowd_n=6, avoid=AV)
            sc.ell((OX, 0.01, 5.6), (0.32, 0.012, 0.24), '#8fc3e6', SMOOTH)
            pip(sc, (OX - 0.45, 0.0, 5.95), PS, 0.4, mood='sad', look=(0.3, -0.8), arm=0.1, arm2=0.1)
            pup(sc, (OX + 0.4, 0.0, 5.7), 0.6, -0.5, t=t, look=(-0.3, -0.5), lid=0.3)
            return (sc,) + cam((OX + 0.3, 2.3, 3.6), (OX - 0.1, 0.55, 5.7), t, dur, 0.18, 0.004, 48)
        if key == (8, 1):
            snow_office(sc, t)
            st = (t * 3.0) % 1.0
            down = st < 0.25
            a = seated(sc, noob, 0.1, 0.0, 1.85, 0.0, s=0.92, col='#2a2a30', mood='flat', lid=0.4, arm=0.1,
                       arm2=0.6 if down else 1.4, hold=1.0 if down else 0.6, look=(-0.4, -0.5), **CLERK)
            h = a['hand1']
            sc.cyl((h[0], h[1] - 0.05, h[2] - 0.05), 0.05, 0.08, '#8a5a33', SMOOTH, round_=0.02)
            sc.cyl((h[0], h[1] - 0.15, h[2] - 0.05), 0.07, 0.02, '#c0392b', SMOOTH, round_=0.01)
            V(sc, (0.15, 1.07, 1.0), (0.5, 0.01, 0.6), '#f4f4f2')
            label(sc, (0.15, 1.09, 0.95), 'PINKY PROMISE #1-90', 0.04, (0.2, 0.2, 0.3))
            if t > 0.35:
                label(sc, (0.15, 1.09, 0.82), "DOESN'T COUNT", 0.07, (0.85, 0.1, 0.1))
            return (sc,) + cam((0.4, 1.85, -1.1), (0.05, 1.3, 1.4), t, dur, 0.18, 0.004, 48)
        # ---------------- 9: "it's fine"
        if key == (9, 0):
            home(sc, t, crowd_n=6, avoid=AV)
            pip(sc, (OX - 0.3, 0.0, 5.8), PS, 0.2, mood='sad', talk=speak(t), look=(0.3, 0.3), pose='shrug')
            sled(sc, (OX - 0.95, 0.0, 5.7), 0.3, 0.8, broken=True)
            return (sc,) + cam((OX - 0.15, 1.75, 3.95), (OX - 0.3, 1.0, 5.8), t, dur, 0.25, 0.003, 46)
        if key == (9, 1):
            home(sc, t, crowd_n=6, avoid=AV)
            milo(sc, (OX + 0.5, 0.0, 6.0), 0.95, -0.45, mood='shock' if t < 0.7 else 'sad', look=(-0.4, -0.3), arm=0.1, arm2=0.1)
            pip(sc, (OX - 0.45, 0.0, 5.15), PS, math.pi - 0.5, mood='sad', talk=speak(t), arm=0.1)
            return (sc,) + cam((OX - 0.75, 1.55, 3.35), (OX + 0.4, 1.75, 6.0), t, dur, 0.25, 0.003, 46)
        # ---------------- 10: the choice
        if key == (10, 0):
            bedroom(sc, t)
            a = milo(sc, (0.0, 0.0, 1.0), 0.95, 0.0, mood='flat', lid=0.2, arm=0.1, arm2=1.0, hold=0.8, look=(0, -0.4))
            hold_phone(sc, a, 1.4)
            if t > wt_local(10, 5, off) - 0.1:
                label(sc, (0.0, 2.95, 1.0), "can't.", 0.2, kind='bubble')
            return (sc,) + cam((0.3, 2.0, -1.25), (0.0, 1.75, 1.0), t, dur, 0.2, 0.004, 48)
        if key == (10, 1):
            garage(sc, t)
            a = milo(sc, (0.0, 0.0, 2.05), 0.95, 0.0, mood='angry', lid=0.2, arm=0.1, arm2=0.9 + 0.25 * math.sin(t * 14),
                     hold=1.0, look=(0.1, -0.7))
            h = a['hand1']
            sc.box((h[0], h[1], h[2] - 0.15), (0.03, 0.03, 0.16), '#b0b0b8', PLASTIC, round_=0.01)
            skateboard(sc, (0.35, 1.1, 1.15), math.pi / 2, 1.0, flip=True, wheels=t < dur * 0.5)
            sled(sc, (-0.8, 1.05, 1.1), math.pi / 2, 0.75, broken=t < dur * 0.7, new=t >= dur * 0.7)
            for k in range(4 if t >= dur * 0.5 else 0):
                sc.cyl((0.9 + 0.12 * k, 1.09, 0.85), 0.035, 0.025, '#ffd23f', SMOOTH, round_=0.01, R=rotm(0, 0, math.pi / 2))
            sparkle(sc, (0.3, 1.25, 1.0), t, 5, 0.25, 0.6)
            return (sc,) + cam((0.5, 2.3, -0.9), (0.0, 1.2, 1.45), t, dur, 0.18, 0.004, 48)
        # ---------------- 11: the sled, the snow
        if key == (11, 0):
            home(sc, t, crowd_n=8, avoid=AV)
            m = milo(sc, (OX + 0.65, 0.0, 5.8), 0.95, -0.9, mood='smile', arm=0.3, arm2=0.3, hold=1.1, look=(-0.6, -0.1))
            sled(sc, (OX + 0.05, 0.78, 5.62), math.pi / 2 - 0.9, 0.8, broken=False, new=True)
            pip(sc, (OX - 0.65, 0.0, 5.7), PS, 0.9, mood='shock' if t < 1.4 else 'smile', look=(0.5, 0.0), arm=0.1, arm2=0.1)
            return (sc,) + cam((OX + 0.1, 1.45, 3.0), (OX, 1.05, 5.75), t, dur, 0.18, 0.003, 46)
        if key == (11, 1):
            home(sc, t, crowd_n=6, avoid=AV)
            milo(sc, (OX + 0.7, 0.0, 6.0), 0.95, -0.7, mood='smile', look=(-0.5, 0.4), arm=0.1)
            pip(sc, (OX - 0.45, 0.0, 5.75), PS, 0.3, mood='smile', look=(0, 0.9), arm=0.5, arm2=0.5, hold=1.0)
            sled(sc, (OX - 0.45, 0.55, 5.45), math.pi / 2 - 0.3, 0.7, broken=False, new=True)
            flakes(sc, t, (OX - 0.2, 5.8), 1.2, 0.8, n=60, top=3.6, sp=0.45, seed=14, s=1.2, grow=(0.0, 1.2))
            return (sc,) + cam((OX - 0.35, 1.5, 3.1), (OX - 0.3, 1.45, 5.8), t, dur, 0.3, 0.002, 48)
        # ---------------- 12: interest
        if key == (12, 0):
            home(sc, t, crowd_n=14, avoid=AV, look_at=(0, 0.6), buried=min(1.0, 0.25 + 0.75 * u))
            pip(sc, (OX - 0.4, 0.15 + 0.35 * u, 5.8), PS, 0.0, mood='smile', look=(0, 0.6), pose='dance')
            milo(sc, (OX + 0.75, 0.15 + 0.35 * u, 6.0), 0.95, -0.4, mood='shock', look=(-0.3, 0.6), arm=0.6, arm2=0.6)
            pup(sc, (OX + 0.0, 0.25 + 0.4 * u + abs(math.sin(t * 7)) * 0.2, 5.4), 0.65, 0.3, t=t * 2, mood='smile')
            flakes(sc, t, (OX, 5.6), 2.2, 1.2, n=90, top=4.0, sp=0.9, seed=15, s=1.3)
            if t > 0.5:
                label(sc, (OX - 4.0, 2.6, 4.25), 'since MARCH??', 0.15, kind='bubble')
            return (sc,) + cam((OX + 0.2, 2.1, 1.9), (OX, 1.2, 5.8), t, dur, 0.15, 0.006, 50)
        if key == (12, 1):
            home(sc, t, crowd_n=16, avoid=AV, buried=1.0, cheer=True)
            pip(sc, (OX - 0.4, 0.55, 5.8), PS, 0.0, mood='smile', look=(0, 0.3), pose='cheer')
            milo(sc, (OX + 0.75, 0.55, 6.0), 0.95, -0.3, mood='smile', look=(-0.3, 0.3), pose='cheer')
            flakes(sc, t, (OX, 4.0), 5.0, 3.0, n=110, top=6.0, sp=1.0, seed=16, s=1.6)
            return (sc,) + swoop((OX - 5.0, 7.5, -3.5), (OX + 2.5, 4.0, -1.2), (OX, 0.8, 5.0), (OX, 1.2, 5.6), t, dur, 52)
        # ---------------- 13: the race
        if key == (13, 0):
            home(sc, t, crowd_n=18, avoid=(-3.2, 3.5, 0.0), buried=1.0, cheer=True, near=-2.5)
            race_banner(sc, -1.0, 0.0, 'FINISH')
            sx = -4.8 + 3.6 * u
            sled(sc, (sx, 0.32, -0.3), math.pi / 2, 1.0, broken=False, new=True)
            seated(sc, pip, sx, 0.32, -0.3, math.pi / 2, s=PS, chair_on=False, seat=0.28, mood='smile', look=(0.6, 0.2),
                   arm=2.3, arm2=2.3)
            pup(sc, (sx - 1.3, 0.32 + abs(math.sin(t * 9)) * 0.15, -0.3), 0.7, math.pi / 2, t=t * 2.5, walk=t * 12, swing=1.0)
            flakes(sc, t, (sx, -0.3), 3.0, 1.5, n=50, top=4.0, sp=0.8, seed=17)
            return (sc,) + swoop((sx + 0.5, 1.7, -3.4), (sx + 1.0, 1.4, -3.2), (sx, 1.0, -0.3), (sx, 1.0, -0.3), t, dur, 50, 0.01)
        if key == (13, 1):
            home(sc, t, crowd_n=14, avoid=(-0.6, 2.5, 0.0), buried=1.0, cheer=True, near=-2.5)
            race_banner(sc, -1.0, 0.8, 'FINISH')
            px = -0.6
            a = pup(sc, (px, 0.34, -0.4), 0.85, -0.3, t=t, mood='smile', look=(0, 0.3))
            ribbon(sc, (px - 0.05, 0.75, -0.75), 1.0)
            return (sc,) + cam((px - 0.3, 1.0, -2.0), (px, 0.65, -0.4), t, dur, 0.2, 0.004, 46)
        # ---------------- 14: omw
        if key == (14, 0):
            home(sc, t, crowd_n=10, avoid=AV, buried=1.0)
            a = milo(sc, (OX + 0.4, 0.5, 5.6), 0.95, -0.2, mood='smile', arm=0.1, arm2=1.0, hold=0.8, look=(0, -0.3))
            hold_phone(sc, a, 1.4)
            if t > wt_local(14, 5, off) - 0.15:
                label(sc, (OX + 0.4, 3.4, 5.6), 'omw', 0.2, kind='bubble')
            flakes(sc, t, (OX, 5.4), 1.6, 1.0, n=40, top=4.0, sp=0.7, seed=18)
            return (sc,) + cam((OX + 0.55, 2.3, 3.55), (OX + 0.4, 2.0, 5.6), t, dur, 0.2, 0.004, 48)
        if key == (14, 1):
            arcade(sc, t)
            crowd(sc, t, 22, n=10, xr=(-7, 7), pets=0.5, near=1.0)
            drift(sc, -3.2, 3.2, -2.35, -1.45, 0.05 + 0.15 * u, y=0.12, seed=23, lumps=4)
            for k, x in enumerate((-1.35, -0.45, 0.45, 1.35)):
                f = noob(sc, (x, 0.12, -1.9), 0.88, [0.4, 0.15, -0.15, -0.4][k], **laugh(t, k, 0.6), **FRIENDS[k])
                pile(sc, x, -1.9, 0.16, 0.05 + 0.06 * u, f['top'][1] - 0.12)
            flakes(sc, t, (0, -1.9), 2.0, 0.5, n=70, top=3.8, sp=0.8, seed=24, grow=(0.0, 0.6))
            if t > 0.6:
                label(sc, (0.45, 2.55, -1.9), 'no way', 0.15, kind='bubble')
            return (sc,) + cam((-0.5, 1.8, -5.0), (-0.45, 1.4, -1.9), t, dur, 0.15, 0.006, 48)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (1, 1): [('0 KEPT', 0.72, 0.42, 0.3, 9, (1.0, 0.35, 0.35), 130, 0.1)],
    (6, 0): [('LOCKED IN', 0.5, 0.2, 0.05, 9, (0.3, 0.95, 0.5), 120, -0.05)],
    (6, 2): [('+1 FLAKE', 0.5, 0.2, 0.5, 9, (0.6, 0.85, 1.0), 130, 0.07)],
    (8, 1): [('DENIED', 0.5, 0.2, 0.35, 9, (1.0, 0.3, 0.3), 150, -0.1)],
    (12, 1): [('+8 MONTHS', 0.5, 0.22, 0.2, 9, (0.6, 0.85, 1.0), 130, -0.06)],
    (13, 0): [('W', 0.78, 0.2, 0.6, 9, (0.3, 0.95, 0.5), 260, 0.12)],
}


def splits(i):
    s = SPLIT.get(i)
    if s is None:
        return []
    return list(s) if isinstance(s, (list, tuple)) else [s]


def shots():
    out = []
    for i in range(N):
        bs = [0.0] + [shot_off(i, p + 1) for p in range(len(splits(i)))] + [D[i]]
        for p in range(len(bs) - 1):
            out.append((i, p, bs[p], bs[p + 1] - bs[p]))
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


def overlay(i, part, off, build, dur):

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
        tf = None
        if tf:
            k = tf(t, dur)
            if k > 0:
                ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY)
                ctx.set_source_rgba(1 - (1 - NIGHT[0]) * k, 1 - (1 - NIGHT[1]) * k, 1 - (1 - NIGHT[2]) * k, 1.0)
                ctx.paint(); ctx.restore()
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


def music(total, swell_at, bpm=84):
    """WARMING version of the template's original hip-hop beat: slower, softer drums (soft kick on 1 and 3&, a quiet
    rim instead of the clap, sparse swung hats), warm electric-piano chords in C major up front, a gentle 808 and the
    plucky hook every other bar. Swells gently (x1.25) at the rainbow: claps come in and the hook plays every bar."""
    out = np.zeros(int(SR * (total + 2)), np.float32)
    beat = 60 / bpm; bar = 4 * beat; s16 = beat / 4
    root = 130.81                                               # C
    prog = [(5, [0, 4, 7, 11]), (4, [0, 3, 7, 10]), (2, [0, 3, 7, 10]), (0, [0, 4, 7, 11])]   # Fmaj7 Em7 Dm7 Cmaj7
    hook = [16, 19, 21, 19, 16, 14, 12, 14]
    def put(x, t, g=1.0):
        a = int(t * SR)
        if a < len(out):
            out[a:a + len(x)] += x[:len(out) - a] * g
    def sw(k):
        return k * s16 + (0.28 * s16 if k % 2 else 0.0)
    t0, b = 0.0, 0
    while t0 < total:
        late = t0 >= swell_at
        g = 1.0 if not late else 1.25
        rt, ch = prog[b % 4]
        f_root = root * 2 ** ((rt - 12) / 12)
        put(_kick(0.38), t0, 0.8 * g)
        put(_kick(0.3), t0 + 10 * s16, 0.8 * g)
        for k in (4, 12):
            put(_clap(0.16 if late else 0.07, seed=b + k), t0 + k * s16, g)
        for k in range(0, 16, 2):
            put(_hat(0.028 if k % 4 == 0 else 0.018, seed=k), t0 + sw(k), g)
        put(_bass808(f_root, beat * 1.8, 0.14), t0, g)
        put(_bass808(f_root * 1.5, beat * 0.9, 0.1, glide_from=f_root), t0 + 10 * s16, g)
        for n_ in ch:
            put(_keys(root * 2 ** ((rt + n_) / 12), bar * 0.98, 0.045), t0 + 0.02, g)
            put(_keys(root * 2 ** ((rt + n_) / 12), beat * 1.2, 0.02), t0 + 2 * beat + 0.02, g)
        if b % 2 == 1 or late:
            for k, n_ in enumerate(hook):
                put(pluck(root * 2 ** (n_ / 12), s16 * 2.2, 0.03), t0 + sw(2 * k), g)
        t0 += bar; b += 1
    out = out[:int(SR * total)]
    fade = np.minimum(1, (len(out) - np.arange(len(out))) / (SR * 1.0)) * np.minimum(1, np.arange(len(out)) / (SR * 0.05))
    out = out * fade
    return (out / max(1e-6, np.abs(out).max()) * 0.2).astype(np.float32)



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
            st = render_scene(f'{OUT}/st.png', 0, b, overlay(i, part, off, b, dur), rw=rw, rh=rw * 16 // 9,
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
        for n_, (i, part, off, dur) in enumerate(SH):
            f = f'{OUT}/shot{n_:02d}.mp4'
            if not os.path.exists(f):
                b = build_shot(i, part, dur)
                render_scene(f, dur, b, overlay(i, part, off, b, dur), rw=576, rh=1024, fps=RFPS)
                print('shot', n_, 'done', flush=True)
            files.append(f)
        total = sum(D)
        a = music(total, sum(D[:11]) + shot_off(11, 1) - 0.1) * 0.9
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
