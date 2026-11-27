# Showcase: PC original vs Doom 64 conversion

> **These images are derived from copyrighted game content** (Doom, Doom II and Doom 64 art and
> levels by id Software / Midway, owned by their current rights holders) and from LIMEWAR by
> Vio. They are here only to show what the converter does. The repository's code does not
> include or need any of this content.

Each image: left, the PC map rendered by Chocolate Doom's vanilla software renderer (320x200,
scaled); right, the same map converted with `doom2doom64` and running on the Doom 64 engine (N64
ROM built from DOOM64-RE sources, emulated in Project64 with GLideN64).

Both views are taken from the map's player 1 start on skill 3, before any input. They are not
pixel-matched: Doom 64 has a different field of view and eye height (56 vs 41 units), filters its
textures, and has no light diminishing. Doom 64 is also much darker by design: sector light levels
are converted to the range the original Doom 64 maps use, and these shots use the game's default
brightness setting (players normally raise it in the options).

## Doom (Ultimate Doom)

| | |
|---|---|
| E1M1 | ![](img/doom_e1m1.png) |
| E1M4 | ![](img/doom_e1m4.png) |
| E2M2 | ![](img/doom_e2m2.png) |
| E3M3 | ![](img/doom_e3m3.png) |
| E4M2 | ![](img/doom_e4m2.png) |

## Doom II

| | |
|---|---|
| MAP01 | ![](img/doom2_map01.png) |
| MAP07 | ![](img/doom2_map07.png) |
| MAP11 | ![](img/doom2_map11.png) |
| MAP15 | ![](img/doom2_map15.png) |
| MAP20 | ![](img/doom2_map20.png) |

## LIMEWAR (PWAD for Doom II, by Vio)

| | |
|---|---|
| MAP01 "Hangway" | ![](img/limewar_map01.png) |
| MAP03 "Dwayne Go" | ![](img/limewar_map03.png) |
| MAP05 "Too Far" | ![](img/limewar_map05.png) |

## How the images were made

1. `tools/build_showcase_wad.py` converts the maps listed in `maps.json` into a copy of a
   `DOOM64.WAD` as MAP40 onward and adds an `MPINFO` episode, so a multiplayer-capable build of the
   engine can start them (a 1-player coop game was used, which spawns at the player 1 start).
2. The ROM was built from that WAD and run headless in Project64 with a scripted input driver;
   the screenshot is taken about 1.7 seconds after the level starts.
3. `tools/pcshot/` is a small harness around Chocolate Doom's renderer (Chocolate Doom sources,
   GPL-2.0-or-later; only the platform layer is stubbed). It loads the IWAD/PWAD, sets up the level
   and renders one frame from player 1's start (or from `-at x y angle`) to a PPM file, with no
   window, sound or input:
   `pcshot -iwad DOOM2.WAD [-file X.wad] -map MAP15 -out shot.ppm`.
   Build it with MSVC by compiling Chocolate Doom's `src/doom/*.c` (except `d_main.c`), the shared
   `src/` files it needs (`d_event d_mode deh_* m_* memio tables v_video w_* z_zone sha1 p_rejectpad`),
   `stubs.c` and `pcshot.c`, with `fake/` first on the include path.
4. `tools/compose.py` puts the two side by side.
