# STORY SPINE (episode 042, mood: SPOOKY) -- category: SCHOOL & WORK / HABITS (whatever you quit keeps going without you)
# RULE: in this town, every time you quit something, it keeps going without you. Ripples: quit the gym and your workout
#   still runs every morning (empty treadmills on the sidewalk, dumbbells lifting themselves); the mayor quit a speech and
#   the podium is still talking (a pigeon listens); the town naps on the plaza benches through it.
# HERO: Gus, the narrator's neighbour, the town's piano tuner. WANT: to be left alone with his routine (tap the fork,
#   check the note, leave - never play). FLAW: he runs when it matters, and calls it being sensible ("quitting's fine").
# OTHER SIDE: his grandson Leo, about 10, wants to quit his Saturday recital - and Gus tells him that's fine.
# STAKES: Leo quitting the thing he loves because the person he looks up to did; Gus staying the man who walked away.
# SPOOKY: midnight, fog, the closed Old Music Hall playing by itself, glowing notes drifting from the windows; inside,
#   one spotlight, a piano playing with nobody there; it stops; the bench slides out. For him.
# THE TURN (9-10): the framed poster: RECITAL 1979 - GUS, AGE 12. It's his recital - he ran off at that exact bar.
#   His quit has kept practising alone for forty-seven years.
# THE CHOICE (11-13): Gus does what he does best and leaves - and finds Leo in the doorway (with his sheet music) and
#   half the town behind him. He turns around, sits down in front of all of them, taps the fork and plays the rest,
#   rusty - risking looking like a fool in front of his grandson and the whole town. Held beat: lights warm, notes rise.
# CHANGE (14): Saturday, Leo plays his whole recital; Gus is up out of the front row, clapping first.
# PLANTS: (1) the tuning fork (2: tap, check, leave) -> he taps it at the piano to steady himself (13).
#   (2) "quitting's fine" / quits keep going (0-1, 4) -> his quit is "touring now", Gus is its opening act (15-16).
#   (3) the poster "CLOSED"/1979 frame in the hall -> "He ran off in 1979" (9).
# THEME (never said): the things you walk away from wait for you - and so do the people watching you walk.
# SETUP/JOKE: 0 S hook, 1 J (podium still talking), 2 J (never plays one), 3 S stakes, 4 J (unc would know), 5 S spooky,
#   6 J (tune whatever that is), 7 S, 8 S/J (for him), 9 TURN, 10 J (forty-seven years), 11 J (what he does best: left),
#   12 S, 13 CHOICE + held beat, 14 S change, 15 J (touring), 16 J button (opening act).
# TRENDS (Dec 2026 search): "unc" (an older guy, said fondly), "aura" / aura farming, "W", "NPC", "chat" aside.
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

OUT = 'ep46'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time you quit something, it keeps going without you.', "The mayor quit a speech. The podium's still talking.", 'Gus tunes every piano in town. Never plays one.',
         'His grandson Leo wanted to quit his recital.', "Gus said quitting's fine. Unc would know.", 'Then the old music hall started playing at midnight.',
         'The mayor sent Gus. "Tune whatever that is."',
         'Inside, the piano was playing itself.',
         'It stopped. The bench slid out. For him.',
         'Chat, it was his recital. He ran off in 1979.',
         'His quit kept practicing. Forty-seven years.',
         'Gus did what he does best. Left.',
         'Leo was in the doorway. So was half the town.',
         'Gus sat down. Tapped the fork. Played the rest.',
         'Saturday, Leo played the whole thing. Gus clapped first.', "His quit's still out there. It's touring now.", 'Gus is the opening act.']
N = len(LINES)
SPLIT = {0: 8, 1: 5, 2: 6, 3: 3, 4: 4, 6: 4, 7: 1, 8: 2, 9: 5, 10: 4, 11: 6, 12: 5, 13: 6, 14: 6, 15: 5}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.9) * FPS) / FPS
PAUSE = {13: 1.0}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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

