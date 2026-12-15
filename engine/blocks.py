"""Blocky toy-style cast and suburb set (smooth plastic, decal faces)."""
import math
import numpy as np
from yarn3d import Scene, rotm, bez, PLASTIC, SMOOTH, GRASS, FLAT, EMIT, FELT

SK = ['#f5cd8f', '#e2a873', '#a8693f', '#6e4429', '#ffd9b3']
BLK = '#141414'


def face(sc, c, w, mood='smile', talk=0.0, look=(0, 0), lid=0.0, cyl=False):
    """decal face on the -z side of a head centred at c, head half-width w (radius if cyl)."""
    x, y, z = c

    def Z(dx):
        return z - (math.sqrt(max(w * w - dx * dx, 0.0)) if cyl else w) - 0.004

    ex, ey = w * 0.36, w * 0.18
    for sx in (-1, 1):
        er = w * 0.13
        hgt = er * 1.5 * (1 - 0.8 * lid)
        zz = Z(sx * ex)
        sc.ell((x + sx * ex + look[0] * w * 0.05, y + ey + look[1] * w * 0.04 - er * 0.75 * lid, zz), (er * 0.75, hgt, 0.012), BLK, SMOOTH)
        sc.ell((x + sx * ex - er * 0.25 + look[0] * w * 0.05, y + ey + hgt * 0.45, zz - 0.006), (er * 0.22, er * 0.28 * (1 - lid), 0.006), '#ffffff', EMIT)
    my = y - w * 0.32
    zf = Z(0)
    if talk > 0.05 or mood == 'shock':
        o = max(talk, 0.9 if mood == 'shock' else 0)
        sc.ell((x, my, zf), (w * 0.22, w * (0.06 + 0.2 * o), 0.012), '#3a0a10', SMOOTH)
        sc.ell((x, my - w * 0.1 * o, zf - 0.005), (w * 0.13, w * 0.06 * o + 0.002, 0.006), '#e0606f', SMOOTH)
    elif mood == 'smile':
        pts = [(x + w * 0.3 * math.cos(a), my + w * 0.12 - w * 0.2 * math.sin(a), Z(w * 0.3 * math.cos(a))) for a in np.linspace(0.35, math.pi - 0.35, 6)]
        sc.chain(pts, w * 0.04, BLK, mat=SMOOTH)
    elif mood == 'smug':
        pts = [(x - w * 0.25, my, Z(w * 0.25)), (x + w * 0.05, my - w * 0.04, zf), (x + w * 0.3, my + w * 0.1, Z(w * 0.3))]
        sc.chain(pts, w * 0.04, BLK, mat=SMOOTH)
    elif mood != 'none':
        sc.cap((x - w * 0.22, my, Z(w * 0.22)), (x + w * 0.22, my, Z(w * 0.22)), w * 0.04, BLK, mat=SMOOTH)


