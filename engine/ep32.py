# STORY SPINE (episode 028, mood: WARMING)  -- category: ANIMALS (every dog gets one spoken word a day)
# RULE: in this town, every time a dog wakes up, it gets one word to say out loud. Unused words roll over.
#   Ripples: most dogs spend it on "ball"; mailmen hear "MAIL!"; the mayor's dog said "boring" mid-speech; the shelter
#   keeps a WORDS SAVED leaderboard.
# HERO: Biscuit, an old shelter dog in Kennel 9 for nine years. WANT: a home. FLAW: he hides from visitors and keeps
#   saving his words for a "perfect speech" he is too scared to give (3,000 words saved, zero said).
# STAKES: another year in Kennel 9; at the Adoption Fair, his one real shot - the mayor's mansion and a heated bed.
# THE TURN (lines 8-9): the mayor wants a photo op - "say vote." Biscuit opens his mouth... nothing. Stage fright.
#   Then he sees Sam, the silent new kid, holding up a drawing nobody looks at - twin. Same problem.
# THE CHOICE (10-11): he walks away from the mayor and the mansion (and risks no home at all), and of 3,000 saved words
#   spends exactly one on Sam: "Hi."
# CHANGE: Sam says "Hi" back - his first word since moving here (held beat); Sam talks nonstop now, Biscuit sleeps
#   under a wall of drawings, no longer hiding.
# PLANTS: (1) 3,000 saved words (line 2) -> he used one (11) -> button "saving the rest". (2) Sam's drawings (5) ->
#   the drawing nobody looked at (9) -> the bedroom wall of drawings (13). (3) "ball" (1) -> "Ball." "Ball." (14).
# THEME (never said): the words that matter are small ones, said to the right person.
# SETUP/JOKE: 0 S, 1 J (ball / boring), 2 S, 3 J (zero aura), 4 S, 5 J (very flattering), 6 J (gone in minutes),
#   7 J (polls great, say vote), 8 J/TURN (nothing), 9 TURN + J (twin), 10 CHOICE, 11 peak, 12 peak + held beat,
#   13 J (nonstop), 14 J button (ball, ball).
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

OUT = 'ep32'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time a dog wakes up, it gets one word.',
         'Most dogs pick "ball." The mayor\'s dog picked "boring."',
         'Unused words roll over. Biscuit has saved three thousand.',
         'Kennel 9. Hides from visitors. Zero aura.',
         "Sam's the new kid. Hasn't said a word since he moved here.",
         'He sits by Kennel 9 drawing Biscuit. Very flattering.',
         'Adoption Fair. Puppies yelled "ME!" and were gone in minutes.',
         'Then the mayor came by. "Old dog. Polls great. Say vote."',
         'Biscuit opened his mouth. Nothing.',
         'Then he saw Sam, holding up a drawing nobody looked at. Twin.',
         'Biscuit walked away from the mayor.',
         'Three thousand words saved. He used one: "Hi."',
         'And Sam said "Hi" back. His first word here.',
         'His parents took Biscuit home. Sam talks nonstop now.',
         'Biscuit\'s saving the rest. Used two so far: "Ball." "Ball."']
N = len(LINES)
SPLIT = {0: 9, 1: 4, 2: 4, 3: 5, 4: 4, 5: 7, 6: 4, 7: 5, 8: 4, 9: (4, 11), 11: 4, 12: 5, 13: 5, 14: 4}   # index = first word of the next part


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.45) * FPS) / FPS
PAUSE = {12: 0.9}                     # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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


# ---------------------------------------------------------------- cast for this episode
GOLD = '#f5c518'
BISC = dict(fur='#c99a62', belly='#f3e2c4', ear='#7a4a2a', collar='#3f7fe0')
SAM = dict(skin='#8a5a3a', shirt='#3f7fe0', jacket='#3f7fe0', pants='#2b3f5c', hat='beanie', hatcol='#ffd23f', hair='#1a1410')
MOM = dict(skin='#8a5a3a', shirt='#2ecc71', pants='#3a3a3a', hat='long', hair='#111111')
DAD = dict(skin='#7a4a2e', shirt='#ffffff', jacket='#5a3d2b', pants='#1f2a44', hat='hair', hair='#111111', glasses=True)
MAYOR = dict(skin='#f2c9a8', shirt='#ffffff', jacket='#1c1c1e', pants='#1c1c1e', hat='tophat', hatcol='#1c1c1e', hair='#6b4226')
VOL = dict(skin='#f2c9a8', shirt='#2e9d4a', pants='#2b3f5c', hat='cap', hatcol='#2e9d4a', hair='#c94d1a')
PHOTO = dict(skin='#d99a6c', shirt='#222222', pants='#3a3a3a', hat='cap', hatcol='#ff4d4d', hair='#3b2414')
TEACH = dict(skin='#e9b98f', shirt='#ff8fd1', pants='#4a3a5a', hat='bun', hair='#6b4226', glasses=True)
TS = 0.72                      # Sam's (kid) scale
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


def biscuit(sc, pos, s=1.0, yaw=0.0, t=0.0, talk=0.0, look=(0, 0), lid=0.3, mood='flat', walk=0.0, swing=0.0):
    """Biscuit: an old tan shelter dog with a blue collar and a grey muzzle."""
    vc.dog(sc, pos, s, yaw, t=t, talk=talk, look=look, lid=lid, mood=mood, walk=walk, swing=swing, **BISC)


def dog_head(pos, s=1.0, yaw=0.0):
    return tuple(np.array(pos) + rotm(yaw, 0, 0) @ np.array([0, 0.8 * s, -0.5 * s]))


def bub(sc, p, text, dy=0.45):
    label(sc, (p[0], p[1] + dy, p[2]), text, 0.2, kind='bubble')


