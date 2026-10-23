"""Меряет каждый футаж с прозрачностью: размер файла и где в нём видна фигура (за всё время клипа).

Запуск: .venv/bin/python tools/figures.py  →  catalog/figures.json
{id: {"w", "h", "dur", "box": [x0, y0, x1, y1] — доли кадра, где фигура бывает видна за весь клип,
       "frames": [рамка или null через каждые 0,25 с]}}
По этой рамке engine/stage.py ставит фигуры так, чтобы они не накладывались и не вылезали за кадр.
"""
import json, os, subprocess, sys, tempfile
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine.paths import MEMES, SITE  # noqa: E402

out = os.path.join(ROOT, "catalog", "figures.json")
items = json.load(open(os.path.join(MEMES, "memes.json")))["items"]
res = json.load(open(out)) if os.path.exists(out) else {}
res = {k: v for k, v in res.items() if "frames" in v}
for cid, it in sorted(items.items()):
    if not it.get("alpha") or cid in res:
        continue
    src = os.path.join(SITE, it["alpha"]["webm"])
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height:format=duration", "-of", "json", src], capture_output=True, text=True)
    pj = json.loads(probe.stdout)
    w, h = pj["streams"][0]["width"], pj["streams"][0]["height"]
    dur = float(pj["format"].get("duration", 0) or 0)
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-i", src, "-vf", "fps=4",
                        os.path.join(td, "%04d.png")], check=True)
        x0 = y0 = 1.0; x1 = y1 = 0.0
        frames = []
        for f in sorted(os.listdir(td)):
            a = Image.open(os.path.join(td, f)).convert("RGBA").getchannel("A").point(lambda v: 255 if v > 60 else 0)
            # срезаем по 3 px с краёв, как движок
            a = a.crop((3, 3, a.width - 3, a.height - 3))
            bb = a.getbbox()
            if not bb:
                frames.append(None)
                continue
            frames.append([round(bb[0] / a.width, 3), round(bb[1] / a.height, 3),
                           round(bb[2] / a.width, 3), round(bb[3] / a.height, 3)])
            x0, y0 = min(x0, bb[0] / a.width), min(y0, bb[1] / a.height)
            x1, y1 = max(x1, bb[2] / a.width), max(y1, bb[3] / a.height)
    res[cid] = {"w": w, "h": h, "dur": round(dur, 2), "box": [round(v, 3) for v in (x0, y0, x1, y1)],
                "frames": frames}
    json.dump(res, open(out, "w"), ensure_ascii=False, indent=0)
    print(cid, res[cid]["box"], flush=True)
print("всего", len(res))
