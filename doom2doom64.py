#!/usr/bin/env python3
"""doom2doom64 - convert Doom / Doom II maps into native Doom 64 (Nintendo 64) maps.

  python doom2doom64.py extract  --rom "Doom 64 (USA).z64" --out DOOM64.WAD
  python doom2doom64.py convert  --d64 DOOM64.WAD --iwad DOOM2.WAD [--pwad my.wad] [--maps MAP01,MAP02]
                                 [--first 1] --out outdir [--preview]
  python doom2doom64.py build    --d64 DOOM64.WAD --iwad DOOM2.WAD [--pwad my.wad] [--maps ...]
                                 [--first 1] --out NEW_DOOM64.WAD
  python doom2doom64.py validate --wad NEW_DOOM64.WAD [--d64 DOOM64.WAD] [--maps MAP01,...]
  python doom2doom64.py clearance --wad NEW_DOOM64.WAD [--maps MAP01,...]
  python doom2doom64.py list     --iwad DOOM2.WAD [--pwad my.wad]

The DOOM64.WAD comes from your own ROM (extract).  Doom/Doom II data comes from your own IWAD and
PWADs.  Nothing from any game is included with this program.
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from d64conv import api                       # noqa: E402
from d64conv.d64data import D64Data           # noqa: E402
from d64conv.n64map import N64Map             # noqa: E402
from d64conv.wad import Wad                   # noqa: E402
from d64conv.validate import validate         # noqa: E402
from d64conv import limits                    # noqa: E402

# Where DOOM64.WAD sits in each known big-endian (.z64) ROM: (offset, length).
ROMS = {"NDME": {0x00: (0x63D10, 0x5D18B0)}}      # Doom 64 (USA) v1.0


def sources(a):
    paths = ([a.iwad] if a.iwad else []) + (a.pwad or [])
    if not paths:
        sys.exit("give --iwad and/or --pwad")
    return paths


def maps_arg(a):
    return [m.strip().upper() for m in a.maps.split(",")] if a.maps else None


def cmd_extract(a):
    rom = open(a.rom, "rb").read()
    if rom[:4] == b"\x37\x80\x40\x12":                     # .v64 (byte-swapped)
        rom = b"".join(rom[i + 1:i + 2] + rom[i:i + 1] for i in range(0, len(rom), 2))
    elif rom[:4] == b"\x40\x12\x37\x80":                   # .n64 (little-endian words)
        rom = b"".join(rom[i:i + 4][::-1] for i in range(0, len(rom), 4))
    code, ver = rom[0x3B:0x3F].decode("latin1", "replace"), rom[0x3F]
    where = ROMS.get(code, {}).get(ver)
    if where is None:
        sys.exit("unknown ROM %s v1.%d: only Doom 64 (USA) v1.0 is known" % (code, ver))
    off, n = where
    wad = rom[off:off + n]
    if wad[:4] != b"IWAD":
        sys.exit("no IWAD header at 0x%X: not a Doom 64 (USA) v1.0 ROM?" % off)
    open(a.out, "wb").write(wad)
    print("wrote %s (%d bytes)" % (a.out, len(wad)))
    return 0


def convert(a, outdir):
    d64 = D64Data(a.d64)
    wads = api.load_sources(sources(a))
    print("converting from %s" % ", ".join(os.path.basename(p) for p in sources(a)))
    entries = api.convert_maps(d64, wads, maps_arg(a), a.first, outdir=outdir, preview=a.preview,
                               sky=a.sky, music=a.music, keep_mp_starts=a.keep_mp_starts,
                               add_mp_starts=a.add_mp_starts, deathmatch=a.deathmatch)
    bad = sum(len(e["errors"]) for e in entries)
    print("%d map(s) converted, %d structural error(s)" % (len(entries), bad))
    return entries, bad


def cmd_convert(a):
    _, bad = convert(a, a.out)
    return 1 if bad else 0


def cmd_build(a):
    entries, bad = convert(a, a.reports)
    if not entries:
        return 1
    mp = api.mpinfo_text(a.mpinfo, entries) if a.mpinfo else None
    api.build_wad(a.d64, a.out, entries, mpinfo=mp)
    return 1 if bad else 0


def cmd_validate(a):
    d64 = D64Data(a.d64) if a.d64 else None
    w = Wad.load(a.wad, n64=True)
    ntex = len(d64.textures) if d64 else None
    if ntex is None:
        names = w.names()
        ntex = names.index("T_END") - names.index("T_START") - 1
    names = maps_arg(a) or [l.name for l in w.lumps if l.name.startswith("MAP") and l.name[3:].isdigit()]
    bad = 0
    for nm in names:
        t = time.time()
        m = N64Map.from_lump(w.get(nm), nm)
        r = validate(m, ntex)
        lim = limits.check(m, known_types=api.d64_known_types())
        bad += len(r["errors"])
        print("%s %s errors=%s warnings=%s limits=%s (%.1fs)" % (nm, r["stats"], r["errors"], r["warnings"],
                                                                [x[2] for x in lim], time.time() - t))
    return 1 if bad else 0


def cmd_clearance(a):
    from d64conv.clearance import check
    w = Wad.load(a.wad, n64=True)
    names = maps_arg(a) or [l.name for l in w.lumps if l.name.startswith("MAP") and l.name[3:].isdigit()]
    total = 0
    for nm in names:
        t = time.time()
        m = N64Map.from_lump(w.get(nm), nm)
        found = check(m)
        total += len(found)
        print("%s: %d finding(s) (%.1fs)" % (nm, len(found), time.time() - t))
        for f in found:
            print("   %-8s at (%d,%d): %s" % (f["kind"], f["where"][0], f["where"][1], f["detail"]))
    return 1 if total and a.strict else 0


def cmd_list(a):
    wads = api.load_sources(sources(a))
    src = api.source_maps(wads)
    titles = api.map_names(wads)
    for n in api.sort_maps(src):
        print(n, titles.get(n, ""))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("extract", help="copy DOOM64.WAD out of your Doom 64 ROM")
    e.add_argument("--rom", required=True)
    e.add_argument("--out", required=True)
    e.set_defaults(fn=cmd_extract)

    def conv_args(p):
        p.add_argument("--d64", required=True, help="DOOM64.WAD from your ROM (see extract)")
        p.add_argument("--iwad", help="DOOM.WAD / DOOM2.WAD / TNT.WAD / PLUTONIA.WAD (maps, palette, textures)")
        p.add_argument("--pwad", action="append", help="PWAD with maps (repeatable; later ones win)")
        p.add_argument("--maps", help="comma list, e.g. MAP01,MAP07 or E1M1,E1M2 (default: all, in order)")
        p.add_argument("--first", type=int, default=1, help="Doom 64 map number of the first map (default 1)")
        p.add_argument("--sky", type=int, choices=range(1, 12), metavar="1-11",
                       help="Doom 64 sky for every map (default: cycle through all 11)")
        p.add_argument("--music", type=int, help="Doom 64 music sequence 93-112 for every map")
        p.add_argument("--keep-mp-starts", action="store_true",
                       help="keep coop/deathmatch starts (only for multiplayer-capable engines)")
        p.add_argument("--add-mp-starts", action="store_true",
                       help="keep them and add coop/deathmatch starts where missing")
        p.add_argument("--deathmatch", action="store_true", help="maps are deathmatch-only")
        p.add_argument("--preview", action="store_true", help="write top-down PNG previews")

    c = sub.add_parser("convert", help="write MAPnn.lmp lumps, report.json and previews")
    conv_args(c)
    c.add_argument("--out", required=True, help="output directory")
    c.set_defaults(fn=cmd_convert)

    b = sub.add_parser("build", help="write a copy of DOOM64.WAD with the converted maps in it")
    conv_args(b)
    b.add_argument("--out", required=True, help="new WAD file")
    b.add_argument("--reports", help="also write lumps, report.json and previews here")
    b.add_argument("--mpinfo", metavar="TITLE", help="add an MPINFO episode list (splitscreen mod)")
    b.set_defaults(fn=cmd_build)

    v = sub.add_parser("validate", help="structural and limit checks of every MAPnn in an N64 WAD")
    v.add_argument("--wad", required=True)
    v.add_argument("--d64", help="original DOOM64.WAD (texture count); default: read from --wad")
    v.add_argument("--maps")
    v.set_defaults(fn=cmd_validate)

    k = sub.add_parser("clearance", help="places the PC player reaches that the bigger Doom 64 player cannot")
    k.add_argument("--wad", required=True)
    k.add_argument("--maps")
    k.add_argument("--strict", action="store_true", help="exit 1 when anything is found")
    k.set_defaults(fn=cmd_clearance)

    li = sub.add_parser("list", help="list the maps in the source WADs")
    li.add_argument("--iwad")
    li.add_argument("--pwad", action="append")
    li.set_defaults(fn=cmd_list)

    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