def drawing(sc, c, s=1.0, R=None, hero=True):
    """Sam's crayon drawing of Biscuit (very flattering: cape, crown, muscles)."""
    R = np.eye(3) if R is None else R
    def P(dx, dy, dz=0.0):
        return tuple(np.array(c, float) + R @ (np.array([dx, dy, dz]) * s))
    sc.box(c, (0.34 * s, 0.25 * s, 0.006 * s), '#fbfaf5', SMOOTH, round_=0.004, R=R)
    if hero:
        sc.ell(P(-0.12, 0.04, -0.008), (0.13, 0.06, 0.003), '#e8322b', SMOOTH, R=R @ rotm(0, 0, 0.45))      # cape
    sc.ell(P(-0.01, -0.01, -0.01), (0.14 * s, 0.075 * s, 0.003 * s), '#c99a62', SMOOTH, R=R)            # body
    for lx in (-0.1, -0.04, 0.05, 0.11):
        sc.box(P(lx, -0.1, -0.01), (0.014 * s, 0.04 * s, 0.003 * s), '#c99a62', SMOOTH, round_=0.002, R=R)
    sc.ell(P(0.15, 0.06, -0.011), (0.065 * s, 0.06 * s, 0.003 * s), '#c99a62', SMOOTH, R=R)              # head
    sc.ell(P(0.21, 0.04, -0.012), (0.03 * s, 0.022 * s, 0.003 * s), '#2a1c18', SMOOTH, R=R)              # nose
    sc.ell(P(0.15, 0.08, -0.013), (0.012 * s, 0.012 * s, 0.002 * s), '#111111', SMOOTH, R=R)             # eye
    sc.box(P(0.0, 0.03, -0.013), (0.09 * s, 0.006 * s, 0.002 * s), '#3f7fe0', SMOOTH, round_=0.001, R=R)  # muscle line
    if hero:
        for k in range(3):                                                                             # crown
            sc.box(P(0.11 + k * 0.04, 0.15, -0.012), (0.012 * s, 0.025 * s, 0.002 * s), GOLD, SMOOTH, round_=0.001, R=R)
        sc.box(P(0.15, 0.125, -0.012), (0.055 * s, 0.01 * s, 0.002 * s), GOLD, SMOOTH, round_=0.001, R=R)
        for k in range(4):                                                                             # crayon stars
            sc.ell(P(-0.28 + 0.06 * k, 0.18 - 0.05 * (k % 2), -0.01), (0.014 * s, 0.014 * s, 0.002 * s), '#ffd23f', SMOOTH, R=R)
    label(sc, P(0.0, -0.2, -0.014), 'BISCUIT THE GREAT', 0.032 * s, (0.15, 0.3, 0.8))


def held_drawing(sc, a, s=1.0, yaw=0.0, up=0.0):
    h1, h2 = np.array(a['hand1']), np.array(a['hand-1'])
    m = (h1 + h2) / 2 + rotm(yaw, 0, 0) @ np.array([0, 0.12 + up, -0.06])
    drawing(sc, tuple(m), s, rotm(yaw, 0, 0))


def sketchbook(sc, a, yaw=0.0):
    h = np.array(a['hand1'])
    R = rotm(yaw, -1.1, 0)
    c = h + rotm(yaw, 0, 0) @ np.array([-0.08, 0.05, -0.1])
    drawing(sc, tuple(c), 0.6, R)


def kennel(sc, x, num, z=1.8, w=1.1, h=1.7, open_=False):
    for sx in (-1, 1):
        sc.box((x + sx * w, h / 2, z + 1.1), (0.04, h / 2, 1.1), '#c8ccd2', SMOOTH, round_=0.01)
    for k in range(-4, 5):
        if open_ and abs(k) <= 1:
            continue
        sc.cyl((x + k * 0.24, h / 2, z), 0.022, h / 2, '#8c949c', PLASTIC, round_=0.005)
    sc.box((x, h, z), (w, 0.035, 0.035), '#8c949c', PLASTIC, round_=0.01)
    sc.box((x, 0.04, z), (w, 0.03, 0.035), '#8c949c', PLASTIC, round_=0.01)
    signboard(sc, (x, h + 0.25, z - 0.02), 0.42, 0.14, '#ffd23f', f'KENNEL {num}', (0.15, 0.15, 0.15), 0.13)
    sc.ell((x + 0.5, 0.07, z + 1.75), (0.42, 0.08, 0.32), '#c0392b', SMOOTH)                          # dog bed
    sc.ell((x + 0.5, 0.11, z + 1.75), (0.3, 0.05, 0.22), '#f4d6c0', SMOOTH)
    sc.cyl((x - 0.55, 0.05, z + 0.45), 0.13, 0.05, '#3f7fe0', PLASTIC, round_=0.02)                     # bowl


def shelter(sc, t, seed=0, pups=True):
    room(sc, '#dfe9f0', '#b9c4cc', w=4.4, d=4.0)
    for k, (x, n) in enumerate(((-3.3, 7), (-1.1, 8), (1.1, 9), (3.3, 10))):
        kennel(sc, x, n, open_=(n == 9))
    signboard(sc, (-2.2, 3.0, 3.88), 1.5, 0.28, '#2f6a8a', 'TOWN ANIMAL SHELTER', (1, 1, 1), 0.2)
    signboard(sc, (1.1, 2.75, 3.88), 1.05, 0.42, '#1c1c22', '', (1, 1, 1))                             # words board
    label(sc, (1.1, 3.03, 3.84), 'WORDS SAVED', 0.13, (1, 0.85, 0.3))
    for j, row in enumerate(('BISCUIT ..... 3,000', 'REX ........... 1', 'PEANUT ....... 0')):
        label(sc, (1.1, 2.8 - j * 0.17, 3.84), row, 0.1, (1, 1, 1) if j else (0.5, 1, 0.6))
    if pups:                                                                                             # neighbours
        rng = np.random.default_rng(seed)
        for k, x in enumerate((-3.3, -1.1, 3.3)):
            jp = abs(math.sin(t * 6 + k * 1.7)) * 0.12
            vc.dog(sc, (x + 0.2, jp, 2.5), 0.55, 0.2 * math.sin(t + k), t=t * 2, mood='smile',
                   fur=['#f2f2f2', '#3b2a20', '#d9b27c'][k], talk=tk(t, k, 9) * 0.6 if k == 1 else 0.0)


def fence(sc, cx, cz, hx, hz, col='#ffffff', open_left=False):
    sides = [(cx - hx, cz - hz, cx + hx, cz - hz), (cx - hx, cz + hz, cx + hx, cz + hz), (cx + hx, cz - hz, cx + hx, cz + hz)]
    if not open_left:
        sides.append((cx - hx, cz - hz, cx - hx, cz + hz))
    for (x0, z0, x1, z1) in sides:
        L = math.hypot(x1 - x0, z1 - z0); n = max(2, int(L / 0.32))
        for k in range(n + 1):
            u = k / n
            sc.box((x0 + (x1 - x0) * u, 0.3, z0 + (z1 - z0) * u), (0.035, 0.3, 0.035), col, SMOOTH, round_=0.01)
        sc.box(((x0 + x1) / 2, 0.42, (z0 + z1) / 2), (max(0.03, abs(x1 - x0) / 2), 0.03, max(0.03, abs(z1 - z0) / 2)), col, SMOOTH, round_=0.01)


