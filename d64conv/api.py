"""High-level entry points used by the CLI (doom2doom64.py).

    load_sources([iwad, pwad, ...])            -> list of Wad (later files override earlier ones)
    convert_maps(d64, wads, maps, first, ...)  -> list of per-map entries (+ files in outdir)
    build_wad(d64_wad, out_path, entries)      -> writes a new N64 DOOM64.WAD with the maps in it
"""
import json
import os
import re
import time

from .wad import Wad, Lump
from .texmap import TextureMapper, DATA_DIR
from .pcmap import PCMap, find_maps
from .pctex import PCTextureSource
from .convert import Converter
from .validate import validate
from .spawncheck import fix_starts, describe as describe_fix
from . import images
from . import limits

SKY_FLATS = ["F_SKYA", "F_SKYB", "F_SKYC", "F_SKYD", "F_SKYE", "F_SKYF", "F_SKYG", "F_SKYH", "F_SKYI",
             "F_SKYJ", "F_SKYK"]
SKY_DESC = {1: "purple clouds + lightning", 2: "red clouds", 3: "orange clouds + mountains", 4: "fire (red)",
            5: "orange fog clouds", 6: "space", 7: "space (evil fade)", 8: "void (teal fog)", 9: "fire (green)",
            10: "purple clouds + mountains", 11: "space + mountains"}
MP_START_TYPES = (2, 3, 4, 11)      # coop starts 2-4 and deathmatch starts: unknown to the stock engine

DOOM64_KNOWN_TYPES = None


def load_sources(paths):
    return [Wad.load(p) for p in paths]


def source_maps(wads):
    """map name -> lump dict; later WADs override earlier ones."""
    maps = {}
    for w in wads:
        for name, lumps in find_maps(w):
            maps[name] = lumps
    return maps


def map_names(wads):
    """Level names from a MAPINFO/ZMAPINFO lump, if any (PWADs made for ZDoom-family ports)."""
    names = {}
    for w in wads:
        for l in w.lumps:
            if l.name in ("MAPINFO", "ZMAPINFO"):
                t = l.data.decode("latin1", "replace")
                for m in re.finditer(r'(?im)^\s*map\s+(\w+)\s+(?:lookup\s+)?"([^"]*)"', t):
                    names[m.group(1).upper()] = m.group(2)
    return names


def make_mapper(d64, wads):
    """TextureMapper, plus the sources' own art for image matching of names the table does not
    know (custom PWAD textures).  Image matching needs a PLAYPAL, normally the IWAD's (--iwad)."""
    pal = None
    for w in wads:
        l = w.get("PLAYPAL")
        if l is not None:
            pal = images.read_playpal(l.data)
    src = PCTextureSource(wads, pal) if pal else None
    return TextureMapper(d64, source=src)


def sort_maps(names):
    def key(n):
        m = re.match(r"E(\d)M(\d)$", n)
        if m:
            return (0, int(m.group(1)), int(m.group(2)), n)
        m = re.match(r"MAP(\d+)$", n)
        if m:
            return (1, int(m.group(1)), 0, n)
        return (2, 0, 0, n)
    return sorted(names, key=key)


