# Firewatch topo map

The *Firewatch* map redrawn as a clean, USGS-style topographic map. There are versions to print and one to use inside the game.

![Before and after, zoomed in](docs/before-after/print-map-detail.jpg)

## The idea

On the original map, dark green means *rock you can't cross*, and pale colours mean ground you can walk on. That is the opposite of what most people expect. On an ordinary topographic map, green is woodland, and bare mountain is left uncoloured.

This version follows the ordinary convention:

| On the map | Original | Here |
|---|---|---|
| Rock you can't cross | Dark green | Uncoloured, with a clear outline |
| Woodland | Pale yellow-green | Green |
| Meadow | White | Pale yellow |
| Lakes and rivers | Pale grey-green | Blue |
| Contours | Faint, barely visible | Brown, with every fifth line thicker |
| Trails | Thin and faint | Dark red-brown |

Colour now shows where you can go, and the contours show why you can't go elsewhere.

The terrain itself isn't changed. The map is separated and redrawn from the original artwork with ordinary image processing, without AI image generation. The original already marked every fifth contour, so those aren't guessed either.

## Before and after

### The print map

![Print map, before and after](docs/before-after/print-map.jpg)

### The map you carry in the game

Same design, with the game's worn paper, stamp and handwriting.

![Carried map, before and after](docs/before-after/carried-map.jpg)

### The cache maps

The notes, sketches, trails, folds and stains are all kept.

Three of them were drawn in the same style as the main map. Their terrain is redrawn to match it:

**Jonesy Lake**

![Jonesy Lake, before and after](docs/before-after/jonesy-lake.jpg)

**Ruby River**

![Ruby River, before and after](docs/before-after/ruby-river.jpg)

**Ruby River & Cottonwood Creek**

![Ruby River & Cottonwood Creek, before and after](docs/before-after/ruby-river-cottonwood-creek.jpg)

The other five are older-looking maps, each with its own drawing. They keep that drawing and only take on the new colours. They never showed woodland and meadow separately, so all walkable ground is green:

**Wapiti Wheel**

![Wapiti Wheel, before and after](docs/before-after/wapiti-wheel.jpg)

**Mule Point**

![Mule Point, before and after](docs/before-after/mule-point.jpg)

**Beartooth Point**

![Beartooth Point, before and after](docs/before-after/beartooth-point.jpg)

**Thunder Cap**

![Thunder Cap, before and after](docs/before-after/thunder-cap.jpg)

**Five Mile Creek**

![Five Mile Creek, before and after](docs/before-after/five-mile-creek.jpg)

## Print it

![The vertical A3 map](docs/print-map-a3.jpg)

| Version | Files | Print setting | Size of the map itself |
|---|---|---|---|
| **Vertical A3** | [PDF](maps/Two-Forks-Topographic-A3.pdf), [PNG](maps/Two-Forks-Topographic-A3.png) | Actual size, 100% | 28.8 × 33.0 cm |
| **Square, original layout** | [PNG](maps/Two-Forks-Topographic-300dpi.png), [TIFF](maps/Two-Forks-Topographic-300dpi.tif) | Actual size (300 DPI), 34.7 cm paper or larger | 26.8 × 30.7 cm |

The A3 version moves the side column below the map, so the map can fill the width of the sheet. It uses the same pixels as the square one, at 280 DPI. Its side margins are 4.5 mm. If your printer needs more, choose "Fit to page".

Use the best print quality you have. The contours are very thin, and draft mode may break them up.

## Use it in the game

The mod replaces the map you carry and all eight cache maps.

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

Colours and line widths are at the top of [`scripts/render.py`](scripts/render.py), and again in [`scripts/cache_maps.py`](scripts/cache_maps.py) and [`scripts/recolour_cache_maps.py`](scripts/recolour_cache_maps.py) for the cache maps. [How it works](docs/how-it-works.md) explains each step.

## Known limits

- Contours stop just short of labels, marsh symbols and the two sign boxes.
- Some small print in the right margin is damaged in the original artwork and was left that way.
- The map on the fire finder in the tower keeps its original look.

## Credits

*Firewatch* and its map artwork belong to Campo Santo. This is an unofficial fan project, not affiliated with or endorsed by them. The maps here are derived from their artwork. No original game files are included; the small "before" pictures are shown only for comparison.