def string_lights(sc, t, z=3.7, x0=-9.0, x1=9.0, y=2.85):
    cols = ['#ff4d4d', '#ffd23f', '#2ecc71', '#3f7fe0', '#ff8fd1']
    n = int((x1 - x0) / 0.45)
    for k in range(n):
        x = x0 + k * 0.45
        u = ((x - x0) % 2.6) / 2.6
        V(sc, (x, y - 0.35 * math.sin(u * math.pi), z), (0.08, 0.1, 0.08), cols[k % 5], glow=((k + int(t * 4)) % 3 != 0))


def fair(sc, t, seed=0, pups=4, taken=0.0, bisc_in=True, booth=True):
    """the Adoption Fair in the town square: banner, puppy pen, Biscuit's senior pen, info booth."""
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=False, kids=True, benches=True)
    sc.box((-4.2, 1.7, 4.6), (0.06, 1.7, 0.06), '#5a3d2b', SMOOTH, round_=0.01)
    sc.box((4.2, 1.7, 4.6), (0.06, 1.7, 0.06), '#5a3d2b', SMOOTH, round_=0.01)
    signboard(sc, (0, 3.2, 4.6), 3.0, 0.34, '#ff6f91', 'ADOPTION FAIR', (1, 1, 1), 0.44)
    string_lights(sc, t, z=4.5)
    fence(sc, -2.6, 0.9, 1.3, 0.8)
    signboard(sc, (-2.6, 0.95, 0.06), 0.55, 0.13, '#ffd23f', 'PUPPIES', (0.2, 0.15, 0.1), 0.13)
    for k in range(pups):
        px, pz = -3.4 + k * 0.55, 0.7 + 0.35 * (k % 2)
        jp = abs(math.sin(t * 7 + k * 1.3)) * 0.22
        vc.dog(sc, (px, jp, pz), 0.42, 0.3 * math.sin(k), t=t * 2, mood='smile', talk=tk(t, k, 11) * 0.8,
               fur=['#f2f2f2', '#d9b27c', '#3b2a20', '#ff9a3c', '#c98a4b'][k % 5])
    fence(sc, 2.5, 1.1, 1.0, 1.0, '#d8c4a0', open_left=True)
    sc.box((3.6, 0.7, 0.1), (0.03, 0.7, 0.03), '#5a3d2b', SMOOTH, round_=0.01)
    signboard(sc, (3.6, 1.45, 0.08), 0.5, 0.12, '#3f7fe0', 'SENIOR. SHY.', (1, 1, 1), 0.1)
    if booth:
        sc.box((-0.1, 0.45, 2.3), (0.75, 0.45, 0.35), '#ffffff', SMOOTH, round_=0.02)
        signboard(sc, (-0.1, 0.5, 1.93), 0.62, 0.15, '#2e9d4a', 'ADOPT INFO', (1, 1, 1), 0.15)
        for k in range(3):
            sc.box((-0.5 + k * 0.4, 0.93, 2.3), (0.12, 0.02, 0.16), ['#ffd23f', '#ff8fd1', '#9fe3ff'][k], SMOOTH, round_=0.005)


def plaza_people(sc, t, seed, spots, react='idle', s=0.85, look=(0, 0), pets=True):
    rng = np.random.default_rng(seed)
    for k, (x, z) in enumerate(spots):
        p = rperson(rng)
        y0 = 0.12 if (z < -1.45 or 3.9 < z < 4.7) else 0.02
        r = react if isinstance(react, str) else react[k % len(react)]
        if r == 'cheer':
            kw = dict(mood='smile', pose='cheer', look=look)
        elif r == 'shock':
            kw = dict(mood='shock', arm=0.7 + 0.1 * math.sin(t * 9 + k), arm2=0.7, look=look)
        elif r == 'laugh':
            kw = laugh(t, k)
        elif r == 'aww':
            kw = dict(mood='smile', arm=0.3, arm2=0.3, hold=0.5, lid=0.35, look=look)
        elif r == 'walk':
            kw = dict(mood='smile', walk=t * 7 + k, swing=1.0, look=look)
        else:
            kw = dict(mood=['smile', 'smile', 'flat', 'smug'][k % 4], arm=0.1, look=look)
        noob(sc, (x, y0, z), s, 0.25 * math.sin(k * 2.1), **kw, **p)
        if pets and k % 4 == 1:
            vc.dog(sc, (x + 0.65, y0 + abs(math.sin(t * 7 + k)) * 0.1, z - 0.2), 0.5, 0.0,
                   fur=['#c98a4b', '#f2f2f2', '#3b2a20', '#d9b27c'][k % 4], t=t * 2)


BP = (2.6, 0.0, 1.45)          # Biscuit's spot in his fair pen
SAMP = (-1.15, 0.02, 2.4)      # Sam, beside the info booth
FAIR_SPOTS = [(-6.4, -1.9), (-4.9, -2.0), (5.2, -1.9), (6.8, -1.8), (-6.0, 2.9), (1.6, 3.2), (4.2, 2.8),
              (6.4, 2.6), (-7.0, 4.3), (7.2, 4.3), (-4.6, 3.6)]


def camera_prop(sc, h, t, flash=True):
    sc.box((h[0], h[1] + 0.1, h[2] - 0.1), (0.13, 0.09, 0.07), '#1c1c22', PLASTIC, round_=0.02)
    sc.cyl((h[0], h[1] + 0.1, h[2] - 0.2), 0.055, 0.05, '#2a2a30', PLASTIC, round_=0.01, R=rotm(0, math.pi / 2, 0))
    if flash and (t * 2.3) % 1 < 0.12:
        sc.ell((h[0] + 0.07, h[1] + 0.22, h[2] - 0.12), (0.07, 0.05, 0.03), '#ffffff', EMIT)


def doghouse(sc, x, z, col='#c0392b'):
    sc.box((x, 0.45, z), (0.6, 0.45, 0.55), col, SMOOTH, round_=0.02)
    for sg in (-1, 1):
        sc.box((x + sg * 0.32, 1.08, z), (0.42, 0.04, 0.62), '#ffffff', SMOOTH, round_=0.01, R=rotm(0, 0, -sg * 0.62))
    sc.box((x, 0.36, z - 0.56), (0.25, 0.3, 0.01), '#2a1a12', SMOOTH, round_=0.02)


