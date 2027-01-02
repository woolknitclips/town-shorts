# STORY SPINE (episode 046, mood: SPOOKY) -- category: TECH & THE INTERNET (leaving someone on read summons a ghost)
# RULE: in this town, every time you leave someone on read, a ghost follows you until you reply. Ripples: a guy who won't
#   help his friend move gets a ghost on his shoulder; the mayor hasn't replied since March - town hall is mostly fog
#   (2,817 unread, ghosts on every shelf); half the sidewalk walks around trailed by little grey "seen" ghosts.
# HERO: Nadia, 16, the narrator's granddaughter. WANT: to stay unbothered - the girl with the biggest ghost cape in school
#   ("aura"), on her way to the after-party. FLAW: she avoids anything awkward; she leaves everyone on read, even grandpa.
# OTHER SIDE: Twin (her old best friend) has kept texting for years - birthday, tryouts, "miss u" - into a muted chat.
#   She wants her friend back, and tonight she decides to stop trying.
# STAKES: losing Twin for good; Nadia staying a girl who is famous and alone.
# SPOOKY: night walk, streetlights go out one by one, fog, something huge and pale following her, taller than the bakery;
#   it floats after her, politely, right to her porch.
# THE TURN (9-10): it isn't one ghost - it's three hundred unanswered texts from Twin stuck together; the last one says
#   "ok. i'll stop texting." sent tonight.
# THE CHOICE (11): she skips the after-party and sits on the porch answering every single one - losing the cape she
#   called aura, and owning up ("sorry, twin."). Held beat: the ghost pops bubble by bubble, smiles, waves, floats off.
# CHANGE (13): daytime - she answers everyone, walks the hall beside Twin, no cape, zero aura (and fine with it).
# PLANTS: (1) "Even me." (2: grandpa's "how's school?" makes a tiny ghost with glasses) -> the one ghost still following
#   her is his (14, button). (2) the chat muted "since seventh grade" (4) -> Twin replied in four seconds, chat open since
#   seventh grade (12). (3) the cape = "aura" (3) -> "No cape. Zero aura." (13).
# THEME (never said): being unbothered is mostly just being alone with better lighting.
# SETUP/JOKE: 0 S hook, 1 J (town hall is fog), 2 J (even me), 3 J (called it aura), 4 S plant, 5 S spooky, 6 J (taller
#   than the bakery), 7 J (chat, even the ghosts hid), 8 J (politely), 9 TURN, 10 TURN/heart, 11 CHOICE + held beat,
#   12 J/heart (four seconds), 13 J (zero aura), 14 J button (mine).
# TRENDS (Jan 2027 search): "left on read"/ghosting, "aura" (+1000 / 0 AURA), "chat" aside, "twin" (bestie).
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

OUT = 'ep50'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time you leave someone on read, a ghost follows you until you reply.',
         "The mayor hasn't replied since March. Town hall is fog.",
         'My granddaughter Nadia left everyone on read. Even me.',
         'Her ghosts trailed her like a cape. She called it aura.',
         'One chat, muted since seventh grade. Twin.',
         'Then, walking to the after-party, the streetlights went out.',
         'Something was following her. Taller than the bakery.',
         'Chat, even her little ghosts hid.',
         'She ran. It floated. Politely. Right to her porch.',
         "It wasn't one ghost. It was three hundred texts from Twin.",
         "The last one said, okay, I'll stop texting. Sent tonight.",
         'Nadia skipped the party. Sat down. Answered every one.',
         'Twin replied in four seconds. Chat open since seventh grade.',
         'Nadia answers everyone now. No cape. Zero aura.',
         'One ghost still follows her. Mine. I asked how school was.']
N = len(LINES)
SPLIT = {0: 9, 1: 5, 2: 6, 3: 6, 4: 5, 5: 4, 6: 3, 8: 3, 9: 3, 10: 7, 11: 3, 12: 4, 13: 3, 14: 4}



def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.75) * FPS) / FPS
PAUSE = {11: 0.9}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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





# ---------------------------------------------------------------- night looks (from ep38.py / ep16.py)
class Glow(list):
    """a colour that ignores the night tint (lamps, lit windows, phone screens)."""


LIGHT = {'kind': 'day'}
TINTS = {'day': (1, 1, 1), 'night': (0.36, 0.4, 0.74), 'dark': (0.3, 0.32, 0.62), 'rink': (0.44, 0.5, 0.84),
         'dawn': (0.95, 0.72, 0.74), 'cozy': (0.62, 0.48, 0.6)}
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
    if kind == 'day':
        return _orig_sky(w, h, seed)
    key = (w, h, kind)
    if key in _skies:
        return _skies[key]
    y = np.linspace(0, 1, h)[:, None]
    if kind == 'dawn':
        top, mid, bot = np.array([120, 70, 60], float), np.array([150, 140, 220], float), np.array([150, 200, 255], float)
        img = np.where(y < 0.5, top * (1 - y / 0.5) + mid * (y / 0.5), mid * (1 - (y - 0.5) / 0.5) + bot * ((y - 0.5) / 0.5))
        img = np.ascontiguousarray(img[:, None, :].repeat(w, 1).reshape(h, w, 3))
        _skies[key] = img
        return img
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


VS = vc.VOX_SCALE


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)

def flashlight(sc, h, tgt, on=1.0, a=0.26, r1=0.7):
    d = np.array(tgt, float) - np.array(h, float); d /= np.linalg.norm(d) + 1e-9
    p0 = np.array(h, float) + d * 0.12
    sc.cap(tuple(np.array(h) - d * 0.02), tuple(np.array(h) + d * 0.1), 0.035, '#ffd23f', mat=SMOOTH)
    sc.ell(tuple(p0), (0.04, 0.04, 0.04), '#fff6d0', yarn3d.EMIT)
    if on > 0:
        beam(sc, p0, tgt, 0.05, r1, a * on)
        glow(sc, tuple(tgt), r1 * 0.9, (1.0, 0.95, 0.8), 0.18 * on)


def owl(sc, p, s=0.6, t=0.0, k=0):
    vc.bird(sc, p, s, 0.0, body='#8a6a4a', wing='#6b4e34', chest='#d8c4a0', beak='#f2a83a', t=t)
    bl = 1.0 if (t * 0.8 + k * 0.37) % 1.0 > 0.12 else 0.12
    for sx in (-0.07, 0.07):
        sc.ell((p[0] + sx * s * 1.3, p[1] + 0.63 * s, p[2] - 0.2 * s), (0.05 * s, 0.05 * s * bl, 0.02 * s), '#ffe066', yarn3d.EMIT)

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



# ---------------------------------------------------------------- props + cast for episode 042
def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


TINTS.update({'sepia': (0.98, 0.8, 0.58), 'warm': (0.92, 0.74, 0.62), 'stage': (0.5, 0.5, 0.78)})

# ---------------------------------------------------------------- props + cast for episode 046
def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


TINTS.update({'warm': (0.92, 0.74, 0.62), 'porch': (0.42, 0.42, 0.72)})

NADIA = dict(skin='#c98a5c', shirt='#ffffff', jacket='#a98bff', pants='#2a2a30', hat='long', hair='#1a1410')
TWIN = dict(skin='#f2c9a8', shirt='#5fd3a0', pants='#2b3f5c', hat='bun', hair='#c94d1a', glasses=True)
GRANDPA = dict(skin='#e9b98f', shirt='#f4f1ea', jacket='#8a5a33', pants='#4a4a52', hat='hair', hair='#e9e7e3', glasses=True)
MAYOR = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#1c1c22', hair='#9a9a9a')
MOVER = dict(skin='#a8693f', shirt='#ff8c1a', pants='#2b3f5c', hat='cap', hatcol='#1f8fff', hair='#111111')
GHOST = '#eef0ff'
GHOST_TINTS = ['#eef0ff', '#f4ecff', '#e8f4ff', '#fff4fa', '#f0fff6']


def unlit(sc, n0):
    """colours of the primitives drawn since index n0 ignore the night tint (ghosts glow softly in the dark)."""
    for k in range(n0, len(sc.p)):
        p = sc.p[k]
        if not isinstance(p[2], Glow):
            sc.p[k] = (p[0], p[1], Glow(p[2])) + tuple(p[3:])


