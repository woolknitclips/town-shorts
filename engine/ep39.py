# STORY SPINE (episode 035, mood: EXCITING) -- category: SOUND AND MUSIC (when the music stops, everybody freezes)
# RULE: in this town, every time the music stops, everybody freezes until it starts again. Ripples: a speaker on every
#   lamppost; a power cut is a town-wide statue garden; the mayor once froze mid-sneeze for a whole weekend.
# HERO: Kenji, 17, the town's top DJ. WANT: the perfect midnight drop at the New Year's Eve party (his big moment).
#   FLAW: thinks anything old is cringe - he got Marv's ice cream truck jingle banned (starting January 1).
# OTHER SIDE: Marv, the ice cream man, has played the same eight notes for thirty years; tonight is his last night
#   allowed to play them, so he's out driving his route anyway. He just wants to play his song.
# STAKES: frozen through midnight, the whole town repeats the year. For Kenji: his drop, his cool, his aura.
# EXCITING: blackout at two minutes to midnight, a dark frozen town, a truck whose jingle unfreezes whoever it passes,
#   a ride to the radio tower, countdown stickers.
# THE TURN (8-10): uphill, the truck dies and Marv freezes; Kenji has to hum the jingle he banned just to keep moving;
#   the tower has no power, only an old hand-crank mic - his laptop drop is dead, and nobody knows it anyway.
# THE CHOICE (11): the only song the whole town knows by heart is the one he banned; he sings it, live, to the whole
#   island, voice cracking - giving up his drop and his cool.
# PAYOFF (12-13): at midnight the whole island sings it back (held beat, fireworks); loudest: the people who signed
#   his ban.
# CHANGE: New Year's Day his set opens with Marv's eight notes, Marv on stage next to him in headphones.
# PLANTS: (1) "eight notes" -> they unfreeze the town, Kenji hums them, the town sings them, his sets open with them.
#   (2) the mayor frozen mid-sneeze -> button: the mayor's still frozen; he just hates the song.
#   (3) the petition / BAN THE JINGLE signs -> "Loudest: everyone who signed his ban."
# THEME (never said): the thing everybody shares matters more than the thing that's cool.
# SETUP/JOKE: 0 S, 1 J, 2 J (cringe), 3 S/J (banned), 4 S, 5 J (chat, no), 6 S, 7 J (mid-hug), 8 TURN, 9 J (ugh),
#   10 TURN/J, 11 CHOICE, 12 PEAK + held beat, 13 J, 14 CHANGE, 15 J button.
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

OUT = 'ep39'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ["In this town, every time the music stops, everybody freezes.",
         "The mayor froze mid-sneeze once. All weekend.",
         "Kenji, top DJ, thinks old stuff is cringe.",
         "Like Marv's truck jingle. Eight notes. He got it banned.",
         "New Year's Eve, Kenji's bass blew the power.",
         "Everyone froze. Miss midnight, we repeat the year. Chat, no.",
         "Then: eight notes. Marv's truck unfroze everyone it passed.",
         "Ten feet behind it, they froze again. Mid-hug.",
         "Kenji jumped on. Uphill, the truck died.",
         "Kenji hummed to keep moving. The jingle. Ugh.",
         "The tower: one crank mic. Nobody knew his drop.",
         "Everybody knew the jingle. So he sang it. Live.",
         "At midnight, the whole island sang it back.",
         "Loudest: everyone who signed his ban.",
         "Now every Kenji set opens with eight notes.",
         "The mayor's still frozen. He just hates the song."]
N = len(LINES)
SPLIT = {0: 7, 1: 4, 2: 2, 3: 5, 4: 4, 5: 3, 6: 4, 7: 6, 8: 2, 9: 4, 10: 4, 11: 3, 12: 4, 13: 2, 14: 3, 15: 3}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.9) * FPS) / FPS
PAUSE = {12: 0.9}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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




# ---------------------------------------------------------------- night looks (helpers adapted from ep38.py / ep16.py)
class Glow(list):
    """a colour that ignores the night tint (lamps, lit windows, headlights, fireworks)."""


LIGHT = {'kind': 'day'}
TINTS = {'day': (1, 1, 1), 'party': (0.46, 0.46, 0.8), 'dark': (0.32, 0.34, 0.64), 'hut': (0.42, 0.42, 0.7)}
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
    top, bot = (np.array([80, 30, 18], float), np.array([150, 70, 60], float)) if kind != 'dark' else \
        (np.array([60, 22, 12], float), np.array([110, 52, 40], float))
    img = np.ascontiguousarray((top * (1 - y) + bot * y)[:, None, :].repeat(w, 1).reshape(h, w, 3))
    rng = np.random.default_rng(5)
    for _ in range(int(w * h / 1300)):
        x, yy = int(rng.uniform(0, w)), int(rng.uniform(0, 0.55) * h)
        b = rng.uniform(90, 210)
        cv2.circle(img, (x, yy), 1, (b, b, b * 0.95), -1)
    moon = np.zeros((h, w), np.float32)
    cv2.circle(moon, (int(0.2 * w), int(0.09 * h)), int(0.05 * w), 1.0, -1)
    halo = cv2.GaussianBlur(moon, (0, 0), w * 0.05)
    img = img * (1 - moon[..., None]) + np.array([200, 235, 250]) * moon[..., None] + 70 * halo[..., None]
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
    v = 0.85 + 0.15 * math.sin(t * 23 + k * 2.1)
    return v


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


VS = vc.VOX_SCALE


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


# ---------------------------------------------------------------- cast
KENJI = dict(skin='#e9c29a', shirt='#1c1c1e', jacket='#7d3cff', pants='#1f2a44', hat='cap', hatcol='#ffd23f', hair='#111111')
MARV = dict(skin='#a8693f', shirt='#f4f4f0', jacket=None, pants='#5a6f8a', hat='cap', hatcol='#ff8fd1', hair='#e9e7e3',
            glasses=True)
MAYOR = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#1c1c22', hair='#9a9a9a')
GRAMPS = dict(skin='#f0c8a8', shirt='#f4f1ea', jacket='#8a5a33', pants='#4a4a52', hat='hair', hair='#e9e7e3', glasses=True)
PINK, CREAM = '#ff8fd1', '#fdf6ee'
FREEZE_T = 4.321


def frozen(fn, *a, ft=None, **kw):
    """draw something with its idle animation stopped (the town is frozen: no breathing, no blinking, no sway)."""
    old = vc.T
    vc.T = FREEZE_T if ft is None else ft
    try:
        return fn(*a, **kw)
    finally:
        vc.T = old


def headphones(sc, a, s, yaw=0.0):
    """Kenji's pink-and-black headphones (around his neck)."""
    h = a['head']
    for sx in (-1, 1):
        p = face_off(h, s, yaw, (sx * 0.34, -0.2, 0.02))
        sc.ell(p, (0.07 * s, 0.12 * s, 0.12 * s), '#1c1c22', SMOOTH)
        sc.ell(face_off(h, s, yaw, (sx * 0.4, -0.2, 0.02)), (0.02 * s, 0.07 * s, 0.07 * s), '#ff4d9d', SMOOTH)
    sc.cap(face_off(h, s, yaw, (-0.34, -0.24, 0.06)), face_off(h, s, yaw, (0.34, -0.24, 0.06)), 0.03 * s, '#1c1c22', mat=SMOOTH)


def kenji(sc, pos, s=0.95, yaw=0.0, **kw):
    kk = dict(KENJI); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    headphones(sc, a, s, yaw)
    return a


def marv(sc, pos, s=0.95, yaw=0.0, **kw):
    kk = dict(MARV); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    V(sc, face_off(a['head'], s, yaw, (0, -0.02, -0.3)), (0.26 * s, 0.06 * s, 0.03 * s), '#e9e7e3', R=rotm(yaw, 0, 0))   # moustache
    return a


def mayor(sc, pos, s=0.95, yaw=0.0, **kw):
    kk = dict(MAYOR); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    V(sc, face_off(a['head'], s, yaw, (0, -0.55, -0.27)), (0.08 * s, 0.24 * s, 0.02 * s), '#c0392b', R=rotm(yaw, 0, 0))  # tie
    return a


def note(sc, p, s=1.0, col='#ff4d9d', k=0):
    """a music note (glowing), wobbling."""
    sc.ell(p, (0.09 * s, 0.07 * s, 0.05 * s), col, yarn3d.EMIT, R=rotm(0, 0, 0.4))
    V(sc, (p[0] + 0.075 * s, p[1] + 0.17 * s, p[2]), (0.03 * s, 0.34 * s, 0.03 * s), col, glow=True)
    V(sc, (p[0] + 0.13 * s, p[1] + 0.3 * s, p[2]), (0.12 * s, 0.05 * s, 0.03 * s), col, glow=True, R=rotm(0, 0, -0.5))


def notes_from(sc, p, t, n=5, spread=0.9, rise=1.6, s=1.0, cols=('#ff4d9d', '#ffd23f', '#4dd2ff')):
    for k in range(n):
        ph = (t * 0.7 + k / n) % 1.0
        x = p[0] + spread * (ph * 0.8) * (1 if k % 2 else -1) + 0.1 * math.sin(t * 5 + k)
        y = p[1] + rise * ph
        if ph < 0.92:
            note(sc, (x, y, p[2] - 0.05 * k), s * (0.6 + 0.6 * min(1, ph * 3)), cols[k % len(cols)], k)