def classroom(sc, t):
    room(sc, '#f3e7c9', '#a8794e', w=4.0, d=3.0)
    sc.box((0, 2.0, 2.88), (1.9, 0.75, 0.04), '#ffffff', SMOOTH, round_=0.01)
    label(sc, (0, 2.15, 2.82), 'WELCOME, SAM!', 0.32, (0.2, 0.35, 0.85))
    for k in range(5):
        sc.ell((-1.5 + k * 0.75, 1.65, 2.83), (0.08, 0.08, 0.01), ['#ff4d4d', '#ffd23f', '#2ecc71', '#3f7fe0', '#ff8fd1'][k], SMOOTH)


def desk(sc, x, z):
    sc.box((x, 0.62, z - 0.25), (0.42, 0.03, 0.28), '#c49a6c', SMOOTH, round_=0.01)
    for sx in (-0.36, 0.36):
        sc.box((x + sx, 0.31, z - 0.25), (0.03, 0.31, 0.03), '#5a5a62', SMOOTH, round_=0.005)


def bedroom2(sc, t, lamp=True):
    room(sc, '#a9c7e8', '#8a6a4a', w=3.4, d=3.0)
    for k in range(14):                                                                  # wall of Biscuit drawings
        r, c = divmod(k, 7)
        drawing(sc, (-2.4 + c * 0.8, 2.75 - r * 0.62, 2.88), 0.95, None, hero=(k % 3 != 1))
    V(sc, (-0.4, 0.3, 1.9), (2.2, 0.6, 1.4), '#7a5232', 'plank')                        # bed
    V(sc, (-0.4, 0.65, 1.9), (2.1, 0.14, 1.3), '#f4f1ea')
    V(sc, (-0.4, 0.75, 1.75), (2.0, 0.12, 1.0), '#ffd23f', 'stripe', '#f5b800')
    V(sc, (-1.3, 0.8, 2.3), (0.5, 0.18, 0.4), '#ffffff')
    V(sc, (1.7, 0.4, 2.0), (0.6, 0.8, 0.6), '#8a5a33', 'plank')
    if lamp:
        sc.cyl((1.7, 0.95, 2.0), 0.05, 0.15, '#f4f1ea', SMOOTH, round_=0.01)
        sc.cyl((1.7, 1.25, 2.0), 0.18, 0.13, '#fff1c0', EMIT, round_=0.03)


def moving_truck(sc, x, z):
    sc.box((x - 0.4, 1.25, z), (1.6, 1.1, 0.85), '#f4f1ea', SMOOTH, round_=0.04)
    sc.box((x + 1.65, 0.95, z), (0.5, 0.8, 0.82), '#ff8c1a', SMOOTH, round_=0.05)
    sc.box((x + 1.85, 1.25, z - 0.1), (0.3, 0.3, 0.84), '#8fc3e6', SMOOTH, round_=0.03)
    for wx in (-1.4, 0.7, 1.6):
        for sz in (-0.85, 0.85):
            sc.cyl((x + wx, 0.3, z + sz), 0.3, 0.08, '#1c1c1e', SMOOTH, round_=0.03, R=rotm(0, math.pi / 2, 0))
    label(sc, (x - 0.4, 1.4, z - 0.87), 'MOVING DAY', 0.3, (1, 0.55, 0.1))


def box_prop(sc, a, s=1.0):
    h1, h2 = np.array(a['hand1']), np.array(a['hand-1'])
    m = (h1 + h2) / 2 + np.array([0, 0.1, -0.12])
    sc.box(tuple(m), (0.28 * s, 0.22 * s, 0.22 * s), '#c9a06a', SMOOTH, round_=0.01)
    sc.box((m[0], m[1] + 0.05, m[2] - 0.225 * s), (0.1, 0.03, 0.005), '#8a6a3a', SMOOTH, round_=0.002)


def ball(sc, p):
    sc.ell(p, (0.1, 0.1, 0.1), '#c8ff3a', PLASTIC)


