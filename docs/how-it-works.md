# How it works

`scripts/make_maps.py` runs the steps below in order. Working files go in `build/work`, called `WORK` here.

## The print map

| Step | Script | What it does |
|---|---|---|
| 1 | `separate.py` | Splits the artwork into meadow, forest, rock and water, plus brown ink and teal ink. |
| 2 | `render.py` | Redraws the map from those layers. |
| 3 | `validate.py` | Compares the result with the original. |
| 4 | `a3_layout.py` | Rearranges the finished map for vertical A3, without resizing it. |

**Separating.** The original prints its inks over flat land colours, so each pixel can be split back into a land colour and an amount of ink. A line-finding filter then picks out the contours. Teal contours are every fifth line, which gives the true index contours.

**Redrawing.** Contours, trails and shorelines are traced to sub-pixel positions and drawn again at a constant width. Labels and symbols keep their original shapes and are moved onto the new background.

A few places the filters can't resolve are traced by hand in `render.py`: trail-name lettering, the cave, the supply bridge, the smallest marsh pond and one narrow creek arm.

**Checking.** `validate.py` measures the current map like this:

| Check | Result |
|---|---|
| Meadow that became another land type | 0.100% |
| Forest or rock that became another land type | 0.001% each |
| Water that became another land type | none |
| Regular contours redrawn | 99.75% |
| Index contours redrawn | 99.40% |

These figures leave out the sign boxes. The contour figures also leave out the areas around labels and symbols, where lines are interrupted on purpose.

## The in-game maps

| Step | Script | What it does |
|---|---|---|
| 1 | `extract_game_maps.py` | Reads the four maps from your copy of the game. |
| 2 | `game_version.py` | Puts the game map's paper wear, stamp and handwriting on our map. |
| 3 | `cache_maps.py` | Redraws the three cache maps in our style. |
| 4 | `game_mod.py` | Packs the textures and installs them. |

**The carried map** has exactly the same layout as the published artwork. Dividing one by the other leaves only the paper wear, which is then multiplied over our map.

**The cache maps** are enlarged sections of the same map. `alignment.json` stores where each one sits. The land, water and contours are redrawn at that scale from the layers in `render.py`. Everything else in the original, such as trails, notes, sketches and dirt, is lifted off and laid back on top.

To work out the alignment again, run `find_cache_maps.py` for a rough position and `align_cache_maps.py` to refine it. The rough values are entered by hand in the second script. You only need this if you add another map.

## The game files

The maps are ordinary textures in two Unity files under `firewatch_Data`:

| File | Textures |
|---|---|
| `sharedassets2.assets` | `map_overview` |
| `sharedassets29.assets` | `map_cache_lakecreek`, `map_cache_rubyriver`, `map_cache_snobros` |

- **Cache maps** are DXT1 textures and are overwritten in place at the same size.
- **`map_overview`** is stored in Crunch-compressed form. The replacement is plain DXT1, so it is added to the end of the file and the file's index is pointed at it.

`unity_assets.py` contains the file reader and the Crunch decoder. After patching, `game_mod.py` confirms that nothing outside those textures changed and reads each one back to compare it with the intended image.

Trails and notes that appear on the carried map during play are separate images the game draws on top, so they still work and aren't part of this mod.