def ghost(sc, p, s=0.5, t=0.0, k=0, yaw=0.0, mood='smile', look=(0, 0), wave=0.0, pop=1.0, glasses=False, halo=0.0,
          col=None, shake=0.0):
    """a little 'left on read' ghost: a round speech-bubble body with a wavy hem, a bubble tail, nub arms and a decal face."""
    if pop <= 0.02:
        return
    s = s * (1 + 1.70158 * (pop - 1) ** 3 + 0.70158 * (pop - 1) ** 2) if pop < 1 else s
    bob = 0.06 * math.sin(t * 3.1 + k * 1.7) + shake * 0.03 * math.sin(t * 60 + k)
    x, y, z = p[0] + shake * 0.02 * math.sin(t * 47 + k), p[1] + bob, p[2]
    n0 = len(sc.p)
    c = col or GHOST_TINTS[k % len(GHOST_TINTS)]
    sc.push((x, y, z), rotm(yaw + 0.15 * math.sin(t * 1.3 + k), 0.06 * math.sin(t * 2 + k), 0), s)
    sc.ell((0, 0.42, 0), (0.32, 0.34, 0.28), c, SMOOTH)
    for j, hx in enumerate((-0.2, -0.067, 0.067, 0.2)):
        sc.ell((hx, 0.12 + 0.03 * math.sin(t * 7 + j * 1.6 + k), 0.02), (0.1, 0.12, 0.1), c, SMOOTH)
    sc.ell((0.26, 0.16, 0.05), (0.07, 0.12, 0.07), c, SMOOTH, R=rotm(0, 0, 0.7))                     # bubble tail
    for sx in (-1, 1):                                                                              # nub arms
        lift = wave if sx > 0 else 0.0
        sc.ell((sx * 0.33, 0.4 + 0.12 * lift + 0.05 * lift * math.sin(t * 12), -0.02), (0.07, 0.1, 0.07), c, SMOOTH,
               R=rotm(0, 0, sx * (0.5 + 1.2 * lift)))
    big = 1.3 if mood in ('shock', 'scared') else 1.0
    lx, ly = 0.05 * look[0], 0.04 * look[1]
    for sx in (-1, 1):
        ey = 0.5 if mood != 'sad' else 0.47
        sc.ell((sx * 0.1 + lx, ey + ly, -0.25), (0.05 * big, (0.075 if mood != 'sad' else 0.045) * big, 0.02), '#15151c', SMOOTH)
        sc.ell((sx * 0.1 + lx + 0.015, ey + ly + 0.03, -0.268), (0.016, 0.016, 0.006), '#ffffff', SMOOTH)
    if mood in ('shock', 'scared'):
        sc.ell((lx, 0.34 + ly, -0.26), (0.04, 0.05, 0.015), '#15151c', SMOOTH)
    elif mood == 'sad':
        sc.ell((lx, 0.33 + ly, -0.262), (0.05, 0.012, 0.01), '#15151c', SMOOTH, R=rotm(0, 0, 0.0))
    else:
        sc.ell((lx, 0.35 + ly, -0.262), (0.06, 0.018, 0.01), '#15151c', SMOOTH)
        sc.ell((0.17 + lx, 0.41, -0.235), (0.04, 0.02, 0.01), '#ffb8d0', SMOOTH)
        sc.ell((-0.17 + lx, 0.41, -0.235), (0.04, 0.02, 0.01), '#ffb8d0', SMOOTH)
    if glasses:
        for sx in (-1, 1):
            sc.cyl((sx * 0.1 + lx, 0.5 + ly, -0.27), 0.075, 0.008, '#3a2a1a', SMOOTH, round_=0.004, R=rotm(0, math.pi / 2, 0))
            sc.cyl((sx * 0.1 + lx, 0.5 + ly, -0.275), 0.06, 0.006, '#dfe8f0', SMOOTH, round_=0.003, R=rotm(0, math.pi / 2, 0))
        sc.box((lx, 0.52 + ly, -0.28), (0.03, 0.008, 0.006), '#3a2a1a', SMOOTH, round_=0.002)
    sc.pop()
    unlit(sc, n0)
    if halo > 0:
        glow(sc, (x, y + 0.42 * s, z), 0.9 * s, (0.8, 0.85, 1.0), halo)


def cape(sc, pos, t, n=7, dirx=-1.0, s=0.42, spread=0.55, halo=0.0, mood='smile', seed=0, lift=1.25):
    """Nadia's 'aura': a trail of little ghosts floating behind her like a cape."""
    for j in range(n):
        row = j // 2
        side = 1 if j % 2 else -1
        x = pos[0] + dirx * (0.55 + 0.42 * row)
        y = pos[1] + lift + 0.35 * side * min(row, 2) * 0.5 + 0.15 * math.sin(t * 2.5 + j) - 0.06 * row
        z = pos[2] + 0.35 + 0.25 * row + side * 0.15
        ghost(sc, (x, y, z), s * (1 - 0.05 * row), t, j + seed, yaw=-dirx * 0.3, mood=mood, halo=halo,
              look=(-dirx * 0.6, 0))


BIG_TEXTS = ['happy bday!!', 'good luck at tryouts', 'miss u', 'u ok?', 'saw ur game!!', 'twin??', 'remember 7th grade lol',
             'call me?', 'congrats!!', 'ok.']


def giant(sc, p, s=3.0, t=0.0, mood='smile', look=(0, 0), wave=0.0, pop=0.0, texts=False, halo=0.0, bow=0.0):
    """the huge ghost: 300 unanswered texts from Twin stuck together. pop 0..1 = answered (bubbles pop off, it shrinks)."""
    n0 = len(sc.p)
    shrink = 1 - 0.78 * ease(pop)
    ss = s * shrink
    bob = 0.08 * math.sin(t * 1.6)
    x, y, z = p[0], p[1] + bob * ss, p[2]
    sc.push((x, y, z), rotm(0.08 * math.sin(t * 0.7), bow * 0.35, 0), ss)
    sc.ell((0, 1.15, 0), (0.95, 1.1, 0.75), GHOST, SMOOTH)
    sc.ell((0, 1.3, -0.35), (0.7, 0.62, 0.5), GHOST, SMOOTH)                          # face
    for j, hx in enumerate((-0.66, -0.33, 0.0, 0.33, 0.66)):
        sc.ell((hx, 0.18 + 0.06 * math.sin(t * 4 + j * 1.3), 0.02), (0.22, 0.28, 0.22), GHOST, SMOOTH)
    rng = np.random.default_rng(4)
    lumps = []
    for j in range(16):
        a = rng.uniform(-1.2, 1.2) + (math.pi if j % 2 else 0.0)
        yy = rng.uniform(0.5, 1.9)
        r = rng.uniform(0.22, 0.34)
        pos = (0.92 * math.sin(a), yy, -0.72 * abs(math.cos(a)) * (1 if j % 3 else -0.6) + 0.1)
        if abs(pos[0]) < 0.8 and 0.7 < yy < 2.0 and pos[2] < 0.05:
            pos = (math.copysign(0.92, pos[0] if pos[0] else 1), yy, -0.3)              # keep the face clear
        lumps.append((pos, r, j))
    for pos, r, j in lumps:
        if pop > 0 and (j + 1) / 17 < pop * 1.15:
            continue
        sc.ell(pos, (r * 1.2, r, r * 0.8), GHOST_TINTS[j % len(GHOST_TINTS)], SMOOTH)
        sc.ell((pos[0] + r * 0.9, pos[1] - r * 0.7, pos[2]), (r * 0.25, r * 0.35, r * 0.25), GHOST_TINTS[j % len(GHOST_TINTS)],
               SMOOTH, R=rotm(0, 0, 0.7))                                                                     # each one a bubble
    for sx in (-1, 1):
        lift = wave if sx > 0 else 0.0
        sc.ell((sx * 0.98, 1.0 + 0.35 * lift, -0.05), (0.18, 0.26, 0.18), GHOST, SMOOTH, R=rotm(0, 0, sx * (0.6 + 1.1 * lift)))
    big = 1.25 if mood in ('shock', 'scared') else 1.0
    lx, ly = 0.08 * look[0], 0.06 * look[1]
    for sx in (-1, 1):
        sy = 0.13 if mood != 'sad' else 0.08
        sc.ell((sx * 0.3 + lx, 1.42 + ly, -0.84), (0.13 * big, sy * big, 0.05), '#15151c', SMOOTH)
        sc.ell((sx * 0.3 + lx + 0.04, 1.48 + ly, -0.885), (0.035, 0.035, 0.01), '#ffffff', SMOOTH)
    if mood == 'sad':
        sc.ell((lx, 1.12 + ly, -0.83), (0.12, 0.025, 0.02), '#15151c', SMOOTH)
    elif mood == 'smile':
        sc.ell((lx, 1.14 + ly, -0.83), (0.16, 0.04, 0.02), '#15151c', SMOOTH)
        for sx in (-1, 1):
            sc.ell((sx * 0.5 + lx, 1.25, -0.75), (0.11, 0.05, 0.02), '#ffb8d0', SMOOTH)
    else:
        sc.ell((lx, 1.08 + ly, -0.83), (0.09, 0.11, 0.03), '#15151c', SMOOTH)
    sc.pop()
    unlit(sc, n0)
    if texts:
        for (pos, r, j) in lumps[:10]:
            if pos[2] > 0.05 or (pop > 0 and (j + 1) / 17 < pop * 1.15):
                continue
            wp = (x + pos[0] * ss, y + pos[1] * ss, z + (pos[2] - r * 0.85) * ss)
            label(sc, wp, BIG_TEXTS[j % len(BIG_TEXTS)], 0.075 * ss, (0.35, 0.35, 0.5))
    if halo > 0:
        glow(sc, (x, y + 1.2 * ss, z), 1.6 * ss, (0.75, 0.8, 1.0), halo)
    if pop > 0:                                                                                              # popped bubbles
        for pos, r, j in lumps:
            k = pop * 1.15 * 17 - (j + 1)
            if 0 < k < 1.2:
                sparkle(sc, (x + pos[0] * ss, y + pos[1] * ss, z + pos[2] * ss - 0.2), t, 5, 0.2 + 0.3 * k, 0.8)