def noob(sc, pos, s=1.0, yaw=0.0, skin=SK[0], shirt='#1f8fff', pants='#3d9a3d', hat=None, mood='smile', talk=0.0,
         arm=0.0, arm2=None, look=(0, 0), lid=0.0, walk=0.0, hair='#3b2414', hatcol=None, hold=0.0, swing=0.0):
    """R6-style blocky avatar standing on pos (feet), facing -z. ~2.15*s tall.
    arm/arm2: sideways raise (0 down .. pi up). hold: arms forward (0..1). swing: walk swing (0..1) with phase walk."""
    sc.push(pos, rotm(yaw, 0, 0), s)
    for k, x in ((0, -0.2), (math.pi, 0.2)):
        a = math.sin(walk + k) * 0.75 * swing
        sc.push((x, 0.8, 0), rotm(0, a, 0), 1.0)
        sc.box((0, -0.4, 0), (0.198, 0.4, 0.2), pants, SMOOTH, round_=0.015)
        sc.pop()
    sc.box((0, 1.2, 0), (0.4, 0.4, 0.2), shirt, SMOOTH, round_=0.015)
    anchors = {}
    a2 = arm if arm2 is None else arm2
    for side, a, ph in ((-1, arm, math.pi), (1, a2, 0.0)):
        pitch = hold * 1.5 + math.sin(walk + ph) * 0.75 * swing
        sc.push((side * 0.6, 1.5, 0), rotm(0, pitch, -side * a), 1.0)
        sc.box((0, -0.3, 0), (0.198, 0.4, 0.2), skin, SMOOTH, round_=0.015)
        anchors['hand%d' % side] = sc._w((0, -0.68, 0))
        sc.pop()
    hy = 1.88
    R = 0.27
    sc.cyl((0, hy, 0), R, 0.24, skin, SMOOTH, round_=0.1)
    face(sc, (0, hy, 0), R, mood, talk, look, lid, cyl=True)
    top = hy + 0.24
    if hat == 'hair':
        sc.cyl((0, top - 0.02, 0.02), R + 0.025, 0.08, hair, SMOOTH, round_=0.07)
        sc.box((0, hy + 0.02, 0.17), (0.27, 0.2, 0.1), hair, SMOOTH, round_=0.06)
    elif hat == 'bun':
        sc.cyl((0, top - 0.02, 0.02), R + 0.025, 0.08, hair, SMOOTH, round_=0.07)
        sc.sph((0, top + 0.13, 0.05), 0.13, hair, SMOOTH)
        sc.box((0, hy + 0.0, 0.17), (0.27, 0.22, 0.1), hair, SMOOTH, round_=0.06)
    elif hat == 'cap':
        c = hatcol or '#e8322b'
        sc.cyl((0, top + 0.0, 0.0), R + 0.02, 0.09, c, SMOOTH, round_=0.08)
        sc.box((0, top - 0.06, -0.33), (0.2, 0.02, 0.12), c, SMOOTH, round_=0.02)
    elif hat == 'mail':
        c = hatcol or '#2d5fb8'
        sc.cyl((0, top + 0.02, 0.0), R + 0.02, 0.1, c, SMOOTH, round_=0.04)
        sc.box((0, top - 0.06, -0.33), (0.2, 0.02, 0.12), '#16336b', SMOOTH, round_=0.02)
        sc.box((0, top + 0.03, -0.29), (0.05, 0.04, 0.01), '#f4d03f', PLASTIC, round_=0.01)
    elif hat == 'beanie':
        c = hatcol or '#ff7a1a'
        sc.cyl((0, top - 0.02, 0.0), R + 0.025, 0.12, c, SMOOTH, round_=0.1)
        sc.sph((0, top + 0.16, 0), 0.07, '#ffffff', SMOOTH)
    anchors['head'] = sc._w((0, hy, 0))
    anchors['top'] = sc._w((0, top + 0.25, 0))
    sc.pop()
    return anchors


def glasses(sc, head, s=1.0):
    x, y, z = head
    for dx in (-0.09, 0.09):
        sc.box((x + dx * s, y + 0.045 * s, z - 0.285 * s), (0.065 * s, 0.045 * s, 0.01 * s), '#111111', PLASTIC, round_=0.02 * s)


VOXEL_PETS = True   # pets drawn by voxcast (the voxel cast) instead of the older smooth ones


def cat(sc, pos, s=1.0, col='#f4f1ec', talk=0.0, mood='smug', look=(0, 0), lid=0.0, phones=False, t=0.0):
    if VOXEL_PETS and not phones:
        import voxcast
        return voxcast.cat(sc, pos, s * 0.75, 0.0, fur=col, stripes=voxcast.shade(col, 0.72), talk=talk, look=look,
                           mood=mood, t=t, lid=max(lid, 0.15))
    sc.push(pos, None, s)
    sc.box((0, 0.28, 0.12), (0.22, 0.2, 0.32), col, SMOOTH, round_=0.08)
    for x in (-0.13, 0.13):
        for z in (-0.12, 0.35):
            sc.box((x, 0.06, z), (0.06, 0.08, 0.06), col, SMOOTH, round_=0.02)
    sc.cap((0, 0.4, 0.42), (0.05 * math.sin(t * 4), 0.75, 0.55), 0.05, col, 0.04, mat=SMOOTH)
    sc.box((0, 0.62, -0.12), (0.24, 0.2, 0.2), col, SMOOTH, round_=0.08)
    for sx in (-1, 1):
        sc.box((sx * 0.14, 0.86, -0.1), (0.06, 0.07, 0.04), col, SMOOTH, round_=0.01, R=rotm(0, 0, sx * -0.6))
        sc.box((sx * 0.14, 0.85, -0.135), (0.03, 0.04, 0.01), '#f7a3b5', SMOOTH, round_=0.005, R=rotm(0, 0, sx * -0.6))
    face(sc, (0, 0.62, -0.12 + 0.2 - 0.2), 0.2, mood, talk, look, lid)
    sc.sph((0, 0.58, -0.33), 0.022, '#f7889a', SMOOTH)
    if phones:
        sc.box((0, 0.84, -0.12), (0.27, 0.025, 0.04), '#222222', PLASTIC, round_=0.02)
        for sx in (-1, 1):
            sc.box((sx * 0.26, 0.64, -0.12), (0.04, 0.09, 0.08), '#ff3d6e', PLASTIC, round_=0.03)
    sc.pop()


