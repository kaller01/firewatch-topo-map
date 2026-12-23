"""Rebuild everything from the original artwork.

  python scripts/make_maps.py SOURCE_JPG                 the print maps
  python scripts/make_maps.py SOURCE_JPG --in-game       the print maps and the in-game textures (needs the game)
"""
import argparse, os, subprocess, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); WORK = os.path.join(ROOT, 'build', 'work')
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('source'); p.add_argument('--in-game', action='store_true'); p.add_argument('--game'); a = p.parse_args()
REDRAWN, RECOLOURED = ('lakecreek', 'rubyriver', 'snobros'), ('towerhub', 'backcountry', 'wirehike', 'cave', 'teencamp')
start = lambda s, *args: subprocess.Popen([sys.executable, os.path.join(HERE, s), *args])
def finish(*ps):
    if any([q.wait() for q in ps]): sys.exit('A step failed; see the message above.')
if Image.open(a.source).size != (4096, 4096): sys.exit('The source must be the 4096x4096 original, not a preview.')
os.makedirs(WORK, exist_ok=True); png = os.path.join(ROOT, 'maps', 'Two-Forks-Topographic-300dpi.png')
if os.path.exists(WORK + '/points.npz'): os.remove(WORK + '/points.npz')      # cached contour points
finish(start('separate.py', a.source, WORK)); finish(start('render.py', a.source, WORK, png))
im = Image.open(png); im.save(png[:-3] + 'tif', compression='tiff_lzw', dpi=(300, 300), icc_profile=im.info['icc_profile'])
finish(start('validate.py', a.source, png, WORK), start('a3_layout.py', png, os.path.join(ROOT, 'maps', 'Two-Forks-Topographic-A3')))
if a.in_game:
    finish(start('extract_game_maps.py', WORK, *(['--game', a.game] if a.game else [])))
    tex = os.path.join(ROOT, 'mod', 'textures')
    finish(start('game_version.py', a.source, WORK + '/game/map_overview.png', png, tex + '/map_overview.png'),
           *[start('cache_maps.py', WORK, n) for n in REDRAWN])
    finish(*[start('recolour_cache_maps.py', WORK, n) for n in RECOLOURED])
    for n in REDRAWN + RECOLOURED: os.replace(f'{WORK}/game/new_cache_{n}.png', f'{tex}/map_cache_{n}.png')
