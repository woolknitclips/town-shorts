"""Roblox-STYLE cast for Town Shorts (Blender backend, bscene.py).

Original characters drawn in the classic blocky-avatar style: rounded smooth-plastic parts (torso 2x2x1, arms and legs
1x2x1 "studs", rounded head), a simple painted-on face (two black oval eyes, a curved line mouth, brows that carry the
mood), chunky smooth hair and hats as accessories. Animals are smooth subdivision meshes modelled in Blender (bmesh
cage + Subdivision Surface), animated part by part (head, ears, legs, tail, mouth, blinking eyes).
No real Roblox assets, logos or known characters are used.

Importing this module swaps the drawing functions in voxcast / blocks / r15 so every existing episode builder
(person(), from_avatar(), noob(), crowd(), dog(), cat(), ...) draws in this style. Import it BEFORE `from blocks import *`.
"""
import math
import numpy as np
import bpy, bmesh
from mathutils import Vector
import yarn3d
from yarn3d import rotm, hexc, SMOOTH
import bscene
import voxcast as vc

INK = '#141416'
T = 0.0


def _ph(pos):
    return (pos[0] * 1.73 + pos[2] * 2.41 + pos[1] * 0.7) % (2 * math.pi)


def rbox(sc, c, size, col, r=0.03, R=None):
    """rounded smooth-plastic part; size = FULL extents (like vox)."""
    sc.box(c, (size[0] / 2, size[1] / 2, size[2] / 2), col, SMOOTH, round_=r, R=R)


def mesh(sc, name, c, scale, col, R=None):
    R = np.eye(3) if R is None else R
    s = sc.S[-1]
    sc.p.append((bscene.MESH, name, hexc(col), 1.0, sc._w(c), (0, 0, 0), np.array(scale, float) * s, sc.T[-1] @ R))


def capsule(sc, a, b, r, col, r2=None):
    sc.cap(a, b, r, col, r2, mat=SMOOTH)


# ------------------------------------------------------------------ face
def _arc(sc, cx, cy, z, w, depth, col, th=0.016, n=6, tilt=0.0):
    """curved line from -w..w; depth > 0 = smile (ends up), < 0 = frown."""
    pts = []
    for k in range(n + 1):
        x = -w + 2 * w * k / n
        y = depth * ((x / w) ** 2) + tilt * x / w
        pts.append((cx + x, cy + y - depth * 0.5, z - 0.004 * (1 - (x / w) ** 2)))
    for a, b in zip(pts[:-1], pts[1:]):
        sc.cap(a, b, th, col, mat=SMOOTH)


