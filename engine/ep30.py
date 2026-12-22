# STORY SPINE (episode 026, mood: SPOOKY)  -- category: NATURE / GEOGRAPHY (the lake gives everything back)
# RULE: in this town, every time the moon is full, the lake gives back everything anyone ever threw in it.
#   Ripples: phones come back at 2%; the mayor's old promises wash up in bottles ("LOWER TAXES (1998)"); the whole town
#   waits on the beach at midnight with flashlights; the mayor's old statue crawls out every single year.
# HERO: Coach Dana, 34, coach of the Minnows (a kids' swim team with zero wins). WANT: one win. FLAW: pride - at 19 she
#   came second at state, threw her silver medal in the lake and quit swimming; she tells the kids "second = first loser".
# STAKES: her team's love of swimming (and her own); she is turning them into her.
# MYSTERY / SPOOKY: midnight, fog, something big crawling out of the lake (the statue - a comic false scare), then her
#   medal floats in... followed by hundreds of red ribbons.
# THE TURN (lines 7-8): every ribbon is a Minnow's second-place ribbon - the kids threw them in because she said second
#   didn't count. The thing haunting the lake is her own line.
# THE CHOICE (10-12): unclaimed things sink for good at sunrise. She swims for the first time since 19, gathers the kids'
#   ribbons, and has no hand left for her medal: she lets the silver go (it costs her the thing she kept for 15 years).
# CHANGE: dawn - she hands the ribbons back; Saturday the Minnows come second and she screams loudest (shown, not said).
# PLANTS: (1) the silver medal (thrown in at 19) -> floats back -> she lets it go. (2) "second = first loser" -> the
#   ribbons -> she cheers for second. (3) the statue nobody wants -> the button.
# THEME (never said): second place you are proud of beats a first place you are scared to lose.
# SETUP/JOKE: 0 S, 1 J (2% / promises in bottles), 2 S(plant) + J (crashed out), 3 J (first loser), 4 S (spooky),
#   5 J (statue, nobody wants it), 6 S, 7 TURN, 8 TURN, 9 S (chat, stakes), 10 CHOICE, 11 S, 12 peak + held beat,
#   13 J/W (screamed loudest), 14 J button (callback to the statue).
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

OUT = 'ep30'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time the moon is full, the lake gives back what you threw in.',
         "Phones come back at two percent. The mayor's promises, in bottles.",
         'Coach Dana threw her silver medal in at 19. Crashed out. Quit.',
         'Now she coaches the Minnows. Zero wins. Second is "first loser."',
         'Full moon. Midnight. Fog. Something big crawled out.',
         "The mayor's old statue. Every year. Nobody wants it.",
         'Then her medal floated in. Then ribbons. Hundreds.',
         "Second place. Every one with a Minnow's name on it.",
         "They threw them in. Coach said second didn't count.",
         'Chat, unclaimed by sunrise? Gone for good.',
         "Dana hadn't swum since she was 19. She dove in.",
         'Two arms. Hundreds of ribbons. One medal. No room.',
         'She let the silver go.',
         'Saturday, the Minnows came second. Coach screamed loudest.',
         'Next full moon, only the statue came back. Nobody wants it.']
N = len(LINES)
SPLIT = {0: 8, 1: 5, 2: 5, 3: 6, 4: 3, 5: 3, 6: 4, 7: 4, 8: 5, 9: 3, 10: 6, 11: 4, 12: 4, 13: 4, 14: 7}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.45) * FPS) / FPS
PAUSE = {12: 1.0}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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




def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def pj(rng):
    c = PJ_COLS[rng.integers(len(PJ_COLS))]
    p = rperson(rng)
    p.update(shirt=c, pants=c, stripes='#ffffff', jacket=None)
    if p['hat'] == 'cap':
        p['hat'] = 'hair'
    return p



def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


# ---------------------------------------------------------------- night lighting (ep16 / ep18 / ep22 system)
class Glow(list):
    """a colour that ignores the night tint (lamps, lit windows, nightlights, phone screens)."""


LIGHT = {'kind': 'day'}
TINTS = {'day': (1, 1, 1), 'night': (0.32, 0.36, 0.68), 'dim': (0.42, 0.38, 0.74), 'dark': (0.28, 0.29, 0.58),
         'dusk': (0.9, 0.66, 0.66), 'dream': (0.98, 0.88, 1.05), 'cozy': (0.62, 0.48, 0.6)}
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


def beam(sc, p0, p1, r0=0.06, r1=0.6, a=0.28):
    if not hasattr(sc, 'beams'):
        sc.beams = []
    sc.beams.append((tuple(p0), tuple(p1), r0, r1, a))


def flick(t, k=0):
    v = 0.8 + 0.2 * math.sin(t * 23 + k * 2.1)
    if (t * 1.1 + k * 0.37) % 1.0 < 0.12:
        v *= 0.35
    return v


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


# ---------------------------------------------------------------- props
def flashlight(sc, h, tgt, on=0.0, a=0.3, r1=0.7):
    d = np.array(tgt, float) - np.array(h, float); d /= np.linalg.norm(d) + 1e-9
    p0 = np.array(h, float) + d * 0.12
    V(sc, tuple(np.array(h) + d * 0.05), (0.08, 0.08, 0.08), '#ffd23f', 'metal')
    if on > 0:
        V(sc, tuple(p0), (0.07, 0.07, 0.07), '#fff6d0', glow=True)
        beam(sc, p0, tgt, 0.05, r1, a * on)
        glow(sc, tuple(tgt), r1 * 0.9, (1.0, 0.95, 0.8), 0.22 * on)
    else:
        V(sc, tuple(p0), (0.07, 0.07, 0.07), '#3a3a40', 'metal')



def owl(sc, p, s=0.6, t=0.0, k=0, eyes=1.0):
    vc.bird(sc, p, s, 0.0, body='#8a6a4a', wing='#6b4e34', chest='#d8c4a0', beak='#f2a83a', t=t)
    bl = 1.0 if (t * 0.8 + k * 0.37) % 1.0 > 0.12 else 0.12
    for sx in (-0.07, 0.07):
        sc.ell((p[0] + sx * s * 1.3, p[1] + 0.63 * s, p[2] - 0.2 * s), (0.05 * s, 0.05 * s * bl * eyes, 0.02 * s),
               '#ffe066', yarn3d.EMIT)



def lamp_glows(sc, t):
    for x in (-13.0, -7.8, -2.6, 2.6, 7.8, 13.0):
        glow(sc, (x, 2.8, 3.7), 0.6, (1.0, 0.85, 0.5), 0.3 * flick(t, int(x)))
    for x in (-6.5, 6.5):
        glow(sc, (x, 2.8, -2.55), 0.6, (1.0, 0.85, 0.5), 0.3 * flick(t, int(x)))


def house_lights(sc, seed, on=1.0, xr=(-20, 20)):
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




# ---------------------------------------------------------------- night / dawn looks for this episode
TINTS['lake'] = (0.46, 0.5, 0.82)          # midnight at the lake: dark blue but readable
TINTS['dawn'] = (0.95, 0.72, 0.74)         # first light: pink-orange
_sky_night = bscene.sky


def _sky3(w, h, seed=1):
    kind = LIGHT['kind']
    if kind == 'lake':
        LIGHT['kind'] = 'night'
        try:
            return _sky_night(w, h, seed)
        finally:
            LIGHT['kind'] = 'lake'
    if kind != 'dawn':
        return _sky_night(w, h, seed)
    key = (w, h, 'dawn')
    if key in _skies:
        return _skies[key]
    y = np.linspace(0, 1, h)[:, None]
    top, mid, bot = np.array([120, 70, 60], float), np.array([150, 140, 220], float), np.array([150, 200, 255], float)
    img = np.where(y < 0.5, top * (1 - y / 0.5) + mid * (y / 0.5), mid * (1 - (y - 0.5) / 0.5) + bot * ((y - 0.5) / 0.5))
    img = np.ascontiguousarray(img[:, None, :].repeat(w, 1).reshape(h, w, 3))      # BGR
    _skies[key] = img
    return img


bscene.sky = _sky3

