"""Redraw the three standard-style cache maps in our style, under the game's own wear and ink.
args: WORK [map ...] (needs layers.npz from render.py and game/map_cache_*.png)   writes game/new_cache_*.png"""
import os, sys, json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.spatial import cKDTree
S = sys.argv[1]
hx = lambda h: np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], np.float32)
NEW = np.stack([hx('#F8EDC0'), hx('#CBDFB4'), hx('#F4F3EF')])
WATER, SHORE, PAPER = hx('#CDE6F1'), hx('#5E9DBD'), hx('#FEFDFA')
CONT, INDEX, WCONT, EDGE = hx('#A5805F'), hx('#8A6244'), hx('#7FB3CC'), hx('#77736A')
G = nd.gaussian_filter
N = 2048; Y0, X0 = 321, 172
Z = np.load(S + '/layers.npz'); REG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'alignment.json')))
_l, _n = nd.label(~Z['wat']); WAT = Z['wat'] | (np.bincount(_l.ravel()) < 40)[_l]      # specks left by lettering
SIGN = np.zeros(WAT.shape, bool); SIGN[3046-Y0:3152-Y0, 2838-X0:3297-X0] = 1               # 'To Thorofare Trailhead' box
SKETCH = [(x*1.06, y*1.06) for x, y in ((560,440),(830,335),(1340,225),(1440,320),(1475,440),(1420,560),(1250,740),(1040,770),(850,745),(770,650),(690,500))]
yy, xx = np.mgrid[:N, :N].astype(np.float32)
mix = lambda b, c, al: b + (c - b) * al[..., None]

def draw(P, th, width, stretch):
    out = np.zeros((N, N), np.float32); seed = np.zeros((N, N), bool)
    i = np.clip(P.round().astype(int), 0, N - 1); seed[i[:, 1], i[:, 0]] = 1
    y, x = np.nonzero(nd.binary_dilation(seed, iterations=5)); q = np.c_[x, y].astype(np.float32)
    _, j = cKDTree(P).query(q, k=4, workers=-1); d = q[:, None] - P[j]; t = th[j]
    al = np.abs(d[..., 0]*np.cos(t) + d[..., 1]*np.sin(t)); ac = np.abs(-d[..., 0]*np.sin(t) + d[..., 1]*np.cos(t))
    dd = np.where(al < 1.1*stretch, ac, np.hypot(ac, al - .6*stretch)).min(1)
    out[y, x] = np.clip(width/2 + .5 - dd, 0, 1); return out