# ------------------------------------------------------------------ hair / hats
def headwear(sc, H, hat, hair, hc, hatc, glasses):
    """accessories on a head centred at the origin with half size H (front at z = -H)."""
    top = H
    if hair == 'buzz' or hat in ('cap', 'mail', 'beanie', 'tophat', 'chef'):
        rbox(sc, (0, top - 0.04, 0.02), (2 * H + 0.03, 0.12, 2 * H + 0.02), hc, 0.05)
    elif hair == 'messy':
        rbox(sc, (0, top + 0.02, 0.02), (2 * H + 0.06, 0.2, 2 * H + 0.06), hc, 0.07)
        for k, (x, z, a) in enumerate(((-0.17, -0.2, 0.5), (0.0, -0.24, -0.2), (0.17, -0.2, -0.6), (0.1, 0.1, 0.4), (-0.12, 0.12, -0.3))):
            rbox(sc, (x, top + 0.1, z), (0.2, 0.12, 0.18), hc, 0.05, R=rotm(a, 0.3 * (z < 0), 0.25 * a))
        rbox(sc, (0, 0.05, H * 0.55), (2 * H + 0.05, 0.4, H + 0.05), hc, 0.07)
    elif hair == 'swoop':
        rbox(sc, (0, top + 0.02, 0.03), (2 * H + 0.06, 0.18, 2 * H + 0.06), hc, 0.07)
        sc.ell((-0.06, top + 0.08, -H + 0.06), (0.3, 0.12, 0.13), hc, SMOOTH, R=rotm(0, 0, 0.35))
        rbox(sc, (0, 0.05, H * 0.55), (2 * H + 0.05, 0.4, H + 0.05), hc, 0.07)
    elif hair == 'spiky':
        rbox(sc, (0, top, 0.02), (2 * H + 0.05, 0.14, 2 * H + 0.05), hc, 0.05)
        for k in range(6):
            x = -0.22 + 0.088 * k
            sc.push((x, top + 0.12, -0.05 + 0.05 * (k % 2)), rotm(0, -0.25, (x) * 1.6), 1.0)
            sc.cap((0, -0.05, 0), (0, 0.13, 0), 0.06, hc, 0.012, mat=SMOOTH)
            sc.pop()
        rbox(sc, (0, 0.05, H * 0.55), (2 * H + 0.05, 0.4, H + 0.05), hc, 0.07)
    elif hair == 'curly':
        for k in range(11):
            a = k / 11 * 2 * math.pi
            sc.ell((0.26 * math.cos(a), top + 0.02 + 0.03 * math.sin(3 * a), 0.05 + 0.24 * math.sin(a)), (0.13, 0.12, 0.13), hc, SMOOTH)
        sc.ell((0, top + 0.08, 0.05), (0.24, 0.12, 0.24), hc, SMOOTH)
    elif hair in ('long', 'bun'):
        rbox(sc, (0, top + 0.02, 0.02), (2 * H + 0.06, 0.18, 2 * H + 0.06), hc, 0.07)
        sc.ell((0.04, top - 0.02, -H + 0.04), (0.3, 0.1, 0.09), hc, SMOOTH, R=rotm(0, 0, -0.2))
        if hair == 'long':
            rbox(sc, (0, -0.15, H * 0.5), (2 * H + 0.08, 0.85, H + 0.1), hc, 0.08)
            for sx in (-1, 1):
                rbox(sc, (sx * (H + 0.02), -0.12, -0.05), (0.09, 0.75, 0.3), hc, 0.04)
        else:
            sc.ell((0, top + 0.17, 0.12), (0.16, 0.15, 0.16), hc, SMOOTH)
            rbox(sc, (0, 0.05, H * 0.55), (2 * H + 0.05, 0.4, H + 0.05), hc, 0.07)
    if hat == 'cap':
        sc.ell((0, top + 0.02, 0.02), (H + 0.05, 0.17, H + 0.05), hatc, SMOOTH)
        rbox(sc, (0, top - 0.01, -H - 0.08), (0.42, 0.03, 0.26), hatc, 0.012)
    elif hat == 'mail':
        rbox(sc, (0, top + 0.06, 0.02), (2 * H + 0.06, 0.16, 2 * H + 0.06), hatc, 0.04)
        rbox(sc, (0, top, -H - 0.08), (0.44, 0.03, 0.24), '#16336b', 0.012)
    elif hat == 'beanie':
        sc.ell((0, top - 0.02, 0.02), (H + 0.05, 0.22, H + 0.05), hatc, SMOOTH)
        rbox(sc, (0, top - 0.06, 0.02), (2 * H + 0.1, 0.1, 2 * H + 0.1), vc.shade(hatc, 0.82), 0.04)
        sc.ell((0, top + 0.2, 0.02), (0.07, 0.07, 0.07), '#ffffff', SMOOTH)
    elif hat == 'tophat':
        sc.cyl((0, top + 0.01, 0.02), H + 0.16, 0.02, '#1d1d24', SMOOTH, round_=0.01)
        sc.cyl((0, top + 0.22, 0.02), H - 0.02, 0.21, '#1d1d24', SMOOTH, round_=0.02)
        sc.cyl((0, top + 0.07, 0.02), H - 0.01, 0.04, hatc, SMOOTH, round_=0.005)
    elif hat == 'chef':
        sc.cyl((0, top + 0.1, 0.02), H - 0.02, 0.1, '#ffffff', SMOOTH, round_=0.02)
        for k in range(5):
            a = k / 5 * 2 * math.pi
            sc.ell((0.13 * math.cos(a), top + 0.28, 0.02 + 0.13 * math.sin(a)), (0.15, 0.13, 0.15), '#ffffff', SMOOTH)
    if glasses:
        for sx in (-1, 1):
            rbox(sc, (sx * 0.1, 0.035, -H - 0.012), (0.15, 0.11, 0.02), '#1d1d22', 0.02)
            rbox(sc, (sx * 0.1, 0.035, -H - 0.02), (0.11, 0.07, 0.008), '#bfe3f2', 0.01)
        rbox(sc, (0, 0.05, -H - 0.012), (0.06, 0.02, 0.02), '#1d1d22', 0.006)


# ------------------------------------------------------------------ face + person
def _fz(x, r, d=0.004):
    """z of the front of a cylinder head (radius r) at horizontal offset x, nudged out by d."""
    return -math.sqrt(max(1e-6, r * r - x * x)) - d


def face(sc, hy, r, mood='smile', talk=0.0, look=(0, 0), lid=0.0, brow_col=INK):
    """Classic Roblox-style decal face on a cylinder head (centre (0, hy), radius r): two small black oval eyes,
    a thin smile. Brows / teeth only appear for strong moods (angry, scared, sad, smug, shock)."""
    ex, ey = 0.075, hy + 0.04
    lx, ly = look[0] * 0.018, look[1] * 0.014
    eh = 0.044 * (1 - 0.85 * lid) + 0.004
    ew = 0.021
    if mood in ('shock', 'scared'):
        eh *= 1.2; ew *= 1.25
    for s_ in (-1, 1):
        x = s_ * ex + lx
        sc.ell((x, ey + ly, _fz(x, r)), (ew, eh, 0.008), INK, SMOOTH, R=rotm(-math.asin(x / r), 0, 0))
        if mood in ('angry', 'sad', 'smug', 'shock', 'scared'):
            tilt = {'sad': -0.45, 'shock': -0.08, 'scared': -0.35, 'smug': -0.25 * s_ - 0.1, 'angry': 0.5}[mood] * s_
            by = ey + 0.075 + (0.03 if mood in ('shock', 'scared') else 0)
            bx = s_ * ex
            sc.push((bx, by, _fz(bx, r, 0.006)), rotm(-math.asin(bx / r), 0, tilt), 1.0)
            sc.cap((-0.035, 0, 0), (0.035, 0, 0), 0.011, brow_col, mat=SMOOTH)
            sc.pop()
    my = hy - 0.065
    o = max(talk, 0.85 if mood == 'shock' else 0.0)
    zf = _fz(0, r)
    if o > 0.08:
        w = 0.055 + 0.015 * (mood == 'smile')
        sc.ell((0, my, zf), (w, 0.016 + 0.042 * o, 0.008), '#1a0a0c', SMOOTH)
        sc.ell((0, my - 0.01 - 0.018 * o, zf - 0.004), (w * 0.6, 0.01 + 0.012 * o, 0.004), '#d85a68', SMOOTH)
        if mood in ('smile', 'smug'):
            sc.ell((0, my + 0.01 + 0.03 * o, zf - 0.004), (w * 0.72, 0.01, 0.004), '#ffffff', SMOOTH)
    elif mood == 'angry':                                   # gritted teeth
        rbox(sc, (0, my, zf + 0.002), (0.12, 0.05, 0.012), INK, 0.012)
        rbox(sc, (0, my, zf - 0.004), (0.105, 0.036, 0.008), '#ffffff', 0.01)
        for k in (-1, 0, 1):
            rbox(sc, (k * 0.026, my, zf - 0.009), (0.005, 0.036, 0.004), INK, 0.001)
        rbox(sc, (0, my, zf - 0.009), (0.105, 0.005, 0.004), INK, 0.001)
    elif mood == 'scared':                                  # wobbly mouth
        pts = [(-0.05 + 0.02 * k, my + (0.008 if k % 2 else -0.008), zf - 0.002) for k in range(6)]
        for a, b in zip(pts[:-1], pts[1:]):
            sc.cap(a, b, 0.008, INK, mat=SMOOTH)
    elif mood == 'smile':
        _arc(sc, 0, my + 0.012, zf, 0.06, 0.03, INK, th=0.009)
    elif mood == 'sad':
        _arc(sc, 0, my, zf, 0.05, -0.025, INK, th=0.009)
    elif mood == 'smug':
        _arc(sc, 0.015, my + 0.01, zf, 0.055, 0.02, INK, th=0.009, tilt=0.02)
    else:
        _arc(sc, 0, my + 0.005, zf, 0.045, 0.003, INK, th=0.009)


