"""Voxel (Blockbench-style) cast for Town Shorts, following the user's voxel style guide:
a few dozen sharp, freely rotated, NAMEABLE blocks per model; every surface pixel-painted at ONE pixel
size (yarn3d.VOX_PX) with 5-shade ramps, darker edges, lit top edges and a subject pattern (fur, feather,
scale, stripe, spots, plank...); one exaggerated feature per design; face = focal point.

All models stand on `pos` (feet / paws on the ground), face -z (toward the camera), y is up.
People ~2.1 units tall at s=1. Use s to scale. Every function returns anchor points (head, hands...).
"""
import math
import numpy as np
from yarn3d import Scene, rotm, PIXEL

INK = '#1b1820'
T = 0.0            # animation clock: episodes set voxcast.T = shot time each frame (drives idle motion)


def _ph(pos):
    return (pos[0] * 1.73 + pos[2] * 2.41 + pos[1] * 0.7) % (2 * math.pi)

WHITE_EYE = '#f2efe6'


def _eye(sc, x, y, z, w=0.075, look=(0, 0), lid=0.0, iris=INK, big=1.0):
    """Painted-style eye: white 2x2-px block with a 1x2-px pupil, 0.5 px proud of the face."""
    w = w * big
    sc.vox((x, y, z), (w, w * (1 - 0.7 * lid) + 0.001, 0.02), WHITE_EYE)
    sc.vox((x + look[0] * w * 0.25, y + look[1] * w * 0.2 - w * 0.25 * lid, z - 0.012),
           (w * 0.5, w * (1 - 0.75 * lid) + 0.001, 0.02), iris)


def _face(sc, hy, hw, zf, mood='smile', talk=0.0, look=(0, 0), lid=0.0, skin='#e9b98f', brow='#3b2414',
          big=1.0):
    """Face on a head block centred at (0, hy), front surface at zf (negative z)."""
    ex = hw * 0.36
    for s in (-1, 1):
        _eye(sc, s * ex, hy + hw * 0.08, zf - 0.008, look=look, lid=lid, big=big if s < 0 else 1.0)
        tilt = {'sad': 0.35, 'shock': 0.0, 'smug': -0.25, 'angry': -0.45}.get(mood, 0.0) * s
        sc.vox((s * ex, hy + hw * 0.36 + (0.02 if mood == 'shock' else 0), zf - 0.01), (0.11, 0.032, 0.02), brow,
               R=rotm(0, 0, tilt))
    sc.vox((0, hy - hw * 0.08, zf - 0.03), (0.07, 0.08, 0.06), skin)            # nose
    my = hy - hw * 0.42
    if talk > 0.05 or mood == 'shock':
        o = max(talk, 0.85 if mood == 'shock' else 0.0)
        sc.vox((0, my, zf - 0.01), (0.13, 0.03 + 0.08 * o, 0.02), '#4a1820')
        sc.vox((0, my - 0.015 * o, zf - 0.02), (0.08, 0.02 + 0.02 * o, 0.02), '#d8606a')
    elif mood == 'smile':
        sc.vox((0, my, zf - 0.01), (0.15, 0.03, 0.02), '#4a1820')
        for s in (-1, 1):
            sc.vox((s * 0.085, my + 0.022, zf - 0.01), (0.035, 0.035, 0.02), '#4a1820')
    elif mood == 'sad':
        sc.vox((0, my + 0.015, zf - 0.01), (0.13, 0.03, 0.02), '#4a1820')
        for s in (-1, 1):
            sc.vox((s * 0.075, my - 0.012, zf - 0.01), (0.035, 0.035, 0.02), '#4a1820')
    elif mood == 'smug':
        sc.vox((0.02, my, zf - 0.01), (0.15, 0.03, 0.02), '#4a1820', R=rotm(0, 0, 0.18))
    else:
        sc.vox((0, my, zf - 0.01), (0.13, 0.03, 0.02), '#4a1820')


HAIRS = ('messy', 'swoop', 'long', 'bun', 'buzz', 'spiky', 'curly')


def _hair(sc, style, hy, col, R=0.25):
    """Chunky block hair; the big, exaggerated silhouette feature for most townspeople."""
    top = hy + R
    if style == 'buzz':
        sc.vox((0, top - 0.02, 0.01), (0.52, 0.07, 0.5), col, 'fur')
        return
    sc.vox((0, top + 0.02, 0.02), (0.56, 0.12, 0.54), col, 'fur')                      # Hair_Top
    sc.vox((0, hy + 0.02, 0.25), (0.56, 0.42, 0.08), col, 'fur')                       # Hair_Back
    for s in (-1, 1):
        sc.vox((s * 0.27, hy + 0.08, 0.04), (0.06, 0.3, 0.42), col, 'fur')             # Hair_Side
    if style == 'messy':
        for i, (x, ang) in enumerate(((-0.17, 0.5), (0.0, -0.15), (0.16, -0.55))):
            sc.vox((x, top - 0.04, -0.24), (0.15, 0.14, 0.08), col, 'fur', R=rotm(0, 0.2, ang))
        sc.vox((0.1, top + 0.11, 0.05), (0.22, 0.1, 0.24), col, 'fur', R=rotm(0.3, 0, -0.35))
        sc.vox((-0.12, top + 0.1, 0.12), (0.2, 0.09, 0.2), col, 'fur', R=rotm(-0.2, 0, 0.4))
    elif style == 'swoop':
        sc.vox((-0.04, top + 0.06, -0.12), (0.5, 0.16, 0.36), col, 'fur', R=rotm(0, -0.35, 0.1))
        sc.vox((0.17, top - 0.06, -0.25), (0.2, 0.12, 0.08), col, 'fur', R=rotm(0, 0, -0.5))
    elif style == 'spiky':
        for i in range(5):
            a = -0.9 + i * 0.45
            sc.vchain([(0.2 * math.sin(a), top, 0.05), (0.32 * math.sin(a), top + 0.24, 0.08)], 0.12, 0.05, col, 'fur')
    elif style == 'curly':
        for i in range(7):
            a = i / 7 * 2 * math.pi
            sc.vox((0.22 * math.cos(a), top + 0.04, 0.05 + 0.2 * math.sin(a)), (0.16, 0.14, 0.16), col, 'fur',
                   R=rotm(a, 0.3, 0.2))
    elif style in ('long', 'bun'):
        for s in (-1, 1):
            sc.vox((s * 0.28, hy - 0.2, 0.06), (0.09, 0.62, 0.36), col, 'fur')         # long side locks
        sc.vox((0, hy - 0.18, 0.25), (0.56, 0.7, 0.08), col, 'fur')
        sc.vox((-0.1, top - 0.05, -0.25), (0.3, 0.12, 0.08), col, 'fur', R=rotm(0, 0, 0.35))
        if style == 'bun':
            sc.vox((0, top + 0.17, 0.06), (0.24, 0.2, 0.24), col, 'fur', R=rotm(0.4, 0, 0))
            sc.vox((0, top + 0.07, 0.06), (0.26, 0.04, 0.26), '#ff5a8a', 'band')       # scrunchie accent


