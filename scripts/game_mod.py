"""Put the redrawn maps into Firewatch, or take them out again.

  python scripts/game_mod.py build     patch copies in build/patched and check them (game untouched)
  python scripts/game_mod.py install   back up the two original files, then copy the patched ones in
  python scripts/game_mod.py restore   put the originals back

Add --game "C:/path/to/Firewatch" if it is not found by itself.
"""
import argparse, hashlib, json, os, shutil, struct, sys, numpy as np
from PIL import Image
from unity_assets import game_folder, objects, find_texture, undxt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX, PATCHED = os.path.join(ROOT, 'mod', 'textures'), os.path.join(ROOT, 'build', 'patched')
MAPS = {'sharedassets2.assets': ['map_overview'],
        'sharedassets29.assets': ['map_cache_lakecreek', 'map_cache_rubyriver', 'map_cache_snobros', 'map_cache_towerhub',
                                   'map_cache_backcountry', 'map_cache_wirehike', 'map_cache_cave', 'map_cache_teencamp']}
live = lambda game, f: f'{game}/firewatch_Data/{f}'
backup = lambda game, f: f'{game}/original-maps-backup/{f}'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()

def original(game, f):
    """the unmodified file: the game's own, or our backup of it while the mod is installed"""
    if not os.path.exists(backup(game, f)): return live(game, f)
    rec = backup(game, 'installed.json'); ours = json.load(open(rec)) if os.path.exists(rec) else {}
    if sha(live(game, f)) in (sha(backup(game, f)), ours.get(f)): return backup(game, f)
    sys.exit(f'{f} is neither the backup nor what this tool installed; the game was probably updated or repaired.\n'
             f'If so, move {game}/original-maps-backup somewhere else and try again.')

