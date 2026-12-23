"""Vertical A3 version of the print map: same pixels, with the side column moved below the map.
args: PRINT_PNG OUT_STEM   writes OUT_STEM.png and OUT_STEM.pdf"""
import sys, numpy as np
from PIL import Image
SRC, OUT = sys.argv[1:3]
im = Image.open(SRC); icc = im.info.get('icc_profile'); a = np.asarray(im.convert('RGB'))
DPI, W, H = 280, 3274, 4630                                   # A3 at 280 DPI: the map fills the width unscaled
paper = np.median(a[4000:4080, 3500:4000].reshape(-1, 3), 0).astype(np.uint8)
page = np.empty((H, W, 3), np.uint8); page[:] = paper
def ink_box(x0, y0, x1, y1):
    """tight box around whatever is printed inside a region"""
    m = (np.abs(a[y0:y1, x0:x1].astype(int) - paper).max(-1) > 24); ys, xs = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]
    return x0 + xs[0], y0 + ys[0], x0 + xs[-1] + 1, y0 + ys[-1] + 1
def put(box, x, y):
    x0, y0, x1, y1 = box; page[y:y+y1-y0, x:x+x1-x0] = a[y0:y1, x0:x1]
size = lambda b: (b[2] - b[0], b[3] - b[1])
# --- map and heading
frame = ink_box(120, 290, 3380, 3980); fw, fh = size(frame); mx = (W - fw)//2
left, title, right = ink_box(100, 40, 900, 280), ink_box(1500, 40, 2600, 280), ink_box(3300, 40, 4040, 280)
top = 64; y_map = top + size(title)[1] + 48
put(title, (W - size(title)[0])//2, top)
for b, x in ((left, mx), (right, mx + fw - size(right)[0])): put(b, x, top + (size(title)[1] - size(b)[1])//2)
put(frame, mx, y_map)
# --- side column, now four columns under the map
legend, sale = ink_box(3400, 2690, 4060, 3020), ink_box(3400, 2240, 4060, 2350)
compass, notes = ink_box(3400, 330, 4060, 960), ink_box(3400, 1030, 4060, 1590)
decl, adjacent = ink_box(3400, 1600, 4060, 1845), ink_box(3400, 1850, 4060, 2225)
cols = [[legend, sale], [compass], [notes], [decl, adjacent]]; gaps = [70, 0, 0, 34]
y0, y1 = y_map + fh, H - 56
widths = [max(size(b)[0] for b in c) for c in cols]; space = (fw - sum(widths))/(len(cols) - 1); x = float(mx)
for c, g, w in zip(cols, gaps, widths):
    h = sum(size(b)[1] for b in c) + g*(len(c) - 1); y = y0 + (y1 - y0 - h)//2 + 10
    assert y > y0 + 20 and y + h <= y1 + 10, (h, y1 - y0)
    for b in c: put(b, round(x) + (w - size(b)[0])//2, y); y += size(b)[1] + g
    x += w + space
p = Image.fromarray(page); p.save(OUT + '.png', dpi=(DPI, DPI), icc_profile=icc)
p.save(OUT + '.pdf', resolution=DPI, quality=95, subsampling=0)
mm = lambda v: v/DPI*25.4
print(f'A3 page {mm(W):.1f} x {mm(H):.1f} mm, map {mm(fw):.1f} x {mm(fh):.1f} mm, side margins {mm(mx):.1f} mm')
assert (page[y_map:y_map+fh, mx:mx+fw] == a[frame[1]:frame[3], frame[0]:frame[2]]).all()