def _face2(sc, hy, zf, mood='smile', talk=0.0, look=(0, 0), lid=0.0, brow='#3b2414'):
    """Simple classic block-avatar face in pixel blocks: two tall black eyes with a glint, a simple mouth.
    talk is a continuous 0..1 mouth opening (lip-sync)."""
    lx, ly = look[0] * 0.025, look[1] * 0.02
    eh = 0.11 * (1 - 0.85 * lid) + 0.008
    for sx in (-1, 1):
        ex = sx * 0.115 + lx
        sc.vox((ex, hy + 0.04 + ly - 0.05 * lid, zf - 0.008), (0.07, eh, 0.02), INK)
        if lid < 0.5:
            sc.vox((ex + 0.015, hy + 0.07 + ly, zf - 0.014), (0.03, 0.03, 0.01), '#ffffff')
        tilt = {'sad': 0.35, 'smug': -0.2, 'angry': -0.5, 'worry': 0.4}.get(mood)
        if tilt is not None or mood == 'shock':
            sc.vox((sx * 0.115, hy + 0.16 + (0.03 if mood == 'shock' else 0), zf - 0.01), (0.1, 0.028, 0.02), brow,
                   R=rotm(0, 0, (tilt or 0) * sx))
    my = hy - 0.12
    o = max(0.0, min(1.0, talk))
    if mood == 'shock':
        o = max(o, 0.8)
    if o > 0.04:
        w = 0.17 - 0.05 * o
        h = 0.03 + 0.11 * o
        sc.vox((0, my - h / 2 + 0.015, zf - 0.01), (w, h, 0.02), '#3a1418')
        if o > 0.3:
            sc.vox((0, my - h + 0.03, zf - 0.016), (w * 0.6, 0.03, 0.01), '#e0606e')
        if mood == 'smile':
            for sx in (-1, 1):
                sc.vox((sx * (w / 2 + 0.012), my + 0.02, zf - 0.01), (0.03, 0.03, 0.02), '#3a1418')
    elif mood == 'smile':
        sc.vox((0, my, zf - 0.01), (0.16, 0.028, 0.02), '#3a1418')
        for sx in (-1, 1):
            sc.vox((sx * 0.092, my + 0.025, zf - 0.01), (0.03, 0.04, 0.02), '#3a1418')
    elif mood == 'sad':
        sc.vox((0, my + 0.01, zf - 0.01), (0.13, 0.028, 0.02), '#3a1418')
        for sx in (-1, 1):
            sc.vox((sx * 0.077, my - 0.015, zf - 0.01), (0.03, 0.035, 0.02), '#3a1418')
    elif mood == 'smug':
        sc.vox((0.02, my, zf - 0.01), (0.15, 0.028, 0.02), '#3a1418', R=rotm(0, 0, 0.2))
    else:
        sc.vox((0, my, zf - 0.01), (0.1, 0.028, 0.02), '#3a1418')


def _headwear(sc, hat, hair, hair_col, hat_col, glasses):
    """hair / hats in head-local units (head centre at 0, half size 0.25); scaled up by the caller."""
    hy = 0.0
    if hat == 'cap':
        _hair(sc, 'buzz', hy, hair_col)
        sc.vox((0, hy + 0.3, 0.0), (0.56, 0.14, 0.54), hat_col, 'clean')
        sc.vox((0, hy + 0.24, -0.36), (0.42, 0.04, 0.24), hat_col, 'clean')
    elif hat == 'beanie':
        sc.vox((0, hy + 0.28, 0.0), (0.56, 0.2, 0.54), hat_col, 'band', accent='#ffffff')
        sc.vox((0, hy + 0.45, 0.0), (0.14, 0.14, 0.14), '#ffffff', 'fur')
    elif hat == 'tophat':
        _hair(sc, 'buzz', hy, hair_col)
        sc.vox((0, hy + 0.27, 0), (0.7, 0.04, 0.66), '#22222a', 'clean')
        sc.vox((0, hy + 0.5, 0), (0.42, 0.46, 0.4), '#22222a', 'clean')
        sc.vox((0, hy + 0.33, 0), (0.43, 0.08, 0.41), hat_col, 'clean')
    elif hat == 'chef':
        sc.vox((0, hy + 0.3, 0), (0.52, 0.12, 0.5), '#f4f2ec', 'clean')
        sc.vox((0, hy + 0.5, 0), (0.6, 0.3, 0.56), '#f4f2ec', 'ribs')
    elif hat == 'mail':
        _hair(sc, 'buzz', hy, hair_col)
        sc.vox((0, hy + 0.3, 0.0), (0.56, 0.14, 0.54), hat_col, 'clean')
        sc.vox((0, hy + 0.24, -0.36), (0.42, 0.04, 0.24), '#16336b', 'clean')
        sc.vox((0, hy + 0.31, -0.275), (0.08, 0.07, 0.02), '#f4c430', 'metal')
    else:
        _hair(sc, hair, hy, hair_col)
    if glasses:
        for sx in (-1, 1):
            cx = sx * 0.1
            for dy in (0.075, -0.035):
                sc.vox((cx, 0.02 + dy, -0.262), (0.13, 0.018, 0.012), '#1d1d22')
            for dx in (-0.056, 0.056):
                sc.vox((cx + dx, 0.04, -0.262), (0.018, 0.11, 0.012), '#1d1d22')
        sc.vox((0, 0.06, -0.262), (0.05, 0.018, 0.012), '#1d1d22')