def dog(sc, pos, s=1.0, col='#c98a4b', talk=0.0, mood='smile', look=(0, 0), t=0.0):
    if VOXEL_PETS:
        import voxcast
        return voxcast.dog(sc, pos, s * 0.72, 0.0, fur=col, ear=voxcast.shade(col, 0.62), talk=talk, look=look,
                           mood=mood, t=t)
    sc.push(pos, None, s)
    sc.box((0, 0.32, 0.12), (0.24, 0.22, 0.34), col, SMOOTH, round_=0.08)
    for x in (-0.14, 0.14):
        for z in (-0.12, 0.36):
            sc.box((x, 0.07, z), (0.07, 0.09, 0.07), col, SMOOTH, round_=0.02)
    sc.cap((0, 0.45, 0.45), (0, 0.6 + 0.05 * math.sin(t * 20), 0.62), 0.045, col, mat=SMOOTH)
    sc.box((0, 0.7, -0.14), (0.25, 0.22, 0.21), col, SMOOTH, round_=0.08)
    sc.box((0, 0.6, -0.36), (0.12, 0.08, 0.06), '#f0d7b2', SMOOTH, round_=0.04)
    sc.sph((0, 0.66, -0.42), 0.035, '#1a1a1a', PLASTIC)
    for sx in (-1, 1):
        sc.box((sx * 0.27, 0.66, -0.12), (0.04, 0.16, 0.08), '#7c4f28', SMOOTH, round_=0.03, R=rotm(0, 0, sx * 0.15))
    face(sc, (0, 0.74, -0.14), 0.21, 'none' if talk < 0.05 else mood, 0, look)
    if talk > 0.05:
        sc.ell((0, 0.53, -0.36), (0.07, 0.02 + 0.05 * talk, 0.01), '#3a0a10', SMOOTH)
    sc.pop()


def fishbowl(sc, pos, s=1.0, talk=0.0, t=0.0, look=(0, 0), shake=0.0):
    if VOXEL_PETS:
        import voxcast
        return voxcast.fishbowl(sc, (pos[0] + shake * math.sin(t * 40) * 0.03, pos[1], pos[2]), s, talk=talk, t=t,
                                look=look)
    sc.push(pos, None, s)
    sc.sph((0, 0.3, 0), 0.3, '#8fd3f5', PLASTIC)
    sc.cap((0, 0.56, 0), (0, 0.6, 0), 0.2, '#d8f1fb', mat=PLASTIC)
    fx = 0.04 * math.sin(t * 3) + shake * math.sin(t * 60) * 0.03
    sc.push((fx, 0.34, -0.33), None, 1.0)
    sc.box((0, 0, 0), (0.16, 0.11, 0.07), '#ff8a1f', SMOOTH, round_=0.06)
    sc.box((0.2, 0, 0), (0.05, 0.1, 0.02), '#ff6a00', SMOOTH, round_=0.02, R=rotm(0, 0, 0.0))
    sc.ell((-0.06, 0.035, -0.075), (0.03, 0.04, 0.01), BLK, SMOOTH)
    sc.ell((-0.065, 0.05, -0.083), (0.009, 0.012, 0.004), '#ffffff', EMIT)
    sc.ell((-0.14, -0.03, -0.072), (0.025, 0.012 + 0.03 * talk, 0.008), '#3a0a10', SMOOTH)
    sc.pop()
    sc.pop()


def rock(sc, pos, s=1.0, look=(0, 0), lid=0.25, hat=False, sash=False, mood='flat'):
    sc.push(pos, None, s)
    sc.box((0, 0.2, 0), (0.3, 0.19, 0.25), '#8b8f94', SMOOTH, round_=0.12, R=rotm(0.2, 0, 0.05))
    sc.box((0.1, 0.32, -0.02), (0.15, 0.1, 0.15), '#979ba0', SMOOTH, round_=0.07, R=rotm(0.5, 0.2, 0))
    face(sc, (0, 0.26, -0.035), 0.24, mood, 0, look, lid)
    if hat:
        sc.cap((0, 0.38, 0), (0, 0.41, 0), 0.22, '#1b1b1f', mat=SMOOTH)
        sc.cap((0, 0.4, 0), (0, 0.66, 0), 0.13, '#1b1b1f', mat=SMOOTH)
        sc.cap((0, 0.43, 0), (0, 0.48, 0), 0.135, '#c0392b', mat=SMOOTH)
    if sash:
        sc.box((0, 0.17, -0.25), (0.3, 0.04, 0.015), '#d62828', SMOOTH, round_=0.01, R=rotm(0, 0, -0.45))
        sc.cap((0.1, 0.12, -0.27), (0.1, 0.12, -0.29), 0.05, '#f4c430', mat=PLASTIC)
    sc.pop()