def convert_maps(d64, wads, maps=None, first=1, outdir=None, preview=False, sky=None, music=None,
                 keep_mp_starts=False, add_mp_starts=False, deathmatch=False, names=None, log=print):
    """Convert source maps to Doom 64 MAPnn lumps numbered from `first`.

    sky: None (cycle through the 11 Doom 64 skies) or 1-11.
    music: None or a Doom 64 music sequence (93-112); only engines that read a map list use it.
    keep_mp_starts: keep coop/deathmatch starts (types 2-4, 11).  The stock engine has one player
        and stops with "P_SpawnMapThing: Unknown type" on them, so they are dropped by default.
    add_mp_starts: also place coop/deathmatch starts where the map has too few (implies keep).
    deathmatch: maps meant for deathmatch only (locked Hexen-format doors lose their keys, since
        keys do not spawn in deathmatch)."""
    src = source_maps(wads)
    if not maps:
        maps = sort_maps(src.keys())
    tm = make_mapper(d64, wads)
    titles = map_names(wads)
    titles.update(names or {})
    conv = Converter(d64, tm)
    if outdir:
        os.makedirs(outdir, exist_ok=True)
    out = []
    for i, name in enumerate(maps):
        name = name.upper()
        if name not in src:
            log("  %s: not found in the source WADs, skipped" % name)
            continue
        t0 = time.time()
        num = first + i
        sky_i = sky or (i % 11) + 1
        mus = music if music is not None else 93 + (i * 7) % 20
        pc = PCMap.from_lumps(name, src[name])
        conv.opts = {"secret_target": 0, "dm_only": deathmatch}
        m, rep = conv.convert(pc, num, sky_i, mus, "MAP%02d" % num)
        added = None
        if add_mp_starts:
            from .starts import place_starts
            added = place_starts(m, d64=d64, mapname="MAP%02d" % num)
            if added["added"]:
                rep.fixes.append("added %d multiplayer start(s)" % len(added["added"]))
        elif not keep_mp_starts:
            n0 = len(m.things)
            m.things = [t for t in m.things if t.type not in MP_START_TYPES]
            if len(m.things) != n0:
                rep.fixes.append("dropped %d coop/deathmatch start(s): stock Doom 64 has one player "
                                 "(--keep-mp-starts keeps them for a multiplayer engine)" % (n0 - len(m.things)))
        # every remaining start must fit the 19-unit Doom 64 player box (PC Doom tests 16)
        sfix = fix_starts(m, "MAP%02d" % num)
        for r in sfix:
            (rep.fixes if r["action"] != "unfixed" else rep.warnings).append("start " + describe_fix(r))
        auto = autofix(m, rep, conv, d64)
        v = validate(m, len(d64.textures))
        vi = limits.visibility_estimate(m)
        lim = limits.check(m, known_types=d64_known_types(), vis=vi)
        lump = m.to_lump(compress=True)
        raw = m.to_raw()
        est, _ = m.memory_estimate()
        entry = {
            "lump": "MAP%02d" % num, "mapnum": num, "source_map": name, "name": titles.get(name, name),
            "music": mus, "sky": sky_i, "sky_flat": SKY_FLATS[sky_i - 1], "sky_desc": SKY_DESC.get(sky_i, ""),
            "size": {"raw": len(raw), "compressed": len(lump.data), "zone_estimate": est},
            "stats": v["stats"], "visibility": vi,
            "fixes": rep.fixes + auto,
            "warnings": rep.warnings + v["warnings"] + ["%s: %s" % (c, msg) for sev, c, msg in lim if sev != "error"],
            "errors": v["errors"] + ["%s: %s" % (c, msg) for sev, c, msg in lim if sev == "error"],
            "dropped_things": rep.dropped_things, "dropped_specials": rep.dropped_specials,
            "approximated_specials": rep.approx_specials,
            "textures_guessed": rep.unresolved_textures,
            "starts_added": added["added"] if added else [],
            "starts_fixed": sfix,
        }
        if outdir:
            with open(os.path.join(outdir, "MAP%02d.lmp" % num), "wb") as f:
                f.write(lump.data)
            if preview:
                from .preview import render_map
                pdir = os.path.join(outdir, "preview")
                os.makedirs(pdir, exist_ok=True)
                render_map(m, d64, os.path.join(pdir, "MAP%02d_%s.png" % (num, name)),
                           title="MAP%02d %s" % (num, entry["name"]), marks=entry["starts_added"])
        log("  %-6s -> MAP%02d %-28s %6d B  %4d lines %4d subsectors  errors=%d warnings=%d  %.1fs" % (
            name, num, '"%s"' % entry["name"], len(lump.data), len(m.lines), len(m.ssectors),
            len(entry["errors"]), len(entry["warnings"]), time.time() - t0))
        for r in sfix:
            log("           start " + describe_fix(r))
        entry["_map"] = m
        entry["_lump"] = lump
        out.append(entry)
    if outdir:
        with open(os.path.join(outdir, "report.json"), "w") as f:
            json.dump([{k: v for k, v in e.items() if not k.startswith("_")} for e in out], f, indent=1)
    return out


