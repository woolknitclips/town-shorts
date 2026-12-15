"""R15-style avatars (rounded torso, segmented arms with hands, sneakers, layered clothes, messy hair)
and 'town life' props: cars, benches, kids jumping, balloons, birds, flowers."""
import math
import numpy as np
from yarn3d import Scene, rotm, PLASTIC, SMOOTH, GRASS, FLAT, EMIT, STRIPE, DENIM, HAIR
from blocks import BLK

WHITE = '#f4f4f2'


def rface(sc, c, R, mood='smile', talk=0.0, look=(0, 0), lid=0.0):
    x, y, z = c

    def Z(dx):
        return z - math.sqrt(max(R * R - dx * dx, 0.0)) - 0.004
    ex, ey = R * 0.3, R * 0.16
    for sx in (-1, 1):
        er = R * 0.085
        hgt = er * 1.55 * (1 - 0.8 * lid)
        sc.ell((x + sx * ex + look[0] * R * 0.05, y + ey + look[1] * R * 0.04 - er * 0.7 * lid, Z(sx * ex)), (er * 0.78, hgt, 0.01), BLK, SMOOTH)
    my = y - R * 0.2
    if talk > 0.05 or mood == 'shock':
        o = max(talk, 0.9 if mood == 'shock' else 0)
        sc.ell((x, my, Z(0)), (R * 0.17, R * (0.05 + 0.16 * o), 0.01), '#2a0a0e', SMOOTH)
    elif mood == 'smile':
        pts = [(x + R * 0.27 * math.cos(a), my + R * 0.1 - R * 0.17 * math.sin(a), Z(R * 0.27 * math.cos(a))) for a in np.linspace(0.3, math.pi - 0.3, 7)]
        sc.chain(pts, R * 0.028, BLK, mat=SMOOTH)
    elif mood == 'smug':
        pts = [(x - R * 0.22, my + 0.0, Z(R * 0.22)), (x + R * 0.05, my - R * 0.04, Z(0)), (x + R * 0.27, my + R * 0.1, Z(R * 0.27))]
        sc.chain(pts, R * 0.028, BLK, mat=SMOOTH)
    elif mood != 'none':
        sc.cap((x - R * 0.18, my, Z(R * 0.18)), (x + R * 0.18, my, Z(R * 0.18)), R * 0.028, BLK, mat=SMOOTH)


def hair_messy(sc, hy, top, R, col):
    cols = col if isinstance(col, (list, tuple)) else [col]
    col = cols[0]
    sc.ell((0, top - 0.02, 0.03), (R + 0.06, 0.15, R + 0.05), col, HAIR)
    for k, (x, y, z, rx, ry, rz, rl) in enumerate((
            (-0.2, top - 0.06, -0.24, 0.12, 0.1, 0.08, 0.5), (0.0, top - 0.03, -0.27, 0.13, 0.11, 0.08, -0.2),
            (0.2, top - 0.07, -0.24, 0.12, 0.1, 0.08, -0.6), (-0.33, hy + 0.06, -0.02, 0.09, 0.2, 0.22, 0.15),
            (0.33, hy + 0.06, -0.02, 0.09, 0.2, 0.22, -0.15), (0.0, hy + 0.05, 0.25, 0.3, 0.22, 0.1, 0.0),
            (-0.12, top + 0.08, 0.0, 0.14, 0.09, 0.14, 0.4), (0.15, top + 0.07, 0.05, 0.13, 0.08, 0.13, -0.5))):
        sc.ell((x, y, z), (rx, ry, rz), cols[k % len(cols)], HAIR, R=rotm(0, 0, rl))