TINT = {}
NIGHT = (0.42, 0.48, 0.82)
EVE = (0.95, 0.72, 0.62)
DIST = {(0, 1): 1.25, (4, 1): 1.3, (13, 1): 1.35, (6, 1): 1.2, (7, 0): 1.2, (7, 1): 1.7, (8, 1): 1.6, (11, 0): 1.2, (12, 0): 1.2}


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
        sc = Scene(); sc.labels = []; u = t / max(dur, 0.1)
        # ---------------------------------------------------------- 0: the rule
        if i == 0 and part == 0:
            street(sc, t, 0); crowd(sc, t, 1, n=22, xr=(-8, 8), pets=0.8, far=6, avoid=(0.0, 2.2, 0))
            doghouse(sc, 1.4, -2.0)
            wake = ease((t - dur * 0.6) / 0.5)
            vc.dog(sc, (0.4, 0.12, -2.0), 0.9, -0.4, t=t, lid=1.0 - wake, mood='smile' if wake > 0.5 else 'flat',
                   fur='#f2f2f2', belly='#ffffff', ear='#c98a4b')
            a = noob(sc, (-1.0, 0.12, -1.9), 0.9, 0.5, mood='smile', look=(0.6, -0.2), arm=0.1, arm2=0.4, hold=0.5,
                     **rperson(np.random.default_rng(5)))
            sc.cyl(tuple(np.array(a['hand1']) + np.array([0, 0.08, -0.06])), 0.05, 0.07, '#ffffff', SMOOTH, round_=0.01)
            return (sc,) + zoom_in(t, dur, (0.1, 1.9, -6.2), (0.1, 1.0, -1.9))
        if i == 0 and part == 1:
            street(sc, t, 0, cars=False); crowd(sc, t, 2, n=10, xr=(-7, 7), pets=0.5, near=1.0)
            doghouse(sc, 1.4, -2.0)
            vc.dog(sc, (0.4, 0.12, -2.0), 0.9, -0.2, t=t, lid=0.0, mood='smile', talk=0.5 * tk(t, 0, 7) if t > 1.2 else 0.0,
                   fur='#f2f2f2', belly='#ffffff', ear='#c98a4b', look=(0, 0.2))
            if t > 1.2:
                bub(sc, dog_head((0.4, 0.12, -2.0), 0.9), 'morning.', 0.4)
            return (sc,) + cam((-0.6, 1.3, -4.4), (0.6, 0.75, -2.0), t, dur, 0.18, 0.006, 46)
        # ---------------------------------------------------------- 1: ball / boring
        if i == 1 and part == 0:
            street(sc, t, 3); crowd(sc, t, 4, n=12, xr=(-8, 8), pets=0.5, near=1.0)
            for k, (x, col) in enumerate(((-0.85, '#d9b27c'), (0.0, '#3b2a20'), (0.85, '#ff9a3c'))):
                jp = abs(math.sin(t * 7 + k * 2)) * 0.18
                vc.dog(sc, (x, 0.12 + jp, -1.9), 0.6, 0.25 * (1 - k), t=t * 2, mood='smile', fur=col,
                       talk=0.7 if (t * 2 + k * 0.33) % 1 < 0.4 else 0.0)
                if t > 0.15 + 0.25 * k:
                    bub(sc, dog_head((x, 0.12, -1.9), 0.6), ['ball.', 'BALL.', 'ball?'][k], 0.3 + 0.25 * (k % 2))
                ball(sc, (x + 0.25, 0.22, -2.3))
            return (sc,) + cam((0.0, 1.5, -5.2), (0.0, 0.8, -1.9), t, dur, 0.12, 0.008, 50)
        if i == 1 and part == 1:
            suburb(sc, t, 6, plaza=True); town_life(sc, t, 6, cars=False, kids=False)
            sc.box((0, 0.3, 1.6), (2.4, 0.3, 1.0), '#8b5a2b', SMOOTH, round_=0.02)
            signboard(sc, (0, 2.9, 2.7), 1.6, 0.3, '#1f4fa8', 'MAYOR SPEAKS', (1, 1, 1), 0.34)
            sc.box((0, 1.6, 2.75), (2.0, 1.0, 0.05), '#a3161a', SMOOTH, round_=0.02)
            sc.box((-0.3, 0.95, 1.2), (0.32, 0.35, 0.2), '#5a3d2b', SMOOTH, round_=0.02)
            label(sc, (-0.3, 0.98, 0.99), 'VOTE', 0.14, (1, 0.9, 0.4))
            noob(sc, (-0.25, 0.6, 1.55), 0.9, 0.0, mood='shock', arm=0.4, arm2=1.0 + 0.2 * math.sin(t * 6), look=(0.6, 0),
                 talk=0.0 if t > 0.5 else 0.5 * tk(t), **MAYOR)
            p = (0.6, 0.6, 1.2)
            vc.dog(sc, p, 0.7, -0.3, t=t, lid=0.6, mood='flat', talk=0.6 if 0.3 < t < 1.0 else 0.0, fur='#f4f1ec',
                   belly='#ffffff', ear='#9a9a9a', collar='#f5c518')
            if t > 0.3:
                bub(sc, dog_head(p, 0.7), 'boring.', 0.35)
            flank(sc, t, 7, (-2.8, -1.6, 1.9, 3.0), z=-0.6, laughing=t > 0.9, s=0.8)
            return (sc,) + cam((0.3, 2.0, -4.6), (0.2, 1.55, 1.3), t, dur, 0.12, 0.006, 48)
        # ---------------------------------------------------------- 2: words roll over, Biscuit saved 3000
        if i == 2 and part == 0:
            shelter(sc, t, 8)
            biscuit(sc, (1.1, 0.0, 3.4), 0.9, 0.0, t=t, lid=0.5)
            noob(sc, (-0.45, 0.0, 1.45), 0.9, 0.5, mood='smile', look=(0.6, 0.4), pose='point', **VOL)
            return (sc,) + cam((0.7, 2.0, -3.6), (0.8, 1.7, 2.8), t, dur, 0.1, 0.005, 50)
        if i == 2 and part == 1:
            shelter(sc, t, 8)
            biscuit(sc, (1.1, 0.0, 3.3), 0.9, -0.1, t=t, lid=0.45, look=(0.2, 0.3))
            sparkle(sc, (1.1, 1.2, 3.0), t, 6, 0.45, 0.9)
            return (sc,) + cam((1.1, 1.05, 0.5), (1.1, 0.6, 3.0), t, dur, 0.2, 0.004, 46)
        # ---------------------------------------------------------- 3: kennel 9, hides, zero aura
        if i == 3 and part == 0:
            shelter(sc, t, 9)
            biscuit(sc, (1.45, 0.0, 3.5), 0.9, 0.5, t=t, lid=0.6, look=(0.6, -0.3))
            rng = np.random.default_rng(31)
            for k, x in enumerate((-2.2 + 3.0 * u, -0.9 + 3.0 * u)):
                noob(sc, (x, 0.0, 0.9), 0.88 if k == 0 else 0.68, -math.pi / 2 + 0.6, mood='smile', walk=t * 7 + k, swing=1.0,
                     look=(0.6, 0.0), **rperson(rng))
            return (sc,) + cam((2.4, 1.8, -2.6), (1.2, 1.0, 2.6), t, dur, 0.15, 0.005, 50)
        if i == 3 and part == 1:
            shelter(sc, t, 9)
            biscuit(sc, (1.2, 0.0, 3.4), 0.9, 0.1, t=t, lid=0.55, look=(0.1, -0.6))
            return (sc,) + cam((1.1, 0.95, 0.6), (1.15, 0.55, 3.1), t, dur, 0.22, 0.003, 46)
        # ---------------------------------------------------------- 4: Sam, new kid, silent
        if i == 4 and part == 0:
            street(sc, t, 10, cars=False); crowd(sc, t, 11, n=12, xr=(-8, 8), pets=0.5, near=1.0)
            moving_truck(sc, 1.6, LANES[0])
            a = noob(sc, (-0.6, 0.12, -1.9), TS, 0.2, mood='flat', arm=0.1, arm2=0.1, hold=0.85, look=(0.2, -0.2), **SAM)
            box_prop(sc, a, 0.8)
            b2 = noob(sc, (-2.1, 0.12, -1.8), 0.92, 0.4, mood='smile', arm=0.1, arm2=0.1, hold=0.85, look=(0.6, 0.0), **DAD)
            box_prop(sc, b2, 1.0)
            noob(sc, (0.9, 0.12, -1.75), 0.9, -0.4, mood='smile', look=(-0.6, 0.0), pose='wave', **MOM)
            return (sc,) + zoom_in(t, dur, (-0.6, 1.9, -6.6), (-0.6, 1.1, -1.9))
        if i == 4 and part == 1:
            classroom(sc, t)
            rng = np.random.default_rng(41)
            for k, (x, z) in enumerate(((-2.2, 0.4), (-1.0, 1.3), (1.2, 1.3), (2.3, 0.4))):
                desk(sc, x, z)
                noob(sc, (x, 0.0, z), TS, 0.0, mood='smile', talk=0.6 * tk(t, k, 9), look=(-0.3 * x, 0), arm=0.1,
                     arm2=0.6 + 0.4 * math.sin(t * 5 + k), **rperson(rng))
            desk(sc, 0.0, 0.2)
            a = noob(sc, (0.0, 0.0, 0.2), TS, 0.0, mood='flat', lid=0.3, look=(0.0, -0.4), **SAM)
            bub(sc, a['top'], '...', 0.15)
            label(sc, (-2.2, 1.85, 0.4), 'lol', 0.2, kind='bubble')
            label(sc, (2.3, 1.85, 0.4), 'no way', 0.2, kind='bubble')
            return (sc,) + cam((0.0, 1.55, -2.6), (0.0, 1.15, 0.4), t, dur, 0.22, 0.004, 50)
        # ---------------------------------------------------------- 5: Sam draws Biscuit
        if i == 5 and part == 0:
            shelter(sc, t, 12)
            biscuit(sc, (1.15, 0.0, 2.15), 0.85, yaw_to(1.15, 2.15, -0.3, 1.2), t=t, lid=0.1, look=(0.0, -0.2), mood='smile')
            yw = yaw_to(0.0, 1.3, 1.15, 2.0) * 0.5
            look_up = (t % 1.4) > 0.8
            a = noob(sc, (-0.3, 0.05, 1.2), TS, yw, mood='smile', sit=True, arm=0.1, arm2=0.25, hold=0.6,
                     look=(0.0, 0.2 if look_up else -0.5), **SAM)
            sketchbook(sc, a, yw)
            return (sc,) + cam((0.25, 1.5, -2.9), (0.3, 0.95, 1.6), t, dur, 0.12, 0.004, 50)
        if i == 5 and part == 1:
            shelter(sc, t, 12, pups=False)
            drawing(sc, (0.0, 1.0, 0.0), 1.0, rotm(0, -0.25, 0))
            return (sc,) + cam((0.0, 1.3, -1.3), (0.0, 0.97, 0.0), t, dur, 0.15, 0.002, 44)
        # ---------------------------------------------------------- 6: Adoption Fair
        if i == 6 and part == 0:
            fair(sc, t, 13)
            plaza_people(sc, t, 14, FAIR_SPOTS, react='walk')
            biscuit(sc, BP, 0.85, 0.3, t=t, lid=0.5)
            return (sc,) + zoom_in(t, dur, (-0.6, 2.6, -6.4), (-0.6, 1.0, 0.8))
        if i == 6 and part == 1:
            fair(sc, t, 13, pups=4)
            for k in range(4):
                px, pz = -3.4 + k * 0.55, 0.7 + 0.35 * (k % 2)
                if (t * 2 + k * 0.3) % 1.2 < 0.7:
                    bub(sc, (px, 0.25, pz), 'ME!', 0.35)
            rng = np.random.default_rng(15)
            for k, x in enumerate((-4.6, -0.9)):
                a = noob(sc, (x + (-1.2 * u if k == 0 else 1.0 * u), 0.02, -0.3), 0.88, (0.4 if k else -0.4) + math.pi * 0,
                         mood='smile', walk=t * 7, swing=0.6, arm=0.1, arm2=0.1, hold=0.8, **rperson(rng))
                h = (np.array(a['hand1']) + np.array(a['hand-1'])) / 2
                vc.dog(sc, (h[0], h[1] - 0.15, h[2] - 0.15), 0.38, 0.0, t=t * 2, mood='smile', fur=['#ff9a3c', '#3b2a20'][k])
            sticker_dummy = None
            return (sc,) + cam((-2.4, 1.7, -3.4), (-2.6, 0.6, 0.8), t, dur, 0.15, 0.007, 50)
        # ---------------------------------------------------------- 7: the mayor
        if i == 7 and part == 0:
            fair(sc, t, 13, pups=1)
            plaza_people(sc, t, 16, FAIR_SPOTS, react='idle')
            mx = 0.2 + 1.4 * ease(u * 1.2)
            noob(sc, (mx, 0.02, -0.4), 0.92, -0.6, mood='smug', walk=t * 7, swing=1.0 if u < 0.8 else 0.0, look=(0.6, 0), **MAYOR)
            a = noob(sc, (mx - 1.2, 0.02, -0.05), 0.88, -0.6, mood='flat', arm=0.1, arm2=0.1, hold=0.9, walk=t * 7, swing=0.5, **PHOTO)
            camera_prop(sc, a['hand1'], t)
            biscuit(sc, BP, 0.85, 0.4, t=t, lid=0.55, look=(-0.4, 0))
            return (sc,) + cam((0.6, 2.0, -5.2), (1.6, 1.0, 0.6), t, dur, 0.15, 0.006, 50)
        if i == 7 and part == 1:
            fair(sc, t, 13, pups=1)
            noob(sc, (2.1, 0.02, -0.15), 0.92, yaw_to(2.1, -0.15, BP[0], BP[2]), mood='smug', arm=0.1, arm2=1.2, look=(0.3, -0.4),
                 talk=0.5 * tk(t), **MAYOR)
            biscuit(sc, BP, 0.85, -0.5, t=t, lid=0.4, look=(-0.6, 0.2))
            label(sc, (2.1, 2.75, -0.15), 'say "vote."', 0.2, kind='bubble')
            return (sc,) + cam((4.6, 1.6, -2.4), (2.8, 1.0, 0.1), t, dur, 0.15, 0.004, 48)
        # ---------------------------------------------------------- 8: opened his mouth. nothing.
        if i == 8 and part == 0:
            fair(sc, t, 13, pups=1)
            biscuit(sc, BP, 0.85, 0.0, t=t, lid=0.0, talk=min(1, t * 3) * 0.9, look=(-0.3, 0.3))
            return (sc,) + cam((2.55, 1.05, -0.2), (2.6, 0.7, 1.1), t, dur, 0.2, 0.003, 46)
        if i == 8 and part == 1:
            fair(sc, t, 13, pups=1)
            biscuit(sc, BP, 0.85, -0.3, t=t, lid=0.2, talk=0.9, look=(-0.3, 0.3))
            noob(sc, (1.7, 0.02, -0.3), 0.92, yaw_to(1.7, -0.3, BP[0], BP[2]), mood='flat', arm=0.1, arm2=0.1, look=(0.4, -0.4), lid=0.4, **MAYOR)
            a = noob(sc, (1.0, 0.02, -0.7), 0.88, yaw_to(1.0, -0.7, BP[0], BP[2]), mood='flat', arm=0.1, arm2=0.1, hold=0.9, **PHOTO)
            camera_prop(sc, a['hand1'], t, flash=False)
            return (sc,) + cam((2.4, 1.8, -4.4), (1.75, 0.9, -0.45), t, dur, 0.1, 0.003, 50)
        # ---------------------------------------------------------- 9: Sam with the drawing. Twin.
        if i == 9 and part == 0:
            fair(sc, t, 13, pups=1)
            biscuit(sc, BP, 0.85, yaw_to(BP[0], BP[2], SAMP[0], SAMP[2]) * ease(u * 1.4), t=t, lid=0.2, look=(-0.4, 0.1))
            return (sc,) + cam((2.75, 1.05, -0.2), (2.6, 0.7, 1.1), t, dur, 0.15, 0.003, 46)
        if i == 9 and part == 1:
            fair(sc, t, 13, pups=4)
            a = noob(sc, SAMP, TS, 0.2, mood='sad', arm=0.1, arm2=0.1, hold=0.95, look=(0.0, 0.1), **SAM)
            held_drawing(sc, a, 1.0, 0.2, -0.32)
            noob(sc, (-2.3, 0.02, -0.2), 0.92, math.pi, mood='smile', arm=0.1, look=(0, 0), **MOM)
            noob(sc, (-3.4, 0.02, -0.25), 0.94, math.pi, mood='smile', pose='point', **DAD)
            plaza_people(sc, t, 17, FAIR_SPOTS[:6], react='idle')
            return (sc,) + cam((-0.8, 1.6, -2.4), (-1.15, 1.2, 2.4), t, dur, 0.2, 0.003, 46)
        if i == 9 and part == 2:
            fair(sc, t, 13, pups=1)
            biscuit(sc, BP, 0.85, yaw_to(BP[0], BP[2], SAMP[0], SAMP[2]), t=t, lid=0.1, look=(0.0, 0.2), mood='flat')
            return (sc,) + cam((0.9, 1.15, 2.5), (2.4, 0.7, 1.5), t, dur, 0.15, 0.003, 46)
        # ---------------------------------------------------------- 10: walks away from the mayor
        if i == 10:
            fair(sc, t, 13, pups=2)
            bx = BP[0] - 1.9 * ease(u)
            biscuit(sc, (bx, 0.0, BP[2] + 0.2 * u), 0.85, yaw_to(0, 0, -1, 0.1), t=t, lid=0.0, walk=t * 9, swing=1.0, look=(0.0, 0.1))
            noob(sc, (3.4, 0.02, 0.0), 0.92, -0.4, mood='shock', arm=0.7, arm2=0.7, look=(-0.6, 0), **MAYOR)
            plaza_people(sc, t, 18, FAIR_SPOTS, react='shock', look=(-0.5, 0))
            label(sc, (5.2, 2.4, -1.9), 'he left?', 0.2, kind='bubble')
            return (sc,) + swoop((3.4, 1.6, -3.6), (0.8, 1.5, -3.4), (2.6, 0.8, 1.0), (1.0, 0.7, 1.6), t, dur, 50, 0.006)
        # ---------------------------------------------------------- 11: "Hi."
        if i == 11 and part == 0:
            fair(sc, t, 13, pups=1)
            bz = 1.0 + 0.6 * ease(u)
            biscuit(sc, (-0.45, 0.0, bz), 0.85, math.pi - 0.4, t=t, lid=0.0, walk=t * 7, swing=1.0 - u)
            a = noob(sc, SAMP, TS, 0.3, mood='shock', arm=0.1, arm2=0.1, hold=0.95, look=(0.3, -0.4), **SAM)
            held_drawing(sc, a, 1.0, 0.3, -0.32)
            return (sc,) + cam((0.9, 1.3, -1.4), (-0.8, 0.9, 2.0), t, dur, 0.15, 0.004, 48)
        if i == 11 and part == 1:
            fair(sc, t, 13, pups=1, booth=False)
            p = (-0.55, 0.0, 1.7)
            yw = yaw_to(p[0], p[2], SAMP[0], SAMP[2])
            biscuit(sc, p, 0.85, yw, t=t, lid=0.0, talk=0.8 if 0.25 < t < 0.75 else 0.0, look=(0, 0.4), mood='smile')
            a = noob(sc, SAMP, TS, 0.5, mood='shock', arm=0.1, arm2=0.1, hold=0.2, look=(0.4, -0.5), **SAM)
            if t > 0.25:
                bub(sc, dog_head(p, 0.85, yw), 'Hi.', 0.4)
            return (sc,) + cam((-2.9, 1.25, 1.6), (-0.6, 0.7, 1.75), t, dur, 0.2, 0.003, 46)
        # ---------------------------------------------------------- 12: Sam says Hi back (peak, held beat)
        if i == 12 and part == 0:
            fair(sc, t, 13, pups=1)
            p = (-0.55, 0.0, 1.7)
            biscuit(sc, p, 0.85, yaw_to(p[0], p[2], SAMP[0], SAMP[2]), t=t, lid=0.0, look=(0, 0.4), mood='smile')
            sm = t > 0.5
            a = noob(sc, SAMP, TS, 0.6, mood='smile' if sm else 'shock', arm=0.1, arm2=0.1, hold=0.0,
                     talk=0.7 if 0.45 < t < 0.9 else 0.0, look=(0.4, -0.5), **SAM)
            if t > 0.45:
                bub(sc, a['top'], 'Hi.', 0.1)
            return (sc,) + cam((0.3, 1.45, 0.3), (-1.1, 1.25, 2.4), t, dur, 0.2, 0.003, 46)
        if i == 12 and part == 1:
            fair(sc, t, 13, pups=1)
            a = noob(sc, SAMP, TS, 0.4, mood='smile', pose='hug', look=(0.3, -0.4), lid=0.3, **SAM)
            biscuit(sc, (-0.75, 0.0, 1.85), 0.85, yaw_to(-0.75, 1.85, SAMP[0], SAMP[2]), t=t, lid=0.6, mood='smile')
            mt = ease((t - 0.6) / 0.6)
            noob(sc, (-2.4, 0.02, 0.4), 0.92, math.pi - 2.4 * mt, mood='shock' if mt < 0.9 else 'smile', arm=0.4, arm2=0.4 + 1.5 * mt,
                 look=(0.4, 0), **MOM)
            noob(sc, (-3.5, 0.02, 0.2), 0.94, math.pi - 2.3 * mt, mood='shock', arm=0.6 * mt, arm2=0.6 * mt, look=(0.4, 0), **DAD)
            plaza_people(sc, t, 19, FAIR_SPOTS[4:], react='aww', look=(-0.3, 0))
            sparkle(sc, (-0.95, 1.6, 2.2), t, 8, 0.7, 1.0)
            return (sc,) + cam((0.2, 1.7, -3.4), (-1.3, 1.0, 1.8), t, dur, 0.3, 0.002, 48)
        # ---------------------------------------------------------- 13: home; Sam talks nonstop
        if i == 13 and part == 0:
            street(sc, t, 20, cars=False); house_lights(sc, 20, 1.0)
            crowd(sc, t, 21, n=8, xr=(-8, 8), pets=0.5, near=1.0)
            x0 = -1.2 + 1.4 * u
            noob(sc, (x0 - 1.3, 0.12, -1.85), 0.92, -0.9, mood='smile', walk=t * 7, swing=1.0, **DAD)
            noob(sc, (x0 + 1.4, 0.12, -1.85), 0.9, -0.9, mood='smile', walk=t * 7 + 1, swing=1.0, **MOM)
            noob(sc, (x0, 0.12, -1.9), TS, -0.9, mood='smile', walk=t * 8, swing=1.0, talk=0.6 * tk(t, 0, 9), look=(0.5, 0.0), **SAM)
            biscuit(sc, (x0 + 0.65, 0.12, -2.2), 0.8, -1.2, t=t, lid=0.0, mood='smile', walk=t * 9, swing=1.0)
            return (sc,) + zoom_in(t, dur, (x0 * 0.5 + 0.2, 1.8, -6.0), (0.2, 1.0, -1.9))
        if i == 13 and part == 1:
            bedroom2(sc, t)
            a = noob(sc, (0.2, 0.62, 1.4), TS, -0.3, mood='smile', sit=True, talk=0.65 * tk(t, 0, 10), arm=0.3,
                     arm2=0.9 + 0.3 * math.sin(t * 5), look=(0.6, 0.0), **SAM)
            biscuit(sc, (-0.9, 0.78, 1.55), 0.75, 0.6, t=t, lid=0.55 + 0.3 * u, mood='smile', look=(0.5, 0.0))
            label(sc, (0.0, 2.55, 1.4), 'and then the dinosaur...', 0.2, kind='bubble')
            return (sc,) + cam((0.1, 1.6, -1.8), (-0.3, 1.2, 1.5), t, dur, 0.18, 0.003, 50)
        # ---------------------------------------------------------- 14: saving the rest. "Ball." "Ball."
        if i == 14 and part == 0:
            street(sc, t, 22); crowd(sc, t, 23, n=12, xr=(-8, 8), pets=0.5, near=1.0)
            a = noob(sc, (-0.7, 0.12, -1.9), TS, 0.4, mood='smile', talk=0.5 * tk(t, 1, 9), look=(0.6, -0.2), arm=0.2, arm2=0.5,
                     **SAM)
            biscuit(sc, (0.6, 0.12, -2.0), 0.85, -0.5, t=t, lid=0.0, mood='smile', look=(-0.5, 0.1))
            label(sc, (-0.7, 2.3, -1.9), 'and then...', 0.2, kind='bubble')
            return (sc,) + cam((0.0, 1.4, -6.5), (0.0, 0.9, -1.9), t, dur, 0.12, 0.006, 48)
        if i == 14 and part == 1:
            street(sc, t, 22); crowd(sc, t, 23, n=12, xr=(-8, 8), pets=0.5, near=1.0)
            p = (0.5, 0.12, -2.0)
            jp = abs(math.sin(t * 6)) * 0.15
            biscuit(sc, (p[0], p[1] + jp, p[2]), 0.85, -0.4, t=t, lid=0.0, mood='smile',
                    talk=0.8 if (0.3 < t < 0.7 or 1.25 < t < 1.65) else 0.0, look=(-0.4, 0.3))
            a = noob(sc, (-0.9, 0.12, -1.9), TS, 0.4, mood='smile', look=(0.6, -0.2), arm=0.1, arm2=2.2 + 0.4 * math.sin(t * 4), **SAM)
            ball(sc, tuple(np.array(a['hand1']) + np.array([0, 0.1, 0])))
            if t > 0.3:
                bub(sc, dog_head(p, 0.85, -0.4), 'Ball.' if t < 1.25 else 'Ball.', 0.4)
            return (sc,) + cam((0.0, 1.3, -6.0), (-0.1, 0.9, -1.9), t, dur, 0.15, 0.005, 48)
        raise ValueError((i, part))
    return b


TINT[(13, 0)] = lambda t, dur: 0.45
TINT[(13, 1)] = lambda t, dur: 0.3

CD = (1.0, 0.85, 0.2)
STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 1): [('1 WORD / DAY', 0.5, 0.25, 0.3, 9, (1.0, 0.85, 0.2), 110, -0.06)],
    (1, 1): [('L', 0.75, 0.25, 0.5, 9, (1.0, 0.3, 0.3), 240, 0.12)],
    (2, 1): [('3,000 WORDS', 0.5, 0.24, 0.1, 9, (0.5, 1.0, 0.6), 120, -0.05)],
    (3, 1): [('0 AURA', 0.5, 0.25, 0.1, 9, (0.6, 0.6, 0.65), 140, 0.06)],
    (8, 1): [('...', 0.5, 0.3, 0.1, 9, (1, 1, 1), 200, 0.0)],
    (9, 2): [('TWIN', 0.5, 0.26, 0.05, 9, (0.4, 0.75, 1.0), 170, -0.08)],
    (12, 1): [('HEART', 0.5, 0.24, 0.3, 9, (1.0, 0.35, 0.5), 120, 0.0)],
}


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
        a = music(total, sum(D[:12]) + 0.3) * 0.9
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