def mic(sc, pos, s=1.0):
    x, y, z = pos
    sc.cap((x, y - 1.0 * s, z), (x, y, z), 0.018 * s, '#2a2a30', mat=PLASTIC)
    sc.cap((x - 0.12 * s, y - 1.0 * s, z), (x + 0.12 * s, y - 1.0 * s, z), 0.02 * s, '#2a2a30', mat=PLASTIC)
    sc.sph((x, y + 0.05 * s, z), 0.055 * s, '#5b5b66', PLASTIC)


IX, IZ0, IZ1 = 17.0, -10.0, 20.0     # the town is a floating island: x in [-IX, IX], z in [IZ0, IZ1]
ROCK = ['#7a5536', '#6b4a2f', '#86603d']


def island(sc, G='#24661f'):
    """Floating-island base like the user's reference: flat grass top, brown cliff skirt underneath,
    and a ring of chunky brown rocks around the rim (the far-away establishing shots show the whole thing)."""
    cz, hz = (IZ0 + IZ1) / 2, (IZ1 - IZ0) / 2
    sc.box((0, -0.5, cz), (IX, 0.5, hz), G, SMOOTH, round_=0.0)
    sc.box((0, -3.0, cz), (IX - 0.3, 2.2, hz - 0.3), '#6b4a2f', SMOOTH, round_=0.3)
    sc.box((0, -6.0, cz), (IX - 2.5, 1.5, hz - 2.5), '#5e4128', SMOOTH, round_=0.5)
    rng = np.random.default_rng(77)
    k = 0
    for x in np.arange(-IX, IX + 0.1, 3.4):                     # back and front rim
        for z, side in ((IZ1, 1), (IZ0, -1)):
            hh = rng.uniform(0.9, 2.2) if side > 0 else rng.uniform(0.3, 0.8)
            sc.box((x + rng.uniform(-0.5, 0.5), hh - 0.4, z - side * 0.6), (1.8, hh, 1.3), ROCK[k % 3], SMOOTH, round_=0.06,
                   R=rotm(rng.uniform(-0.4, 0.4), 0, rng.uniform(-0.1, 0.1))); k += 1
    for z in np.arange(IZ0, IZ1 + 0.1, 3.4):                    # left and right rim
        for x, side in ((-IX, -1), (IX, 1)):
            hh = rng.uniform(0.8, 2.0)
            sc.box((x - side * 0.6, hh - 0.4, z + rng.uniform(-0.5, 0.5)), (1.3, hh, 1.8), ROCK[k % 3], SMOOTH, round_=0.06,
                   R=rotm(rng.uniform(-0.4, 0.4), 0, rng.uniform(-0.1, 0.1))); k += 1