def hair_long(sc, hy, top, R, col, spiky=True):
    sc.ell((0, top - 0.02, 0.03), (R + 0.06, 0.15, R + 0.05), col, HAIR)
    for sx in (-1, 1):
        sc.ell((sx * 0.32, hy - 0.12, 0.03), (0.11, 0.32, 0.24), col, HAIR, R=rotm(0, 0, sx * 0.08))
    sc.ell((0, hy - 0.08, 0.22), (0.32, 0.34, 0.12), col, HAIR)
    for x, rl in ((-0.18, 0.5), (0.0, -0.1), (0.17, -0.6)):
        sc.ell((x, top - 0.06, -0.25), (0.12, 0.09, 0.07), col, HAIR, R=rotm(0, 0, rl))
    if spiky:
        for k in range(6):
            a = k / 6 * 2 * math.pi
            sc.cap((0.06 * math.cos(a), top + 0.05, 0.04 + 0.06 * math.sin(a)),
                   (0.18 * math.cos(a), top + 0.3, 0.04 + 0.16 * math.sin(a)), 0.07, col, 0.02, mat=HAIR)


STYLE = 'voxel'    # 'voxel' = Blockbench-style pixel-painted cast from voxcast.py (the user's chosen look, Dec 2026);
                   # 'blocky' = older flat block people; 'r15' = older detailed avatars