def ice_truck(sc, x, z, t, night=False, marv_on=True, marv_kw=None, dead=False, notes=True, banned=False, hl=1.0,
              kenji_on=None, frozen_marv=False):
    """Marv's ice cream truck: cream body with pink stripes, a giant cone on the roof, a horn speaker, cab toward +x.
    Marv drives (visible through the open cab window)."""
    sc.push((x, 0, z), None, 1.0)
    V(sc, (-0.45, 1.2, 0), (2.9, 1.6, 1.6), CREAM, 'clean')
    V(sc, (-0.45, 0.62, -0.81), (2.9, 0.16, 0.01), PINK)
    V(sc, (-0.45, 1.92, -0.81), (2.9, 0.1, 0.01), PINK)
    V(sc, (-0.6, 1.3, -0.82), (1.3, 0.62, 0.01), '#3a2a3a')                                 # serving window
    V(sc, (-0.6, 1.64, -0.86), (1.4, 0.08, 0.1), PINK)                                       # awning
    for k, xx in enumerate((-1.0, -0.6, -0.2)):                                              # cones on the counter
        sc.cap((xx, 1.02, -0.9), (xx, 1.2, -0.9), 0.012, '#d9a35a', r2=0.06, mat=SMOOTH)
        sc.ell((xx, 1.25, -0.9), (0.07, 0.07, 0.07), ['#ff8fd1', '#fff1c0', '#8a5a33'][k], SMOOTH)
    label(sc, (-0.45, 0.8, -0.84), "MARV'S ICE CREAM", 0.2, (0.85, 0.2, 0.5))
    if banned:
        V(sc, (-1.55, 1.3, -0.84), (0.55, 0.36, 0.01), '#ffffff')
        label(sc, (-1.55, 1.36, -0.86), 'BANNED', 0.1, (0.85, 0.1, 0.1))
        label(sc, (-1.55, 1.22, -0.86), 'JAN 1', 0.09, (0.85, 0.1, 0.1))
    # cab (open side window so we see Marv)
    V(sc, (1.5, 0.62, 0), (1.0, 0.64, 1.55), PINK, 'clean')
    V(sc, (1.5, 1.74, 0), (1.0, 0.08, 1.55), PINK, 'clean')
    for px in (1.04, 1.96):
        for pz in (-0.74, 0.74):
            V(sc, (px, 1.32, pz), (0.08, 0.76, 0.08), PINK, 'clean')
    V(sc, (1.97, 1.32, 0), (0.04, 0.7, 1.4), '#9fd3ef', 'clean')                             # windshield
    V(sc, (2.02, 0.5, 0), (0.06, 0.22, 1.6), '#d0d0d8', 'metal')                             # bumper
    for sz in (-0.55, 0.55):
        V(sc, (2.03, 0.78, sz), (0.04, 0.16, 0.24), '#fff6c8', glow=not dead)
        if night and not dead and hl > 0:
            glow(sc, (2.1, 0.78, sz), 0.45, (1.0, 0.95, 0.75), 0.4 * hl)
    if night and not dead and hl > 0:
        beam(sc, (2.1, 0.75, 0), (5.5, 0.1, 0), 0.25, 1.4, 0.16 * hl)
    for wx in (-1.4, 1.4):
        for sz in (-0.8, 0.8):
            V(sc, (wx, 0.32, sz), (0.6, 0.6, 0.12), '#1c1c1e', 'ribs')
            V(sc, (wx, 0.32, sz * 1.06), (0.22, 0.22, 0.03), '#d0d0d8', 'metal')
    # giant cone on the roof
    sc.cap((-0.45, 2.02, 0), (-0.45, 2.62, 0), 0.07, '#d9a35a', r2=0.36, mat=SMOOTH)
    sc.ell((-0.45, 2.82, 0), (0.42, 0.34, 0.42), PINK, SMOOTH)
    sc.ell((-0.45, 3.2, 0), (0.09, 0.09, 0.09), '#e8322b', SMOOTH)
    # horn speaker
    sc.cap((1.3, 1.82, 0), (1.62, 2.02, 0), 0.05, '#c8c8d0', r2=0.17, mat=SMOOTH)
    if notes and not dead:
        notes_from(sc, (1.7, 2.1, -0.2), t, 5, 0.8, 1.5, 0.9)
    if dead:
        for k in range(4):
            ph = (t * 0.8 + k * 0.25) % 1.0
            sc.ell((2.0 + 0.2 * ph, 1.0 + 1.0 * ph, 0.2 - 0.3 * k * 0.3), (0.2 + 0.3 * ph,) * 3, '#d8d8e0', SMOOTH)
    if marv_on:
        kw = dict(mood='smile', arm=0.1, arm2=2.0 + 0.4 * math.sin(t * 9), look=(0, 0))
        kw.update(marv_kw or {})
        if frozen_marv:
            frozen(marv, sc, (1.35, 0.45, -0.25), 0.78, 0.0, sit=True, **kw)
        else:
            marv(sc, (1.35, 0.45, -0.25), 0.78, 0.0, sit=True, **kw)
    if kenji_on is not None:
        kenji(sc, (-2.15, 0.25, -0.2), 0.88, 0.5, **kenji_on)
        V(sc, (-2.05, 0.2, 0), (0.4, 0.06, 1.2), '#c8c8d0', 'metal')                       # back step
    sc.pop()


def speakers_on_lamps(sc, t, on=True):
    xs = [(x + 2.6, 3.7) for x in np.arange(-15.6, 16, 5.2)] + [(-6.5, -2.55), (6.5, -2.55)]
    for k, (x, z) in enumerate(xs):
        V(sc, (x, 2.25, z - 0.12), (0.34, 0.26, 0.2), '#2a2a30', 'ribs')
        sc.ell((x, 2.25, z - 0.23), (0.09, 0.09, 0.02), '#9a9aa2', SMOOTH)
        if on and k % 2 == 0:
            ph = (t * 0.8 + k * 0.3) % 1.0
            note(sc, (x + 0.3 * ph, 2.5 + 0.8 * ph, z - 0.3), 0.6 * (1 - ph * 0.3), ['#ff4d9d', '#ffd23f', '#4dd2ff'][k % 3])


def day_street(sc, t, seed, n=16, near=1.0, avoid=None, cars=True, speakers=True):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=cars, kids=True)
    crowd(sc, t, seed + 1, n=n, xr=(-8, 8), pets=0.6, near=near, far=6.5, avoid=avoid)
    if speakers:
        speakers_on_lamps(sc, t)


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


def lamp_glows(sc, t, on=1.0):
    if on <= 0:
        return
    for x in (-13.0, -7.8, -2.6, 2.6, 7.8, 13.0):
        glow(sc, (x, 2.8, 3.7), 0.6, (1.0, 0.85, 0.5), 0.3 * on)
    for x in (-6.5, 6.5):
        glow(sc, (x, 2.8, -2.55), 0.6, (1.0, 0.85, 0.5), 0.3 * on)


def lamps_off(sc):
    """cover the lamp lanterns with dark boxes (the power is out)."""
    for x in list(np.arange(-15.6, 16, 5.2) + 2.6):
        V(sc, (x, 2.8, 3.7), (0.22, 0.32, 0.22), '#4a4a52', 'clean')
    for x in (-6.5, 6.5):
        V(sc, (x, 2.8, -2.55), (0.22, 0.32, 0.22), '#4a4a52', 'clean')


def string_lights(sc, x0, x1, y, z, t, n=14, sag=0.3, on=True):
    cols = ['#ff4d9d', '#ffd23f', '#4dd2ff', '#7dff9a']
    for k in range(n):
        u = k / (n - 1)
        x = x0 + (x1 - x0) * u
        yy = y - sag * math.sin(math.pi * u)
        sc.ell((x, yy, z), (0.05, 0.065, 0.05), cols[k % 4] if on else '#555560', yarn3d.EMIT if on else SMOOTH)
    sc.cap((x0, y, z), (x1, y, z), 0.008, '#222222', mat=SMOOTH)