def phone(sc, p, yaw=0.0, s=1.0, tilt=0.5, lit=0.3):
    R = rotm(yaw, -tilt, 0)
    sc.box(p, (0.07 * s, 0.13 * s, 0.012 * s), '#1c1c22', PLASTIC, round_=0.015 * s, R=R)
    off = R @ np.array([0, 0, -0.013 * s])
    sc.box(tuple(np.array(p) + off), (0.06 * s, 0.115 * s, 0.003 * s), '#9fe3ff', EMIT, round_=0.008 * s, R=R)
    if lit > 0:
        glow(sc, tuple(np.array(p) + off * 3), 0.25 * s, (0.6, 0.85, 1.0), lit)


def hold_phone(sc, a, s=1.3, tilt=0.9, lit=0.3):
    h = a['hand1']
    phone(sc, (h[0], h[1] + 0.12, h[2] - 0.12), 0.0, s, tilt, lit)


def lamp_glows(sc, t, out_after=None, xs_front=(-6.5, 6.5)):
    """street lamp halos. out_after: (t0, dt, x0, dirn) - lamps go dark one by one (flicker first) from x0 along dirn."""
    lamps = [(x, 3.7) for x in np.arange(-13.0, 13.1, 5.2)] + [(x, -2.55) for x in xs_front]
    for (x, z) in lamps:
        a = 0.3 * flick(t, int(x * 3))
        if out_after is not None:
            t0, dt, x0, dirn = out_after
            tk_ = t0 + dt * max(0.0, (x - x0) * dirn) / 5.2
            if t > tk_:
                a = 0.0
            elif t > tk_ - 0.35:
                a *= 0.3 + 0.7 * (math.sin(t * 60) > 0)
        if a > 0:
            glow(sc, (x, 2.8, z - 0.05), 0.6, (1.0, 0.85, 0.5), a)
        else:
            for k, q in enumerate(sc.p):                                                       # darken the lantern itself
                if q[1] == yarn3d.EMIT and abs(q[4][0] - x) < 0.2 and abs(q[4][1] - 2.8) < 0.1 and abs(q[4][2] - z) < 0.2:
                    sc.p[k] = (q[0], SMOOTH, (0.12, 0.12, 0.14)) + tuple(q[3:])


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


def day_street(sc, t, seed, cars=True, kids=True):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=cars, kids=kids, benches=True)


def night_street(sc, t, seed, out_after=None, bakery=None):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=False, kids=False, benches=True, sky=False)
    house_lights(sc, seed, 1.0)
    if bakery is not None:
        bakery_front(sc, bakery, t, night=True)
    lamp_glows(sc, t, out_after)


def bakery_front(sc, x, t, night=False):
    """a tall corner bakery behind the back sidewalk: brick, striped awning, big sign, a cake in the window."""
    z = 5.6
    V(sc, (x, 2.1, z), (4.2, 4.2, 1.4), '#c9704a', 'brick')
    V(sc, (x, 4.3, z - 0.1), (4.5, 0.25, 1.6), '#f4e6d0', 'clean')
    for j in range(7):
        V(sc, (x - 1.8 + 0.6 * j, 2.55, z - 0.95), (0.6, 0.08, 0.6), ['#e8322b', '#fff6ea'][j % 2], 'clean', R=rotm(0, 0.35, 0))
    signboard(sc, (x, 3.35, z - 0.72), 1.55, 0.32, '#5a2a1a', 'BAKERY', (1.0, 0.88, 0.55), 0.42)
    V(sc, (x - 0.9, 1.3, z - 0.71), (1.3, 1.3, 0.04), '#ffd77a' if night else '#8fb8d6', 'clean', glow=night)
    V(sc, (x + 1.1, 1.0, z - 0.71), (0.8, 1.8, 0.05), '#6b4426', 'plank')
    V(sc, (x - 0.9, 0.95, z - 0.76), (0.5, 0.4, 0.3), '#ff8fd1')
    if night:
        glow(sc, (x - 0.9, 1.3, z - 0.9), 0.8, (1.0, 0.85, 0.5), 0.2)


def plaza(sc, t, seed=5):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=True, kids=False, benches=False)
    V(sc, (0, 1.9, 5.2), (8.0, 3.8, 0.6), '#efe6d2', 'plank')
    V(sc, (0, 4.0, 5.0), (8.6, 0.4, 1.0), '#c9b89a', 'clean')
    for x in (-3.2, -1.6, 1.6, 3.2):
        V(sc, (x, 1.9, 4.75), (0.36, 3.6, 0.36), '#f8f4ea', 'clean')
    V(sc, (0, 1.3, 4.86), (1.4, 2.4, 0.08), '#6b4426', 'plank')
    signboard(sc, (0, 3.45, 4.66), 1.6, 0.26, '#2f4a6a', 'TOWN HALL', (1, 0.95, 0.8), 0.3)
    for x in (-2.4, 2.4):
        V(sc, (x, 2.3, 4.88), (0.9, 1.1, 0.04), '#3a4a6a', 'clean')


def office(sc, t):
    """the mayor's office: wood panelling, flags, a desk, a laptop with 2,817 unread - and ghosts on every surface."""
    room(sc, '#c9a27a', '#7a5a3a', w=3.6, d=3.0)
    for k in range(7):
        V(sc, (-3.0 + k, 1.0, 2.86), (0.06, 2.0, 0.04), '#a47a52')
    signboard(sc, (0, 3.5, 2.86), 1.3, 0.26, '#2f4a6a', 'OFFICE OF THE MAYOR', (1, 0.95, 0.8), 0.19)
    V(sc, (2.6, 2.3, 2.86), (1.0, 1.0, 0.04), '#f4f1ea', 'clean')
    label(sc, (2.6, 2.45, 2.82), 'INBOX', 0.16, (0.2, 0.2, 0.3))
    label(sc, (2.6, 2.15, 2.82), 'since March', 0.11, (0.6, 0.15, 0.15))
    for sx in (-3.1, 3.1):
        V(sc, (sx, 1.6, 2.5), (0.05, 3.2, 0.05), '#c9a227', 'metal')
        V(sc, (sx + (0.35 if sx < 0 else -0.35), 2.8, 2.5), (0.7, 0.5, 0.02), '#2f5aa0', 'clean')
    V(sc, (0, 0.5, 0.9), (2.6, 1.0, 1.0), '#6b4426', 'plank')
    V(sc, (0, 1.03, 0.9), (2.7, 0.06, 1.1), '#5a3418', 'plank')
    sc.box((0.2, 1.1, 0.75), (0.32, 0.015, 0.22), '#2a2a30', PLASTIC, round_=0.01)                         # laptop
    sc.box((0.2, 1.3, 0.97), (0.32, 0.2, 0.012), '#2a2a30', PLASTIC, round_=0.01, R=rotm(0, -0.25, 0))
    sc.box((0.2, 1.3, 0.955), (0.29, 0.17, 0.004), '#9fe3ff', EMIT, round_=0.006, R=rotm(0, -0.25, 0))
    for j in range(5):                                                                                       # papers
        V(sc, (-0.9 + 0.05 * j, 1.08 + 0.03 * j, 0.8), (0.5, 0.02, 0.36), '#fbf8ee', R=rotm(0.2 * j, 0, 0))


def porch_set(sc, t, night=False, light=1.0, seed=3):
    """our house, close up: a big porch at person scale with a swing bench, a porch light, windows and a path."""
    island(sc, '#2f7a2a')
    z = 2.4
    V(sc, (0, 0.06, -1.9), (30, 0.12, 0.84), '#cdc7bc', 'clean')                                        # sidewalk
    V(sc, (0, 0.02, -3.2), (30, 0.04, 1.6), '#4e515a', 'clean')                                          # road edge
    V(sc, (0.0, 0.03, 0.1), (1.1, 0.04, 3.4), '#d8d2c4', 'tiles')                                        # path
    V(sc, (0, 2.6, z + 0.9), (9.0, 5.2, 0.4), '#8fb8d6', 'plank')                                        # house front
    V(sc, (0, 5.4, z + 0.7), (9.6, 0.5, 1.0), '#f4f1ea', 'clean')
    V(sc, (0, 0.3, z - 0.3), (7.6, 0.6, 1.8), '#d8d2c6', 'plank')                                        # porch deck
    for j in range(3):
        V(sc, (0, 0.1 + 0.2 * j, z - 1.3 + 0.25 * j), (1.6, 0.2, 0.3), '#cfc8ba', 'plank')              # steps
    V(sc, (0, 3.3, z - 0.55), (8.0, 0.14, 2.2), '#f4f1ea', 'plank')                                      # porch roof
    for x in (-3.6, -1.0, 1.0, 3.6):
        V(sc, (x, 1.8, z - 1.1), (0.16, 3.0, 0.16), '#f8f6f0', 'clean')
    for side in (-1, 1):                                                                                 # railing
        V(sc, (side * 2.3, 1.05, z - 1.1), (2.6, 0.08, 0.08), '#f8f6f0', 'clean')
        for j in range(9):
            V(sc, (side * (1.2 + 0.27 * j), 0.82, z - 1.1), (0.05, 0.45, 0.05), '#f8f6f0', 'clean')
    V(sc, (0, 1.6, z + 0.68), (1.1, 2.2, 0.06), '#7a2a3a', 'plank')                                      # door
    sc.ell((0.38, 1.55, z + 0.62), (0.05, 0.05, 0.03), '#c9a227', SMOOTH)
    wc = '#ffd77a' if (night and light > 0) else '#3a4a6a'
    for x in (-2.4, 2.4):
        V(sc, (x, 1.9, z + 0.68), (1.3, 1.1, 0.05), wc, 'clean', glow=night and light > 0)
        V(sc, (x, 1.9, z + 0.64), (0.05, 1.1, 0.02), '#f8f6f0')
        V(sc, (x, 1.9, z + 0.64), (1.3, 0.05, 0.02), '#f8f6f0')
        for sx in (-0.78, 0.78):
            V(sc, (x + sx, 1.9, z + 0.66), (0.22, 1.2, 0.05), '#2f4a6a', 'plank')
        if night and light > 0:
            glow(sc, (x, 1.9, z + 0.5), 0.8, (1.0, 0.85, 0.5), 0.18 * light)
    V(sc, (0.95, 2.6, z + 0.62), (0.2, 0.28, 0.2), '#fff1c0' if light > 0 else '#333338', glow=light > 0)   # porch light
    if night and light > 0:
        glow(sc, (0.95, 2.6, z + 0.45), 0.9, (1.0, 0.85, 0.5), 0.35 * light)
    # swing bench (left side of the porch)
    V(sc, (-2.6, 0.95, z - 0.1), (1.6, 0.1, 0.55), '#8a5a33', 'plank')
    V(sc, (-2.6, 1.35, z + 0.15), (1.6, 0.7, 0.08), '#8a5a33', 'plank')
    for sx in (-3.35, -1.85):
        V(sc, (sx, 2.1, z - 0.1), (0.03, 2.3, 0.03), '#5a5a62', 'metal')
    # hedges, flowers, mailbox, neighbours' walls
    for x in (-3.0, -1.6, 1.6, 3.0):
        sc.ell((x, 0.4, 0.2), (0.6, 0.45, 0.45), '#2f8a3a', SMOOTH)
    flowers(sc, -2.2, -0.6, 6) if False else None
    mailbox(sc, 1.5, -1.35)
    for sx in (-1, 1):
        V(sc, (sx * 8.2, 2.4, z + 1.5), (5.0, 4.8, 0.4), ['#f2c9a8', '#c8e6c0'][sx > 0], 'plank')
        V(sc, (sx * 6.0, 0.5, -0.3), (0.1, 1.0, 5.0), '#f8f6f0', 'plank')
    vtree(sc, -5.0, 0.6, 1.1, 2)
    vtree(sc, 5.2, 0.8, 1.0, 5)


