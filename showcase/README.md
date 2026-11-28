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
textures, and has no light diminishing.

Doom 64 is much darker than PC Doom by design. The converter maps sector light into the range the
original Doom 64 maps use, and the stock maps are no brighter. For readability, the Doom 64 shots use
the game's own **Brightness option at its maximum (100)** with the status bar turned off. The light
data in the maps is unchanged. [Brightness check](#brightness-check) compares them with stock Doom 64
maps under the same settings.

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
2. The ROM was built from that WAD and run in Project64 with a scripted input driver. The game's saved
   settings (cartridge EEPROM) select the level, Brightness 100 and no status bar. The screenshot is
   taken 7.5 seconds after the level starts. The level fades in over its first 50 game tics; an
   earlier version of this page shot during the fade, which made several images nearly black.
3. `tools/pcshot/` is a small harness around Chocolate Doom's renderer (Chocolate Doom sources,
   GPL-2.0-or-later; only the platform layer is stubbed). It loads the IWAD/PWAD, sets up the level
   and renders one frame from player 1's start (or from `-at x y angle`) to a PPM file, with no
   window, sound or input:
   `pcshot -iwad DOOM2.WAD [-file X.wad] -map MAP15 -out shot.ppm`.
   Build it with MSVC by compiling Chocolate Doom's `src/doom/*.c` (except `d_main.c`), the shared
   `src/` files it needs (`d_event d_mode deh_* m_* memio tables v_video w_* z_zone sha1 p_rejectpad`),
   `stubs.c` and `pcshot.c`, with `fake/` first on the include path.
4. `tools/compose.py` puts the two side by side.

## Brightness check

Mean luma (0-255) and luma standard deviation of each Doom 64 view, measured on the 640×480
screenshot. Doom 64 caps its Brightness option at 100.

| converted map | at Brightness 100 (shown) | stdev |
|---|---|---|
| Doom E1M1 | 19.7 | 10.2 |
| Doom E1M4 | 53.1 | 30.9 |
| Doom E2M2 | 23.4 | 18.5 |
| Doom E3M3 | 13.4 | 5.9 |
| Doom E4M2 | 16.8 | 7.7 |
| Doom II MAP01 | 14.6 | 8.0 |
| Doom II MAP07 | 13.9 | 8.1 |
| Doom II MAP11 | 17.6 | 13.8 |
| Doom II MAP15 | 19.6 | 9.7 |
| Doom II MAP20 | 42.0 | 20.2 |
| LIMEWAR MAP01 | 25.9 | 15.6 |
| LIMEWAR MAP03 | 19.5 | 11.3 |
| LIMEWAR MAP05 | 23.9 | 16.4 |

Stock Doom 64 levels, shot from their start the same way:

| stock Doom 64 map | Brightness 0 | Brightness 100 |
|---|---|---|
| MAP01 | 4.4 | 11.3 |
| MAP05 | 9.4 | 20.8 |
| MAP10 | 7.0 | 14.9 |
| MAP14 | 8.6 | 12.0 |
| MAP19 | 6.0 | 14.4 |
| MAP24 | 3.3 | 8.4 |

At the same setting, the converted maps (median 19.6) are as bright as or brighter than the stock
maps (median 13.2). No image was brightened after capture.
