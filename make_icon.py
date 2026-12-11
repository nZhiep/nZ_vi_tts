"""Tao assets/logo.png + assets/icon.ico + static/logo.png tu anh logo goc (assets/logo-src.webp).
Cat o vuong bo goc ra khoi nen trang, lam trong suot 4 goc. Chay: py make_icon.py (can Pillow)."""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).parent
src = Image.open(ROOT / "assets" / "logo-src.webp").convert("RGBA")
flat = Image.new("RGBA", src.size, (255, 255, 255, 255)); flat.alpha_composite(src)   # ghép lên nền trắng (ảnh gốc có thể trong suốt)
# bbox của phần "tối" (ô vuông navy) trên nền trắng
g = flat.convert("L").point(lambda v: 255 if v < 150 else 0)
x0, y0, x1, y1 = g.getbbox()
side = max(x1 - x0, y1 - y0)
cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
box = (cx - side // 2, cy - side // 2, cx - side // 2 + side, cy - side // 2 + side)
sq = src.crop(box)

N = 1024
sq = sq.resize((N, N), Image.LANCZOS)
mask = Image.new("L", (N * 2, N * 2), 0)                       # vẽ gấp đôi rồi thu nhỏ cho mép mịn
ImageDraw.Draw(mask).rounded_rectangle((0, 0, N * 2 - 1, N * 2 - 1), radius=int(N * 2 * 0.225), fill=255)
mask = mask.resize((N, N), Image.LANCZOS)
sq.putalpha(mask)

(ROOT / "assets").mkdir(exist_ok=True)
sq.resize((512, 512), Image.LANCZOS).save(ROOT / "assets" / "logo.png")
sq.resize((256, 256), Image.LANCZOS).save(ROOT / "static" / "logo.png")
sq.save(ROOT / "assets" / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("ok", box, side)
