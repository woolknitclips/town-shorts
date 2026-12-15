import sys, subprocess, numpy as np, cv2, json
src = sys.argv[1]
W, H = 1920, 1080
def frames():
    p = subprocess.Popen(['ffmpeg','-v','error','-i',src,'-f','rawvideo','-pix_fmt','gray','-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W*H)
        if len(b) < W*H: break
        yield np.frombuffer(b, np.uint8).reshape(H, W)
# pass 1: find flash frame and black frame before it -> viewport bbox
prev = None; bbox = None; fl = None
allf = []
for i, f in enumerate(frames()):
    if bbox is None and prev is not None:
        m = (f > 235) & (prev < 30)
        if m.sum() > 200000:
            ys, xs = np.where(m); bbox = (xs.min(), ys.min(), xs.max(), ys.max()); fl = i
    prev = f
    if bbox is not None:
        x0, y0, x1, y1 = bbox
        allf.append(f[y1-12:y1-3, x0+2:x0+4+20*8+4].copy())
print('flash', fl, 'bbox', bbox, file=sys.stderr)
x0, y0, x1, y1 = bbox
out = []
for k, strip in enumerate(allf):
    yc = 12 - 8   # centre row of cells relative to strip top (cells span y1-12..y1-4)
    row = strip[4:6].mean(0)
    vals = [row[4 + i*8 + 2 - 2: 4 + i*8 + 6 - 2].mean() for i in range(20)]
    if not (vals[0] > 180 and vals[1] < 70):
        out.append(None); continue
    q = 0
    for b in range(18):
        if vals[2+b] > 128: q |= (1 << b)
    out.append(q / 240.0)
json.dump({'flash': fl, 'bbox': [int(v) for v in bbox], 'codes': out}, open(sys.argv[2], 'w'))
v = [c for c in out if c is not None]
print('decoded', len(v), 'of', len(out), 'tmin', min(v), 'tmax', max(v), file=sys.stderr)
