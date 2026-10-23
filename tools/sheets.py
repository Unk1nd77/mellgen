"""Листы-картинки для агентов: фоны с сеткой и все футажи-фигурки с номерами.

Запуск: .venv/bin/python tools/sheets.py
Пишет catalog/sheets/bg_*.png и catalog/sheets/clips_*.png (в git не идут — пересобираются).
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine.paths import MEMES, SITE  # noqa: E402

OUT = os.path.join(ROOT, "catalog", "sheets")
CACHE = os.path.join(ROOT, "work", "thumbs")
os.makedirs(OUT, exist_ok=True); os.makedirs(CACHE, exist_ok=True)
FONT = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 22)
BIG = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 40)


def cover(img, w, h):
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)))
    l, t = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((l, t, l + w, t + h))


def bg_sheets():
    """каждый фон — как он ляжет в кадр 720x1280, с сеткой: подписи — координаты x и y"""
    names = sorted(f for f in os.listdir(os.path.join(ROOT, "assets", "bg")) if f.endswith((".jpg", ".png")))
    tiles = []
    for f in names:
        im = cover(Image.open(os.path.join(ROOT, "assets", "bg", f)).convert("RGB"), 720, 1280)
        d = ImageDraw.Draw(im)
        for x in range(0, 721, 120):
            d.line([(x, 0), (x, 1280)], fill=(255, 230, 0), width=2)
            d.text((x + 4, 1240), str(x), font=FONT, fill=(255, 230, 0), stroke_width=2, stroke_fill="black")
        for y in range(0, 1281, 160):
            d.line([(0, y), (720, y)], fill=(255, 230, 0), width=2)
            d.text((4, y + 4), str(y), font=FONT, fill=(255, 230, 0), stroke_width=2, stroke_fill="black")
        d.text((140, 30), os.path.splitext(f)[0], font=BIG, fill="red", stroke_width=4, stroke_fill="white")
        tiles.append(im.resize((360, 640)))
    for n in range(0, len(tiles), 8):
        sheet = Image.new("RGB", (360 * 4, 640 * 2), "white")
        for i, t in enumerate(tiles[n:n + 8]):
            sheet.paste(t, ((i % 4) * 360, (i // 4) * 640))
        sheet.save(os.path.join(OUT, f"bg_{n // 8 + 1}.png"))


def clip_sheets():
    """первый кадр каждого футажа с прозрачностью — кто на нём и как он стоит"""
    items = json.load(open(os.path.join(MEMES, "memes.json")))["items"]
    ids = sorted(k for k, v in items.items() if v.get("alpha"))
    tiles = []
    for cid in ids:
        png = os.path.join(CACHE, cid + ".png")
        if not os.path.exists(png):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-c:v", "libvpx-vp9", "-ss", "0.3", "-i",
                            os.path.join(SITE, items[cid]["alpha"]["webm"]), "-frames:v", "1", png], check=True)
        fig = Image.open(png).convert("RGBA")
        fig.thumbnail((230, 230))
        tile = Image.new("RGB", (240, 290), (150, 160, 170))
        tile.paste(fig, ((240 - fig.width) // 2, 255 - fig.height), fig)
        d = ImageDraw.Draw(tile)
        d.text((6, 4), cid, font=FONT, fill="yellow", stroke_width=3, stroke_fill="black")
        title = (items[cid].get("t") or "")[:24]
        d.rectangle((0, 260, 240, 290), fill="black")
        d.text((4, 263), title, font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 18), fill="white")
        tiles.append(tile)
    for n in range(0, len(tiles), 30):
        sheet = Image.new("RGB", (240 * 6, 290 * 5), "white")
        for i, t in enumerate(tiles[n:n + 30]):
            sheet.paste(t, ((i % 6) * 240, (i // 6) * 290))
        sheet.save(os.path.join(OUT, f"clips_{n // 30 + 1}.png"))


bg_sheets()
clip_sheets()
print("готово:", sorted(os.listdir(OUT)))