def autofix(m, rep, conv, d64):
    """Limit-driven automatic changes after conversion.  Returns list of fix descriptions."""
    fixes = []
    # too many potentially visible subsectors: rebuild the BSP with fewer splits
    vi = limits.visibility_estimate(m, samples=48)
    if vi["max_subsectors"] > limits.VIS_SUBSECTOR_BUDGET:
        import copy
        best = (vi["max_subsectors"], len(m.ssectors), None)
        for w in (24, 64):
            trial = copy.deepcopy(m)
            # BSP output is rebuilt from lines/sides/vertexes, so drop old split vertices first
            conv.build_bsp(trial, rep, split_weight=w)
            v2 = limits.visibility_estimate(trial, samples=48)
            if (v2["max_subsectors"], len(trial.ssectors)) < best[:2]:
                best = (v2["max_subsectors"], len(trial.ssectors), (w, trial))
        if best[2]:
            w, trial = best[2]
            for k in ("vx", "vy", "segs", "ssectors", "leafs", "nodes", "blockmap", "reject", "lines"):
                setattr(m, k, getattr(trial, k))
            fixes.append("BSP rebuilt with split cost %d: estimated visible subsectors %d -> %d" % (
                w, vi["max_subsectors"], best[0]))
    # too many things potentially visible: drop purely decorative things
    deco = set(range(1005, 1050)) - {1042, 1043, 1044}
    vi = limits.visibility_estimate(m, samples=48)
    if vi["max_sprites"] > limits.MAXVISSPRITES:
        before = len(m.things)
        m.things = [t for t in m.things if t.type not in deco]
        fixes.append("dropped %d decorative things (estimated %d visible sprites > %d)" % (
            before - len(m.things), vi["max_sprites"], limits.MAXVISSPRITES))
    return fixes


def mpinfo_text(title, entries, flags="both"):
    """MPINFO lump for engines that read an episode list (the Doom 64 splitscreen mod)."""
    lines = ['episode "%s" %d %d %s' % (title, entries[0]["mapnum"], entries[-1]["mapnum"], flags)]
    for i, e in enumerate(entries):
        nxt = entries[i + 1]["mapnum"] if i + 1 < len(entries) else 0
        lines.append('map %d "%s" music %d next %d secret 0' % (e["mapnum"], e["name"].replace('"', "'"),
                                                                 e["music"], nxt))
    return "\r\n".join(lines) + "\r\n"


def build_wad(d64_wad, out_path, entries, mpinfo=None, log=print):
    """Copy DOOM64.WAD with the converted maps in it.  An existing MAPnn is replaced in place;
    new numbers are inserted after the last map with a lower number.  mpinfo: optional MPINFO text."""
    wad = Wad.load(d64_wad, n64=True)
    ismap = lambda n: re.match(r"MAP\d\d$", n) is not None
    for e in sorted(entries, key=lambda e: e["mapnum"]):
        lump = e["_lump"]
        idx = wad.index(lump.name)
        if idx >= 0:
            wad.lumps[idx] = lump
            continue
        maps = [i for i, l in enumerate(wad.lumps) if ismap(l.name)]
        lower = [i for i in maps if wad.lumps[i].name < lump.name]
        at = (max(lower) + 1) if lower else (maps[0] if maps else len(wad.lumps))
        wad.lumps.insert(at, lump)
    if mpinfo:
        l = Lump("MPINFO", mpinfo.encode("ascii", "replace"))
        idx = wad.index("MPINFO")
        if idx >= 0:
            wad.lumps[idx] = l
        else:
            last = max(i for i, x in enumerate(wad.lumps) if ismap(x.name))
            wad.lumps.insert(last + 1, l)
    wad.save(out_path, align=4)
    log("wrote %s (%d lumps, %d bytes)" % (out_path, len(wad.lumps), os.path.getsize(out_path)))


def d64_known_types():
    global DOOM64_KNOWN_TYPES
    if DOOM64_KNOWN_TYPES is None:
        p = os.path.join(DATA_DIR, "doom64_doomednums.json")
        DOOM64_KNOWN_TYPES = (set(json.load(open(p))["types"]) | {0}) if os.path.exists(p) else None
    return DOOM64_KNOWN_TYPES