def school_hall(sc, t, banner='WINTER DANCE FRIDAY'):
    room(sc, '#e8eef2', '#c9b89a', w=4.0, d=3.0)
    signboard(sc, (0.6, 3.55, 2.86), 1.9, 0.28, '#7d3cff', banner, (1, 1, 1), 0.26)
    for k in range(14):
        x = -3.6 + 0.55 * k
        V(sc, (x, 1.15, 2.7), (0.5, 2.3, 0.5), ['#2f7fd6', '#3a8ae6'][k % 2], 'ribs')
        V(sc, (x + 0.15, 1.3, 2.44), (0.05, 0.2, 0.02), '#d0d8e0', 'metal')
    V(sc, (-3.9, 1.5, 1.2), (0.1, 3.0, 2.6), '#e8eef2')
    for k in range(6):                                                                       # floor tiles stripe
        V(sc, (-3.2 + 1.3 * k, 0.005, 0.4), (0.6, 0.01, 0.6), '#b8a888')


def bedroom_n(sc, t, night=False, twin=False):
    wall = '#c9a6d8' if not twin else '#a8d8c0'
    room(sc, wall, '#8a6a4a')
    V(sc, (-1.0, 0.3, 1.6), (2.2, 0.6, 1.4), '#7a5232', 'plank')
    V(sc, (-1.0, 0.65, 1.6), (2.1, 0.14, 1.3), '#f4f1ea')
    V(sc, (-1.0, 0.75, 1.35), (2.0, 0.12, 0.9), '#a98bff' if not twin else '#ffd23f', 'stripe', '#8a6ae0' if not twin else '#e0b020')
    V(sc, (-1.0, 1.3, 2.25), (2.2, 1.2, 0.1), '#7a5232', 'plank')
    for k in range(9):                                                                                     # fairy lights
        x = -2.8 + 0.7 * k
        sc.ell((x, 3.2 - 0.12 * math.sin(k * 0.9), 2.85), (0.05, 0.05, 0.05), ['#ffd77a', '#ff8fd1', '#9fe3ff'][k % 3], EMIT)
        if night:
            glow(sc, (x, 3.2, 2.8), 0.2, (1.0, 0.85, 0.6), 0.2)
    V(sc, (1.6, 2.0, 2.9), (1.4, 1.2, 0.06), '#f4f2ec')
    V(sc, (1.6, 2.0, 2.86), (1.2, 1.0, 0.02), '#30406a' if night else '#8fc3e6', 'clean')
    if twin:                                                                                               # the 7th grade photo
        V(sc, (-2.3, 2.55, 2.86), (1.0, 0.75, 0.04), '#8a5a33', 'plank')
        V(sc, (-2.3, 2.6, 2.83), (0.86, 0.55, 0.02), '#ffe9c8', 'clean')
        for sx, hc, sk in ((-0.2, '#1a1410', '#c98a5c'), (0.2, '#c94d1a', '#f2c9a8')):
            V(sc, (-2.3 + sx, 2.58, 2.81), (0.16, 0.2, 0.01), ['#a98bff', '#5fd3a0'][sx > 0])
            V(sc, (-2.3 + sx, 2.75, 2.81), (0.13, 0.13, 0.01), sk)
            V(sc, (-2.3 + sx, 2.83, 2.805), (0.15, 0.05, 0.01), hc)
        label(sc, (-2.3, 2.24, 2.82), '7TH GRADE', 0.08, (0.3, 0.2, 0.1))
    else:
        V(sc, (-2.6, 2.3, 2.86), (0.8, 1.1, 0.03), '#ff8fd1', 'clean')
        label(sc, (-2.6, 2.3, 2.83), 'MAIN CHARACTER', 0.07, (1, 1, 1))
    V(sc, (1.0, 0.4, 1.9), (0.6, 0.8, 0.6), '#8a5a33', 'plank')
    V(sc, (1.0, 0.92, 1.9), (0.3, 0.24, 0.16), '#e8322b')
    V(sc, (1.0, 0.92, 1.81), (0.22, 0.1, 0.01), '#7dff9a', glow=True)
    label(sc, (1.0, 0.92, 1.79), '11:58' if night else '4:12', 0.07, (0.1, 0.3, 0.1))


def pedestrians(sc, t, seed, n=10, xr=(-8, 8), ghosts=True, near=-2.2, far=4.6, avoid=None):
    """townspeople walking both sidewalks; most have one or two little ghosts trailing them (they left someone on read)."""
    rng = np.random.default_rng(seed)
    for k in range(n):
        lane = k % 2
        z = [FRONT_Z, BACK_Z][lane]
        if z < near or z > far:
            continue
        dirn = 1 if lane == 0 else -1
        sp = 0.6 + 0.2 * (k % 3)
        span = xr[1] - xr[0]
        x = (xr[0] + (k * 2.3 + dirn * sp * t) % span)
        if avoid is not None and abs(x - avoid[0]) < avoid[1] and z < avoid[2]:
            continue
        p = rperson(rng)
        noob(sc, (x, 0.12, z), 0.8, dirn * 0.5, walk=t * 8 * sp + k, swing=1.0,
             mood=['flat', 'smile', 'flat', 'sad'][k % 4], look=(dirn * 0.6, 0), **p)
        if ghosts and k % 3 != 2:
            for j in range(1 + (k % 2)):
                ghost(sc, (x - dirn * (0.7 + 0.45 * j), 1.3 + 0.2 * j, z + 0.3), 0.32, t, k * 3 + j, yaw=-dirn * 0.4,
                      look=(dirn, 0))
        if k % 4 == 1:
            vc.dog(sc, (x + dirn * 0.6, 0.12, z - 0.3), 0.5, -dirn * 1.2, fur=['#c98a4b', '#f2f2f2', '#3b2a20'][k % 3], t=t * 2)


# ---------------------------------------------------------------- shot plan
KIND, FOG, DIST, UI = {}, {}, {}, {}
for _k in [(5, 0), (5, 1), (6, 0), (6, 1), (7, 0), (8, 0)]:
    KIND[_k] = 'night'
for _k in [(8, 1), (9, 0), (9, 1), (10, 0), (10, 1), (11, 0), (11, 1)]:
    KIND[_k] = 'porch'
KIND[(12, 0)] = 'cozy'
KIND[(12, 1)] = 'cozy'
KIND[(4, 1)] = 'cozy'
FOG.update({(1, 1): 0.45, (1, 0): 0.2, (5, 1): 0.25, (6, 0): 0.35, (6, 1): 0.35, (7, 0): 0.3, (8, 0): 0.3, (8, 1): 0.3,
            (9, 0): 0.3, (9, 1): 0.25, (10, 1): 0.25, (11, 0): 0.22, (11, 1): 0.12})