def dj_booth(sc, x, z, t, y=0.6, power=True, sparks=0.0):
    """Kenji's DJ rig: a stage, a booth with decks and a laptop, two big speakers with glowing rings."""
    V(sc, (x, y / 2, z + 0.6), (6.0, y, 2.4), '#2a2a3a', 'plank')                          # stage
    V(sc, (x, y + 0.5, z), (1.9, 1.0, 0.7), '#1c1c22', 'clean')                             # booth
    V(sc, (x, y + 0.5, z - 0.36), (1.8, 0.5, 0.01), '#7d3cff' if power else '#3a2a5a')
    label(sc, (x, y + 0.52, z - 0.38), 'DJ KENJI', 0.22, (1, 1, 1))
    for sx in (-0.5, 0.5):
        sc.cyl((x + sx, y + 1.03, z), 0.24, 0.02, '#2a2a30', SMOOTH, round_=0.01)
        sc.cyl((x + sx, y + 1.06, z), 0.07, 0.01, '#ff4d9d' if power else '#555555', SMOOTH, round_=0.005,
               R=rotm(t * 8 if power else 0, 0, 0))
    V(sc, (x, y + 1.15, z + 0.15), (0.4, 0.26, 0.03), '#c8c8d0', 'metal', R=rotm(0, -0.3, 0))   # laptop lid
    V(sc, (x, y + 1.15, z + 0.13), (0.36, 0.22, 0.01), '#9fe3ff' if power else '#1c1c22', glow=power, R=rotm(0, -0.3, 0))
    for sx in (-2.3, 2.3):                                                                    # big speakers
        V(sc, (x + sx, y + 1.3, z + 0.2), (1.1, 2.6, 0.9), '#1c1c22', 'ribs')
        for cy, r in ((y + 1.9, 0.34), (y + 0.9, 0.42)):
            sc.ell((x + sx, cy, z - 0.26), (r, r, 0.04), '#3a3a44', SMOOTH)
            col = ['#ff4d9d', '#4dd2ff'][int(sx > 0)]
            pul = 1.0 + 0.08 * math.sin(t * 22) if power else 1.0
            sc.ell((x + sx, cy, z - 0.27), (r * 1.08 * pul, r * 1.08 * pul, 0.02), col if power else '#444444',
                   yarn3d.EMIT if power else SMOOTH)
            sc.ell((x + sx, cy, z - 0.3), (r * 0.5, r * 0.5, 0.04), '#22222a', SMOOTH)
        if sparks > 0:
            for k in range(10):
                a = k / 10 * 2 * math.pi + sx
                rr = 0.3 + 1.0 * sparks
                sc.ell((x + sx + rr * math.cos(a), y + 2.6 + rr * 0.7 * math.sin(a), z - 0.4), (0.05, 0.05, 0.05), '#ffe066',
                       yarn3d.EMIT)
            glow(sc, (x + sx, y + 2.6, z - 0.4), 0.9, (1.0, 0.9, 0.5), 0.5 * (1 - sparks))


def plaza_clear(sc):
    """remove the median trees that suburb() leaves inside the paved plaza (they block the stage)."""
    keep = []
    for p in sc.p:
        a = np.asarray(p[4], float)
        if abs(a[0]) < 4.6 and abs(a[2] - ROAD_C) < 0.9 and a[1] > 0.25:
            continue
        if abs(a[0]) < 1.5 and abs(a[2] - 3.7) < 1.1 and a[1] > 0.25:
            continue
        keep.append(p)
    sc.p[:] = keep


def nye_plaza(sc, t, seed=5, power=True, sparks=0.0, banner=True):
    suburb(sc, t, seed, plaza=True); plaza_clear(sc)
    if power:
        house_lights(sc, seed, 1.0); lamp_glows(sc, t)
    else:
        lamps_off(sc)
    dj_booth(sc, 0.0, 4.3, t, power=power, sparks=sparks)
    for (x0, x1) in ((-7.8, -2.6), (-2.6, 2.6), (2.6, 7.8)):
        string_lights(sc, x0, x1, 3.05, 3.7, t, on=power)
    if banner:
        V(sc, (0, 4.25, 4.6), (4.2, 0.6, 0.06), '#ffd23f' if power else '#6a6040')
        label(sc, (0, 4.25, 4.55), "NEW YEAR'S EVE", 0.42, (0.4, 0.1, 0.5))
    # clock on a post (left of the stage)
    V(sc, (-4.0, 1.6, 2.6), (0.12, 3.2, 0.12), '#2a2a30', 'metal')
    sc.cyl((-4.0, 3.5, 2.55), 0.5, 0.06, '#f4f1ea', SMOOTH, round_=0.02, R=rotm(0, math.pi / 2, 0))
    label(sc, (-4.0, 3.5, 2.45), '11:58', 0.3, (0.1, 0.1, 0.15))


def party_crowd(sc, t, seed, frozen_all=False, sing=False, unfreeze=None, xr=(-4.2, 4.2), rows=(-0.3, 1.0, 2.3),
                avoid=None, step=1.5, s=0.82, hug_at=None, signs=False, scale_look=None):
    """the New Year's crowd in the plaza, facing the stage (back to the camera is boring: they face camera-ish).
    frozen_all: everybody frozen mid-dance; unfreeze=(x, r): people within r of x move again."""
    rng = np.random.default_rng(seed)
    poses = ['dance', 'cheer', 'wave', 'point', 'dance', 'cheer', None]
    for r_, z in enumerate(rows):
        for k, x in enumerate(np.arange(xr[0] + (r_ % 2) * step / 2, xr[1] + 0.01, step)):
            p = rperson(rng)
            pose = poses[int(rng.integers(len(poses)))]
            yaw = rng.uniform(-0.5, 0.5)
            ph = rng.uniform(0, 6)
            if avoid is not None and abs(x - avoid[0]) < avoid[1] and z < avoid[2]:
                continue
            if hug_at is not None and abs(x - hug_at[0]) < 1.6 and abs(z - hug_at[1]) < 0.8:
                continue
            fz = frozen_all
            if unfreeze is not None and abs(x - unfreeze[0]) < unfreeze[1]:
                fz = False
            kw = dict(mood='smile', pose=pose, look=(0.3 * math.sin(k), 0.2))
            if sing:
                kw.update(mood='smile', talk=0.55 + 0.35 * abs(math.sin(t * 7 + ph)), lid=0.35 if k % 2 else 0.0,
                          pose='cheer' if k % 3 else 'dance')
            if pose is None and not sing:
                kw.update(arm=0.3, arm2=1.2)
            if fz:
                kw.update(mood=['smile', 'shock', 'smile'][k % 3])
                frozen(noob, sc, (x, 0.05, z), s, yaw, ft=FREEZE_T + ph, **kw, **p)
            else:
                noob(sc, (x, 0.05 + abs(math.sin(t * 6 + ph)) * 0.06, z), s, yaw, **kw, **p)
            if signs and k % 2 == 0:
                hx = x + 0.45
                V(sc, (hx, 1.2, z - 0.25), (0.05, 1.6, 0.05), '#8a5a33', 'plank')
                V(sc, (hx, 2.1, z - 0.27), (0.9, 0.5, 0.03), '#ffffff')
                label(sc, (hx, 2.18, z - 0.3), 'BAN THE', 0.13, (0.8, 0.1, 0.1))
                label(sc, (hx, 2.02, z - 0.3), 'JINGLE', 0.13, (0.8, 0.1, 0.1))
    if hug_at is not None:
        hx, hz = hug_at
        rr = np.random.default_rng(seed + 50)
        for sx, yaw in ((-0.5, -math.pi / 2), (0.5, math.pi / 2)):
            frozen(noob, sc, (hx + sx, 0.05, hz), s, yaw, pose='hug', mood='smile', lid=0.8, **rperson(rr))


def frozen_confetti(sc, n=60, xr=(-4.5, 4.5), zr=(-1, 3), y=(1.5, 4.2), seed=9):
    rng = np.random.default_rng(seed)
    cols = ['#ff3b3b', '#ffd23f', '#3f7fe0', '#2ecc71', '#ff8fd1', '#ffffff']
    for k in range(n):
        sc.box((rng.uniform(*xr), rng.uniform(*y), rng.uniform(*zr)), (0.05, 0.035, 0.006), cols[k % 6], SMOOTH, round_=0.005,
               R=rotm(k, k * 0.7, k * 1.3))


def firework(sc, c, t, t0, r=1.6, col='#ffd23f', n=16):
    if t < t0:
        return
    k = (t - t0) % 1.6
    rad = r * (1 - (1 - min(1, k / 0.7)) ** 2)
    fade = 1.0 if k < 1.0 else max(0, 1 - (k - 1.0) / 0.6)
    if fade <= 0:
        return
    for j in range(n):
        a = j / n * 2 * math.pi
        sc.ell((c[0] + rad * math.cos(a), c[1] + rad * math.sin(a) - 0.3 * k * k, c[2]), (0.09 * fade + 0.02,) * 3, col,
               yarn3d.EMIT)
    glow(sc, c, r * 1.3, tuple(int(col[i:i + 2], 16) / 255 for i in (1, 3, 5)), 0.22 * fade)


def fireworks(sc, t, z=22, y=10, spread=9):
    for k, (dx, dy, col, t0) in enumerate(((-0.6, 0.0, '#ffd23f', 0.0), (0.5, 0.15, '#ff4d9d', 0.4), (0.05, 0.3, '#4dd2ff', 0.8),
                                           (-0.3, -0.2, '#7dff9a', 1.2))):
        firework(sc, (dx * spread, y + dy * 6, z), t, t0, 1.9 + 0.4 * (k % 2), col)


# ---------------------------------------------------------------- the hill and the radio tower
HILL = (0.0, -2.0, 7.5, 9.0, 4.6, 6.0)            # cx, cy, cz, rx, ry, rz


def hill_y(x, z):
    cx, cy, cz, rx, ry, rz = HILL
    q = 1 - ((x - cx) / rx) ** 2 - ((z - cz) / rz) ** 2
    return max(0.0, cy + ry * math.sqrt(max(0.0, q)))


