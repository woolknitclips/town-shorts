# STORY SPINE (episode 020, mood: WARMING)
# Rule: in this town, every time you cook for someone, it tastes like how you feel about them.
#   (grandma cookies taste like "I'd fight a bear for you"; the mayor's gala dinner tastes like "fine, I guess".)
# HERO: Otis, the narrator's son, a dad. WANT: one perfect goodbye breakfast before his daughter Jade (17) drives
#   herself to band camp - to stay close to her.
# FLAW: he worries. Constantly. Texts her "u ok?" forty times a day from the next room - so everything he cooks for
#   her tastes like worry (even the dog says no).
# STAKES: Jade is pulling away from his table (and from him) right when she's about to leave.
# THE TURN: cooking lessons from Rosa (whose waffles taste like hugs) fail ("tastes like a seatbelt"). Then Jade
#   cooks for HIM - her eggs taste like "please trust me." The recipe was never the problem; his worry was.
# THE CHOICE: he hands her the car keys and locks his own phone in the fridge (costs him his control and his calm:
#   zero texts, he alphabetizes the spices twice).
# CHANGE: Sunday his pancakes taste like "proud" (a little burnt) - he's visibly calmer; the dog eats them now.
# PLANTS: (1) "u ok?" x40 -> Jade sent HIM forty "u ok?" while his phone was in the fridge.
#   (2) pancakes taste like worry -> pancakes taste like proud. (3) the dog said no -> the dog eats.
# THEME: loving someone means trusting them to go (never said aloud).
# BUTTON: forty texts from Jade, every one "u ok?" - she gets it from him.
import math, sys, os
import numpy as np, cv2
import cairocffi as cairo
import yarn3d
import bscene, rbxcast                 # Blender backend + Roblox-style cast (patches the cast functions)
from yarn3d import Scene, rotm, W, H
from bscene import render_scene
from blocks import *
from blocks import FRONT_Z, BACK_Z, YARD_Z, LANES, ROAD_C, HOUSE_Z
from r15 import avatar, town_life, WHITE, flowers, balloon, bench, car, bird, lamp, mailbox
import voxcast as vc
noob = avatar
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from knit import load_wav, boing, write_wav, finish, SR, pluck
yarn3d.RENDERER = 'block'
yarn3d.BLOOM = True


OUT = 'ep24'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = [
 "In this town, every time you cook for someone, it tastes like how you feel about them.",
 "Grandma cookies taste like, 'I'd fight a bear for you.'",
 "My son Otis loves his daughter Jade. Like, a lot.",
 "His pancakes taste like worry. Chat, even the dog said no.",
 "He texts her, 'u ok?' forty times a day. From the next room.",
 "Jade's driving to band camp alone. Otis was cooked.",
 "Diner Rosa loves everyone. Her waffles taste like hugs.",
 "She tried his omelet. 'Tastes like a seatbelt.'",
 "Then Jade made him eggs. They tasted like, 'please trust me.'",
 "He handed her the keys. Then locked his phone in the fridge.",
 "Zero texts. He alphabetized the spices. Twice.",
 "Sunday, she came home. He made pancakes.",
 "They tasted like, 'proud.' A little burnt. Very proud.",
 "He opened the fridge. Forty texts from Jade.",
 "Every single one said, 'u ok?'",
]
N = len(LINES)
SPLIT = {0: 9, 1: 4, 2: [4, 7], 3: 5, 4: [5, 9], 5: 6, 6: 4, 7: 4, 8: 5, 9: 5, 10: [2, 6], 11: 4, 12: [4, 7], 13: 4, 14: 4}



def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.9) * FPS) / FPS
PAUSE = {12: 0.8}                # {line: seconds} - held, line-free beat after the peak line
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
    return round((WT[i][sp[part - 1]][1] - 0.05) * FPS) / FPS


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



