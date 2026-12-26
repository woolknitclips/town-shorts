# STORY SPINE (episode 033, mood: FUNNY) -- category: FOOD (your cooking tastes like how you feel about the eater)
# RULE: in this town, every time you cook for someone, it tastes like how you feel about them.
#   Ripples: grandma's soup tastes like a hug, teen toast tastes like "k."; picnics expose coworkers ("a meeting");
#   elections are decided by soup - the town votes with spoons.
# HERO: Mayor Gerald Pemberton, thirty years in office (the town's running joke, told from the "villain's" side).
#   WANT: win one more election. FLAW: loves exactly one person - himself; knows nobody's name, uses cheat cards.
# STAKES: his office, the only thing he has (dinner for one, with his own portrait).
# RIVAL WITH A POINT OF VIEW: Rosa, the lunch lady - knows every kid's name and feeds everyone, even rivals.
# THE TURN (lines 6-9): debate night his soup tastes like "per my last email" (cooked); backstage Rosa brings him a
#   bowl anyway - it tastes like the best day of his life (she genuinely likes him), and she calls him Gerald.
#   His cheat card for her is blank: he never learned her name.
# THE CHOICE (10): on live TV he drops the cards and says "Vote Rosa" - he gives up the election himself.
# CHANGE (11-13): loses by every vote, including his own (he voted Rosa, smiling); works her lunch line with a name
#   tag, greets kids by name ("hi, Milo"), his mac tastes like "decent uncle"; the portrait shrank, kids' drawings
#   around it.
# PLANTS: (1) dinner with his portrait / "tastes like: me" (2) -> "still cooks for himself, tastes a little worse
#   now. Growth." (13). (2) the cheat cards (4) -> blank card (9) -> dropped cards (10). (3) "a hug" (1) -> Rosa's
#   soup at the debate (6). (4) Rosa: "hi Milo!" (4) -> the mayor: "hi, Milo." (12).
# THEME (never said): you can't fake caring about people - and learning their names beats winning.
# SETUP/JOKE: 0 S, 1 J (teen toast "k."), 2 J (himself / portrait), 3 S+J (elections by soup), 4 J (cheat cards),
#   5 J (parking ticket), 6 J ("per my last email", cooked), 7 S/TURN, 8 S, 9 reveal, 10 CHOICE + held beat,
#   11 J (including his), 12 J (decent uncle), 13 J button (growth).
# TRENDS (Dec 2026 search): "cooked", "chat" asides, aura/L stickers, "k." as the driest text reply.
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

OUT = 'ep37'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time you cook for someone, it tastes like how you feel about them.',
         'Grandma\'s soup tastes like a hug. Teen toast tastes like "k."',
         'Mayor Pemberton loves exactly one person. Himself. Dinner with his portrait.',
         'Elections are decided by soup. His rival: Rosa, the lunch lady.',
         "She knows every kid's name. He has cheat cards.",
         'His soup tasted like a parking ticket.',
         'Debate night. Rosa\'s: a hug. His: "per my last email." Chat, he was cooked.',
         'Backstage, Rosa brought him a bowl. She feeds everyone.',
         'It tasted like the best day of his life.',
         'She knew his name. His card for her was blank.',
         'On live TV, he dropped his cards and said: "Vote Rosa."',
         'He lost by every vote. Including his.',
         'Now he works her lunch line. His mac tastes like "decent uncle."',
         'He still cooks for himself. Tastes a little worse now. Growth.']
N = len(LINES)
SPLIT = {0: 9, 1: 6, 2: (4, 7), 3: 5, 4: 5, 5: 3, 6: (2, 5, 10), 7: 6, 9: 4, 10: (3, 7, 10), 11: 5, 12: 6, 13: (5, 10)}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.4) * FPS) / FPS
PAUSE = {10: 0.9}                     # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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



NIGHT = (0.42, 0.48, 0.82)


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def flick(t, k=0):
    return 0.85 + 0.15 * math.sin(t * 9 + k * 2.1)


class Glow(list):
    """a colour that ignores the night tint (lamps, lit windows, nightlights, phone screens)."""


LIGHT = {'kind': 'day'}
TINTS = {'day': (1, 1, 1), 'night': (0.32, 0.36, 0.68), 'dim': (0.42, 0.38, 0.74), 'dark': (0.28, 0.29, 0.58),
         'dusk': (0.9, 0.66, 0.66), 'dream': (0.98, 0.88, 1.05), 'cozy': (0.62, 0.48, 0.6),
         'warm': (0.86, 0.76, 0.8), 'gamer': (0.62, 0.58, 0.88), 'hall': (0.66, 0.64, 0.84)}
_orig_lin, _orig_sky = bscene._lin, bscene.sky


def _lin2(c):
    v = _orig_lin(c)
    if isinstance(c, Glow):
        return v
    m = TINTS[LIGHT['kind']]
    return [v[0] * m[0], v[1] * m[1], v[2] * m[2]]


_skies = {}


def _sky2(w, h, seed=1):
    kind = LIGHT['kind']
    if kind not in ('night', 'dim', 'dark', 'cozy'):
        return _orig_sky(w, h, seed)
    key = (w, h, kind)
    if key in _skies:
        return _skies[key]
    y = np.linspace(0, 1, h)[:, None]
    top, bot = np.array([70, 28, 14], float), np.array([130, 70, 52], float)
    img = np.ascontiguousarray((top * (1 - y) + bot * y)[:, None, :].repeat(w, 1).reshape(h, w, 3))
    rng = np.random.default_rng(5)
    for _ in range(int(w * h / 1400)):
        x, yy = int(rng.uniform(0, w)), int(rng.uniform(0, 0.55) * h)
        b = rng.uniform(90, 200)
        cv2.circle(img, (x, yy), 1, (b, b, b * 0.95), -1)
    moon = np.zeros((h, w), np.float32)
    cv2.circle(moon, (int(0.78 * w), int(0.1 * h)), int(0.06 * w), 1.0, -1)
    halo = cv2.GaussianBlur(moon, (0, 0), w * 0.05)
    img = img * (1 - moon[..., None]) + np.array([200, 235, 250]) * moon[..., None] + 80 * halo[..., None]
    img = np.clip(img, 0, 255)
    _skies[key] = img
    return img


bscene._lin, bscene.sky = _lin2, _sky2


def mark_glow(sc):
    for k, p in enumerate(sc.p):
        if p[1] == yarn3d.EMIT and not isinstance(p[2], Glow):
            sc.p[k] = (p[0], p[1], Glow(p[2])) + tuple(p[3:])


def glow(sc, p, r=0.4, col=(1.0, 0.85, 0.5), a=0.5):
    if not hasattr(sc, 'glows'):
        sc.glows = []
    sc.glows.append((tuple(p), r, col, a))


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def bub(sc, p, text, dy=0.45):
    label(sc, (p[0], p[1] + dy, p[2]), text, 0.17, kind='bubble')

# ---------------------------------------------------------------- cast for this episode
MAYOR = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#c8102e',
             hair='#9a9a9a')