def hill(sc, t, power=False, lights_on=False):
    island(sc, '#2a6a26')
    cx, cy, cz, rx, ry, rz = HILL
    sc.ell((cx, cy, cz), (rx, ry, rz), '#2f7a2a', SMOOTH)
    # dirt road up the hill (a few flat stones)
    for k in range(9):
        u = k / 8
        x, z = -1.6 + 2.6 * u, 0.6 + 4.6 * u
        sc.ell((x, hill_y(x, z) + 0.01, z), (0.45, 0.02, 0.32), '#b89a6a', SMOOTH)
    for k, (x, z) in enumerate(((-5.5, 4.0), (5.0, 3.5), (-3.8, 8.5), (4.2, 9.0), (-7.5, 1.5), (7.0, 1.0))):
        vtree(sc, x, z, 1.0, k)
        sc.push((0, hill_y(x, z), 0)); sc.pop()
    tx, tz = 0.8, 7.5
    ty = hill_y(tx, tz)
    # lattice tower
    for sx in (-1, 1):
        for sz in (-1, 1):
            sc.cap((tx + sx * 0.8, ty, tz + sz * 0.8), (tx + sx * 0.12, ty + 7.0, tz + sz * 0.12), 0.05, '#c0392b', mat=SMOOTH)
    for k in range(7):
        h = ty + 0.5 + k * 0.95
        w = 0.8 - 0.68 * (h - ty) / 7.0
        for a, b in (((-w, -w), (w, -w)), ((w, -w), (w, w)), ((-w, -w), (-w, w))):
            sc.cap((tx + a[0], h, tz + a[1]), (tx + b[0], h, tz + b[1]), 0.03, '#f4f1ea' if k % 2 else '#c0392b', mat=SMOOTH)
    sc.ell((tx, ty + 7.1, tz), (0.12, 0.12, 0.12), '#ff3b3b' if (power and (t % 1.0) < 0.5) else '#5a2a2a',
           yarn3d.EMIT if power else SMOOTH)
    # the hut at the tower's foot
    hx, hz = -0.9, 6.3
    hy = hill_y(hx, hz)
    V(sc, (hx, hy + 0.9, hz), (2.0, 1.8, 1.6), '#e8e0cc', 'plank')
    V(sc, (hx, hy + 1.9, hz), (2.2, 0.15, 1.8), '#7a3b2e', 'clean')
    V(sc, (hx + 0.45, hy + 0.7, hz - 0.81), (0.5, 1.3, 0.02), '#5a3a22', 'plank')            # door
    V(sc, (hx - 0.5, hy + 1.1, hz - 0.81), (0.5, 0.4, 0.02), '#ffd77a' if lights_on else '#2a3050', glow=lights_on)
    signboard(sc, (hx, hy + 2.25, hz - 0.85), 0.8, 0.16, '#2f5a8a', 'RADIO 1', (1, 1, 1), 0.2)
    # the town glowing (or not) far behind on the right
    return (hx, hy, hz)


def hut_room(sc, t, window_fx=False, laptop=True):
    """inside the radio hut: wooden walls, an old radio console, the hand-crank emergency mic, Kenji's dead laptop."""
    room(sc, '#7a6a5a', '#5a4a3a', w=2.6, d=2.4)
    V(sc, (0, 0.55, 1.7), (3.4, 1.1, 0.9), '#6b4a3a', 'plank')                               # desk
    V(sc, (0, 1.12, 1.7), (3.5, 0.06, 1.0), '#8a5a33', 'plank')
    V(sc, (-1.0, 1.7, 2.1), (1.4, 1.0, 0.4), '#4a5a4a', 'metal')                             # old console
    for k in range(6):
        sc.cyl((-1.5 + 0.2 * k, 1.5, 1.88), 0.05, 0.02, '#d0d0d8', SMOOTH, round_=0.01, R=rotm(0, math.pi / 2, 0))
    V(sc, (-1.0, 1.95, 1.89), (1.1, 0.3, 0.01), '#1c2a1c')
    label(sc, (-1.0, 2.4, 1.88), 'EMERGENCY BROADCAST', 0.1, (1, 0.9, 0.5))
    # window with the town at night
    V(sc, (1.3, 2.0, 2.38), (1.6, 1.1, 0.04), '#f4f2ec')
    V(sc, (1.3, 2.0, 2.35), (1.44, 0.94, 0.02), '#1a2048', 'clean')
    rng = np.random.default_rng(4)
    for k in range(16):
        on = window_fx or k % 5 == 0
        V(sc, (1.3 + rng.uniform(-0.65, 0.65), 1.65 + rng.uniform(0, 0.35), 2.33), (0.04, 0.04, 0.01),
          '#ffd77a' if on else '#3a3f60', glow=on)
    if window_fx:
        for k, (dx, dy, col) in enumerate(((-0.3, 0.25, '#ff4d9d'), (0.35, 0.3, '#ffd23f'))):
            ph = (t * 0.9 + k * 0.5) % 1.0
            for j in range(10):
                a = j / 10 * 2 * math.pi
                sc.ell((1.3 + dx + 0.25 * ph * math.cos(a), 2.15 + dy + 0.25 * ph * math.sin(a), 2.32), (0.025,) * 3, col, yarn3d.EMIT)
    if laptop:
        V(sc, (1.2, 1.17, 1.6), (0.6, 0.04, 0.4), '#c8c8d0', 'metal')
        V(sc, (1.2, 1.38, 1.78), (0.6, 0.4, 0.03), '#c8c8d0', 'metal', R=rotm(0, -0.25, 0))
        V(sc, (1.2, 1.38, 1.76), (0.54, 0.34, 0.01), '#111114', R=rotm(0, -0.25, 0))


def crank_mic(sc, x, z, t, y=1.15, crank=0.0):
    """the old hand-crank emergency mic: a chrome mic on a short stand, a box with a crank handle."""
    V(sc, (x, y + 0.12, z), (0.5, 0.24, 0.34), '#7a2a2a', 'metal')
    a = crank * 8.0
    hx, hy = x + 0.3, y + 0.12
    sc.cap((hx, hy, z), (hx + 0.12, hy + 0.12 * math.cos(a), z + 0.12 * math.sin(a)), 0.02, '#d0d0d8', mat=SMOOTH)
    sc.ell((hx + 0.12, hy + 0.12 * math.cos(a), z + 0.12 * math.sin(a)), (0.04, 0.04, 0.04), '#1c1c22', SMOOTH)
    sc.cap((x - 0.1, y + 0.24, z), (x - 0.1, y + 0.7, z), 0.025, '#d0d0d8', mat=SMOOTH)
    sc.ell((x - 0.1, y + 0.82, z), (0.11, 0.15, 0.11), '#c8c8d0', SMOOTH)
    for k in range(4):
        sc.ell((x - 0.1, y + 0.72 + 0.06 * k, z - 0.105), (0.1, 0.008, 0.01), '#7a7a82', SMOOTH)


def hand_mic(sc, a, big=1.0):
    """the old chrome crank mic held in the right hand."""
    h = a['hand1']
    sc.cap((h[0], h[1] - 0.02, h[2] - 0.02), (h[0], h[1] + 0.2 * big, h[2] - 0.1 * big), 0.028 * big, '#d0d0d8', mat=SMOOTH)
    sc.ell((h[0], h[1] + 0.27 * big, h[2] - 0.14 * big), (0.09 * big, 0.12 * big, 0.09 * big), '#c8c8d0', SMOOTH)
    for k in range(3):
        sc.ell((h[0], h[1] + (0.21 + 0.05 * k) * big, h[2] - 0.225 * big), (0.08 * big, 0.007, 0.01), '#7a7a82', SMOOTH)


def clipboard(sc, a):
    h = a['hand1']
    V(sc, (h[0], h[1] + 0.12, h[2] - 0.08), (0.36, 0.46, 0.03), '#8a5a33', 'plank', R=rotm(0, -0.3, 0))
    V(sc, (h[0], h[1] + 0.1, h[2] - 0.1), (0.3, 0.36, 0.01), '#ffffff', R=rotm(0, -0.3, 0))
    label(sc, (h[0], h[1] + 0.22, h[2] - 0.14), 'BAN THE', 0.055, (0.8, 0.1, 0.1))
    label(sc, (h[0], h[1] + 0.15, h[2] - 0.14), 'JINGLE', 0.055, (0.8, 0.1, 0.1))


def boombox(sc, p, t):
    V(sc, p, (0.7, 0.4, 0.22), '#9a9aa2', 'metal')
    for sx in (-0.2, 0.2):
        sc.ell((p[0] + sx, p[1], p[2] - 0.115), (0.12, 0.12, 0.02), '#2a2a30', SMOOTH)
    V(sc, (p[0], p[1] + 0.28, p[2]), (0.5, 0.05, 0.05), '#5a5a62', 'metal')
    notes_from(sc, (p[0], p[1] + 0.3, p[2] - 0.1), t, 3, 0.5, 1.0, 0.55)


