# doom2doom64

Converts Doom and Doom II maps into **native Doom 64 maps for the Nintendo 64**: the compressed `MAPxx`
lumps that the N64 engine loads from `DOOM64.WAD` (as reverse-engineered in DOOM64-RE). It rebuilds
everything the N64 engine needs from the PC map: BSP, leafs, blockmap, Doom 64 textures, sector
colours, line specials and things.

- Pure Python 3 (standard library only). Runs on Windows, Linux and macOS.
- Input: vanilla Doom / Doom II binary maps, Boom-compatible maps (generalized specials are dropped),
  and Hexen-format (ZDoom) maps with basic specials and simple ACS scripts.
- Output: `MAPnn.lmp` lumps, or a complete copy of your `DOOM64.WAD` with the maps in it, ready for a
  DOOM64-RE-based ROM build.

**No game data is included.** You supply your own Doom 64 ROM (US v1.0), your own `DOOM.WAD` /
`DOOM2.WAD`, and any PWADs. Texture art, palettes and statistics about the original Doom 64 maps are
read from your files at run time and cached next to them.

![Doom E1M1, isometric: PC original vs converted Doom 64 map](showcase/img/iso/doom_e1m1.jpg)

More comparisons (isometric renders of Doom, Doom II and LIMEWAR levels, and in-engine screenshots):
[showcase/README.md](showcase/README.md).

## Quick start

```sh
# 1. Copy DOOM64.WAD out of your ROM (Doom 64 (USA) v1.0, .z64/.v64/.n64)
python doom2doom64.py extract --rom "Doom 64 (USA).z64" --out DOOM64.WAD

# 2. Convert Doom II MAP01-MAP03 into MAP01-MAP03 of a new DOOM64.WAD
python doom2doom64.py build --d64 DOOM64.WAD --iwad DOOM2.WAD --maps MAP01,MAP02,MAP03 \
    --first 1 --out NEW_DOOM64.WAD --reports out --preview

# 3. Put NEW_DOOM64.WAD in DOOM64-RE's Data/ folder (as DOOM64.WAD) and build the ROM.
```

A PWAD's maps: `--iwad DOOM2.WAD --pwad mymaps.wad` (the IWAD supplies the palette and stock
textures, so custom textures can be matched by image).

### Commands