# ---------------------------------------------------------------- cast
MS = 0.66                                                   # Minnows (kids) scale
PJ_COLS = ['#9fc5e8', '#ffd6e0', '#c8f0c0', '#fff1a8', '#d9c7f0', '#ffcf9f']
DANA = dict(skin='#a8693f', shirt='#ffffff', jacket='#e8322b', pants='#1f2a44', hat='long', hair='#1a1410')
DANA_SWIM = dict(skin='#a8693f', shirt='#1f2a44', jacket=None, pants='#1f2a44', hat='long', hair='#1a1410')
DANA_YOUNG = dict(skin='#a8693f', shirt='#ffffff', jacket='#1f6fd6', pants='#1f6fd6', hat='long', hair='#1a1410')
MAYOR = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#1c1c22',
             hair='#9a9a9a')
STONE = '#9a9ca3'
KIDS = [dict(skin='#f2c9a8', shirt='#ff8c1a', pants='#1f2a44', hat='beanie', hatcol='#ff8c1a', hair='#6b4226', glasses=True),  # Pip
        dict(skin='#6e4429', shirt='#ff8c1a', pants='#1f2a44', hat='beanie', hatcol='#ff8c1a', hair='#111111'),
        dict(skin='#e9b98f', shirt='#ff8c1a', pants='#1f2a44', hat='beanie', hatcol='#ff8c1a', hair='#c94d1a'),
        dict(skin='#c98a5c', shirt='#ff8c1a', pants='#1f2a44', hat='beanie', hatcol='#ff8c1a', hair='#3b2414')]
KIDS_PJ = [dict(k, shirt=c, pants=c, stripes='#ffffff', hat='hair') for k, c in zip(KIDS, ('#9fc5e8', '#ffd6e0', '#c8f0c0', '#fff1a8'))]
NAMES = ['PIP', 'MO', 'RAE', 'JUN', 'OLA', 'KIT', 'BO', 'TESS']
RED = '#e8322b'


def ribbon(sc, p, s=1.0, yaw=0.0, tilt=0.0, k=0, name=False):
    """a red second-place rosette with two tails (what the Minnows threw in the lake)."""
    R = rotm(yaw, tilt, 0)
    sc.push(p, R, s)
    sc.cyl((0, 0, 0), 0.11, 0.012, RED, SMOOTH, round_=0.01, R=rotm(0, math.pi / 2, 0))
    sc.cyl((0, 0, -0.01), 0.06, 0.012, '#f4f1ea', SMOOTH, round_=0.008, R=rotm(0, math.pi / 2, 0))
    for sx in (-1, 1):
        sc.box((sx * 0.04, -0.15, 0.004), (0.03, 0.09, 0.006), RED, SMOOTH, round_=0.004, R=rotm(0, 0, sx * 0.25))
    if name:
        label(sc, (0, 0.0, -0.03), '2ND', 0.05, (0.55, 0.05, 0.05))
    sc.pop()


def medal(sc, p, s=1.0, t=0.0, shine=0.5, yaw=0.0):
    sc.cyl(p, 0.1 * s, 0.018 * s, '#d0d4dc', PLASTIC, round_=0.01 * s, R=rotm(yaw + 0.4 * math.sin(t * 2), math.pi / 2, 0))
    if shine > 0:
        glow(sc, p, 0.35 * s, (0.85, 0.9, 1.0), shine)


def neck_medal(sc, a, s, yaw, t=0.0):
    hd = np.array(a['head'])
    R = rotm(yaw, 0, 0)
    c = hd + R @ np.array([0, -0.72, -0.27]) * s
    for sx in (-1, 1):
        V(sc, tuple(hd + R @ np.array([sx * 0.09, -0.52, -0.25]) * s), (0.05 * s, 0.3 * s, 0.01), '#1f6fd6',
          R=R @ rotm(0, 0, sx * 0.35))
    medal(sc, tuple(c), 0.9 * s, t, 0.25)


def whistle(sc, a, s, yaw):
    hd = np.array(a['head'])
    R = rotm(yaw, 0, 0)
    V(sc, tuple(hd + R @ np.array([0.05, -0.75, -0.27]) * s), (0.08 * s, 0.06 * s, 0.05 * s), '#d4af37', 'metal', R=R)


def clipboard(sc, h, s=1.0, yaw=0.0):
    R = rotm(yaw, -0.5, 0)
    sc.box((h[0], h[1] + 0.12 * s, h[2] - 0.1 * s), (0.16 * s, 0.21 * s, 0.012 * s), '#8a5a33', SMOOTH, round_=0.01, R=R)
    sc.box((h[0], h[1] + 0.12 * s, h[2] - 0.115 * s), (0.13 * s, 0.17 * s, 0.004 * s), '#f4f1ea', SMOOTH, round_=0.004, R=R)


def dana(sc, pos, s=0.95, yaw=0.0, kit='coach', torch=None, torch_on=0.0, clip=False, medal_on=False, t=0.0, **kw):
    kk = dict({'coach': DANA, 'swim': DANA_SWIM, 'young': DANA_YOUNG}[kit]); kk.update(kw)
    if torch is not None:
        kk.setdefault('arm', 0.15); kk.setdefault('hold', 0.55)
    a = noob(sc, pos, s, yaw, **kk)
    if kit == 'coach':
        whistle(sc, a, s, yaw)
    if torch is not None:
        flashlight(sc, a['hand-1'], torch, on=torch_on)
    if clip:
        clipboard(sc, a['hand1'], s, yaw)
    if medal_on:
        neck_medal(sc, a, s, yaw, t)
    return a


def minnow(sc, pos, k, s=MS, yaw=0.0, pjs=False, rib=False, t=0.0, **kw):
    kk = dict((KIDS_PJ if pjs else KIDS)[k % 4]); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    if rib:
        hd = np.array(a['head']); R = rotm(yaw, 0, 0)
        ribbon(sc, tuple(hd + R @ np.array([0.12, -0.75, -0.29]) * s), 0.8 * s, yaw)
    return a


def statue(sc, pos, s=1.0, yaw=0.0, rise=1.0, walk=0.0, t=0.0):
    """the mayor's old stone statue (the town keeps throwing it in the lake; it keeps coming back)."""
    x, y, z = pos
    y = y - (1 - rise) * 2.6 * s
    a = noob(sc, (x, y, z), s, yaw, skin=STONE, shirt=STONE, jacket='#8a8c93', pants='#8a8c93', hat='tophat', hatcol='#86888f',
             hair=STONE, shoes='#7a7c83', mood='smug', lid=0.0, pose='point' if walk == 0 else None, walk=walk,
             swing=0.8 if walk else 0.0, look=(0, 0.1))
    R = rotm(yaw, 0, 0)
    P = np.array((x, y, z))
    for k, (dx, dy) in enumerate(((-0.25, 1.4), (0.2, 1.0), (0.05, 0.4), (-0.1, 2.25), (0.3, 1.7))):     # moss + weeds
        V(sc, tuple(P + R @ np.array([dx, dy, -0.24]) * s), (0.16 * s, 0.1 * s, 0.02), ['#4f7a2a', '#3f6a24'][k % 2], 'fur')
    for k, dx in enumerate((-0.18, 0.12, 0.32)):
        V(sc, tuple(P + R @ np.array([dx, 2.3 - 0.25 * k, -0.26]) * s), (0.04 * s, 0.4 * s, 0.015), '#2f6a2a',
          R=R @ rotm(0, 0, 0.15 * math.sin(t * 2 + k)))
    return a


def mayor(sc, pos, s=0.92, yaw=0.0, **kw):
    kk = dict(MAYOR); kk.update(kw)
    return noob(sc, pos, s, yaw, **kk)


# ---------------------------------------------------------------- lake set
WATER, SAND = '#1f5a96', '#d9c48a'
SHORE = -0.6


def pier(sc, x=3.0, z0=-1.2, z1=6.5):
    V(sc, (x, 0.36, (z0 + z1) / 2), (1.5, 0.08, z1 - z0), '#8a6a4a', 'plank')
    for z in np.arange(z0 + 0.3, z1, 1.4):
        for sx in (-0.7, 0.7):
            V(sc, (x + sx, 0.15, z), (0.14, 0.5, 0.14), '#5a3a20', 'plank')