KIND, DIST, NOSHADOW = {}, {}, set()
DIST.update({(0, 1): 1.3, (1, 0): 1.4, (1, 1): 1.3, (2, 1): 1.6, (3, 0): 1.6, (3, 1): 1.4, (5, 0): 1.2,
             (6, 0): 1.4, (6, 1): 1.3, (7, 0): 1.6, (7, 1): 1.6, (8, 0): 1.5, (9, 0): 1.3, (10, 0): 1.4, (11, 0): 1.3,
             (11, 1): 1.3, (12, 1): 1.2, (13, 0): 1.2, (13, 1): 1.6, (14, 0): 1.2, (15, 0): 1.3, (10, 1): 1.15, (14, 1): 1.35})
for _k in [(4, 0), (12, 0), (13, 0), (13, 1)]:
    KIND[_k] = 'party'
for _k in [(4, 1), (5, 0), (5, 1), (6, 0), (6, 1), (7, 0), (7, 1), (8, 0), (8, 1), (9, 0), (9, 1), (12, 1)]:
    KIND[_k] = 'dark'
for _k in [(10, 0), (10, 1), (11, 0), (11, 1)]:
    KIND[_k] = 'hut'


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.0)

    def b(t):
        LIGHT['kind'] = KIND.get((i, part), 'day')
        try:
            bscene._scene().display.shading.show_shadows = (i, part) not in NOSHADOW
        except Exception:
            pass
        sc, c, g, fov = inner(t)
        mark_glow(sc)
        c, g = np.array(c, float), np.array(g, float)
        return sc, tuple(g + (c - g) * F), tuple(g), fov
    return b


def wt_local(i, w, part=1):
    return WT[i][w][1] - shot_off(i, part)