ROSA = dict(skin='#c98a5c', shirt='#2ecc71', pants='#2b3f5c', hat='bun', hair='#3b2414')
GRAN2 = dict(skin='#f0c8a8', shirt='#d9c7f0', pants='#6a5a8a', hat='bun', hair='#e9e7e3', glasses=True)
TEEN1 = dict(skin='#f5cd8f', shirt='#1f8fff', pants='#1f2a44', hat='cap', hatcol='#ff8c1a', hair='#3b2414')
TEEN2 = dict(skin='#6e4429', shirt='#ffd23f', pants='#7a2a3a', hat='hair', hair='#111111')
DAD = dict(skin='#e9b98f', shirt='#2e7d32', stripes='#ffffff', pants='#5a6f8a', hat='hair', hair='#3b2414', glasses=True)
KID = dict(skin='#e9b98f', shirt='#ff8c1a', pants='#1f4fa8', hat='hair', hair='#c94d1a')
VENDOR = dict(skin='#d99a6c', shirt='#f4f2ec', pants='#2a2a30', hat='chef', hatcol='#ffffff', hair='#3b2414')
VOTER = dict(skin='#a8693f', shirt='#7d3cff', pants='#3a3a3a', hat='cap', hatcol='#ffd23f', hair='#111111')
JUDGE1 = dict(skin='#f5cd8f', shirt='#ff8fd1', pants='#3a3a3a', hat='long', hair='#e8c26a', glasses=True)
JUDGE2 = dict(skin='#6e4429', shirt='#3a6fb0', pants='#1f2a44', hat='hair', hair='#9a9a9a')
GOLDY = dict(skin=GOLD, shirt=GOLD, pants=GOLD, hat='tophat', hatcol=GOLD, hair=GOLD)
CAT_COL = dict(fur='#f4f1ec', stripes='#d8d0c4', belly='#ffffff')
DOG_COL = dict(fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33')
SOUP_R, SOUP_M = '#e0802a', '#8a8a6a'          # Rosa's soup (warm orange) / the mayor's soup (grey-green)


def Ry(y):
    return rotm(y, 0, 0)


def at(pos, yaw, s, d):
    return tuple(np.array(pos, float) + Ry(yaw) @ np.array(d, float) * s)


def apron(sc, pos, s, yaw, col='#ffffff', text=None, tcol=(0.2, 0.5, 0.25)):
    R = Ry(yaw)
    V(sc, at(pos, yaw, s, (0, 1.22, -0.245)), (0.74 * s, 1.0 * s, 0.014), col, R=R)
    if text:
        label(sc, at(pos, yaw, s, (0, 1.42, -0.27)), text, 0.12 * s, tcol)


def rosa(sc, pos, s=0.95, yaw=0.0, **kw):
    kk = dict(ROSA); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    if not kk.get('sit'):
        apron(sc, pos, s, yaw, '#ffffff', 'ROSA')
    return a


def mayor(sc, pos, s=0.95, yaw=0.0, lunch=False, **kw):
    kk = dict(MAYOR); kk.update(kw)
    if lunch:
        kk.update(jacket=None, shirt='#f4f1ea')
    a = noob(sc, pos, s, yaw, **kk)
    if lunch and not kk.get('sit'):
        apron(sc, pos, s, yaw, '#ffffff', 'GERALD', (0.6, 0.15, 0.15))
    elif not kk.get('sit'):                                                   # red sash: MAYOR
        V(sc, at(pos, yaw, s, (0.0, 1.42, -0.245)), (0.16 * s, 0.95 * s, 0.012), '#c8102e', R=rotm(yaw, 0, 0.6))
    return a


def bowl(sc, p, s=1.0, soup=SOUP_R, t=0.0, steam=True):
    x, y, z = p
    sc.cyl((x, y, z), 0.13 * s, 0.055 * s, '#ffffff', SMOOTH, round_=0.02 * s)
    sc.cyl((x, y + 0.05 * s, z), 0.11 * s, 0.008 * s, soup, SMOOTH, round_=0.004)
    if steam:
        for k in range(3):
            ph = (t * 0.7 + k / 3) % 1
            sc.ell((x - 0.05 + 0.05 * k + 0.03 * math.sin(t * 3 + k), y + 0.1 * s + 0.35 * ph * s, z),
                   (0.035 * (1 - ph * 0.5) * s,) * 3, '#ffffff', SMOOTH)


def bowl_in_hand(sc, a, s=1.0, soup=SOUP_R, t=0.0, side='hand1', dz=-0.12):
    h = a[side]
    bowl(sc, (h[0], h[1] + 0.06, h[2] + dz), s, soup, t)


def spoon(sc, h, up=0.0):
    sc.cap((h[0], h[1] + 0.02, h[2] - 0.06), (h[0] + 0.02, h[1] + 0.2 + up, h[2] - 0.1), 0.012, '#c8ccd4', mat=PLASTIC)
    sc.ell((h[0] + 0.022, h[1] + 0.23 + up, h[2] - 0.1), (0.03, 0.04, 0.015), '#c8ccd4', PLASTIC)


def cards(sc, h, s=1.0, text='HELLO, VOTER', yaw=0.0, tilt=0.35, blank=False, head=None):
    R = rotm(yaw, -tilt, 0)
    c = (h[0], h[1] + 0.1 * s, h[2] - 0.08)
    for k in range(3):
        off = R @ np.array([0.01 * k, 0.006 * k, 0.006 * k])
        V(sc, tuple(np.array(c) + off), (0.3 * s, 0.19 * s, 0.006), ['#f4f2ec', '#fff8d8', '#f4f2ec'][k], R=R)
    f = np.array(c) + R @ np.array([0, 0, -0.01])
    if head:
        label(sc, tuple(f + R @ np.array([0, 0.05 * s, 0])), head, 0.035 * s, (0.6, 0.1, 0.1))
    if not blank:
        label(sc, tuple(f + R @ np.array([0, -0.02 * s, 0])), text, 0.035 * s, (0.1, 0.1, 0.15))


def toast(sc, h, bite=False):
    V(sc, (h[0], h[1] + 0.1, h[2] - 0.1), (0.2, 0.2, 0.03), '#e8b860')
    V(sc, (h[0], h[1] + 0.1, h[2] - 0.085), (0.23, 0.23, 0.02), '#9a5a2a')


def taste(sc, p, text, dy=0.0):
    label(sc, (p[0], p[1] + dy, p[2]), text, 0.17, kind='bubble')


def pot(sc, p, s=1.0, soup=SOUP_R, t=0.0):
    x, y, z = p
    sc.cyl((x, y + 0.18 * s, z), 0.24 * s, 0.18 * s, '#b0b4bc', PLASTIC, round_=0.02 * s)
    sc.cyl((x, y + 0.355 * s, z), 0.22 * s, 0.01, soup, SMOOTH, round_=0.005)
    for sx in (-1, 1):
        sc.box((x + sx * 0.27 * s, y + 0.3 * s, z), (0.04 * s, 0.02 * s, 0.05 * s), '#2a2a30', PLASTIC, round_=0.01)
    for k in range(3):
        ph = (t * 0.6 + k / 3) % 1
        sc.ell((x - 0.08 + 0.08 * k + 0.04 * math.sin(t * 2 + k), y + 0.45 * s + 0.5 * ph * s, z),
               (0.06 * (1 - ph * 0.5) * s,) * 3, '#ffffff', SMOOTH)


def bust(sc, c, k=1.0, mood='smug'):
    """the mayor painted in his own portrait (head + shoulders)."""
    sc.push(c, None, k)
    rbxcast.rbox(sc, (0, -0.52, 0.02), (0.95, 0.55, 0.3), '#2a2a3a', 0.03)
    rbxcast.rbox(sc, (0, -0.5, -0.135), (0.3, 0.5, 0.01), '#f4f1ea', 0.005)
    rbxcast.rbox(sc, (0.18, -0.48, -0.145), (0.1, 0.5, 0.01), '#c8102e', 0.003, R=rotm(0, 0, 0.6))
    rbxcast.mesh(sc, 'head_cyl', (0, 0, 0), (0.5, 0.555, 0.5), '#f2c9a8')
    rbxcast.face(sc, 0, 0.25, mood, 0.0, (0, 0), 0.0)
    sc.push((0, 0.02, 0), None, 1.0)
    rbxcast.headwear(sc, 0.25, 'tophat', 'hair', '#9a9a9a', '#c8102e', False)
    sc.pop()
    sc.pop()


def portrait(sc, c, w=1.3, h=1.6, small=False):
    x, y, z = c
    V(sc, (x, y, z), (w + 0.2, h + 0.2, 0.08), '#d4af37', 'metal')
    V(sc, (x, y, z - 0.045), (w, h, 0.01), '#6a8ac0')
    bust(sc, (x, y + 0.12 * h, z - 0.25), h * 0.62)
    label(sc, (x, y - h / 2 - 0.02, z - 0.1), 'GERALD, BY GERALD', 0.07 * h, (0.25, 0.18, 0.05))


def drawing(sc, c, k=0, s=1.0):
    """a kid's crayon drawing taped up: paper, a stick figure with a tall hat, a sun."""
    V(sc, c, (0.36 * s, 0.28 * s, 0.01), '#ffffff', R=rotm(0, 0, 0.08 * (1 if k % 2 else -1)))
    V(sc, (c[0] + 0.1 * s, c[1] + 0.07 * s, c[2] - 0.008), (0.07 * s, 0.07 * s, 0.005), '#ffd23f')
    V(sc, (c[0] - 0.06 * s, c[1] - 0.03 * s, c[2] - 0.008), (0.03 * s, 0.14 * s, 0.005), ['#e8322b', '#2f7fd6', '#2e7d32'][k % 3])
    V(sc, (c[0] - 0.06 * s, c[1] + 0.06 * s, c[2] - 0.008), (0.07 * s, 0.07 * s, 0.005), '#1c1c22')


def chair(sc, x, z, yaw=0.0, col='#8a5a33'):
    sc.push((x, 0, z), Ry(yaw), 1.0)
    V(sc, (0, 0.4, 0), (0.55, 0.06, 0.55), col, 'plank')
    V(sc, (0, 0.85, 0.26), (0.55, 0.85, 0.06), col, 'plank')
    for sx in (-0.22, 0.22):
        for sz in (-0.22, 0.22):
            V(sc, (sx, 0.2, sz), (0.06, 0.4, 0.06), vc.shade(col, 0.8))
    sc.pop()


def soup_table(sc, x, z, w=1.6, cloth='#f4f2ec', stripe='#ff8fa8'):
    V(sc, (x, 0.42, z), (w, 0.84, 0.8), '#8a5a33', 'plank')
    V(sc, (x, 0.86, z), (w + 0.1, 0.06, 0.9), cloth, 'stripe', stripe)


def stall(sc, x, z, t, text='SOUP', col='#c0392b', soup=SOUP_R):
    """a street soup stall facing the camera: table, pot, awning with a sign."""
    soup_table(sc, x, z, 1.8)
    pot(sc, (x - 0.4, 0.89, z + 0.1), 0.8, soup, t)
    for k in range(3):
        bowl(sc, (x + 0.25 + 0.25 * k, 0.92, z - 0.15), 0.8, soup, t, steam=False)
    for sx in (-0.95, 0.95):
        V(sc, (x + sx, 1.3, z + 0.35), (0.07, 2.6, 0.07), '#f4f1ea')
    for k in range(6):
        V(sc, (x - 0.9 + 0.36 * k + 0.18, 2.62, z + 0.2), (0.36, 0.1, 0.9), [col, '#ffffff'][k % 2], R=rotm(0, 0.25, 0))
    signboard(sc, (x, 2.95, z + 0.4), 0.9, 0.2, col, text, (1, 1, 1), 0.22)


def statue(sc, x, z, t):
    V(sc, (x, 0.45, z), (1.0, 0.9, 1.0), '#d8d2c6', 'brick', '#c9bfa6')
    noob(sc, (x, 0.9, z), 1.0, 0.0, mood='smug', arm=0.1, arm2=2.2, look=(0, 0.2), **GOLDY)
    label(sc, (x, 0.5, z - 0.52), 'OUR BELOVED MAYOR', 0.1, (0.3, 0.25, 0.1))


def town_hall(sc, t, seed=20):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=False, kids=True)
    V(sc, (0, 1.9, 3.2), (6.0, 3.8, 0.5), '#e8e0cc', 'brick', '#d8cfb8')
    V(sc, (0, 3.95, 3.1), (6.4, 0.3, 0.7), '#c9bfa6', 'clean')
    for sx in (-2.4, -0.8, 0.8, 2.4):
        V(sc, (sx, 1.9, 2.75), (0.35, 3.6, 0.35), '#f4f1ea', 'clean')
    signboard(sc, (0, 3.45, 2.9), 1.4, 0.26, '#1f4fa8', 'TOWN HALL', (1, 1, 1), 0.3)
    for k in range(3):
        V(sc, (0, 0.08 + 0.16 * k, 2.3 - 0.3 * k), (4.0, 0.16, 0.5), '#d8d2c6', 'clean')