# ================================================================ EPISODE 020 — story section
# Episode 020 "Forty texts" [warming]: every time you cook for someone, it tastes like how you feel about them.
OX = 2.2                     # our house (front-row house at x = 2.2)
YZ = 5.5                     # our front yard
OTIS = dict(skin='#e2a873', shirt='#3a6fb0', pants='#2b3f5c', hat='hair', hair='#3b2414')
JADE = dict(skin='#e2a873', shirt='#8e5bd6', pants='#1f2a44', hat='long', hair='#2a1a10')
ROSA = dict(skin='#c98a5c', shirt='#f4f2ec', pants='#2a2a30', hat='bun', hair='#1a1410')
MAYOR = dict(skin='#f2c9a8', shirt='#ffffff', jacket='#1c1c1e', pants='#1c1c1e', hat='tophat', hatcol='#1c1c1e', hair='#9a9a9a')
GRANNY = dict(skin='#f0c8a8', shirt='#d9c7f0', stripes='#ffffff', pants='#6a5a8a', hat='bun', hair='#e9e7e3', glasses=True)
KIDG = dict(skin='#a8693f', shirt='#2ecc71', pants='#1f4fa8', hat='cap', hatcol='#ffd23f', hair='#1a1410')
DOGF = dict(fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33')
APRON = '#f2b632'
VS = vc.VOX_SCALE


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


def at(pos, yaw, s, d):
    return tuple(np.array(pos, float) + Ry(yaw) @ np.array(d, float) * s)


# ---------------------------------------------------------------- cast helpers
def apron(sc, pos, s, yaw, col=APRON, text=None):
    R = Ry(yaw)
    V(sc, at(pos, yaw, s, (0, 1.22, -0.25)), (0.74 * s, 1.02 * s, 0.014), col, R=R)
    V(sc, at(pos, yaw, s, (0, 1.05, -0.262)), (0.34 * s, 0.2 * s, 0.01), vc.shade(col, 0.85) if hasattr(vc, 'shade') else col, R=R)
    if text:
        label(sc, at(pos, yaw, s, (0, 1.48, -0.27)), text, 0.13 * s, (0.55, 0.18, 0.1))


def otis(sc, pos, s=0.95, yaw=0.0, wear=True, **kw):
    kk = dict(OTIS); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    if wear and not kk.get('sit'):
        apron(sc, pos, s, yaw)
    return a


def jade(sc, pos, s=0.9, yaw=0.0, **kw):
    kk = dict(JADE); kk.update(kw)
    return noob(sc, pos, s, yaw, **kk)


def rosa(sc, pos, s=0.95, yaw=0.0, **kw):
    kk = dict(ROSA); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    if not kk.get('sit'):
        apron(sc, pos, s, yaw, col='#d62828')
    return a


def pup(sc, pos, s=0.75, yaw=0.0, t=0.0, **kw):
    return vc.dog(sc, pos, s, yaw, t=t, **DOGF, **kw)


def phone(sc, p, yaw=0.0, s=1.0, tilt=0.5, buzz=0.0):
    p = (p[0] + buzz * 0.012 * math.sin(vc.T * 90), p[1], p[2])
    R = rotm(yaw, -tilt, 0)
    sc.box(p, (0.07 * s, 0.13 * s, 0.012 * s), '#1c1c22', PLASTIC, round_=0.015 * s, R=R)
    off = R @ np.array([0, 0, -0.013 * s])
    sc.box(tuple(np.array(p) + off), (0.06 * s, 0.115 * s, 0.003 * s), '#9fe3ff', EMIT, round_=0.008 * s, R=R)


def hold_phone(sc, a, s=1.3, tilt=0.9, buzz=0.0):
    h = a['hand1']
    phone(sc, (h[0], h[1] + 0.12, h[2] - 0.12), 0.0, s, tilt, buzz)


def in_hand(a, dy=0.06, dz=-0.1, side=1):
    h = a['hand%d' % side]
    return (h[0], h[1] + dy, h[2] + dz)


def plate(sc, p, r=0.2):
    sc.cyl(p, r, 0.012, '#ffffff', SMOOTH, round_=0.008)


def pancakes(sc, p, n=3, burnt=0.0, smoke=0.0, t=0.0, plate_on=True, s=1.0):
    if plate_on:
        plate(sc, p, 0.21 * s)
    col = ['#d9a05a', '#b8783a', '#6a4424'][min(2, int(burnt * 2.2))]
    for k in range(n):
        sc.cyl((p[0], p[1] + (0.025 + 0.04 * k) * s, p[2]), 0.15 * s, 0.018 * s, col, SMOOTH, round_=0.012 * s)
    top = p[1] + (0.03 + 0.04 * n) * s
    sc.box((p[0], top, p[2]), (0.04 * s, 0.015 * s, 0.04 * s), '#ffe58a', SMOOTH, round_=0.008)     # butter
    if smoke > 0:
        for k in range(5):
            ph = (t * 0.7 + k * 0.21) % 1.0
            sc.ell((p[0] + 0.06 * math.sin(k * 2.1 + t * 2), top + 0.1 + ph * 0.6 * s, p[2]),
                   (0.06 + 0.06 * ph, 0.05 + 0.05 * ph, 0.06 + 0.06 * ph), '#8d8d94', SMOOTH)


def eggs(sc, p, s=1.0):
    plate(sc, p, 0.21 * s)
    for dx in (-0.06, 0.07):
        sc.ell((p[0] + dx * s, p[1] + 0.015, p[2]), (0.08 * s, 0.012, 0.07 * s), '#fbfbf6', SMOOTH)
        sc.ell((p[0] + dx * s, p[1] + 0.03, p[2]), (0.03 * s, 0.022, 0.03 * s), '#ffb81c', SMOOTH)


def omelet(sc, p, s=1.0):
    plate(sc, p, 0.21 * s)
    sc.ell((p[0], p[1] + 0.03, p[2]), (0.15 * s, 0.04 * s, 0.08 * s), '#f5d34a', SMOOTH)


def waffle(sc, p, s=1.0):
    plate(sc, p, 0.21 * s)
    V(sc, (p[0], p[1] + 0.04, p[2]), (0.24 * s, 0.05 * s, 0.24 * s), '#e0a84a', 'tiles')
    sc.box((p[0], p[1] + 0.075, p[2]), (0.035, 0.012, 0.035), '#ffe58a', SMOOTH, round_=0.006)


def soup(sc, p):
    sc.cyl(p, 0.14, 0.05, '#ffffff', SMOOTH, round_=0.02)
    sc.cyl((p[0], p[1] + 0.045, p[2]), 0.12, 0.008, '#c9a15a', SMOOTH, round_=0.004)


def cookie_plate(sc, p, n=5, s=1.0):
    plate(sc, p, 0.22 * s)
    for k in range(n):
        a = k / n * 2 * math.pi
        q = (p[0] + 0.1 * s * math.cos(a), p[1] + 0.02 + 0.006 * k, p[2] + 0.08 * s * math.sin(a))
        sc.cyl(q, 0.06 * s, 0.012, '#c98a4b', SMOOTH, round_=0.008)
        sc.ell((q[0] + 0.02, q[1] + 0.012, q[2]), (0.012, 0.006, 0.012), '#3b2414', SMOOTH)


def fork(sc, p, ang=0.5):
    sc.box(p, (0.008, 0.11, 0.008), '#c8c8d0', PLASTIC, round_=0.004, R=rotm(0, ang, 0))


def keys(sc, p, t=0.0):
    sc.cyl(p, 0.035, 0.006, '#d4af37', PLASTIC, round_=0.004, R=rotm(0, math.pi / 2, 0))
    for k, dx in enumerate((-0.03, 0.035)):
        sc.box((p[0] + dx, p[1] - 0.07, p[2]), (0.012, 0.05, 0.004), '#d4af37' if k else '#b0b0b8', PLASTIC, round_=0.004,
               R=rotm(0, 0, 0.25 * math.sin(t * 6 + k)))


def trumpet_case(sc, p, yaw=0.0, s=1.0):
    sc.push(p, Ry(yaw), s)
    sc.box((0, 0, 0), (0.42, 0.14, 0.1), '#1c1c22', SMOOTH, round_=0.06)
    sc.box((0.25, 0.0, 0), (0.12, 0.18, 0.11), '#1c1c22', SMOOTH, round_=0.06)
    sc.box((0, 0.17, 0), (0.1, 0.025, 0.025), '#3a3a40', SMOOTH, round_=0.01)
    sc.box((-0.15, 0.03, -0.105), (0.05, 0.05, 0.005), '#ffd23f', SMOOTH, round_=0.01)
    sc.pop()


def spatula(sc, a, side=1):
    h = a['hand%d' % side]
    sc.box((h[0], h[1] + 0.12, h[2] - 0.05), (0.015, 0.14, 0.015), '#2a2a30', PLASTIC, round_=0.006)
    sc.box((h[0], h[1] + 0.3, h[2] - 0.05), (0.07, 0.06, 0.008), '#b0b0b8', PLASTIC, round_=0.006)


def sweat(sc, a, t, s=0.95):
    h = np.array(a['head'], float)
    for k in range(2):
        ph = (t * 1.4 + k * 0.5) % 1.0
        sc.ell((h[0] + (0.24 if k else -0.22) * s, h[1] + 0.12 - 0.25 * ph, h[2] - 0.1), (0.025, 0.04, 0.025), '#8fd3ff', SMOOTH)


def chair(sc, x, y, z, yaw=0.0, col='#c0392b'):
    sc.push((x, y, z), Ry(yaw), 1.0)
    sc.box((0, 0.52, 0), (0.3, 0.04, 0.28), col, SMOOTH, round_=0.02)
    sc.box((0, 0.95, 0.27), (0.3, 0.4, 0.035), col, SMOOTH, round_=0.02)
    for sx in (-0.25, 0.25):
        for sz in (-0.22, 0.22):
            sc.box((sx, 0.22, sz), (0.025, 0.22, 0.025), '#2a2a30', SMOOTH, round_=0.01)
    sc.pop()


def seated(sc, fn, x, y, z, yaw, s=0.9, col='#3a6fb0', chair_on=True, seat=0.56, **kw):
    if chair_on:
        chair(sc, x, y, z, yaw, col)
    p = np.array([x, y + seat - 3 * 0.23 * s + 0.02, z]) - fwd(yaw) * 0.05
    return fn(sc, tuple(p), s, yaw, sit=True, **kw)


def jade_car(sc, x, z, t=0.0, yaw=0.0, case=False):
    sc.push((x, 0.0, z), Ry(yaw), 1.0)
    V(sc, (0, 0.62, 0), (2.9, 0.62, 1.4), '#2fb5a8', 'clean')
    V(sc, (-0.15, 1.2, 0), (1.6, 0.56, 1.3), '#2fb5a8', 'clean')
    for sz in (-0.655, 0.655):
        V(sc, (-0.55, 1.22, sz), (0.62, 0.4, 0.01), '#9fc6dd', 'clean')
        V(sc, (0.22, 1.22, sz), (0.62, 0.4, 0.01), '#9fc6dd', 'clean')
    V(sc, (0.66, 1.2, 0), (0.01, 0.44, 1.2), '#9fc6dd', 'clean')
    V(sc, (1.46, 0.6, 0), (0.04, 0.14, 1.3), '#2a2a30', 'metal')
    for sz in (-0.45, 0.45):
        V(sc, (1.46, 0.78, sz), (0.03, 0.12, 0.24), '#fff6c8', glow=True)
        V(sc, (-1.46, 0.78, sz), (0.03, 0.12, 0.24), '#e8322b')
    for wx in (-0.9, 0.9):
        for sz in (-0.7, 0.7):
            V(sc, (wx, 0.3, sz), (0.6, 0.6, 0.16), '#1c1c1e', 'ribs')
            V(sc, (wx, 0.3, sz * 1.08), (0.24, 0.24, 0.02), '#b0b0b8', 'metal')
    V(sc, (-0.9, 0.7, -0.705), (0.9, 0.2, 0.01), '#ffffff', 'clean')
    label(sc, (-0.9, 0.7, -0.72), 'BAND CAMP OR BUST', 0.09, (0.12, 0.12, 0.14))
    if case:
        trumpet_case(sc, (-0.4, 1.0, 0.0), 0.0, 1.2)
    sc.pop()


# ---------------------------------------------------------------- sets
def yard(sc, t, seed=4, crowd_n=12, avoid=None, car=True, car_x=OX - 2.2, near=-2.2):
    suburb(sc, t, seed)
    town_life(sc, t, seed, xr=(OX - 6, OX + 6), cars=False, kids=True, benches=True, sky=True)
    if car:
        jade_car(sc, car_x, LANES[1], t, 0.0)
    if crowd_n:
        crowd(sc, t, seed + 1, n=crowd_n, xr=(OX - 8, OX + 8), pets=0.6, near=near, far=4.6,
              avoid=avoid or (OX, 3.4, 7.5))


def kitchen(sc, t, fridge_open=0.0, rack_rev=False, plaque=True):
    room(sc, '#f6e7b0', '#cfb08a')
    V(sc, (0.0, 0.5, 2.6), (4.0, 1.0, 0.7), '#ffffff', 'tiles')                      # counter
    V(sc, (0.0, 1.03, 2.6), (4.1, 0.06, 0.8), '#8a5a33', 'plank')
    V(sc, (-0.7, 1.07, 2.5), (0.9, 0.04, 0.6), '#2a2a30', 'metal')                   # stove top
    for k, dx in enumerate((-0.2, 0.2)):
        sc.cyl((-0.7 + dx, 1.1, 2.45), 0.14, 0.012, '#5a5a62', PLASTIC, round_=0.006)
    sc.cyl((-0.9, 1.14, 2.42), 0.17, 0.03, '#1c1c22', PLASTIC, round_=0.02)            # pan
    sc.box((-1.2, 1.15, 2.42), (0.16, 0.02, 0.025), '#1c1c22', PLASTIC, round_=0.01)
    for k in range(4):                                                               # cabinets
        V(sc, (-0.6 + 0.75 * k - 0.6, 2.45, 2.85), (0.6, 0.6, 0.25), '#d9c7a0', 'plank')
    V(sc, (1.2, 1.75, 2.88), (1.0, 0.7, 0.04), '#f4f2ec')                            # window: sunny morning
    V(sc, (1.2, 1.75, 2.85), (0.85, 0.56, 0.02), '#9fd3f5', 'clean')
    if plaque:
        signboard(sc, (-0.2, 3.35, 2.84), 0.95, 0.2, '#8a5a33', "OTIS & JADE'S KITCHEN", (1, 0.95, 0.8), 0.16)
    # spice rack (left wall area of the back wall)
    V(sc, (-2.35, 1.95, 2.86), (1.25, 0.06, 0.2), '#8a5a33', 'plank')
    V(sc, (-2.35, 1.6, 2.86), (1.25, 0.06, 0.2), '#8a5a33', 'plank')
    letters = 'ABCDEFGHIJ'
    cols = ['#e8322b', '#ffd23f', '#2ecc71', '#ff8c1a', '#7d3cff', '#c98a4b', '#14b8a6', '#ff8fd1', '#9a9a9a', '#3a6fb0']
    order = list(range(10))[::-1] if rack_rev else list(range(10))
    for j, k in enumerate(order):
        x = -2.85 + (j % 5) * 0.25
        y = 2.08 if j < 5 else 1.73
        sc.cyl((x, y, 2.8), 0.07, 0.07, cols[k], SMOOTH, round_=0.02)
        sc.cyl((x, y + 0.085, 2.8), 0.072, 0.02, '#ffffff', SMOOTH, round_=0.01)
        label(sc, (x, y, 2.72), letters[k], 0.07, (0.1, 0.1, 0.12))
    # fridge with Jade's photos on it
    fx, fz = 2.55, 2.35
    V(sc, (fx, 1.0, fz), (0.9, 2.0, 0.7), '#cfe8f5', 'clean')
    if fridge_open > 0:
        V(sc, (fx, 1.0, fz - 0.36), (0.78, 1.86, 0.02), '#fff8e0', glow=True)        # lit inside
        for y in (0.7, 1.2, 1.65):
            V(sc, (fx, y, fz - 0.38), (0.78, 0.03, 0.02), '#ffffff')
        sc.box((fx - 0.15, 0.85, fz - 0.42), (0.08, 0.1, 0.06), '#ffd23f', SMOOTH, round_=0.02)
        sc.box((fx + 0.2, 1.33, fz - 0.42), (0.06, 0.12, 0.06), '#ffffff', SMOOTH, round_=0.02)
        ang = -1.7 * min(1.0, fridge_open)
        hx = fx - 0.45                                                                 # hinge on the left edge
        R = Ry(ang)
        c = np.array([hx, 1.0, fz - 0.37]) + R @ np.array([0.45, 0, 0])
        V(sc, tuple(c), (0.9, 2.0, 0.08), '#cfe8f5', 'clean', R=R)
    else:
        for k, (dx, dy) in enumerate(((-0.2, 1.5), (0.15, 1.6), (-0.1, 1.15), (0.2, 1.1), (0.0, 0.7))):
            V(sc, (fx + dx, dy, fz - 0.36), (0.22, 0.26, 0.01), ['#ff8fd1', '#ffffff', '#ffd23f', '#9fd3f5', '#c8f0c0'][k])
            V(sc, (fx + dx, dy + 0.02, fz - 0.37), (0.12, 0.12, 0.005), '#8e5bd6')
        V(sc, (fx - 0.38, 1.0, fz - 0.37), (0.04, 0.5, 0.03), '#b0b0b8', 'metal')
    # table
    V(sc, (0.0, 0.62, 0.9), (2.0, 0.08, 1.1), '#c47a3a', 'plank')
    for sx in (-0.85, 0.85):
        for sz in (0.45, 1.35):
            V(sc, (sx, 0.3, sz), (0.08, 0.6, 0.08), '#8a5a33', 'plank')
    V(sc, (-2.6, 0.06, 0.2), (0.9, 0.12, 0.7), '#c94d4d', 'fur')                      # dog bed
    sc.cyl((-1.9, 0.05, -0.1), 0.14, 0.05, '#2f7fd6', SMOOTH, round_=0.02)            # dog bowl
    label(sc, (-1.9, 0.06, -0.25), 'DOG', 0.05, (1, 1, 1))


def jade_room(sc, t):
    room(sc, '#d9c7f0', '#a8805a')
    V(sc, (-0.6, 0.3, 1.6), (2.2, 0.6, 1.4), '#7a5232', 'plank')
    V(sc, (-0.6, 0.65, 1.6), (2.1, 0.14, 1.3), '#f4f1ea')
    V(sc, (-0.6, 0.74, 1.45), (2.0, 0.1, 1.0), '#8e5bd6', 'stripe', '#b07de8')
    V(sc, (-0.6, 1.3, 2.25), (2.2, 1.2, 0.1), '#7a5232', 'plank')
    V(sc, (1.6, 2.0, 2.88), (1.4, 1.2, 0.06), '#f4f2ec')
    V(sc, (1.6, 2.0, 2.84), (1.2, 1.0, 0.02), '#9fd3f5', 'clean')
    signboard(sc, (-2.3, 2.5, 2.86), 0.45, 0.32, '#1c1c22', 'BAND', (1.0, 0.85, 0.2), 0.24)
    signboard(sc, (0.3, 2.6, 2.86), 0.5, 0.22, '#ff8fd1', 'JADE', (1, 1, 1), 0.2)
    trumpet_case(sc, (0.9, 0.85, 1.5), 0.3, 1.3)
    sc.ell((1.8, 0.05, 0.6), (1.0, 0.02, 0.7), '#ffd6e0', SMOOTH)


def two_rooms(sc, t):
    """dollhouse cut: Otis's kitchen on the left, Jade's room on the right, one thin wall between."""
    sc.box((0, -0.05, 0), (6, 0.05, 4), '#b89a70', SMOOTH, round_=0.0)
    sc.box((-1.7, 1.6, 2.0), (1.7, 1.6, 0.08), '#f6e7b0', SMOOTH, round_=0.0)
    sc.box((1.7, 1.6, 2.0), (1.7, 1.6, 0.08), '#d9c7f0', SMOOTH, round_=0.0)
    sc.box((0, 1.6, 0.8), (0.07, 1.6, 1.25), '#ffffff', SMOOTH, round_=0.0)          # the wall between them
    for sx in (-3.42, 3.42):
        sc.box((sx, 1.6, 0.8), (0.08, 1.6, 1.25), '#ffffff', SMOOTH, round_=0.0)
    sc.box((0, 3.25, 0.8), (3.5, 0.06, 1.3), '#7a5232', SMOOTH, round_=0.0)           # ceiling slab edge
    V(sc, (-2.3, 0.5, 1.6), (1.6, 1.0, 0.6), '#ffffff', 'tiles')
    V(sc, (-2.3, 1.03, 1.6), (1.7, 0.06, 0.7), '#8a5a33', 'plank')
    V(sc, (-0.75, 1.0, 1.55), (0.8, 2.0, 0.7), '#cfe8f5', 'clean')
    V(sc, (1.9, 0.3, 1.2), (2.0, 0.6, 1.2), '#7a5232', 'plank')                       # bed
    V(sc, (1.9, 0.66, 1.2), (1.9, 0.12, 1.1), '#8e5bd6', 'stripe', '#b07de8')
    signboard(sc, (-1.7, 2.6, 1.92), 0.6, 0.18, '#8a5a33', 'KITCHEN', (1, 0.95, 0.8), 0.16)
    signboard(sc, (1.7, 2.6, 1.92), 0.5, 0.18, '#ff8fd1', 'JADE', (1, 1, 1), 0.16)


def diner(sc, t, seed=31):
    room(sc, '#d8f0ea', '#e8e0cc', w=3.6)
    for r in range(6):                                                               # checker floor strip
        for c in range(12):
            if (r + c) % 2:
                sc.box((-3.3 + 0.6 * c, 0.003, -0.6 + 0.6 * r), (0.3, 0.004, 0.3), '#2a2a30', SMOOTH, round_=0.0)
    signboard(sc, (0, 3.35, 2.84), 1.4, 0.32, '#d62828', "ROSA'S DINER", (1, 1, 1), 0.36)
    signboard(sc, (2.3, 2.45, 2.84), 0.8, 0.42, '#1c1c22', 'WAFFLES', (1.0, 0.85, 0.3), 0.18)
    label(sc, (2.3, 2.27, 2.8), 'taste like hugs', 0.1, (1, 1, 1))
    V(sc, (0.0, 0.55, 2.2), (4.0, 1.1, 0.6), '#d62828', 'stripe', '#ffffff')          # counter
    V(sc, (0.0, 1.12, 2.2), (4.1, 0.06, 0.75), '#f4f2ec', 'clean')
    for k, x in enumerate((-1.6, -0.9, 1.2)):
        sc.ell((x, 1.25, 2.3), (0.16, 0.1, 0.16), ['#ffd23f', '#ff8fd1', '#e8c27a'][k], SMOOTH)   # pies / cakes
        sc.cyl((x, 1.16, 2.3), 0.2, 0.012, '#ffffff', SMOOTH, round_=0.008)
    for k in range(3):                                                               # wall shelf with mugs
        sc.cyl((-2.4 + 0.3 * k, 2.1, 2.85), 0.07, 0.08, '#ffffff', SMOOTH, round_=0.02)
    rng = np.random.default_rng(seed)
    for k, x in enumerate((-2.9, 2.9)):                                              # side diners in booths (background)
        V(sc, (x, 0.45, 1.6), (0.9, 0.9, 0.35), '#d62828', 'stripe', '#ffffff')
        noob(sc, (x, 0.28, 1.25), 0.8, 0.5 if x > 0 else -0.5, sit=True, mood='smile', lid=0.4, arm=0.2, arm2=1.2 + 0.2 * math.sin(t * 5 + k),
             hold=0.8, look=(0, 0.2), **rperson(rng))


def gala(sc, t, seed=40):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, xr=(-9, 9), cars=False, kids=False, benches=False, sky=True)
    crowd(sc, t, seed + 1, n=12, xr=(-8, 8), pets=0.5, near=3.0, far=4.6, mood='flat')
    for x in (-2.6, 2.6):                                                            # banner posts
        V(sc, (x, 1.4, 3.0), (0.1, 2.8, 0.1), '#d4af37', 'metal')
    signboard(sc, (0, 2.6, 3.0), 2.5, 0.32, '#7a1f2b', "MAYOR'S GALA", (1.0, 0.88, 0.4), 0.34)
    V(sc, (0, 0.62, 1.0), (4.6, 0.08, 1.0), '#ffffff', 'clean')                        # long table + cloth
    V(sc, (0, 0.4, 0.52), (4.6, 0.46, 0.02), '#ffffff', 'clean')
    for x in (-2.1, 2.1):
        V(sc, (x, 0.3, 1.0), (0.08, 0.6, 0.8), '#8a5a33', 'plank')
    for x in (-1.6, 1.6):                                                            # candles
        sc.cyl((x, 0.78, 0.9), 0.03, 0.14, '#f4f1ea', SMOOTH, round_=0.01)
        sc.ell((x, 0.96, 0.9), (0.03, 0.05, 0.03), '#ffd77a', EMIT)