GUS = dict(skin='#e9b98f', shirt='#f4f1ea', jacket='#c9a227', pants='#4a4a52', hat='hair', hair='#c8c8c8', glasses=True)
GUS_KID = dict(skin='#e9b98f', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='hair', hair='#6b4226')
LEO = dict(skin='#e9b98f', shirt='#2f7fd6', pants='#2b3f5c', hat='hair', hair='#6b4226')
LEO_PJ = dict(LEO, shirt='#9fc5e8', stripes='#ffffff', pants='#9fc5e8')
LEO_SUIT = dict(LEO, shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a')
MAYOR = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#1c1c22', hair='#9a9a9a')
MAYOR_ROBE = dict(MAYOR, shirt='#f4c7d0', jacket='#7a2a3a', pants='#f4c7d0')
CLIENT = dict(skin='#f0c8a8', shirt='#d9c7f0', pants='#6a5a8a', hat='bun', hair='#e9e7e3', glasses=True)
GYM = dict(skin='#a8693f', shirt='#ff4d4d', pants='#2b3f5c', hat='cap', hatcol='#1f8fff', hair='#111111')
PJ_COLS = ['#9fc5e8', '#ffd6e0', '#c8f0c0', '#fff1a8', '#d9c7f0', '#ffcf9f']


def pj(rng):
    c = PJ_COLS[rng.integers(len(PJ_COLS))]
    p = rperson(rng)
    p.update(shirt=c, pants=c, stripes='#ffffff', jacket=None)
    if p['hat'] == 'cap':
        p['hat'] = 'beanie'
    return p


def fork(sc, h, s=1.0, ring=0.0, t=0.0):
    """tuning fork held in hand h (handle down, tines up); ring = 0..1 shimmer."""
    x, y, z = h
    sc.cap((x, y - 0.02, z - 0.05), (x, y + 0.1 * s, z - 0.05), 0.014 * s, '#c9ccd2', mat=SMOOTH)
    sc.ell((x, y + 0.12 * s, z - 0.05), (0.035 * s, 0.022 * s, 0.014 * s), '#c9ccd2', SMOOTH)
    for sx in (-1, 1):
        wob = 0.004 * ring * math.sin(t * 90) * sx
        sc.cap((x + sx * 0.026 * s + wob, y + 0.13 * s, z - 0.05), (x + sx * 0.026 * s + wob, y + 0.3 * s, z - 0.05),
               0.009 * s, '#e3e6ea', mat=SMOOTH)
    if ring > 0:
        for k in range(3):
            a = (t * 2.2 + k / 3) % 1.0
            glow(sc, (x, y + 0.24 * s, z - 0.05), 0.08 + 0.3 * a, (0.75, 0.9, 1.0), 0.35 * ring * (1 - a))


def note(sc, p, s=1.0, col='#ffd77a', glowing=True):
    """a floating eighth note (head + stem + flag)."""
    x, y, z = p
    mat = yarn3d.EMIT if glowing else SMOOTH
    sc.ell((x, y, z), (0.07 * s, 0.05 * s, 0.03 * s), col, mat, R=rotm(0, 0, 0.4))
    sc.cap((x + 0.06 * s, y, z), (x + 0.06 * s, y + 0.22 * s, z), 0.012 * s, col, mat=mat)
    sc.cap((x + 0.06 * s, y + 0.22 * s, z), (x + 0.13 * s, y + 0.13 * s, z), 0.012 * s, col, mat=mat)


def notes_rise(sc, t, src, n=6, spread=0.6, h=2.2, s=1.0, col='#ffd77a', seed=0, glowing=True):
    rng = np.random.default_rng(seed)
    for k in range(n):
        ph, sp = rng.uniform(0, 1), rng.uniform(0.25, 0.4)
        a = (t * sp + ph) % 1.0
        x = src[0] + spread * math.sin(k * 2.3 + t * 1.3) * (0.4 + a)
        note(sc, (x, src[1] + a * h, src[2] + 0.2 * math.sin(k)), s * (0.8 + 0.3 * math.sin(k)), col, glowing)


def keys_row(sc, x0, y, z, depth=0.5, t=0.0, play=0.0, seed=0, vert=False):
    """keyboard along z centred on z (keys point toward -x), keys dip when play > 0."""
    sc.box((x0, y, z), (0.12, 0.035, depth + 0.02), '#f6f4ee', SMOOTH, round_=0.005)
    n = 14
    for k in range(n):
        zk = z - depth + (k + 0.5) * 2 * depth / n
        dip = 0.0
        if play > 0 and math.sin(t * 13 + k * 2.7 + seed) > 0.55:
            dip = 0.018 * play
        if k % 7 not in (2, 6):
            sc.box((x0 + 0.03, y + 0.045 - dip, zk + depth / n), (0.07, 0.022, 0.018), '#1c1c22', SMOOTH, round_=0.004)
        sc.box((x0 - 0.02, y + 0.036 - dip * 0.8, zk), (0.1, 0.004, depth / n * 0.8), '#ffffff', SMOOTH, round_=0.002)


def grand_piano(sc, x0, z, t=0.0, play=0.0, lid=True, sheet=True, seed=0, y0=0.0):
    """grand piano on the floor at height y0, keyboard at x0 facing -x, body toward +x."""
    y = y0
    blk = '#1a1a1f'
    sc.box((x0 + 0.75, y + 0.95, z), (0.72, 0.12, 0.55), blk, SMOOTH, round_=0.04)
    sc.ell((x0 + 1.42, y + 0.95, z + 0.1), (0.55, 0.12, 0.45), blk, SMOOTH)
    sc.box((x0 + 0.05, y + 0.86, z), (0.1, 0.03, 0.6), blk, SMOOTH, round_=0.01)           # key bed
    keys_row(sc, x0 - 0.08, y + 0.88, z, 0.5, t, play, seed)
    sc.box((x0 + 0.08, y + 1.0, z), (0.04, 0.1, 0.58), blk, SMOOTH, round_=0.01)           # fallboard
    for lx, lz in ((x0 + 0.15, z - 0.45), (x0 + 0.15, z + 0.45), (x0 + 1.6, z + 0.15)):
        sc.box((lx, y + 0.42, lz), (0.06, 0.42, 0.06), blk, SMOOTH, round_=0.02)
    if lid:
        sc.box((x0 + 0.95, y + 1.38, z + 0.32), (0.85, 0.02, 0.5), blk, SMOOTH, round_=0.01, R=rotm(0, -0.75, 0))
        sc.cap((x0 + 0.9, y + 1.07, z - 0.4), (x0 + 0.9, y + 1.62, z - 0.05), 0.012, '#c9a24a', mat=SMOOTH)
    if sheet:
        sc.box((x0 + 0.16, y + 1.22, z), (0.02, 0.15, 0.24), '#fbf6e6', SMOOTH, round_=0.005, R=rotm(0, 0, 0.25))
        for k in range(4):
            sc.box((x0 + 0.13 - 0.008 * k, y + 1.3 - 0.06 * k, z), (0.006, 0.004, 0.2), '#555555', SMOOTH, round_=0.0,
                   R=rotm(0, 0, 0.25))


def bench_seat(sc, x, z, y0=0.0, col='#1a1a1f'):
    sc.box((x, y0 + 0.5, z), (0.2, 0.04, 0.42), col, SMOOTH, round_=0.02)
    for sz in (-0.34, 0.34):
        sc.box((x, y0 + 0.24, z + sz), (0.16, 0.24, 0.03), col, SMOOTH, round_=0.01)


def upright_piano(sc, x, z, wood='#5a3a22', t=0.0, play=0.0, lid_open=False):
    """upright against a back wall at depth z, keyboard facing -z, centred on x."""
    sc.box((x, 0.75, z), (0.8, 0.75, 0.22), wood, SMOOTH, round_=0.03)
    sc.box((x, 1.53, z - 0.02), (0.84, 0.04, 0.26), vc.shade(wood, 1.15), SMOOTH, round_=0.02)
    sc.box((x, 0.72, z - 0.36), (0.78, 0.05, 0.16), wood, SMOOTH, round_=0.02)
    sc.push((x, 0.78, z - 0.36), rotm(math.pi / 2, 0, 0), 1.0)
    keys_row(sc, 0.0, 0.0, 0.0, 0.7, t, play)
    sc.pop()
    for sx in (-0.72, 0.72):
        sc.box((x + sx, 0.36, z - 0.42), (0.05, 0.36, 0.05), wood, SMOOTH, round_=0.02)
    if lid_open:
        sc.box((x, 1.62, z + 0.05), (0.8, 0.02, 0.2), vc.shade(wood, 1.2), SMOOTH, round_=0.01, R=rotm(0, 0.9, 0))
    sc.box((x, 1.15, z - 0.24), (0.3, 0.14, 0.015), '#fbf6e6', SMOOTH, round_=0.004)


def metronome(sc, p, t, s=1.0):
    x, y, z = p
    sc.ell((x, y + 0.12 * s, z), (0.09 * s, 0.14 * s, 0.06 * s), '#8a5a33', SMOOTH)
    sc.box((x, y + 0.02 * s, z), (0.1 * s, 0.02 * s, 0.07 * s), '#6b4426', SMOOTH, round_=0.01)
    a = 0.5 * math.sin(t * 6)
    sc.cap((x, y + 0.04 * s, z - 0.07 * s), (x + 0.22 * s * math.sin(a), y + 0.04 * s + 0.22 * s * math.cos(a), z - 0.07 * s),
           0.008 * s, '#d9d9d9', mat=SMOOTH)


def toolbox(sc, p, s=1.0):
    x, y, z = p
    sc.box((x, y - 0.13 * s, z), (0.2 * s, 0.1 * s, 0.09 * s), '#c0392b', SMOOTH, round_=0.015)
    sc.cap((x - 0.1 * s, y, z), (x + 0.1 * s, y, z), 0.014 * s, '#2a2a30', mat=SMOOTH)


def treadmill(sc, x, z, t, yaw=0.0):
    sc.push((x, 0.12, z), rotm(yaw, 0, 0), 1.0)
    sc.box((0, 0.1, 0), (0.42, 0.1, 0.95), '#2a2a30', SMOOTH, round_=0.03)
    for k in range(7):                                                                  # belt stripes rolling toward +z
        zz = ((k * 0.28 + t * 1.6) % 1.9) - 0.95
        sc.box((0, 0.205, zz), (0.34, 0.004, 0.03), '#4a4a52', SMOOTH, round_=0.0)
    for sx in (-0.4, 0.4):
        sc.cap((sx, 0.2, -0.75), (sx, 1.2, -0.95), 0.03, '#b0b0b8', mat=SMOOTH)
    sc.box((0, 1.25, -0.97), (0.42, 0.12, 0.06), '#2a2a30', SMOOTH, round_=0.02)
    sc.box((0, 1.27, -1.03), (0.25, 0.06, 0.005), '#7dff9a', yarn3d.EMIT, round_=0.005)
    sc.pop()


def dumbbell(sc, p, t, k=0):
    x, y, z = p
    y = y + 0.25 * abs(math.sin(t * 3 + k))
    sc.cap((x - 0.15, y, z), (x + 0.15, y, z), 0.02, '#9a9aa2', mat=SMOOTH)
    for sx in (-0.15, 0.15):
        sc.cyl((x + sx, y, z), 0.08, 0.04, '#2a2a30', SMOOTH, round_=0.01, R=rotm(0, 0, math.pi / 2))


def donut(sc, p, s=1.0):
    x, y, z = p
    sc.cyl((x, y, z), 0.09 * s, 0.03 * s, '#d8a05a', SMOOTH, round_=0.025 * s)
    sc.cyl((x, y + 0.02 * s, z), 0.085 * s, 0.012 * s, '#ff8fd1', SMOOTH, round_=0.01 * s)


def living_room(sc, t, wall='#e8d6b8', floor='#a07a52', piano_play=0.0, poster=None, lid_open=False, cat_on=True):
    room(sc, wall, floor)
    upright_piano(sc, 0.0, 2.6, t=t, play=piano_play, lid_open=lid_open)
    V(sc, (-2.2, 2.4, 2.86), (1.1, 0.8, 0.06), '#6b4426', 'plank')                           # framed picture
    V(sc, (-2.2, 2.4, 2.83), (0.9, 0.6, 0.02), '#9fd0ff', 'clean')
    V(sc, (-2.2, 2.25, 2.82), (0.9, 0.3, 0.01), '#5aa05a', 'clean')
    V(sc, (2.6, 0.5, 2.3), (0.9, 1.0, 0.9), '#6b8fb0', 'ribs')                                 # armchair
    V(sc, (2.6, 1.2, 2.7), (0.9, 0.8, 0.2), '#6b8fb0', 'ribs')
    V(sc, (-2.8, 0.9, 2.5), (0.7, 1.8, 0.5), '#8a5a33', 'plank')                               # bookshelf
    for k in range(3):
        for j in range(4):
            V(sc, (-3.0 + j * 0.15, 0.5 + k * 0.55, 2.3), (0.1, 0.36, 0.3), ['#c0392b', '#2f7fd6', '#2ecc71', '#ffd23f'][(j + k) % 4])
    V(sc, (1.4, 0.03, 0.8), (2.4, 0.04, 1.6), '#c94d4d', 'stripe', '#e8a0a0')                  # rug
    sc.cyl((1.5, 0.05, 2.75), 0.18, 0.05, '#6b4426', SMOOTH, round_=0.02)                       # plant
    sc.ell((1.5, 0.55, 2.75), (0.28, 0.45, 0.28), '#2e8b3a', SMOOTH)
    if poster:
        V(sc, (-1.3, 2.3, 2.86), (0.8, 1.0, 0.04), '#fbf6e6', 'clean')
        label(sc, (-1.3, 2.55, 2.82), poster[0], 0.12, (0.6, 0.12, 0.1))
        label(sc, (-1.3, 2.3, 2.82), poster[1], 0.09, (0.2, 0.15, 0.1))
        note(sc, (-1.35, 1.95, 2.82), 0.8, '#2a2a30', False)
    if cat_on:
        vc.cat(sc, (0.55, 1.57, 2.55), 0.55, 0.3, fur='#ff9a3c', t=t, lid=0.5 + 0.3 * math.sin(t * 2))


HALL_X = -0.7          # keyboard edge of the grand piano on stage
HALL_Z = 1.7


def hall(sc, t, mode='dark', play=0.0, bench_x=None, seats=True, sheet=True, metro=False, cobwebs=False, banner=None):
    """the Old Music Hall inside: stage, red curtains, gold frame, rows of red seats, doors at the back (z=-5.2)."""
    wood, red, gold = '#8a5a33', '#8a1c2b', '#c9a24a'
    sc.box((0, -0.05, -1.5), (7, 0.05, 6), '#5a3a26', SMOOTH, round_=0.0)                     # floor
    sc.box((0, 0.25, 1.9), (5.0, 0.25, 1.7), wood, SMOOTH, round_=0.0)                        # stage
    sc.box((0, 0.48, 0.2), (5.0, 0.02, 0.03), gold, SMOOTH, round_=0.0)
    V(sc, (0, 2.8, 3.6), (13.4, 5.6, 0.2), red, 'ribs')                                         # back curtain
    V(sc, (0, 5.75, -2.5), (13.4, 0.2, 12.4), '#4a1e1e', 'plank')                               # ceiling
    for sx in (-1, 1):
        V(sc, (sx * 4.3, 2.8, 0.5), (1.4, 5.6, 0.3), red, 'ribs')                               # side curtains
        V(sc, (sx * 5.15, 2.8, 0.45), (0.3, 5.6, 0.5), gold, 'metal')                           # gold frame
        V(sc, (sx * 6.5, 2.8, -2.5), (0.3, 5.6, 12.0), '#6a2a2a', 'tiles')                       # side walls
    V(sc, (0, 5.25, 0.45), (10.6, 0.9, 0.5), gold, 'metal')                                     # top valance
    V(sc, (0, 4.6, 0.4), (8.6, 0.5, 0.3), red, 'ribs')
    if banner:
        label(sc, (0, 5.25, 0.17), banner, 0.36, (0.35, 0.05, 0.08))
    else:
        label(sc, (0, 5.25, 0.17), 'OLD MUSIC HALL', 0.34, (0.35, 0.05, 0.08))
    V(sc, (0, 2.8, -5.3), (13.0, 5.6, 0.2), '#6a2a2a', 'tiles')                                 # back wall
    sc.box((0, 1.3, -5.18), (0.85, 1.3, 0.02), '#8fb0e8' if mode in ('dark', 'night') else '#fff1c0', yarn3d.EMIT, round_=0.0)  # open doors
    for sx in (-1, 1):
        V(sc, (sx * 1.05, 1.3, -5.12), (0.25, 2.7, 0.1), '#4a2a1a', 'plank')
        V(sc, (sx * 1.35, 1.3, -4.75), (0.5, 2.6, 0.06), '#5a3a22', 'plank', R=rotm(sx * 0.9, 0, 0))   # door leaves open
    V(sc, (0, 2.75, -5.12), (2.4, 0.2, 0.1), '#4a2a1a', 'plank')
    if seats:
        for row, z in enumerate((-1.3, -2.3, -3.3, -4.3)):
            for sx in (-1, 1):
                for k in range(5):
                    x = sx * (1.0 + k * 0.85)
                    sc.box((x, 0.38, z), (0.34, 0.08, 0.3), red, SMOOTH, round_=0.03)
                    sc.box((x, 0.72, z - 0.28), (0.34, 0.32, 0.06), red, SMOOTH, round_=0.03)
                    sc.box((x, 0.18, z), (0.06, 0.18, 0.06), '#2a2a30', SMOOTH, round_=0.01)
    grand_piano(sc, HALL_X, HALL_Z, t, play, sheet=sheet, y0=0.5)
    bx = HALL_X - 0.55 if bench_x is None else bench_x
    bench_seat(sc, bx, HALL_Z, 0.5)
    if metro:
        metronome(sc, (HALL_X + 0.7, 1.08, HALL_Z - 0.3), t, 1.0)
    if cobwebs:
        for k, (cx, cy, cz) in enumerate(((HALL_X + 1.6, 1.09, HALL_Z + 0.35), (HALL_X + 0.4, 1.1, HALL_Z + 0.3))):
            for j in range(3):
                sc.cap((cx, cy, cz), (cx + 0.25 * math.cos(j * 1.1), cy + 0.25 * math.sin(j * 1.1) + 0.1, cz + 0.05), 0.004,
                       '#e8e8f0', mat=SMOOTH)
    # framed 1979 recital poster on the left proscenium
    V(sc, (-3.9, 2.1, 0.14), (1.0, 1.35, 0.06), gold, 'metal')
    V(sc, (-3.9, 2.1, 0.1), (0.85, 1.2, 0.02), '#f1e2bd', 'clean')
    label(sc, (-3.9, 2.55, 0.08), 'RECITAL', 0.16, (0.5, 0.1, 0.1))
    label(sc, (-3.9, 2.35, 0.08), '1979', 0.16, (0.5, 0.1, 0.1))
    label(sc, (-3.9, 1.65, 0.08), 'GUS, AGE 12', 0.11, (0.2, 0.15, 0.1))
    sc.ell((-3.9, 2.0, 0.08), (0.12, 0.16, 0.01), '#6b4226', SMOOTH)                              # little portrait
    if mode in ('dark', 'night'):
        beam(sc, (HALL_X + 0.6, 5.6, 0.6), (HALL_X + 0.5, 0.9, HALL_Z - 0.1), 0.08, 1.0, 0.22)
        glow(sc, (HALL_X + 0.4, 1.2, HALL_Z - 0.2), 0.9, (1.0, 0.92, 0.75), 0.22)
    else:
        for k in range(5):
            glow(sc, (-3.2 + 1.6 * k, 4.9, 0.1), 0.35, (1.0, 0.88, 0.6), 0.35)


def seated_audience(sc, t, seed, rows=(-1.3, -2.3), n=8, react='smile', pajamas=False, skip=()):
    rng = np.random.default_rng(seed)
    k = 0
    for row, z in enumerate(rows):
        for sx in (-1, 1):
            for j in range(4):
                x = sx * (1.0 + j * 0.85)
                p = pj(rng) if pajamas else rperson(rng)
                if (row, sx, j) in skip or rng.random() > n / 16:
                    continue
                kw = dict(mood='smile', arm=0.1, look=(-x * 0.1, 0.2))
                if react == 'cheer':
                    kw = dict(mood='smile', arm=2.3 + 0.3 * math.sin(t * 10 + k), arm2=2.3 + 0.3 * math.sin(t * 9 + k + 1),
                              look=(0, 0.3))
                elif react == 'shock':
                    kw = dict(mood='shock', arm=0.2, look=(0, 0.3))
                elif react == 'clap':
                    cl = abs(math.sin(t * 9 + k))
                    kw = dict(mood='smile', arm=0.1, hold=0.75, arm2=0.15 + 0.2 * cl, look=(0, 0.3))
                noob(sc, (x, 0.3, z - 0.05), 0.78, math.pi, sit=True, **kw, **p)
                k += 1


def hall_front(sc, t, seed=5, night=True, poster=None):
    """the Old Music Hall from the street: brick front, columns, arched windows, gold sign."""
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=not night, kids=not night, benches=True, sky=not night)
    if night:
        house_lights(sc, seed, 1.0)
        lamp_glows(sc, t)
    V(sc, (0, 2.3, 5.4), (8.4, 4.6, 0.6), '#8a3a2a', 'brick')
    V(sc, (0, 4.9, 5.3), (9.0, 0.6, 1.0), '#efe6d2', 'clean')
    V(sc, (0, 5.5, 5.4), (5.0, 0.8, 0.6), '#efe6d2', 'clean')
    for x in (-3.4, -1.7, 1.7, 3.4):
        V(sc, (x, 2.3, 4.95), (0.4, 4.4, 0.4), '#f8f4ea', 'clean')
    signboard(sc, (0, 4.25, 4.95), 2.0, 0.3, '#2a1a12', 'OLD MUSIC HALL', (1.0, 0.85, 0.4), 0.34)
    winc = '#ffd77a' if night else '#3a4a6a'
    for x in (-2.55, 2.55):
        for y in (1.6, 3.2):
            V(sc, (x, y, 5.08), (0.8, 1.0, 0.04), winc, 'clean', glow=night)
            V(sc, (x, y, 5.05), (0.06, 1.0, 0.02), '#2a1a12')
            if night:
                glow(sc, (x, y, 5.0), 0.55, (1.0, 0.85, 0.5), 0.25)
    V(sc, (0, 1.2, 5.08), (1.4, 2.4, 0.06), '#4a2a1a', 'plank')                               # doors
    V(sc, (0, 0.1, 4.55), (3.0, 0.2, 0.6), '#d8d2c4', 'tiles')                                 # steps
    if poster:
        V(sc, (1.35, 1.5, 5.0), (1.0, 1.3, 0.04), '#fbf6e6', 'clean')
        label(sc, (1.35, 1.85, 4.96), poster[0], 0.18, (0.6, 0.12, 0.1))
        label(sc, (1.35, 1.5, 4.96), poster[1], 0.13, (0.2, 0.15, 0.1))
        label(sc, (1.35, 1.2, 4.96), poster[2], 0.1, (0.2, 0.15, 0.1))