def kitchen(sc, t):
    room(sc, '#f6e7b0', '#cfb08a')
    V(sc, (0.0, 0.5, 2.6), (4.0, 1.0, 0.7), '#ffffff', 'tiles')
    V(sc, (0.0, 1.03, 2.6), (4.1, 0.06, 0.8), '#8a5a33', 'plank')
    V(sc, (-0.9, 1.07, 2.5), (0.9, 0.04, 0.6), '#2a2a30', 'metal')
    pot(sc, (-0.9, 1.09, 2.5), 0.8, SOUP_R, t)
    V(sc, (1.0, 1.15, 2.5), (0.4, 0.22, 0.3), '#c0392b')                                  # toaster
    V(sc, (1.0, 1.28, 2.5), (0.2, 0.04, 0.12), '#2a2a30')
    for k in range(4):
        V(sc, (-1.2 + 0.75 * k, 2.45, 2.85), (0.6, 0.6, 0.25), '#d9c7a0', 'plank')
    V(sc, (2.2, 1.75, 2.88), (1.0, 0.7, 0.04), '#f4f2ec')
    V(sc, (2.2, 1.75, 2.85), (0.85, 0.56, 0.02), '#9fd3f5', 'clean')
    signboard(sc, (-0.2, 3.35, 2.84), 0.8, 0.2, '#8a5a33', "GRANDMA'S KITCHEN", (1, 0.95, 0.8), 0.16)
    V(sc, (0.0, 0.62, 0.9), (2.2, 0.08, 1.1), '#c47a3a', 'plank')                         # table
    for sx in (-0.95, 0.95):
        for sz in (0.45, 1.35):
            V(sc, (sx, 0.3, sz), (0.08, 0.6, 0.08), '#8a5a33', 'plank')
    V(sc, (-2.6, 0.06, 0.2), (0.9, 0.12, 0.7), '#c94d4d', 'fur')                           # dog bed


def dining(sc, t, after=False):
    """the mayor's dining room: a very long table for one, candles, his own portrait (smaller later)."""
    room(sc, '#7a2a3a', '#5a3a22', w=3.6)
    for k in range(7):                                                                    # wallpaper stripes
        V(sc, (-3.0 + k, 2.2, 2.88), (0.12, 4.4, 0.01), '#8a3a4a')
    V(sc, (0.0, 0.78, 1.0), (1.3, 0.08, 4.4), '#f4f2ec', 'clean')                         # long table along z
    for sz in (-1.0, 3.0):
        for sx in (-0.55, 0.55):
            V(sc, (sx, 0.38, sz), (0.1, 0.76, 0.1), '#5a3418')
    for k, z in enumerate((1.0, 2.2)):
        sc.cyl((0.0, 0.86, z), 0.08, 0.04, '#d4af37', PLASTIC, round_=0.01)
        V(sc, (0.0, 1.0 + 0.0 * k, z), (0.04, 0.22, 0.04), '#fff6e0')
        sc.ell((0.0, 1.15 + 0.01 * math.sin(t * 9 + k), z), (0.025, 0.045, 0.025), '#ffcf5a', yarn3d.EMIT)
        glow(sc, (0.0, 1.15, z), 0.18, (1.0, 0.8, 0.45), 0.22)
    if not after:
        portrait(sc, (0.0, 2.4, 2.85), 1.4, 1.7)
    else:
        portrait(sc, (0.0, 2.6, 2.85), 0.6, 0.75)
        for k, (dx, dy) in enumerate(((-1.0, 2.7), (1.0, 2.6), (-1.1, 1.95), (1.05, 1.9), (-0.45, 1.75), (0.5, 1.75))):
            drawing(sc, (dx, dy, 2.83), k, 1.2)
        label(sc, (0, 3.35, 2.84), 'THANK U MR GERALD', 0.13, (1, 0.95, 0.7))
    for sx in (-2.6, 2.6):                                                               # curtains + window
        V(sc, (sx, 2.2, 2.82), (0.9, 2.4, 0.05), '#2a1a3a')
        V(sc, (sx, 2.2, 2.78), (0.7, 2.0, 0.02), '#ffb070', glow=True)


def campaign_street(sc, t, seed, avoid=(0.3, 2.2, 0)):
    street(sc, t, seed, cars=True)
    crowd(sc, t, seed + 1, n=16, xr=(-8, 8), pets=0.6, near=1.0, far=6)
    stall(sc, 0.6, -1.25, t, 'VOTE PEMBERTON', '#1f4fa8', SOUP_M)
    for k, x in enumerate((-2.6, 3.6)):                                                  # campaign posters on posts
        V(sc, (x, 1.0, -1.55), (0.06, 2.0, 0.06), '#5a3418')
        V(sc, (x, 2.1, -1.57), (0.9, 0.6, 0.03), '#1f4fa8')
        label(sc, (x, 2.2, -1.6), 'PEMBERTON', 0.13, (1, 1, 1))
        label(sc, (x, 2.0, -1.6), '30 MORE YEARS', 0.08, (1, 0.85, 0.3))


def booth(sc, x, z, col='#1f4fa8'):
    V(sc, (x, 1.1, z), (0.9, 2.2, 0.8), '#e8e0cc', 'clean')
    V(sc, (x, 1.0, z - 0.41), (0.75, 1.8, 0.02), col, 'ribs')
    label(sc, (x, 2.05, z - 0.43), 'VOTE', 0.12, (1, 1, 1))


def scoreboard(sc, c, rows, hw=1.8, hh=1.05, title='SOUP RESULTS'):
    x, y, z = c
    V(sc, (x, y, z), (2 * hw, 2 * hh, 0.12), '#1c1c22', 'metal')
    V(sc, (x, y, z - 0.065), (2 * hw - 0.16, 2 * hh - 0.16, 0.01), '#101a2a')
    label(sc, (x, y + hh - 0.32, z - 0.08), title, 0.26, (1.0, 0.86, 0.3))
    for k, (name, val, col) in enumerate(rows):
        yy = y + hh - 0.85 - k * 0.6
        label(sc, (x - hw * 0.45, yy, z - 0.08), name, 0.24, col)
        label(sc, (x + hw * 0.55, yy, z - 0.08), val, 0.26, col)
    for sx in (-hw + 0.2, hw - 0.2):
        V(sc, (x + sx, (y - hh) / 2, z + 0.05), (0.14, y - hh, 0.14), '#2a2a30', 'metal')