| command | what it does |
|---|---|
| `extract --rom R --out DOOM64.WAD` | Copies `DOOM64.WAD` out of a Doom 64 (USA) v1.0 ROM. Accepts .z64, .v64 and .n64 byte orders. |
| `list --iwad I [--pwad P ...]` | Lists the maps in the source WADs (and MAPINFO names if any). |
| `convert --d64 W --iwad I [--pwad P] --out DIR` | Writes `MAPnn.lmp` (compressed lumps), `report.json` and, with `--preview`, top-down PNGs. |
| `build --d64 W --iwad I [--pwad P] --out NEW.WAD` | Writes a copy of `DOOM64.WAD` with the maps replacing (or added after) the existing `MAPnn`. |
| `validate --wad NEW.WAD` | Structural and engine-limit checks of every `MAPnn` in an N64 WAD, including the player start fit check (and a warning for deathmatch starts outside the map's main arena). |
| `clearance --wad NEW.WAD [--maps ...]` | Lists places the PC player reaches that the bigger Doom 64 player cannot (see "Player size"). |

Options for `convert` / `build`:

| option | meaning |
|---|---|
| `--maps MAP01,MAP07` / `--maps E1M1,E2M3` | which maps, in order (default: all) |
| `--first N` | Doom 64 number of the first map (default 1; maps are numbered consecutively) |
| `--sky 1-11` | one Doom 64 sky for every map (default: cycle through all 11) |
| `--music 93-112` | music sequence for engines that read it from a map list |
| `--keep-mp-starts` | keep coop (2-4) and deathmatch (11) starts. **Off by default:** the stock engine has one player and stops with `Unknown type` on them. |
| `--add-mp-starts` | keep them and place more where a map has too few (for multiplayer-capable engines) |
| `--deathmatch` | maps are deathmatch-only (Hexen-format locked doors lose their keys) |
| `--mpinfo TITLE` (`build`) | add an `MPINFO` episode list, for engines that read one |

### Using the maps in a ROM

The stock engine (DOOM64-RE) knows `MAP01`-`MAP33` (`TOTALMAPS`), picks the sky from the map's sky
flat and the music from its own level table. Replacing `MAP01`.. with `--first 1` therefore works
unchanged. Map numbers above 33 need an engine that knows about them (map table, passwords, warp
menu), such as a multiplayer/episode mod reading `MPINFO`.

## What converts

### Geometry

The PC BSP is never reused: `nodebuild.py` builds nodes, subsectors, segs, **LEAFS** (the convex
polygon per subsector that Doom 64 draws floors and walls from), BLOCKMAP and REJECT from scratch.

- Segs come from linedefs. Partitions are integer linedef lines, because N64 nodes store int16 partitions.
- Partitions are chosen by cost `8*splits + |front-back|` over a deterministic sample of 48 candidates.
- LEAFS: the map box is clipped by every partition on the way down and by each seg's front half-plane,
  the edges are cut at seg endpoints, and `(vertex, seg|-1)` pairs are emitted clockwise, as the
  originals do. Leaves over 32 vertices (the `R_RenderPlane` clamp) are split.
- Node bounding boxes come from the leaf polygons, so open floors are never culled.
- REJECT is all-visible (valid; it only disables the sight shortcut).

### Textures

Doom 64 has one texture index space (`T_START`..`T_END`, 503 entries, walls and flats mixed), with
different art and sizes from Doom. `data/texture_map.json` maps every Doom / Doom II name to a Doom 64
name. Hand-picked entries carry a reason (`why`). Resolution order (`texmap.py`):

1. **Switches:** a Doom 64 switch overlay (SWX A/B pair) plus the wall behind it.
2. **Name:** hand picks by name and family (step risers → riser art, supports → 32px supports,
   door tracks → CTRAK*, lights → light strips, liquids → Doom 64 liquids, screens, crates, faces,
   and family rules such as BRICK* → brick, GRAY* → grey stone).
3. **Role from map context** (`roles.py`): the lower wall of a liquid pit uses what Doom 64's own maps
   put around that liquid; short step risers keep only plain or riser art; 2-sided middles become
   masked grates only when the PC art is see-through. The "what Doom 64 uses where" statistics are
   mined from your `DOOM64.WAD` at first run (`vocab.py`).
4. **Patterns**, then **image match** against your Doom 64 textures (colour, structure, edges,
   size/aspect), then defaults. Custom PWAD textures go through the image match, which needs the
   IWAD's palette (`--iwad`).

Fixes after the line pass:
- **Riser alignment.** Doom 64 risers show the top rows of their art, where the trim is. Step and
  pit-edge lowers get yoff 0 and lose lower-unpegged.
- **2-sided middle on one side only.** Doom 64 sets `ML_DRAWMASKED` per line and draws each side's
  own middle, so the bare side would show the `?` texture. The middle is copied to the bare side, or
  dropped when its own side faces a closet nobody can see.
- **Empty (`-`) parts Doom 64 would draw** (one-sided middles, uppers below a lower non-sky ceiling,
  lowers, and parts next to moving sectors) are filled from the side's own parts, else the sector's
  most used wall, else its neighbours'.
- **Switch height.** Doom 64 does not draw a switch from the wall texture: it draws a separate 32x32
  `SWX*` overlay centred on the line, at a height set by the side's row offset (`R_WallPrep`:
  one-sided top = floor + rowoffset + 48, lower top = back floor + rowoffset - 16, upper top = back
  ceiling + rowoffset + 48). With row offset 0 the overlay would sit 16-48 units above the floor
  wherever the PC button was, and stick out of short switch alcoves. The converter finds the PC button
  as the pixels that differ between `SW1xxx` and `SW2xxx` inside the part of the texture the wall
  shows (PC pegging and offsets), centres the overlay on it and keeps it inside the wall part. Without
  the source art (no `--iwad` palette, or no SW1/SW2 pair) the Doom 64 default height is kept, clamped
  into the wall. When the button is itself Doom 64 switch art (a PWAD that reuses it), the matching
  A/B pair replaces the table pick; both states must match.
  Doom 64 also refuses a switch whose overlay centre is not between the player's feet and 64 units up
  (`P_CheckUseHeight`; PC Doom has no such test), so the overlay is pulled into 8-56 units above the
  front floor while it stays on the wall part. A button high on a tall lower wall was unusable before.