def person(sc, pos, s=1.0, yaw=0.0, skin='#e9b98f', shirt='#2f7fd6', pants='#2b3f5c', jacket=None,
           stripes=None, hair='messy', hair_col='#6a3a1c', hat=None, hat_col='#e8322b', shoes='#2a2a30',
           mood='smile', talk=0.0, look=(0, 0), lid=0.0, arm=0.0, arm2=None, hold=0.0, walk=0.0, swing=0.0,
           jump=0.0, sit=False, glasses=False, prop=None, big_eye=1.0):
    """Townsperson in the show's MIXED style: classic simple block-avatar proportions (wide torso, one-block arms
    and legs, cube head, chunky hair, simple face) drawn with clean voxel shading (dark edges, lit top edges).
    ~2.5*s tall. talk = continuous mouth opening 0..1 (use the episode's lip-sync helper)."""
    u = 0.23
    ph0 = _ph(pos)
    idle = 0.35 if (swing > 0.3 or sit) else 1.0
    tg = max(0.0, min(1.0, talk))
    breath = math.sin(T * 2.3 + ph0)
    if (T * 0.85 + ph0 * 0.53) % 3.6 < 0.14 and mood != 'shock':                        # blink
        lid = 1.0
    bounce = 0.05 * abs(math.sin(walk)) * swing
    sc.push((pos[0], pos[1] + jump * s + bounce * s, pos[2]), rotm(yaw, 0, 0), s)
    A = {}
    for side, ph in ((-1, 0.0), (1, math.pi)):                                          # legs (hip pivot)
        a = math.sin(walk + ph) * 0.6 * swing + (1.45 if sit else 0) + (0.3 * jump if jump else 0) * (1 if side < 0 else -0.6)
        sc.push((side * u, 4 * u, 0), rotm(0, a, 0), 1.0)
        sc.vox((0, -1.75 * u, 0), (1.96 * u, 3.5 * u, 1.96 * u), pants, 'clean')
        sc.vox((0, -3.75 * u, -0.01), (1.98 * u, 0.5 * u, 2.04 * u), shoes, 'clean')
        sc.pop()
    top = jacket or shirt
    tp = 'stripe' if (stripes and not jacket) else 'clean'
    # upper body sways / shifts weight / breathes / leans while walking, pivoting at the hips
    sway_roll = 0.045 * math.sin(T * 1.05 + ph0 * 1.3) * idle
    sway_yaw = 0.09 * math.sin(T * 0.6 + ph0) * idle + 0.12 * tg * math.sin(T * 2.1 + ph0)
    lean = 0.012 * breath * idle + 0.08 * swing + 0.05 * tg
    sc.push((0, 4 * u + 0.012 * breath * idle, 0), rotm(sway_yaw, lean, sway_roll), 1.0)
    sc.push((0, -4 * u, 0), None, 1.0)
    sc.vox((0, 6 * u, 0), (4 * u, 4 * u, 2 * u), top, tp, accent=stripes)               # torso
    if jacket:
        sc.vox((0, 6 * u, -u - 0.006), (1.5 * u, 3.9 * u, 0.012), shirt, 'stripe' if stripes else 'clean', accent=stripes)
    a2 = arm if arm2 is None else arm2
    for side, a, ph in ((-1, arm, math.pi), (1, a2, 0.0)):                              # arms (shoulder pivot)
        pitch = hold * 1.5 + math.sin(walk + ph) * 0.8 * swing + (0.4 if sit else 0)
        pitch += 0.07 * math.sin(T * 1.3 + ph0 + side) * idle                            # idle drift
        a = a + 0.04 * (1 + breath) * idle
        if side == 1 and tg > 0.05 and hold < 0.3:                                      # talking gestures
            pitch += 0.75 * tg * (0.55 + 0.45 * math.sin(T * 4.3 + ph0))
            a = a + 0.25 * tg
        elif side == -1 and tg > 0.05 and hold < 0.3:
            pitch += 0.25 * tg * (0.5 + 0.5 * math.sin(T * 3.1 + ph0 + 1.0))
        sc.push((side * 3 * u, 7.6 * u, 0), rotm(0, pitch, -side * (a + 0.03)), 1.0)
        sleeve = 2.0 * u if (jacket or stripes) else 1.6 * u
        sc.vox((0, -sleeve / 2 + 0.4 * u, 0), (1.96 * u, sleeve, 1.96 * u), top, tp, accent=stripes)
        rest = 4 * u - sleeve
        sc.vox((0, 0.4 * u - sleeve - rest / 2, 0), (1.9 * u, rest, 1.9 * u), skin, 'clean')
        A['hand%d' % side] = sc._w((0, -3.4 * u, 0))
        if prop and side == 1:
            sc.push((0, -0.42, 0), None, 1.0); _prop(sc, prop); sc.pop()
        sc.pop()
    hy, H = 8 * u + 0.31, 0.29
    nod = 0.1 * tg * (0.6 + 0.4 * math.sin(T * 6.0 + ph0)) - 0.03 + 0.03 * math.sin(T * 0.8 + ph0) * idle
    turn = 0.22 * math.sin(T * 0.45 + ph0 * 2.1) * idle + 0.18 * look[0]
    tilt = 0.07 * math.sin(T * 0.75 + ph0 * 1.7) * idle + 0.05 * tg * math.sin(T * 2.7 + ph0)
    sc.push((0, 8 * u, 0), rotm(turn, nod, tilt), 1.0)
    hy0 = hy - 8 * u
    sc.vox((0, hy0, 0), (2 * H, 2 * H, 2 * H), skin, 'clean')                           # head (cube)
    _face2(sc, hy0, -H, mood, talk, look, lid, brow=hair_col if hair_col not in ('#e8e6e3', '#e9e7e3') else '#8a8a8a')
    sc.push((0, hy0, 0), None, H / 0.25)
    _headwear(sc, hat, hair, hair_col, hat_col, glasses)
    sc.pop()
    sc.pop()
    A['head'] = sc._w((0, hy, 0))
    A['top'] = sc._w((0, hy + 0.62, 0))
    sc.pop(); sc.pop()                                                                   # upper-body sway
    sc.pop()
    return A


