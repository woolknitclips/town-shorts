// Yarn-craft SDF raymarcher. Reads scene frames from a file, writes raw RGB24 frames to stdout.
// usage: yarn scene.txt W H
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>

typedef struct { float x, y, z; } v3;
static inline v3 V(float x, float y, float z) { v3 r = {x, y, z}; return r; }
static inline v3 add(v3 a, v3 b) { return V(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline v3 sub(v3 a, v3 b) { return V(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline v3 mul(v3 a, float s) { return V(a.x * s, a.y * s, a.z * s); }
static inline v3 vm(v3 a, v3 b) { return V(a.x * b.x, a.y * b.y, a.z * b.z); }
static inline float dot(v3 a, v3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline float len(v3 a) { return sqrtf(dot(a, a)); }
static inline v3 nrm(v3 a) { return mul(a, 1.0f / (len(a) + 1e-9f)); }
static inline v3 cross(v3 a, v3 b) { return V(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static inline float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float mixf(float a, float b, float t) { return a + (b - a) * t; }

enum { ELL = 0, CAP = 1, BOX = 2, CYL = 3 };
enum { WRAP = 0, KNIT = 1, FELT = 2, PLASTIC = 3, SPIRAL = 4, FLAT = 5, GRASS = 6, SMOOTH = 7, EMIT = 8, STRIPE = 9, DENIM = 10, HAIR = 11, PIXEL = 12 };

typedef struct {
    int type, mat;
    v3 col, srgb, acc;
    int hasacc;
    float freq;
    v3 a, b, r;
    float R[9];          // local->world columns: R[0..2]=X axis, [3..5]=Y, [6..8]=Z
    v3 bc; float br;     // bounding sphere
} Prim;

#define MAXP 2500
static Prim P[MAXP];
static int NP;

static inline v3 toLocal(const Prim *p, v3 w) {
    v3 d = sub(w, p->a);
    return V(d.x * p->R[0] + d.y * p->R[1] + d.z * p->R[2],
             d.x * p->R[3] + d.y * p->R[4] + d.z * p->R[5],
             d.x * p->R[6] + d.y * p->R[7] + d.z * p->R[8]);
}
static inline v3 axisW(const Prim *p, int k) { return V(p->R[k * 3], p->R[k * 3 + 1], p->R[k * 3 + 2]); }

static float sdPrim(const Prim *p, v3 w) {
    if (p->type == CAP) {
        // round cone (iq)
        v3 a = p->a, b = p->b; float r1 = p->r.x, r2 = p->r.y;
        v3 ba = sub(b, a); float l2 = dot(ba, ba), rr = r1 - r2, a2 = l2 - rr * rr, il2 = 1.0f / l2;
        v3 pa = sub(w, a); float y = dot(pa, ba), z = y - l2;
        v3 xv = sub(mul(pa, l2), mul(ba, y)); float x2 = dot(xv, xv), y2 = y * y * l2, z2 = z * z * l2;
        float k = (rr > 0 ? 1 : -1) * rr * rr * x2;
        if ((z > 0 ? 1 : -1) * a2 * z2 > k) return sqrtf(x2 + z2) * il2 - r2;
        if ((y > 0 ? 1 : -1) * a2 * y2 < k) return sqrtf(x2 + y2) * il2 - r1;
        return (sqrtf(x2 * a2 * il2) + y * rr) * il2 - r1;
    }
    v3 q = toLocal(p, w);
    if (p->type == ELL) {
        v3 r = p->r;
        float k0 = len(V(q.x / r.x, q.y / r.y, q.z / r.z));
        float k1 = len(V(q.x / (r.x * r.x), q.y / (r.y * r.y), q.z / (r.z * r.z)));
        return k0 * (k0 - 1.0f) / (k1 + 1e-9f);
    }
    if (p->type == CYL) {
        float rr = p->b.x;
        float dx = sqrtf(q.x * q.x + q.z * q.z) - p->r.x + rr, dy = fabsf(q.y) - p->r.y + rr;
        return fminf(fmaxf(dx, dy), 0.0f) + sqrtf(fmaxf(dx, 0) * fmaxf(dx, 0) + fmaxf(dy, 0) * fmaxf(dy, 0)) - rr;
    }
    // BOX
    float rr = p->b.x;
    v3 d = V(fabsf(q.x) - p->r.x + rr, fabsf(q.y) - p->r.y + rr, fabsf(q.z) - p->r.z + rr);
    v3 m = V(fmaxf(d.x, 0), fmaxf(d.y, 0), fmaxf(d.z, 0));
    return len(m) + fminf(fmaxf(d.x, fmaxf(d.y, d.z)), 0.0f) - rr;
}

static float scene(v3 w, const int *cand, int nc, int *id) {
    float best = 1e9f; int bi = -1;
    for (int i = 0; i < nc; i++) {
        float d = sdPrim(&P[cand[i]], w);
        if (d < best) { best = d; bi = cand[i]; }
    }
    if (id) *id = bi;
    return best;
}

static int gather(v3 ro, v3 rd, float maxt, int *cand) {
    int n = 0;
    for (int i = 0; i < NP; i++) {
        v3 oc = sub(P[i].bc, ro);
        float t = dot(oc, rd);
        float r = P[i].br * 1.02f + 0.02f;
        if (t < -r || t > maxt + r) continue;
        float d2 = dot(oc, oc) - t * t;
        if (d2 > r * r) continue;
        cand[n++] = i;
    }
    return n;
}

static inline float hash3(v3 p) {
    float h = sinf(dot(p, V(127.1f, 311.7f, 74.7f))) * 43758.5453f;
    return h - floorf(h);
}

// light
static v3 LDIR, LCOL, AMB;
static int GW_, GH_;

static float softshadow(v3 ro, v3 rd) {
    static __thread int cand[MAXP];
    int nc = gather(ro, rd, 20.0f, cand);
    float res = 1.0f, t = 0.02f;
    for (int i = 0; i < 56 && t < 20.0f; i++) {
        float h = scene(add(ro, mul(rd, t)), cand, nc, NULL);
        res = fminf(res, 28.0f * h / t);
        if (res < 0.02f) return 0.0f;
        t += clampf(h, 0.02f, 0.5f);
    }
    return clampf(res, 0, 1);
}

static v3 SKYTOP, SKYHOR; static float FOG = 0.002f;
static float vnoise(float x, float y) {
    float ix = floorf(x), iy = floorf(y), fx = x - ix, fy = y - iy;
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
    float a = hash3(V(ix, iy, 0)), b = hash3(V(ix + 1, iy, 0)), c = hash3(V(ix, iy + 1, 0)), d = hash3(V(ix + 1, iy + 1, 0));
    return mixf(mixf(a, b, fx), mixf(c, d, fx), fy);
}
static v3 sky(v3 rd) {
    float h = clampf(rd.y * 1.6f + 0.15f, 0, 1);
    v3 c = add(mul(SKYHOR, 1 - h), mul(SKYTOP, h));
    if (rd.y > 0.02f) {
        float u = rd.x / rd.y * 1.2f, v = rd.z / rd.y * 1.2f;
        float n = 0.5f * vnoise(u, v) + 0.25f * vnoise(u * 2.1f, v * 2.1f) + 0.125f * vnoise(u * 4.3f, v * 4.3f);
        float cl = clampf((n - 0.42f) * 3.0f, 0, 1) * clampf(rd.y * 4.0f, 0, 1);
        c = add(mul(c, 1 - cl * 0.85f), mul(V(1.0f, 1.0f, 1.0f), cl * 0.85f * (0.85f + 0.3f * vnoise(u * 3, v * 3))));
    }
    float sd = clampf(dot(rd, LDIR), 0, 1);
    c = add(c, mul(V(1.0f, 0.9f, 0.7f), powf(sd, 300.0f) * 6.0f + powf(sd, 12.0f) * 0.25f));
    return c;
}
static v3 background(float sx, float sy) {
    // blue fabric curtain with vertical folds
    float f = 0.72f + 0.18f * sinf(sx * 23.0f) + 0.07f * sinf(sx * 57.0f + 1.3f) + 0.03f * sinf(sy * 400.0f);
    v3 c = V(0.13f, 0.42f, 0.88f);
    float g = 0.85f + 0.25f * sy;
    return mul(c, f * g);
}

static inline float hashi(int a, int b, int c) {
    unsigned int h = (unsigned)a * 374761393u + (unsigned)b * 668265263u + (unsigned)c * 2147483647u;
    h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16;
    return (h & 0xffffff) / 16777216.0f;
}
/* Blockbench-style 5-shade ramp: cool darker shadows -> warm lighter highlights (sRGB in, linear out) */
static v3 ramp5(v3 b, int idx) {
    float k = -1.0f + 0.5f * idx;
    v3 c;
    if (k < 0) {
        float t = -k;
        c = mul(b, 1 - 0.45f * t);
        float m = (c.x + c.y + c.z) / 3.0f;
        v3 cool = V(m * 0.78f, m * 0.84f, m * 1.30f);
        c = add(mul(c, 1 - 0.2f * t), mul(cool, 0.2f * t));
    } else {
        c = add(b, mul(sub(V(1.0f, 0.98f, 0.93f), b), 0.34f * k));
    }
    c = V(clampf(c.x, 0, 1), clampf(c.y, 0, 1), clampf(c.z, 0, 1));
    return V(powf(c.x, 2.2f), powf(c.y, 2.2f), powf(c.z, 2.2f));
}
/* pattern offsets copied from the voxel kit: 0 plain 1 fur 2 feather 3 scale 4 plank 5 brick
   6 stripe(acc) 7 metal 8 band(acc) 9 spots(acc) 10 ribs 11 tiles */
static float pix_pattern(int pat, int I, int J, int W, int H, int seed, int *acc) {
    float off = 0; *acc = 0;
    if (pat == 1) {
        if (I % 3 == 0 && (J + I * 2) % 5 < 3) off -= 1.0f;
        if (I % 3 == 1 && (J + I) % 5 == 0) off += 1.0f;
    } else if (pat == 2) {
        int row = J / 7, jj = J % 7, ii = (I + (row % 2) * 2) % 5;
        if (jj == 0 && (ii == 0 || ii == 4)) off -= 1.8f;
        if (jj == 1 && ii == 0) off -= 1.3f;
        if (ii == 0 && jj >= 2) off -= 0.75f;
        if (jj == 6) off -= 0.6f;
        if (ii == 2 && jj >= 1 && jj <= 4) off += 0.6f;
        if (jj == 1 && ii == 3) off += 1.0f;
    } else if (pat == 3) {
        int row = J / 4, ii = (I + (row % 2) * 3) % 6, jj = J % 4;
        if (jj == 0 && ii >= 1 && ii <= 4) off -= 1.1f;
        if (jj == 1 && (ii == 0 || ii == 5)) off -= 1.0f;
        if (jj == 3 && (ii == 2 || ii == 3)) off += 0.9f;
    } else if (pat == 4) {
        if (I % 5 == 0) off -= 1.3f;
        if ((J * 7 + I / 5 * 3) % 11 == 0) off -= 0.7f;
    } else if (pat == 5) {
        int row = J / 4, ii = (I + (row % 2) * 4) % 8;
        if (J % 4 == 0 || ii == 0) off -= 1.6f;
        if (J % 4 == 3 && ii == 1) off += 0.8f;
    } else if (pat == 6) {
        *acc = (J % 4) < 2;
    } else if (pat == 7) {
        if ((I + J) % 9 == 0) off += 0.9f;
        if ((I + J) % 9 == 1) off += 0.5f;
        if (hashi(I, J, seed + 7) < 0.02f) off += 1.4f;
        if ((I == 1 || I == W - 2) && (J == 1 || J == H - 2) && W > 5 && H > 5) off += 2.2f;
    } else if (pat == 8) {
        *acc = (J % 6) < 2; if (J % 6 == 1) off += 0.8f;
    } else if (pat == 9) {
        float c = hashi(I / 4, J / 4, seed) * 0.6f + hashi((I + 2) / 4, (J + 1) / 4, seed + 3) * 0.4f;
        *acc = c > 0.62f;
    } else if (pat == 10) {
        if (I % 4 == 0) off -= 1.3f;
        if (I % 4 == 1) off += 0.6f;
    } else if (pat == 11) {
        int ii = I % 4, jj = J % 5;
        if (ii == 0) off -= 1.7f; if (ii == 1) off += 0.7f; if (ii == 3) off -= 0.5f;
        if (jj == 0) off -= 1.0f; if (jj == 1 && ii == 1) off += 0.6f;
    }
    return off;
}
static v3 pixel_paint(const Prim *pr, int pid, v3 q) {
    float ppm = pr->freq;
    int pat = (int)(pr->b.y + 0.5f);
    float u, v, ru, rv; int face; int top = 0;
    if (pr->type == BOX) {
        float ax = fabsf(q.x) / pr->r.x, ay = fabsf(q.y) / pr->r.y, az = fabsf(q.z) / pr->r.z;
        if (ax >= ay && ax >= az) { u = q.z; v = q.y; ru = pr->r.z; rv = pr->r.y; face = q.x > 0 ? 0 : 1; }
        else if (az >= ay) { u = q.x; v = q.y; ru = pr->r.x; rv = pr->r.y; face = q.z > 0 ? 2 : 3; }
        else { u = q.x; v = q.z; ru = pr->r.x; rv = pr->r.z; face = q.y > 0 ? 4 : 5; top = q.y > 0 ? 1 : -1; }
    } else {
        u = q.x + q.z; v = q.y; ru = rv = 10.0f; face = 6;
    }
    int Nu = (int)fmaxf(1.0f, roundf(2 * ru * ppm)), Nv = (int)fmaxf(1.0f, roundf(2 * rv * ppm));
    int iu = (int)floorf((u + ru) * ppm), iv = (int)floorf((v + rv) * ppm);
    if (iu < 0) iu = 0; if (iv < 0) iv = 0; if (iu >= Nu) iu = Nu - 1; if (iv >= Nv) iv = Nv - 1;
    float calm = (pat == 12) ? 0.12f : ((pat == 1 || pat == 2 || pat == 3 || pat == 7 || pat == 11) ? 0.45f : 1.0f);
    int seed = pid * 13 + face;
    float co = hashi(iu / 3, iv / 3, seed);
    float sh = 2.0f + (co - 0.5f) * 0.9f * calm + (hashi(iu, iv, seed + 101) - 0.5f) * 0.55f * calm;
    int acc = 0;
    sh += pix_pattern(pat, iu, iv, Nu, Nv, seed, &acc);
    if (pr->type == BOX && Nu >= 3 && Nv >= 3) {
        if (top == 0) {
            if (iv == Nv - 1) sh += 1.4f; else if (iv == 0) sh -= 1.8f; else if (iu == 0 || iu == Nu - 1) sh -= 1.2f;
        } else if (top > 0) {
            if (iu == 0 || iu == Nu - 1 || iv == 0 || iv == Nv - 1) sh += 1.0f;
        } else {
            sh -= 1.0f;
        }
    }
    int idx = (int)rintf(sh); if (idx < 0) idx = 0; if (idx > 4) idx = 4;
    if (acc && pr->hasacc) { int i2 = idx + 1 > 4 ? 4 : idx + 1; return ramp5(pr->acc, i2); }
    return ramp5(pr->srgb, idx);
}

static v3 shade(v3 ro, v3 rd, float sx, float sy) {
    int cand[MAXP];
    int nc = gather(ro, rd, 80.0f, cand);
    if (nc == 0) return sky(rd);
    float t = 0.05f; int id = -1; int hit = 0;
    for (int i = 0; i < 200; i++) {
        v3 p = add(ro, mul(rd, t));
        float d = scene(p, cand, nc, &id);
        if (d < 0.0008f * t) { hit = 1; break; }
        t += d * 0.9f;
        if (t > 80.0f) break;
    }
    if (!hit) return sky(rd);
    v3 p = add(ro, mul(rd, t));
    const Prim *pr = &P[id];
    // normal (tetrahedron) using the hit prim + neighbours
    const float e = 0.0015f * fmaxf(1.0f, t * 0.3f);
    v3 k1 = V(1, -1, -1), k2 = V(-1, -1, 1), k3 = V(-1, 1, -1), k4 = V(1, 1, 1);
    v3 n = add(add(mul(k1, scene(add(p, mul(k1, e)), cand, nc, NULL)), mul(k2, scene(add(p, mul(k2, e)), cand, nc, NULL))),
               add(mul(k3, scene(add(p, mul(k3, e)), cand, nc, NULL)), mul(k4, scene(add(p, mul(k4, e)), cand, nc, NULL))));
    n = nrm(n);

    v3 base = pr->col;
    float bright = 1.0f, spec = 0.0f, fuzz = 0.18f;
    v3 q = (pr->type == CAP) ? sub(p, pr->a) : toLocal(pr, p);
    float F = pr->freq;
    if (pr->mat == WRAP) {
        float v; v3 ax;
        if (pr->type == CAP) { ax = nrm(sub(pr->b, pr->a)); v = dot(q, ax); }
        else { ax = axisW(pr, 1); v = q.y + 0.08f * q.x; }
        float s = sinf(F * v);
        float g = 0.5f + 0.5f * s;
        bright = 0.55f + 0.55f * powf(g, 0.5f);
        // ply twist
        bright *= 0.93f + 0.07f * sinf(F * v * 3.0f + 9.0f * (q.x + q.z));
        n = nrm(add(n, mul(ax, -cosf(F * v) * 0.35f)));
    } else if (pr->mat == SPIRAL) {
        float r = sqrtf(q.x * q.x + q.y * q.y) + 1e-4f;
        float th = atan2f(q.y, q.x);
        float v = logf(r) * 5.0f - th;
        float s = sinf(v * 2.0f);
        bright = 0.6f + 0.5f * powf(0.5f + 0.5f * sinf(F * (r + q.z * 0.3f)), 0.5f);
        if (s > 0.6f) base = vm(base, V(0.75f, 0.55f, 0.45f));
    } else if (pr->mat == KNIT) {
        // pick face plane from local normal
        v3 an = V(fabsf(n.x), fabsf(n.y), fabsf(n.z));
        float u, w;
        if (an.y > an.x && an.y > an.z) { u = q.x; w = q.z; } else if (an.x > an.z) { u = q.z; w = q.y; } else { u = q.x; w = q.y; }
        float cu = u * F, cw = w * F * 1.25f;
        float fu = cu - floorf(cu), fw = cw - floorf(cw);
        float row = floorf(cw);
        float dx = fabsf(fu - 0.5f);
        // V stitch: two slanted lobes
        float lobe = fabsf((fu < 0.5f ? (fu - 0.27f) : (fu - 0.73f)) * 2.0f - (fw - 0.5f) * 0.55f * (fu < 0.5f ? 1 : -1));
        float b = clampf(1.0f - lobe * 2.4f, 0, 1);
        bright = 0.55f + 0.6f * powf(b, 0.6f) - 0.12f * fw;
        bright *= 0.95f + 0.1f * hash3(V(floorf(cu), row, 1));
        (void)dx;
    } else if (pr->mat == FELT) {
        bright = 0.92f + 0.12f * (hash3(mul(p, 400.0f)) - 0.5f);
        fuzz = 0.25f;
    } else if (pr->mat == PLASTIC) {
        spec = 1.0f; fuzz = 0.0f;
    } else if (pr->mat == SMOOTH) {
        spec = 0.35f; fuzz = 0.0f;
    } else if (pr->mat == GRASS) {
        float nn = hash3(V(floorf(p.x * 40), 0, floorf(p.z * 40)));
        float big = 0.5f + 0.5f * sinf(p.x * 1.3f) * sinf(p.z * 1.7f);
        bright = 0.82f + 0.25f * nn + 0.12f * big; fuzz = 0.08f;
    } else if (pr->mat == STRIPE) {
        float b = sinf(q.y * F * 6.2831f);
        if (b > 0.0f) base = add(mul(base, 0.25f), mul(V(0.85f, 0.83f, 0.8f), 0.75f));
        spec = 0.15f; fuzz = 0.0f;
    } else if (pr->mat == DENIM) {
        float w = sinf((q.x + q.y) * 260.0f) * 0.5f + 0.5f;
        bright = 0.9f + 0.12f * w + 0.1f * (hash3(mul(p, 300.0f)) - 0.5f);
        spec = 0.05f; fuzz = 0.06f;
    } else if (pr->mat == HAIR) {
        float st = sinf(q.x * 90.0f + 3.0f * sinf(q.y * 20.0f)) * 0.5f + 0.5f;
        bright = 0.85f + 0.25f * st; spec = 0.35f; fuzz = 0.05f;
    } else if (pr->mat == PIXEL) {
        base = pixel_paint(pr, id, q);
        spec = 0.08f; fuzz = 0.0f;
    } else if (pr->mat == EMIT) {
        return pr->col;
    } else { fuzz = 0.05f; }
    // fiber grain
    if (pr->mat == WRAP || pr->mat == KNIT || pr->mat == FELT) bright *= 0.94f + 0.12f * hash3(mul(p, 900.0f));

    // AO
    float ao = 0.0f, sca = 1.0f;
    for (int i = 1; i <= 5; i++) {
        float h = 0.03f * i;
        float d = scene(add(p, mul(n, h)), cand, nc, NULL);
        ao += (h - d) * sca; sca *= 0.75f;
    }
    ao = clampf(1.0f - 3.0f * ao, 0.15f, 1.0f);

    float dif = clampf(dot(n, LDIR), 0, 1);
    float sh = dif > 0 ? softshadow(add(p, mul(n, 0.004f)), LDIR) : 0;
    float skyl = 0.5f + 0.5f * n.y;
    float rim = powf(1.0f - clampf(dot(n, mul(rd, -1)), 0, 1), 2.5f);
    v3 col = vm(base, add(mul(LCOL, dif * sh), mul(AMB, skyl * ao)));
    col = mul(col, bright);
    col = add(col, mul(base, rim * fuzz * 1.3f * ao));
    col = add(col, mul(V(1, 1, 1), rim * fuzz * 0.15f * ao));
    if (spec > 0) {
        v3 h = nrm(sub(LDIR, rd));
        float s = powf(clampf(dot(n, h), 0, 1), 60.0f) * sh;
        col = add(col, mul(V(1, 1, 1), (s * 0.9f + rim * 0.2f) * spec));
    }
    float fg = 1.0f - expf(-t * FOG);
    col = add(mul(col, 1 - fg), mul(sky(rd), fg));
    return col;
}

static float aces(float x) { return clampf((x * (2.51f * x + 0.03f)) / (x * (2.43f * x + 0.59f) + 0.14f), 0, 1); }

int main(int argc, char **argv) {
    FILE *f = fopen(argv[1], "r");
    int W = atoi(argv[2]), H = atoi(argv[3]);
    GW_ = W; GH_ = H;
    unsigned char *img = malloc(W * H * 3);
    LDIR = nrm(V(-0.55f, 0.75f, -0.5f));
    LCOL = V(1.6f, 1.45f, 1.2f);
    AMB = V(0.38f, 0.46f, 0.62f);
    SKYTOP = V(0.18f, 0.42f, 0.85f); SKYHOR = V(0.72f, 0.84f, 0.96f);
    int SPP = getenv("SPP") ? atoi(getenv("SPP")) : 2;
    char tag[8];
    while (fscanf(f, "%7s", tag) == 1) {
        if (strcmp(tag, "F") != 0) { fprintf(stderr, "bad tag %s\n", tag); return 1; }
        v3 cp, ct; float fov;
        if (fscanf(f, "%d %f %f %f %f %f %f %f", &NP, &cp.x, &cp.y, &cp.z, &ct.x, &ct.y, &ct.z, &fov) != 8) return 1;
        for (int i = 0; i < NP; i++) {
            Prim *p = &P[i];
            fscanf(f, "%d %d %f %f %f %f", &p->type, &p->mat, &p->col.x, &p->col.y, &p->col.z, &p->freq);
            fscanf(f, "%f %f %f %f %f %f %f %f %f", &p->a.x, &p->a.y, &p->a.z, &p->b.x, &p->b.y, &p->b.z, &p->r.x, &p->r.y, &p->r.z);
            for (int k = 0; k < 9; k++) fscanf(f, "%f", &p->R[k]);
            // linearize colour (sRGB-ish)
            p->srgb = p->col;
            p->col = V(powf(p->col.x, 2.2f), powf(p->col.y, 2.2f), powf(p->col.z, 2.2f));
            p->hasacc = 0;
            if (p->mat == PIXEL && p->type == BOX && p->b.z > 0.5f) {
                int pk = (int)(p->b.z + 0.5f) - 1;
                p->acc = V(((pk >> 16) & 255) / 255.0f, ((pk >> 8) & 255) / 255.0f, (pk & 255) / 255.0f);
                p->hasacc = 1;
            }
            if (p->type == ELL) { p->bc = p->a; p->br = fmaxf(p->r.x, fmaxf(p->r.y, p->r.z)); }
            else if (p->type == CAP) { p->bc = mul(add(p->a, p->b), 0.5f); p->br = len(sub(p->b, p->a)) * 0.5f + fmaxf(p->r.x, p->r.y); }
            else if (p->type == CYL) { p->bc = p->a; p->br = sqrtf(p->r.x * p->r.x + p->r.y * p->r.y); }
            else { p->bc = p->a; p->br = len(p->r); }
        }
        v3 fw = nrm(sub(ct, cp)), rt = nrm(cross(V(0, 1, 0), fw)), up = cross(fw, rt);
        float th = tanf(fov * 0.5f * 3.14159265f / 180.0f);
        #pragma omp parallel for schedule(dynamic, 4)
        for (int y = 0; y < H; y++) {
            for (int x = 0; x < W; x++) {
                v3 acc = V(0, 0, 0);
                // 2 samples (diagonal) for AA
                for (int s = 0; s < SPP; s++) {
                    float ox = SPP == 1 ? 0.5f : (s ? 0.25f : 0.75f), oy = SPP == 1 ? 0.5f : (s ? 0.25f : 0.75f);
                    float sx = ((x + ox) / W * 2 - 1) * th * W / H;
                    float sy = (1 - (y + oy) / H * 2) * th;
                    v3 rd = nrm(add(fw, add(mul(rt, sx), mul(up, sy))));
                    acc = add(acc, shade(cp, rd, (x + ox) / W, 1 - (y + oy) / H));
                }
                acc = mul(acc, 1.0f / SPP);
                unsigned char *o = img + (y * W + x) * 3;
                o[0] = (unsigned char)(255 * powf(aces(acc.x * 0.85f), 1 / 2.2f));
                o[1] = (unsigned char)(255 * powf(aces(acc.y * 0.85f), 1 / 2.2f));
                o[2] = (unsigned char)(255 * powf(aces(acc.z * 0.85f), 1 / 2.2f));
            }
        }
        fwrite(img, 1, W * H * 3, stdout);
        fflush(stdout);
    }
    return 0;
}