def plaza(sc, t, seed, board=False, n=16, avoid=None, cheer=False):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=False, kids=True)
    if board:
        scoreboard(sc, (0.0, 2.6, 3.4), [('ROSA', '4,811', (0.4, 1.0, 0.55)), ('PEMBERTON', '0', (1.0, 0.4, 0.4))])
    else:
        signboard(sc, (0.0, 3.3, 3.6), 2.2, 0.36, '#c0392b', 'ELECTION DAY: SOUP', (1, 1, 1), 0.36)
        for sx in (-2.15, 2.15):
            V(sc, (sx, 1.7, 3.62), (0.1, 3.4, 0.1), '#2a2a30', 'metal')
        for k, x in enumerate((-3.0, -1.8, 1.8, 3.0)):
            booth(sc, x, 3.0, ['#1f4fa8', '#c0392b'][k % 2])
    crowd(sc, t, seed + 1, n=n, xr=(-8, 8), pets=0.6, near=-2.4, far=6, avoid=avoid, cheer=cheer, jump=cheer)


def cafeteria(sc, t, food=True, sign='CAFETERIA'):
    room(sc, '#cfe6d0', '#e6e0d2')
    signboard(sc, (0, 3.45, 2.86), 1.4, 0.3, '#2e7d32', sign, (1, 1, 1), 0.36)
    sc.box((-2.2, 2.35, 2.86), (0.75, 0.55, 0.03), '#2a3a2a', SMOOTH, round_=0.02)
    label(sc, (-2.2, 2.55, 2.82), 'TODAY:', 0.13, (1, 1, 1))
    label(sc, (-2.2, 2.25, 2.82), 'MAC + SOUP', 0.17, (1, 0.85, 0.3))
    V(sc, (2.3, 1.0, 2.55), (1.0, 2.0, 0.6), '#c8ccd4', 'metal')
    for k in range(4):
        V(sc, (1.2, 1.15 + 0.04 * k, 2.6), (0.6, 0.03, 0.4), '#ff8c1a')
    V(sc, (0, 0.5, 1.3), (5.4, 1.0, 0.8), '#c8ccd4', 'metal')                             # serving counter
    V(sc, (0, 1.03, 1.3), (5.5, 0.06, 0.9), '#e8eaee', 'clean')
    if food:
        for k, x in enumerate((-1.8, -0.6, 0.6, 1.8)):
            V(sc, (x, 1.1, 1.3), (0.9, 0.08, 0.55), '#a8acb4', 'metal')
            if k == 1:
                for j in range(8):
                    sc.ell((x - 0.3 + 0.08 * j, 1.17, 1.2 + 0.1 * (j % 3)), (0.06, 0.04, 0.05), '#f2c230', SMOOTH)
            elif k == 2:
                sc.ell((x, 1.16, 1.3), (0.3, 0.07, 0.18), SOUP_R, SMOOTH)
            else:
                for j in range(9):
                    sc.ell((x - 0.3 + 0.075 * j, 1.17, 1.2 + 0.1 * (j % 3)), (0.05, 0.04, 0.05), '#5fbf3a', SMOOTH)
    for k, x in enumerate((-2.9, 2.9)):
        drawing(sc, (x, 2.0, 2.88), k, 1.4)


def tray(sc, a, s=1.0, mac=True, t=0.0):
    h1, h2 = a['hand1'], a['hand-1']
    c = ((h1[0] + h2[0]) / 2, (h1[1] + h2[1]) / 2 + 0.05, (h1[2] + h2[2]) / 2 - 0.15)
    V(sc, c, (0.6 * s, 0.03, 0.4 * s), '#ff8c1a')
    if mac:
        sc.ell((c[0] - 0.1, c[1] + 0.05, c[2]), (0.12, 0.05, 0.1), '#f2c230', SMOOTH)
    bowl(sc, (c[0] + 0.15, c[1] + 0.02, c[2]), 0.7, SOUP_R, t, steam=False)


def stage_hall(sc, t, seed=40, judges=True, crowd_mood=None, shocked=0.0, aud=True):
    """the soup debate: a stage with two podiums (ROSA left, PEMBERTON right), banner, a TV camera, audience."""
    room(sc, '#3a2f4a', '#6a4a32', w=4.2, d=3.4)
    sc.box((0, 0.3, 2.2), (3.6, 0.3, 1.3), '#8b5a2b', SMOOTH, round_=0.02)              # stage deck (top y 0.6)
    sc.box((0, 2.4, 3.3), (4.0, 2.4, 0.08), '#a3161a', SMOOTH, round_=0.02)              # back curtain
    for k in range(9):
        V(sc, (-3.6 + 0.9 * k, 2.4, 3.2), (0.06, 4.8, 0.05), '#8a1014')
    signboard(sc, (0, 3.9, 3.15), 2.0, 0.34, '#ffd23f', 'SOUP DEBATE', (0.6, 0.08, 0.1), 0.42)
    for k, (x, name, col) in enumerate(((-1.4, 'ROSA', '#2e7d32'), (1.4, 'PEMBERTON', '#1f4fa8'))):
        V(sc, (x, 1.1, 1.7), (0.9, 1.0, 0.5), '#7a4a2a', 'plank')
        V(sc, (x, 1.63, 1.66), (1.0, 0.06, 0.6), '#5a3418', 'plank')
        V(sc, (x, 1.15, 1.44), (0.8, 0.3, 0.02), col)
        label(sc, (x, 1.15, 1.42), name, 0.12 if k else 0.17, (1, 1, 1))
        V(sc, (x + 0.15, 1.85, 1.55), (0.03, 0.45, 0.03), '#2a2a30', 'metal', R=rotm(0, -0.4, 0))
        sc.ell((x + 0.15, 2.08, 1.44), (0.06, 0.06, 0.06), '#3a3a40', SMOOTH)
        pot(sc, (x - 0.3, 1.66, 1.78), 0.55, SOUP_R if k == 0 else SOUP_M, t)
    for sx in (-3.3, 3.3):                                                                # stage lights
        V(sc, (sx, 4.2, 1.0), (0.4, 0.3, 0.4), '#2a2a30', 'metal')
        sc.ell((sx, 4.05, 0.85), (0.14, 0.05, 0.14), '#fff2b8', yarn3d.EMIT)
    spotlight(sc, -1.4, 0.61, 1.2, 0.6); spotlight(sc, 1.4, 0.61, 1.2, 0.6)
    if judges:                                                                            # judges' table, stage left
        V(sc, (-3.0, 0.42, -0.2), (1.2, 0.84, 1.8), '#1c3a6e', 'plain')
        label(sc, (-2.38, 0.55, -0.2), 'JUDGES', 0.11, (1, 1, 1))
    rng = np.random.default_rng(seed)
    for r, z in enumerate((-1.0, -2.0) if aud else ()):                                                  # audience rows (backs to camera)
        for k in range(6):
            x = -2.4 + 1.0 * k + (0.5 if r else 0)
            p = rperson(rng)
            kw = dict(mood=crowd_mood or 'smile', arm=0.1, look=(0, 0.2))
            if shocked > 0 and (k + r) % 2 == 0:
                kw.update(arm=2.0 + 0.3 * math.sin(t * 8 + k), mood='shock')
            noob(sc, (x, 0.0, z), 0.8, math.pi + 0.15 * math.sin(k * 1.7), sit=True, **kw, **p)
            chair(sc, x, z + 0.1, math.pi, '#5a3a5a')


def tv_camera(sc, x, z, yaw=0.0, on=True):
    sc.push((x, 0, z), Ry(yaw), 1.0)
    for a in (0, 2.1, 4.2):
        V(sc, (0.3 * math.sin(a), 0.5, 0.3 * math.cos(a)), (0.05, 1.1, 0.05), '#2a2a30', 'metal',
          R=rotm(0, 0.3 * math.cos(a), -0.3 * math.sin(a)))
    V(sc, (0, 1.2, 0), (0.45, 0.4, 0.8), '#3a3a42', 'metal')
    sc.cyl((0, 1.2, -0.48), 0.13, 0.15, '#1c1c22', PLASTIC, R=rotm(0, math.pi / 2, 0))
    V(sc, (0, 1.48, 0.1), (0.3, 0.12, 0.2), '#e8322b' if on else '#5a2020', glow=on)
    label(sc, (0, 1.48, -0.01), 'ON AIR', 0.07, (1, 1, 1))
    sc.pop()