def diner_front(sc, t, seed=50, rosa_wave=True, DX=1.3):
    """the diner sits between the tree-lawn tree at x=0 and the lamp at x=2.6, so nothing blocks the door."""
    suburb(sc, t, seed)
    town_life(sc, t, seed, xr=(-8, 8), cars=False, kids=False, benches=False, sky=True)
    clear = (DX, 3.8, 7.5)
    crowd(sc, t, seed + 1, n=14, xr=(-8, 8), pets=0.6, near=-2.2, far=4.6, avoid=clear)
    sc.box((DX, 1.5, 6.0), (2.9, 1.5, 1.3), '#f4f2ec', SMOOTH, round_=0.02)
    sc.box((DX, 3.08, 6.0), (3.0, 0.1, 1.4), '#d62828', SMOOTH, round_=0.02)
    for k in range(9):
        sc.box((DX - 2.7 + 0.675 * k, 2.55, 4.55), (0.33, 0.06, 0.25), ['#d62828', '#ffffff'][k % 2], SMOOTH, round_=0.01,
               R=rotm(0, -0.35, 0))
    signboard(sc, (DX, 3.5, 4.75), 1.6, 0.36, '#d62828', "ROSA'S DINER", (1, 1, 1), 0.4)
    for x in (-1.7, 1.7):
        V(sc, (DX + x, 1.35, 4.68), (1.5, 1.2, 0.04), '#9fd3f5', 'clean')
    V(sc, (DX, 1.05, 4.68), (0.8, 2.1, 0.04), '#8a5a33', 'plank')
    rng = np.random.default_rng(seed + 7)
    for k, x in enumerate((-2.9, -3.9, 2.4, 3.4)):
        noob(sc, (DX + x, 0.12, 4.3), 0.8, 0.9 if x > 0 else -0.9, mood='smile', arm=0.1, look=(-0.4 if x > 0 else 0.4, 0),
             walk=0, swing=0, **rperson(rng))