def dxt1(a):
    """encode one RGB image (already bottom-up) as DXT1, opaque"""
    h, w = a.shape[:2]; H, W = max(4, h), max(4, w)
    a = np.pad(a, ((0, H-h), (0, W-w), (0, 0)), 'edge').astype(np.float32)
    B = a.reshape(H//4, 4, W//4, 4, 3).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 3); out = []
    for i in range(0, len(B), 65536):
        X = B[i:i+65536]; m = X.mean(1, keepdims=True); D = X - m; C = np.einsum('nik,nil->nkl', D, D)
        v = np.ones((len(X), 3), np.float32)
        for _ in range(8): v = np.einsum('nkl,nl->nk', C, v); v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-6
        t = np.einsum('nik,nk->ni', D, v); e0 = m[:, 0] + v*t.max(1)[:, None]; e1 = m[:, 0] + v*t.min(1)[:, None]
        best = None
        for it in range(3):
            q = lambda e: np.clip(np.round(e*np.array([31, 63, 31])/255), 0, [31, 63, 31]).astype(np.uint32)
            c0, c1 = q(e0), q(e1); u0, u1 = (c[:, 0] << 11 | c[:, 1] << 5 | c[:, 2] for c in (c0, c1))
            sw = u0 < u1; c0[sw], c1[sw] = c1[sw].copy(), c0[sw].copy(); u0, u1 = np.maximum(u0, u1), np.minimum(u0, u1)
            f = lambda c: np.stack([c[:, 0] << 3 | c[:, 0] >> 2, c[:, 1] << 2 | c[:, 1] >> 4, c[:, 2] << 3 | c[:, 2] >> 2], -1).astype(np.float32)
            p0, p1 = f(c0), f(c1); P = np.stack([p0, p1, (2*p0+p1)/3, (p0+2*p1)/3], 1)
            d = ((X[:, :, None] - P[:, None])**2).sum(-1); s = d.argmin(-1); s[u0 == u1] = 0
            err = np.take_along_axis(d, s[..., None], 2)[..., 0].sum(1)
            if best is None: best = [u0, u1, s, err]
            else:
                g = err < best[3]
                for k, new in enumerate((u0, u1, s, err)): best[k][g] = new[g]
            al = np.array([1, 0, 2/3, 1/3], np.float32)[s]; be = 1 - al                     # least-squares end points
            aa, bb, ab = (al*al).sum(1), (be*be).sum(1), (al*be).sum(1); det = aa*bb - ab*ab
            ax, bx = np.einsum('ni,nik->nk', al, X), np.einsum('ni,nik->nk', be, X); ok = det > 1e-3; dt = np.where(ok, det, 1)[:, None]
            e0 = np.where(ok[:, None], (bb[:, None]*ax - ab[:, None]*bx)/dt, p0); e1 = np.where(ok[:, None], (aa[:, None]*bx - ab[:, None]*ax)/dt, p1)
        u0, u1, s, _ = best; r = np.empty((len(X), 2), '<u4'); r[:, 0] = u0 | u1 << 16
        r[:, 1] = (s.astype(np.uint32) << (2*np.arange(16, dtype=np.uint32))).sum(1).astype(np.uint32); out.append(r)
    return np.concatenate(out).tobytes()

def mips(path, size):
    im = Image.open(path).convert('RGB'); assert im.size == (size, size), (path, im.size); r = b''
    while True:
        r += dxt1(np.asarray(im.transpose(Image.FLIP_TOP_BOTTOM)))
        if size == 1: return r
        size //= 2; im = im.resize((size, size), Image.BOX)

def build(game):
    os.makedirs(PATCHED, exist_ok=True)
    for f, maps in MAPS.items():
        src = open(original(game, f), 'rb').read(); b = bytearray(src); touched = []
        for name in maps:
            p, o, s = find_texture(b, name); q = o + 4 + (len(name) + 3 & ~3)
            w, h, cs, fmt, nm = struct.unpack('<5i', b[q:q+20]); new = mips(os.path.join(TEX, name + '.png'), w)
            ds = o + s - cs - 4; ds -= next(k for k in range(4) if struct.unpack('<i', b[ds-k:ds-k+4])[0] == cs)
            assert nm == w.bit_length()
            if fmt == 10:
                assert len(new) == cs; b[ds+4:ds+4+cs] = new; touched.append((ds+4, ds+4+cs))
            else:                                   # stored compressed: append a plain copy and point the table at it
                head = bytearray(b[o:ds+4]); r = q - o
                head[r+8:r+16] = struct.pack('<2i', len(new), 10); head[-4:] = struct.pack('<i', len(new))
                b += b'\0'*(-len(b) % 16); at = len(b); b += head + new; b += b'\0'*(-len(b) % 4)
                off, = struct.unpack('>I', b[12:16]); b[p+8:p+16] = struct.pack('<2I', at - off, len(head) + len(new))
                b[4:8] = struct.pack('>I', len(b)); touched += [(4, 8), (p+8, p+16)]
        # --- checks: nothing else changed, and each texture reads back as intended
        t = bytearray(b[:len(src)])
        for x, y in touched: t[x:y] = src[x:y]
        assert bytes(t) == src, 'unexpected change outside the maps'
        A, B = list(objects(src)), list(objects(bytes(b))); assert [(x[1], x[4]) for x in A] == [(x[1], x[4]) for x in B]
        for name in maps:
            p, o, s = find_texture(b, name); q = o + 4 + (len(name) + 3 & ~3); w, h, cs, fmt = struct.unpack('<4i', b[q:q+16])
            im = undxt(bytes(b[o+s-cs:o+s]), w); im.save(os.path.join(PATCHED, name + '-readback.png'))
            d = np.asarray(im).astype(float) - np.asarray(Image.open(os.path.join(TEX, name + '.png')).convert('RGB'))
            print(f'{f} {name}: {w}x{h} format {fmt}, error vs intended image rms {np.sqrt((d*d).mean()):.2f}/255')
        open(os.path.join(PATCHED, f), 'wb').write(b); print(f, 'patched copy ok,', len(src), '->', len(b), 'bytes')

def install(game):
    if not all(os.path.exists(os.path.join(PATCHED, f)) for f in MAPS): sys.exit('Run "build" first.')
    os.makedirs(backup(game, ''), exist_ok=True)
    for f in MAPS:
        if original(game, f) == live(game, f): shutil.copy2(live(game, f), backup(game, f)); assert sha(backup(game, f)) == sha(live(game, f))
    json.dump({f: sha(os.path.join(PATCHED, f)) for f in MAPS}, open(backup(game, 'installed.json'), 'w'), indent=1)
    for f in MAPS:
        shutil.copyfile(os.path.join(PATCHED, f), live(game, f)); assert sha(live(game, f)) == sha(os.path.join(PATCHED, f)); print('installed', f)

def restore(game):
    if not all(os.path.exists(backup(game, f)) for f in MAPS): sys.exit('No backup found; nothing to restore.')
    for f in MAPS: original(game, f)                       # stops if the game was updated since
    for f in MAPS: shutil.copy2(backup(game, f), live(game, f)); assert sha(live(game, f)) == sha(backup(game, f)); print('restored', f)

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('action', choices=('build', 'install', 'restore')); p.add_argument('--game'); a = p.parse_args()
    {'build': build, 'install': install, 'restore': restore}[a.action](game_folder(a.game))