def _prop(sc, prop):
    """Props held in the right hand (attached to the hand pivot)."""
    if prop == 'phone':
        sc.vox((0, -0.42, -0.1), (0.14, 0.24, 0.03), '#222228', 'metal')
        sc.vox((0, -0.42, -0.118), (0.11, 0.19, 0.01), '#7fe3ff', glow=True)
    elif prop == 'coin':
        sc.vox((0, -0.42, -0.1), (0.12, 0.12, 0.03), '#f2c230', 'metal')
    elif prop == 'sandwich':
        sc.vox((0, -0.42, -0.12), (0.26, 0.05, 0.2), '#e0b070', 'plain')
        sc.vox((0, -0.38, -0.12), (0.27, 0.03, 0.21), '#5ab046', 'plain')
        sc.vox((0, -0.35, -0.12), (0.26, 0.05, 0.2), '#e0b070', 'plain')
    elif prop == 'mic':
        sc.vox((0, -0.36, -0.08), (0.05, 0.22, 0.05), '#2a2a30', 'metal')
        sc.vox((0, -0.22, -0.08), (0.1, 0.1, 0.1), '#8a8a94', 'metal')
    elif prop == 'balloon':
        sc.vox((0, 0.2, -0.05), (0.02, 1.0, 0.02), '#dddddd')
        sc.vox((0, 0.8, -0.05), (0.34, 0.4, 0.3), '#ff4d6d', 'plain')


# ------------------------------------------------------------------ animals ----
def _paw_legs(sc, xs, zs, h, w, col, walk=0.0, swing=0.0, paw=None):
    for i, x in enumerate(xs):
        for j, z in enumerate(zs):
            a = math.sin(walk + (i + j) * math.pi) * 0.6 * swing
            sc.push((x, h, z), rotm(0, a, 0), 1.0)
            sc.vox((0, -h / 2, 0), (w, h, w), col, 'fur')
            if paw:
                sc.vox((0, -h + 0.03, -0.02), (w * 1.1, 0.06, w * 1.2), paw, 'plain')
            sc.pop()


def dog(sc, pos, s=1.0, yaw=0.0, fur='#c98a4b', belly='#f0d7b2', ear='#7c4f28', talk=0.0, look=(0, 0),
        mood='smile', t=0.0, walk=0.0, swing=0.0, collar='#e8322b', lid=0.0):
    """Dog: exaggerated floppy ears + wagging tail. ~0.8 tall at s=1."""
    sc.push(pos, rotm(yaw, 0, 0), s)
    _paw_legs(sc, (-0.13, 0.13), (-0.22, 0.24), 0.3, 0.11, fur, walk, swing, paw=belly)
    sc.vox((0, 0.44, 0.02), (0.38, 0.3, 0.66), fur, 'fur')                            # Body
    sc.vox((0, 0.36, -0.2), (0.3, 0.2, 0.2), belly, 'fur')                            # Chest
    sc.vox((0, 0.6, -0.24), (0.3, 0.06, 0.16), collar, 'band', accent='#f4c430')     # Collar
    wag = math.sin(t * 16) * 0.5
    sc.vchain([(0, 0.52, 0.33), (0.05 * math.sin(wag), 0.68, 0.45), (0.14 * math.sin(wag), 0.84, 0.5)],
              0.08, 0.05, fur, 'fur')                                                  # Tail
    _hp = _ph(pos)
    sc.push((0, 0.62, -0.2), rotm(0.18 * math.sin(T * 0.7 + _hp), 0.06 * math.sin(T * 1.9 + _hp), 0.05 * math.sin(T * 1.1 + _hp)), 1.0)
    sc.push((0, -0.62, 0.2), None, 1.0)
    sc.vox((0, 0.76, -0.3), (0.36, 0.32, 0.32), fur, 'fur')                           # Head
    sc.vox((0, 0.68, -0.52), (0.2, 0.15, 0.16), belly, 'fur')                         # Snout
    sc.vox((0, 0.73, -0.605), (0.09, 0.06, 0.03), INK, 'plain')                       # Nose
    for sgn in (-1, 1):                                                                # Ear (exaggerated)
        sc.vox((sgn * 0.21, 0.72, -0.28), (0.08, 0.34, 0.18), ear, 'fur', R=rotm(0, 0, sgn * 0.25))
        _eye(sc, sgn * 0.08, 0.83, -0.47, w=0.07, look=look, lid=lid)
    if talk > 0.05:
        sc.vox((0, 0.6, -0.56), (0.12, 0.03 + 0.05 * talk, 0.02), '#4a1820')
        sc.vox((0, 0.58, -0.565), (0.07, 0.03, 0.02), '#e86a7a')
    elif mood == 'smile':
        sc.vox((0, 0.59, -0.555), (0.1, 0.06, 0.02), '#e86a7a')                      # tongue out
    sc.pop(); sc.pop()
    sc.pop()
    return dict(head=sc._w((0, 0.76 * s, -0.3 * s)))


