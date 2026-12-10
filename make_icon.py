"""Tao assets/icon.ico (va icon.png): o vuong bo goc, nen gradient tim-xanh, bong thoai co song am. Chay: py make_icon.py (can Pillow)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

S = 1024                                   # vẽ lớn rồi thu nhỏ cho mịn
OUT = Path(__file__).parent / "assets"; OUT.mkdir(exist_ok=True)

def gradient(size, c1, c2):
    g = Image.new("RGB", (size, size)); px = g.load()
    for y in range(size):
        for x in range(size):
            t = (x * 0.35 + y * 0.65) / size
            px[x, y] = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
    return g

bg = gradient(S, (110, 80, 255), (20, 190, 230))            # tím → xanh ngọc
mask = Image.new("L", (S, S), 0); ImageDraw.Draw(mask).rounded_rectangle((40, 40, S - 40, S - 40), radius=230, fill=255)
img = Image.new("RGBA", (S, S), (0, 0, 0, 0)); img.paste(bg, (0, 0), mask)

# bóng mờ dưới bong bóng thoại
sh = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
bub = (190, 230, S - 190, 640)
d.rounded_rectangle((bub[0], bub[1] + 22, bub[2], bub[3] + 22), radius=120, fill=(0, 0, 60, 110))
d.polygon([(330, 622), (330, 800), (520, 622)], fill=(0, 0, 60, 110))
img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(26)))

# bong bóng thoại trắng
d = ImageDraw.Draw(img)
d.rounded_rectangle(bub, radius=120, fill=(255, 255, 255, 255))
d.polygon([(330, 600), (330, 790), (530, 600)], fill=(255, 255, 255, 255))

# sóng âm trong bong bóng (5 thanh)
hs = [90, 190, 270, 170, 80]; w = 62; gap = 40
x0 = (S - (len(hs) * w + (len(hs) - 1) * gap)) // 2; cy = (bub[1] + bub[3]) // 2
for i, h in enumerate(hs):
    x = x0 + i * (w + gap)
    d.rounded_rectangle((x, cy - h // 2, x + w, cy + h // 2), radius=w // 2, fill=(88, 70, 235, 255))

img.save(OUT / "icon.png")
img.save(OUT / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("ok", OUT)
