"""Copy the maps we redraw out of your own Firewatch install (reads only).
args: WORK [--game FOLDER]   writes WORK/game/*.png"""
import argparse, os
from unity_assets import game_folder, texture
from game_mod import MAPS, original
p = argparse.ArgumentParser(); p.add_argument('work'); p.add_argument('--game'); a = p.parse_args()
game = game_folder(a.game); os.makedirs(a.work + '/game', exist_ok=True)
for f, names in MAPS.items():
    b = open(original(game, f), 'rb').read()               # the untouched file, also when the mod is installed
    for n in names: texture(b, n).save(f'{a.work}/game/{n}.png'); print('extracted', n, flush=True)
