"""Side-by-side comparison image: PC original | Doom 64 conversion (each scaled to 640x480).

    python compose.py pc.ppm d64.png out.png "Doom E1M1"
"""
import sys
from PIL import Image, ImageDraw


def main():
    pc, d64, out, title = sys.argv[1:5]
    a = Image.open(pc).convert("RGB").resize((640, 480), Image.NEAREST)
    b = Image.open(d64).convert("RGB").resize((640, 480), Image.BILINEAR)
    im = Image.new("RGB", (1280 + 8, 480 + 28), (16, 16, 16))
    im.paste(a, (0, 28))
    im.paste(b, (648, 28))
    d = ImageDraw.Draw(im)
    d.text((6, 8), "%s - PC original (vanilla renderer)" % title, fill=(255, 220, 120))
    d.text((654, 8), "%s - converted, Doom 64 (N64, emulated, Brightness 100)" % title, fill=(255, 220, 120))
    im.save(out, optimize=True)


if __name__ == "__main__":
    main()