def cat(sc, pos, s=1.0, yaw=0.0, fur='#f0a050', stripes='#c0682a', belly='#fbeedd', talk=0.0, look=(0, 0),
        mood='smug', t=0.0, walk=0.0, swing=0.0, lid=0.25):
    """Tabby cat: exaggerated tall S-curved tail + pointed ears. ~0.75 tall at s=1."""
    sc.push(pos, rotm(yaw, 0, 0), s)
    _paw_legs(sc, (-0.1, 0.1), (-0.18, 0.2), 0.26, 0.09, fur, walk, swing, paw=belly)
    sc.vox((0, 0.38, 0.02), (0.3, 0.24, 0.56), fur, 'stripe', accent=stripes)         # Body
    sc.vox((0, 0.32, -0.17), (0.24, 0.16, 0.16), belly, 'fur')                        # Chest
    sw = math.sin(t * 3) * 0.12
    sc.vchain([(0, 0.44, 0.28), (0.02, 0.62, 0.42), (0.12 + sw, 0.86, 0.44), (0.05 + sw, 1.04, 0.36),
               (-0.06 + sw, 1.1, 0.3)], 0.08, 0.05, fur, 'band', accent=stripes)         # Tail (exaggerated)
    _hp = _ph(pos)
    sc.push((0, 0.55, -0.15), rotm(0.22 * math.sin(T * 0.55 + _hp), 0.05 * math.sin(T * 1.9 + _hp), 0.05 * math.sin(T * 1.1 + _hp)), 1.0)
    sc.push((0, -0.55, 0.15), None, 1.0)
    sc.vox((0, 0.66, -0.24), (0.32, 0.28, 0.28), fur, 'stripe', accent=stripes)       # Head
    sc.vox((0, 0.6, -0.39), (0.14, 0.09, 0.05), belly, 'fur')                         # Muzzle
    sc.vox((0, 0.63, -0.42), (0.05, 0.035, 0.02), '#f08aa0')                          # Nose
    for sgn in (-1, 1):
        sc.vox((sgn * 0.1, 0.84, -0.24), (0.1, 0.1, 0.06), fur, 'fur', R=rotm(0, 0, -sgn * 0.3))   # Ear
        sc.vox((sgn * 0.12, 0.92, -0.24), (0.05, 0.08, 0.05), fur, 'fur', R=rotm(0, 0, -sgn * 0.3))  # EarTip
        sc.vox((sgn * 0.1, 0.84, -0.275), (0.05, 0.06, 0.01), '#f6a3b5')
        _eye(sc, sgn * 0.075, 0.7, -0.39, w=0.07, look=look, lid=lid, iris='#2f8f3a')
        for k in (-1, 1):                                                              # Whiskers
            sc.vox((sgn * 0.17, 0.6 + k * 0.02, -0.4), (0.14, 0.012, 0.012), '#ffffff', R=rotm(0, 0, sgn * k * 0.15))
    if talk > 0.05:
        sc.vox((0, 0.565, -0.395), (0.08, 0.02 + 0.04 * talk, 0.02), '#4a1820')
    elif mood == 'smug':
        sc.vox((0.01, 0.57, -0.395), (0.08, 0.02, 0.02), '#4a1820', R=rotm(0, 0, 0.2))
    sc.pop(); sc.pop()
    sc.pop()
    return dict(head=sc._w((0, 0.66 * s, -0.24 * s)))


def bunny(sc, pos, s=1.0, yaw=0.0, fur='#f2efe8', inner='#f6a8b8', talk=0.0, look=(0, 0), t=0.0, hop=0.0):
    """Bunny: giant upright ears dominate the silhouette."""
    sc.push((pos[0], pos[1] + abs(math.sin(hop)) * 0.15 * s, pos[2]), rotm(yaw, 0, 0), s)
    sc.vox((0, 0.2, 0.06), (0.34, 0.3, 0.4), fur, 'fur')                              # Body
    for sgn in (-1, 1):
        sc.vox((sgn * 0.13, 0.06, -0.08), (0.1, 0.1, 0.16), fur, 'fur')               # Paws
        sc.vox((sgn * 0.15, 0.08, 0.22), (0.12, 0.14, 0.24), fur, 'fur')              # Haunch
    sc.vox((0, 0.24, 0.28), (0.13, 0.13, 0.1), '#ffffff', 'fur')                      # Tail
    sc.vox((0, 0.46, -0.12), (0.28, 0.26, 0.26), fur, 'fur')                          # Head
    tw = math.sin(t * 2.5) * 0.08
    for sgn in (-1, 1):                                                                # Ears (huge)
        sc.push((sgn * 0.07, 0.58, -0.1), rotm(0, 0, -sgn * (0.12 + tw)), 1.0)
        sc.vox((0, 0.24, 0), (0.09, 0.5, 0.06), fur, 'fur')
        sc.vox((0, 0.24, -0.031), (0.05, 0.4, 0.01), inner)
        sc.pop()
        _eye(sc, sgn * 0.07, 0.5, -0.26, w=0.065, look=look)
    sc.vox((0, 0.43, -0.26), (0.05, 0.035, 0.02), '#f08aa0')
    sc.vox((0, 0.39, -0.26), (0.06, 0.05 if talk < 0.05 else 0.08, 0.02), '#ffffff')   # Teeth
    sc.pop()
    return dict(head=sc._w((0, 0.46 * s, -0.12 * s)))