def _build(i, part, dur, off):
    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        sc = Scene(); sc.labels = []; sc.glows = []; sc.beams = []; u = t / max(dur, 0.1)
        # ---------------- 0-1: the rule and the town
        if i == 0 and part == 0:            # island -> a busy street; speakers on every lamp; Kenji vibing
            day_street(sc, t, 0, n=20, near=1.0)
            kenji(sc, (0.0, 0.12, -1.9), 0.95, 0.15, mood='smile', pose='dance', look=(0.2, 0.1), lid=0.3)
            vc.dog(sc, (1.3, 0.12 + abs(math.sin(t * 6)) * 0.1, -2.1), 0.7, -0.4, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t)
            rng = np.random.default_rng(3)
            noob(sc, (-1.6, 0.12, -1.8), 0.9, 0.5, mood='smile', pose='dance', **rperson(rng))
            return (sc,) + zoom_in(t, dur, (0.4, 2.0, -6.4), (0.0, 1.45, -1.9))
        if i == 0 and part == 1:            # the lamp speaker cuts out: everybody freezes mid-step
            suburb(sc, t, 1); town_life(sc, 1.3, 1, cars=False, kids=False)
            speakers_on_lamps(sc, t, on=False)
            frozen(crowd, sc, 1.7, 2, n=18, xr=(-8, 8), pets=0.7, near=1.0, far=6.5)
            rng = np.random.default_rng(5)
            frozen(noob, sc, (-1.3, 0.12, -1.9), 0.92, -0.5, walk=0.9, swing=1.0, mood='shock', look=(0.3, 0), **rperson(rng))
            frozen(noob, sc, (2.0, 0.62, -1.5), 0.85, 0.2, pose='cheer', mood='smile', **rperson(rng))      # kid mid-jump
            frozen(vc.dog, sc, (0.5, 0.7, -2.0), 0.7, -0.6, fur='#f2f2f2', belly='#ffffff', ear='#c98a4b', t=0.4)
            frozen(noob, sc, (3.4, 0.12, -1.7), 0.92, 0.4, pose='point', mood='smile', **rperson(rng))
            return (sc,) + cam((0.9, 2.1, -6.6), (0.6, 1.35, -1.9), t, dur, 0.18, 0.0, 50)
        if i == 1 and part == 0:            # the mayor, frozen mid-sneeze at his podium (2009)
            suburb(sc, t, 3, plaza=True); plaza_clear(sc); town_life(sc, t, 3, cars=False)
            signboard(sc, (0, 3.2, 1.6), 1.7, 0.32, '#2f5a8a', "MAYOR'S ADDRESS", (1, 1, 1), 0.3)
            V(sc, (0, 1.55, 1.62), (0.1, 3.1, 0.1), '#2a2a30', 'metal')
            frozen(mayor, sc, (0.0, 0.05, 0.3), 0.95, 0.0, pose='facepalm', mood='shock', lid=0.9, talk=0.9)
            V(sc, (0, 0.55, -0.25), (0.8, 1.1, 0.5), '#8a5a33', 'plank')                          # podium
            sc.cap((0.15, 1.1, -0.3), (0.15, 1.45, -0.45), 0.02, '#2a2a30', mat=SMOOTH)
            rng = np.random.default_rng(6)
            for k, (x, z) in enumerate(((-2.2, -0.6), (2.3, -0.5), (-3.3, 0.4), (3.4, 0.5))):
                frozen(noob, sc, (x, 0.05, z), 0.85, 0.6 if x < 0 else -0.6, mood=['shock', 'flat'][k % 2], pose=['point', None][k % 2],
                       arm=0.2, arm2=0.3, **rperson(rng))
            return (sc,) + cam((0.8, 2.2, -5.0), (0.0, 1.55, 0.2), t, dur, 0.15, 0.0, 48)
        if i == 1 and part == 1:            # close: still frozen, a pigeon has moved in
            suburb(sc, t, 3, plaza=True); plaza_clear(sc); town_life(sc, t, 3, cars=False)
            a = frozen(mayor, sc, (0.0, 0.05, 0.3), 0.95, 0.0, pose='facepalm', mood='shock', lid=0.9, talk=0.9)
            V(sc, (0, 0.55, -0.25), (0.8, 1.1, 0.5), '#8a5a33', 'plank')
            tp = a['top']
            vc.bird(sc, (tp[0] + 0.05, tp[1] + 0.32, tp[2]), 0.55, 0.4 + 0.3 * math.sin(t * 2), t=t)
            crowd(sc, t, 7, n=10, xr=(-7, 7), pets=0.5, near=3.0, far=6.5)
            return (sc,) + cam((0.5, 2.3, -2.9), (0.0, 2.0, 0.3), t, dur, 0.2, 0.004, 46)
        # ---------------- 2-3: Kenji vs. the jingle
        if i == 2 and part == 0:            # Kenji, top DJ: block party in the plaza
            suburb(sc, t, 4, plaza=True); plaza_clear(sc); town_life(sc, t, 4, cars=False, kids=False)
            dj_booth(sc, 0.0, 4.3, t)
            kenji(sc, (0.0, 0.6, 4.85), 0.95, 0.0, mood='smug', pose='cheer', look=(0, 0.1))
            party_crowd(sc, t, 8, rows=(0.2, 1.6, 2.9), avoid=(0.0, 1.8, 3.1))
            speakers_on_lamps(sc, t)
            return (sc,) + swoop((-1.6, 4.3, -2.2), (1.2, 4.1, -1.8), (0, 2.2, 4.7), (0, 2.2, 4.7), t, dur, 46, 0.006)
        if i == 2 and part == 1:            # "cringe": Gramps dancing to his boombox, Kenji facepalms
            day_street(sc, t, 9, n=12, near=1.0)
            kenji(sc, (0.75, 0.12, -1.9), 0.95, 0.45, mood='smug', pose='facepalm' if t > 0.25 else None, look=(-0.6, 0))
            noob(sc, (-0.9, 0.12, -1.7), 0.92, -0.3, mood='smile', pose='dance', lid=0.5, **GRAMPS)
            boombox(sc, (-1.9, 0.32, -1.9), t)
            label(sc, (-0.9, 2.75, -1.7), 'certified banger', 0.17, kind='bubble')
            return (sc,) + cam((0.0, 2.0, -5.6), (-0.05, 1.45, -1.8), t, dur, 0.15, 0.005, 48)
        if i == 3 and part == 0:            # Marv's truck: eight notes, all day, every day
            day_street(sc, t, 10, n=14, near=1.0)
            x = -2.2 + 1.4 * u
            ice_truck(sc, x, LANES[0], t)
            rng = np.random.default_rng(11)
            noob(sc, (2.6, 0.12, -1.9), 0.9, 0.6, mood='angry', pose='facepalm', **rperson(rng))
            return (sc,) + cam((-1.2, 1.9, -5.4), (x + 0.4, 1.5, -0.3), t, dur, 0.12, 0.006, 50)
        if i == 3 and part == 1:            # Kenji's petition; the truck in the back now says BANNED JAN 1
            day_street(sc, t, 12, n=10, near=3.0, cars=False)
            ice_truck(sc, 1.4, LANES[1] - 0.1, t, banned=True, marv_kw=dict(mood='sad', arm2=0.2))
            a = kenji(sc, (-0.6, 0.12, -1.9), 0.95, -0.5, mood='smug', arm=0.1, arm2=1.1, hold=0.8, look=(0.5, 0))
            clipboard(sc, a)
            rng = np.random.default_rng(13)
            noob(sc, (0.9, 0.12, -1.75), 0.92, 0.6, mood='smug', arm=0.1, arm2=1.0, hold=0.6, look=(-0.4, -0.2), **rperson(rng))
            noob(sc, (2.3, 0.12, -1.6), 0.92, 0.5, mood='smile', pose='point', **rperson(rng))
            label(sc, (0.9, 2.75, -1.75), 'finally.', 0.17, kind='bubble')
            return (sc,) + cam((0.2, 2.0, -6.0), (0.4, 1.5, -1.4), t, dur, 0.15, 0.005, 48)
        # ---------------- 4-5: New Year's Eve, the blackout
        if i == 4 and part == 0:            # the NYE party at its peak
            nye_plaza(sc, t)
            kenji(sc, (0.0, 0.6, 4.85), 0.95, 0.0, mood='smile', pose='cheer', look=(0, 0.15))
            party_crowd(sc, t, 14, rows=(0.0, 1.4, 2.8), avoid=(0.0, 1.8, 3.0))
            confetti(sc, t, 40, xr=(-4, 4), zr=(-1, 3), top=4.6)
            return (sc,) + swoop((-3.0, 4.4, -3.4), (1.6, 4.2, -2.4), (0, 2.3, 4.4), (0, 2.3, 4.6), t, dur, 48, 0.008)
        if i == 4 and part == 1:            # the speakers pop - lights out
            nye_plaza(sc, t, power=False, sparks=min(1.0, u * 1.6))
            kenji(sc, (0.0, 0.6, 4.85), 0.95, 0.0, mood='shock', pose='cheer' if u < 0.3 else None, arm=0.6, arm2=0.6,
                  look=(0.5 * math.sin(t * 6), 0.2))
            party_crowd(sc, t, 14, rows=(2.8,), avoid=(0.0, 1.8, 3.0), frozen_all=u > 0.5)
            return (sc,) + cam((0.6, 3.4, 0.4), (0.0, 2.3, 4.8), t, dur, 0.2, 0.012, 46)
        if i == 5 and part == 0:            # everyone froze: dark plaza, confetti stuck in the air
            nye_plaza(sc, t, power=False)
            frozen(kenji, sc, (0.0, 0.6, 4.85), 0.95, 0.0, mood='shock', arm=0.6, arm2=0.6)
            party_crowd(sc, t, 14, rows=(0.0, 1.4, 2.8), avoid=(0.0, 1.0, 3.0), frozen_all=True)
            frozen_confetti(sc)
            return (sc,) + swoop((-2.6, 3.6, -4.2), (1.8, 3.6, -3.6), (0, 1.9, 1.8), (0, 1.8, 1.8), t, dur, 50, 0.0)
        if i == 5 and part == 1:            # the clock says 11:58; a frozen selfie
            nye_plaza(sc, t, power=False)
            party_crowd(sc, t, 15, rows=(1.4, 2.8), xr=(-1.5, 4.0), frozen_all=True)
            rng = np.random.default_rng(16)
            a = frozen(noob, sc, (-3.0, 0.05, 1.4), 0.88, 0.5, mood='shock', pose='point', look=(-0.4, 0.4), **rperson(rng))
            frozen_confetti(sc, n=30, xr=(-5, -1), zr=(0.5, 2.5), y=(2.4, 4.2), seed=12)
            return (sc,) + cam((-2.2, 2.9, -1.6), (-3.6, 2.6, 2.4), t, dur, 0.2, 0.0, 48)
        # ---------------- 6-8: eight notes in the dark
        if i == 6 and part == 0:            # headlights and eight notes: Marv's truck rolls in
            suburb(sc, t, 17); town_life(sc, 1.1, 17, cars=False, kids=False)
            lamps_off(sc)
            frozen(crowd, sc, 2.1, 18, n=14, xr=(-8, 8), pets=0.5, near=3.0, far=6.5)
            x = -5.5 + 3.6 * ease(u)
            ice_truck(sc, x, LANES[0], t, night=True)
            return (sc,) + cam((2.4, 1.3, -5.0), (x + 0.6, 1.4, -0.3), t, dur, 0.1, 0.006, 50)
        if i == 6 and part == 1:            # everyone near the truck can move again (and cheers)
            suburb(sc, t, 17); town_life(sc, 1.1, 17, cars=False, kids=False)
            lamps_off(sc)
            x = -1.2 + 2.0 * u
            ice_truck(sc, x, LANES[0], t, night=True)
            rng = np.random.default_rng(19)
            for k, (px, pz) in enumerate(((-4.2, -1.9), (-2.4, -1.85), (-0.6, -1.95), (1.4, -1.9), (3.2, -1.85), (4.9, -1.9),
                                          (-3.4, 4.25), (-1.0, 4.25), (1.6, 4.25), (3.8, 4.25))):
                p = rperson(rng)
                near = abs(px - (x + 0.5)) < 2.6
                if near:
                    noob(sc, (px, 0.12 + abs(math.sin(t * 7 + k)) * 0.12, pz), 0.85, 0.3 * math.sin(k), mood='smile',
                         pose='cheer', look=(0.3, 0.2), **p)
                else:
                    frozen(noob, sc, (px, 0.12, pz), 0.85, 0.3 * math.sin(k), mood='smile', walk=k, swing=1.0, ft=FREEZE_T + k, **p)
            label(sc, (-0.6, 2.75, -1.95), "we're so back", 0.17, kind='bubble')
            return (sc,) + cam((0.4, 2.8, -6.2), (x + 0.3, 1.3, -0.6), t, dur, 0.12, 0.006, 50)
        if i == 7 and part == 0:            # ten feet behind it, they froze again
            suburb(sc, t, 20); town_life(sc, 1.1, 20, cars=False, kids=False)
            lamps_off(sc)
            x = 2.0 + 2.5 * u
            ice_truck(sc, x, LANES[0], t, night=True)
            rng = np.random.default_rng(21)
            for k, px in enumerate((-3.4, 0.8)):
                frozen(noob, sc, (px, 0.12, -1.9 + 0.1 * k), 0.88, 0.4, mood='smile', pose=['cheer', 'dance'][k], ft=FREEZE_T + k, **rperson(rng))
            for sx, yaw in ((-0.55, -math.pi / 2), (0.55, math.pi / 2)):
                frozen(noob, sc, (-1.3 + sx, 0.12, -1.75), 0.88, yaw, pose='hug', mood='smile', lid=0.85, **rperson(rng))
            return (sc,) + cam((-0.6, 2.0, -5.6), (0.2, 1.3, -1.2), t, dur, 0.12, 0.004, 50)
        if i == 7 and part == 1:            # close: the mid-hug
            suburb(sc, t, 20); town_life(sc, 1.1, 20, cars=False, kids=False)
            lamps_off(sc)
            rng = np.random.default_rng(21)
            rperson(rng); rperson(rng)
            for sx, yaw in ((-0.55, -math.pi / 2), (0.55, math.pi / 2)):
                frozen(noob, sc, (-1.3 + sx, 0.12, -1.75), 0.88, yaw, pose='hug', mood='smile', lid=0.85, **rperson(rng))
            frozen(vc.cat, sc, (0.0, 0.12, -2.0), 0.6, -0.5, fur='#ff9a3c', t=0.3)
            return (sc,) + cam((-1.0, 1.9, -4.6), (-1.2, 1.45, -1.8), t, dur, 0.18, 0.0, 46)
        if i == 8 and part == 0:            # Kenji jumps on the back step
            suburb(sc, t, 22); town_life(sc, 1.1, 22, cars=False, kids=False)
            lamps_off(sc)
            frozen(crowd, sc, 1.3, 23, n=14, xr=(-8, 8), pets=0.5, near=3.0, far=6.5)
            x = -1.0 + 2.2 * u
            ice_truck(sc, x, LANES[0], t, night=True, kenji_on=dict(mood='smile', pose='lunge', look=(-0.5, 0.2)))
            return (sc,) + swoop((x - 3.4, 1.9, -4.4), (x - 1.8, 2.3, -5.0), (x - 1.4, 1.5, -0.3), (x - 0.6, 1.5, -0.3), t, dur, 50, 0.01)
        if i == 8 and part == 1:            # the hill: the truck dies, Marv freezes at the wheel; the tower above
            hill(sc, t)
            ice_truck(sc, -2.4, 0.2, t, night=True, dead=True, frozen_marv=True, marv_kw=dict(mood='shock', arm2=0.3))
            frozen(kenji, sc, (-0.2, 0.0, -0.9), 0.95, -0.4, mood='shock', pose='lunge')
            return (sc,) + cam((2.6, 2.4, -7.4), (-0.6, 2.8, 2.0), t, dur, 0.12, 0.004, 50)
        # ---------------- 9-11: the climb, the tower, the choice
        if i in (9,):                        # running uphill, humming the jingle he banned
            hill(sc, t)
            ice_truck(sc, -2.4, 0.2, t, night=True, dead=True, frozen_marv=True, marv_kw=dict(mood='shock', arm2=0.3))
            if part == 0:
                kx, kz = -1.0 + 1.0 * u, 1.3 + 1.6 * u
            else:
                kx, kz = 0.2 + 0.4 * u, 3.3 + 0.8 * u
            ky = hill_y(kx, kz)
            mood = 'flat' if part == 0 else 'angry'
            a = kenji(sc, (kx, ky, kz), 0.95, math.pi - 0.25, mood=mood, talk=0.15 + 0.3 * speak(t) if part == 0 else 0.2 + 0.2 * abs(math.sin(t * 9)),
                      lid=0.0 if part == 0 else 0.45, walk=t * 10, swing=1.0, look=(0.0, 0.1))
            notes_from(sc, (a['top'][0], a['top'][1] + 0.1, a['top'][2] - 0.3), t, 4, 0.6, 1.1, 0.6)
            if part == 0:
                cx, cz = kx + 1.2, kz + 3.6
                return (sc,) + cam((cx, hill_y(cx, cz) + 1.9, cz), (kx, ky + 1.4, kz), t, dur, 0.12, 0.012, 50)
            cx, cz = kx + 0.5, kz + 2.2
            return (sc,) + cam((cx, hill_y(cx, cz) + 1.8, cz), (kx, ky + 1.8, kz), t, dur, 0.15, 0.01, 46)
        if i == 10 and part == 0:           # inside the radio hut: one crank mic
            hut_room(sc, t)
            crank_mic(sc, -0.3, 1.5, t)
            a = kenji(sc, (0.7, 0.0, 0.6), 0.95, 0.5, mood='shock', look=(-0.6, -0.1), arm=0.4, arm2=0.4)
            glow(sc, (0.4, 1.4, 0.4), 0.6, (0.7, 0.85, 1.0), 0.25)
            return (sc,) + cam((0.3, 2.0, -2.8), (0.2, 1.5, 1.1), t, dur, 0.15, 0.006, 50)
        if i == 10 and part == 1:           # his laptop is dead: nobody knew his drop anyway
            hut_room(sc, t)
            crank_mic(sc, -0.3, 1.5, t)
            kenji(sc, (0.6, 0.0, 0.6), 0.95, 0.0, mood='sad', pose='shrug', look=(0.4, -0.3))
            return (sc,) + cam((0.4, 2.1, -1.9), (0.5, 1.8, 0.9), t, dur, 0.18, 0.004, 46)
        if i == 11 and part == 0:           # close-up: he picks up the mic
            hut_room(sc, t)
            crank_mic(sc, 1.0, 1.5, t, crank=t)
            a = kenji(sc, (-0.1, 0.0, 0.7), 0.95, 0.0, mood='sad' if u < 0.45 else 'smug', arm=0.1, arm2=1.1, hold=0.8,
                      look=(0.0, -0.2) if u < 0.45 else (0, 0.1))
            hand_mic(sc, a)
            return (sc,) + cam((0.15, 2.05, -1.4), (-0.05, 1.95, 0.7), t, dur, 0.25, 0.003, 44)
        if i == 11 and part == 1:           # he sings it. live. voice cracking.
            hut_room(sc, t)
            crank_mic(sc, 1.0, 1.5, t, crank=t)
            a = kenji(sc, (-0.1, 0.0, 0.7), 0.95, 0.0, mood='smile', arm=0.9 + 0.5 * math.sin(t * 5), arm2=1.25, hold=0.8,
                      talk=0.5 + 0.4 * abs(math.sin(t * 8)), lid=0.6, look=(0, 0.2))
            hand_mic(sc, a)
            notes_from(sc, (-0.1, 2.5, 0.5), t, 6, 1.4, 1.6, 0.8)
            return (sc,) + cam((0.4, 1.5, -1.5), (-0.05, 1.9, 0.7), t, dur, 0.2, 0.008, 48)
        # ---------------- 12-15: midnight, and after
        if i == 12 and part == 0:           # midnight: the whole island sings it back, fireworks
            nye_plaza(sc, t)
            fireworks(sc, t, z=20, y=11)
            party_crowd(sc, t, 14, rows=(0.0, 1.4, 2.8), avoid=(0.0, 1.0, 3.0), sing=True)
            kenji(sc, (0.0, 0.6, 4.85), 0.95, 0.0, mood='smile', pose='cheer', talk=0.6) if False else None
            confetti(sc, t, 50, xr=(-4.5, 4.5), zr=(-1, 3), top=4.8)
            ice_truck(sc, 5.6, 1.8, t, night=True, marv_kw=dict(mood='smile', talk=0.5 + 0.3 * abs(math.sin(t * 7))))
            return (sc,) + swoop((0.0, 2.4, -4.0), (0.0, 3.4, -5.6), (0, 2.4, 2.0), (0, 3.2, 2.4), t, dur, 50, 0.005)
        if i == 12 and part == 1:           # held beat: Kenji at the hut door, the town singing, fireworks over the tower
            hx, hy, hz = hill(sc, t, power=True, lights_on=True)
            fireworks(sc, t + 0.7, z=24, y=12, spread=11)
            a = kenji(sc, (hx + 0.45, hy, hz - 1.15), 0.95, 0.2, mood='smile', lid=0.75, arm=0.1, arm2=1.0, hold=0.8, look=(0, 0.3))
            hand_mic(sc, a)
            return (sc,) + cam((hx + 0.9, hy + 1.6, hz - 5.6), (hx + 0.4, hy + 2.2, hz - 1.0), t, dur, 0.22, 0.0, 50)
        if i == 13 and part == 0:           # loudest: the people with the BAN THE JINGLE signs
            nye_plaza(sc, t)
            fireworks(sc, t + 1.6, z=20, y=11)
            party_crowd(sc, t, 24, rows=(0.0, 1.4, 2.8), sing=True, signs=True)
            confetti(sc, t, 40, xr=(-4.5, 4.5), zr=(-1, 3), top=4.8)
            return (sc,) + cam((0.2, 2.6, -4.0), (0.0, 1.9, 1.2), t, dur, 0.15, 0.008, 50)
        if i == 13 and part == 1:           # close-up: a signer, belting it, sign still up
            nye_plaza(sc, t)
            fireworks(sc, t + 2.2, z=20, y=11)
            party_crowd(sc, t, 25, rows=(1.4, 2.8), sing=True, signs=True)
            rng = np.random.default_rng(26)
            p = rperson(rng); p.update(shirt='#ff4d4d', hat='cap', hatcol='#1f8fff')
            noob(sc, (0.1, 0.05, 0.0), 0.9, -0.15, mood='smile', talk=0.6 + 0.35 * abs(math.sin(t * 8)), lid=0.7, pose='cheer', **p)
            V(sc, (0.9, 1.3, -0.2), (0.05, 1.8, 0.05), '#8a5a33', 'plank')
            V(sc, (0.9, 2.3, -0.22), (0.9, 0.5, 0.03), '#ffffff')
            label(sc, (0.9, 2.38, -0.25), 'BAN THE', 0.13, (0.8, 0.1, 0.1))
            label(sc, (0.9, 2.22, -0.25), 'JINGLE', 0.13, (0.8, 0.1, 0.1))
            label(sc, (-0.6, 2.9, 0.0), 'i signed it lol', 0.17, kind='bubble')
            return (sc,) + cam((0.35, 2.1, -2.8), (0.2, 1.9, 0.0), t, dur, 0.18, 0.006, 48)
        if i == 14 and part == 0:           # New Year's Day: Kenji's set, Marv's truck plugged into the decks
            suburb(sc, t, 27, plaza=True); plaza_clear(sc); town_life(sc, t, 27, cars=False, kids=True)
            dj_booth(sc, 0.0, 4.3, t)
            ice_truck(sc, 5.2, 1.6, t, marv_kw=dict(mood='smile', pose=None))
            sc.cap((2.3, 0.65, 4.0), (5.6, 0.1, 2.0), 0.03, '#1c1c22', mat=SMOOTH)                 # cable truck -> booth
            kenji(sc, (0.0, 0.6, 4.85), 0.95, 0.0, mood='smile', pose='cheer', look=(0, 0.1))
            party_crowd(sc, t, 28, rows=(0.2, 1.6, 2.9), xr=(-4.2, 3.0), avoid=(0.0, 1.8, 3.1))
            return (sc,) + cam((-1.6, 4.2, -3.0), (0.9, 2.0, 3.6), t, dur, 0.15, 0.006, 50)
        if i == 14 and part == 1:           # Kenji and Marv on stage together
            suburb(sc, t, 27, plaza=True); plaza_clear(sc); town_life(sc, t, 27, cars=False, kids=True)
            dj_booth(sc, 0.0, 4.3, t)
            kenji(sc, (-0.7, 0.6, 4.85), 0.95, 0.2, mood='smile', pose='dance', look=(0.4, 0.1))
            a = marv(sc, (0.8, 0.6, 4.85), 0.95, -0.2, mood='smile', pose='dance', look=(-0.4, 0.1))
            headphones(sc, a, 0.95, -0.2)
            label(sc, (0.8, 3.5, 4.85), 'requests?', 0.17, kind='bubble')
            party_crowd(sc, t, 29, rows=(2.9,), avoid=(0.0, 3.0, 3.1))
            return (sc,) + cam((0.1, 3.3, 0.9), (0.05, 2.1, 4.8), t, dur, 0.2, 0.006, 48)
        if i == 15 and part == 0:           # everyone dances; the mayor is still frozen
            suburb(sc, t, 30, plaza=True); plaza_clear(sc); town_life(sc, t, 30, cars=False, kids=True)
            dj_booth(sc, 0.0, 4.3, t)
            speakers_on_lamps(sc, t)
            party_crowd(sc, t, 31, rows=(0.6, 2.0), avoid=(0.0, 1.4, 1.0))
            frozen(mayor, sc, (0.0, 0.05, -0.6), 0.95, 0.0, mood='angry', arm=0.1, arm2=0.1, look=(0.4, 0))
            return (sc,) + cam((0.5, 2.2, -5.0), (0.0, 1.6, -0.3), t, dur, 0.15, 0.005, 50)
        if i == 15 and part == 1:           # close-up: frozen, and the pigeon is back
            suburb(sc, t, 30, plaza=True); plaza_clear(sc); town_life(sc, t, 30, cars=False, kids=True)
            party_crowd(sc, t, 31, rows=(0.6, 2.0), avoid=(0.0, 1.4, 1.0))
            a = frozen(mayor, sc, (0.0, 0.05, -0.6), 0.95, 0.0, mood='angry', arm=0.1, arm2=0.1, look=(0.5, 0))
            tp = a['top']
            vc.bird(sc, (tp[0] + 0.05, tp[1] + 0.32, tp[2]), 0.55, -0.4 + 0.3 * math.sin(t * 2), t=t)
            return (sc,) + cam((0.4, 2.3, -3.4), (0.0, 2.0, -0.6), t, dur, 0.2, 0.004, 46)
        raise ValueError((i, part))
    return b