def lowpass(c, ok, step=8, size=25):
    """local paper tone: masked wide median, ignoring ink"""
    a = np.where(ok[..., None], c, np.nan)[:N//step*step, :N//step*step]
    a = a.reshape(N//step, step, N//step, step, -1).transpose(0, 2, 1, 3, 4).reshape(N//step, N//step, step*step, -1)
    with np.errstate(all='ignore'):
        import warnings; warnings.simplefilter('ignore'); a = np.nanmedian(a, 2)
    bad = np.isnan(a[..., 0]); ix = nd.distance_transform_edt(bad, return_distances=False, return_indices=True)
    a = a[ix[0], ix[1]]
    return np.stack([nd.zoom(G(nd.median_filter(a[..., k], size), 3), step, order=1) for k in range(a.shape[-1])], -1)

LEG = {'lakecreek': (1723, 548), 'rubyriver': (1723, 548), 'snobros': (122, 158)}
for n, r in REG.items():
    if len(sys.argv) > 2 and n not in sys.argv[2:]: continue
    c = np.asarray(Image.open(f'{S}/game/map_cache_{n}.png').convert('RGB')).astype(np.float32)
    sx, sy, ox, oy = r['p']; x0, y0, x1, y1 = r['frame']; up = 1/((sx + sy)/2)
    co = [sy*yy + oy - Y0, sx*xx + ox - X0]
    warp = lambda a, o=1: nd.map_coordinates(a.astype(np.float32), co, order=o, mode='nearest')
    inside = (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1)
    # --- our map, redrawn at this scale
    w = np.stack([warp(Z['soft'][..., k]) for k in range(3)], -1)
    rock, wat_ = warp(Z['rock']), warp(WAT)
    if n == 'snobros':          # the box hides the river on the big map: read that patch from the cache map itself
        def trace(pts): m = Image.new('1', (N, N)); ImageDraw.Draw(m).polygon([(x*1.06, y*1.06) for x, y in pts], fill=1); return np.asarray(m)
        sg = warp(SIGN) > .02
        riv = trace(((1592,560),(1578,570),(1505,605),(1440,662),(1350,718),(1340,728),(1455,728),(1467,718),(1555,655),(1625,610),(1690,588),(1711,570),(1716,556)))
        wood = trace(((1711,562),(1690,588),(1706,586),(1762,622),(1800,664),(1826,690),(1826,555))) & sg
        wat_ = np.where(sg, riv, wat_); w[sg] = (0, 0, 1); w[wood] = (0, 1, 0)
    rk = G(Z['rock'].astype(np.float32), 1.1); rs = warp(rk)
    if n == 'snobros': rs = np.where(sg, G((~wood).astype(np.float32), 1.5), rs)
    gy, gx = np.gradient(rs); gm = np.hypot(gx, gy)
    wt = G(wat_, .8*up); wa = np.clip((wt - .5)*3 + .5, 0, 1); isw = wt > .5
    dout = nd.distance_transform_edt(~isw)
    land = w @ NEW
    de = np.abs(rs - .5)/np.maximum(gm, .03)
    out = mix(land, EDGE, np.clip(1.9 - de, 0, 1)*(gm > .03)*.8*(1 - np.clip(6 - dout, 0, 1)))
    out = mix(out, WATER, wa)
    # --- what the original adds: every ink, stain and scratch relative to its own flat colours
    o = np.stack([warp(Z['wts'][..., k]) for k in range(3)], -1)
    if n == 'snobros': o[sg] = (0, 0, 1); o[wood] = (0, 1, 0)
    calm = nd.maximum_filter(o.max(-1) < .93, 9) | (dout < 9) & ~isw | (nd.distance_transform_edt(isw) < 9) & isw
    med = [np.median(c[(o[..., k] > .95) & ~calm & inside & ~isw], 0) for k in range(3)]
    medw = np.median(c[isw & ~calm & inside], 0)
    old = mix(o @ np.stack(med), medw, isw.astype(np.float32))
    paper = np.percentile(c[~inside], 70, 0) if n != 'snobros' else np.median(c[~inside], 0)
    old = np.where(inside[..., None], old, paper)
    rel = c/old
    ok = (np.abs(rel - 1).max(-1) < .22) & (~calm | ~inside)
    lo_in, lo_out = lowpass(rel, ok & inside), lowpass(rel, ok & ~inside)
    low = np.where(inside[..., None], lo_in, lo_out)
    wide = lambda a: nd.zoom(np.stack([G(a[::16, ::16, k], 14) for k in range(3)], -1), (16, 16, 1), order=1)
    l1 = low.mean(-1, keepdims=True); low = l1*wide(low/l1)      # colour of the paper varies slowly, its darkness may not
    oldmin = np.where((calm & inside)[..., None], np.stack([nd.minimum_filter(old[..., k], 9) for k in range(3)], -1), old)
    K = c/(oldmin*low)
    if n == 'snobros':
        im = Image.new('L', (N, N)); ImageDraw.Draw(im).polygon(SKETCH, fill=255); bare = G(np.asarray(im).astype(np.float32)/255, 14)
        pap = np.stack([nd.zoom(G(nd.percentile_filter(c[::8, ::8, k], 75, 15), 2), 8, order=1) for k in range(3)], -1)
        K = K + (c/pap - K)*bare[..., None]
    else: bare = 0*xx
    # faint differences are the original's own contours and print noise: calm them; ink and dirt pass whole
    dark = np.clip(1 - K, 0, 1); m = dark.max(-1, keepdims=True); soft = np.clip((m - .05)/.17, .25, 1)
    ink = 1 - dark*soft
    # shorelines are redrawn: drop the old teal outline unless something red or black crosses it
    sh = (dout < 9) & (dout > 0) | isw & (nd.distance_transform_edt(isw) < 7)
    teal = sh & (K[..., 0] < K[..., 1] + .02) & (K.min(-1) > .38); tl = G(teal.astype(np.float32), .7)[..., None]
    ink = ink + (1 - ink)*tl*.85
    out = mix(out, NEW[2], bare*(1 - wa))                         # rubbed-out ground under the sketch
    # contours
    for P, t, wd, col, a_ in ((Z['Pb'], Z['tb'], 1.7, CONT, .68), (Z['Pt'], Z['tt'], 2.8, INDEX, .75)):
        Q = np.c_[(P[:, 0] + X0 - ox)/sx, (P[:, 1] + Y0 - oy)/sy]
        k = (Q[:, 0] > x0) & (Q[:, 0] < x1) & (Q[:, 1] > y0) & (Q[:, 1] < y1)
        L = draw(Q[k], t[k], wd, up)*(1 - .9*bare); out = mix(out, col, L*a_*(1 - wa)); out = mix(out, WCONT, L*.5*wa)
    out = mix(out, SHORE, np.clip(4.6 - dout, 0, 1)*(1 - wa))
    base = np.where(inside[..., None], out, PAPER)
    # --- legend colours
    lx, ly = LEG[n]
    for i in range(3):
        for j, col in ((0, NEW[i]), (1, WATER)):
            X, Y = lx + j*150, ly + i*25; s_ = np.s_[Y+2:Y+14, X+2:X+20]
            q = c[s_]; ink[s_] = np.clip(q/np.percentile(q.reshape(-1, 3), 60, 0), 0, 1); base[s_] = col; low[s_] = low[Y+8, X+30]
    # --- worn paper: same tone inside and out, mostly brightness, some warmth
    tint = paper/paper.max(); lum = low.mean(-1, keepdims=True)
    age = np.clip(lum, .55, 1.12)**.9*tint**.55*(low/lum)**.5*.97
    light = np.clip(K.min(-1, keepdims=True) - 1, 0, .5)*np.where(calm, .0, .35)[..., None]   # scratches
    res = base*age*ink; res = res + (PAPER*age - res)*np.clip(light*2.2, 0, .8)
    Image.fromarray(np.clip(res + .5, 0, 255).astype(np.uint8)).save(f'{S}/game/new_cache_{n}.png'); print(n, 'done', flush=True)