def bobbing(sc, t, xs, seed=0, z0=0.4, z1=3.0):
    """returned junk drifting ashore: boots, bottles with promises, phones, rubber ducks."""
    rng = np.random.default_rng(seed)
    for k, x in enumerate(xs):
        z = rng.uniform(z0, z1) - 0.25 * ((t * 0.3 + k * 0.17) % 1.0)
        y = 0.07 + 0.025 * math.sin(t * 2.2 + k)
        kind = k % 4
        if kind == 0:                                                   # bottle with a scroll
            sc.cyl((x, y + 0.04, z), 0.07, 0.17, '#7fc9a0', SMOOTH, round_=0.03, R=rotm(0.6 * k, 0, math.pi / 2 - 0.2))
            V(sc, (x, y + 0.05, z), (0.12, 0.06, 0.06), '#f4e8c8')
        elif kind == 1:                                                 # rubber duck
            vc.duck(sc, (x, y - 0.03, z), 0.35, 0.5 * math.sin(k), body='#ffd23f', bill='#ff8c1a', t=t)
        elif kind == 2:                                                 # boot
            V(sc, (x, y + 0.08, z), (0.16, 0.26, 0.16), '#3a2a20', 'plain')
            V(sc, (x + 0.08, y, z), (0.3, 0.1, 0.16), '#3a2a20', 'plain')
        else:                                                           # phone, screen glowing at 2%
            sc.box((x, y + 0.01, z), (0.08, 0.012, 0.14), '#1c1c22', PLASTIC, round_=0.01, R=rotm(0.5 * k, 0, 0))
            sc.box((x, y + 0.024, z), (0.065, 0.003, 0.12), '#9fe3ff', yarn3d.EMIT, round_=0.006, R=rotm(0.5 * k, 0, 0))


def ribbons_on_water(sc, t, n=60, xr=(-6, 8), zr=(0.2, 9), seed=5, sink=0.0, drift=1.0):
    rng = np.random.default_rng(seed)
    for k in range(n):
        x, z, ph = rng.uniform(*xr), rng.uniform(*zr), rng.uniform(0, 6)
        z -= drift * 0.3 * t
        sk = min(1.0, max(0.0, sink * 1.6 - rng.uniform(0, 0.6)))
        y = 0.075 + 0.02 * math.sin(t * 2 + ph) - 0.12 * sk
        ribbon(sc, (x, y, z), 0.9, ph, -math.pi / 2 + 0.25 * math.sin(t + ph), k)


def lake(sc, t, seed=0, junk=True, crowd_on=False, moon=True, lamps=True):
    island(sc, '#2f7a2a')
    sc.box((0, 0.02, 9.0), (16.6, 0.03, 9.6), WATER, SMOOTH, round_=0.0)                       # the lake
    sc.box((0, 0.018, SHORE - 1.1), (16.6, 0.02, 1.1), SAND, SMOOTH, round_=0.0)               # beach
    sc.box((0, 0.06, 19.0), (16.6, 0.06, 0.9), '#2f7a2a', SMOOTH, round_=0.0)                   # far bank
    for k, x in enumerate(np.arange(-15, 16, 2.6)):
        vtree(sc, x + 0.6 * math.sin(k * 3.1), 19.2, 1.5, k)
    if moon:                                                                                  # moon path on the water
        for k in range(14):
            z = 3.0 + k * 1.1
            w = 0.5 + 0.05 * k
            V(sc, (4.5 + 0.2 * math.sin(t * 1.5 + k), 0.053, z), (w * (0.7 + 0.3 * math.sin(t * 2 + k * 1.7)), 0.004, 0.18),
              '#cfe0ff', glow=True)
    pier(sc)
    for k, x in enumerate((-6.5, -4.8, 6.2, 7.8, -9.0, 9.5)):                                  # reeds
        for j in range(4):
            V(sc, (x + 0.15 * j, 0.45, SHORE + 0.1 + 0.08 * (j % 2)), (0.05, 0.9 + 0.15 * (j % 2), 0.05), '#4f7a2a',
              R=rotm(0, 0, 0.1 * math.sin(t * 1.4 + j + k)))
            V(sc, (x + 0.15 * j, 0.95 + 0.15 * (j % 2), SHORE + 0.1 + 0.08 * (j % 2)), (0.08, 0.2, 0.08), '#6b4226')
    sc.push((-3.4, 0, -2.4), None, 1.0)                                                       # sign
    V(sc, (0, 0.6, 0), (0.1, 1.2, 0.1), '#5a3a20', 'plank')
    sc.pop()
    signboard(sc, (-3.4, 1.35, -2.45), 0.75, 0.3, '#2f5a3a', 'MOON LAKE', (1, 0.95, 0.8), 0.22)
    signboard(sc, (-3.4, 0.9, -2.45), 0.6, 0.12, '#f4f1ea', 'NO DUMPING', (0.7, 0.1, 0.1), 0.13)
    if lamps:
        for x in (-7.5, 8.5):
            street_lamp(sc, x, -3.0)
            glow(sc, (x, 2.8, -3.0), 0.8, (1, 0.85, 0.5), 0.35 * flick(t, int(x)))
    if junk:
        bobbing(sc, t, (-4.2, -2.7, -1.5, -0.3, 0.9, 1.6, 5.2, 6.4, -5.5, 7.1), seed)


def torch_crowd(sc, t, seed, spots, yaw=None, look=(0, 0), mood=None, torches=True, pjs=True, react=None, s=0.86):
    """townspeople on the beach at midnight with flashlights (half of them in pajamas)."""
    rng = np.random.default_rng(seed)
    for k, (x, z) in enumerate(spots):
        p = pj(rng) if (pjs and k % 2 == 0) else rperson(rng)
        yy = yaw if yaw is not None else math.pi + 0.3 * math.sin(k * 2.1)
        m = mood or ['flat', 'smile', 'shock'][k % 3]
        kw = dict(mood=m, look=(0.3 * math.sin(t * 0.8 + k), 0.1), arm=0.1, lid=0.0)
        if react == 'shrug':
            kw['pose'] = 'shrug'
        elif react == 'point' and k % 2:
            kw['pose'] = 'point'
        elif react == 'scared':
            kw.update(mood='shock', arm=0.5, arm2=0.5, hold=0.3)
        a = noob(sc, (x, 0.04, z), s, yy, **kw, **p)
        if torches and react not in ('shrug',):
            d = np.array([math.sin(yy + math.pi), 0, -math.cos(yy + math.pi)]) if False else None
            fwd = rotm(yy, 0, 0) @ np.array([0, 0, -1.0])
            tgt = np.array(a['hand-1']) + fwd * 3.0 + np.array([0, -0.9, 0])
            flashlight(sc, a['hand-1'], tuple(tgt), on=0.8, a=0.18, r1=0.5)
        if k % 4 == 1:
            vc.dog(sc, (x + 0.6, 0.04, z - 0.2), 0.5, yy, fur=['#c98a4b', '#f2f2f2', '#3b2a20'][k % 3], t=t * 2,
                   talk=tk(t, k, 7) * (react == 'scared'))