# ---------------------------------------------------------------- shots
DIST = {(0, 0): 1.0, (0, 1): 1.8, (1, 0): 1.5, (1, 1): 1.6, (2, 0): 2.0, (2, 1): 2.0, (2, 2): 2.0, (3, 0): 2.2,
        (3, 1): 1.8, (4, 0): 2.2, (4, 1): 2.0, (4, 2): 1.45, (5, 0): 1.0, (5, 1): 1.6, (6, 0): 1.0, (6, 1): 2.0,
        (7, 0): 2.0, (7, 1): 2.0, (8, 0): 2.0, (8, 1): 2.2, (9, 0): 1.0, (9, 1): 2.0, (10, 0): 2.0, (10, 1): 2.3,
        (10, 2): 1.8, (11, 0): 1.0, (11, 1): 2.0, (12, 0): 2.2, (12, 1): 1.8, (12, 2): 2.0, (13, 0): 2.0, (13, 1): 2.0,
        (14, 0): 1.0, (14, 1): 2.0}


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.0)

    def b(t):
        sc, c, g, fov = inner(t)
        c, g = np.array(c, float), np.array(g, float)
        return sc, tuple(g + (c - g) * F), tuple(g), fov
    return b


def wt_local(i, w, off):
    return WT[i][w][1] - off