DIST.update({(0, 0): 1.0, (5, 0): 1.0, (0, 1): 2.1, (2, 0): 2.0, (2, 1): 1.0, (1, 0): 1.6, (1, 1): 1.0, (3, 0): 1.6,
             (3, 1): 1.5, (4, 0): 1.6, (4, 1): 1.0, (5, 1): 1.9, (6, 0): 1.0, (6, 1): 1.0, (7, 0): 2.1, (8, 0): 1.0,
             (8, 1): 1.0, (9, 0): 1.0, (9, 1): 1.0, (10, 0): 1.0, (10, 1): 1.0, (11, 0): 1.0, (11, 1): 1.0, (12, 0): 1.6,
             (12, 1): 1.0, (13, 0): 2.0, (13, 1): 2.0, (14, 0): 2.1, (14, 1): 1.6})
UI.update({(4, 1): 'muted', (10, 0): 'last', (12, 1): 'reply'})


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.8)

    def b(t):
        LIGHT['kind'] = KIND.get((i, part), 'day')
        sc, c, g, fov = inner(t)
        mark_glow(sc)
        c, g = np.array(c, float), np.array(g, float)
        return sc, tuple(g + (c - g) * F), tuple(g), fov
    return b


def _build(i, part, dur, off):
    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        sc = Scene(); sc.labels = []; sc.glows = []; sc.beams = []; u = t / max(dur, 0.1)
        sc.fog = FOG.get((i, part), 0.0)
        # ---------------- 0-1: the rule and the town
        if i == 0 and part == 0:            # island -> a guy reads "can u help me move sat?" ... and pockets it
            day_street(sc, t, 0); pedestrians(sc, t, 1, n=12, near=1.0)
            crowd(sc, t, 2, n=10, xr=(-8, 8), pets=0.6, near=1.0, far=6)
            a = noob(sc, (0.2, 0.12, -1.9), 0.92, 0.2, mood='flat', arm=0.1, arm2=1.0, hold=0.8, look=(0.2, -0.4), lid=0.3,
                     **MOVER)
            hold_phone(sc, a, 1.4, 0.9, 0.0)
            if t > dur - 1.4:
                label(sc, (0.6, 2.75, -1.9), 'can u help me move sat?', 0.17, kind='bubble')
            vc.dog(sc, (1.3, 0.12, -2.1), 0.6, -0.6, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t, look=(-0.8, 0.3))
            return (sc,) + zoom_in(t, dur, (0.5, 2.1, -6.3), (0.3, 1.5, -1.9))
        if i == 0 and part == 1:            # he pockets it - pop, a ghost appears and follows him
            day_street(sc, t, 0); pedestrians(sc, t, 3, n=12, near=1.0)
            x = 0.0 + 0.5 * u
            noob(sc, (x, 0.12, -1.9), 0.92, -0.9 + 0.9 * ease(u * 2 - 0.6), walk=t * 6, swing=0.6,
                 mood='smug' if u < 0.55 else 'flat', look=(-0.8 if u > 0.55 else 0.3, 0.1), **MOVER)
            ghost(sc, (x - 1.0, 2.2, -1.5), 0.65, t, 0, yaw=0.3, pop=min(1, max(0, (t - 0.35) / 0.3)), look=(0.6, -0.2))
            if u > 0.6:
                label(sc, (x + 0.2, 2.9, -1.9), 'not now', 0.17, kind='bubble')
            vc.dog(sc, (x + 1.1, 0.12, -2.1), 0.6, -0.9, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t, look=(-0.9, 0.3))
            return (sc,) + cam((x + 0.6, 2.0, -5.0), (x - 0.1, 1.5, -1.9), t, dur, 0.15, 0.006, 48)
        if i == 1 and part == 0:            # the mayor at his desk, buried in ghosts
            office(sc, t)
            a = noob(sc, (0.0, 0.0, 1.75), 1.0, 0.0, mood='flat', arm=0.6, arm2=0.6, hold=0.5, look=(0.1, -0.3), lid=0.35, **MAYOR)
            for j, (gx, gy, gz) in enumerate(((-1.4, 1.9, 1.7), (-2.2, 2.3, 2.2), (1.3, 2.0, 1.6), (2.2, 2.5, 2.2),
                                             (-0.9, 2.9, 2.3), (0.9, 3.0, 2.3), (-2.8, 1.2, 1.2), (2.9, 1.3, 1.3),
                                             (-1.7, 1.15, 0.5), (1.7, 1.15, 0.5), (0.0, 3.3, 2.5))):
                ghost(sc, (gx, gy, gz), 0.45, t, j, yaw=0.3 * gx, look=(-gx * 0.3, -0.3))
            return (sc,) + cam((0.3, 2.3, -2.3), (0.0, 2.0, 1.6), t, dur, 0.2, 0.004, 48)
        if i == 1 and part == 1:            # outside: town hall is mostly fog - ghosts pour out of it
            plaza(sc, t, 5)
            crowd(sc, t, 6, n=10, xr=(-8, 8), pets=0.6, near=-2.5, far=5.0, walking=False, look_at=(0, 0.6),
                  mood='shock', avoid=(0, 4.5, 4.0))
            rng = np.random.default_rng(8)
            for j in range(22):
                gx, gy = rng.uniform(-4.2, 4.2), rng.uniform(0.6, 5.5)
                gz = rng.uniform(3.6, 4.6)
                ghost(sc, (gx + 0.2 * math.sin(t + j), gy + 0.15 * t, gz), rng.uniform(0.6, 0.85), t, j, yaw=0.0,
                      look=(0, -0.3))
            for k in range(4):
                bird(sc, (-3 + 2 * k + 0.5 * t, 4.5 + 0.2 * math.sin(t * 3 + k), 3.8), 0.45, t=t) if False else None
            return (sc,) + cam((0.0, 2.6, -6.2), (0.0, 2.6, 4.0), t, dur, 0.12, 0.006, 52)
        # ---------------- 2-4: Nadia
        if i == 2 and part == 0:            # Nadia walks by, phone buzzes, she pockets it: two more ghosts join the cape
            day_street(sc, t, 9); pedestrians(sc, t, 10, n=10, near=1.0)
            x = -0.6 + 0.9 * u
            a = noob(sc, (x, 0.12, -1.9), 0.92, -0.35, walk=t * 7, swing=0.8, mood='smug', arm=0.1, arm2=1.0, hold=0.8,
                     look=(0.3, -0.3), lid=0.25, **NADIA)
            hold_phone(sc, a, 1.3, 0.9, 0.0)
            cape(sc, (x, 0.12, -1.9), t, 5)
            for j in range(2):
                ghost(sc, (x - 0.55 - 0.4 * j, 2.6 + 0.25 * j, -1.5), 0.38, t, 20 + j, pop=min(1, max(0, (t - 0.5 - 0.3 * j) / 0.3)))
            return (sc,) + cam((x + 0.9, 2.1, -5.2), (x - 0.3, 1.55, -1.9), t, dur, 0.12, 0.006, 48)
        if i == 2 and part == 1:            # grandpa on the porch: "how's school?" - a tiny ghost with glasses pops by her
            porch_set(sc, t)
            a = noob(sc, (-2.6, 0.62, 2.35), 0.9, 0.2, sit=True, mood='smile', arm=0.1, arm2=1.0, hold=0.8, look=(0.6, -0.2),
                     **GRANDPA)
            hold_phone(sc, a, 1.3, 0.9, 0.0)
            if t > 0.15:
                label(sc, (-2.4, 3.0, 2.2), "how's school?", 0.2, kind='bubble')
            x = -0.3 + 0.9 * u
            noob(sc, (x, 0.04, -0.3), 0.92, 0.5, walk=t * 7, swing=0.8, mood='flat', look=(0.5, 0), **NADIA)
            cape(sc, (x, 0.04, -0.3), t, 7)
            ghost(sc, (x - 0.6, 2.55, -0.15), 0.3, t, 40, glasses=True, pop=min(1, max(0, (t - 0.7) / 0.3)), look=(0.6, 0))
            vc.cat(sc, (-1.6, 0.6, 1.9), 0.6, 0.3, fur='#555555', t=t, lid=0.4)
            return (sc,) + cam((-0.8, 2.6, -7.8), (-0.9, 1.7, 0.6), t, dur, 0.12, 0.004, 52)
        if i == 3 and part == 0:            # school hallway: the cape; everybody turns to look
            school_hall(sc, t)
            x = -1.0 + 1.2 * u
            noob(sc, (x, 0.0, 0.9), 0.92, -1.1, walk=t * 7, swing=0.9, mood='smug', look=(0.6, 0.1), lid=0.2, **NADIA)
            cape(sc, (x, 0.0, 0.9), t, 9, s=0.45)
            rng = np.random.default_rng(12)
            for k, (px, pz) in enumerate(((-3.0, 2.0), (2.3, 2.0), (3.2, 1.6), (-2.0, 2.1))):
                noob(sc, (px, 0.0, pz), 0.85, 0.6 if px < 0 else -0.6, mood='shock', look=(x - px, 0.2),
                     pose='point' if k == 1 else None, **rperson(rng))
            return (sc,) + cam((x + 0.6, 1.9, -3.2), (x - 0.2, 1.7, 1.0), t, dur, 0.12, 0.006, 52)
        if i == 3 and part == 1:            # low angle: she calls it aura
            school_hall(sc, t)
            noob(sc, (0.0, 0.0, 1.0), 0.95, 0.0, mood='smug', look=(0, 0.2), lid=0.2, talk=0.0, pose='shrug', **NADIA)
            for j in range(10):
                side = 1 if j % 2 else -1
                row = j // 2
                ghost(sc, (side * (0.75 + 0.35 * row), 1.6 + 0.35 * row, 1.5 + 0.15 * row), 0.42, t, j, yaw=-side * 0.3)
            rng = np.random.default_rng(13)
            for k, px in enumerate((-3.1, 3.1)):
                noob(sc, (px, 0.0, 2.1), 0.85, 0.5 * -np.sign(px), pose='cheer', mood='smile', **rperson(rng))
            return (sc,) + cam((0.3, 0.9, -2.4), (0.0, 2.0, 1.0), t, dur, 0.18, 0.004, 52)
        if i == 4 and part == 0:            # her room: on the bed scrolling, ghosts hanging around like furniture
            bedroom_n(sc, t)
            a = noob(sc, (-0.6, 0.55, 1.45), 0.9, 0.1, sit=True, mood='flat', arm=0.1, arm2=1.0, hold=0.8, look=(0.2, -0.4),
                     lid=0.3, **NADIA)
            hold_phone(sc, a, 1.3, 0.9, 0.2)
            for j, (gx, gy, gz) in enumerate(((-2.4, 1.8, 2.2), (0.6, 2.3, 2.3), (1.9, 1.6, 1.5), (-1.8, 2.9, 2.5),
                                             (2.4, 2.8, 2.4), (0.0, 3.1, 2.5))):
                ghost(sc, (gx, gy, gz), 0.42, t, j, yaw=-0.2 * gx, look=(-gx * 0.3, -0.3))
            vc.cat(sc, (0.35, 0.85, 1.7), 0.55, -0.4, fur='#ff9a3c', t=t, lid=0.5)
            return (sc,) + cam((0.2, 2.1, -2.2), (-0.4, 1.6, 1.4), t, dur, 0.18, 0.004, 50)
        if i == 4 and part == 1:            # (phone UI over her dim room) - one chat, muted since 7th grade: Twin
            bedroom_n(sc, t, night=True)
            a = noob(sc, (-0.6, 0.55, 1.45), 0.9, 0.1, sit=True, mood='sad', arm=0.1, arm2=1.0, hold=0.8, look=(0.2, -0.4),
                     **NADIA)
            hold_phone(sc, a, 1.3, 0.9, 0.3)
            return (sc,) + cam((0.0, 2.0, -1.6), (-0.5, 1.8, 1.4), t, dur, 0.1, 0.003, 50)
        # ---------------- 5-8: the night walk
        if i == 5 and part == 0:            # night island -> Nadia walking to the after-party, cape glowing
            night_street(sc, t, 14)
            x = -0.4 + 0.6 * u
            a = noob(sc, (x, 0.12, -1.9), 0.92, -0.6, walk=t * 7, swing=0.8, mood='smug', arm=0.1, arm2=1.0, hold=0.8,
                     look=(0.5, -0.1), **NADIA)
            hold_phone(sc, a, 1.3, 0.9, 0.35)
            cape(sc, (x, 0.12, -1.9), t, 7, halo=0.12)
            return (sc,) + zoom_in(t, dur, (0.6, 2.1, -6.0), (x, 1.5, -1.9), start_c=(8, 38, -26))
        if i == 5 and part == 1:            # the streetlights go out, one by one
            night_street(sc, t, 14, out_after=(0.2, 0.35, -8.0, 1))
            noob(sc, (0.2, 0.12, -1.9), 0.92, 0.0, mood='shock', look=(0.2, 0.9), arm=0.15, **NADIA)
            cape(sc, (0.2, 0.12, -1.9), t, 7, halo=0.12, mood='scared')
            if t > 0.6:
                label(sc, (0.5, 2.8, -1.9), 'hello??', 0.17, kind='bubble')
            return (sc,) + cam((0.6, 1.4, -5.2), (0.2, 2.2, -1.9), t, dur, 0.15, 0.004, 52)
        if i == 6 and part == 0:            # over her shoulder: something huge, pale, between the houses
            night_street(sc, t, 15, out_after=(-9, 0.1, -20, 1))
            noob(sc, (2.6, 0.12, -1.9), 0.92, math.pi - 0.3, mood='scared', look=(0, 0.3), **NADIA)
            cape(sc, (2.6, 0.12, -1.9), t, 5, halo=0.1, mood='scared', dirx=1.0)
            giant(sc, (-1.2 + 0.3 * u, 0.0, 9.8), 3.0, t, mood='flat', look=(0.3, -0.5), halo=0.12)
            return (sc,) + cam((2.7, 2.5, -6.6), (-0.6, 3.0, 6.0), t, dur, 0.18, 0.004, 48)
        if i == 6 and part == 1:            # taller than the bakery
            night_street(sc, t, 16, out_after=(-9, 0.1, -20, 1), bakery=0.0)
            giant(sc, (0.3, 0.2 + 0.4 * ease(u), 7.6), 3.4, t, mood='flat', look=(0.4, -0.7), halo=0.12)
            noob(sc, (-1.4, 0.12, -1.9), 0.92, math.pi + 0.4, mood='scared', look=(0, 0.6), **NADIA)
            cape(sc, (-1.4, 0.12, -1.9), t, 5, halo=0.1, mood='scared', dirx=1.0)
            return (sc,) + cam((3.2, 1.2, -7.0), (0.8, 3.8, 5.0), t, dur, 0.12, 0.004, 54)
        if i == 7:                          # even her little ghosts hid behind her
            night_street(sc, t, 17, out_after=(-9, 0.1, -20, 1))
            noob(sc, (0.0, 0.12, -1.9), 0.95, 0.15, mood='scared', look=(0.4, 0.2), arm=0.3, arm2=0.3, **NADIA)
            for j, (gx, gy) in enumerate(((-0.7, 0.45), (0.7, 0.5), (-0.68, 1.3), (0.72, 1.35), (0.0, 2.95))):
                peek = 0.12 * math.sin(t * 2 + j)
                ghost(sc, (gx + np.sign(gx) * peek, gy, -1.55), 0.34, t, j, yaw=np.sign(gx) * 0.5, mood='scared',
                      shake=1.0, look=(-np.sign(gx) * 0.6, 0.2))
            return (sc,) + cam((0.3, 1.5, -4.2), (0.0, 1.5, -1.9), t, dur, 0.22, 0.004, 50)
        if i == 8 and part == 0:            # she ran. it floated.
            night_street(sc, t, 18, out_after=(-9, 0.1, -20, 1))
            x = -2.0 + 3.2 * u
            noob(sc, (x, 0.12, -1.9), 0.92, -math.pi / 2 + 0.3, walk=t * 14, swing=1.4, mood='scared', look=(-0.6, 0.1),
                 arm=0.5, arm2=0.5, **NADIA)
            cape(sc, (x, 0.12, -1.9), t, 5, halo=0.1, mood='scared', lift=1.0)
            giant(sc, (x - 4.2, 0.3, 2.3), 2.0, t, mood='smile', look=(0.6, -0.3), halo=0.1)
            return (sc,) + swoop((x - 0.8, 2.3, -7.9), (x + 0.4, 2.4, -7.6), (x - 1.0, 2.0, 0.0), (x - 0.6, 2.0, 0.0),
                                 t, dur, 52, 0.01)
        if i == 8 and part == 1:            # politely, all the way to her porch: it waits at the sidewalk
            porch_set(sc, t, night=True)
            noob(sc, (1.7, 0.6, 1.9), 0.92, math.pi - 0.4, mood='scared', look=(0, 0.3), pose='knock' if u < 0.6 else None,
                 **NADIA)
            cape(sc, (1.7, 0.6, 1.9), t, 5, halo=0.1, mood='scared', dirx=1.0, lift=1.1)
            giant(sc, (-1.5, 0.0, -0.8), 1.5, t, mood='smile', look=(0.7, 0.0), halo=0.12, bow=0.4 * ease(u * 2))
            if u > 0.35:
                label(sc, (-1.6, 3.9, -0.8), '...', 0.3, kind='bubble')
            return (sc,) + cam((0.8, 2.6, -8.3), (-0.5, 2.0, 0.4), t, dur, 0.12, 0.004, 56)
        # ---------------- 9-11: the reveal, the choice
        if i == 9 and part == 0:            # it wasn't one ghost - it looms over the porch rail
            porch_set(sc, t, night=True)
            giant(sc, (-1.4, 0.0, -0.6), 1.6, t, mood='flat', look=(0.7, -0.4), halo=0.1)
            noob(sc, (1.6, 0.6, 1.6), 0.92, 0.9, mood='shock', look=(-0.8, 0.5), **NADIA)
            return (sc,) + cam((0.9, 1.0, -7.0), (-0.5, 2.4, 0.2), t, dur, 0.18, 0.004, 58)
        if i == 9 and part == 1:            # it's 300 texts from Twin: every lump is a message
            porch_set(sc, t, night=True)
            giant(sc, (0.0, 0.0, -0.4), 1.8, t, mood='sad', look=(0.0, -0.3), texts=True, halo=0.08)
            return (sc,) + cam((0.0, 2.4, -8.4), (0.0, 2.2, -0.4), t, dur, 0.16, 0.004, 52)
        if i == 10 and part == 0:           # (phone UI) the last one: ok. i'll stop texting.
            porch_set(sc, t, night=True)
            noob(sc, (0.0, 0.6, 1.5), 0.92, 0.0, mood='sad', look=(0, -0.4), arm=0.1, arm2=1.0, hold=0.8, **NADIA)
            return (sc,) + cam((0.0, 2.2, -2.5), (0.0, 1.9, 1.5), t, dur, 0.1, 0.003, 50)
        if i == 10 and part == 1:           # sent tonight. high angle: Nadia on the step, the ghost's sad eyes above
            porch_set(sc, t, night=True)
            a = noob(sc, (0.0, 0.36, 1.05), 0.92, 0.0, sit=True, mood='sad', look=(0, -0.5), arm=0.1, arm2=1.0, hold=0.8,
                     **NADIA)
            hold_phone(sc, a, 1.3, 0.9, 0.35)
            giant(sc, (-1.5, 0.0, -0.6), 1.5, t, mood='sad', look=(0.8, -0.8), halo=0.06)
            return (sc,) + cam((1.0, 6.2, -6.2), (-0.6, 1.4, 0.6), t, dur, 0.15, 0.003, 54)
        if i == 11 and part == 0:           # the party texts her. she sits down instead.
            porch_set(sc, t, night=True)
            sit = u > 0.5
            a = noob(sc, (0.0, 0.36 if sit else 0.6, 1.05 if sit else 1.4), 0.92, 0.0, sit=sit, mood='flat', look=(0, -0.4),
                     arm=0.1, arm2=1.0, hold=0.8, **NADIA)
            hold_phone(sc, a, 1.3, 0.9, 0.35)
            if u < 0.55:
                label(sc, (0.5, 2.9, 1.2), 'AFTER-PARTY: where r u??', 0.17, kind='bubble')
            giant(sc, (-1.5, 0.0, -0.8), 1.5, t, mood='sad', look=(0.8, -0.5), halo=0.06)
            return (sc,) + cam((1.2, 2.4, -7.8), (-0.5, 1.9, 0.5), t, dur, 0.15, 0.004, 54)
        if i == 11 and part == 1:           # she answers every one - bubbles pop off, it shrinks, waves, goes (held beat)
            porch_set(sc, t, night=True)
            a = noob(sc, (0.3, 0.36, 1.05), 0.92, -0.25, sit=True, mood='sad' if u < 0.6 else 'smile', look=(-0.4, -0.2 + 0.6 * ease(u * 2 - 1)),
                     arm=0.1, arm2=1.0, hold=0.8, **NADIA)
            hold_phone(sc, a, 1.3, 0.9, 0.35)
            pp = ease(u / 0.8)
            gy = 0.0 + 2.5 * ease((u - 0.82) / 0.18)
            if u < 0.97:
                giant(sc, (-1.5, gy, -0.8), 1.5, t, mood='smile' if pp > 0.6 else 'sad', look=(0.6, -0.2), pop=pp,
                      wave=ease((u - 0.7) / 0.15), halo=0.08 * (1 - pp) + 0.05)
            return (sc,) + cam((1.2, 2.4, -7.8), (-0.5, 1.9, 0.5), t, dur, 0.22, 0.003, 54)
        # ---------------- 12-14: after
        if i == 12 and part == 0:           # Twin, across town, phone already open: types back instantly
            bedroom_n(sc, t, night=True, twin=True)
            a = noob(sc, (-0.5, 0.55, 1.45), 0.9, 0.1, sit=True, mood='shock' if u < 0.4 else 'smile', arm=0.1, arm2=1.0,
                     hold=0.8, look=(0.2, -0.4), **TWIN)
            hold_phone(sc, a, 1.3, 0.9, 0.35)
            vc.dog(sc, (0.5, 0.85, 1.8), 0.5, -0.4, fur='#e8b85a', belly='#fbe6c0', ear='#c98a3a', t=t)
            return (sc,) + cam((0.3, 2.0, -2.0), (-0.6, 1.9, 1.6), t, dur, 0.18, 0.004, 50)
        if i == 12 and part == 1:           # (phone UI) sorry, twin. -> hi twin.
            bedroom_n(sc, t, night=True, twin=True)
            noob(sc, (-0.5, 0.55, 1.45), 0.9, 0.1, sit=True, mood='smile', arm=0.1, arm2=1.0, hold=0.8, look=(0.2, -0.4), **TWIN)
            return (sc,) + cam((0.0, 2.0, -1.6), (-0.5, 1.8, 1.4), t, dur, 0.1, 0.003, 50)
        if i == 13 and part == 0:           # day, school: Nadia answering everyone, walking with Twin, no cape
            school_hall(sc, t, banner='HAPPY NEW YEAR')
            x = -0.9 + 0.8 * u
            a = noob(sc, (x, 0.0, 0.9), 0.92, -0.9, walk=t * 7, swing=0.8, mood='smile', arm=0.1, arm2=1.0, hold=0.8,
                     look=(0.3, -0.3), **NADIA)
            hold_phone(sc, a, 1.3, 0.9, 0.0)
            noob(sc, (x - 1.5, 0.0, 1.2), 0.9, -0.9, walk=t * 7 + 1, swing=0.8, mood='smile', look=(0.8, 0.1), **TWIN)
            rng = np.random.default_rng(21)
            for k, px in enumerate((1.9, 3.0)):
                noob(sc, (px, 0.0, 2.0), 0.85, -0.5, pose='wave', mood='shock' if k else 'smile', look=(x - px, 0.2), **rperson(rng))
            if u > 0.3:
                label(sc, (2.4, 2.6, 2.0), 'she replied??', 0.17, kind='bubble')
            return (sc,) + cam((x + 0.5, 1.9, -3.0), (x + 0.2, 1.6, 1.0), t, dur, 0.12, 0.005, 52)
        if i == 13 and part == 1:           # no cape. zero aura. (she shrugs; Twin laughs)
            school_hall(sc, t, banner='HAPPY NEW YEAR')
            noob(sc, (0.55, 0.0, 1.0), 0.95, -0.2, mood='smile', look=(-0.3, 0.2), pose='shrug', **NADIA)
            noob(sc, (-0.95, 0.0, 1.2), 0.92, 0.3, **laugh(t, 1, 0.6), **TWIN)
            return (sc,) + cam((0.0, 2.0, -2.5), (-0.1, 1.7, 1.0), t, dur, 0.16, 0.004, 52)
        if i == 14 and part == 0:           # one ghost still follows her: tiny, with glasses
            day_street(sc, t, 22); pedestrians(sc, t, 23, n=8, near=1.0)
            x = -0.8 + 0.9 * u
            noob(sc, (x, 0.12, -1.9), 0.92, -0.7, walk=t * 7, swing=0.8, mood='smile', look=(-0.6, 0.0), **NADIA)
            noob(sc, (x + 1.45, 0.12, -1.9), 0.9, -0.9, walk=t * 7 + 1, swing=0.8, mood='smile', look=(-0.7, 0.0), **TWIN)
            ghost(sc, (x - 1.1, 2.2, -1.6), 0.42, t, 40, glasses=True, yaw=0.3, look=(0.7, 0))
            label(sc, (x - 1.1, 2.85, -1.6), "how's school?", 0.09, (0.35, 0.35, 0.5))
            return (sc,) + cam((x + 0.5, 1.8, -5.0), (x - 0.1, 1.5, -1.9), t, dur, 0.15, 0.005, 48)
        if i == 14 and part == 1:           # mine. grandpa on the porch, phone out, still waiting. (dry button)
            porch_set(sc, t)
            a = noob(sc, (-2.6, 0.62, 2.35), 0.92, 0.35, sit=True, mood='flat', arm=0.1, arm2=1.0, hold=0.8,
                     look=(0.4, -0.3), lid=0.2, **GRANDPA)
            hold_phone(sc, a, 1.3, 0.9, 0.0)
            if u > 0.45:
                label(sc, (-2.5, 3.05, 2.2), 'she seems busy', 0.18, kind='bubble')
            vc.cat(sc, (-1.7, 0.98, 2.3), 0.6, 0.3, fur='#555555', t=t, lid=0.5)
            return (sc,) + cam((-1.3, 2.2, -1.6), (-2.5, 1.6, 2.3), t, dur, 0.2, 0.004, 48)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (1, 0): [('2,817 UNREAD', 0.5, 0.5, 0.15, 9, (1.0, 0.4, 0.4), 110, -0.06)],
    (3, 1): [('+1000 AURA', 0.5, 0.3, 0.1, 9, (0.78, 0.5, 1.0), 120, -0.06)],
    (9, 1): [('300 UNREAD', 0.5, 0.13, 0.15, 9, (0.7, 0.8, 1.0), 120, 0.05)],
    (13, 1): [('0 AURA', 0.72, 0.45, 0.5, 9, (0.6, 0.6, 0.65), 140, 0.1)],
    (14, 1): [('LEFT ON READ', 0.5, 0.86, 0.3, 9, (0.85, 0.85, 0.9), 100, -0.05)],
}