_POSE = None
POSES = ('cheer', 'point', 'lunge', 'shrug', 'facepalm', 'dance', 'wave', 'knock', 'hug')
KNOCK = 0.0                 # 0..1 hand strike for pose='knock' (set it per frame from the shot builder)


def person(sc, pos, s=1.0, yaw=0.0, skin='#f5cd30', shirt='#2f7fd6', pants='#1f3a8a', jacket=None,
           stripes=None, hair='messy', hair_col='#6a3a1c', hat=None, hat_col='#e8322b', shoes=None,
           mood='smile', talk=0.0, look=(0, 0), lid=0.0, arm=0.0, arm2=None, hold=0.0, walk=0.0, swing=0.0,
           jump=0.0, sit=False, glasses=False, prop=None, big_eye=1.0, pose=None):
    """R6-style blocky avatar (like the user's Roblox reference): crisp box torso/arms/legs with barely rounded
    edges, a rounded-cylinder head sitting right on the torso, classic decal face, stiff limbs that only rotate
    at the shoulders and hips with big swings. ~2.45*s tall, feet on pos, facing -z.
    pose: None or one of POSES for exaggerated R6 animation poses (driven by vc.T)."""
    T = vc.T
    pose = pose or _POSE
    u = 0.23
    ph0 = _ph(pos)
    idle = 0.35 if (swing > 0.3 or sit or pose) else 1.0
    tg = max(0.0, min(1.0, talk))
    breath = math.sin(T * 2.3 + ph0)
    if (T * 0.85 + ph0 * 0.53) % 3.6 < 0.14 and mood not in ('shock', 'scared'):
        lid = 1.0
    a2 = arm if arm2 is None else arm2
    legp = [0.0, 0.0]                  # extra leg pitch (left, right)
    legr = [0.0, 0.0]                  # leg roll (spread)
    armp = [0.0, 0.0]                  # extra arm pitch (left, right)
    lean, twist, roll_x = 0.0, 0.0, 0.0
    snap = 0.5 + 0.5 * math.copysign(min(1, abs(math.sin(T * 5 + ph0)) * 3), math.sin(T * 5 + ph0))  # snappy 0..1
    if pose == 'cheer':
        arm, a2 = 2.5 + 0.25 * math.sin(T * 12 + ph0), 2.5 + 0.25 * math.sin(T * 12 + ph0 + 1.5)
        jump = max(jump, abs(math.sin(T * 6 + ph0)) * 0.18); legr = [0.12, 0.12]
    elif pose == 'wave':
        a2 = 2.2 + 0.35 * math.sin(T * 11 + ph0)
    elif pose == 'point':
        a2, armp[1], lean, twist = 0.15, 1.45, -0.06, -0.25
        legp = [-0.25, 0.2]
    elif pose == 'lunge':
        legp, legr, lean, twist = [-0.75, 0.55], [0.1, 0.1], 0.32, 0.35
        armp, arm, a2 = [-0.9, 1.3], 0.3, 0.25
    elif pose == 'shrug':
        arm, a2, armp, roll_x = 0.75, 0.75, [-0.35, -0.35], 0.08 * math.sin(T * 3)
        legr = [0.06, 0.06]
    elif pose == 'facepalm':
        a2, armp[1], lean = 0.55, 2.35, 0.18
    elif pose == 'knock':                                    # right fist up at a door, strikes driven by KNOCK
        arm, a2, armp[1], lean = 0.08, 0.02, 1.75 - 0.35 * KNOCK, 0.05 + 0.03 * KNOCK
    elif pose == 'hug':                                      # both arms forward around someone
        arm, a2, armp, lean = -0.2, -0.2, [1.35, 1.35], 0.12
    elif pose == 'dance':                                    # stiff R6 dance: knee pops and arm swings
        k = math.sin(T * 7.5 + ph0)
        legp = [max(0, k) * -1.1, max(0, -k) * -1.1]
        armp = [k * 1.1, -k * 1.1]; arm, a2 = 0.35, 0.35
        twist, jump = 0.25 * k, max(jump, 0.06 * abs(k))
    bounce = 0.05 * abs(math.sin(walk)) * swing
    sc.push((pos[0], pos[1] + jump * s + bounce * s, pos[2]), rotm(yaw, 0, 0), s)
    A = {}
    shoe = shoes or vc.shade(pants, 0.7)
    for i_, (side, ph) in enumerate(((-1, 0.0), (1, math.pi))):                         # legs (hip pivot)
        a = math.sin(walk + ph) * 0.85 * swing + (1.45 if sit else 0) + legp[i_]
        a += (0.3 * jump if jump else 0) * (1 if side < 0 else -0.6)
        sc.push((side * u, 4 * u, 0), rotm(0, a, side * legr[i_]), 1.0)
        rbox(sc, (0, -2 * u, 0), (1.98 * u, 4 * u, 1.98 * u), pants, 0.014)
        if shoes:
            rbox(sc, (0, -3.8 * u, -0.004), (2.0 * u, 0.42 * u, 2.02 * u), shoe, 0.012)
        sc.pop()
    top = jacket or shirt
    sway_roll = 0.045 * math.sin(T * 1.05 + ph0 * 1.3) * idle + roll_x
    sway_yaw = 0.09 * math.sin(T * 0.6 + ph0) * idle + 0.12 * tg * math.sin(T * 2.1 + ph0) + twist
    lean_ = 0.012 * breath * idle + 0.1 * swing + 0.05 * tg + lean
    sc.push((0, 4 * u + 0.012 * breath * idle, 0), rotm(sway_yaw, lean_, sway_roll), 1.0)
    sc.push((0, -4 * u, 0), None, 1.0)
    rbox(sc, (0, 6 * u, 0), (4 * u, 4 * u, 2 * u), top, 0.016)                            # torso
    if jacket:
        rbox(sc, (0, 6.05 * u, -u - 0.003), (1.5 * u, 3.8 * u, 0.012), shirt, 0.004)
        if stripes:
            for k in range(4):
                rbox(sc, (0, 4.9 * u + k * 0.85 * u, -u - 0.01), (1.5 * u, 0.32 * u, 0.01), stripes, 0.002)
    elif stripes:
        for k in range(4):
            rbox(sc, (0, 4.6 * u + k * 0.95 * u, 0), (4.1 * u, 0.38 * u, 2.1 * u), stripes, 0.012)
    for i_, (side, a, ph) in enumerate(((-1, arm, math.pi), (1, a2, 0.0))):            # arms (shoulder pivot)
        pitch = hold * 1.5 + math.sin(walk + ph) * 1.0 * swing + (0.4 if sit else 0) + armp[i_]
        pitch += 0.07 * math.sin(T * 1.3 + ph0 + side) * idle
        a = a + 0.04 * (1 + breath) * idle
        if side == 1 and tg > 0.05 and hold < 0.3 and not pose:
            pitch += 0.75 * tg * (0.55 + 0.45 * math.sin(T * 4.3 + ph0)); a = a + 0.25 * tg
        elif side == -1 and tg > 0.05 and hold < 0.3 and not pose:
            pitch += 0.25 * tg * (0.5 + 0.5 * math.sin(T * 3.1 + ph0 + 1.0))
        if a > 1.9:
            a = 1.9 + (a - 1.9) * 0.35
        sc.push((side * 3 * u, 7.6 * u, 0), rotm(0, pitch, side * (a + 0.03)), 1.0)
        sleeve = 1.7 * u
        rbox(sc, (0, 0.4 * u - sleeve / 2, 0), (1.98 * u, sleeve, 1.98 * u), top, 0.014)
        if stripes and not jacket:
            rbox(sc, (0, 0.4 * u - sleeve * 0.55, 0), (2.08 * u, 0.36 * u, 2.08 * u), stripes, 0.01)
        rest = 4 * u - sleeve
        rbox(sc, (0, 0.4 * u - sleeve - rest / 2 + 0.006, 0), (1.94 * u, rest + 0.012, 1.94 * u), skin, 0.014)
        A['hand%d' % side] = sc._w((0, -3.4 * u, 0))
        if prop and side == 1:
            sc.push((0, -0.42, 0), None, 1.0); vc._prop(sc, prop); sc.pop()
        sc.pop()
    r = 0.25
    hy, hh = 8 * u + 0.27, 0.255
    nod = 0.1 * tg * (0.6 + 0.4 * math.sin(T * 6.0 + ph0)) - 0.03 + 0.03 * math.sin(T * 0.8 + ph0) * idle
    turn = 0.22 * math.sin(T * 0.45 + ph0 * 2.1) * idle + 0.18 * look[0]
    tilt = 0.07 * math.sin(T * 0.75 + ph0 * 1.7) * idle + 0.05 * tg * math.sin(T * 2.7 + ph0)
    if pose == 'facepalm':
        nod += 0.35
    sc.push((0, 8 * u, 0), rotm(turn, nod, tilt), 1.0)
    hy0 = hy - 8 * u
    mesh(sc, 'head_cyl', (0, hy0, 0), (2 * r, 2 * hh / 0.92, 2 * r), skin)            # rounded-cylinder head (Blender mesh)
    brow = hair_col if hair_col not in ('#e8e6e3', '#e9e7e3', '#ffffff') else '#7a7a7a'
    face(sc, hy0, r, mood, talk, look, lid, brow_col=INK)
    sc.push((0, hy0 + 0.02, 0), None, 1.0)
    headwear(sc, 0.25, hat, hair, hair_col, hat_col, glasses)
    sc.pop()
    sc.pop()
    A['head'] = sc._w((0, hy, 0))
    A['top'] = sc._w((0, hy + 0.62, 0))
    sc.pop(); sc.pop()
    sc.pop()
    return A


