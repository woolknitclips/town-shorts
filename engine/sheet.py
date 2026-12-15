"""Model / reference sheets for the voxel cast: dark charcoal studio, soft contact shadows, bold name at the
top, rounded view labels, a small "3x" badge (layout from the user's reference-sheet prompt).
Usage: python3 sheet.py OUTDIR"""
import math, os, subprocess, sys
import numpy as np, cv2
import cairocffi as cairo
import yarn3d
from yarn3d import Scene, rotm, SMOOTH, PIXEL
import voxcast as vc

yarn3d.RENDERER = 'block'


def render_raw(sc, cam, tgt, fov, rw, rh, spp=2):
    exe = yarn3d.ensure_binary()
    path = '/tmp/sheet_scene.txt'
    with open(path, 'w') as f:
        sc.dump(f, cam, tgt, fov)
    env = dict(os.environ, SPP=str(spp))
    out = subprocess.run([exe, path, str(rw), str(rh)], capture_output=True, env=env, check=True).stdout
    img = np.frombuffer(out[:rw * rh * 3], np.uint8).reshape(rh, rw, 3)
    return img[:, :, ::-1].copy()  # BGR


def studio(sc, w=40):
    sc.box((0, -0.5, 0), (w, 0.5, w), '#2a2a2e', SMOOTH, round_=0.0)        # floor (top at y=0)
    sc.box((0, 10, 6.0), (w, 10, 0.2), '#1d1d21', SMOOTH, round_=0.0)       # backdrop


def vignette(img):
    h, w = img.shape[:2]
    Y, X = np.mgrid[0:h, 0:w]
    d = np.sqrt(((X - w / 2) / (w / 2)) ** 2 + ((Y - h / 2) / (h / 2)) ** 2)
    k = np.clip(1.05 - 0.35 * d ** 2, 0.55, 1)[..., None]
    return (img * k).astype(np.uint8)


def label(img, title, labels, xs, badge='3x'):
    h, w = img.shape[:2]
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    buf = np.ndarray((h, w, 4), np.uint8, surf.get_data())
    buf[:, :, :3] = img; buf[:, :, 3] = 255
    surf.mark_dirty()
    ctx = cairo.Context(surf)
    ctx.select_font_face('Poppins', 0, 1)
    ctx.set_font_size(h * 0.065)
    e = ctx.text_extents(title)
    ctx.move_to((w - e[4]) / 2, h * 0.1); ctx.set_source_rgb(0.95, 0.94, 0.9); ctx.show_text(title)
    ctx.set_font_size(h * 0.028)
    for t, x in zip(labels, xs):
        e = ctx.text_extents(t)
        bw, bh = e[4] + h * 0.04, h * 0.045
        bx, by = x - bw / 2, h * 0.9
        r = bh / 2
        ctx.new_sub_path()
        ctx.arc(bx + bw - r, by + r, r, -math.pi / 2, math.pi / 2); ctx.arc(bx + r, by + r, r, math.pi / 2, 1.5 * math.pi)
        ctx.close_path(); ctx.set_source_rgb(0.22, 0.22, 0.25); ctx.fill()
        ctx.move_to(x - e[4] / 2, by + bh * 0.7); ctx.set_source_rgb(0.85, 0.85, 0.82); ctx.show_text(t)
    if badge:
        ctx.set_font_size(h * 0.035)
        e = ctx.text_extents(badge)
        bx, by, bw, bh = w - h * 0.12, h * 0.04, h * 0.09, h * 0.06
        r = bh / 2
        ctx.new_sub_path()
        ctx.arc(bx + bw - r, by + r, r, -math.pi / 2, math.pi / 2); ctx.arc(bx + r, by + r, r, math.pi / 2, 1.5 * math.pi)
        ctx.close_path(); ctx.set_source_rgb(0.95, 0.75, 0.25); ctx.fill()
        ctx.move_to(bx + (bw - e[4]) / 2, by + bh * 0.7); ctx.set_source_rgb(0.15, 0.12, 0.08); ctx.show_text(badge)
    surf.flush()
    return buf[:, :, :3].copy()


