"""Build the showcase WAD: the maps listed in showcase/maps.json, converted into a copy of a
DOOM64.WAD as MAP40 onward, with an MPINFO episode so the Doom 64 splitscreen mod can start them
in coop (that is how the screenshots were taken).

    python showcase/tools/build_showcase_wad.py --d64 DOOM64.WAD --base SPLITSCREEN_DOOM64.WAD \
        --iwads "E:/Doom" --pwads "E:/wads" --out SHOWCASE.WAD
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

from d64conv import api                       # noqa: E402
from d64conv.d64data import D64Data           # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--d64", required=True, help="original DOOM64.WAD (texture set)")
    ap.add_argument("--base", help="WAD to insert into (default: --d64)")
    ap.add_argument("--iwads", required=True, help="folder with DOOM.WAD / DOOM2.WAD")
    ap.add_argument("--pwads", default="", help="folder with the PWADs named in maps.json")
    ap.add_argument("--out", required=True)
    ap.add_argument("--reports")
    a = ap.parse_args()
    spec = json.load(open(os.path.join(os.path.dirname(HERE), "maps.json")))
    d64 = D64Data(a.d64)
    entries = []
    num = spec["first"]
    for grp in spec["groups"]:
        paths = [os.path.join(a.iwads, grp["iwad"])] + [os.path.join(a.pwads, p) for p in grp.get("pwads", [])]
        wads = api.load_sources(paths)
        maps = [m["map"] for m in grp["maps"]]
        out = api.convert_maps(d64, wads, maps, num, outdir=a.reports and os.path.join(a.reports, grp["id"]),
                               keep_mp_starts=True, names={m["map"]: "%s %s" % (grp["label"], m["map"])
                                                           for m in grp["maps"]})
        entries += out
        num += len(out)
    api.build_wad(a.base or a.d64, a.out, entries, mpinfo=api.mpinfo_text("Converter showcase", entries))
    json.dump([{k: v for k, v in e.items() if not k.startswith("_") and k in
                ("lump", "mapnum", "source_map", "name", "stats", "fixes", "warnings", "errors")} for e in entries],
              open(os.path.splitext(a.out)[0] + ".json", "w"), indent=1)


if __name__ == "__main__":
    main()
