# Firewatch topo map

The *Firewatch* map redrawn as a clean, USGS-style topographic map. There are versions to print and one to use inside the game.

![The A3 print map](docs/print-map-a3.jpg)

- **Uncoloured rock:** ground you can't walk on is left near-white with a bold outline, like mountains on an ordinary map.
- **Real contours:** thin brown lines, with every fifth one thicker. The original artwork already marked every fifth line, so none are guessed.
- **Clear trails:** dark red-brown, so they don't get mistaken for contours.
- **Nothing invented:** the map is separated and redrawn from the original artwork with ordinary image processing, without AI image generation.

## Print it

| Version | Files | Print setting | Size of the map itself |
|---|---|---|---|
| **Vertical A3** | [PDF](maps/Two-Forks-Topographic-A3.pdf), [PNG](maps/Two-Forks-Topographic-A3.png) | Actual size, 100% | 28.8 × 33.0 cm |
| **Square, original layout** | [PNG](maps/Two-Forks-Topographic-300dpi.png), [TIFF](maps/Two-Forks-Topographic-300dpi.tif) | Actual size (300 DPI), 34.7 cm paper or larger | 26.8 × 30.7 cm |

The A3 version moves the side column below the map, so the map can fill the width of the sheet. It uses the same pixels as the square one, at 280 DPI. Its side margins are 4.5 mm. If your printer needs more, choose "Fit to page".

Use the best print quality you have. The contours are very thin, and draft mode may break them up.

## Use it in the game

The mod replaces the map you carry and the three cache maps drawn in the same style: Jonesy Lake, Ruby River, and Ruby River & Cottonwood Creek. They keep the game's worn paper, stains, trails and handwriting. The other cache maps are left alone.

![The in-game maps](docs/in-game-maps.jpg)

**You need:**
- Firewatch for Windows, in the 2016 release built with Unity 5.2. Other versions store their files differently, and the tool stops without changing anything if it finds one.
- Python 3.10 or newer.
- About 1 GB of free disk space.

Close the game, then run these from this folder:

```
pip install -r requirements.txt
python scripts/game_mod.py build
python scripts/game_mod.py install
```

If the game isn't found, add `--game "C:/path/to/Firewatch"` to the last two commands.

`build` only makes and checks patched copies. `install` saves the two original files in `original-maps-backup` inside the game folder before replacing them.

**To undo it:**

```
python scripts/game_mod.py restore
```

> The patched files have been checked byte by byte, but the mod has not yet been confirmed by playing the game.

## Rebuild the maps

You only need this if you want to change colours, line widths or the drawing itself.

1. Download the original [4096 × 4096 map](https://www.camposanto.com/external/blog/160226_jake/Firewatch-World-Map-Clean.jpg) from Campo Santo's site and save it in a folder called `source`.
2. Run one of these:

```
python scripts/make_maps.py source/Firewatch-World-Map-Clean.jpg
python scripts/make_maps.py source/Firewatch-World-Map-Clean.jpg --in-game
```

The first makes the print maps. The second also makes the in-game textures, using the maps in your own copy of the game.

Colours and line widths are at the top of [`scripts/render.py`](scripts/render.py), and again in [`scripts/cache_maps.py`](scripts/cache_maps.py) for the cache maps. [How it works](docs/how-it-works.md) explains each step.

## Known limits

- Contours stop just short of labels, marsh symbols and the two sign boxes.
- Some small print in the right margin is damaged in the original artwork and was left that way.
- The map on the fire finder in the tower keeps its original look.

## Credits

*Firewatch* and its map artwork belong to Campo Santo. This is an unofficial fan project, not affiliated with or endorsed by them. The maps here are derived from their artwork. No original game files are included.