def backstage(sc, t):
    sc.box((0, -0.05, 0), (6, 0.05, 6), '#4a3a30', SMOOTH, round_=0.0)
    sc.box((0, 3.0, 2.6), (6, 3.0, 0.1), '#6e4a3c', SMOOTH, round_=0.0)
    for r in range(12):
        for k in range(-9, 10):
            V(sc, (k * 0.5 + (0.25 if r % 2 else 0), 0.2 + r * 0.42, 2.49), (0.46, 0.38, 0.01), '#7c5444')
    sc.box((-3.2, 3.0, 0.4), (0.4, 3.0, 2.2), '#a3161a', SMOOTH, round_=0.0)
    for k in range(5):
        V(sc, (-2.82, 3.0, -1.6 + k * 0.9), (0.04, 6.0, 0.08), '#8a1014')
    for k, (x, z, w_) in enumerate(((1.9, 1.7, 0.45), (2.7, 1.9, 0.4), (2.3, 2.05, 0.3))):
        V(sc, (x, w_, z), (w_ * 2, w_ * 2, w_ * 2), '#a0784a', 'plank')
    V(sc, (-0.2, 0.25, 1.2), (0.7, 0.5, 0.6), '#a0784a', 'plank')                       # the crate he sits on
    V(sc, (-1.6, 1.2, 2.2), (0.06, 2.4, 0.06), '#2a2a30', 'metal')
    V(sc, (-0.9, 2.3, 2.2), (1.5, 0.05, 0.05), '#2a2a30', 'metal')
    for k, c_ in enumerate(('#7d3cff', '#2ecc71', '#ff8fd1')):
        V(sc, (-1.3 + k * 0.42, 1.75, 2.2), (0.34, 1.0, 0.2), c_)
    signboard(sc, (0.9, 3.4, 2.47), 1.0, 0.25, '#1c1c1e', 'BACKSTAGE', (1, 0.9, 0.4), 0.2)
    for k in range(5):
        V(sc, (0.3 + 0.3 * k, 2.95, 2.46), (0.16, 0.16, 0.01), '#fff6c8', glow=True)
        glow(sc, (0.3 + 0.3 * k, 2.95, 2.4), 0.18, (1.0, 0.85, 0.5), 0.3)


def walkers(sc, t, seed, n=14, near=1.0, far=6.0, avoid=None):
    crowd(sc, t, seed, n=n, xr=(-8, 8), pets=0.6, near=near, far=far, avoid=avoid)


def falling_cards(sc, x0, y0, z0, t, n=7):
    for k in range(n):
        tt = max(0.0, t - 0.05 * k)
        y = y0 - 0.55 * tt * tt - 0.1 * tt + 0.1
        if y < 0.65:
            y = 0.63
        xx = x0 + 0.35 * math.sin(k * 2.3) + 0.25 * math.sin(tt * 4 + k) * (y > 0.65)
        zz = z0 - 0.3 * math.cos(k * 1.7)
        R = rotm(k + tt * 3 * (y > 0.65), 0.6 + 0.8 * math.sin(tt * 5 + k) * (y > 0.65) + (1.5 if y <= 0.65 else 0), 0.3)
        V(sc, (xx, y, zz), (0.3, 0.19, 0.006), '#f4f2ec', R=R)


TINT = {}

DIST = {(0, 0): 1.0, (2, 0): 1.0, (0, 1): 1.5, (2, 2): 1.6, (5, 1): 1.3, (6, 0): 1.0, (6, 3): 1.5, (8, 0): 1.35,
        (9, 1): 1.25, (10, 0): 1.15, (10, 2): 1.5, (11, 0): 1.0, (12, 1): 1.5, (13, 0): 1.6, (13, 1): 2.0, (13, 2): 1.6, (10, 3): 1.3}


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.6)

    def b(t):
        LIGHT['kind'] = KIND.get((i, part), 'day')
        sc, c, g, fov = inner(t)
        mark_glow(sc)
        c, g = np.array(c, float), np.array(g, float)
        return sc, tuple(g + (c - g) * F), tuple(g), fov
    return b


def wt_local(i, w, off):
    return WT[i][w][1] - off


def picnic(sc, x, z):
    V(sc, (x, 0.6, z), (1.5, 0.06, 0.7), '#c47a3a', 'plank')
    for sx in (-0.6, 0.6):
        V(sc, (x + sx, 0.3, z), (0.08, 0.6, 0.5), '#8a5a33', 'plank')