def bird(sc, pos, s=1.0, yaw=0.0, body='#7d8fa8', wing='#5b6b85', chest='#c9a0b8', beak='#f2a83a',
         flap=0.0, talk=0.0, look=(0, 0)):
    """Pigeon: oversized wings (feather pattern) with a stepped tail fan. flap 0 folded .. 1 up."""
    sc.push(pos, rotm(yaw, 0, 0), s)
    for sgn in (-1, 1):
        sc.vox((sgn * 0.05, 0.05, 0), (0.025, 0.1, 0.025), '#e86a50')                  # Legs
    sc.vox((0, 0.22, 0.02), (0.22, 0.2, 0.32), body, 'feather')                       # Body
    sc.vox((0, 0.24, -0.12), (0.18, 0.16, 0.1), chest, 'feather')                     # Chest
    for i in range(3):                                                                 # TailFan
        sc.vox(((i - 1) * 0.04, 0.22, 0.24 + 0.02 * (1 - abs(i - 1))), (0.05, 0.03, 0.18), wing, 'feather',
               R=rotm((i - 1) * 0.3, -0.2, 0))
    for sgn in (-1, 1):                                                                # Wings (big)
        sc.push((sgn * 0.11, 0.28, 0.0), rotm(0, 0, sgn * flap * 1.3), 1.0)
        sc.vox((sgn * 0.02, -0.04, 0.03), (0.04, 0.16, 0.3), wing, 'feather')
        sc.vox((sgn * 0.02, -0.08, 0.2), (0.035, 0.08, 0.14), wing, 'feather')
        sc.pop()
    _hp = _ph(pos)
    sc.push((0, 0.33, -0.05), rotm(0.35 * math.sin(T * 2.6 + _hp), 0.2 * math.sin(T * 1.9 + _hp), 0.05 * math.sin(T * 1.1 + _hp)), 1.0)
    sc.push((0, -0.33, 0.05), None, 1.0)
    sc.vox((0, 0.4, -0.08), (0.16, 0.16, 0.16), body, 'feather')                      # Head
    sc.vchain([(0, 0.39, -0.16), (0, 0.38, -0.24)], 0.06, 0.03, beak, 'plain')       # Beak
    if talk > 0.05:
        sc.vox((0, 0.36, -0.2), (0.04, 0.03 * talk, 0.06), '#4a1820')
    for sgn in (-1, 1):
        _eye(sc, sgn * 0.083, 0.42, -0.1, w=0.045, look=look)
    sc.pop(); sc.pop()
    sc.pop()


def duck(sc, pos, s=1.0, yaw=0.0, body='#f7f3e8', bill='#f2932a', talk=0.0, look=(0, 0)):
    """Duck: wide flat bill is the exaggerated feature."""
    sc.push(pos, rotm(yaw, 0, 0), s)
    for sgn in (-1, 1):
        sc.vox((sgn * 0.06, 0.03, -0.04), (0.08, 0.03, 0.12), bill)                    # Feet
    sc.vox((0, 0.18, 0.03), (0.26, 0.2, 0.36), body, 'feather')
    sc.vox((0, 0.28, 0.2), (0.12, 0.08, 0.1), body, 'feather', R=rotm(0, -0.5, 0))    # TailTuft
    for sgn in (-1, 1):
        sc.vox((sgn * 0.135, 0.2, 0.05), (0.03, 0.12, 0.24), '#e6e0d0', 'feather')    # Wing
    sc.vox((0, 0.42, -0.1), (0.18, 0.2, 0.18), body, 'feather')                       # Head
    sc.vox((0, 0.38, -0.23), (0.17, 0.04, 0.12), bill, 'plain')                       # Bill (top)
    sc.vox((0, 0.35, -0.22), (0.15, 0.025 + 0.03 * talk, 0.1), '#d9781e', 'plain')    # Bill (bottom)
    for sgn in (-1, 1):
        _eye(sc, sgn * 0.093, 0.45, -0.12, w=0.045, look=look)
    sc.pop()