CAST_GIRL = dict(skin='#c98a5c', shirt='#ff8fd1', pants='#7a2a3a', hat='long', hair='#3b2414')
PURPLE, RED, YEL, GREY, PINKF = (0.78, 0.5, 1.0), (1.0, 0.3, 0.3), (1.0, 0.85, 0.2), (0.85, 0.88, 0.95), (1.0, 0.45, 0.75)
STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 1): [('PAUSED', 0.5, 0.26, 0.15, 9, GREY, 130, -0.06)],
    (2, 1): [('CRINGE', 0.7, 0.28, 0.35, 9, RED, 120, 0.1)],
    (3, 1): [('BANNED', 0.5, 0.25, wt_local(3, 9) - 0.25, 9, RED, 130, -0.08)],
    (5, 1): [('2:00', 0.5, 0.2, 0.1, 9, YEL, 120, 0.0)],
    (6, 1): [('1:40', 0.82, 0.12, 0.05, 9, YEL, 90, 0.0)],
    (8, 0): [('1:15', 0.82, 0.12, 0.05, 9, YEL, 90, 0.0)],
    (8, 1): [('0:45', 0.82, 0.12, 0.05, 9, YEL, 90, 0.0)],
    (9, 1): [('UGH', 0.72, 0.3, wt_local(9, 7) - 0.2, 9, (0.5, 0.95, 0.5), 150, 0.12)],
    (10, 1): [('0:20', 0.82, 0.12, 0.05, 9, YEL, 90, 0.0)],
    (11, 1): [('LIVE', 0.24, 0.22, 0.1, 9, RED, 130, -0.1), ('0:05', 0.82, 0.12, 0.05, 9, YEL, 90, 0.0)],
    (12, 0): [('0:00', 0.5, 0.2, 0.1, 9, YEL, 140, 0.0)],
    (15, 1): [('HATER', 0.5, 0.25, wt_local(15, 6) - 0.2, 9, PINKF, 140, -0.08)],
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