# ------------------------------------------------------------------ Blender-modelled animal meshes
def _subsurf(name, bm, levels=2):
    """turn a bmesh cage into a smooth Subdivision-Surface mesh (applied)."""
    me = bpy.data.meshes.new(name + '_cage'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name + '_tmp', me)
    bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new('ss', 'SUBSURF'); md.levels = levels; md.render_levels = levels
    dg = bpy.context.evaluated_depsgraph_get()
    out = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    out.name = name
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    return out


def _cage_box(bm, sx, sy, sz, c=(0, 0, 0)):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']:
        v.co = Vector((c[0] + v.co.x * sx, c[1] + v.co.y * sy, c[2] + v.co.z * sz))
    return r['verts']


def _extrude_face(bm, pick, vec, scale=1.0):
    """extrude the face whose centre best matches pick(center) along vec, scaling the new face."""
    bm.faces.ensure_lookup_table()
    f = max(bm.faces, key=lambda f: pick(f.calc_center_median()))
    r = bmesh.ops.extrude_discrete_faces(bm, faces=[f])
    nf = r['faces'][0]
    c = nf.calc_center_median()
    for v in nf.verts:
        v.co = c + (v.co - c) * scale + Vector(vec)
    return nf


# Blender coordinates inside builders: x right, y = depth (toward -y is the FRONT/camera side), z up.
def _a_body_loaf(name):
    bm = bmesh.new(); _cage_box(bm, 1.0, 1.0, 0.8)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=1, use_grid_fill=True)
    return _subsurf(name, bm, 2)