def _build(i, part, dur, off):
    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        rbxcast.KNOCK = 0.0
        sc = Scene(); sc.labels = []; u = t / max(dur, 0.1)
        # ------------------------------------------------ 0: the rule - a soup stall, then a picnic (love vs. a meeting)
        if i == 0 and part == 0:
            street(sc, t, 0); walkers(sc, t, 1, n=22, near=-2.4, avoid=(0.0, 2.4, -1.0))
            stall(sc, 0.5, -1.75, t, 'SOUP')
            a = noob(sc, (0.5, 0.12, -1.3), 0.95, 0.0, mood='smile', arm=0.1, arm2=0.5, hold=0.7, look=(-0.5, 0), **VENDOR)
            bowl_in_hand(sc, a, 1.0, SOUP_R, t)
            noob(sc, (-0.9, 0.12, -2.15), 0.95, 0.9, mood='smile', arm=0.1, arm2=0.4, hold=0.6, look=(0.5, 0.1), **TEEN2)
            vc.dog(sc, (-1.6, 0.12, -2.3), 0.7, 0.6, **DOG_COL, t=t)
            if t > dur - 0.9:
                taste(sc, (-0.9, 2.75, -2.15), 'tastes like: a hug')
            return (sc,) + zoom_in(t, dur, (-0.1, 2.0, -6.3), (-0.1, 1.5, -1.8))
        if i == 0 and part == 1:
            street(sc, t, 2, cars=True); walkers(sc, t, 3, n=12, near=1.0)
            for x in (-1.1, 1.1):
                bench(sc, x, -1.75); picnic(sc, x, -2.45)
            # left pair: she cooked for him (love). right pair: his coworker cooked for him (a meeting)
            noob(sc, (-1.45, 0.12, -1.65), 0.85, 0.3, sit=True, mood='smile', arm=0.1, arm2=0.2, look=(0.5, 0), **JUDGE1)
            a = noob(sc, (-0.75, 0.12, -1.65), 0.85, -0.2, sit=True, mood='smile', arm=0.1, arm2=0.9, hold=0.6,
                     look=(-0.3, 0.2), lid=0.3, **DAD)
            spoon(sc, a['hand1'], 0.05 * math.sin(t * 6))
            bowl(sc, (-0.75, 0.66, -2.45), 0.9, SOUP_R, t)
            taste(sc, (-1.1, 2.55, -1.7), 'love', 0)
            noob(sc, (0.75, 0.12, -1.65), 0.85, 0.3, sit=True, mood='smug', arm=0.1, arm2=0.2, look=(0.5, 0), **TEEN1)
            a = noob(sc, (1.45, 0.12, -1.65), 0.85, -0.2, sit=True, mood='sad', arm=0.1, arm2=0.9, hold=0.6,
                     look=(-0.2, -0.2), **VOTER)
            spoon(sc, a['hand1'])
            bowl(sc, (1.45, 0.66, -2.45), 0.9, SOUP_M, t)
            if t > 0.5:
                taste(sc, (1.2, 2.55, -1.7), 'a meeting', 0)
            vc.cat(sc, (0.0, 0.12, -2.0), 0.6, 0.0, **CAT_COL, t=t)
            return (sc,) + cam((0.0, 1.9, -5.2), (0.0, 1.3, -1.9), t, dur, 0.15, 0.006, 50)
        # ------------------------------------------------ 1: grandma's soup (a hug) / teen toast ("k.")
        if i == 1 and part == 0:
            kitchen(sc, t)
            a = noob(sc, (-0.7, 0.0, 1.9), 0.92, 0.5, mood='smile', arm=0.1, arm2=0.6, hold=0.8, look=(0.5, -0.1), **GRAN2)
            bowl_in_hand(sc, a, 1.0, SOUP_R, t)
            k = noob(sc, (0.6, 0.0, 0.25), 0.75, -0.4, sit=True, mood='smile', arm=0.1, arm2=0.9, hold=0.5,
                     look=(-0.4, 0.2), lid=0.5 * ease((t - 0.6) / 0.4), **KID)
            spoon(sc, k['hand1'])
            bowl(sc, (0.6, 0.72, 0.6), 0.9, SOUP_R, t)
            sparkle(sc, (0.6, 1.9, 0.25), t, 6, 0.4, 1.0)
            vc.dog(sc, (-2.4, 0.1, 0.2), 0.7, 0.5, **DOG_COL, t=t, lid=0.6)
            return (sc,) + cam((0.1, 1.9, -2.6), (0.0, 1.3, 1.0), t, dur, 0.18, 0.005, 50)
        if i == 1 and part == 1:
            kitchen(sc, t)
            a = noob(sc, (-0.5, 0.0, 1.75), 0.92, 0.35, mood='flat', arm=0.1, arm2=0.6, hold=0.8, look=(0.4, -0.3), lid=0.5,
                     **TEEN1)
            toast(sc, a['hand1'])
            d = noob(sc, (0.75, 0.0, 1.35), 0.95, -0.4, mood='flat', arm=0.1, arm2=0.8, hold=0.7, look=(-0.4, 0.0), lid=0.2,
                     **DAD)
            toast(sc, d['hand1'])
            if t > 0.5:
                taste(sc, (0.75, 2.75, 1.35), 'tastes like: k.')
            return (sc,) + cam((0.2, 1.9, -2.2), (0.15, 1.6, 1.4), t, dur, 0.2, 0.004, 48)
        # ------------------------------------------------ 2: the mayor loves one person: himself
        if i == 2 and part == 0:
            town_hall(sc, t, 20); walkers(sc, t, 21, n=14, near=-0.5, avoid=(0.0, 3.0, 2.0))
            statue(sc, 1.6, 1.3, t)
            mayor(sc, (-0.4, 0.12, 0.9), 0.95, 0.0, mood='smug', look=(0, 0.2), pose='wave')
            return (sc,) + zoom_in(t, dur, (0.4, 1.9, -4.2), (0.5, 1.8, 1.0), start_c=(-4, 30, -20))
        if i == 2 and part == 1:
            town_hall(sc, t, 20); walkers(sc, t, 22, n=10, near=1.5, avoid=(0.0, 3.0, 2.0))
            statue(sc, 1.6, 1.3, t)
            hz = wt_local(2, 5, shot_off(2, 1)) - 0.1
            mayor(sc, (-0.4, 0.12, 0.9), 0.95, 0.7, mood='smug', look=(0.7, 0.3), pose='point' if t < hz else 'hug')
            if t > hz:
                sparkle(sc, (-0.4, 2.6, 0.9), t, 8, 0.6, 1.2)
            return (sc,) + cam((-0.5, 1.9, -2.4), (0.4, 2.2, 1.0), t, dur, 0.2, 0.004, 48)
        if i == 2 and part == 2:
            dining(sc, t)
            a = mayor(sc, (0.0, 0.0, -0.75), 0.92, 0.0, sit=True, mood='smug', arm=0.1, arm2=0.9, hold=0.6, look=(0, 0.3),
                      lid=0.3 + 0.2 * math.sin(t * 2))
            chair(sc, 0.0, -0.6, 0.0, '#5a3418')
            spoon(sc, a['hand1'], 0.04 * math.sin(t * 5))
            bowl(sc, (0.0, 0.87, -0.35), 0.9, '#ffd23f', t)
            vc.cat(sc, (1.3, 0.0, 1.0), 0.6, -0.6, **CAT_COL, t=t, lid=0.7)
            if t > 0.6:
                taste(sc, (0.0, 2.7, -0.7), 'tastes like: me')
            return (sc,) + cam((0.0, 2.1, -3.4), (0.0, 1.45, 1.0), t, dur, 0.12, 0.004, 50)
        # ------------------------------------------------ 3: elections are decided by soup / Rosa, the lunch lady
        if i == 3 and part == 0:
            plaza(sc, t, 30, avoid=(0.0, 2.2, 0.0), n=20)
            rng = np.random.default_rng(31)
            for k, x in enumerate((-1.3, 0.0, 1.3)):
                a = noob(sc, (x, 0.12, -1.6 - 0.3 * (k % 2)), 0.9, 0.3 * (1 - k), mood=['smile', 'smug', 'flat'][k], arm=0.1,
                         arm2=1.0, hold=0.6, look=(0, 0.1), **rperson(rng))
                spoon(sc, a['hand1'], 0.05 * math.sin(t * 4 + k))
            label(sc, (1.3, 2.85, -1.6), 'ballot = spoon', 0.17, kind='bubble')
            return (sc,) + swoop((-1.6, 2.6, -6.6), (0.6, 2.0, -6.0), (0.0, 1.9, 0.5), (0.0, 1.7, 0.0), t, dur, 50, 0.006)
        if i == 3 and part == 1:
            cafeteria(sc, t)
            a = rosa(sc, (0.0, 0.0, 1.95), 0.95, 0.0, mood='smile', arm=0.1, arm2=0.7 + 0.25 * math.sin(t * 5), hold=0.5,
                     look=(-0.3, 0.1))
            ladle(sc, a['hand1'])
            rng = np.random.default_rng(33)
            for k, x in enumerate((-1.9, -0.9, 1.0)):
                kd = noob(sc, (x, 0.0, 0.3 - 0.15 * k), 0.72, math.pi - 0.3 * (k - 1), mood='smile', arm=0.1, arm2=0.2,
                          hold=0.9, look=(0, 0.3), **rperson(rng))
            return (sc,) + cam((0.4, 1.9, -2.6), (0.0, 1.7, 1.6), t, dur, 0.18, 0.004, 50)
        # ------------------------------------------------ 4: she knows every name / he has cheat cards
        if i == 4 and part == 0:
            cafeteria(sc, t)
            a = rosa(sc, (-0.4, 0.0, 1.95), 0.95, 0.35, mood='smile', arm=0.1, look=(0.5, -0.2), pose='wave', talk=speak(t))
            kd = noob(sc, (0.75, 0.0, 0.4), 0.72, -0.5, mood='smile', arm=0.1, arm2=0.2, hold=0.9, look=(-0.5, 0.4), **KID)
            tray(sc, kd, 0.8, True, t)
            label(sc, (-0.4, 2.9, 1.95), 'hi Milo!', 0.17, kind='bubble')
            if t > 0.6:
                label(sc, (0.75, 2.2, 0.4), 'hi Ms Rosa', 0.17, kind='bubble')
            return (sc,) + cam((0.3, 1.7, -2.0), (0.1, 1.5, 1.3), t, dur, 0.18, 0.004, 50)
        if i == 4 and part == 1:
            campaign_street(sc, t, 40)
            a = mayor(sc, (-0.2, 0.12, -2.0), 0.95, 0.2, mood='shock', arm=0.1, arm2=1.0, hold=0.85, look=(0.3, -0.5))
            cards(sc, a['hand1'], 1.4, 'HELLO, VOTER.', 0.2, 0.6)
            return (sc,) + cam((0.2, 2.3, -4.6), (0.0, 1.9, -2.0), t, dur, 0.25, 0.004, 46)
        # ------------------------------------------------ 5: his soup tasted like a parking ticket
        if i == 5 and part == 0:
            campaign_street(sc, t, 42)
            a = mayor(sc, (0.6, 0.12, -1.3), 0.95, 0.0, mood='smug', arm=0.1, arm2=0.6, hold=0.75, look=(-0.5, 0))
            bowl_in_hand(sc, a, 1.0, SOUP_M, t)
            noob(sc, (-0.85, 0.12, -2.15), 0.95, 0.9, mood='smile', arm=0.1, arm2=0.4, hold=0.6, look=(0.5, 0.1), **VOTER)
            return (sc,) + cam((-0.3, 2.0, -6.0), (-0.1, 1.5, -1.7), t, dur, 0.15, 0.006, 50)
        if i == 5 and part == 1:
            campaign_street(sc, t, 42)
            a = noob(sc, (-0.1, 0.12, -2.1), 0.95, 0.15, mood='sad', arm=0.1, arm2=0.9, hold=0.6, look=(0, 0.2), **VOTER)
            spoon(sc, a['hand1'])
            hd = a['head']
            fly = ease(t / 0.35)                                     # a parking ticket flutters onto his forehead
            V(sc, (hd[0] + 0.6 * (1 - fly), hd[1] + 0.12 + 0.8 * (1 - fly), hd[2] - 0.27), (0.22, 0.3, 0.005), '#ffd23f',
              R=rotm(0.15, 0, 0.3 * (1 - fly) + 0.1))
            label(sc, (hd[0] + 0.6 * (1 - fly), hd[1] + 0.2 + 0.8 * (1 - fly), hd[2] - 0.285), 'TICKET', 0.05, (0.2, 0.1, 0.05))
            label(sc, (hd[0] + 0.6 * (1 - fly), hd[1] + 0.1 + 0.8 * (1 - fly), hd[2] - 0.285), '$40', 0.07, (0.6, 0.1, 0.1))
            noob(sc, (1.3, 0.12, -1.4), 0.95, -0.4, mood='smug', arm=0.1, arm2=0.2, look=(-0.4, 0), **MAYOR)
            if t > 0.4:
                taste(sc, (-0.1, 2.85, -2.1), 'tastes like: a parking ticket')
            return (sc,) + cam((0.3, 2.0, -4.6), (0.2, 1.75, -1.9), t, dur, 0.2, 0.004, 48)
        # ------------------------------------------------ 6: debate night
        if i == 6 and part == 0:
            stage_hall(sc, t)
            rosa(sc, (-1.4, 0.6, 2.25), 0.9, 0.0, mood='smile', arm=0.1, arm2=0.3, look=(0.2, 0.1))
            mayor(sc, (1.4, 0.6, 2.25), 0.9, 0.0, mood='smug', arm=0.1, look=(-0.2, 0.1), pose='wave')
            tv_camera(sc, 2.9, -0.8, -0.5)
            return (sc,) + swoop((-1.0, 3.6, -5.6), (0.4, 2.8, -4.8), (0.0, 2.0, 1.6), (0.0, 1.9, 1.6), t, dur, 50, 0.006)
        if i in (6,) and part in (1, 2):
            stage_hall(sc, t, judges=False, aud=False)
            good = part == 1
            rng = np.random.default_rng(61)
            for k, (x, pp) in enumerate(((-0.9, JUDGE1), (0.0, JUDGE2), (0.9, rperson(rng)))):
                tt = t - 0.25 - 0.12 * k
                mood = ('smile' if good else 'flat') if tt > 0 else 'flat'
                a = noob(sc, (x, 0.0, -0.4), 0.85, 0.0, sit=True, mood=mood, arm=0.1, arm2=0.9, hold=0.55,
                         lid=(0.6 if good else 0.4) if tt > 0 else 0.0, look=(0, 0.1), **pp)
                spoon(sc, a['hand1'], 0.04 * math.sin(t * 5 + k))
            V(sc, (0, 0.42, -0.85), (3.0, 0.84, 0.6), '#1c3a6e', 'plain')
            label(sc, (0, 0.6, -1.16), 'JUDGES', 0.14, (1, 1, 1))
            for k, x in enumerate((-0.9, 0.0, 0.9)):
                bowl(sc, (x, 0.88, -0.95), 0.85, SOUP_R if good else SOUP_M, t)
            if good:
                sparkle(sc, (0.0, 2.3, -0.4), t, 8, 0.9, 1.1)
            if t > 0.35:
                taste(sc, (0.0, 2.55, -0.4), 'a hug' if good else '"per my last email"')
            return (sc,) + cam((0.0, 1.55, -3.9), (0.0, 1.25, -0.4), t, dur, 0.15, 0.004, 50)
        if i == 6 and part == 3:
            stage_hall(sc, t)
            mayor(sc, (1.4, 0.6, 2.25), 0.9, -0.15, mood='shock', arm=0.1, arm2=0.3, look=(-0.2, 0.3))
            for k in range(4):                                                        # steam: cooked
                ph = (t * 0.8 + k / 4) % 1
                sc.ell((1.4 - 0.15 + 0.1 * k, 3.1 + 0.6 * ph, 2.25), (0.06 * (1 - ph * 0.4),) * 3, '#ffffff', SMOOTH)
            return (sc,) + cam((1.0, 2.6, -0.2), (1.4, 2.5, 2.25), t, dur, 0.3, 0.004, 46)
        # ------------------------------------------------ 7: backstage, Rosa brings him a bowl
        if i == 7 and part == 0:
            backstage(sc, t)
            a = mayor(sc, (-0.2, 0.0, 1.0), 0.92, 0.2, sit=True, mood='sad', arm=0.1, arm2=0.7, hold=0.7, look=(0, -0.5))
            cards(sc, a['hand1'], 1.2, 'HELLO, VOTER.', 0.2, 0.9)
            rx = 2.6 - 1.2 * ease(t / max(0.1, dur))
            rosa(sc, (rx, 0.0, 0.3), 0.95, -1.2, mood='smile', arm=0.1, arm2=0.6, hold=0.7, look=(-0.4, 0), walk=t * 7,
                 swing=0.6)
            return (sc,) + cam((0.4, 1.8, -3.4), (0.4, 1.4, 0.8), t, dur, 0.12, 0.004, 50)
        if i == 7 and part == 1:
            backstage(sc, t)
            a = mayor(sc, (-0.2, 0.0, 1.0), 0.92, 0.5, sit=True, mood='sad', arm=0.1, arm2=0.3, look=(0.6, 0.3))
            r = rosa(sc, (1.05, 0.0, 0.55), 0.95, -0.9, mood='smile', arm=0.1, arm2=0.7, hold=0.8, look=(-0.6, -0.1),
                     talk=speak(t))
            bowl_in_hand(sc, r, 1.0, SOUP_R, t)
            return (sc,) + cam((0.3, 1.7, -2.4), (0.4, 1.5, 0.8), t, dur, 0.15, 0.004, 50)
        # ------------------------------------------------ 8: the best day of his life
        if i == 8:
            backstage(sc, t)
            k = ease((t - 0.5) / 0.6)
            a = mayor(sc, (-0.2, 0.0, 1.0), 0.92, 0.0, sit=True, mood='shock' if k < 0.5 else 'smile', arm=0.1, arm2=0.9,
                      hold=0.6, look=(0, 0.3), lid=0.6 * k)
            spoon(sc, a['hand1'], 0.03 * math.sin(t * 4))
            bowl(sc, (a['hand-1'][0] + 0.05, a['hand-1'][1] + 0.1, a['hand-1'][2] - 0.2), 0.9, SOUP_R, t)
            if k > 0:
                sparkle(sc, (-0.2, 2.2, 1.0), t, 10, 0.75 * k + 0.1, 1.3)
                glow(sc, (-0.2, 2.0, 0.9), 1.2, (1.0, 0.85, 0.45), 0.28 * k)
            return (sc,) + cam((-0.2, 1.75, -1.7), (-0.2, 1.75, 1.0), t, dur, 0.3, 0.003, 46)
        # ------------------------------------------------ 9: she knew his name / his card for her was blank
        if i == 9 and part == 0:
            backstage(sc, t)
            r = rosa(sc, (0.6, 0.0, 0.7), 0.95, -0.6, mood='smile', arm=0.1, arm2=0.2, look=(-0.6, -0.1), talk=speak(t))
            mayor(sc, (-0.8, 0.0, 1.0), 0.92, 0.6, sit=True, mood='shock', arm=0.1, arm2=0.5, look=(0.6, 0.3))
            label(sc, (0.6, 2.8, 0.7), 'eat up, Gerald.', 0.17, kind='bubble')
            return (sc,) + cam((0.1, 1.8, -2.2), (0.0, 1.6, 0.9), t, dur, 0.15, 0.004, 50)
        if i == 9 and part == 1:
            backstage(sc, t)
            a = mayor(sc, (0.0, 0.0, 1.0), 0.92, 0.0, sit=True, mood='sad', arm=0.1, arm2=0.75, hold=0.8, look=(0, -0.6))
            cards(sc, a['hand1'], 1.6, '', 0.0, 0.55, blank=True, head='LUNCH LADY:')
            h = a['hand1']
            return (sc,) + cam((h[0] + 0.05, h[1] + 0.55, h[2] - 1.0), (h[0], h[1] + 0.1, h[2]), t, dur, 0.2, 0.002, 46)
        # ------------------------------------------------ 10: on live TV he dropped his cards: "Vote Rosa."
        if i == 10 and part == 0:
            stage_hall(sc, t)
            rosa(sc, (-1.4, 0.6, 2.25), 0.9, 0.2, mood='smile', arm=0.1, look=(0.3, 0.1))
            a = mayor(sc, (1.4, 0.6, 2.25), 0.9, 0.0, mood='flat', arm=0.1, arm2=0.75, hold=0.8, look=(0, -0.3))
            cards(sc, a['hand1'], 1.2, 'HELLO, VOTER.', 0.0, 0.6)
            tv_camera(sc, 2.7, -0.4, -0.4)
            return (sc,) + cam((0.2, 3.4, -3.0), (1.1, 2.0, 1.5), t, dur, 0.15, 0.004, 50)
        if i == 10 and part == 1:
            stage_hall(sc, t, judges=False)
            mayor(sc, (1.4, 0.6, 2.25), 0.9, 0.0, mood='flat', arm=0.1, arm2=0.2, look=(0, -0.4))
            falling_cards(sc, 1.5, 2.1, 1.2, t)
            return (sc,) + cam((1.3, 2.2, -0.6), (1.4, 1.8, 2.25), t, dur, 0.2, 0.004, 50)
        if i == 10 and part == 2:
            stage_hall(sc, t, judges=False, aud=False)
            mayor(sc, (1.4, 0.6, 2.25), 0.9, -0.55, mood='smile', arm=0.1, look=(-0.6, 0.1), pose='point', talk=speak(t))
            for k2 in range(5):
                V(sc, (1.2 + 0.3 * math.sin(k2 * 2.1), 0.62, 1.25 - 0.1 * k2), (0.3, 0.01, 0.19), '#f4f2ec', R=rotm(k2, 0, 0))
            return (sc,) + cam((0.7, 2.4, -1.0), (1.2, 2.1, 2.25), t, dur, 0.2, 0.003, 50)
        if i == 10 and part == 3:
            stage_hall(sc, t, judges=False, shocked=1.0)
            k = ease((t - 0.35) / 0.5)
            rosa(sc, (-1.4, 0.6, 2.25), 0.9, 0.35, mood='shock' if k < 0.6 else 'smile', arm=0.1, look=(0.5, 0.1),
                 pose='facepalm' if 0.15 < k < 0.75 else None, talk=0.0)
            return (sc,) + cam((-1.6, 2.9, -1.6), (-1.4, 2.4, 2.25), t, dur, 0.2, 0.003, 50)
        # ------------------------------------------------ 11: he lost by every vote. including his.
        if i == 11 and part == 0:
            plaza(sc, t, 70, board=True, avoid=(0.0, 2.4, 0.0), n=22, cheer=True)
            rosa(sc, (0.0, 0.12, -1.8), 0.95, 0.0, mood='shock', arm=0.1, look=(0, 0.3), pose='cheer')
            confetti(sc, t, 40, (-2.5, 2.5), (-2.5, 0.5), 4.5)
            return (sc,) + cam((0.0, 2.6, -6.6), (0.0, 2.3, 0.5), t, dur, 0.12, 0.006, 50)
        if i == 11 and part == 1:
            plaza(sc, t, 70, board=True, avoid=(0.0, 2.4, 0.0), n=14)
            a = mayor(sc, (0.0, 0.12, -1.9), 0.95, 0.0, mood='smile', arm=0.1, arm2=1.1, hold=0.7, look=(0, 0.1))
            h = a['hand1']
            V(sc, (h[0], h[1] + 0.2, h[2] - 0.1), (0.36, 0.46, 0.006), '#ffffff')
            label(sc, (h[0], h[1] + 0.32, h[2] - 0.11), 'BALLOT', 0.05, (0.3, 0.3, 0.35))
            label(sc, (h[0], h[1] + 0.17, h[2] - 0.11), 'ROSA  X', 0.08, (0.15, 0.45, 0.2))
            return (sc,) + cam((0.3, 2.2, -4.6), (0.1, 1.9, -1.9), t, dur, 0.2, 0.004, 48)
        # ------------------------------------------------ 12: he works her lunch line now
        if i == 12 and part == 0:
            cafeteria(sc, t)
            rosa(sc, (-1.3, 0.0, 1.95), 0.95, 0.2, mood='smile', arm=0.1, arm2=0.4, look=(0.4, 0))
            a = mayor(sc, (0.35, 0.0, 1.95), 0.95, -0.1, lunch=True, mood='smile', arm=0.1, arm2=0.8, hold=0.5,
                      look=(-0.1, -0.2), talk=0.0)
            ladle(sc, a['hand1'])
            kd = noob(sc, (0.6, 0.0, 0.3), 0.72, math.pi - 0.2, mood='smile', arm=0.1, arm2=0.2, hold=0.9, look=(0, 0.3), **KID)
            label(sc, (0.35, 2.9, 1.95), 'hi, Milo.', 0.17, kind='bubble')
            return (sc,) + cam((-0.2, 1.9, -2.4), (-0.4, 1.7, 1.6), t, dur, 0.18, 0.004, 50)
        if i == 12 and part == 1:
            cafeteria(sc, t)
            mayor(sc, (0.9, 0.0, 1.95), 0.95, -0.3, lunch=True, mood='smile', arm=0.1, look=(-0.4, -0.3), pose='wave')
            kd = noob(sc, (-0.35, 0.0, 0.3), 0.72, 0.15, mood='smile', arm=0.1, arm2=0.9, hold=0.6, look=(0, 0.2),
                      lid=0.4, **KID)
            spoon(sc, kd['hand1'], 0.03 * math.sin(t * 6))
            bowl(sc, (kd['hand-1'][0], kd['hand-1'][1] + 0.05, kd['hand-1'][2] - 0.15), 0.8, '#f2c230', t, steam=False)
            if t > 0.4:
                taste(sc, (-0.35, 2.0, 0.3), 'tastes like: decent uncle')
            return (sc,) + cam((0.1, 1.55, -2.3), (0.2, 1.45, 1.0), t, dur, 0.18, 0.004, 50)
        # ------------------------------------------------ 13: he still cooks for himself. a little worse now. growth.
        if i == 13 and part == 0:
            dining(sc, t, after=True)
            a = mayor(sc, (0.0, 0.0, -0.75), 0.92, 0.0, sit=True, lunch=True, mood='smile', arm=0.1, arm2=0.9, hold=0.6,
                      look=(0, 0.3))
            chair(sc, 0.0, -0.6, 0.0, '#5a3418')
            spoon(sc, a['hand1'], 0.04 * math.sin(t * 5))
            bowl(sc, (0.0, 0.87, -0.35), 0.9, SOUP_R, t)
            vc.cat(sc, (0.6, 0.86, 0.1), 0.55, -0.4, **CAT_COL, t=t)
            return (sc,) + cam((0.0, 2.1, -3.4), (0.0, 1.45, 0.6), t, dur, 0.15, 0.004, 50)
        if i == 13 and part == 1:
            dining(sc, t, after=True)
            a = mayor(sc, (0.0, 0.0, -0.75), 0.92, 0.0, sit=True, lunch=True, mood='flat', arm=0.1, arm2=1.0, hold=0.6,
                      look=(0, 0.2), lid=0.3)
            spoon(sc, a['hand1'], 0.06)
            bowl(sc, (0.0, 0.87, -0.35), 0.9, SOUP_R, t)
            if t > 0.4:
                taste(sc, (0.0, 2.65, -0.75), 'tastes like: fine')
            return (sc,) + cam((0.0, 2.1, -2.6), (0.0, 1.75, -0.75), t, dur, 0.15, 0.003, 48)
        if i == 13 and part == 2:
            dining(sc, t, after=True)
            mayor(sc, (0.0, 0.0, -0.75), 0.92, 0.0, sit=True, lunch=True, mood='smile', arm=0.1, look=(0, 0.1), pose='shrug')
            vc.cat(sc, (0.6, 0.86, 0.1), 0.55, -0.4, **CAT_COL, t=t, talk=0.0)
            return (sc,) + cam((0.0, 2.0, -3.0), (0.0, 1.55, -0.5), t, dur, 0.12, 0.003, 48)
        raise ValueError((i, part))
    return b


