"""Blender backend for Town Shorts (Roblox-style look).

Takes the same per-frame Scene (yarn3d.Scene primitive list) the old raymarcher used and renders it with Blender's
Workbench engine (fast on CPU, clean plastic shading + soft shadows + cavity), composited over a bright cartoon sky.
Primitives map to pooled Blender objects; meshes are cached per size so rounded edges (bevels) never stretch.
Extra primitive type MESH (4) = an asset mesh built in Blender (animals, props) — see rbxcast.py.

Coordinates: episodes use x right, y up, z away from the camera. Blender is z-up, so (x, y, z) -> (x, z, y).
"""
import math, os, sys, subprocess, tempfile
import numpy as np, cv2
import bpy, bmesh
from mathutils import Matrix, Vector
import cairocffi as cairo

W, H = 1080, 1920
ELL, CAP, BOX, CYL, MESH = 0, 1, 2, 3, 4
P = np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]], float)      # ours <-> blender axis swap (its own inverse)
ASSETS = {}                                                  # name -> builder(bm) for asset meshes (filled by rbxcast)
_mesh_cache = {}
_pool = []
_ready = False
TMP = tempfile.mkdtemp(prefix='bsc_')


def _scene():
    return bpy.context.scene


def init(rw=576, rh=1024):
    global _ready
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = _scene()
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    try:
        sh.studio_light = 'paint.sl'
    except Exception:
        pass
    sh.color_type = 'OBJECT'
    sh.show_shadows = True
    sh.shadow_intensity = 0.42
    sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    sh.cavity_ridge_factor = 0.6
    sh.cavity_valley_factor = 0.9
    sh.curvature_ridge_factor = 0.6
    sh.curvature_valley_factor = 0.6
    sh.show_specular_highlight = True
    sh.show_object_outline = False
    sc.display.light_direction = (0.45, -0.35, 0.82)
    sc.display.shadow_shift = 0.05
    sc.display.shadow_focus = 0.25
    sc.display.render_aa = '8'
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = rw, rh
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.clip_start = 0.05
    cam.data.clip_end = 400
    _pool.clear(); _mesh_cache.clear()
    _ready = True


