from PIL import Image, ImageDraw, ImageFont
import os

OUT = os.path.join(os.path.dirname(__file__), "june.ico")

# 256x256 JUNE logo: gradient circle with "J" letter
size = 256
img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

# Background gradient circle (deep blue -> purple)
for i in range(size // 2, 0, -1):
    t = i / (size // 2)
    r = int(20 * (1 - t) + 110 * t)
    g = int(40 * (1 - t) + 60 * t)
    b = int(120 * (1 - t) + 180 * t)
    d.ellipse(
        [size // 2 - i, size // 2 - i, size // 2 + i, size // 2 + i],
        fill=(r, g, b, 255),
    )

# Inner accent ring
d.ellipse(
    [size // 4, size // 4, size * 3 // 4, size * 3 // 4],
    outline=(255, 255, 255, 60),
    width=4,
)

# Draw a big "J"
try:
    font = ImageFont.truetype("segoeui.ttf", 160)
except Exception:
    font = ImageFont.load_default()

text = "J"
bbox = d.textbbox((0, 0), text, font=font)
tw = bbox[2] - bbox[0]
th = bbox[3] - bbox[1]
d.text(
    ((size - tw) // 2 - bbox[0], (size - th) // 2 - bbox[1] + 10),
    text,
    font=font,
    fill=(255, 255, 255, 255),
)

# Save as multi-size ICO
img.save(OUT, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
print("JUNE icon created:", OUT)