def ladle(sc, h, s=1.0):
    p = np.array(h, float)
    V(sc, tuple(p + np.array([0, 0.22, -0.04]) * s), (0.04 * s, 0.5 * s, 0.04 * s), '#c8ccd4', 'metal')
    sc.ell(tuple(p + np.array([0, 0.5, -0.08]) * s), (0.11 * s, 0.07 * s, 0.11 * s), '#c8ccd4', PLASTIC)


KIND = {}
for key in [(2, 2), (13, 0), (13, 1), (13, 2)]:
    KIND[key] = 'dusk'
for key in [(7, 0), (7, 1), (8, 0), (9, 0), (9, 1)]:
    KIND[key] = 'warm'
for key in [(6, 0), (6, 1), (6, 2), (6, 3), (10, 0), (10, 1), (10, 2)]:
    KIND[key] = 'hall'

STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (2, 1): [('1 FAN', 0.7, 0.22, 0.6, 9, (1.0, 0.86, 0.3), 120, 0.1)],
    (5, 1): [('L', 0.75, 0.24, 0.5, 9, (1.0, 0.3, 0.3), 260, 0.12)],
    (6, 3): [('COOKED', 0.5, 0.2, 0.1, 9, (1.0, 0.55, 0.2), 140, -0.08)],
    (10, 3): [('HEART', 0.5, 0.17, 0.8, 9, (1.0, 0.35, 0.5), 100, 0.0)],
    (11, 1): [('0 VOTES', 0.72, 0.42, 0.15, 9, (1.0, 0.4, 0.4), 130, 0.06)],
    (13, 2): [('GROWTH', 0.5, 0.22, 0.05, 9, (0.3, 1.0, 0.55), 140, -0.06)],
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



