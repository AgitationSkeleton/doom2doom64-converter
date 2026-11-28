"""Edit the saved settings (cartridge EEPROM, Project64 .eep file) of the Doom 64 splitscreen mod
used for the showcase: pick the level and the display options before a scripted run.

    python set_settings.py SAVED.eep OUT.eep mode=1 numplayers=1 episode=2 map=40 brightness=100 statusbar=0

Offsets follow settings_t in the mod's i_settings.c (big-endian, checksum recomputed).
"""
import sys, struct
def cks(b):
    s=0x1234567
    for x in b: s=((s<<5)+(s>>27)+x)&0xffffffff
    return s
src,dst=sys.argv[1],sys.argv[2]
kv=dict(a.split("=") for a in sys.argv[3:])
d=bytearray(open(src,"rb").read())
assert struct.unpack_from(">I",d,0xC4)[0]==cks(d[:0xC4]), "checksum layout mismatch"
off={"mode":0x08,"numplayers":0x0C,"episode":0x38,"map":0x3C,"brightness":0x98,"statusbar":0xA8,"messages":0xA4}
for k,v in kv.items(): struct.pack_into(">i",d,off[k],int(v))
struct.pack_into(">I",d,0xC4,cks(d[:0xC4]))
open(dst,"wb").write(d); print("ok", kv)