# ------------------------------------------------------------------ mesh cache
def _rounded_box(hx, hy, hz, r):
    """mesh of a box with half extents (blender axes) and rounded edges of radius r."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 2 * hx, v.co.y * 2 * hy, v.co.z * 2 * hz))
    r = min(r, hx * 0.95, hy * 0.95, hz * 0.95)
    if r > 0.004:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
    m = bpy.data.meshes.new('rb')
    bm.to_mesh(m); bm.free()
    for p in m.polygons:
        p.use_smooth = True
    try:
        m.shade_auto_smooth(angle=0.6)
    except Exception:
        pass
    return m


def _sphere():
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=1.0)
    m = bpy.data.meshes.new('sph'); bm.to_mesh(m); bm.free()
    for p in m.polygons:
        p.use_smooth = True
    return m


def _cylinder(r, hh, rr):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=56, radius1=r, radius2=r, depth=2 * hh)
    if rr > 0.004:
        caps = [e for e in bm.edges if not all(abs(abs(v.co.z) - hh) > 1e-4 for v in e.verts) and
                all(abs(abs(v.co.z) - hh) < 1e-4 for v in e.verts)]
        bmesh.ops.bevel(bm, geom=caps, offset=min(rr, r * 0.9, hh * 0.9), segments=3, affect='EDGES', clamp_overlap=True)
    m = bpy.data.meshes.new('cyl'); bm.to_mesh(m); bm.free()
    for p in m.polygons:
        p.use_smooth = True
    try:
        m.shade_auto_smooth(angle=1.2)
    except Exception:
        pass
    return m


def _capsule(L, r1, r2):
    """capsule along +z from 0 to L (blender), radii r1 at 0 and r2 at L."""
    bm = bmesh.new()
    seg = 20
    bmesh.ops.create_cone(bm, cap_ends=False, segments=seg, radius1=r1, radius2=r2, depth=L)
    bmesh.ops.translate(bm, vec=Vector((0, 0, L / 2)), verts=bm.verts)
    for z, r in ((0.0, r1), (L, r2)):
        s = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=10, radius=r)
        bmesh.ops.translate(bm, vec=Vector((0, 0, z)), verts=s['verts'])
    m = bpy.data.meshes.new('cap'); bm.to_mesh(m); bm.free()
    for p in m.polygons:
        p.use_smooth = True
    return m


def get_mesh(key):
    m = _mesh_cache.get(key)
    if m is not None:
        return m
    kind = key[0]
    if kind == 'box':
        _, hx, hy, hz, r = key; m = _rounded_box(hx, hy, hz, r)
    elif kind == 'sph':
        m = _sphere()
    elif kind == 'cyl':
        _, r, hh, rr = key; m = _cylinder(r, hh, rr)
    elif kind == 'cap':
        _, L, r1, r2 = key; m = _capsule(L, r1, r2)
    elif kind == 'asset':
        m = ASSETS[key[1]]()
        for p in m.polygons:
            p.use_smooth = True
        try:
            m.shade_auto_smooth(angle=0.9)
        except Exception:
            pass
    _mesh_cache[key] = m
    return m


def _q(x, step=0.005):
    return round(float(x) / step) * step


# ------------------------------------------------------------------ frame
def _obj(i):
    while len(_pool) <= i:
        o = bpy.data.objects.new('p%d' % len(_pool), get_mesh(('sph',)))
        _scene().collection.objects.link(o)
        _pool.append(o)
    return _pool[i]


def _mat4(Rb, tb):
    M = Matrix.Identity(4)
    for r in range(3):
        for c in range(3):
            M[r][c] = Rb[r, c]
        M[r][3] = tb[r]
    return M


def _pal(c):
    """Roblox-bright palette pass: lift dark grass greens and slightly boost saturation."""
    r, g, b = c
    if g > r * 1.35 and g > b * 1.35 and g < 0.62:
        k = 0.62 / max(g, 1e-3); r, g, b = r * k * 0.9, 0.62, b * k * 0.85
    m = (r + g + b) / 3
    return [min(1.0, max(0.0, m + (v - m) * 1.12)) for v in (r, g, b)]


def _lin(c):
    c = _pal(c)
    return [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]


def set_frame(sc, cam, target, fov):
    n = 0
    for prim in sc.p:
        t, m, col, fr, a, b, r, R = prim
        R = np.asarray(R, float)
        a = np.asarray(a, float)
        if t == BOX:
            hx, hy, hz = (max(0.004, _q(v)) for v in r)
            rr = 0.0 if m == 12 else (r[0] if isinstance(r, tuple) else 0.0)
            rnd = float(b[0]) if m != 12 else 0.0
            if m == 12:                       # PIXEL voxels: crisp but a tiny bevel so they read as plastic parts
                rnd = min(0.012, 0.25 * min(hx, hy, hz))
            # ours -> blender: half extents (x, y, z) become (x, z, y)
            key = ('box', hx, hz, hy, _q(min(rnd, 0.3), 0.004))
            mesh = get_mesh(key)
            Rb = P @ R @ P
            S = np.eye(3)
        elif t == ELL:
            mesh = get_mesh(('sph',))
            Rb = P @ R @ P
            S = np.diag([r[0], r[2], r[1]])
        elif t == CYL:
            rr_, hh = _q(r[0]), _q(r[1])
            mesh = get_mesh(('cyl', max(rr_, 0.004), max(hh, 0.004), _q(float(b[0]), 0.004)))
            # our cylinder axis is local y; blender cylinder axis is z -> P maps y<->z
            Rb = P @ R @ P
            S = np.eye(3)
        elif t == CAP:
            pa, pb = np.asarray(a, float), np.asarray(b, float)
            d = pb - pa; L = float(np.linalg.norm(d))
            if L < 1e-5:
                mesh = get_mesh(('sph',)); Rb = np.eye(3); S = np.eye(3) * r[0]
            else:
                mesh = get_mesh(('cap', _q(L), max(0.003, _q(r[0], 0.002)), max(0.003, _q(r[1], 0.002))))
                db = P @ (d / L)
                zv = db; ref = np.array([1.0, 0, 0]) if abs(zv[0]) < 0.9 else np.array([0, 1.0, 0])
                xv = np.cross(ref, zv); xv /= np.linalg.norm(xv); yv = np.cross(zv, xv)
                Rb = np.stack([xv, yv, zv], axis=1); S = np.eye(3)
        elif t == MESH:
            mesh = get_mesh(('asset', m))
            Rb = P @ R @ P
            S = np.diag([r[0], r[2], r[1]])
        else:
            continue
        o = _obj(n); n += 1
        if o.data is not mesh:
            o.data = mesh
        o.matrix_world = _mat4(Rb @ S, P @ a)
        o.color = (*_lin(col), 1.0)
        o.hide_render = False
    for o in _pool[n:]:
        if not o.hide_render:
            o.hide_render = True
    camo = _scene().camera
    c = P @ np.asarray(cam, float); g = P @ np.asarray(target, float)
    d = Vector(g - c)
    camo.location = Vector(c)
    camo.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    camo.data.angle_y = math.radians(fov)


# ------------------------------------------------------------------ sky
_sky_cache = {}


def sky(w, h, seed=1):
    """bright cartoon sky (deep blue top -> pale horizon) with soft puffy clouds, like a Roblox default sky."""
    k = (w, h, seed)
    if k in _sky_cache:
        return _sky_cache[k]
    y = np.linspace(0, 1, h)[:, None]
    top, bot = np.array([235, 160, 70], float), np.array([250, 225, 190], float)    # BGR
    img = (top * (1 - y) + bot * y)[:, None, :].repeat(w, 1)
    img = np.ascontiguousarray(img.reshape(h, w, 3))
    rng = np.random.default_rng(seed)
    cl = np.zeros((h, w), np.float32)
    for _ in range(9):
        cx, cy = rng.uniform(0, w), rng.uniform(0.05, 0.5) * h
        for _ in range(7):
            r = rng.uniform(0.04, 0.09) * w
            cv2.circle(cl, (int(cx + rng.uniform(-1, 1) * w * 0.1), int(cy + rng.uniform(-0.4, 0.4) * r)), int(r), 1.0, -1)
    cl = cv2.GaussianBlur(cl, (0, 0), w * 0.012)
    img = img * (1 - cl[..., None] * 0.85) + 255 * cl[..., None] * 0.85
    _sky_cache[k] = img
    return img


def render_frame(sc, cam, target, fov, rw, rh, seed=1):
    set_frame(sc, cam, target, fov)
    f = os.path.join(TMP, 'f.png')
    s = _scene(); s.render.filepath = f
    bpy.ops.render.render(write_still=True)
    im = cv2.imread(f, cv2.IMREAD_UNCHANGED)
    a = im[:, :, 3:4].astype(np.float32) / 255
    fg = im[:, :, :3].astype(np.float32)
    fg = 255 * (fg / 255) ** 0.86                                   # brighter Roblox-style plastic
    m = fg.mean(axis=2, keepdims=True); fg = m + (fg - m) * 1.12
    out = fg * a + sky(rw, rh, seed) * (1 - a)
    return np.clip(out, 0, 255).astype(np.uint8)


class _Quiet:
    """silence Blender's per-render stdout chatter."""
    def __enter__(self):
        sys.stdout.flush(); self.fd = os.dup(1); nul = os.open(os.devnull, os.O_WRONLY); os.dup2(nul, 1); os.close(nul)

    def __exit__(self, *a):
        sys.stdout.flush(); os.dup2(self.fd, 1); os.close(self.fd)