# ---------------------------------------------------------------- pool set
def pool(sc, t, score='MINNOWS  0 W', banner=True, swimmers=0, race=0.0):
    room(sc, '#d8e8f0', '#e8eef2', w=6.5, d=7.5)
    sc.box((0, 4.6, 0), (6.6, 0.05, 8), '#c8d8e0', SMOOTH, round_=0.0)                        # ceiling
    for x in (-3.5, 0, 3.5):
        V(sc, (x, 4.5, 2.5), (0.3, 0.06, 9.0), '#fff6d8', glow=True)
    sc.box((0, 0.01, 3.4), (5.0, 0.03, 3.2), '#3fb6e8', SMOOTH, round_=0.0)                    # water
    for z in (0.2, 6.6):
        sc.box((0, 0.05, z), (5.0, 0.05, 0.12), '#f4f1ea', SMOOTH, round_=0.01)               # pool edges
    for k, z in enumerate((1.4, 2.7, 4.0, 5.3)):                                               # lane ropes
        for j in range(26):
            x = -4.8 + j * 0.38
            sc.ell((x, 0.06, z), (0.09, 0.06, 0.06), ['#e8322b', '#ffffff', '#1f6fd6'][(j // 3 + k) % 3], PLASTIC)
    if banner:
        signboard(sc, (-2.2, 3.4, 7.35), 2.2, 0.36, '#ff8c1a', 'MINNOWS SWIM CLUB', (1, 1, 1), 0.36)
    V(sc, (3.4, 3.3, 7.3), (2.8, 1.3, 0.12), '#1c1c22', 'clean')                                # scoreboard
    label(sc, (3.4, 3.45, 7.2), score, 0.3, (1.0, 0.85, 0.2))
    for x in (-5.6, 5.6):                                                                       # flags
        for j in range(5):
            V(sc, (x * 0.85 + (j - 2) * 0.5, 3.9, 3.4), (0.3, 0.3, 0.02), ['#e8322b', '#ffd23f', '#1f6fd6', '#2ecc71', '#ff8fd1'][j],
              R=rotm(0, 0, math.pi / 4))
    for k in range(swimmers):                                                                  # kids racing (heads + arms)
        z = 0.75 + 1.3 * k
        x = 3.8 - race * (6.5 + 0.6 * math.sin(k * 2.2)) if race else -1 + 1.5 * k
        x = max(x, -4.3)
        noob(sc, (x, -1.55 * MS, z), MS, math.pi / 2, arm=2.6 * abs(math.sin(t * 5 + k)), arm2=2.6 * abs(math.cos(t * 5 + k)),
             mood='angry', lid=0.4, **dict(KIDS[k % 4], hatcol=['#ff8c1a', '#1f6fd6', '#2ecc71', '#ff8fd1'][k % 4]))
        sc.ell((x + 0.3, 0.06, z), (0.4, 0.03, 0.25), '#ffffff', SMOOTH)


def bleachers(sc, t, seed, x0=-6.0, cheer=False, n=6):
    rng = np.random.default_rng(seed)
    for j in range(2):
        V(sc, (x0 + 0.5 + j * 0.0, 0.25 + 0.45 * j, -0.2 + 0.0), (0.1, 0.1, 0.1), '#888888')
    for k in range(n):
        p = rperson(rng)
        z = -0.8 + 1.3 * k
        kw = laugh(t, k) if cheer else dict(mood='smile', arm=0.1, look=(0.5, 0))
        if cheer:
            kw = dict(mood='shock', pose='cheer', look=(0.4, 0.2))
        noob(sc, (x0 + 0.9 * (k % 2), 0.0, z), 0.82, (-1 if x0 < 0 else 1) * -math.pi / 2 * 0.7, **kw, **p)


def podium_set(sc, t):
    pool(sc, t, score='STATE  2009', banner=False)
    signboard(sc, (-2.2, 3.4, 7.35), 2.2, 0.36, '#1f6fd6', 'STATE FINALS 2009', (1, 1, 1), 0.36)
    for x, h, n in ((0, 0.55, '1'), (-1.3, 0.38, '2'), (1.3, 0.26, '3')):
        V(sc, (x, h / 2, -0.4), (1.2, h, 0.9), '#f4f1ea', 'clean')
        label(sc, (x, h * 0.55, -0.86), n, 0.25, (0.2, 0.3, 0.6))


def build_ribbon_cluster(sc, p, t, n=9, r=0.32, s=0.9):
    for k in range(n):
        a = k / n * 2 * math.pi
        ribbon(sc, (p[0] + r * math.cos(a) * (0.6 + 0.4 * (k % 2)), p[1] + 0.12 * math.sin(a * 2 + t), p[2] + 0.12 * math.sin(a)),
               s, a, -0.3 + 0.2 * math.sin(t * 2 + k), k)


def splash(sc, p, u, s=1.0):
    if u <= 0:
        return
    for k in range(10):
        a = k / 10 * 2 * math.pi
        r = 0.2 + 0.6 * u
        h = 0.5 * math.sin(math.pi * min(1, u)) * (0.6 + 0.4 * (k % 2))
        sc.ell((p[0] + r * math.cos(a) * s, 0.06 + h * s, p[2] + r * math.sin(a) * s), (0.1 * s, 0.14 * s, 0.1 * s), '#eaf6ff', SMOOTH)
    sc.ell((p[0], 0.055, p[2]), (0.9 * u * s + 0.2, 0.01, 0.6 * u * s + 0.15), '#eaf6ff', SMOOTH)


# ---------------------------------------------------------------- shots
KIND = {}
for _k in [(0, 0), (0, 1), (1, 0), (1, 1), (2, 1), (4, 0), (4, 1), (5, 0), (5, 1), (6, 0), (6, 1), (7, 0), (7, 1), (8, 1),
           (14, 0), (14, 1)]:
    KIND[_k] = 'lake'
for _k in [(9, 0), (9, 1), (10, 0), (10, 1), (11, 0), (11, 1), (12, 0), (12, 1)]:
    KIND[_k] = 'dawn'
KIND[(2, 0)] = 'dream'
KIND[(8, 0)] = 'dream'
FOG = {(4, 0): 0.6, (4, 1): 0.8, (5, 0): 0.5, (0, 1): 0.35, (6, 1): 0.4, (14, 0): 0.6, (9, 1): 0.3, (1, 1): 0.3, (7, 1): 0.3}
DIST = {(0, 0): 1.15, (4, 0): 1.15, (9, 1): 1.0, (10, 1): 1.0, (13, 0): 1.25, (2, 1): 1.45, (6, 1): 1.25, (9, 0): 1.25, (12, 1): 1.8}


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.55)

    def b(t):
        LIGHT['kind'] = KIND.get((i, part), 'day')
        sc, c, g, fov = inner(t)
        mark_glow(sc)
        c, g = np.array(c, float), np.array(g, float)
        return sc, tuple(g + (c - g) * F), tuple(g), fov
    return b


def wt_local(i, w, off):
    return WT[i][w][1] - off


def _build(i, part, dur, off):
    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        sc = Scene(); sc.labels = []; sc.glows = []; sc.beams = []; u = t / max(dur, 0.1)
        sc.fog = FOG.get((i, part), 0.0)
        # ---------------- 0: the rule
        if i == 0 and part == 0:            # island at night -> the beach: the town waits with flashlights
            lake(sc, t, 0)
            torch_crowd(sc, t, 1, [(-5.2, -1.6), (-3.6, -1.9), (-1.9, -1.4), (1.2, -1.6), (5.0, -1.5), (6.6, -1.9)])
            torch_crowd(sc, t, 2, [(-0.4, -2.6), (0.9, -2.9)], yaw=0.3, mood='smile', torches=False)
            return (sc,) + zoom_in(t, dur, (0.3, 2.6, -7.2), (0.4, 1.0, -1.0), start_c=(-6, 40, -30), start_g=(0, 0, 5))
        if i == 0 and part == 1:            # the lake gives stuff back: junk bobbing to the beach, a dog sniffs a boot
            lake(sc, t, 3)
            vc.dog(sc, (-0.6, 0.04, -1.0), 0.75, 0.4, fur='#c98a4b', t=t, look=(0.3, -0.6), talk=0.3 * tk(t, 0, 5))
            rng = np.random.default_rng(4)
            noob(sc, (1.0, 0.04, -1.3), 0.86, -0.4, mood='shock', lid=0.0, look=(-0.3, -0.5), arm=0.1, arm2=0.9, hold=0.4, **pj(rng))
            V(sc, (0.2, 0.12, -0.75), (0.16, 0.26, 0.16), '#3a2a20')
            V(sc, (0.28, 0.04, -0.75), (0.3, 0.1, 0.16), '#3a2a20')
            return (sc,) + cam((0.4, 1.7, -4.6), (0.3, 0.6, 0.4), t, dur, 0.18, 0.004, 50)
        # ---------------- 1: phones at 2%, the mayor's promises in bottles
        if i == 1 and part == 0:
            lake(sc, t, 5, junk=False)
            rng = np.random.default_rng(6)
            a = noob(sc, (0.0, 0.04, -1.3), 0.9, 0.0, mood='flat', lid=0.35, arm=0.1, arm2=1.0, hold=0.75, look=(0, -0.4),
                     **rperson(rng))
            h = a['hand1']
            sc.box((h[0], h[1] + 0.12, h[2] - 0.12), (0.07, 0.13, 0.012), '#1c1c22', PLASTIC, round_=0.015, R=rotm(0, -0.9, 0))
            sc.box((h[0], h[1] + 0.12, h[2] - 0.135), (0.06, 0.115, 0.003), '#9fe3ff', yarn3d.EMIT, round_=0.008, R=rotm(0, -0.9, 0))
            V(sc, (h[0] + 0.05, h[1] + 0.3, h[2] - 0.2), (0.06, 0.12, 0.06), '#eaf6ff')                         # drip
            noob(sc, (-1.6, 0.04, -0.6), 0.86, 0.3, mood='smile', look=(0.6, 0), arm=0.1, **rperson(rng))
            vc.cat(sc, (1.4, 0.04, -1.2), 0.6, -0.5, fur='#555555', t=t, look=(-0.5, 0.2))
            return (sc,) + cam((0.2, 2.1, -3.6), (0.0, 1.9, -1.3), t, dur, 0.2, 0.004, 48)
        if i == 1 and part == 1:
            lake(sc, t, 7, junk=False)
            a = mayor(sc, (0.3, 0.04, -1.2), 0.92, -0.2, mood='shock', lid=0.0, look=(0.3, -0.4), arm=0.1, arm2=0.8, hold=0.6)
            h = a['hand1']
            sc.cyl((h[0], h[1] + 0.05, h[2] - 0.12), 0.07, 0.17, '#7fc9a0', SMOOTH, round_=0.03, R=rotm(0, 0, math.pi / 2))
            V(sc, (h[0], h[1] + 0.06, h[2] - 0.12), (0.12, 0.06, 0.06), '#f4e8c8')
            for k, x in enumerate((-1.4, -0.9, 1.3, 1.8, 2.4, -2.0)):                                            # bottles everywhere
                sc.cyl((x, 0.08 + 0.02 * math.sin(t * 2 + k), -0.3 + 0.5 * (k % 3)), 0.07, 0.17, '#7fc9a0', SMOOTH, round_=0.03,
                       R=rotm(0.7 * k, 0, math.pi / 2))
            label(sc, (0.3, 2.9, -1.2), 'LOWER TAXES (1998)', 0.14, kind='bubble')
            return (sc,) + cam((0.9, 2.2, -4.4), (0.3, 1.6, -1.2), t, dur, 0.18, 0.004, 48)
        # ---------------- 2: the silver medal (flashback) -> thrown in the lake
        if i == 2 and part == 0:            # STATE FINALS 2009: young Dana on the second step, not happy
            podium_set(sc, t)
            rng = np.random.default_rng(8)
            noob(sc, (0.0, 0.55, -0.4), 0.9, 0.0, mood='smile', pose='cheer', **rperson(rng))
            a = dana(sc, (-1.3, 0.38, -0.4), 0.9, 0.15, kit='young', medal_on=True, t=t, mood='angry', look=(0.4, 0.1), arm=0.1)
            noob(sc, (1.3, 0.26, -0.4), 0.9, -0.15, mood='smile', pose='wave', **rperson(rng))
            bleachers(sc, t, 9, cheer=True, n=4)
            return (sc,) + cam((-1.0, 2.0, -3.4), (-1.1, 1.9, -0.4), t, dur, 0.2, 0.004, 46)
        if i == 2 and part == 1:            # that night: she throws it in
            lake(sc, t, 10, junk=False, lamps=False)
            k = ease(u / 0.55)
            a = dana(sc, (3.0, 0.4, 4.6), 0.9, yaw_to(3.0, 4.6, 6.5, 6.2), kit='young', mood='angry', lid=0.2,
                     arm=0.1, arm2=0.6 + 2.2 * k, look=(0, 0.2))
            if u > 0.35:
                q = (3.0 + 2.2 * ease((u - 0.35) / 0.6) * 0.4, 2.3 + 1.6 * math.sin(math.pi * min(1, (u - 0.35) / 0.55)) - 2.0 * max(0, (u - 0.75)),
                     5.4 + 3.0 * ease((u - 0.35) / 0.6))
                if q[1] > 0.05:
                    medal(sc, q, 1.2, t * 4, 0.5)
                splash(sc, (3.9, 0, 8.4), (u - 0.82) / 0.18, 0.8)
            return (sc,) + cam((6.0, 2.0, 3.6), (3.3, 1.8, 5.0), t, dur, 0.12, 0.004, 50)
        # ---------------- 3: coach of the Minnows (zero wins)
        if i == 3 and part == 0:
            pool(sc, t, swimmers=0)
            bleachers(sc, t, 11, n=5)
            a = dana(sc, (-0.9, 0.0, -0.9), 0.95, 0.35, clip=True, mood='flat', arm=0.1, arm2=1.1, hold=0.5, look=(0.5, 0.1))
            for k, x in enumerate((0.6, 1.6, 2.6)):
                minnow(sc, (x, 0.0, -0.5), k, yaw=-0.25, mood='sad', look=(-0.4, -0.3), arm=0.05, lid=0.3)
            V(sc, (1.6, 0.25, -0.2), (3.0, 0.5, 0.5), '#ff8c1a', 'plank')                                       # bench
            return (sc,) + cam((0.4, 1.9, -4.8), (0.6, 1.3, -0.7), t, dur, 0.16, 0.004, 50)
        if i == 3 and part == 1:
            pool(sc, t, swimmers=0)
            a = dana(sc, (-0.2, 0.0, -0.9), 0.95, 0.2, clip=True, mood='angry', talk=speak(t), pose='point', look=(0.4, 0))
            minnow(sc, (1.3, 0.0, -0.6), 0, yaw=-0.5, mood='sad', look=(-0.5, -0.2), lid=0.25)
            label(sc, (-0.2, 3.0, -0.9), 'second = first loser.', 0.15, kind='bubble')
            return (sc,) + cam((0.6, 2.0, -3.4), (0.4, 1.8, -0.8), t, dur, 0.2, 0.004, 48)
        # ---------------- 4: full moon, midnight, fog, something big
        if i == 4 and part == 0:
            lake(sc, t, 12)
            torch_crowd(sc, t, 13, [(-4.6, -1.5), (-2.9, -1.8), (-1.3, -1.5), (1.8, -1.6), (3.5, -1.9), (5.2, -1.6)])
            dana(sc, (0.3, 0.04, -1.9), 0.95, math.pi - 0.2, torch=(0.6, 0.06, 2.5), torch_on=1.0, mood='flat')
            return (sc,) + zoom_in(t, dur, (0.6, 2.0, -6.0), (0.5, 1.4, -0.5), start_c=(10, 18, -20), start_g=(0, 0, 4))
        if i == 4 and part == 1:            # a dark shape rises out of the fog
            lake(sc, t, 14, junk=False)
            statue(sc, (0.8, 0.0, 4.5), 1.3, 0.0, rise=0.25 + 0.55 * ease(u), t=t)
            torch_crowd(sc, t, 15, [(2.6, -1.3)], yaw=math.pi + 0.6, react='scared')
            dana(sc, (-1.3, 0.04, -1.2), 0.95, math.pi - 0.6, torch=(0.8, 1.0, 4.5), torch_on=1.0, mood='shock', look=(-0.6, 0.2))
            label(sc, (2.4, 2.9, -1.3), 'did you hear that?', 0.14, kind='bubble')
            return (sc,) + cam((0.4, 1.9, -4.6), (0.7, 1.6, 2.5), t, dur, 0.18, 0.006, 50)
        # ---------------- 5: it's the mayor's old statue. every year.
        if i == 5 and part == 0:
            lake(sc, t, 16, junk=False)
            statue(sc, (0.3, 0.0, 0.9), 1.15, 0.2, rise=1.0, walk=t * 3.0, t=t)
            for x in (-1.6, 2.2):
                beam(sc, (x, 1.5, -2.5), (0.3, 1.6, 0.9), 0.05, 0.7, 0.22)
            glow(sc, (0.3, 1.8, 0.7), 0.9, (1, 0.95, 0.8), 0.2)
            return (sc,) + cam((-0.2, 1.7, -3.0), (0.3, 1.7, 0.9), t, dur, 0.15, 0.004, 50)
        if i == 5 and part == 1:
            lake(sc, t, 17, junk=False)
            mayor(sc, (-0.3, 0.04, -1.3), 0.92, 0.3, pose='facepalm', mood='flat')
            torch_crowd(sc, t, 18, [(1.2, -1.2), (-1.9, -0.8), (2.6, -0.7)], yaw=-0.2, react='shrug', mood='flat')
            statue(sc, (0.9, 0.0, 2.6), 1.15, -0.4, rise=1.0, walk=t * 3.0, t=t)
            label(sc, (1.2, 2.8, -1.2), 'not again.', 0.14, kind='bubble')
            return (sc,) + cam((0.4, 2.0, -4.8), (0.4, 1.5, -0.6), t, dur, 0.15, 0.004, 50)
        # ---------------- 6: her medal floats in. then ribbons. hundreds.
        if i == 6 and part == 0:
            lake(sc, t, 19, junk=False)
            k = ease(u / 0.8)
            medal(sc, (0.2, 0.08 + 0.02 * math.sin(t * 2), 0.6 - 1.0 * k), 1.1, t, 0.55)
            dana(sc, (0.1, 0.04, -1.1), 0.95, 0.0, torch=(0.2, 0.05, -0.1), torch_on=1.0, mood='shock', look=(0, -0.7))
            return (sc,) + cam((0.6, 1.6, -3.6), (0.2, 0.85, -0.6), t, dur, 0.2, 0.004, 48)
        if i == 6 and part == 1:            # wide: the water fills with red ribbons
            lake(sc, t, 20, junk=False)
            ribbons_on_water(sc, t, n=90, xr=(-6, 7), zr=(0.0, 8), seed=21)
            torch_crowd(sc, t, 22, [(-3.4, -1.4), (-1.6, -1.9), (2.4, -1.6), (4.2, -1.3)], yaw=math.pi, react='point')
            dana(sc, (-0.9, 0.04, -1.4), 0.95, math.pi - 0.7, torch=(0.6, 0.05, 2.0), torch_on=1.0, mood='shock', look=(-0.5, 0))
            return (sc,) + swoop((0.0, 2.4, -4.4), (0.6, 3.4, -4.8), (0.3, 0.6, 2.0), (0.4, 0.3, 3.0), t, dur, 52, 0.004)
        # ---------------- 7: second place, every one with a Minnow's name
        if i == 7 and part == 0:
            lake(sc, t, 23, junk=False)
            a = dana(sc, (0.0, 0.04, -1.2), 0.95, 0.0, mood='shock', arm=0.1, arm2=1.0, hold=0.85, look=(0.1, -0.5))
            h = a['hand1']
            ribbon(sc, (h[0], h[1] + 0.2, h[2] - 0.15), 1.5, 0.0, 0.3, 0, name=True)
            glow(sc, (h[0], h[1] + 0.2, h[2] - 0.3), 0.4, (1, 0.9, 0.8), 0.2)
            ribbons_on_water(sc, t, n=30, xr=(-3, 3), zr=(0.0, 3), seed=24)
            return (sc,) + cam((0.4, 2.1, -2.9), (0.15, 1.75, -1.2), t, dur, 0.18, 0.003, 46)
        if i == 7 and part == 1:            # the beach covered in ribbons, names on them
            lake(sc, t, 25, junk=False)
            for k in range(8):
                x = -1.6 + (k % 4) * 1.05; z = -1.0 + 0.55 * (k // 4)
                ribbon(sc, (x, 0.06, z), 1.6, 0.0, -math.pi / 2 + 0.6, k)
                label(sc, (x, 0.09, z - 0.22), NAMES[k], 0.12, (1, 1, 1))
            dana(sc, (0.0, 0.04, 0.5), 0.95, 0.0, torch=(-0.4, 0.05, -0.6), torch_on=1.0, mood='sad', look=(0, -0.6))
            return (sc,) + cam((0.0, 2.6, -2.6), (0.0, 0.9, -0.1), t, dur, 0.15, 0.003, 50)
        # ---------------- 8: they threw them in. coach said second didn't count.
        if i == 8 and part == 0:            # flashback: the kids on the pier, throwing their ribbons in
            lake(sc, t, 26, junk=False, moon=False, lamps=False)
            for k, x in enumerate((2.5, 3.5)):
                a = minnow(sc, (x, 0.4, 4.0 + 0.6 * k), k, yaw=math.pi - 0.3 + 0.6 * k, mood='sad', arm=0.1,
                           arm2=0.8 + 1.6 * ease((u - 0.2 * k) / 0.6), look=(0, -0.2))
                if u > 0.5 + 0.15 * k:
                    v = (u - 0.5 - 0.15 * k) / 0.4
                    ribbon(sc, (x + 0.3 * v, 1.6 + 0.8 * math.sin(math.pi * min(1, v)) - 1.6 * max(0, v - 0.7), 5.0 + 2.0 * v), 1.2,
                           t * 5, t * 3, k)
            minnow(sc, (4.6, 0.4, 3.0), 2, yaw=math.pi + 0.4, mood='sad', arm=0.1, look=(-0.3, -0.3))
            return (sc,) + cam((1.0, 1.9, 0.4), (3.2, 1.5, 4.4), t, dur, 0.12, 0.004, 50)
        if i == 8 and part == 1:            # Dana's face: she said that
            lake(sc, t, 27, junk=False)
            a = dana(sc, (0.0, 0.04, -1.2), 0.95, 0.0, mood='sad', lid=0.45 + 0.3 * ease(u), arm=0.1, arm2=0.6, hold=0.5,
                     look=(0, -0.4))
            h = a['hand1']
            ribbon(sc, (h[0], h[1] + 0.15, h[2] - 0.12), 1.2, 0.0, 0.2, 1)
            return (sc,) + cam((0.2, 2.15, -2.6), (0.0, 2.05, -1.2), t, dur, 0.3, 0.002, 44)
        # ---------------- 9: unclaimed by sunrise? gone for good.
        if i == 9 and part == 0:            # the sky starts to glow; ribbons drift away
            lake(sc, t, 28, junk=False, moon=False, lamps=False)
            ribbons_on_water(sc, t, n=70, xr=(-6, 8), zr=(1.0, 10), seed=29, sink=0.1)
            dana(sc, (-0.6, 0.04, -1.6), 0.95, 0.35, mood='shock', arm=0.1, look=(0.7, 0.1))
            glow(sc, (0, 1.2, 18), 5.0, (1.0, 0.7, 0.5), 0.35)
            return (sc,) + cam((-1.6, 2.2, -5.2), (0.6, 1.0, 4.0), t, dur, 0.12, 0.004, 52)
        if i == 9 and part == 1:            # close on the water: ribbons sinking
            lake(sc, t, 30, junk=False, moon=False, lamps=False)
            rng = np.random.default_rng(31)
            for k in range(14):
                x, z, ph = rng.uniform(-1.3, 1.3), rng.uniform(0.2, 2.6), rng.uniform(0, 6)
                sk = min(1.0, max(0.0, (0.2 + 0.9 * u) * 1.4 - rng.uniform(0, 0.5)))
                ribbon(sc, (x, 0.08 + 0.02 * math.sin(t * 2 + ph) - 0.2 * sk, z), 2.0, ph, -math.pi / 2 + 0.3, k)
            return (sc,) + cam((0.0, 1.6, -2.4), (0.0, 0.1, 1.3), t, dur, 0.2, 0.003, 46)
        # ---------------- 10: hadn't swum since nineteen. she dove in.
        if i == 10 and part == 0:           # on the pier: jacket off, looking down at the water
            lake(sc, t, 32, junk=False, moon=False, lamps=False)
            ribbons_on_water(sc, t, n=40, xr=(-1, 7), zr=(5.0, 10), seed=33, sink=0.4)
            V(sc, (2.7, 0.44, 2.4), (0.5, 0.08, 0.4), '#e8322b')                                                    # jacket on the pier
            flashlight(sc, (3.3, 0.46, 2.3), (3.3, 0.46, 1.0), on=0.0)
            dana(sc, (3.0, 0.4, 3.4), 0.95, -0.25, kit='swim', mood='flat', lid=0.2, look=(0.3, -0.3), arm=0.2, arm2=0.2)
            return (sc,) + cam((2.2, 2.0, 0.6), (3.0, 1.6, 3.4), t, dur, 0.2, 0.004, 48)
        if i == 10 and part == 1:           # the dive
            lake(sc, t, 34, junk=False, moon=False, lamps=False)
            ribbons_on_water(sc, t, n=40, xr=(-1, 7), zr=(5.0, 10), seed=33, sink=0.45)
            k = min(1.0, u / 0.75)
            p = (3.0, 0.4 + 0.7 * math.sin(math.pi * k) - 1.6 * k * k, 3.6 + 2.6 * k)
            if k < 0.97:
                sc.push((p[0], p[1] + 1.1, p[2]), rotm(math.pi, -2.4 * ease(k), 0), 1.0)
                dana(sc, (0, -1.1, 0), 0.95, 0.0, kit='swim', mood='angry', lid=0.3, arm=2.7, arm2=2.7)
                sc.pop()
            splash(sc, (3.0, 0, 6.4), (u - 0.7) / 0.3, 1.0)
            return (sc,) + swoop((-2.4, 2.2, 1.6), (-1.8, 2.6, 2.6), (3.0, 1.4, 4.4), (3.0, 0.8, 5.8), t, dur, 52, 0.004)
        # ---------------- 11: two arms, hundreds of ribbons, one medal, no room
        if i == 11 and part == 0:
            lake(sc, t, 35, junk=False, moon=False, lamps=False)
            ribbons_on_water(sc, t, n=24, xr=(-2.5, 2), zr=(5.5, 9), seed=36, sink=0.5)
            dana(sc, (0.4, 0.05 - 1.55 * 0.95, 6.4), 0.95, 0.0, kit='swim', mood='angry', lid=0.2, arm=0.2, arm2=0.2, hold=0.8)
            build_ribbon_cluster(sc, (0.4, 0.2, 5.95), t, n=12, r=0.45, s=1.3)
            return (sc,) + cam((0.2, 1.5, 4.2), (0.4, 0.7, 6.2), t, dur, 0.15, 0.004, 46)
        if i == 11 and part == 1:           # the medal, glinting, just out of reach
            lake(sc, t, 37, junk=False, moon=False, lamps=False)
            dana(sc, (0.2, 0.05 - 1.55 * 0.95, 6.6), 0.95, 0.3, kit='swim', mood='sad', lid=0.1, arm=0.2, arm2=0.2, hold=0.8,
                 look=(0.5, -0.5))
            build_ribbon_cluster(sc, (0.2, 0.2, 6.15), t, n=10, r=0.45, s=1.3)
            medal(sc, (1.3, 0.07 + 0.015 * math.sin(t * 2), 5.6), 1.2, t, 0.6)
            return (sc,) + cam((1.0, 1.4, 4.2), (0.7, 0.6, 6.0), t, dur, 0.2, 0.003, 44)
        # ---------------- 12: she let the silver go (held beat: dawn, the kids get their ribbons back)
        if i == 12 and part == 0:
            lake(sc, t, 38, junk=False, moon=False, lamps=False)
            dana(sc, (0.2, 0.05 - 1.55 * 0.95, 6.8), 0.95, 0.2, kit='swim', mood='flat', lid=0.55, arm=0.2, arm2=0.2, hold=0.8,
                 look=(0.4, -0.5))
            build_ribbon_cluster(sc, (0.2, 0.2, 6.35), t, n=10, r=0.45, s=1.3)
            k = ease(u / 0.9)
            medal(sc, (1.1, 0.07 - 0.25 * k, 5.9), 1.2, t, 0.6 * (1 - k))
            return (sc,) + cam((1.1, 1.3, 4.6), (0.7, 0.5, 6.2), t, dur, 0.15, 0.002, 44)
        if i == 12 and part == 1:
            lake(sc, t, 39, junk=False, moon=False, lamps=False)
            a = dana(sc, (0.0, 0.04, -0.9), 0.95, 0.2, kit='swim', mood='smile', lid=0.2, arm=0.1, arm2=1.3, hold=0.6, look=(0.4, -0.2))
            h = a['hand1']
            ribbon(sc, (h[0], h[1] + 0.15, h[2] - 0.12), 1.0, 0.0, 0.2, 0)
            for k, x in enumerate((1.3, 2.2, -1.4)):
                minnow(sc, (x, 0.04, -0.7 + 0.25 * k), k, pjs=True, yaw=-0.5 if x > 0 else 0.5, rib=(k > 0), mood='smile',
                       look=(-0.4 if x > 0 else 0.4, 0.3), pose='cheer' if k == 1 else None)
            glow(sc, (0, 1.2, 18), 5.0, (1.0, 0.75, 0.5), 0.4)
            return (sc,) + cam((0.5, 1.8, -3.9), (0.4, 1.2, -0.8), t, dur, 0.25, 0.002, 48)
        # ---------------- 13: saturday: they came second. coach screamed loudest.
        if i == 13 and part == 0:
            pool(sc, t, score='MINNOWS  2ND', swimmers=3, race=0.55 + 0.45 * u)
            bleachers(sc, t, 40, n=5, cheer=True)
            return (sc,) + cam((-2.6, 2.6, -2.6), (-2.0, 0.4, 2.0), t, dur, 0.15, 0.006, 52)
        if i == 13 and part == 1:
            pool(sc, t, score='MINNOWS  2ND')
            dana(sc, (0.0, 0.0, -0.9), 0.95, 0.0, mood='shock', lid=0.0, talk=0.7 + 0.3 * tk(t, 0, 9), pose='cheer')
            for k, x in enumerate((-1.5, 1.5, 2.6)):
                minnow(sc, (x, 0.0, -0.5), k, yaw=0.3 if x < 0 else -0.3, rib=True, mood='smile', pose='cheer' if k != 1 else 'dance')
            bleachers(sc, t, 41, n=5, cheer=True)
            confetti(sc, t, 50, xr=(-3, 3), zr=(-1.5, 1.0))
            return (sc,) + cam((0.3, 1.9, -4.6), (0.2, 1.6, -0.8), t, dur, 0.2, 0.01, 50)
        # ---------------- 14: next full moon: only the statue came back. nobody wants it.
        if i == 14 and part == 0:
            lake(sc, t, 42, junk=False)
            statue(sc, (0.4, 0.0, 1.6 - 1.2 * u), 1.15, 0.0, rise=1.0, walk=t * 3.0, t=t)
            torch_crowd(sc, t, 43, [(-2.4, -1.5), (2.8, -1.6)], yaw=math.pi, react='point')
            return (sc,) + cam((0.8, 1.6, -4.4), (0.4, 1.6, 0.6), t, dur, 0.12, 0.004, 50)
        if i == 14 and part == 1:
            lake(sc, t, 44, junk=False)
            statue(sc, (1.7, 0.0, 0.0), 1.15, -0.3, rise=1.0, walk=t * 3.0, t=t)
            dana(sc, (-0.5, 0.04, -1.4), 0.95, 0.4, mood='smug', pose='shrug')
            mayor(sc, (-1.9, 0.04, -0.9), 0.92, 0.5, pose='facepalm', mood='flat')
            minnow(sc, (0.5, 0.04, -1.2), 0, pjs=True, yaw=-0.2, rib=True, mood='smile', look=(0.6, 0.2))
            return (sc,) + cam((0.0, 1.9, -4.6), (0.0, 1.4, -0.6), t, dur, 0.15, 0.004, 50)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (1, 0): [('2%', 0.7, 0.26, 0.25, 9, (1.0, 0.35, 0.35), 200, 0.12)],
    (3, 0): [('0 WINS', 0.5, 0.24, 0.6, 9, (0.6, 0.6, 0.65), 140, -0.06)],
    (9, 0): [('05:59', 0.5, 0.22, 0.1, 9, (1.0, 0.75, 0.3), 150, 0.05)],
    (10, 1): [('LOCKED IN', 0.5, 0.2, 0.1, 9, (0.3, 0.95, 0.5), 120, -0.05)],
    (13, 1): [('W', 0.74, 0.24, 0.1, 9, (0.3, 0.95, 0.5), 280, 0.1)],
    (14, 1): [('NOBODY WANTS IT', 0.5, 0.2, 0.5, 9, (0.85, 0.85, 0.9), 92, -0.05)],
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


def draw_fx(ctx, sc, c, g, fov, t):
    """soft additive halos (lamps, lantern, phone) and flashlight cones."""
    th = 2 * math.tan(math.radians(fov) / 2)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for p0, p1, r0, r1, a in getattr(sc, 'beams', []):
        x0, y0, z0 = project(p0, c, g, fov)
        x1, y1, z1 = project(p1, c, g, fov)
        if z0 < 0.15 or z1 < 0.15:
            continue
        R0, R1 = r0 / (z0 * th) * H, min(r1 / (z1 * th) * H, W * 0.35)
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) + 1e-6
        nx, ny = -dy / L, dx / L
        gr = cairo.LinearGradient(x0, y0, x1, y1)
        gr.add_color_stop_rgba(0, 1.0, 0.95, 0.8, a); gr.add_color_stop_rgba(1, 1.0, 0.95, 0.8, a * 0.25)
        ctx.set_source(gr)
        ctx.move_to(x0 + nx * R0, y0 + ny * R0); ctx.line_to(x1 + nx * R1, y1 + ny * R1)
        ctx.line_to(x1 - nx * R1, y1 - ny * R1); ctx.line_to(x0 - nx * R0, y0 - ny * R0); ctx.close_path(); ctx.fill()
    for p, r, col, a in getattr(sc, 'glows', []):
        px, py, z = project(p, c, g, fov)
        if z < 0.15:
            continue
        R = r / (z * th) * H
        R = min(R, W * 0.3)                                   # POLISH: no halo bigger than ~a quarter of the frame
        if R < 2 or px < -R or px > W + R or py < -R or py > H + R:
            continue
        gr = cairo.RadialGradient(px, py, 0, px, py, R)
        gr.add_color_stop_rgba(0, col[0], col[1], col[2], a); gr.add_color_stop_rgba(0.35, col[0], col[1], col[2], a * 0.45)
        gr.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        ctx.set_source(gr); ctx.arc(px, py, R, 0, 2 * math.pi); ctx.fill()
    ctx.restore()


def draw_fog(ctx, a, t):
    """SPOOKY: low drifting fog banks over the lower part of the frame (a = 0..1)."""
    if a <= 0:
        return
    ctx.save()
    gr = cairo.LinearGradient(0, H * 0.42, 0, H)
    gr.add_color_stop_rgba(0, 0.72, 0.78, 0.95, 0.0); gr.add_color_stop_rgba(0.5, 0.72, 0.78, 0.95, 0.22 * a)
    gr.add_color_stop_rgba(1, 0.72, 0.78, 0.95, 0.42 * a)
    ctx.set_source(gr); ctx.rectangle(0, 0, W, H); ctx.fill()
    rng = np.random.default_rng(11)
    for k in range(9):
        y = H * rng.uniform(0.5, 0.95)
        rx, ry = W * rng.uniform(0.35, 0.6), H * rng.uniform(0.035, 0.06)
        x = (rng.uniform(0, 1) * (W + 2 * rx) + t * W * rng.uniform(0.03, 0.08) * (1 if k % 2 else -1)) % (W + 2 * rx) - rx
        ctx.save(); ctx.translate(x, y); ctx.scale(rx, ry)
        rg = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
        rg.add_color_stop_rgba(0, 0.8, 0.85, 0.98, 0.3 * a); rg.add_color_stop_rgba(1, 0.8, 0.85, 0.98, 0)
        ctx.set_source(rg); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    ctx.restore()


def dream_frame(ctx, t):
    """daydream: soft lilac vignette with a dotted cloud edge."""
    ctx.save()
    gr = cairo.RadialGradient(W / 2, H / 2, W * 0.35, W / 2, H / 2, H * 0.62)
    gr.add_color_stop_rgba(0, 0.85, 0.75, 1.0, 0.0); gr.add_color_stop_rgba(1, 0.85, 0.75, 1.0, 0.75)
    ctx.set_source(gr); ctx.rectangle(0, 0, W, H); ctx.fill()
    ctx.restore()


def overlay(i, off, build, dur):
    part = 0 if off == 0 else 1

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
        draw_fog(ctx, getattr(sc, 'fog', 0.0), t + off + i * 2.3)
        draw_fx(ctx, sc, c, g, fov, t)
        if KIND.get((i, part)) == 'dream':
            dream_frame(ctx, t)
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


def music(total, swell_at, spooky_at=None, bpm=80):  # spooky beat (minor, sparse) -> warm at the reveal
    """SPOOKY version of the template's original hip-hop beat: C minor, slower (80 bpm). Up front a lighter beat
    (soft kick, quiet clap, swung hats). From the midnight scenes (spooky_at) the claps drop out: only a low 808 pulse,
    sparse ticking hats and slow minor keys. At the peak (swell_at, the midnight confession) it swells gently (x1.25) into warm
    major chords with the plucky hook every bar."""
    out = np.zeros(int(SR * (total + 2)), np.float32)
    beat = 60 / bpm; bar = 4 * beat; s16 = beat / 4
    root = 130.81                                               # C
    minor = [(8, [0, 4, 7, 11]), (5, [0, 3, 7, 10]), (3, [0, 4, 7, 11]), (7, [0, 3, 7, 10])]   # Abmaj7 Fm7 Ebmaj7 Gm7
    warm = [(8, [0, 4, 7, 11]), (10, [0, 4, 7, 9]), (3, [0, 4, 7, 11]), (0, [0, 3, 7, 10])]    # Abmaj7 Bb6 Ebmaj7 Cm7
    hook = [12, 15, 19, 17, 15, 12, 10, 12]
    spooky_at = swell_at if spooky_at is None else spooky_at
    def put(x, t, g=1.0):
        a = int(t * SR)
        if a < len(out):
            out[a:a + len(x)] += x[:len(out) - a] * g
    def sw(k):
        return k * s16 + (0.28 * s16 if k % 2 else 0.0)
    t0, b = 0.0, 0
    while t0 < total:
        late = t0 >= swell_at - 0.05
        spooky = (t0 >= spooky_at - 0.05) and not late
        g = 1.25 if late else 1.0
        rt, ch = (warm if late else minor)[b % 4]
        f_root = root * 2 ** ((rt - 12) / 12)
        if spooky:
            put(_kick(0.32), t0, 0.8)
            put(_bass808(f_root, beat * 3.2, 0.2), t0)
            put(_bass808(f_root, beat * 1.5, 0.12), t0 + 2.5 * beat)
            for k in (2, 6, 10, 14):
                put(_hat(0.016, 0.02, seed=k), t0 + sw(k))
            for n_ in ch[:3]:
                put(_keys(root * 2 ** ((rt + n_ - 12) / 12), bar * 0.98, 0.04), t0 + 0.02)
            put(pluck(root * 2 ** ((ch[1] + rt + 12) / 12), beat * 1.5, 0.018), t0 + 3 * beat)
        else:
            for k in (0, 7, 10):
                put(_kick(0.5), t0 + k * s16, 0.8 * g)
            for k in (4, 12):
                put(_clap(0.12 if not late else 0.13, seed=b + k), t0 + k * s16, g)
            for k in range(16):
                if k % 2 == 0 or k in (11, 15):
                    put(_hat(0.04 if k % 4 == 0 else 0.028, seed=k), t0 + sw(k), g)
            if b % 2 == 1 and not late:
                for j in range(6):
                    put(_hat(0.02 + 0.004 * j, 0.012, seed=40 + j), t0 + 14 * s16 + j * s16 / 3, g)
            put(_bass808(f_root, beat * 1.7, 0.18), t0, g)
            put(_bass808(f_root * 1.5, beat * 0.9, 0.14, glide_from=f_root), t0 + 10 * s16, g)
            for n_ in ch:
                put(_keys(root * 2 ** ((rt + n_) / 12), bar * 0.95, 0.032), t0 + 0.02, g)
            if b % 2 == 1 or late:
                for k, n_ in enumerate(hook):
                    put(pluck(root * 2 ** (n_ / 12), s16 * 1.8, 0.032), t0 + sw(2 * k), g)
        t0 += bar; b += 1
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
        half = os.environ.get('HALF')                            # HALF=0/1: render only every other shot (two processes, two cores)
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
        a = music(total, sum(D[:12]) + 0.6, spooky_at=0.0) * 0.9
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