def _a_head_snout(name, snout=0.55, sw=0.6):
    bm = bmesh.new(); _cage_box(bm, 1.0, 0.9, 0.9)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=1, use_grid_fill=True)
    bm.faces.ensure_lookup_table()
    # pick the lower-middle front face and pull a snout out of it
    _extrude_face(bm, lambda c: -c.y * 3 - abs(c.x) * 4 - abs(c.z + 0.2) * 3, (0, -snout, -0.05), sw)
    return _subsurf(name, bm, 2)


def _a_head_round(name):
    bm = bmesh.new(); _cage_box(bm, 1.0, 0.9, 0.85)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=1, use_grid_fill=True)
    return _subsurf(name, bm, 2)


def _a_ear_flop(name):
    bm = bmesh.new(); _cage_box(bm, 0.5, 0.18, 1.0)
    return _subsurf(name, bm, 2)


def _a_ear_point(name):
    bm = bmesh.new(); vs = _cage_box(bm, 1.0, 0.35, 0.6)
    for v in vs:
        if v.co.z > 0:
            v.co.x *= 0.15; v.co.y *= 0.5; v.co.z += 0.35
    return _subsurf(name, bm, 2)


def _a_beak(name):
    bm = bmesh.new(); vs = _cage_box(bm, 1.0, 1.0, 0.6)
    for v in vs:
        if v.co.y < 0:
            v.co.x *= 0.3; v.co.z *= 0.4; v.co.y -= 0.4
    return _subsurf(name, bm, 2)


def _a_wing(name):
    bm = bmesh.new(); vs = _cage_box(bm, 0.25, 1.0, 0.7)
    for v in vs:
        if v.co.y > 0:
            v.co.z *= 0.4; v.co.z -= 0.15
    return _subsurf(name, bm, 2)