def plaza(sc, t, seed=5):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=True, kids=False, benches=False)
    V(sc, (0, 1.9, 5.2), (8.0, 3.8, 0.6), '#efe6d2', 'plank')                                         # town hall front
    V(sc, (0, 4.0, 5.0), (8.6, 0.4, 1.0), '#c9b89a', 'clean')
    for x in (-3.2, -1.6, 1.6, 3.2):
        V(sc, (x, 1.9, 4.75), (0.36, 3.6, 0.36), '#f8f4ea', 'clean')
    V(sc, (0, 1.3, 4.86), (1.4, 2.4, 0.08), '#6b4426', 'plank')
    signboard(sc, (0, 3.45, 4.66), 1.6, 0.26, '#2f4a6a', 'TOWN HALL', (1, 0.95, 0.8), 0.3)
    for k in range(6):
        sc.box((-3.5 + 1.4 * k, 3.1 + 0.15 * (k % 2), 4.5), (0.35, 0.22, 0.01), ['#e8322b', '#ffffff', '#2f7fd6'][k % 3],
               SMOOTH, round_=0.0, R=rotm(0, 0, 0.1 * math.sin(t * 2 + k)))


def podium(sc, x, z, t):
    V(sc, (x, 0.55, z), (0.9, 1.1, 0.6), '#6b4426', 'plank')
    V(sc, (x, 0.75, z - 0.31), (0.6, 0.3, 0.02), '#f4c430', 'metal')
    mic(sc, (x, 1.45, z - 0.15), 0.5)
    for k in range(3):                                                                # sound rings: still talking
        a = (t * 1.4 + k / 3) % 1.0
        glow(sc, (x, 1.55, z - 0.35), 0.1 + 0.5 * a, (1.0, 1.0, 1.0), 0.3 * (1 - a))


