# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow"]
# ///
from PIL import Image, ImageDraw, ImageFont
import sys
W, H = 400, 120
TEXT = "Подъезд 2 · квартиры 14–26"
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
SIZE = 34
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)
f = ImageFont.truetype(FONT, SIZE)
d.text((10, 40), TEXT, font=f, fill="black")
img.save(sys.argv[1] if len(sys.argv) > 1 else "label.png")
