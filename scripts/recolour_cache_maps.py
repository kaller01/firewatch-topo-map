"""Give the five older-looking cache maps the same format as ours: rock uncoloured with an outline, walkable
ground green, water blue, contours brown. Each keeps its own drawing, notes, folds and stains.
args: WORK [map ...]   reads WORK/game/map_cache_*.png, writes WORK/game/new_cache_*.png"""
import sys, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
import traced_outlines as T
S = sys.argv[1]
hx = lambda h: np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], np.float32)
WALK, ROCK, WATER, SHORE = hx('#CBDFB4'), hx('#F4F3EF'), hx('#CDE6F1'), hx('#5E9DBD')
PAPER, EDGE, CONT = hx('#FEFDFA'), hx('#77736A'), hx('#A5805F')
G = nd.gaussian_filter; N = 2048; yy, xx = np.mgrid[:N, :N]
# compass centre, and what tells walkable from blocked ground: its hue (red/green), or its lightness
MAPS = {'towerhub': (1667, 372, 'hue'), 'backcountry': (273, 372, 'hue'), 'wirehike': (1634, 393, 'hue'),
        'cave': (1667, 373, 'light'), 'teencamp': (276, 368, 'light')}

def blur(a, m, s):
    """average of a where m, spread into the gaps"""
    w = G(m.astype(np.float32), s) + 1e-6
    return np.stack([G(a[..., k]*m, s)/w for k in range(3)], -1) if a.ndim == 3 else G(a*m, s)/w

def flat(c, m, s):
    """local plain colour of one kind of ground, extended over the whole sheet"""
    q = c[::4, ::4]; k = m[::4, ::4]; out = blur(q, k, s*8); w = G(k.astype(np.float32), s*8)
    ix = nd.distance_transform_edt(w < .02, return_distances=False, return_indices=True); out = out[ix[0], ix[1]]
    for f in (3, 1):
        w = np.clip(G(k.astype(np.float32), s*f)*3 - .3, 0, 1)[..., None]; out = out + (blur(q, k, s*f) - out)*w
    return np.stack([nd.zoom(out[..., i], 4, order=1) for i in range(3)], -1)

def traced(polys=(), lines=()):
    im = Image.new('1', (N, N)); dr = ImageDraw.Draw(im); up = lambda p: [(x*4/3, y*4/3) for x, y in p]
    for p in polys: dr.polygon(up(p), fill=1)
    for w, p in lines: dr.line(up(p), fill=1, width=round(w*4/3), joint='curve')
    return np.array(im)

def snap(m, f, ok, r):
    """move a traced outline, by at most r pixels, to where f really changes"""
    d = np.where(m, nd.distance_transform_edt(m), -nd.distance_transform_edt(~m)); near = np.abs(d) < r*3
    hi, lo = ok & near & (d > r*.45), ok & near & (d < -r*.45); s = r*1.2
    a, b = blur(f, hi, s), blur(f, lo, s); have = (G(hi.astype(np.float32), s) > .01) & (G(lo.astype(np.float32), s) > .01) & (a - b > .05)
    v = blur(f, ok, 2.5); t = np.where(have & (G(ok.astype(np.float32), 2.5) > .1), (v - (a + b)/2)/np.maximum(a - b, .05), d/r)
    g = np.clip(np.abs(d)/r, 0, 1)**2; t = np.where(np.abs(d) >= r, np.sign(d), np.clip(t, -1, 1)*(1 - g) + np.sign(d)*g)
    return G(t.astype(np.float32), 1.5) > 0

def otsu(v):
    h, e = np.histogram(v, 256, np.percentile(v, (.5, 99.5))); x = (e[1:] + e[:-1])/2; w = np.cumsum(h); m = np.cumsum(h*x)
    b = (m[-1]*w/w[-1] - m)[2:-2]**2/np.maximum(w[2:-2].astype(float)*(w[-1] - w[2:-2]), 1)
    return x[2:-2][b.argmax()]