def ripple_street(sc, t, seed):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=True, kids=True, benches=False)


# ---------------------------------------------------------------- shot plan
KIND, FOG, DIST = {}, {}, {}
for _k in [(5, 0), (6, 0), (6, 1)]:
    KIND[_k] = 'night'
for _k in [(7, 0), (7, 1), (8, 0), (8, 1), (9, 0), (10, 0), (10, 1), (11, 0), (11, 1), (12, 0), (12, 1), (13, 0)]:
    KIND[_k] = 'dark'
KIND[(9, 1)] = 'sepia'
KIND[(13, 1)] = 'warm'
FOG.update({(5, 0): 0.3, (6, 0): 0.3, (6, 1): 0.25, (7, 0): 0.35, (7, 1): 0.3, (8, 0): 0.2, (8, 1): 0.3, (9, 0): 0.2,
            (10, 0): 0.25, (10, 1): 0.2, (11, 0): 0.25, (11, 1): 0.25, (12, 0): 0.3, (12, 1): 0.25, (13, 0): 0.15,
            (13, 1): 0.1})
DIST.update({(0, 0): 1.0, (5, 0): 1.0, (7, 0): 1.0, (11, 0): 1.0, (11, 1): 1.0, (12, 1): 1.0, (13, 1): 1.0, (9, 1): 1.0,
             (15, 1): 1.0, (15, 0): 1.0, (16, 0): 1.0, (13, 0): 1.0, (14, 0): 1.0, (1, 1): 1.6, (4, 1): 1.6, (12, 0): 1.5})


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.7)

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
        PX = HALL_X - 0.55                                     # where the pianist sits
        # ---------------- 0-2: the rule, the town, Gus
        if i == 0 and part == 0:            # island -> a front sidewalk: an empty treadmill running, its owner with a donut
            ripple_street(sc, t, 0); crowd(sc, t, 1, n=18, xr=(-8, 8), pets=0.6, near=-1.0, far=6)
            treadmill(sc, 0.9, -1.9, t, 0.4)
            a = noob(sc, (-0.7, 0.12, -1.9), 0.92, 0.5, mood='smug', arm=0.1, arm2=1.0, hold=0.75, look=(0.7, 0), **GYM)
            h = a['hand1']; donut(sc, (h[0], h[1] + 0.06, h[2] - 0.1), 1.0)
            vc.dog(sc, (-1.7, 0.12, -2.1), 0.6, 0.6, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t, look=(0.8, 0))
            return (sc,) + zoom_in(t, dur, (0.6, 2.2, -6.6), (0.2, 1.3, -1.9))
        if i == 0 and part == 1:            # closer: belt rolling, dumbbells lifting themselves; he shrugs
            ripple_street(sc, t, 0); crowd(sc, t, 2, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            treadmill(sc, 0.9, -1.7, t, 1.25)
            dumbbell(sc, (1.6, 0.4, -2.2), t, 0); dumbbell(sc, (1.95, 0.4, -2.0), t, 2)
            a = noob(sc, (-0.9, 0.12, -1.9), 0.92, 0.5, mood='smile', look=(0.7, 0.1), pose='shrug', **GYM)
            donut(sc, (a['hand-1'][0], a['hand-1'][1] + 0.05, a['hand-1'][2] - 0.05), 1.0)
            label(sc, (-0.9, 2.95, -1.9), 'quit in march', 0.17, kind='bubble')
            return (sc,) + cam((-0.2, 1.8, -5.0), (-0.1, 1.1, -1.9), t, dur, 0.12, 0.006, 48)
        if i == 1 and part == 0:            # plaza: the mayor wanders off with an ice cream; the town sleeps on the benches
            plaza(sc, t, 5)
            podium(sc, 1.6, 1.6, t)
            mx = -0.6 - 0.5 * u
            a = noob(sc, (mx, 0.12, 0.2), 0.95, 0.6, walk=t * 6, swing=0.6, mood='smug', arm=0.1, arm2=1.1, hold=0.6,
                     look=(0.5, 0.2), **MAYOR)
            h = a['hand1']
            sc.cap((h[0], h[1] - 0.02, h[2] - 0.08), (h[0], h[1] + 0.14, h[2] - 0.1), 0.035, '#e8c27a', r2=0.01, mat=SMOOTH)
            sc.ell((h[0], h[1] + 0.2, h[2] - 0.1), (0.07, 0.07, 0.07), '#ff8fd1', SMOOTH)
            rng = np.random.default_rng(6)
            for k, x in enumerate((-3.2, 3.6)):
                bench(sc, x, 1.0)
                noob(sc, (x, 0.35, 1.2), 0.8, 0.0, sit=True, mood='flat', lid=1.0, arm=0.1, **rperson(rng))
            crowd(sc, t, 7, n=8, xr=(-7, 7), pets=0.5, near=3.0)
            return (sc,) + cam((-0.6, 2.1, -4.6), (0.3, 1.3, 1.0), t, dur, 0.15, 0.006, 50)
        if i == 1 and part == 1:            # close: the podium alone, still going. a pigeon listens.
            plaza(sc, t, 5)
            podium(sc, 0.0, 1.6, t)
            bird(sc, 0.35, 1.12, 1.35, t, 1)
            label(sc, (0.0, 2.55, 1.6), '...and furthermore', 0.17, kind='bubble')
            crowd(sc, t, 8, n=10, xr=(-7, 7), pets=0.5, near=3.0)
            return (sc,) + cam((0.6, 1.7, -1.6), (0.0, 1.3, 1.6), t, dur, 0.2, 0.005, 46)
        if i == 2 and part == 0:            # a client's living room: Gus taps the fork, ear to the piano
            living_room(sc, t, lid_open=True)
            a = noob(sc, (-0.35, 0.0, 1.85), 0.95, 0.35, mood='flat', arm=0.1, arm2=1.3, hold=0.55, look=(0.5, 0.1), **GUS)
            fork(sc, a['hand1'], 1.0, ring=1.0 if (t % 1.2) < 0.8 else 0.0, t=t)
            toolbox(sc, (-1.4, 0.25, 1.6), 1.0)
            noob(sc, (1.7, 0.0, 1.2), 0.9, -0.5, mood='smile', arm=0.1, look=(-0.6, 0), **CLIENT)
            return (sc,) + cam((0.4, 1.9, -1.6), (0.0, 1.6, 1.8), t, dur, 0.22, 0.004, 46)
        if i == 2 and part == 1:            # "play something?" - he shrugs, lid down, out the door
            living_room(sc, t)
            gx = 0.2 - 0.8 * ease(u * 1.3)
            a = noob(sc, (gx, 0.0, 1.5), 0.95, 0.3, walk=t * 6 * (u > 0.3), swing=0.6 if u > 0.3 else 0.0, mood='flat',
                     arm=0.1, look=(0.3, 0), pose='shrug' if u < 0.35 else None, **GUS)
            toolbox(sc, a['hand1'] if u > 0.35 else (-1.4, 0.25, 1.6), 1.0)
            noob(sc, (1.6, 0.0, 1.1), 0.9, -0.5, mood='smile', arm=0.1, arm2=1.6, look=(-0.6, 0), talk=0.3, **CLIENT)
            label(sc, (1.6, 2.85, 1.1), 'play something?', 0.17, kind='bubble')
            return (sc,) + cam((0.8, 1.9, -2.6), (0.4, 1.5, 1.4), t, dur, 0.12, 0.004, 48)
        # ---------------- 3-4: Leo wants out; Gus says that's fine
        if i == 3 and part == 0:            # Leo at Gus's upright, sheet music, slumped
            living_room(sc, t, wall='#c8d8e8', floor='#8a6a4a', poster=('RECITAL', 'SATURDAY'), cat_on=False)
            noob(sc, (0.1, 0.0, 1.7), 0.72, 0.0, sit=True, mood='sad', arm=0.1, arm2=0.6, hold=0.6, look=(0, -0.3), **LEO)
            bench_seat(sc, 0.1, 1.9)
            vc.dog(sc, (1.3, 0.0, 1.3), 0.6, -0.4, fur='#f2f2f2', belly='#ffffff', ear='#c98a4b', t=t, look=(-0.6, 0.1))
            return (sc,) + cam((0.6, 1.5, -0.8), (0.1, 1.2, 1.7), t, dur, 0.2, 0.004, 46)
        if i == 3 and part == 1:            # facepalm under the RECITAL poster
            living_room(sc, t, wall='#c8d8e8', floor='#8a6a4a', poster=('RECITAL', 'SATURDAY'), cat_on=False)
            noob(sc, (-0.6, 0.0, 1.6), 0.72, 0.25, mood='sad', look=(0, -0.2), pose='facepalm', **LEO)
            vc.dog(sc, (0.6, 0.0, 1.2), 0.6, -0.4, fur='#f2f2f2', belly='#ffffff', ear='#c98a4b', t=t, look=(-0.6, 0.1))
            return (sc,) + cam((-0.3, 1.8, -1.6), (-0.9, 1.5, 1.8), t, dur, 0.15, 0.004, 46)
        if i == 4 and part == 0:            # Gus: "quitting's fine."
            living_room(sc, t, wall='#c8d8e8', floor='#8a6a4a', poster=('RECITAL', 'SATURDAY'), cat_on=False)
            noob(sc, (-0.8, 0.0, 1.4), 0.72, 0.4, mood='sad', arm=0.1, look=(0.7, 0.2), **LEO)
            noob(sc, (0.7, 0.0, 1.4), 0.95, -0.4, mood='smile', talk=speak(t), arm=0.1, look=(-0.6, -0.1), **GUS)
            label(sc, (0.7, 3.0, 1.4), "quitting's fine.", 0.17, kind='bubble')
            return (sc,) + cam((0.1, 1.8, -2.4), (0.0, 1.4, 1.4), t, dur, 0.15, 0.004, 48)
        if i == 4 and part == 1:            # unc would know: smug shrug, low angle
            living_room(sc, t, wall='#c8d8e8', floor='#8a6a4a', poster=('RECITAL', 'SATURDAY'), cat_on=False)
            noob(sc, (0.2, 0.0, 1.4), 0.95, -0.15, mood='smug', look=(0, 0.1), pose='shrug', **GUS)
            return (sc,) + cam((0.0, 1.2, -1.4), (0.15, 1.8, 1.4), t, dur, 0.18, 0.004, 46)
        # ---------------- 5-6: midnight, the hall plays
        if i == 5:                          # island -> the Old Music Hall at midnight, glowing notes drifting out
            hall_front(sc, t, 5, night=True)
            notes_rise(sc, t, (-2.55, 3.4, 4.9), 5, 0.6, 2.5, 1.2, seed=1)
            notes_rise(sc, t, (2.55, 3.4, 4.9), 5, 0.6, 2.5, 1.2, seed=2)
            rng = np.random.default_rng(9)
            for k, x in enumerate((-2.2, 2.4)):
                noob(sc, (x, 0.12, BACK_Z), 0.82, math.pi * 0.0, mood='shock', arm=0.1, look=(0, 0.5), **pj(rng))
            owl(sc, (3.6, 2.3, 4.4), 0.6, t, 0)
            return (sc,) + zoom_in(t, dur, (0.4, 2.3, -3.2), (0.0, 2.5, 4.6))
        if i == 6 and part == 0:            # pajama neighbours on the street, the mayor in a robe points at the hall
            hall_front(sc, t, 5, night=True)
            notes_rise(sc, t, (-2.55, 3.4, 4.9), 4, 0.6, 2.5, 1.2, seed=1)
            rng = np.random.default_rng(10)
            for k, x in enumerate((-2.4, 1.0, 2.6)):
                noob(sc, (x, 0.12, -0.2 + 0.4 * (k % 2)), 0.82, math.pi + 0.3 * (1 - k), mood='shock', arm=0.1, look=(0, 0.4), **pj(rng))
            noob(sc, (-0.7, 0.12, -1.0), 0.95, 0.5, mood='flat', look=(0.5, 0), pose='point', **MAYOR_ROBE)
            label(sc, (2.6, 3.0, 0.2), 'did you hear that?', 0.17, kind='bubble')
            vc.dog(sc, (1.8, 0.12, -0.4), 0.55, 0.3, fur='#3b2a20', belly='#c98a4b', ear='#2a1a10', t=t, look=(0, 0.4))
            return (sc,) + cam((-0.4, 2.0, -5.6), (0.2, 1.8, 1.0), t, dur, 0.12, 0.006, 50)
        if i == 6 and part == 1:            # "tune whatever that is." - the mayor hands Gus a flashlight
            hall_front(sc, t, 5, night=True)
            noob(sc, (-0.75, 0.12, -1.0), 0.95, -0.55, mood='flat', talk=speak(t), arm=0.1, arm2=1.2, hold=0.6, look=(0.6, 0),
                 **MAYOR_ROBE)
            a = noob(sc, (0.75, 0.12, -1.0), 0.95, 0.55, mood='sad', arm=0.1, arm2=1.0, hold=0.7, look=(-0.6, 0), **GUS)
            flashlight(sc, a['hand1'], (0.4, 0.2, 2.5), 1.0)
            toolbox(sc, a['hand-1'], 1.0)
            label(sc, (-0.75, 3.05, -1.0), 'tune whatever that is.', 0.17, kind='bubble')
            return (sc,) + cam((0.0, 1.9, -4.4), (0.0, 1.6, -1.0), t, dur, 0.15, 0.005, 46)
        # ---------------- 7-11: inside
        if i == 7 and part == 0:            # Gus in the open doors, flashlight beam cutting the fog
            hall(sc, t, 'dark', play=1.0)
            gz = -4.7 + 0.6 * u
            a = noob(sc, (0.0, 0.0, gz), 0.95, math.pi, walk=t * 4, swing=0.4, mood='scared', arm=0.1, arm2=1.0, hold=0.7,
                     look=(0, 0), **GUS)
            flashlight(sc, a['hand1'], (HALL_X + 0.6, 1.2, HALL_Z), 1.0, 0.2, 0.6)
            return (sc,) + cam((1.6, 2.6, 0.8), (0.0, 1.4, -4.4), t, dur, 0.15, 0.005, 46)
        if i == 7 and part == 1:            # the piano, alone in the spotlight, keys moving
            hall(sc, t, 'dark', play=1.0)
            notes_rise(sc, t, (HALL_X + 0.6, 1.6, HALL_Z), 5, 0.5, 1.8, 0.9, seed=3)
            return (sc,) + cam((HALL_X - 1.9, 1.9, HALL_Z - 2.6), (HALL_X + 0.2, 1.2, HALL_Z), t, dur, 0.22, 0.004, 44)
        if i == 8 and part == 0:            # it stops. Gus's face.
            hall(sc, t, 'dark', play=0.0)
            a = noob(sc, (0.3, 0.0, -1.0), 0.95, math.pi + 0.15, mood='shock', arm=0.1, arm2=1.0, hold=0.7, look=(0, 0.1), **GUS)
            flashlight(sc, a['hand1'], (HALL_X + 0.6, 1.2, HALL_Z), 1.0, 0.18, 0.5)
            return (sc,) + cam((-0.2, 1.95, 0.8), (0.3, 1.95, -1.0), t, dur, 0.15, 0.003, 44)
        if i == 8 and part == 1:            # the bench slides out. For him.
            bx = PX + 0.25 - 0.55 * ease(u * 1.6)
            hall(sc, t, 'dark', play=0.0, bench_x=bx)
            a = noob(sc, (-0.5, 0.0, -0.8), 0.95, math.pi - 0.2, mood='scared', arm=0.1, arm2=1.0, hold=0.7, look=(0, 0.2), **GUS)
            flashlight(sc, a['hand1'], (bx, 1.0, HALL_Z), 1.0, 0.18, 0.5)
            return (sc,) + cam((-2.6, 2.4, -2.2), (-0.9, 1.0, 1.0), t, dur, 0.18, 0.004, 48)
        if i == 9 and part == 0:            # flashlight on the framed poster: RECITAL 1979 - GUS, AGE 12
            hall(sc, t, 'dark')
            a = noob(sc, (-2.1, 0.0, -1.1), 0.95, math.pi - 0.6, mood='shock', arm=0.1, arm2=1.1, hold=0.8, look=(-0.3, 0.3), **GUS)
            flashlight(sc, a['hand1'], (-3.9, 2.1, 0.12), 1.0, 0.2, 0.5)
            return (sc,) + cam((-2.4, 2.2, -2.6), (-3.5, 2.0, 0.1), t, dur, 0.25, 0.004, 44)
        if i == 9 and part == 1:            # 1979: little Gus in a suit bolts off the stage, the audience gasps
            hall(sc, t, 'day', sheet=True)
            kx = HALL_X - 0.6 - 2.6 * ease(u)
            noob(sc, (kx, 0.5, HALL_Z - 0.4), 0.68, math.pi / 2, walk=t * 12, swing=1.0, mood='scared', look=(-0.5, 0), **GUS_KID)
            seated_audience(sc, t, 11, rows=(-1.3, -2.3), n=12, react='shock')
            return (sc,) + cam((1.8, 2.6, 0.2), (-2.0, 1.2, HALL_Z - 0.4), t, dur, 0.15, 0.005, 50)
        if i == 10 and part == 0:           # his quit kept practicing: metronome ticking, keys flying, notes rising
            hall(sc, t, 'dark', play=1.0, metro=True)
            notes_rise(sc, t, (HALL_X + 0.6, 1.6, HALL_Z), 6, 0.5, 1.8, 0.9, seed=4)
            return (sc,) + cam((HALL_X - 1.4, 1.75, HALL_Z - 1.6), (HALL_X + 0.3, 1.15, HALL_Z), t, dur, 0.2, 0.004, 44)
        if i == 10 and part == 1:           # forty-seven years: cobwebs on the lid, a mountain of worn sheet music
            hall(sc, t, 'dark', play=1.0, cobwebs=True)
            for k in range(9):
                sc.box((HALL_X + 0.4 + 0.05 * math.sin(k), 0.58 + 0.06 * k, HALL_Z - 1.0), (0.24, 0.03, 0.17),
                       ['#fbf6e6', '#efe4c8', '#f6eed8'][k % 3], SMOOTH, round_=0.005, R=rotm(0.3 * math.sin(k * 1.7), 0, 0))
            return (sc,) + cam((HALL_X - 0.6, 2.2, HALL_Z - 2.8), (HALL_X + 0.6, 1.0, HALL_Z - 0.3), t, dur, 0.18, 0.004, 48)
        if i == 11 and part == 0:           # Gus turns and heads up the aisle
            hall(sc, t, 'dark', play=0.4)
            gz = -0.6 - 0.8 * ease(u)
            noob(sc, (0.0, 0.0, gz), 0.95, 0.0, walk=t * 6, swing=0.7, mood='sad', arm=0.1, look=(0.2, -0.2), **GUS)
            return (sc,) + cam((0.6, 2.0, -5.0), (0.0, 1.4, -1.0), t, dur, 0.1, 0.005, 48)
        if i == 11 and part == 1:           # "Left." - wide from the stage: a small man walking toward the doors
            hall(sc, t, 'dark', play=0.4)
            gz = -2.4 - 1.0 * u
            noob(sc, (0.0, 0.0, gz), 0.95, 0.0, walk=t * 6, swing=0.7, mood='sad', arm=0.1, **GUS)
            return (sc,) + cam((HALL_X + 0.3, 3.2, HALL_Z - 0.6), (0.0, 1.2, -4.0), t, dur, 0.15, 0.004, 50)
        # ---------------- 12-13: the doorway, the choice
        if i == 12 and part == 0:           # Leo in the doorway in pajamas, holding his sheet music
            hall(sc, t, 'dark', play=0.0)
            a = noob(sc, (0.0, 0.0, -4.8), 0.72, 0.0, mood='sad', arm=0.1, arm2=1.0, hold=0.75, look=(0, 0.3), **LEO_PJ)
            h = a['hand1']
            sc.box((h[0], h[1] + 0.1, h[2] - 0.08), (0.16, 0.2, 0.01), '#fbf6e6', SMOOTH, round_=0.005, R=rotm(0, -0.3, 0))
            noob(sc, (1.25, 0.0, -3.4), 0.95, 0.35, mood='shock', arm=0.1, look=(-0.5, -0.2), **GUS)
            label(sc, (0.0, 2.15, -4.8), 'grandpa?', 0.17, kind='bubble')
            return (sc,) + cam((0.1, 1.75, -1.6), (0.0, 1.15, -4.6), t, dur, 0.18, 0.004, 44)
        if i == 12 and part == 1:           # so was half the town: pajamas and flashlights filling the doors and aisle
            hall(sc, t, 'dark', play=0.0)
            rng = np.random.default_rng(12)
            for k, (x, z) in enumerate(((-0.6, -4.9), (0.7, -4.9), (-1.8, -4.65), (1.9, -4.65), (-1.1, -4.0), (1.25, -4.05))):
                a = noob(sc, (x, 0.0, z), 0.82, 0.0, mood=['shock', 'smile'][k % 2], arm=0.1, arm2=1.0 if k % 2 else 0.1,
                         hold=0.7 if k % 2 else 0.0, look=(-x * 0.1, 0.3), **pj(rng))
                if k % 2:
                    flashlight(sc, a['hand1'], (HALL_X + 0.3, 1.0, HALL_Z - 0.5), 1.0, 0.12, 0.4)
            noob(sc, (0.0, 0.0, -3.0), 0.72, 0.0, mood='sad', arm=0.1, arm2=1.0, hold=0.75, look=(0, 0.3), **LEO_PJ)
            return (sc,) + cam((0.3, 3.0, 1.4), (0.0, 1.2, -3.8), t, dur, 0.15, 0.004, 50)
        if i == 13 and part == 0:           # Gus sits. taps the fork. A.
            hall(sc, t, 'dark', play=0.0)
            a = noob(sc, (PX, 0.9, HALL_Z), 0.95, -math.pi / 2, sit=True, mood='flat', arm=0.1, arm2=0.5, hold=0.75,
                     look=(0.2, 0.1), **GUS)
            fork(sc, a['hand1'], 1.0, ring=1.0 if t > 0.3 else 0.0, t=t)
            return (sc,) + cam((PX + 2.5, 3.0, HALL_Z - 4.4), (PX + 0.2, 1.7, HALL_Z), t, dur, 0.15, 0.003, 44)
        if i == 13 and part == 1:           # he plays the rest (held beat): lights warm, the town sits, notes rise
            hall(sc, t, 'warm', play=1.0)
            noob(sc, (PX, 0.9, HALL_Z), 0.95, -math.pi / 2, sit=True, mood='smile', arm=0.1, arm2=0.1, hold=0.65,
                 look=(0.3, 0.1), lid=0.4, **GUS)
            notes_rise(sc, t, (HALL_X + 0.6, 1.6, HALL_Z), 7, 0.7, 2.4, 1.0, seed=5)
            seated_audience(sc, t, 13, rows=(-1.3, -2.3), n=13, react='smile', pajamas=True, skip={(0, -1, 0)})
            noob(sc, (-1.0, 0.3, -1.35), 0.66, math.pi, sit=True, mood='smile', arm=0.1, look=(0, 0.3), **LEO_PJ)
            return (sc,) + cam((1.2, 4.4, -5.0), (-0.6, 1.4, HALL_Z), t, dur, 0.3, 0.003, 50)
        # ---------------- 14-16: Saturday, the tour
        if i == 14 and part == 0:           # Saturday: Leo in a little suit plays the whole thing
            hall(sc, t, 'day', play=1.0)
            noob(sc, (PX, 0.9, HALL_Z), 0.72, -math.pi / 2, sit=True, mood='smile', arm=0.1, arm2=0.1, hold=0.65,
                 look=(0.3, 0.1), **LEO_SUIT)
            notes_rise(sc, t, (HALL_X + 0.6, 1.6, HALL_Z), 5, 0.6, 2.0, 0.9, seed=6, col='#ffb347')
            seated_audience(sc, t, 14, rows=(-2.3, -3.3), n=13, react='smile')
            return (sc,) + cam((PX + 2.3, 2.9, HALL_Z - 4.2), (PX + 0.2, 1.5, HALL_Z), t, dur, 0.15, 0.004, 44)
        if i == 14 and part == 1:           # Gus clapped first: up out of the front row
            hall(sc, t, 'day', play=0.0)
            seated_audience(sc, t, 15, rows=(-1.3, -2.3), n=12, react='clap', skip={(0, -1, 0), (0, -1, 1)})
            cl = abs(math.sin(t * 9))
            noob(sc, (-1.4, 0.0, -1.35), 0.95, math.pi, mood='smile', arm=0.1, hold=0.75, arm2=0.15 + 0.25 * cl, look=(0, 0.3),
                 jump=0.04 * cl, **GUS)
            label(sc, (1.8, 2.3, -1.3), 'W unc', 0.17, kind='bubble')
            return (sc,) + cam((-1.0, 2.1, 1.2), (-1.3, 1.45, -1.4), t, dur, 0.2, 0.004, 46)
        if i == 15 and part == 0:           # daytime street: the hall's poster - THE QUIT, WORLD TOUR. A line round the block.
            hall_front(sc, t, 6, night=False, poster=('THE QUIT', 'WORLD TOUR', 'SOLD OUT'))
            crowd(sc, t, 16, n=14, xr=(-7, 7), pets=0.6, near=-2.2, far=6, avoid=(1.8, 2.0, 5.0))
            return (sc,) + cam((2.6, 2.0, -1.6), (1.4, 1.7, 4.8), t, dur, 0.15, 0.005, 46)
        if i == 15 and part == 1:           # the empty piano in the spotlight, the crowd on its feet
            hall(sc, t, 'dark', play=1.0, banner='THE QUIT - WORLD TOUR')
            notes_rise(sc, t, (HALL_X + 0.6, 1.6, HALL_Z), 7, 0.7, 2.2, 1.0, seed=7)
            seated_audience(sc, t, 17, rows=(-1.3, -2.3), n=14, react='cheer')
            confetti(sc, t, 30, (-3, 3), (-1, 2), 5.0)
            return (sc,) + swoop((2.8, 2.6, 0.2), (2.2, 2.3, -0.9), (HALL_X + 0.4, 1.4, HALL_Z), (HALL_X + 0.4, 1.4, HALL_Z), t, dur, 50)
        if i == 16:                         # Gus, opening act: little upright stage left, a bow and a wave
            hall(sc, t, 'day', play=0.0, banner='THE QUIT - WORLD TOUR')
            upright_piano(sc, -2.6, 2.4, wood='#5a3a22', t=t)
            noob(sc, (-2.0, 0.5, 1.4), 0.95, -0.2, mood='smile', look=(0.2, 0.2), pose='wave', **GUS)
            V(sc, (-3.4, 0.95, 1.2), (0.06, 0.9, 0.06), '#6b4426', 'plank')
            V(sc, (-3.4, 1.5, 1.18), (0.9, 0.5, 0.04), '#fbf6e6', 'clean')
            label(sc, (-3.4, 1.6, 1.15), 'OPENING ACT', 0.1, (0.5, 0.1, 0.1))
            label(sc, (-3.4, 1.42, 1.15), 'GUS', 0.12, (0.2, 0.15, 0.1))
            seated_audience(sc, t, 18, rows=(-1.3,), n=12, react='clap')
            return (sc,) + cam((1.6, 2.6, -1.4), (-2.2, 1.7, 1.4), t, dur, 0.15, 0.004, 46)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (2, 1): [('NPC', 0.3, 0.36, 0.3, 9, (0.75, 0.75, 0.8), 170, 0.1)],
    (4, 1): [('UNC', 0.5, 0.22, 0.1, 9, (1.0, 0.82, 0.3), 170, -0.08)],
    (5, 0): [('00:00', 0.5, 0.2, 1.4, 9, (0.6, 0.85, 1.0), 140, 0.05)],
    (10, 1): [('47 YEARS', 0.5, 0.22, 0.1, 9, (1.0, 0.85, 0.4), 130, -0.06)],
    (14, 1): [('+1000 AURA', 0.5, 0.13, 0.2, 9, (0.78, 0.5, 1.0), 120, -0.06)],
    (16, 0): [('W', 0.76, 0.24, 0.6, 9, (0.3, 0.95, 0.5), 260, 0.12)],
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
        a = music(total, sum(D[:13]) + shot_off(13, 1) + 0.3, spooky_at=sum(D[:5])) * 0.9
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