- **Upper-unpegged middles.** PC Doom ignores `ML_DONTPEGTOP` on middle textures. Doom 64 does not:
  it anchors such a middle to absolute height 0 (texture row = rowoffset - z), so the art shifts by
  the ceiling height. The flag is cleared on one-sided lines and on 2-sided lines with no upper part.
  Where an upper part needs the flag, a side whose middle is its only part gets the row offset that
  puts the same row at the lower ceiling.
- **Partial 2-sided middles.** PC Doom draws a 2-sided middle once, without vertical tiling: a 64-tall
  grate under the top of a tall arch is a band and the rest of the arch is open. Doom 64 tiles a masked
  middle over the whole opening, so the grate filled the arch although you walk through it. On lines
  without `ML_BLOCKING`, a middle whose PC image leaves more than 8 units of the opening uncovered is
  dropped (blocking fences keep theirs). Doom II MAP10 has four (BRNSMAL2).
- **Sky below the horizon.** Doom 64 does not draw sky ceilings: the sky is a backdrop that reaches only
  a little below the horizon (mountains about 50 lines of 240, space 8, clouds and fire 0; the evil and
  void skies fill the view), and an upper wall is never drawn when the back ceiling is sky. PC sky hacks
  (a closed sky sector as the top of a boundary wall, a sky void in a pit, a low sky courtyard next to a
  taller one) can need the sky below that, where Doom 64 draws nothing: hall-of-mirrors at the bottom
  of the sky. A gap edge at height Z seen from eye height E at distance d is (E - Z) * 160 / d lines
  below the horizon; every walkable sector within 2048 units is checked, and the low sky sector is
  raised just enough (at most to its neighbour's ceiling). A void or wall top nobody stood in takes the
  neighbour's light, and lines that were impassable get `ML_BLOCKING`, so a void stays a wall.

### Lighting

PC light level L becomes a Doom 64 colour `10 + 118*(L/255)^1.6`, calibrated on the original maps
(their sector colours sit mostly between 15 and 100). Liquids get a tint (nukage green, water blue,
lava/blood red, sludge brown) through `LIGHTS` entries. Hexen-format `Sector_SetColor` calls in enter
scripts are applied per tag.

### Specials

- **Vanilla line specials** become a Doom 64 action plus `MLU_USE/CROSS/SHOOT/REPEAT` and key bits:
  doors (locked, blazing), lifts, floors, stairs, plats, ceilings/crushers, strobe, exits, teleports.
- **Teleports:** Doom 64 matches the line tag against the destination thing's *tid*, so destinations
  in tagged sectors get `tid = tag`.
- **Scrollers** (48 / 85, Hexen 100-103) become `ML_SCROLL*` flags.
- **Sector specials:** flicker / strobe / glow / fire flicker / sync; damage 5/10/20 % → `MS_DAMAGEX5/10/20`;
  secret → `MS_SECRET`. Boom and Hexen damage/secret bits are decoded.
- **Hexen format:** `Door_*`, `Floor_*`, `Plat_*`, `Ceiling_*`, `Teleport`, `Exit_*`, `Stairs`.
  By-value movers use Doom 64's macro integer and custom movers, so heights are exact.
  `ACS_Execute` of a simple script becomes a Doom 64 MACRO (with delays); `Thing_Projectile` traps
  become Doom 64 dart traps (special 202 + `MT_DEST_PROJECTILE`); enter scripts' sector moves are
  applied at conversion time (Doom 64 has no map-start trigger).
- **Dropped** (logged in `report.json`): donut, raise-ceiling-to-highest, light-change specials, Boom
  generalized types, slopes, 3D floors, scripts with loops or conditions.

### Things

- Doom II numbers mostly carry over. Monsters without a Doom 64 equivalent: chaingunner → shotgun
  guy, SS → zombieman, arch-vile → baron, revenant → hell knight, spider mastermind → cyberdemon.
- Decorations map to Doom 64 props; barrels → 1001. Keen and the boss brain/shooter/target are dropped.
- Coop/deathmatch starts are dropped unless `--keep-mp-starts` (see above).

### Player size

The Doom 64 player is radius 19 and height 64; the PC player 16 and 56 (use range 70 vs 64).
- A sector 56-63 units tall that a PC player walks into, or a 2-sided walkable opening 56-63 tall, has
  its (lower) ceiling raised to 64 (never more than 8 units, never on moving sectors). Example: E1M4,
  E2M3, E4M9 and Doom II MAP02/MAP14 have rows of 56-unit window and alcove sectors. When the raised sector is a
  block hanging inside one other sector (an exit sign, a beam), that sector's ceiling goes up by the same amount, so
  the wall strip between them keeps its height.
- A door opens to the lowest surrounding ceiling - 4, so a walk-in door between sectors 60-67 units
  above its floor opens to only 56-63. The surrounding ceilings that limit it are raised (up to 8 units,
  never on moving sectors) so the door opens to 64.
- A solid decoration that leaves a 32-37 unit gap to a wall or ledge (the PC player passes, the Doom 64
  player does not) is moved straight away until the gap is 39, if it stays in its sector and narrows no
  other gap.
- `clearance` flood-fills each converted map on an 8-unit grid with both hulls (engine collision
  rules, doors open, lifts spanning their range, teleports) and lists passages that cut an area the PC
  player walks into parts the Doom 64 player cannot get between any other way, and use lines the PC
  player can use but the Doom 64 player cannot. Narrow gaps between walls are reported, not changed.

### Deathmatch starts and the main arena

`reach.py` builds a directed graph of where the Doom 64 player can go: 8-unit cells where the player
box fits, 24-unit steps, 64-unit openings, drops one-way, doors open, lifts spanning their range,
teleport lines one-way. The main arena is the largest strongly connected part. With `--add-mp-starts`,
added deathmatch starts must lie in it, 256+ units from any exit line (spots that do not depend on
remotely triggered doors score higher); `validate` warns about any deathmatch start
outside it, including the source map's own (those are kept as the author placed them).

### Player starts that do not fit

A player spawned where its collision box does not fit cannot move until it is killed: every move
starts from a box that already fails the engine's `PM_CheckPosition`. PC Doom tests a 16-unit radius
and the Doom 64 player is 19 units, so a start that is fine on the PC can trap the player on the N64.
Example: Doom II MAP03 player 1 at (1936,3488). After the starts are placed, `spawncheck.py` checks
every player 1-4 and deathmatch start:

- It repeats the engine test in 16.16 fixed point: box radius 19, height 64 (`MT_PLAYER`), step 24,
  spawn z = floor of the sector under the centre. Lines crossing the box (`PM_BoxCrossLine`) block when
  one-sided, `ML_BLOCKING` or a closed door; otherwise they narrow the opening (`PIT_CheckLine`), so a
  start next to a ledge more than 24 units higher or under a 56-unit opening fails. Solid props that
  are not shootable block too (shootable things are telefragged at spawn).
- A start that fails is **moved** to the nearest integer spot within 64 units (256 for player 1) where
  the box fits with a 1-unit margin, on the same floor, not onto a damaging floor, and reachable in a
  straight walk. The angle is kept.
- If there is none, a coop start (2-4) or a deathmatch start is **dropped**, as long as 4 deathmatch
  starts remain (the engine puts missing coop players beside player 1). Otherwise it stays and is
  logged as a warning.
- Starts that fit are never touched. Every move or drop is listed in the map's `fixes` and
  `starts_fixed` in `report.json`; `validate` reports a start that does not fit as an error.

On the IWADs converted with `--add-mp-starts`, 23 of the starts do not fit; after the fix all of them
do. Doom: E1M2 (six deathmatch starts: five touch walls, one under a 56-unit opening is dropped),
E1M4 and E3M3 (deathmatch starts under 56-unit openings, dropped), E1M5 and E1M7 (deathmatch, walls),
E1M8 (deathmatch, closed doors), E3M7 (coop 3 and 4). Doom II: MAP03 (player 1, coop 3 and 4), MAP11
(deathmatch, wall), MAP24 (deathmatch next to a 64-unit ledge), MAP26 (deathmatch, closed door).
The moves are 4-11 units. The 33 original Doom 64 maps pass unchanged.

## Engine limits (DOOM64-RE) and what the converter does

| limit | source | handling |
|---|---|---|
| Seg length stored as `(short)(len*16)`, so < 2048 units | `P_LoadSegs` | Linedefs ≥ 2000 units are split, sidedefs duplicated, x-offsets kept continuous. |
| Floor/ceiling polygon clamped to 32 vertices | `R_RenderPlane` | Big leaves are split. |
| Walls drawn only from leaf segs | `R_RenderWorld` | Validator checks every seg is in its leaf. |
| 256 visible subsectors per frame (more are silently not drawn) | `r_local.h` | Estimated; over budget rebuilds the BSP with fewer splits. |
| 256 visible sprites | `r_local.h` | Estimated; over budget drops decorative things. |
| int16 coordinates, partitions, bounding boxes | `p_setup.c` | Maps out of range are re-centred. |
| BLOCKMAP offsets ≤ 32767 words | `p_setup.c` | Identical block lists shared; checked. |
| Unknown thing type is a fatal error | `P_SpawnMapThing` | Only Doom 64 types are written; checked. |
| 30 active plats / ceilings, overflow is fatal | `p_plats.c` / `p_ceilng.c` | Checked per trigger. |
| `heightlist[20]` without bounds check | `P_FindNextHighestFloor` | Sectors with > 20 neighbours moved by those specials are flagged. |
| Zone heap shared with caches; fatal if < 64 KB left | `mem_heap.c` | Size and memory estimate reported per map. |

The visibility estimate counts subsector centroids reachable by straight lines that cross no solid
line inside the worst 90° wedge. It ignores height, so it over-counts; the original maps reach 297,
so the budget is 300.

## Output report

`report.json` has one entry per map: sizes, counts, visibility estimate, every fix applied, warnings,
dropped things and specials, approximations, textures that were guessed by image match, and the
player starts that were added (`starts_added`) or moved/dropped because they did not fit (`starts_fixed`).

## Limitations

- Doom 64 renders differently (coloured light, filtered textures, no sector light diminishing), so
  converted maps look like Doom 64 maps, not like the PC originals.
- Texture vertical alignment can be off where a PC texture is replaced by Doom 64 art of another size
  (PC textures are often 128 tall, Doom 64's 64). Pegging is kept, except for the Doom 64 differences
  above (switch height, upper-unpegged middles).
- A switch overlay is always centred on its line (Doom 64 has no horizontal switch offset), so a
  button off-centre on a long line moves to the middle.
- REJECT is all-visible. The visibility estimate is a heuristic.
- The start fit check covers what is there at spawn: geometry, closed doors and solid props. A door or
  lift that later closes on the start is not considered. The main-arena graph approximates movers (doors
  open, lifts span their neighbours' floors) and treats any 30-37 unit gap as passable.
- Light-change specials, donut, raise-ceiling-to-highest, slopes, 3D floors and complex scripts are dropped.

## Files

```
doom2doom64.py          CLI
d64conv/                library (api.py: convert_maps / build_wad)
data/texture_map.json   Doom / Doom II -> Doom 64 texture names (names only)
data/doom64_doomednums.json   thing types the Doom 64 engine knows (from DOOM64-RE doominfo.c)
data/start_stats.json   statistics of Doom / Doom II player starts (used by --add-mp-starts)
showcase/               comparison images (isometric renders, screenshots) and the screenshot tools
```

## Licence and credits

GPL-3.0-or-later (see `LICENSE`).

- **DOOM64-RE** by GEC (Erick Vásquez García) and contributors, GPL-3.0: the D64 (Huffman + LZ) and
  Jaguar codecs in `d64codec.py` are ported from its `decodes.c`; the N64 map format, engine limits
  and the `doom64_doomednums.json` list come from its source. This is why the project is GPL-3.
- **D64TOOL** (GEC) and **wadutil64**, GPL-3.0: reference for the compressed WAD layout.
- `showcase/tools/pcshot` is built from **Chocolate Doom** (GPL-2.0-or-later) sources.
- Doom, Doom II and Doom 64 are trademarks of their owners. This project contains no game data.