def pig(sc, pos, s=1.0, yaw=0.0, skin='#f4a6b4', talk=0.0, look=(0, 0), t=0.0, mud=True, lid=0.0, mood='smile'):
    """Pig: big flat snout + curly tail."""
    sc.push(pos, rotm(yaw, 0, 0), s)
    _paw_legs(sc, (-0.14, 0.14), (-0.22, 0.22), 0.2, 0.12, skin, paw='#7a4a3a')
    sc.vox((0, 0.38, 0.02), (0.44, 0.36, 0.66), skin, 'spots' if mud else 'plain', accent='#9a6a4a')
    sc.vchain([(0, 0.46, 0.35), (0.06, 0.52, 0.42), (0.02, 0.58, 0.44), (-0.04, 0.54, 0.42)], 0.05, 0.035, skin)
    _hp = _ph(pos)
    sc.push((0, 0.45, -0.25), rotm(0.14 * math.sin(T * 0.8 + _hp), 0.07 * math.sin(T * 1.9 + _hp), 0.05 * math.sin(T * 1.1 + _hp)), 1.0)
    sc.push((0, -0.45, 0.25), None, 1.0)
    sc.vox((0, 0.5, -0.36), (0.38, 0.34, 0.24), skin, 'plain')                        # Head
    sc.vox((0, 0.46, -0.51), (0.2, 0.15, 0.08), '#ef8a9e', 'plain')                   # Snout (big)
    for sgn in (-1, 1):
        sc.vox((sgn * 0.045, 0.46, -0.556), (0.04, 0.06, 0.02), '#9a4a5a')            # Nostrils
        sc.vox((sgn * 0.15, 0.7, -0.33), (0.1, 0.1, 0.05), skin, 'plain', R=rotm(0, -0.3, -sgn * 0.4))  # Ears
        _eye(sc, sgn * 0.1, 0.58, -0.485, w=0.06, look=look, lid=lid)
        if mood == 'sad':
            sc.vox((sgn * 0.1, 0.65, -0.485), (0.08, 0.025, 0.02), '#8a4a5a', R=rotm(0, 0, sgn * 0.4))
    if talk > 0.05:
        sc.vox((0, 0.37, -0.49), (0.12, 0.02 + 0.04 * talk, 0.02), '#4a1820')
    elif mood == 'smile':
        sc.vox((0, 0.37, -0.49), (0.1, 0.025, 0.02), '#8a3a4a')
        for sgn in (-1, 1):
            sc.vox((sgn * 0.06, 0.385, -0.49), (0.025, 0.025, 0.02), '#8a3a4a')
    elif mood == 'sad':
        sc.vox((0, 0.38, -0.49), (0.08, 0.025, 0.02), '#8a3a4a')
        for sgn in (-1, 1):
            sc.vox((sgn * 0.05, 0.365, -0.49), (0.025, 0.025, 0.02), '#8a3a4a')
    sc.pop(); sc.pop()
    sc.pop()


def cow(sc, pos, s=1.0, yaw=0.0, hide='#f4f1ea', spots='#1e1c20', talk=0.0, look=(0, 0), t=0.0):
    """Cow: spotted hide + horns + big head."""
    sc.push(pos, rotm(yaw, 0, 0), s)
    _paw_legs(sc, (-0.17, 0.17), (-0.32, 0.32), 0.42, 0.13, hide, paw='#3a2a20')
    sc.vox((0, 0.68, 0.02), (0.52, 0.46, 0.92), hide, 'spots', accent=spots)           # Body
    sc.vox((0, 0.4, 0.2), (0.18, 0.1, 0.18), '#f4a6b4', 'plain')                      # Udder
    sc.vchain([(0, 0.8, 0.48), (0, 0.6, 0.54), (0, 0.42, 0.56)], 0.04, 0.03, hide)   # Tail
    sc.vox((0, 0.42, 0.56), (0.08, 0.1, 0.08), spots, 'fur')
    _hp = _ph(pos)
    sc.push((0, 0.85, -0.35), rotm(0.12 * math.sin(T * 0.5 + _hp), 0.06 * math.sin(T * 1.9 + _hp), 0.05 * math.sin(T * 1.1 + _hp)), 1.0)
    sc.push((0, -0.85, 0.35), None, 1.0)
    sc.vox((0, 0.9, -0.52), (0.38, 0.38, 0.36), hide, 'spots', accent=spots)           # Head (big)
    sc.vox((0, 0.78, -0.72), (0.32, 0.18, 0.08), '#f0a6b2', 'plain')                  # Muzzle
    for sgn in (-1, 1):
        sc.vox((sgn * 0.07, 0.79, -0.765), (0.05, 0.06, 0.02), '#8a4a5a')              # Nostrils
        sc.vchain([(sgn * 0.17, 1.06, -0.52), (sgn * 0.27, 1.12, -0.52), (sgn * 0.3, 1.24, -0.5)],
                  0.06, 0.035, '#e8dcc0', 'band', accent='#b8a888')                    # Horns
        sc.vox((sgn * 0.25, 0.98, -0.48), (0.14, 0.06, 0.1), hide, 'plain', R=rotm(0, 0, sgn * 0.3))  # Ears
        _eye(sc, sgn * 0.11, 0.96, -0.705, w=0.07, look=look)
    if talk > 0.05:
        sc.vox((0, 0.71, -0.765), (0.14, 0.02 + 0.04 * talk, 0.02), '#4a1820')
    sc.vox((0, 0.68, -0.6), (0.06, 0.1, 0.06), '#f2c230', 'metal')                    # Bell
    sc.pop(); sc.pop()
    sc.pop()


def goldfish(sc, pos, s=1.0, yaw=0.0, body='#ff8a1f', fin='#ffb347', talk=0.0, look=(0, 0), t=0.0):
    """Goldfish: huge fan tail and fins (scale pattern on the body)."""
    sc.push(pos, rotm(yaw, 0, 0), s)
    sw = math.sin(t * 6) * 0.25
    sc.vox((0, 0, 0), (0.18, 0.2, 0.3), body, 'scale')                                # Body
    for i, a in enumerate((-0.5, 0.0, 0.5)):                                          # TailFan (big)
        sc.vox((0, a * 0.12, 0.25), (0.03, 0.12, 0.24), fin, 'feather', R=rotm(sw, a, 0))
    sc.vox((0, 0.13, 0.02), (0.02, 0.1, 0.16), fin, 'feather', R=rotm(0, 0.3, 0))     # DorsalFin
    for sgn in (-1, 1):
        sc.vox((sgn * 0.1, -0.05, -0.04), (0.02, 0.07, 0.1), fin, 'feather', R=rotm(sgn * 0.5, 0, 0))
        _eye(sc, sgn * 0.06, 0.04, -0.155, w=0.055, look=look)
    sc.vox((0, -0.04, -0.155), (0.06, 0.02 + 0.03 * talk, 0.02), '#a8401a')
    sc.pop()