def draw_fx(ctx, sc, c, g, fov, t):
    th = 2 * math.tan(math.radians(fov) / 2)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for p, r, col, a in getattr(sc, 'glows', []):
        px, py, z = project(p, c, g, fov)
        if z < 0.15:
            continue
        R = r / (z * th) * H
        if R < 2 or px < -R or px > W + R or py < -R or py > H + R:
            continue
        gr = cairo.RadialGradient(px, py, 0, px, py, R)
        gr.add_color_stop_rgba(0, col[0], col[1], col[2], a); gr.add_color_stop_rgba(0.35, col[0], col[1], col[2], a * 0.45)
        gr.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        ctx.set_source(gr); ctx.arc(px, py, R, 0, 2 * math.pi); ctx.fill()
    ctx.restore()


def overlay(i, off, build, dur, part=0):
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
        draw_fx(ctx, sc, c, g, fov, t)
        draw_labels(ctx, sc, c, g, fov, t)
        for (txt, x, y, t0, t1, col, size, ang) in STICKERS.get((i, part), []):
            if t0 <= t < min(t1, dur):
                sticker(ctx, txt, x, y, t - t0, min(t1, dur) - t, col, size, ang)
        word_caption(ctx, i, tl)
    return f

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


def music(total, swell_at, bpm=94):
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
            if k % 2 == 0 or (k in (11, 15)) or (late and k % 4 == 3):
                put(_hat(0.045 if k % 4 == 0 else 0.032, seed=k), t0 + sw(k), g)
        if b % 2 == 1 or late:                                   # trap roll into the next bar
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
            st = render_scene(f'{OUT}/st.png', 0, b, overlay(i, off, b, dur, part), rw=rw, rh=rw * 16 // 9,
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
                render_scene(f, dur, b, overlay(i, off, b, dur, part), rw=576, rh=1024, fps=RFPS)
                print('shot', n_, 'done', flush=True)
            files.append(f)
        if half:
            sys.exit(0)
        total = sum(D)
        a = music(total, sum(D[:10]) + WT[10][8][1]) * 0.9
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