def blocky(sc, pos, s=1.0, yaw=0.0, skin=WHITE, shirt='#2f7fd6', pants='#2b3f5c', hat=None, mood='smile', talk=0.0,
           arm=0.0, arm2=None, look=(0, 0), lid=0.0, walk=0.0, hair='#b5541e', hatcol=None, hold=0.0, swing=0.0,
           jacket=None, stripes=False, denim=True, shoes='#1a1a1a', sit=False, jump=0.0, glasses=False):
    """Simple classic blocky person: flat-colored box torso, box arms (shirt color), box legs (pants color),
    round head with a simple face, chunky block hair. Same arguments and anchors as avatar(). ~2.3*s tall."""
    sc.push((pos[0], pos[1] + jump * s, pos[2]), rotm(yaw, 0, 0), s)
    u = 0.23                         # half a block: torso is 4u wide, 4u tall, 2u deep
    top_col = jacket or shirt
    for side, ph in ((-1, 0.0), (1, math.pi)):          # legs
        a = math.sin(walk + ph) * 0.6 * swing + (1.45 if sit else 0) + (0.3 * jump if jump else 0) * (1 if side < 0 else -0.6)
        sc.push((side * u, 4 * u, 0), rotm(0, a, 0), 1.0)
        sc.box((0, -2 * u, 0), (u * 0.98, 2 * u, u * 0.98), pants, SMOOTH, round_=0.015)
        sc.pop()
    sc.box((0, 6 * u, 0), (2 * u, 2 * u, u), top_col, STRIPE if (stripes and not jacket) else SMOOTH, freq=9, round_=0.015)
    if jacket:
        sc.box((0, 6 * u, -u - 0.004), (0.7 * u, 1.95 * u, 0.006), shirt, SMOOTH, round_=0.004)
    anchors = {}
    a2 = arm if arm2 is None else arm2
    for side, a, ph in ((-1, arm, math.pi), (1, a2, 0.0)):   # arms hang from the shoulder corners
        pitch = hold * 1.5 + math.sin(walk + ph) * 0.6 * swing + (0.4 if sit else 0)
        sc.push((side * 3 * u, 7.6 * u, 0), rotm(0, pitch, -side * (a + 0.03)), 1.0)
        sc.box((0, -1.6 * u, 0), (u * 0.98, 2 * u, u * 0.98), top_col, SMOOTH, round_=0.015)
        anchors['hand%d' % side] = sc._w((0, -3.5 * u, 0))
        sc.pop()
    hy = 8 * u + 0.29
    R = 0.29
    sc.cyl((0, hy, 0), R, 0.27, skin, SMOOTH, round_=0.12)
    rface(sc, (0, hy, 0), R, mood, talk, look, lid)
    if glasses:
        sc.box((0, hy + 0.05, -R - 0.005), (0.2, 0.05, 0.01), '#111111', PLASTIC, round_=0.02)
    top = hy + 0.27
    cols = hair if isinstance(hair, (list, tuple)) else [hair]
    if hat in (None, 'hair', 'bun', 'long'):
        sc.box((0, top + 0.0, 0.02), (R + 0.05, 0.13, R + 0.06), cols[0], SMOOTH, round_=0.07)           # hair block
        sc.box((0.03, top - 0.1, -R - 0.03), (R - 0.02, 0.07, 0.05), cols[1 % len(cols)], SMOOTH, round_=0.04,
               R=rotm(0, 0, -0.08))                                                                      # side-swept fringe
        sc.box((0, hy + 0.02, R - 0.01), (R + 0.05, 0.25, 0.07), cols[2 % len(cols)], SMOOTH, round_=0.05)  # back
        for sx in (-1, 1):                                                                               # sideburns
            sc.box((sx * (R + 0.02), hy + 0.1, 0.03), (0.05, 0.13, R * 0.8), cols[(3 + sx) % len(cols)], SMOOTH, round_=0.04)
        if hat == 'long':
            for sx in (-1, 1):
                sc.box((sx * (R + 0.02), hy - 0.12, 0.05), (0.05, 0.3, 0.22), cols[(2 + sx) % len(cols)], SMOOTH, round_=0.03)
        if hat == 'bun':
            sc.box((0, top + 0.17, 0.08), (0.11, 0.09, 0.11), cols[len(cols) // 2], SMOOTH, round_=0.04)
    elif hat in ('cap', 'mail'):
        c = hatcol or ('#2d5fb8' if hat == 'mail' else '#e8322b')
        sc.box((0, top - 0.06, 0.02), (R + 0.03, 0.05, R + 0.04), cols[0], SMOOTH, round_=0.03)
        sc.box((0, top + 0.03, 0.0), (R + 0.04, 0.09, R + 0.04), c, SMOOTH, round_=0.05)
        sc.box((0, top - 0.04, -R - 0.12), (0.2, 0.02, 0.12), c, SMOOTH, round_=0.01)
    elif hat == 'beanie':
        c = hatcol or '#ff7a1a'
        sc.box((0, top + 0.01, 0.0), (R + 0.04, 0.12, R + 0.04), c, SMOOTH, round_=0.06)
        sc.box((0, top + 0.17, 0), (0.06, 0.05, 0.06), '#ffffff', SMOOTH, round_=0.03)
    anchors['head'] = sc._w((0, hy, 0))
    anchors['top'] = sc._w((0, top + 0.3, 0))
    sc.pop()
    return anchors


def avatar(sc, pos, s=1.0, yaw=0.0, skin=WHITE, shirt='#2f7fd6', pants='#2b3f5c', hat=None, mood='smile', talk=0.0,
           arm=0.0, arm2=None, look=(0, 0), lid=0.0, walk=0.0, hair='#b5541e', hatcol=None, hold=0.0, swing=0.0,
           jacket=None, stripes=False, denim=True, shoes='#1a1a1a', sit=False, jump=0.0, glasses=False):
    """Person on pos (feet), facing -z. ~2.3*s tall. STYLE picks the look (default: voxel cast)."""
    if STYLE == 'voxel':
        import voxcast
        return voxcast.from_avatar(sc, pos, s, yaw, skin=skin, shirt=shirt, pants=pants, hat=hat, mood=mood, talk=talk,
                                   arm=arm, arm2=arm2, look=look, lid=lid, walk=walk, hair=hair, hatcol=hatcol, hold=hold,
                                   swing=swing, jacket=jacket, stripes=stripes, shoes=shoes, sit=sit, jump=jump,
                                   glasses=glasses)
    if STYLE == 'blocky':
        return blocky(sc, pos, s, yaw, skin, shirt, pants, hat, mood, talk, arm, arm2, look, lid, walk, hair, hatcol, hold,
                      swing, jacket, stripes, denim, shoes, sit, jump, glasses)
    sc.push((pos[0], pos[1] + jump * s, pos[2]), rotm(yaw, 0, 0), s)
    pm = DENIM if denim else SMOOTH
    for k, x in ((0, -0.19), (math.pi, 0.19)):
        a = math.sin(walk + k) * 0.7 * swing + (1.45 if sit else 0) + (0.35 * jump if jump else 0) * (1 if k == 0 else -0.6)
        sc.push((x, 0.95, 0), rotm(0, a, 0), 1.0)
        sc.box((0, -0.2, 0), (0.17, 0.2, 0.17), pants, pm, round_=0.05)
        kn = -1.45 if sit else (-0.3 * max(0, math.sin(walk + k)) * swing)
        sc.push((0, -0.42, 0), rotm(0, kn, 0), 1.0)
        sc.box((0, -0.22, 0), (0.185, 0.24, 0.185), pants, pm, round_=0.05)
        sc.box((0, -0.47, -0.05), (0.18, 0.08, 0.24), shoes, SMOOTH, round_=0.06)
        sc.box((0, -0.53, -0.05), (0.185, 0.025, 0.245), '#f2f2f2', SMOOTH, round_=0.02)
        sc.pop(); sc.pop()
    torso_col = jacket or shirt
    tm = STRIPE if (stripes and not jacket) else SMOOTH
    sc.box((0, 1.08, 0), (0.37, 0.13, 0.2), pants, pm, round_=0.07)
    sc.box((0, 1.45, 0), (0.43, 0.27, 0.22), torso_col, tm, freq=9, round_=0.13)
    if jacket:
        sc.box((0, 1.41, -0.215), (0.19, 0.29, 0.012), shirt, STRIPE if stripes else SMOOTH, freq=9, round_=0.01)
        for sx in (-1, 1):
            sc.box((sx * 0.2, 1.58, -0.235), (0.06, 0.1, 0.01), jacket, SMOOTH, round_=0.01, R=rotm(0, 0, sx * 0.5))
    anchors = {}
    a2 = arm if arm2 is None else arm2
    sleeve = jacket or shirt
    for side, a, ph in ((-1, arm, math.pi), (1, a2, 0.0)):
        pitch = hold * 1.5 + math.sin(walk + ph) * 0.7 * swing + (0.4 if sit else 0)
        sc.push((side * 0.6, 1.62, 0), rotm(0, pitch, -side * (a + 0.07)), 1.0)
        sc.box((0, -0.2, 0), (0.155, 0.21, 0.16), sleeve, STRIPE if (stripes and not jacket) else SMOOTH, freq=9, round_=0.07)
        sc.push((0, -0.4, 0), rotm(0, 0.15 * hold, 0), 1.0)
        sc.box((0, -0.17, 0), (0.15, 0.18, 0.155), sleeve if jacket else skin, SMOOTH, round_=0.07)
        if jacket:
            sc.box((0, -0.31, 0), (0.157, 0.04, 0.16), shirt, SMOOTH, round_=0.03)
        sc.box((0, -0.43, 0), (0.135, 0.1, 0.14), skin, SMOOTH, round_=0.07)
        anchors['hand%d' % side] = sc._w((0, -0.45, 0))
        sc.pop(); sc.pop()
    hy = 2.03
    R = 0.3
    sc.cyl((0, hy, 0), R, 0.27, skin, SMOOTH, round_=0.15)
    rface(sc, (0, hy, 0), R, mood, talk, look, lid)
    if glasses:
        for dx in (-0.09, 0.09):
            sc.box((dx, hy + 0.05, -0.31), (0.06, 0.04, 0.01), '#111111', PLASTIC, round_=0.02)
    top = hy + 0.27
    if hat in (None, 'hair'):
        hair_messy(sc, hy, top, R, hair)
    elif hat == 'bun':
        hair_long(sc, hy, top, R, hair, spiky=True)
    elif hat == 'long':
        hair_long(sc, hy, top, R, hair, spiky=False)
    elif hat == 'cap':
        c = hatcol or '#e8322b'
        hair_messy(sc, hy - 0.02, top - 0.04, R, hair)
        sc.cyl((0, top + 0.02, 0.0), R + 0.04, 0.1, c, SMOOTH, round_=0.09)
        sc.box((0, top - 0.06, -0.37), (0.21, 0.02, 0.13), c, SMOOTH, round_=0.02)
    elif hat == 'mail':
        c = hatcol or '#2d5fb8'
        sc.cyl((0, top + 0.03, 0.0), R + 0.04, 0.11, c, SMOOTH, round_=0.04)
        sc.box((0, top - 0.06, -0.37), (0.21, 0.02, 0.13), '#16336b', SMOOTH, round_=0.02)
        sc.box((0, top + 0.04, -0.335), (0.05, 0.04, 0.01), '#f4d03f', PLASTIC, round_=0.01)
    elif hat == 'beanie':
        c = hatcol or '#ff7a1a'
        sc.cyl((0, top - 0.02, 0.0), R + 0.045, 0.14, c, SMOOTH, round_=0.12)
        sc.sph((0, top + 0.17, 0), 0.08, '#ffffff', SMOOTH)
    anchors['head'] = sc._w((0, hy, 0))
    anchors['top'] = sc._w((0, top + 0.3, 0))
    sc.pop()
    return anchors


# ---------------- town life ----------------
def car(sc, x, z, col, dirn=1, t=0.0):
    sc.push((x, 0.0, z), rotm(0 if dirn > 0 else math.pi, 0, 0), 1.0)
    sc.box((0, 0.42, 0), (0.95, 0.22, 0.45), col, PLASTIC, round_=0.1)
    sc.box((-0.1, 0.78, 0), (0.55, 0.18, 0.42), col, PLASTIC, round_=0.1)
    for wx in (-0.25, 0.22):
        sc.box((wx, 0.78, -0.425), (0.22, 0.13, 0.01), '#9fc6dd', PLASTIC, round_=0.03)
        sc.box((wx, 0.78, 0.425), (0.22, 0.13, 0.01), '#9fc6dd', PLASTIC, round_=0.03)
    sc.box((0.96, 0.45, -0.28), (0.02, 0.06, 0.08), '#fff6c8', EMIT, round_=0.02)
    sc.box((0.96, 0.45, 0.28), (0.02, 0.06, 0.08), '#fff6c8', EMIT, round_=0.02)
    for wx in (-0.6, 0.6):
        for wz in (-0.42, 0.42):
            sc.cyl((wx, 0.2, wz), 0.2, 0.07, '#1c1c1e', SMOOTH, round_=0.05, R=rotm(0, math.pi / 2, 0))
    sc.pop()


def bench(sc, x, z):
    sc.box((x, 0.45, z), (0.6, 0.04, 0.22), '#8a5a33', SMOOTH, round_=0.02)
    sc.box((x, 0.75, z + 0.2), (0.6, 0.12, 0.03), '#8a5a33', SMOOTH, round_=0.02)
    for dx in (-0.5, 0.5):
        sc.box((x + dx, 0.22, z), (0.04, 0.22, 0.18), '#333333', PLASTIC, round_=0.01)


def balloon(sc, x, y, z, col, t, k=0):
    bx = x + 0.06 * math.sin(t * 2 + k)
    sc.ell((bx, y, z), (0.16, 0.2, 0.16), col, PLASTIC)
    sc.cap((bx, y - 0.2, z), (x, y - 1.0, z), 0.006, '#dddddd', mat=SMOOTH)


def bird(sc, x, y, z, t, k=0):
    f = math.sin(t * 14 + k) * 0.6
    for sx in (-1, 1):
        sc.box((x + sx * 0.12, y, z), (0.12, 0.012, 0.05), '#2b2b2b', SMOOTH, round_=0.01, R=rotm(0, 0, -sx * f))


def flowers(sc, x, z, n=7, seed=0):
    rng = np.random.default_rng(seed)
    sc.box((x, 0.06, z), (0.55, 0.06, 0.2), '#6b4a2b', SMOOTH, round_=0.03)
    for k in range(n):
        fx, fz = x + rng.uniform(-0.45, 0.45), z + rng.uniform(-0.12, 0.12)
        sc.cap((fx, 0.1, fz), (fx, 0.28, fz), 0.012, '#3d8a35', mat=SMOOTH)
        sc.sph((fx, 0.3, fz), 0.05, ['#ff4d6d', '#ffd23f', '#ffffff', '#b06cff', '#ff8c1a'][k % 5], SMOOTH)


def lamp(sc, x, z):
    sc.cap((x, 0, z), (x, 2.6, z), 0.05, '#2f2f35', mat=PLASTIC)
    sc.cap((x, 2.6, z), (x + 0.35, 2.7, z), 0.04, '#2f2f35', mat=PLASTIC)
    sc.box((x + 0.38, 2.62, z), (0.12, 0.05, 0.1), '#fff3c4', EMIT, round_=0.03)


def mailbox(sc, x, z):
    sc.cap((x, 0, z), (x, 0.8, z), 0.04, '#5b3a29', mat=SMOOTH)
    sc.box((x, 0.9, z), (0.12, 0.1, 0.2), '#2d5fb8', PLASTIC, round_=0.06)
    sc.box((x + 0.13, 1.0, z + 0.1), (0.01, 0.07, 0.02), '#e8322b', PLASTIC, round_=0.005)


def town_life(sc, t, seed=0, xr=(-6, 6), cars=True, kids=True, benches=True, sky=True):
    rng = np.random.default_rng(seed + 100)
    span = xr[1] - xr[0] + 6
    if cars:
        cols = ['#e8322b', '#2f7fd6', '#f4c430', '#2ecc71', '#ffffff', '#222222']
        for k in range(3):
            dirn = 1 if k % 2 == 0 else -1
            z = -0.65 if dirn > 0 else 0.65
            x0 = rng.uniform(xr[0], xr[1]); sp = rng.uniform(3.5, 5.0)
            x = (x0 + dirn * sp * t - (xr[0] - 3)) % span + (xr[0] - 3)
            car(sc, x, z, cols[(k + seed) % len(cols)], dirn, t)
    if benches:
        for bx in (xr[0] + 1.5, xr[1] - 1.8):
            bench(sc, bx, 2.55)
            p = dict(shirt=['#ff4d4d', '#ffd23f', '#7d3cff'][int(abs(bx)) % 3], hat=['hair', 'bun', 'long'][int(abs(bx)) % 3],
                     hair=['#3b2414', '#c94d1a', '#e8c26a'][int(abs(bx)) % 3])
            avatar(sc, (bx - 0.25, 0.0, 2.55), 0.62, sit=True, arm=0.05, look=(0.5, 0), **p)
    if kids:
        for k in range(3):
            kx = xr[0] + 2.5 + k * (xr[1] - xr[0] - 5) / 2
            j = abs(math.sin(t * 5.5 + k * 1.3)) * 0.45
            avatar(sc, (kx, 0.0, 3.0 + 0.3 * k), 0.55, jump=j, arm=2.4 if j > 0.2 else 0.3, mood='smile',
                   shirt=['#ff8fd1', '#14b8a6', '#ff8c1a'][k], hat=['bun', 'hair', 'cap'][k],
                   hair=['#7a3b1b', '#e8c26a', '#111111'][k], hatcol='#2f7fd6')
        for k in range(3):
            balloon(sc, xr[0] + 3.4 + k * 0.25, 1.9 + 0.1 * k, 3.3, ['#ff4d6d', '#ffd23f', '#2f7fd6'][k], t, k)
    for k in range(4):
        flowers(sc, xr[0] + 0.8 + k * (xr[1] - xr[0]) / 4, 4.6, seed=seed + k)
        mailbox(sc, xr[0] + 2.2 + k * (xr[1] - xr[0]) / 4, 2.25)
    for lx in (xr[0] + 0.5, (xr[0] + xr[1]) / 2 + 0.3, xr[1] - 0.5):
        lamp(sc, lx, 2.3)
    if sky:
        for k in range(5):
            bx = (rng.uniform(-8, 8) + t * 1.2) % 16 - 8
            bird(sc, bx, 5.0 + rng.uniform(0, 1.5) + 0.1 * math.sin(t * 3 + k), 8 + rng.uniform(-1, 3), t, k)