# ---------------------------------------------------------------- 2D phone screens (UI shots)
def _rr(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def _txt(ctx, x, y, s, size, col, bold=True):
    ctx.select_font_face('Poppins', 0, 1 if bold else 0); ctx.set_font_size(size)
    ctx.move_to(x, y); ctx.set_source_rgb(*col); ctx.show_text(s)
    return ctx.text_extents(s)


def _msg(ctx, y, s, mine, size=40, a=1.0):
    ctx.select_font_face('Poppins', 0, 0); ctx.set_font_size(size)
    e = ctx.text_extents(s)
    w, h = e[4] + 56, size * 1.9
    x = PX1 - 40 - w if mine else PX0 + 40
    ctx.push_group()
    _rr(ctx, x, y, w, h, h / 2)
    ctx.set_source_rgb(*((0.2, 0.55, 1.0) if mine else (0.9, 0.9, 0.93))); ctx.fill()
    ctx.move_to(x + 28, y + h / 2 + e[3] / 2 - 4)
    ctx.set_source_rgb(*((1, 1, 1) if mine else (0.1, 0.1, 0.12))); ctx.show_text(s)
    ctx.pop_group_to_source(); ctx.paint_with_alpha(a)
    return h


PX0, PX1, PY0, PY1 = 150, 930, 150, 1230


def phone_ui(ctx, kind, t, dur):
    k = ease(t / 0.25)
    ctx.save()
    ctx.set_source_rgba(0, 0, 0, 0.45 * k); ctx.paint()
    ctx.translate(0, (1 - k) * 200)
    _rr(ctx, PX0 - 26, PY0 - 26, PX1 - PX0 + 52, PY1 - PY0 + 52, 80); ctx.set_source_rgb(0.08, 0.08, 0.1); ctx.fill()
    _rr(ctx, PX0, PY0, PX1 - PX0, PY1 - PY0, 60); ctx.set_source_rgb(0.98, 0.98, 1.0); ctx.fill()
    ctx.save(); _rr(ctx, PX0, PY0, PX1 - PX0, PY1 - PY0, 60); ctx.clip()
    _txt(ctx, PX0 + 60, PY0 + 70, '11:58' if kind != 'muted' else '4:12', 34, (0.1, 0.1, 0.12))
    if kind == 'muted':
        _txt(ctx, PX0 + 50, PY0 + 170, 'Chats', 64, (0.1, 0.1, 0.12))
        rows = [('Kai', 'u coming fri??', '14', False), ('after-party', 'who is bringing speakers', '88', False),
                ('Grandpa', "how's school?", '1', False), ('Twin', 'saw ur game!!', '299', True),
                ('Mom', 'dinner at 6', '3', False)]
        for j, (nm, pv, n_, muted) in enumerate(rows):
            y = PY0 + 240 + 170 * j
            hi = muted and t > 0.5
            if hi:
                _rr(ctx, PX0 + 20, y - 10, PX1 - PX0 - 40, 165, 30); ctx.set_source_rgb(1.0, 0.93, 0.75); ctx.fill()
            ctx.arc(PX0 + 100, y + 60, 48, 0, 2 * math.pi)
            ctx.set_source_rgb(*[(0.6, 0.7, 1.0), (1.0, 0.7, 0.4), (0.8, 0.65, 0.5), (0.37, 0.83, 0.63), (1.0, 0.6, 0.7)][j]); ctx.fill()
            _txt(ctx, PX0 + 175, y + 50, nm, 44, (0.1, 0.1, 0.12))
            _txt(ctx, PX0 + 175, y + 100, pv, 30, (0.45, 0.45, 0.5), bold=False)
            ctx.select_font_face('Poppins', 0, 1); ctx.set_font_size(30)
            e = ctx.text_extents(n_)
            bw = max(56, e[4] + 30)
            _rr(ctx, PX1 - 50 - bw, y + 30, bw, 52, 26)
            ctx.set_source_rgb(*((0.6, 0.6, 0.65) if muted else (1.0, 0.25, 0.3))); ctx.fill()
            _txt(ctx, PX1 - 50 - bw / 2 - e[4] / 2, y + 67, n_, 30, (1, 1, 1))
            if muted:
                e2 = _txt(ctx, PX0 + 175 + 44 * 2.4, y + 50, 'muted', 28, (0.55, 0.55, 0.6), bold=False)
                if hi:
                    _txt(ctx, PX0 + 175, y + 140, 'muted since 7th grade', 26, (0.75, 0.35, 0.2))
    else:
        if kind == 'last':
            msgs = [('happy bday!!', 0), ('good luck at tryouts', 0), ('miss u', 0), ('u ok?', 0), ('ok.', 0)]
            scroll = 120 * ease((t - 0.2) / 1.0)
            y = PY0 + 300 - scroll
            for s, _m in msgs:
                y += _msg(ctx, y, s, False, 40, 0.55) + 24
            a_ = ease((t - 0.6) / 0.3)
            if a_ > 0:
                h = _msg(ctx, y + 10, "ok. i'll stop texting.", False, 48, a_)
                _txt(ctx, PX0 + 50, y + h + 70, 'sent 11:58 PM', 30, (0.5, 0.5, 0.55))
        else:
            y = PY0 + 280
            for s in ('miss u', "ok. i'll stop texting."):
                y += _msg(ctx, y, s, False, 40, 0.5) + 24
            y += 20
            a1 = ease((t - 0.1) / 0.2)
            if a1 > 0:
                y += _msg(ctx, y, 'sorry, twin.', True, 48, a1) + 14
                _txt(ctx, PX1 - 150, y + 30, 'Seen', 28, (0.5, 0.5, 0.55))
                y += 60
            tt = t - 0.55
            if 0 < tt < 0.9:
                _rr(ctx, PX0 + 40, y, 150, 76, 38); ctx.set_source_rgb(0.9, 0.9, 0.93); ctx.fill()
                for j in range(3):
                    ctx.arc(PX0 + 80 + 35 * j, y + 38 + 8 * math.sin(tt * 14 - j), 11, 0, 2 * math.pi)
                    ctx.set_source_rgb(0.55, 0.55, 0.6); ctx.fill()
            elif tt >= 0.9:
                h = _msg(ctx, y, 'hi twin.', False, 52, ease((tt - 0.9) / 0.2))
                _txt(ctx, PX0 + 50, y + h + 46, '4 seconds later', 28, (0.5, 0.5, 0.55))
    if kind != 'muted':
            ctx.rectangle(PX0, PY0 + 100, PX1 - PX0, 120); ctx.set_source_rgb(0.95, 0.95, 0.97); ctx.fill()
            ctx.arc(PX0 + 100, PY0 + 160, 42, 0, 2 * math.pi); ctx.set_source_rgb(0.37, 0.83, 0.63); ctx.fill()
            _txt(ctx, PX0 + 165, PY0 + 175, 'Twin', 46, (0.1, 0.1, 0.12))
    ctx.restore()
    ctx.restore()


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
    """soft additive halos (lamps, phones) and flashlight cones."""
    th = 2 * math.tan(math.radians(fov) / 2)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for p0, p1, r0, r1, a in getattr(sc, 'beams', []):
        x0, y0, z0 = project(p0, c, g, fov)
        x1, y1, z1 = project(p1, c, g, fov)
        if z0 < 0.15 or z1 < 0.15:
            continue
        R0, R1 = r0 / (z0 * th) * H, min(r1 / (z1 * th) * H, W * 0.35)
        dx, dy = x1 - x0, y1 - y0
        L_ = math.hypot(dx, dy) + 1e-6
        nx, ny = -dy / L_, dx / L_
        gr = cairo.LinearGradient(x0, y0, x1, y1)
        gr.add_color_stop_rgba(0, 1.0, 0.95, 0.8, a); gr.add_color_stop_rgba(1, 1.0, 0.95, 0.8, a * 0.25)
        ctx.set_source(gr)
        ctx.move_to(x0 + nx * R0, y0 + ny * R0); ctx.line_to(x1 + nx * R1, y1 + ny * R1)
        ctx.line_to(x1 - nx * R1, y1 - ny * R1); ctx.line_to(x0 - nx * R0, y0 - ny * R0); ctx.close_path(); ctx.fill()
    for p, r, col, a in getattr(sc, 'glows', []):
        px, py, z = project(p, c, g, fov)
        if z < 0.15:
            continue
        R = min(r / (z * th) * H, W * 0.3)                    # POLISH: no halo bigger than ~a quarter of the frame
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


def overlay(i, off, build, dur):
    part = 0 if off == 0 else 1

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
        draw_fog(ctx, getattr(sc, 'fog', 0.0), t + off + i * 2.3)
        draw_fx(ctx, sc, c, g, fov, t)
        draw_labels(ctx, sc, c, g, fov, t)
        if (i, part) in UI:
            phone_ui(ctx, UI[(i, part)], t, dur)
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



def music(total, swell_at, spooky_at=None, bpm=80):
    """SPOOKY version of the template's original hip-hop beat: C minor, 80 bpm. A light beat for the town montage,
    then (from spooky_at, the midnight rink) the claps drop out: a low 808 pulse, sparse ticking hats and slow minor keys.
    At the peak (swell_at, she skates with her shadow) it swells gently (x1.25) into warm chords with the plucky hook."""
    out = np.zeros(int(SR * (total + 2)), np.float32)
    beat = 60 / bpm; bar = 4 * beat; s16 = beat / 4
    root = 130.81
    minor = [(8, [0, 4, 7, 11]), (5, [0, 3, 7, 10]), (3, [0, 4, 7, 11]), (7, [0, 3, 7, 10])]
    warm = [(8, [0, 4, 7, 11]), (10, [0, 4, 7, 9]), (3, [0, 4, 7, 11]), (0, [0, 3, 7, 10])]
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
            if not late:
                for k in (4, 12):
                    put(_clap(0.12, seed=b + k), t0 + k * s16, g)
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
        a = music(total, sum(D[:11]) + shot_off(11, 1) + 0.4, spooky_at=sum(D[:5])) * 0.9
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