def fishbowl(sc, pos, s=1.0, talk=0.0, t=0.0, look=(0, 0)):
    """Square voxel fish tank with a goldfish swimming in front of the water."""
    sc.push(pos, None, s)
    sc.vox((0, 0.3, 0), (0.6, 0.56, 0.4), '#7fc8ee', 'plain')                         # Water
    sc.vox((0, 0.05, 0), (0.64, 0.06, 0.44), '#e0d090', 'plain')                      # Sand
    for x in (-0.31, 0.31):
        sc.vox((x, 0.31, 0), (0.04, 0.62, 0.44), '#3a3a42', 'metal')                  # Frame
    sc.vox((0, 0.61, 0), (0.66, 0.04, 0.46), '#3a3a42', 'metal')
    sc.vox((-0.18, 0.15, -0.1), (0.04, 0.2, 0.04), '#3a9a4a', 'plain', R=rotm(0, 0, 0.2))  # Weed
    goldfish(sc, (0.04 * math.sin(t * 2), 0.34, -0.24), 0.9, talk=talk, t=t, look=look)
    sc.pop()


ANIMALS = dict(dog=dog, cat=cat, bunny=bunny, bird=bird, duck=duck, pig=pig, cow=cow, goldfish=goldfish)

# A ready-made cast of townspeople (vary them; never copy real people or famous characters).
CAST = dict(
    narrator=dict(skin='#e9b98f', shirt='#2f7fd6', jacket='#1c1c22', pants='#2b3f5c', hair='messy',
                  hair_col='#b5541e'),
    mia=dict(skin='#f2c9a8', shirt='#f4f1ea', stripes='#e05a6a', pants='#7a2a3a', hair='bun', hair_col='#d94a1a'),
    granny=dict(skin='#f0c8a8', shirt='#a05ad6', jacket='#d9c7f0', pants='#6a5a8a', hair='bun', hair_col='#e8e6e3',
                glasses=True),
    mailman=dict(skin='#a8693f', shirt='#3f7fd8', pants='#22325a', hat='mail', hat_col='#2d5fb8', hair_col='#111111'),
    chef=dict(skin='#d99a6c', shirt='#f4f2ec', pants='#2a2a30', hat='chef', hair_col='#3b2414'),
    mayor=dict(skin='#e9b98f', shirt='#f4f1ea', jacket='#3a3a48', pants='#3a3a48', hat='tophat', hat_col='#c0392b',
               hair_col='#8a8a8a'),
    teacher=dict(skin='#6e4429', shirt='#2ecc71', jacket='#5a3d2b', pants='#3a3a3a', hair='curly',
                 hair_col='#1a1410', glasses=True),
    skater=dict(skin='#f5d0b5', shirt='#ff8c1a', pants='#3a3a3a', hat='beanie', hat_col='#14b8a6',
                hair_col='#e8c26a'),
    kid=dict(skin='#c98a5c', shirt='#ffd23f', pants='#1f4fa8', hair='spiky', hair_col='#2a1a10'),
)


# ------------------------------------------------------- episode adapters ----
def shade(col, k):
    """Darker (k<1) or lighter (k>1) version of a hex colour."""
    c = col.lstrip('#')
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    f = (lambda v: int(max(0, min(255, v * k)))) if k < 1 else (lambda v: int(min(255, v + (255 - v) * (k - 1))))
    return '#%02x%02x%02x' % (f(r), f(g), f(b))


VOX_SCALE = 1.0     # mixed-style people already match the old avatars' size


def from_avatar(sc, pos, s=1.0, yaw=0.0, skin='#e9b98f', shirt='#2f7fd6', pants='#2b3f5c', hat=None, mood='smile',
                talk=0.0, arm=0.0, arm2=None, look=(0, 0), lid=0.0, walk=0.0, hair='#b5541e', hatcol=None, hold=0.0,
                swing=0.0, jacket=None, stripes=False, shoes='#1a1a1a', sit=False, jump=0.0, glasses=False):
    """Takes r15.avatar() arguments and draws the voxel person, so old episode code and crowd() just work.
    Hair style is picked from the colours (stable per person) when hat is None/'hair'."""
    hcol = hair[0] if isinstance(hair, (list, tuple)) else hair
    key = sum(ord(ch) for ch in (str(hcol) + str(shirt) + str(pants)))
    if hat in (None, 'hair'):
        style, vhat = ('messy', 'swoop', 'spiky', 'curly', 'buzz', 'messy', 'swoop')[key % 7], None
    elif hat in ('long', 'bun'):
        style, vhat = hat, None
    elif hat in ('cap', 'mail', 'beanie', 'tophat', 'chef'):
        style, vhat = 'buzz', hat
    else:
        style, vhat = 'messy', None
    hc = hatcol or {'mail': '#2d5fb8', 'beanie': '#ff7a1a'}.get(hat, '#e8322b')
    if skin in ('#ffffff', '#f4f1ec', '#f2f2f2', '#f4f4f2'):   # old "WHITE" default -> warm skin tone
        skin = '#f0c8a0'
    st = None
    if stripes:
        st = stripes if isinstance(stripes, str) else ('#ffffff' if shade(shirt, 1.0) != '#ffffff' else '#e05a6a')
    a = person(sc, pos, s * VOX_SCALE, yaw, skin=skin, shirt=shirt, pants=pants, jacket=jacket, stripes=st,
               hair=style, hair_col=hcol, hat=vhat, hat_col=hc, shoes=shoes, mood=mood, talk=talk, look=look, lid=lid,
               arm=arm, arm2=arm2, hold=hold, walk=walk, swing=swing, jump=jump / VOX_SCALE, sit=sit, glasses=glasses)
    a['hat'] = a['top']
    return a