def bub(sc, a, text, dy=0.25):
    tp = a['top']
    label(sc, (tp[0], tp[1] + dy, tp[2]), text, 0.17, kind='bubble')


def _build(i, part, dur, off):
    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        sc = Scene(); sc.labels = []; u = t / max(dur, 0.1)
        key = (i, part)
        # ---------------- 0: the rule
        if key == (0, 0):
            yard(sc, t, 4, crowd_n=18)
            o = otis(sc, (0.75, 0.0, YZ), 0.95, 0.3, mood='smile', arm=0.1, arm2=1.0, hold=0.8, look=(-0.4, 0.1))
            pancakes(sc, in_hand(o, 0.02, -0.15), 3, t=t)
            jade(sc, (2.05, 0.0, YZ), 0.9, -0.3, mood='flat', arm=0.1, arm2=1.0, hold=0.8, lid=0.3, look=(0.2, -0.4))
            pup(sc, (1.4, 0.0, YZ - 0.6), 0.7, 0.0, t=t, look=(-0.6, 0.6))
            return (sc,) + zoom_in(t, dur, (1.4, 3.4, -0.6), (1.4, 1.3, YZ))
        if key == (0, 1):
            gala(sc, t)
            rng = np.random.default_rng(41)
            for k, x in enumerate((-1.7, -0.85, 0.85, 1.7)):
                a = seated(sc, noob, x, 0.0, 1.6, 0.0, s=0.82, col='#7a1f2b', mood=['smile', 'flat', 'smug', 'flat'][k],
                           arm=0.1, arm2=1.0 + 0.2 * math.sin(t * 4 + k), hold=0.8, look=(0, 0.1), **rperson(rng))
                soup(sc, (x, 0.67, 1.1))
            m = seated(sc, noob, 0.0, 0.0, 1.6, 0.0, s=0.9, col='#d4af37', mood='flat', lid=0.35, arm=0.1,
                       arm2=1.1 + 0.25 * max(0, math.sin(t * 3)), hold=0.9, look=(0, 0.3), **MAYOR)
            soup(sc, (0.0, 0.67, 1.05))
            V(sc, (0.0, 1.35, 1.38), (0.12, 0.5, 0.02), '#d62828', R=rotm(0, 0, 0.5))                    # sash
            cat = noob(sc, (1.05, 0.0, 2.6), 0.85, -0.2, mood='smile', arm=0.1, arm2=1.4, hold=0.6, look=(-0.4, 0),
                       skin='#d99a6c', shirt='#f4f2ec', pants='#2a2a30', hat='chef', hatcol='#ffffff', hair='#3b2414')
            if t > 0.5:
                bub(sc, m, 'tastes like: fine, i guess.', 0.18)
            return (sc,) + cam((0.3, 1.85, -2.6), (0.0, 1.35, 1.5), t, dur, 0.18, 0.006, 46)
        # ---------------- 1: grandma cookies
        if key == (1, 0):
            street(sc, t, 7, cars=True); crowd(sc, t, 8, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            g = noob(sc, (-0.7, 0.12, -1.9), 0.9, -0.6, mood='smile', arm=0.1, arm2=1.0, hold=0.9, look=(0.5, -0.2), **GRANNY)
            cookie_plate(sc, in_hand(g, 0.02, -0.18), 5, 1.0)
            noob(sc, (0.75, 0.12, -1.9), 0.68, 0.6, mood='smile', arm=0.1, arm2=0.9, hold=0.8, look=(-0.5, 0.4),
                 jump=abs(math.sin(t * 7)) * 0.06, **KIDG)
            mailbox(sc, 2.3, -2.3)
            return (sc,) + cam((0.1, 1.8, -6.0), (0.0, 1.15, -1.9), t, dur, 0.15, 0.006, 48)
        if key == (1, 1):
            street(sc, t, 7, cars=False); crowd(sc, t, 9, n=10, xr=(-7, 7), pets=0.5, near=1.0)
            k_ = noob(sc, (0.3, 0.12, -1.9), 0.68, 0.15, mood='smile', lid=0.5 if t < 0.5 else 0.0, arm=0.1,
                      arm2=1.0 + 0.1 * math.sin(t * 9), hold=0.85, look=(0, 0.5), talk=0.3 * tk(t, 0, 8), **KIDG)
            h = k_['hand1']
            sc.cyl((h[0], h[1] + 0.1, h[2] - 0.12), 0.06, 0.012, '#c98a4b', SMOOTH, round_=0.008, R=rotm(0, math.pi / 2, 0))
            noob(sc, (-1.3, 0.12, -1.7), 0.9, -0.5, mood='smug', arm=0.1, arm2=0.1, look=(0.6, -0.1), **GRANNY)
            sparkle(sc, (0.3, 1.3, -2.0), t, 6, 0.5, 1.0)
            if t > 0.25:
                bub(sc, k_, "she'd fight a bear for me", 0.15)
            return (sc,) + cam((0.1, 1.55, -4.6), (-0.2, 1.2, -1.9), t, dur, 0.2, 0.005, 46)
        # ---------------- 2: Otis loves Jade
        if key == (2, 0):
            kitchen(sc, t)
            o = otis(sc, (-0.8, 0.0, 1.95), 0.95, -0.15, mood='smile', arm=0.1, arm2=1.0, hold=0.6, look=(0.3, -0.1))
            spatula(sc, o)
            return (sc,) + cam((-0.4, 2.1, -1.3), (-0.8, 1.75, 1.9), t, dur, 0.2, 0.005, 46)
        if key == (2, 1):
            kitchen(sc, t)
            j = seated(sc, jade, 0.25, 0.0, 1.55, 0.0, s=0.9, mood='flat', lid=0.3, arm=0.1, arm2=1.0, hold=0.8, look=(0, -0.4))
            hold_phone(sc, j, 1.2)
            trumpet_case(sc, (-0.55, 0.74, 0.8), 0.2, 1.1)
            o = otis(sc, (-1.15, 0.0, 2.0), 0.95, -0.4, mood='smile', arm=0.1, arm2=0.1, look=(0.6, -0.2))
            sparkle(sc, (o['top'][0], o['top'][1] - 0.1, o['top'][2]), t, 6, 0.35, 0.9)
            return (sc,) + cam((-0.2, 1.9, -1.7), (-0.35, 1.35, 1.5), t, dur, 0.15, 0.005, 46)
        if key == (2, 2):
            kitchen(sc, t)
            yaw = 0.0
            o = otis(sc, (0.0, 0.0, 1.6), 0.95, yaw, mood='smile', arm=0.1, arm2=0.1, look=(0, 0.1), pose='cheer' if u > 0.35 else None)
            label(sc, at((0.0, 0.0, 1.6), yaw, 0.95, (0, 1.42, -0.28)), '#1 JADE FAN', 0.1, (0.55, 0.18, 0.1))
            pup(sc, (1.0, 0.0, 1.0), 0.7, -0.4, t=t, look=(-0.6, 0.5))
            return (sc,) + swoop((-0.9, 1.6, -1.0), (0.4, 1.75, -1.2), (0.0, 1.45, 1.6), (0.0, 1.5, 1.6), t, dur, 46)
        # ---------------- 3: pancakes taste like worry
        if key == (3, 0):
            kitchen(sc, t)
            j = seated(sc, jade, 0.0, 0.0, 1.55, 0.0, s=0.9, mood='flat' if t < 0.3 else 'sad', lid=0.2, arm=0.1,
                       arm2=0.15, hold=0.0, look=(0, -0.2))
            fork(sc, (0.2, 0.69, 0.95), 1.5)
            pancakes(sc, (0.0, 0.67, 1.0), 3, burnt=0.6, smoke=1.0, t=t)
            bub(sc, j, 'tastes like: worry', 0.15)
            return (sc,) + cam((0.15, 1.6, -0.6), (0.0, 1.45, 1.5), t, dur, 0.2, 0.004, 44)
        if key == (3, 1):
            kitchen(sc, t)
            pancakes(sc, (-1.2, 0.02, 0.2), 3, burnt=0.6, smoke=0.6, t=t)
            turned = t > 0.6
            d = pup(sc, (-0.55, 0.0, 0.25), 0.85, (0.9 if not turned else -0.9), t=t, look=((-0.4, -0.4) if not turned else (0.8, 0.2)),
                    lid=0.0 if not turned else 0.5)
            if turned:
                label(sc, (-0.55, 1.35, 0.2), 'no.', 0.17, kind='bubble')
            return (sc,) + cam((-0.6, 1.0, -1.9), (-0.8, 0.45, 0.3), t, dur, 0.2, 0.004, 44)
        # ---------------- 4: u ok?
        if key == (4, 0):
            kitchen(sc, t)
            o = otis(sc, (0.4, 0.0, 1.5), 0.95, 0.1, mood='smile', lid=0.25, arm=0.1, arm2=1.0, hold=0.8, look=(0, -0.45))
            hold_phone(sc, o, 1.3)
            if t > 0.3:
                bub(sc, o, 'u ok?', 0.1)
            return (sc,) + cam((0.55, 1.9, -0.9), (0.4, 1.6, 1.5), t, dur, 0.18, 0.004, 44)
        if key == (4, 1):
            jade_room(sc, t)
            j = seated(sc, jade, -0.3, 0.0, 1.4, 0.1, s=0.9, chair_on=False, seat=0.72, mood='flat', lid=0.45, arm=0.1,
                       arm2=1.0, hold=0.8, look=(0, -0.45))
            hold_phone(sc, j, 1.3, buzz=1.0)
            return (sc,) + cam((0.1, 1.9, -1.2), (-0.3, 1.45, 1.4), t, dur, 0.15, 0.004, 46)
        if key == (4, 2):
            two_rooms(sc, t)
            o = otis(sc, (-1.25, 0.0, 0.9), 0.85, -0.2, mood='smile', arm=0.1, arm2=1.0, hold=0.8, look=(0, -0.45))
            hold_phone(sc, o, 1.2)
            j = seated(sc, jade, 1.35, 0.0, 1.1, 0.2, s=0.85, chair_on=False, seat=0.72, mood='flat', lid=0.55, arm=0.1,
                       arm2=1.0, hold=0.8, look=(-0.9, 0.1))
            hold_phone(sc, j, 1.2, buzz=1.0)
            pup(sc, (-0.7, 0.0, 0.2), 0.6, 0.6, t=t)
            if t > 0.2:
                bub(sc, o, 'u ok?', 0.05)
            if t > 0.7:
                label(sc, (1.35, 2.35, 1.1), 'dad. i can hear you typing.', 0.17, kind='bubble')
            return (sc,) + cam((0.0, 2.2, -4.6), (0.0, 1.45, 1.0), t, dur, 0.12, 0.005, 46)
        # ---------------- 5: band camp, alone
        if key == (5, 0):
            yard(sc, t, 12, crowd_n=16)
            cx = OX - 0.9
            j = jade(sc, (OX - 0.5, 0.12, BACK_Z - 0.15), 0.9, 1.3, mood='smile', arm=0.1, arm2=1.0, hold=0.9, look=(0.5, 0),
                     walk=t * 6, swing=0.6)
            trumpet_case(sc, in_hand(j, -0.05, -0.15), 1.3, 1.2)
            otis(sc, (OX + 1.6, 0.0, YZ), 0.95, -0.3, mood='flat', arm=0.1, look=(-0.6, 0))
            return (sc,) + zoom_in(t, dur, (OX - 0.6, 2.2, -1.4), (OX - 0.3, 1.2, BACK_Z))
        if key == (5, 1):
            yard(sc, t, 12, crowd_n=10)
            o = otis(sc, (OX - 0.7, 0.0, YZ), 0.95, 0.15, mood='shock', arm=0.5, arm2=0.5, look=(0.5, 0.2))
            sweat(sc, o, t)
            return (sc,) + cam((OX - 0.6, 2.0, YZ - 3.2), (OX - 0.7, 1.75, YZ), t, dur, 0.25, 0.01, 44)
        # ---------------- 6: Rosa
        if key == (6, 0):
            diner_front(sc, t)
            r = rosa(sc, (1.3, 0.12, 4.35), 0.95, 0.0, mood='smile', arm=0.1, pose='wave', look=(0, 0.2))
            return (sc,) + zoom_in(t, dur, (1.3, 3.0, -1.4), (1.3, 1.6, 4.3))
        if key == (6, 1):
            diner(sc, t)
            V(sc, (0.0, 0.45, 1.75), (1.4, 0.9, 0.35), '#d62828', 'stripe', '#ffffff')         # booth
            V(sc, (0.0, 0.62, 1.0), (1.4, 0.08, 0.8), '#f4f2ec', 'clean')
            V(sc, (0.0, 0.3, 1.0), (0.1, 0.6, 0.1), '#b0b0b8', 'metal')
            c_ = seated(sc, noob, 0.0, 0.0, 1.45, 0.0, s=0.85, chair_on=False, seat=0.5, mood='smile', lid=0.9,
                        arm=0.25, arm2=0.25, look=(0, 0.2), skin='#f5cd8f', shirt='#ff8c1a', pants='#2b3f5c', hat='cap', hatcol='#3a6fb0', hair='#3b2414')
            waffle(sc, (0.0, 0.67, 0.95))
            rosa(sc, (1.2, 0.0, 1.55), 0.95, 0.6, mood='smile', arm=0.1, arm2=1.0, hold=0.6, look=(-0.6, -0.1))
            sparkle(sc, (0.0, 1.6, 1.3), t, 8, 0.6, 1.0)
            if t > 0.3:
                bub(sc, c_, 'tastes like: a hug', 0.12)
            return (sc,) + cam((0.7, 1.7, -1.3), (0.55, 1.3, 1.3), t, dur, 0.18, 0.005, 46)
        # ---------------- 7: seatbelt
        if key == (7, 0):
            diner(sc, t)
            r = rosa(sc, (0.4, 0.0, 2.75), 0.95, 0.0, mood='smile', arm=0.1, arm2=1.2 if t > 0.5 else 0.3, hold=0.9, look=(0, -0.3))
            o = otis(sc, (-0.85, 0.0, 1.3), 0.95, -1.2, mood='smile', arm=0.1, arm2=1.0, hold=0.9, look=(0.6, 0.2))
            ox_ = -0.5 + 0.8 * min(1, u * 1.5)
            omelet(sc, (ox_, 1.17, 2.0))
            return (sc,) + cam((-0.3, 1.9, -1.4), (-0.3, 1.55, 2.0), t, dur, 0.15, 0.005, 46)
        if key == (7, 1):
            diner(sc, t)
            r = rosa(sc, (0.2, 0.0, 2.75), 0.95, 0.0, mood='flat', lid=0.35, arm=0.1, arm2=1.1, hold=0.9, look=(0, 0), talk=speak(t))
            fork(sc, in_hand(r, 0.06, -0.12), 0.4)
            omelet(sc, (0.2, 1.17, 2.0))
            o = otis(sc, (-1.45, 0.0, 1.5), 0.95, -0.6, mood='sad', arm=0.1, look=(0.4, 0), pose='facepalm' if t > 0.4 else None)
            bub(sc, r, 'tastes like a seatbelt.', 0.12)
            return (sc,) + cam((0.0, 2.15, -0.2), (-0.2, 1.85, 2.4), t, dur, 0.2, 0.004, 46)
        # ---------------- 8: Jade's eggs (the turn)
        if key == (8, 0):
            kitchen(sc, t)
            o = seated(sc, otis, -0.25, 0.0, 1.55, 0.0, s=0.95, mood='flat', arm=0.1, arm2=0.2, look=(0.5, 0.1))
            j = jade(sc, (0.95, 0.0, 1.05), 0.9, 0.9, mood='smile', arm=0.1, arm2=1.0, hold=0.9, look=(-0.6, -0.3))
            ex = 0.55 - 0.8 * min(1, u * 1.4)
            eggs(sc, (ex, 0.67, 1.0))
            return (sc,) + cam((0.3, 1.8, -1.6), (0.1, 1.2, 1.3), t, dur, 0.15, 0.005, 46)
        if key == (8, 1):
            kitchen(sc, t)
            o = seated(sc, otis, -0.1, 0.0, 1.55, 0.0, s=0.95, mood='flat' if t < 0.9 else 'sad', lid=0.25 if t > 0.9 else 0.0,
                       arm=0.1, arm2=0.15, hold=0.0, look=(0, -0.1))
            fork(sc, (0.1, 0.69, 0.95), 1.5)
            eggs(sc, (-0.1, 0.67, 1.0))
            jade(sc, (1.25, 0.0, 2.1), 0.9, 0.35, mood='smile', lid=0.2, arm=0.3, arm2=0.3, look=(-0.6, 0.1))
            if t > 0.15:
                bub(sc, o, "tastes like: 'please trust me.'", 0.1)
            return (sc,) + cam((0.05, 1.75, -0.9), (-0.05, 1.6, 1.5), t, dur, 0.35, 0.003, 44)
        # ---------------- 9: keys + phone in the fridge (the choice)
        if key == (9, 0):
            yard(sc, t, 12, crowd_n=10, car_x=OX - 5.5, avoid=(1.4, 3.0, 7.5))
            o = otis(sc, (0.8, 0.0, 6.2), 0.95, -0.8, mood='sad', lid=0.2, arm=0.1, arm2=1.0, hold=1.0, look=(0.6, -0.1))
            kp = in_hand(o, 0.0, -0.12)
            keys(sc, kp, t)
            jade(sc, (2.05, 0.0, 6.2), 0.9, 0.8, mood='smile' if t > 0.5 else 'shock', arm=0.1,
                 arm2=0.9 if t > 0.5 else 0.1, hold=0.9, look=(-0.6, 0.0))
            pup(sc, (1.45, 0.0, 5.6), 0.65, 0.0, t=t, look=(0, 0.6))
            return (sc,) + cam((1.45, 3.4, 1.1), (1.4, 1.45, 6.2), t, dur, 0.05, 0.005, 52)
        if key == (9, 1):
            kitchen(sc, t, fridge_open=1.0)
            o = otis(sc, (1.75, 0.0, 1.35), 0.95, -0.9, mood='flat', lid=0.3, arm=0.1, arm2=1.1, hold=1.0, look=(0.5, -0.1))
            ph = in_hand(o, 0.05, -0.12)
            phone(sc, ph, -0.9, 1.3, 0.2)
            return (sc,) + cam((0.6, 1.9, -0.9), (1.9, 1.35, 1.8), t, dur, 0.18, 0.005, 46)
        # ---------------- 10: zero texts / spices
        if key == (10, 0):
            kitchen(sc, t)
            o = otis(sc, (1.15, 0.0, 1.2), 0.95, -0.9, mood='scared', arm=0.1, arm2=0.1, look=(0.7, 0.1))
            sweat(sc, o, t)
            pup(sc, (0.0, 0.0, 0.6), 0.65, -0.5, t=t, look=(0.6, 0.4))
            return (sc,) + cam((-0.6, 1.9, -1.4), (1.2, 1.5, 1.6), t, dur, 0.2, 0.006, 46)
        if key == (10, 1):
            kitchen(sc, t)
            o = otis(sc, (-1.2, 0.0, 2.0), 0.95, 1.0, mood='smile', lid=0.3, arm=0.1, arm2=1.6 + 0.25 * math.sin(t * 8), hold=0.6,
                     look=(-0.5, 0.4))
            return (sc,) + cam((-1.5, 2.0, 0.4), (-2.3, 1.75, 2.6), t, dur, 0.2, 0.004, 44)
        if key == (10, 2):
            kitchen(sc, t, rack_rev=True)
            o = otis(sc, (-1.55, 0.0, 1.85), 0.95, 0.2, mood='smug', arm=0.1, look=(0.1, 0.0), pose='shrug')
            pup(sc, (-0.6, 0.0, 1.2), 0.65, 0.3, t=t, look=(-0.5, 0.5), lid=0.5)
            return (sc,) + cam((-1.2, 2.0, -0.8), (-1.9, 1.75, 2.4), t, dur, 0.18, 0.004, 46)
        # ---------------- 11: Sunday, home
        if key == (11, 0):
            yard(sc, t, 20, crowd_n=14, car=False)
            cx = OX - 5.5 + 3.3 * (1 - (1 - min(1, u * 1.3)) ** 2)
            jade_car(sc, cx, LANES[1], t, 0.0, case=True)
            otis(sc, (OX + 0.9, 0.0, YZ), 0.95, 0.0, mood='smile', look=(-0.6, 0.0), pose='wave' if u > 0.5 else None)
            pup(sc, (OX + 0.1, 0.0 + abs(math.sin(t * 8)) * 0.15, YZ - 0.4), 0.65, 0.8, t=t, look=(-0.6, 0.3))
            return (sc,) + zoom_in(t, dur, (OX - 0.2, 2.4, -1.2), (OX - 0.2, 1.2, 3.8))
        if key == (11, 1):
            kitchen(sc, t)
            o = otis(sc, (-0.9, 0.0, 1.95), 0.95, -0.1, mood='smile', arm=0.1, arm2=1.0 + 0.4 * max(0, math.sin(t * 5)), hold=0.6,
                     look=(0.1, 0.3))
            spatula(sc, o)
            fy = 1.45 + 0.6 * abs(math.sin(t * 2.4))
            sc.cyl((-0.85, fy, 1.75), 0.15, 0.018, '#d9a05a', SMOOTH, round_=0.012, R=rotm(0, t * 6, 0))
            return (sc,) + cam((-0.5, 2.0, -0.9), (-0.85, 1.7, 1.9), t, dur, 0.18, 0.005, 46)
        # ---------------- 12: proud (the peak)
        if key == (12, 0):
            kitchen(sc, t)
            j = seated(sc, jade, 0.0, 0.0, 1.55, 0.0, s=0.9, mood='smile', lid=0.4 if t > 0.4 else 0.0, arm=0.1, arm2=0.15, hold=0.0,
                       look=(0, 0.1))
            fork(sc, (0.2, 0.69, 0.95), 1.5)
            pancakes(sc, (0.0, 0.67, 1.0), 3, burnt=0.4, t=t)
            trumpet_case(sc, (-0.7, 0.74, 0.8), 0.2, 1.1)
            sparkle(sc, (0.0, 1.9, 1.4), t, 8, 0.5, 1.0)
            if t > 0.15:
                bub(sc, j, 'tastes like: proud', 0.15)
            return (sc,) + cam((0.15, 1.65, -0.7), (0.0, 1.45, 1.5), t, dur, 0.2, 0.004, 44)
        if key == (12, 1):
            kitchen(sc, t)
            pancakes(sc, (-1.2, 0.02, 0.2), 2, burnt=0.6, t=t)
            d = pup(sc, (-0.6, 0.0, 0.25), 0.85, 0.9, t=t, look=(-0.5, -0.6), talk=0.5 * tk(t, 0, 10))
            sparkle(sc, (-0.6, 0.9, 0.2), t, 5, 0.4, 0.8)
            return (sc,) + cam((-0.5, 1.0, -1.9), (-0.85, 0.45, 0.3), t, dur, 0.2, 0.004, 44)
        if key == (12, 2):
            kitchen(sc, t)
            o = otis(sc, (-0.5, 0.0, 1.5), 0.95, -1.05, mood='smile', lid=0.6, arm=0.75, arm2=0.75, hold=1.1, look=(0.5, 0))
            jade(sc, (0.5, 0.0, 1.5), 0.9, 1.05, mood='smile', lid=0.6, arm=0.75, arm2=0.75, hold=1.1, look=(-0.5, 0))
            sparkle(sc, (0.0, 2.35, 1.3), t, 10, 0.7, 1.2)
            pup(sc, (1.2, 0.0, 0.8), 0.65, 0.5, t=t, look=(-0.6, 0.5))
            return (sc,) + cam((0.0, 1.85, -1.6), (0.0, 1.6, 1.5), t, dur, 0.3, 0.003, 44)
        # ---------------- 13: the fridge
        if key == (13, 0):
            kitchen(sc, t, fridge_open=min(1.0, u * 2.2))
            o = otis(sc, (1.7, 0.0, 1.25), 0.95, -0.7, mood='flat', arm=0.1, arm2=0.5 + 0.6 * min(1, u * 2), hold=0.8, look=(0.6, 0))
            return (sc,) + cam((0.4, 1.9, -1.0), (1.9, 1.35, 1.8), t, dur, 0.18, 0.005, 46)
        if key == (13, 1):
            kitchen(sc, t, fridge_open=1.0)
            o = otis(sc, (1.3, 0.0, 1.1), 0.95, -0.25, mood='shock', arm=0.1, arm2=1.0, hold=0.8, look=(0, -0.4))
            hold_phone(sc, o, 1.4, buzz=1.0)
            return (sc,) + cam((1.1, 1.95, -0.7), (1.3, 1.7, 1.1), t, dur, 0.22, 0.006, 44)
        # ---------------- 14: u ok? x40
        if key == (14, 0):
            kitchen(sc, t)
            sc.box((0.0, 1.5, 0.0), (0.55, 1.0, 0.05), '#1c1c22', PLASTIC, round_=0.12)        # big phone, full screen
            sc.box((0.0, 1.5, -0.052), (0.5, 0.93, 0.005), '#eef6ff', SMOOTH, round_=0.08)
            label(sc, (0.0, 2.3, -0.06), 'JADE', 0.12, (0.15, 0.15, 0.2))
            n = int(min(8, 2 + t * 9))
            for k in range(n):
                y = 2.05 - 0.21 * k
                sc.box((-0.12 + 0.04 * (k % 2), y, -0.06), (0.25, 0.08, 0.005), '#8e5bd6', SMOOTH, round_=0.05)
                label(sc, (-0.12 + 0.04 * (k % 2), y, -0.07), 'u ok?', 0.09, (1, 1, 1))
            label(sc, (0.3, 0.68, -0.07), '+32 more', 0.07, (0.4, 0.4, 0.45))
            return (sc,) + cam((0.0, 1.5, -2.6), (0.0, 1.5, 0.0), t, dur, 0.12, 0.004, 46)
        if key == (14, 1):
            kitchen(sc, t)
            o = otis(sc, (-0.45, 0.0, 1.35), 0.95, -0.25, mood='smile', lid=0.5, arm=0.1, arm2=1.0, hold=0.8, look=(0.4, 0),
                     talk=0.4 * tk(t, 0, 14))
            hold_phone(sc, o, 1.3)
            j = jade(sc, (0.85, 0.0, 1.85), 0.9, 0.3, mood='smug', arm=0.1, arm2=1.0, hold=0.8, look=(-0.5, 0))
            hold_phone(sc, j, 1.2)
            if t > 0.25:
                bub(sc, j, 'u ok?', 0.08)
            return (sc,) + cam((0.1, 1.85, -1.4), (0.2, 1.55, 1.5), t, dur, 0.15, 0.004, 46)
        raise ValueError(key)
    return b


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


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (1, 1): [('+1000 AURA', 0.5, 0.34, 0.3, 9, (0.78, 0.5, 1.0), 120, -0.06)],
    (2, 2): [('HEART', 0.72, 0.22, 0.3, 9, (1.0, 0.35, 0.5), 110, 0.1)],
    (3, 1): [('L', 0.75, 0.24, 0.6, 9, (1.0, 0.3, 0.3), 240, 0.12)],
    (4, 1): [('x40', 0.7, 0.22, 0.1, 9, (1.0, 0.85, 0.2), 170, 0.1)],
    (5, 1): [('COOKED', 0.5, 0.2, 0.15, 9, (1.0, 0.45, 0.2), 140, -0.06)],
    (9, 1): [('LOCKED IN', 0.5, 0.2, 0.3, 9, (0.3, 0.95, 0.5), 120, -0.05)],
    (10, 0): [('0 TEXTS', 0.5, 0.22, 0.1, 9, (0.6, 0.85, 1.0), 130, 0.05)],
    (12, 0): [('HEART', 0.75, 0.2, 0.4, 9, (1.0, 0.35, 0.5), 110, 0.1)],
    (13, 1): [('40 NEW', 0.5, 0.2, 0.15, 9, (1.0, 0.3, 0.3), 140, -0.06)],
}
TINT = {}
NIGHT = (0.42, 0.48, 0.82)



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
        a = music(total, sum(D[:12]) + shot_off(12, 2) - 0.1) * 0.9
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