def lineup(build_items, title, out, rw=2400, rh=1000, spacing=1.4, cam_h=1.25, dist=13.0, fov=24, yaw=-0.55,
           scale=1.0):
    """build_items = [(name, fn(sc, pos, yaw)), ...] standing in one row, all turned to a 3/4 hero view."""
    sc = Scene(); studio(sc)
    n = len(build_items)
    xs = [(i - (n - 1) / 2) * spacing for i in range(n)]
    for (nm, fn), x in zip(build_items, xs):
        fn(sc, (x, 0, 0), yaw)
        sc.ell((x, 0.005, 0.05), (0.45 * scale, 0.004, 0.35 * scale), '#141416', SMOOTH)   # contact shadow
    cam = (0, cam_h + 1.0, -dist); tgt = (0, cam_h, 0)
    img = render_raw(sc, cam, tgt, fov, rw, rh)
    img = vignette(img)
    # label x positions in pixels (project)
    th = math.tan(math.radians(fov) / 2)
    pxs = []
    for x in xs:
        d = np.array([x, cam_h, 0]) - np.array(cam)
        fw = np.array(tgt) - np.array(cam); fw /= np.linalg.norm(fw)
        rt = np.cross([0, 1, 0], fw); rt /= np.linalg.norm(rt)
        z = d @ fw
        pxs.append(((d @ rt / z) / (th * rw / rh) + 1) / 2 * rw)
    img = label(img, title, [nm for nm, _ in build_items], pxs, badge=None)
    cv2.imwrite(out, img)


def three_view(fn, title, out, rw=2100, rh=1000, height=2.2, fov=18):
    """Hero (3/4, turned ~40 deg, camera slightly above), front and side views of one model."""
    sc = Scene(); studio(sc)
    gap = height * 1.15
    xs = (-gap, 0, gap)
    for x, yaw in zip(xs, (-0.7, 0.0, -math.pi / 2)):
        fn(sc, (x, 0, 0), yaw)
        sc.ell((x, 0.005, 0.05), (height * 0.25, 0.004, height * 0.2), '#141416', SMOOTH)
    dist = height * 6.5
    cam = (0, height * 0.6 + dist * 0.12, -dist); tgt = (0, height * 0.48, 0)
    img = vignette(render_raw(sc, cam, tgt, fov, rw, rh))
    th = math.tan(math.radians(fov) / 2)
    pxs = []
    for x in xs:
        d = np.array([x, tgt[1], 0]) - np.array(cam)
        fw = np.array(tgt) - np.array(cam); fw /= np.linalg.norm(fw)
        rt = np.cross([0, 1, 0], fw); rt /= np.linalg.norm(rt)
        pxs.append(((d @ rt / (d @ fw)) / (th * rw / rh) + 1) / 2 * rw)
    img = label(img, title, ['hero', 'front', 'side'], pxs)
    cv2.imwrite(out, img)


def P(name):
    return lambda sc, pos, yaw: vc.person(sc, pos, 1.0, yaw, mood='smile', arm=0.12, **vc.CAST[name])


if __name__ == '__main__':
    outdir = sys.argv[1] if len(sys.argv) > 1 else '/tmp/sheets'
    os.makedirs(outdir, exist_ok=True)
    people = [(n.capitalize(), P(n)) for n in vc.CAST]
    lineup(people, 'TOWN SHORTS - TOWNSPEOPLE', f'{outdir}/townspeople.png', spacing=1.25, cam_h=1.15, dist=15, fov=26)
    animals = [('Dog', lambda sc, p, y: vc.dog(sc, p, 1.4, y, t=0.3)),
               ('Cat', lambda sc, p, y: vc.cat(sc, p, 1.4, y, t=0.3)),
               ('Bunny', lambda sc, p, y: vc.bunny(sc, p, 1.5, y)),
               ('Pigeon', lambda sc, p, y: vc.bird(sc, p, 2.2, y, flap=0.0)),
               ('Duck', lambda sc, p, y: vc.duck(sc, p, 2.0, y)),
               ('Pig', lambda sc, p, y: vc.pig(sc, p, 1.3, y)),
               ('Cow', lambda sc, p, y: vc.cow(sc, p, 1.0, y)),
               ('Goldfish', lambda sc, p, y: vc.fishbowl(sc, p, 1.4, t=0.5))]
    lineup(animals, 'TOWN SHORTS - ANIMALS', f'{outdir}/animals.png', spacing=1.55, cam_h=0.75, dist=16, fov=24)
    three_view(P('narrator'), 'THE NARRATOR', f'{outdir}/narrator_sheet.png', height=2.3)
    three_view(lambda sc, p, y: vc.dog(sc, p, 2.2, y, t=0.3), 'BISCUIT THE DOG', f'{outdir}/dog_sheet.png', height=2.0)
    print('ok')