BLOOM = True


def render_scene(path, dur, build_fn, cap_fn=None, rw=576, rh=1024, fps=30, times=None, sky_seed=1):
    """same contract as yarn3d.render_scene: build_fn(t) -> (Scene, cam, target, fov)."""
    if not _ready or _scene().render.resolution_x != rw or _scene().render.resolution_y != rh:
        init(rw, rh)
    times = times if times is not None else [i / fps for i in range(int(round(dur * fps)))]
    enc = None
    tmp = path[:-4] + '.tmp.mp4'
    if path.endswith('.mp4'):
        enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}',
                                '-r', str(fps), '-i', '-', '-vf', 'fps=30,format=yuv420p', '-c:v', 'libx264', '-crf', '19',
                                '-preset', 'veryfast', tmp], stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    stills = []
    for t in times:
        sc, cam, tgt, fov = build_fn(t)
        with _Quiet():
            img = render_frame(sc, cam, tgt, fov, rw, rh, sky_seed)
        img = cv2.resize(img, (W, H), interpolation=cv2.INTER_CUBIC)
        if BLOOM:
            sm = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
            br = cv2.GaussianBlur(cv2.subtract(sm, np.full_like(sm, 230)), (0, 0), 9)
            img = cv2.add(img, cv2.resize(cv2.multiply(br, np.full_like(br, 2)), (W, H), interpolation=cv2.INTER_LINEAR))
        buf[:, :, :3] = img; buf[:, :, 3] = 255
        surf.mark_dirty()
        if cap_fn:
            ctx = cairo.Context(surf); cap_fn(ctx, t)
        surf.flush()
        if enc:
            enc.stdin.write(buf.tobytes())
        else:
            stills.append(buf[:, :, :3].copy())
    if enc:
        enc.stdin.close(); enc.wait(); assert enc.returncode == 0
        os.replace(tmp, path)
    return stills