def _a_head_cyl(name):
    """classic avatar head: a rounded cylinder (radius 0.5, height 0.92), smooth Subdivision Surface."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.5, radius2=0.5, depth=0.92)
    for z in (-0.3, 0.3):
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, z),
                               plane_no=(0, 0, 1))
    caps = [f for f in bm.faces if abs(f.normal.z) > 0.9]
    bmesh.ops.inset_individual(bm, faces=caps, thickness=0.2, depth=0.0)
    me = _subsurf(name, bm, 2)
    return me


def _register():
    defs = {
        'head_cyl': lambda: _a_head_cyl('head_cyl'),
        'body_loaf': lambda: _a_body_loaf('body_loaf'),
        'head_dog': lambda: _a_head_snout('head_dog', 0.55, 0.62),
        'head_pig': lambda: _a_head_snout('head_pig', 0.32, 0.7),
        'head_cow': lambda: _a_head_snout('head_cow', 0.45, 0.85),
        'head_round': lambda: _a_head_round('head_round'),
        'ear_flop': lambda: _a_ear_flop('ear_flop'),
        'ear_point': lambda: _a_ear_point('ear_point'),
        'beak': lambda: _a_beak('beak'),
        'wing': lambda: _a_wing('wing'),
    }
    for k, f in defs.items():
        bscene.ASSETS[k] = f


_register()


def _eyes(sc, y, z, gap, r=0.06, look=(0, 0), lid=0.0, col=INK):
    for sx in (-1, 1):
        sc.ell((sx * gap + look[0] * 0.015, y + look[1] * 0.012, z), (r * 0.8, r * (1 - 0.9 * lid) + 0.004, r * 0.45), col, SMOOTH)
        if lid < 0.5:
            sc.ell((sx * gap - r * 0.25, y + r * 0.35, z - r * 0.4), (r * 0.25, r * 0.3, r * 0.12), '#ffffff', SMOOTH)


def quad(sc, pos, s=1.0, yaw=0.0, kind='dog', fur='#c98a4b', belly='#f0d7b2', ear='#7c4f28', talk=0.0, look=(0, 0),
         t=0.0, lid=0.0, walk=0.0, swing=0.0, mood='smile', collar=None, spots=None, nose='#2a1c18', tail_col=None,
         **_):
    """smooth four-legged pet (dog / cat / pig / cow / bunny / raccoon), ~0.75*s tall at the back. Faces -z."""
    T = vc.T
    ph0 = _ph(pos)
    if (T * 0.9 + ph0) % 3.2 < 0.13:
        lid = 1.0
    sc.push(pos, rotm(yaw, 0, 0), s)
    leg_h = {'dog': 0.32, 'cat': 0.3, 'pig': 0.2, 'cow': 0.42, 'bunny': 0.16, 'raccoon': 0.22}.get(kind, 0.3)
    bl = {'pig': 0.62, 'cow': 0.78, 'bunny': 0.5}.get(kind, 0.62)
    bw = {'pig': 0.5, 'cow': 0.52, 'bunny': 0.4, 'raccoon': 0.5}.get(kind, 0.38)
    bh = {'pig': 0.42, 'cow': 0.46, 'bunny': 0.38, 'raccoon': 0.44}.get(kind, 0.34)
    breath = 1 + 0.025 * math.sin(T * 3 + ph0)
    by = leg_h + bh * 0.42
    for k, (lx, lz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        a = math.sin(walk + k * math.pi * (1 if k in (0, 3) else 0) + (math.pi if k in (1, 2) else 0)) * 0.5 * swing
        sc.push((lx * bw * 0.3, leg_h + 0.04, lz * bl * 0.32), rotm(0, a, 0), 1.0)
        sc.cap((0, 0, 0), (0, -leg_h + 0.05, 0), 0.075 if kind != 'cow' else 0.085, fur if kind != 'raccoon' else '#3a3a40', mat=SMOOTH)
        sc.ell((0, -leg_h + 0.04, -0.02), (0.085, 0.05, 0.1), belly if kind in ('dog', 'cat') else vc.shade(fur, 0.75), SMOOTH)
        sc.pop()
    mesh(sc, 'body_loaf', (0, by, 0.0), (bw * breath, bh * breath, bl), fur)
    sc.ell((0, by - bh * 0.18, -0.02), (bw * 0.42, bh * 0.36, bl * 0.42), belly, SMOOTH)
    if spots:
        for k, (x, y, z, r) in enumerate(((0.16, 0.12, 0.1, 0.12), (-0.18, 0.06, -0.12, 0.1), (0.05, 0.18, 0.25, 0.09))):
            sc.ell((x * bw / 0.4, by + y, z), (r, r * 0.6, r), spots, SMOOTH)
    # tail
    tw = 0.5 * math.sin(T * (9 if kind == 'dog' else 2.2) + ph0) * (1.0 if kind == 'dog' else 0.6)
    tc = tail_col or fur
    sc.push((0, by + bh * 0.2, bl * 0.45), rotm(tw, 0, 0), 1.0)
    if kind in ('dog', 'cat', 'raccoon'):
        L = {'dog': 0.32, 'cat': 0.45, 'raccoon': 0.4}[kind]
        sc.cap((0, 0, 0), (0, L * 0.6, L * 0.6), 0.055 if kind != 'raccoon' else 0.09, tc, 0.05, mat=SMOOTH)
        if kind == 'raccoon':
            for k in range(3):
                sc.ell((0, L * (0.15 + 0.17 * k) * 1.0, L * (0.15 + 0.17 * k)), (0.1, 0.05, 0.1), '#2a2a30', SMOOTH)
        if kind == 'cat':
            sc.cap((0, L * 0.6, L * 0.6), (0, L * 1.1, L * 0.5), 0.05, tc, mat=SMOOTH)
    elif kind == 'pig':
        for k in range(4):
            a = k * 1.4
            sc.ell((0.04 * math.cos(a), 0.04 * math.sin(a), 0.03 + 0.02 * k), (0.03, 0.03, 0.03), fur, SMOOTH)
    elif kind in ('bunny', 'cow'):
        sc.ell((0, 0, 0.02), (0.08, 0.08, 0.08), '#ffffff' if kind == 'bunny' else fur, SMOOTH)
    sc.pop()
    # head
    hs = {'pig': 0.52, 'cow': 0.5, 'bunny': 0.44, 'cat': 0.46, 'raccoon': 0.46}.get(kind, 0.46)
    hy = by + bh * 0.55 + hs * 0.25
    hz = -bl * 0.5 - hs * 0.05
    nod = 0.08 * math.sin(T * 1.7 + ph0) + 0.15 * max(0, min(1, talk))
    turn = 0.3 * math.sin(T * 0.5 + ph0) + 0.25 * look[0]
    sc.push((0, hy, hz), rotm(turn, nod + 0.12 * look[1] * -1, 0.06 * math.sin(T * 0.9 + ph0)), 1.0)
    head = {'dog': 'head_dog', 'pig': 'head_pig', 'cow': 'head_cow'}.get(kind, 'head_round')
    mesh(sc, head, (0, 0, 0), (hs, hs, hs), fur)
    fz = -hs * 0.44
    if kind == 'raccoon':
        sc.ell((0, 0.04, fz + 0.02), (hs * 0.42, hs * 0.13, 0.05), '#2a2a30', SMOOTH)          # mask
        sc.ell((0, -0.1, fz - 0.03), (0.09, 0.07, 0.06), '#f4f1ec', SMOOTH)
    if kind in ('dog', 'pig', 'cow'):
        sl = {'dog': 0.25, 'pig': 0.16, 'cow': 0.22}[kind]
        mz = fz - sl * 0.95
        if kind == 'dog':
            sc.ell((0, -0.03, fz - sl * 0.75), (0.1, 0.075, 0.07), nose, SMOOTH)
        elif kind == 'pig':
            sc.cyl((0, -0.04, fz - sl * 0.85), 0.085, 0.03, vc.shade(fur, 0.85), SMOOTH, round_=0.02, R=rotm(0, math.pi / 2, 0))
            for sx in (-1, 1):
                sc.ell((sx * 0.032, -0.04, fz - sl * 0.85 - 0.03), (0.016, 0.022, 0.01), '#6a2a3a', SMOOTH)
        else:
            sc.ell((0, -0.1, fz - sl * 0.75), (0.15, 0.09, 0.08), '#f2b6b6', SMOOTH)
        if talk > 0.05:
            sc.ell((0, -0.13, fz - sl * 0.55), (0.07, 0.03 + 0.05 * talk, 0.05), '#3a1418', SMOOTH)
            sc.ell((0, -0.17 - 0.02 * talk, fz - sl * 0.55), (0.04, 0.02, 0.04), '#e0606e', SMOOTH)
        elif kind == 'dog' and mood == 'smile':
            sc.ell((0, -0.15, fz - sl * 0.5), (0.04, 0.05, 0.03), '#e0606e', SMOOTH)          # tongue
        _eyes(sc, 0.06, fz - 0.015, hs * 0.2, 0.055, look, lid)
    else:
        _eyes(sc, 0.04, fz - 0.01, hs * 0.2, 0.06, look, lid)
        sc.ell((0, -0.04, fz - 0.025), (0.035, 0.025, 0.02), '#f08a9a' if kind != 'raccoon' else INK, SMOOTH)
        if talk > 0.05:
            sc.ell((0, -0.1, fz - 0.015), (0.045, 0.02 + 0.04 * talk, 0.02), '#3a1418', SMOOTH)
        else:
            _arc(sc, 0, -0.085, fz - 0.005, 0.04, 0.012, INK, th=0.01, n=4)
        if kind == 'cat':
            for sx in (-1, 1):
                for k in (-1, 1):
                    sc.cap((sx * 0.07, -0.06 + 0.012 * k, fz - 0.01), (sx * 0.2, -0.05 + 0.03 * k, fz + 0.01), 0.005, '#f4f1ec', mat=SMOOTH)
    # ears
    ew = 0.25 * math.sin(T * 1.3 + ph0)
    for sx in (-1, 1):
        if kind in ('dog', 'cow'):
            sc.push((sx * hs * 0.45, hs * 0.2, 0.0), rotm(0, 0, sx * (0.25 + 0.1 * ew)), 1.0)
            mesh(sc, 'ear_flop', (sx * 0.02, -0.1, 0), (0.22, 0.2, 0.2) if kind == 'dog' else (0.25, 0.12, 0.2), ear)
            sc.pop()
            if kind == 'cow':
                sc.cap((sx * hs * 0.25, hs * 0.38, 0.0), (sx * hs * 0.38, hs * 0.55, 0.0), 0.03, '#f2e6c8', 0.02, mat=SMOOTH)
        elif kind == 'bunny':
            sc.push((sx * 0.08, hs * 0.38, 0.03), rotm(0, -0.15, -sx * (0.12 + 0.06 * ew)), 1.0)
            sc.cap((0, 0, 0), (0, 0.32, 0), 0.055, fur, 0.045, mat=SMOOTH)
            sc.cap((0, 0.03, -0.025), (0, 0.28, -0.025), 0.03, '#f6a8b8', 0.025, mat=SMOOTH)
            sc.pop()
        elif kind == 'pig':
            sc.push((sx * hs * 0.32, hs * 0.38, 0.0), rotm(0, -0.5, sx * 0.5), 1.0)
            mesh(sc, 'ear_point', (0, 0.03, 0), (0.13, 0.13, 0.13), vc.shade(fur, 0.92))
            sc.pop()
        else:
            sc.push((sx * hs * 0.3, hs * 0.38, 0.02), rotm(0, 0, sx * (-0.15 + 0.06 * ew)), 1.0)
            mesh(sc, 'ear_point', (0, 0.04, 0), (0.15, 0.15, 0.15), ear if kind != 'cat' else fur)
            sc.pop()
    sc.pop()
    if collar:
        sc.cyl((0, hy - hs * 0.32, hz + 0.06), hs * 0.36, 0.025, collar, SMOOTH, round_=0.01)
    sc.pop()
    return {'head': sc._w((0, hy, hz)) if False else None}


def dog(sc, pos, s=1.0, yaw=0.0, fur='#c98a4b', belly='#f0d7b2', ear='#7c4f28', talk=0.0, look=(0, 0), t=0.0, lid=0.0,
        walk=0.0, swing=0.0, mood='smile', collar='#e8322b', **kw):
    return quad(sc, pos, s * 1.05, yaw, 'dog', fur, belly, ear, talk, look, t, lid, walk, swing, mood, collar=collar)


def cat(sc, pos, s=1.0, yaw=0.0, fur='#f0a050', stripes='#c0682a', belly='#fbeedd', talk=0.0, look=(0, 0), t=0.0,
        lid=0.0, walk=0.0, swing=0.0, mood='smile', **kw):
    return quad(sc, pos, s, yaw, 'cat', fur, belly, fur, talk, look, t, lid, walk, swing, mood,
                spots=stripes if stripes and stripes != fur else None)


def pig(sc, pos, s=1.0, yaw=0.0, skin='#f4a6b4', talk=0.0, look=(0, 0), t=0.0, mud=True, lid=0.0, mood='smile', **kw):
    return quad(sc, pos, s, yaw, 'pig', skin, vc.shade(skin, 1.08), skin, talk, look, t, lid, 0, 0, mood,
                spots='#8a5a3a' if mud else None)


def cow(sc, pos, s=1.0, yaw=0.0, hide='#f4f1ea', spots='#1e1c20', talk=0.0, look=(0, 0), t=0.0, **kw):
    return quad(sc, pos, s * 1.4, yaw, 'cow', hide, hide, spots, talk, look, t, spots=spots)


def bunny(sc, pos, s=1.0, yaw=0.0, fur='#f2efe8', inner='#f6a8b8', talk=0.0, look=(0, 0), t=0.0, hop=0.0, **kw):
    return quad((sc), (pos[0], pos[1] + 0.25 * abs(math.sin(hop)), pos[2]), s, yaw, 'bunny', fur, '#ffffff', fur,
                talk, look, t)


def raccoon(sc, pos, s=1.0, yaw=0.0, talk=0.0, look=(0, 0), t=0.0, **kw):
    return quad(sc, pos, s, yaw, 'raccoon', '#8a8a92', '#c8c8cc', '#5a5a62', talk, look, t, tail_col='#9a9aa2')


def bird(sc, pos, s=1.0, yaw=0.0, body='#7d8fa8', wing='#5b6b85', chest='#c9a0b8', beak='#f2a83a', talk=0.0,
         look=(0, 0), flap=0.0, t=0.0, **kw):
    T = vc.T; ph0 = _ph(pos)
    sc.push(pos, rotm(yaw, 0, 0), s)
    sc.ell((0, 0.32, 0.02), (0.2, 0.2, 0.26), body, SMOOTH)
    sc.ell((0, 0.28, -0.12), (0.14, 0.14, 0.1), chest, SMOOTH)
    for sx in (-1, 1):
        sc.push((sx * 0.18, 0.38, 0.02), rotm(0, 0, -sx * (0.2 + 1.2 * flap)), 1.0)
        mesh(sc, 'wing', (sx * 0.02, -0.04, 0.05), (0.32, 0.32, 0.32), wing)
        sc.pop()
        sc.cap((sx * 0.07, 0.15, 0.02), (sx * 0.07, 0.0, -0.02), 0.018, beak, mat=SMOOTH)
    sc.push((0, 0.6, -0.1), rotm(0.3 * math.sin(T * 1.9 + ph0) + 0.3 * look[0], 0.15 * math.sin(T * 3.3 + ph0), 0), 1.0)
    sc.ell((0, 0, 0), (0.15, 0.15, 0.15), body, SMOOTH)
    _eyes(sc, 0.03, -0.12, 0.07, 0.035, look)
    mesh(sc, 'beak', (0, -0.02, -0.17), (0.12, 0.12 + 0.05 * talk, 0.12), beak)
    sc.pop()
    sc.ell((0, 0.3, 0.3), (0.12, 0.04, 0.14), wing, SMOOTH, R=rotm(0, -0.4, 0))
    sc.pop()


def duck(sc, pos, s=1.0, yaw=0.0, body='#f7f3e8', bill='#f2932a', talk=0.0, look=(0, 0), **kw):
    bird(sc, pos, s * 1.1, yaw, body=body, wing=vc.shade(body, 0.9), chest=body, beak=bill, talk=talk, look=look)


# ------------------------------------------------------------------ install into the old modules
def install():
    import blocks, r15
    vc.person = person
    for name in ('dog', 'cat', 'pig', 'cow', 'bunny', 'bird', 'duck'):
        setattr(vc, name, globals()[name])
    vc.ANIMALS.update(dog=dog, cat=cat, pig=pig, cow=cow, bunny=bunny, bird=bird, duck=duck)

    def bdog(sc, pos, s=1.0, col='#c98a4b', talk=0.0, mood='smile', look=(0, 0), t=0.0):
        return dog(sc, pos, s * 0.9, 0.0, fur=col, belly=vc.shade(col, 1.25), ear=vc.shade(col, 0.7), talk=talk, look=look)

    def bcat(sc, pos, s=1.0, col='#f4f1ec', talk=0.0, mood='smug', look=(0, 0), lid=0.0, phones=False, t=0.0):
        return cat(sc, pos, s * 0.9, 0.0, fur=col, stripes=None, belly=vc.shade(col, 1.2), talk=talk, look=look, lid=lid)
    blocks.dog, blocks.cat = bdog, bcat
    _fa = vc.from_avatar

    def from_avatar(sc, pos, s=1.0, yaw=0.0, skin='#f5cd30', pose=None, **kw):
        global _POSE
        if skin in ('#ffffff', '#f4f1ec', '#f2f2f2', '#f4f4f2', '#f0c8a0'):
            skin = '#f5cd30'
        if kw.get('shoes') == '#1a1a1a':          # r15.avatar's default: classic R6 legs have no shoes
            kw['shoes'] = None
        _POSE = pose or _POSE
        try:
            return _fa(sc, pos, s, yaw, skin=skin, **kw)
        finally:
            _POSE = None
    vc.from_avatar = from_avatar
    _av = r15.avatar

    def avatar(sc, pos, s=1.0, yaw=0.0, pose=None, **kw):
        global _POSE
        _POSE = pose
        try:
            return _av(sc, pos, s, yaw, **kw)
        finally:
            _POSE = None
    r15.avatar = avatar
    r15.STYLE = 'voxel'
    r15.STYLE = 'voxel'


install()