for n, (cx, cy, how) in MAPS.items():
    if len(sys.argv) > 2 and n not in sys.argv[2:]: continue
    c = np.asarray(Image.open(f'{S}/game/map_cache_{n}.png').convert('RGB')).astype(np.float32); c = np.maximum(c, 1); L = c.mean(-1)
    # the thin black frame round the map
    line = lambda v, a, b: a + int(np.argmin(v[a:b] - nd.median_filter(v, 25)[a:b]))
    col, row = np.median(L[400:1700], 0), np.median(L[:, 400:1500], 1)
    x0, x1, y0, y1 = line(col, 50, 110), line(col, 1830, 1910), line(row, 140, 210), line(row, 1930, 2010)
    inside = (xx > x0 + 1) & (xx < x1 - 1) & (yy > y0 + 1) & (yy < y1 - 1); disc = np.hypot(xx - cx, yy - cy) < 122
    ground = inside & ~disc
    # --- which pixels are plain ground, and which kind
    lc = np.log(c + 4); rg, gb = lc[..., 0] - lc[..., 1], lc[..., 1] - lc[..., 2]; med = nd.zoom(nd.median_filter(L[::4, ::4], 11), 4, order=1)
    ink = (np.abs(L/med - 1) > (.16 if how == 'hue' else .30)) | (rg > .24) | (gb > .62)
    ink = nd.binary_dilation(nd.binary_opening(ink, iterations=1), iterations=3)
    f = rg if how == 'hue' else np.log(L)*(1 if n == 'teencamp' else .6) - (.0 if n == 'teencamp' else .8)*(lc[..., 0] - lc[..., 2])
    water = np.zeros((N, N), bool)
    if n in T.WALK:
        walk = traced(polys=T.WALK[n]) & ~traced(polys=T.ROCK.get(n, []))
        if n in T.RIVER: water = snap(traced(lines=T.RIVER[n]), -np.log(L), ground & (rg < .15), 14) & ground
        walk = snap(walk, f, ground & ~ink & ~nd.binary_dilation(water, iterations=5), 26)
    else:
        ok = ground & ~ink; ff = blur(f, ok, 2.5); ff = np.where(G(ok.astype(np.float32), 2.5) < .05, blur(f, ok, 14), ff)
        walk = nd.median_filter((ff > otsu(ff[ground])).astype(np.uint8), 7) > 0
        if n == 'backcountry':              # stained corners: ignore ragged fringes near the frame
            disk = np.hypot(*np.mgrid[-11:12, -11:12]) <= 11; rim = ground & ((xx < x0 + 170) | (yy > y1 - 170))
            pad = np.pad(walk, 24, 'edge'); walk = np.where(rim, nd.binary_opening(pad, disk)[24:-24, 24:-24], walk)
    ok = ground & ~ink & ~nd.binary_dilation(water, iterations=4)
    for flag in (True, False):                              # specks
        l, k = nd.label((walk == flag) & ground); z = np.bincount(l.ravel()); z[0] = 9999; walk ^= (z < (1000 if how == 'hue' else 350))[l] & ground
    soft = np.clip((G(walk.astype(np.float32), 1.3) - .5)*1.7 + .5, 0, 1)
    d_in = np.where(walk, nd.distance_transform_edt(walk), nd.distance_transform_edt(~walk))
    core = ok & (d_in > 6)
    A, Bk = flat(c, core & walk, 10), flat(c, core & ~walk, 7)
    old = Bk + (A - Bk)*soft[..., None]
    band = (d_in <= 7) & ground; old = np.where(band[..., None], np.minimum(old, np.stack([nd.minimum_filter(old[..., k], 7) for k in range(3)], -1)), old)
    if water.any():
        wf = flat(c, nd.binary_erosion(water, iterations=4) & ~nd.binary_dilation(rg > .24, iterations=3), 8); old = np.where(nd.binary_dilation(water, iterations=3)[..., None], wf, old)
    pm = ~inside & ~nd.binary_dilation(np.abs(L/med - 1) > .12, iterations=2); P = flat(c, pm, 10)
    dk = disc & (np.abs(L/np.median(L[disc]) - 1) < .10); D = np.median(c[dk], 0) if dk.any() else 0
    old = np.where(inside[..., None], np.where(disc[..., None], D, old), P)
    old = np.maximum(old, 8); K = c/old
    # --- thin contour lines become brown; pens, trails and lettering stay as they are
    d = 1 - K @ np.array([.3, .5, .2], np.float32); neutral = (K.max(-1) - K.min(-1)) < .07
    strong = nd.binary_dilation(nd.binary_opening(d > .30, np.ones((3, 3))) | (d > .5), iterations=4)
    thin = nd.grey_closing(L, 5) - L > 4
    ct = thin & ~strong & ground & (d > .05) & (~neutral | (n == 'teencamp')) & ~nd.binary_dilation(water, iterations=3)
    if how == 'hue': ct &= ~(K[..., 2] < K[..., :2].min(-1) - .07)      # yellow-brown: folds, stains, faded trails
    for a_, b_, c_, d_ in T.LETTERING.get(n, []): ct[b_*4//3:d_*4//3, a_*4//3:c_*4//3] = 0
    l, k = nd.label(nd.binary_dilation(ct), np.ones((3, 3))); z = np.bincount(l.ravel()); z[0] = 0; ct &= (z > (300 if n == 'teencamp' else 110))[l]
    ca = np.clip(G(ct*np.clip(d/.16, 0, 1), .6)*1.35, 0, 1)*(~strong)
    near = nd.binary_dilation(ct, iterations=1)[..., None]
    dark = np.clip(1 - K, 0, 1); m = dark.max(-1, keepdims=True); keep = 1 - dark*np.clip((m - .03)/.12, .3, 1)
    calm = nd.binary_dilation(band, iterations=1)[..., None] & (m < .3) & ~strong[..., None]     # old colour fringe at the outline
    keep = np.where(near & ~strong[..., None] | calm, 1, keep)
    # --- new colours
    base = ROCK + (WALK - ROCK)*soft[..., None]
    gy, gx = np.gradient(G(walk.astype(np.float32), 1.6)); gm = np.hypot(gx, gy); e = np.abs(G(walk.astype(np.float32), 1.6) - .5)/np.maximum(gm, .03)
    base = base + (EDGE - base)*(np.clip(1.7 - e, 0, 1)*(gm > .03)*.75)[..., None]
    base = base + (CONT - base)*(ca*.8)[..., None]
    if water.any():
        ws = np.clip((G(water.astype(np.float32), 1.6) - .5)*2 + .5, 0, 1); base = base + (WATER - base)*ws[..., None]
        do = nd.distance_transform_edt(~water); base = base + (SHORE - base)*(np.clip(4 - do, 0, 1)*(do > 0))[..., None]
    base = np.where((inside & ~disc)[..., None], base, PAPER)
    # --- the sheet's own paper colour, folds, vignette and hill shading
    rel = lambda F, k: F.mean(-1)/np.median(F.mean(-1)[k]) if k.any() else np.ones((N, N))
    lum = rel(Bk, core & ~walk)*(1 - soft) + rel(A, core & walk)*soft; lp = rel(P, pm); lum = np.where(inside, lum, lp)
    if water.any(): lum = np.where(water, rel(A, core & walk), lum)
    lum = np.where(disc, 1, lum); pc = np.median(P[pm], 0); tint = pc/pc.max()
    age = np.clip(lum, .5, 1.12)[..., None]**.9*tint**.7*.97
    res = base*age*keep; light = np.clip(K.min(-1) - 1.05, 0, .4)*(~band)*inside; res = res + (PAPER*age - res)*np.clip(light*2, 0, .7)[..., None]
    Image.fromarray(np.clip(res + .5, 0, 255).astype(np.uint8)).save(f'{S}/game/new_cache_{n}.png')
    np.savez_compressed(f'{S}/{n}_check.npz', walk=walk, water=water, ground=ground, strong=strong)
    print(n, 'frame', x0, x1, y0, y1, 'walkable %.0f%%' % (100*walk[ground].mean()), 'water %.1f%%' % (100*water[ground].mean()), flush=True)