def suburb(sc, t=0.0, seed=0):
    """Simple blocky Roblox-style town (the user's reference): flat dark-green grass, light grey road and paths,
    small brightly painted houses with white roofs and white-framed windows, round dark-green trees,
    and brown blocky cliffs around the edge of the town."""
    G = '#24661f'
    island(sc, G)
    sc.box((0, 0.005, 0.0), (IX, 0.02, 1.6), '#b9bcc0', SMOOTH, round_=0.0)          # light grey road
    for x in np.arange(-IX + 1, IX, 3.0):
        sc.box((x, 0.03, 0.0), (0.7, 0.003, 0.06), '#f4f4f4', SMOOTH, round_=0.0)
    for zc in (-1.9, 1.9):
        sc.box((0, 0.06, zc), (IX, 0.06, 0.3), '#dcdcd8', SMOOTH, round_=0.01)        # pale sidewalks
    walls = ['#e2786a', '#f2df4f', '#9fd0ef', '#f2832b', '#a99be6', '#c43c3c', '#cf8f86']
    rng = np.random.default_rng(seed)
    for i, x in enumerate(np.arange(-15, 16, 5.2)):
        w, h, z = 1.6, 1.2 + rng.uniform(0, 0.4), 7.0 + rng.uniform(-0.4, 0.8)
        col = walls[(i + seed) % len(walls)]
        sc.box((x, h, z), (w, h, 1.5), col, SMOOTH, round_=0.01)
        sc.box((x, 2 * h + 0.5, z), (w * 0.8, w * 0.8, 1.65), '#ececec', SMOOTH, round_=0.02, R=rotm(0, 0, math.pi / 4))  # white roof
        sc.box((x, 2 * h + 0.02, z - 1.5), (w + 0.12, 0.05, 0.12), '#ececec', SMOOTH, round_=0.01)
        for wx in (-0.95, 0.95):
            for wy in (0.85, 2.0):
                if wy > 2 * h - 0.35:
                    continue
                sc.box((wx + x, wy, z - 1.5), (0.33, 0.28, 0.03), '#ffffff', SMOOTH, round_=0.01)        # white frame
                sc.box((wx + x, wy, z - 1.53), (0.25, 0.2, 0.01), '#8fc3e6', PLASTIC, round_=0.005)
        sc.box((x, 0.55, z - 1.51), (0.3, 0.55, 0.04), '#ffffff', SMOOTH, round_=0.01)                # door
        sc.box((x, 0.5, z - 1.55), (0.22, 0.47, 0.02), '#7a4a2b', SMOOTH, round_=0.01)
        sc.box((x, 0.08, z - 1.85), (0.45, 0.08, 0.3), '#d0d0d0', SMOOTH, round_=0.01)                 # step
        sc.box((x, 0.012, (z - 2.15 + 2.2) / 2), (0.32, 0.01, (z - 2.15 - 2.2) / 2), '#cfcfcf', SMOOTH, round_=0.0)  # path
        if i % 2:
            for fx in np.arange(x + 1.9, x + 3.3, 0.35):                                               # dark fence
                sc.box((fx, 0.3, 3.4), (0.04, 0.3, 0.04), '#3a3a3a', SMOOTH, round_=0.01)
            sc.box((x + 2.6, 0.45, 3.4), (0.75, 0.03, 0.03), '#3a3a3a', SMOOTH, round_=0.01)
    for i, x in enumerate(np.arange(-12.4, 13, 5.2)):                                                   # back row
        w, h, z = 1.4, 1.0 + rng.uniform(0, 0.4), 13.5 + rng.uniform(-0.5, 1.0)
        sc.box((x, h, z), (w, h, 1.3), walls[(i + seed + 3) % len(walls)], SMOOTH, round_=0.01)
        sc.box((x, 2 * h + 0.45, z), (w * 0.8, w * 0.8, 1.45), '#ececec', SMOOTH, round_=0.02, R=rotm(0, 0, math.pi / 4))
        for wx in (-0.8, 0.8):
            sc.box((x + wx, 0.9, z - 1.31), (0.28, 0.24, 0.02), '#ffffff', SMOOTH, round_=0.01)
        sc.box((x, 0.012, z - 2.6), (0.28, 0.01, 1.3), '#cfcfcf', SMOOTH, round_=0.0)
    sc.box((0, 0.01, 10.6), (IX - 1.5, 0.012, 0.7), '#cfcfcf', SMOOTH, round_=0.0)                     # back lane
    for x, z in ((-6.5, 3.8), (7.5, 4.2), (-1.0, 11), (4.0, 10.5), (-10, 9.5), (11, 10), (-14, 4), (14.5, 5), (-4, 17), (9, 17)):                # round trees
        sc.box((x, 0.8, z), (0.12, 0.8, 0.12), '#5a3a22', SMOOTH, round_=0.03)
        sc.sph((x, 1.9, z), 0.75, '#285a26', SMOOTH)
        sc.sph((x + 0.35, 1.55, z - 0.2), 0.5, '#2f6a2c', SMOOTH)
        sc.sph((x - 0.4, 1.6, z + 0.1), 0.5, '#2a602a', SMOOTH)
    for x, z in ((-2.6, -2.5), (2.8, -2.6)):
        sc.cap((x, 0, z), (x, 2.4, z), 0.05, '#4a4a50', mat=PLASTIC)
        sc.box((x, 2.45, z), (0.12, 0.08, 0.12), '#fff3c4', SMOOTH, round_=0.03)


def stage(sc, z=1.2):
    sc.box((0, 0.3, z + 0.7), (2.4, 0.3, 1.0), '#8b5a2b', SMOOTH, round_=0.02)
    sc.box((0, 1.6, z + 1.75), (2.6, 1.6, 0.08), '#a3161a', SMOOTH, round_=0.02)
    sc.box((0, 2.85, z + 1.65), (1.8, 0.32, 0.05), '#fff4d6', SMOOTH, round_=0.04)


def spotlight(sc, x, y, z, r=0.55):
    sc.ell((x, y + 0.002, z), (r, 0.004, r * 0.8), '#fff2b8', EMIT)