def overlay(i, off, build, dur):
    part = 0 if off == 0 else 1

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
        draw_fx(ctx, sc, c, g, fov, t)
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


JINGLE = [7, 3, 7, 12, 10, 7, 8, 7]                  # Marv's eight notes (original)


def _bell(freq, dur, vol):
    n = int(SR * dur); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * freq * t) * np.exp(-t * 5) + 0.35 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t * 9) + \
        0.12 * np.sin(2 * np.pi * freq * 3.01 * t) * np.exp(-t * 14)
    x *= np.minimum(1, t / 0.004)
    return (x * vol).astype(np.float32)


def music(total, swell_at, cut_at=None, jingle_at=None, bpm=100):
    """original hip-hop / trap beat at full EXCITING energy, with Marv's eight-note ice cream jingle as the story's motif:
    full beat (the jingle once when the truck first shows) -> the power blows at cut_at: total silence (the town froze)
    -> jingle_at: the jingle alone on a music box with a soft 808 pulse, building (hats, then kicks) -> swell_at
    (midnight): the whole beat back, x1.25, the jingle as the hook."""
    out = np.zeros(int(SR * (total + 2)), np.float32)
    beat = 60 / bpm; bar = 4 * beat; s16 = beat / 4
    root = 130.81
    prog = [(8, [0, 4, 7, 11]), (5, [0, 3, 7, 10]), (10, [0, 4, 7, 9]), (7, [0, 4, 7, 10])]
    hook = [12, 15, 19, 17, 15, 12, 10, 12]
    cut_at = cut_at if cut_at is not None else total + 9
    jingle_at = jingle_at if jingle_at is not None else total + 9
    build_at = jingle_at + (swell_at - jingle_at) * 0.45

    def put(x, t, g=1.0):
        a = int(t * SR)
        if 0 <= a < len(out):
            out[a:a + len(x)] += x[:len(out) - a] * g

    def sw(k):
        return k * s16 + (0.24 * s16 if k % 2 else 0.0)

    def jingle(t0, g):
        for k, n_ in enumerate(JINGLE):
            put(_bell(523.25 * 2 ** (n_ / 12), s16 * 3.5, 0.06), t0 + 2 * k * s16, g)

    # part 1: full beat until the blackout
    t0, b = 0.0, 0
    while t0 < cut_at:
        rt, ch = prog[b % 4]
        f_root = root * 2 ** ((rt - 12) / 12)
        for k in (0, 7, 10):
            put(_kick(), t0 + k * s16, 0.85)
        if b % 2 == 1:
            put(_kick(0.4), t0 + 14 * s16, 0.8)
        for k in (4, 12):
            put(_clap(seed=b + k), t0 + k * s16)
        for k in range(16):
            if k % 2 == 0 or k in (11, 15) or k % 4 == 3:
                put(_hat(0.045 if k % 4 == 0 else 0.032, seed=k), t0 + sw(k))
        for j in range(6):
            put(_hat(0.022 + 0.004 * j, 0.012, seed=40 + j), t0 + 14 * s16 + j * s16 / 3)
        put(_bass808(f_root, beat * 1.7, 0.2), t0)
        put(_bass808(f_root * 1.5, beat * 0.9, 0.16, glide_from=f_root), t0 + 10 * s16)
        for n_ in ch:
            put(_keys(root * 2 ** ((rt + n_) / 12), bar * 0.95, 0.03), t0 + 0.02)
        if b % 2 == 1:
            for k, n_ in enumerate(hook):
                put(pluck(root * 2 ** (n_ / 12), s16 * 1.8, 0.035), t0 + sw(2 * k))
        if b == 3:
            jingle(t0, 0.8)
        t0 += bar; b += 1
    out[int(cut_at * SR):] = 0.0                    # the power blows: silence
    # part 2: the jingle in the dark, building
    t0, b = jingle_at, 0
    while t0 < swell_at - 0.01:
        jingle(t0, 1.0)
        put(_bass808(root / 2, beat * 1.5, 0.16), t0)
        put(_bass808(root / 2 * 1.5, beat * 0.9, 0.12), t0 + 2 * beat)
        for k in range(0, 16, 2):
            put(_hat(0.03, seed=k), t0 + sw(k))
        if t0 >= build_at:
            for k in (0, 7, 10):
                put(_kick(0.5), t0 + k * s16, 0.8)
            for k in range(1, 16, 2):
                put(_hat(0.022, seed=k + 20), t0 + sw(k))
        t0 += bar; b += 1
    out[int(swell_at * SR):] = 0.0
    # part 3: midnight - everything back, bigger, the jingle as the hook
    t0, b = swell_at, 0
    while t0 < total:
        g = 1.25
        rt, ch = prog[b % 4]
        f_root = root * 2 ** ((rt - 12) / 12)
        for k in (0, 7, 10):
            put(_kick(), t0 + k * s16, 0.85 * g)
        put(_kick(0.4), t0 + 14 * s16, 0.8 * g)
        for k in (4, 12):
            put(_clap(seed=b + k), t0 + k * s16, g)
        for k in range(16):
            put(_hat(0.045 if k % 4 == 0 else 0.03, seed=k), t0 + sw(k), g)
        for j in range(6):
            put(_hat(0.022 + 0.004 * j, 0.012, seed=40 + j), t0 + 14 * s16 + j * s16 / 3, g)
        put(_bass808(f_root, beat * 1.7, 0.2), t0, g)
        put(_bass808(f_root * 1.5, beat * 0.9, 0.16, glide_from=f_root), t0 + 10 * s16, g)
        for n_ in ch:
            put(_keys(root * 2 ** ((rt + n_) / 12), bar * 0.95, 0.03), t0 + 0.02, g)
        jingle(t0, 1.1)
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
        starts_ = np.concatenate([[0], np.cumsum(D)])
        a = music(total, starts_[12], cut_at=starts_[4] + WT[4][5][1] + 0.05, jingle_at=starts_[6] + WT[6][1][1]) * 0.9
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
