"""Проверка готового ролика глазами и ушами — для судьи и для сценариста.

Запуск: .venv/bin/python tools/review.py work/videos/<name>
Пишет в work/videos/<name>/review/:
  sheet_N.png — кадры через каждые 0,5 с с отметкой времени (смотреть глазами);
  heard.txt   — что слышно в ролике (whisper по итоговому звуку, со временем слов);
  review.txt  — механические проверки: хвост после последней фразы, договорена ли она, длина.
Механические проверки — не оценка качества: смешно ли и логично ли, решает судья.
"""
import json, os, re, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine.paths import WORDS  # noqa: E402

d = os.path.abspath(sys.argv[1])
video = os.path.join(d, "out.mp4")
rv = os.path.join(d, "review"); os.makedirs(rv, exist_ok=True)
stage = json.load(open(os.path.join(d, "stage.json")))
words = json.load(open(WORDS))
FONT = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 26)

dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                           capture_output=True, text=True).stdout)

# --- кадры --- (старые листы удаляем: от прошлого, более длинного рендера оставался лишний лист)
for f in os.listdir(rv):
    if f.startswith("sheet_"):
        os.remove(os.path.join(rv, f))
with tempfile.TemporaryDirectory() as td:
    subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", "fps=2,scale=240:-2", os.path.join(td, "%04d.png")],
                   check=True)
    frames = sorted(os.listdir(td))
    per = 24
    for n in range(0, len(frames), per):
        sheet = Image.new("RGB", (240 * 8, 427 * 3), "white")
        for i, f in enumerate(frames[n:n + per]):
            im = Image.open(os.path.join(td, f)).convert("RGB")
            dr = ImageDraw.Draw(im)
            dr.text((6, 392), f"{(n + i) * 0.5:.1f}s", font=FONT, fill="yellow", stroke_width=3, stroke_fill="black")
            sheet.paste(im, ((i % 8) * 240, (i // 8) * 427))
        sheet.save(os.path.join(rv, f"sheet_{n // per + 1}.png"))

# --- слух ---
import mlx_whisper  # noqa: E402
said = " ".join(" ".join(w["w"] for w in words.get(b["say"][1], []) if b["say"][2] - 0.06 <= w["s"] <= b["say"][3])
               for b in stage["beats"] if b.get("say") and not b.get("mute"))
# слушаем дорожку голосов без музыки (её оставляет puppet), иначе whisper под музыку теряет слова
voices = os.path.join(ROOT, "work", "tmp", stage["name"], "joined.mov")
r = mlx_whisper.transcribe(voices if os.path.exists(voices) else video, path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language="ru",
                           word_timestamps=True, condition_on_previous_text=False)
heard = [(w["word"].strip(), round(w["start"], 2), round(w["end"], 2)) for s in r["segments"] for w in s.get("words", [])
         if 0.02 < w["end"] - w["start"] < 3 and len(w["word"]) < 25
         and not re.search(r"(?i)субтитр|dimatorzok|редактор субтитров|продолжение следует", w["word"])]   # нулевые и «лелелеле» — галлюцинации whisper
open(os.path.join(rv, "heard.txt"), "w").write("\n".join(f"{s:6.2f}–{e:6.2f}  {w}" for w, s, e in heard) + "\n")


def norm(w):
    return re.sub(r"[^a-zа-я0-9]", "", w.lower().replace("ё", "е"))


# последняя фраза по сценарию (хвост — без звука, его пропускаем)
last = None
for b in stage["beats"]:
    if b.get("say") and not b.get("mute"):
        last = b["say"]
notes = [f"длина ролика: {dur:.1f} с" + ("  ⚠ больше 45 с" if dur > 45 else "") + ("  ⚠ меньше 12 с" if dur < 12 else "")]
if last:
    _, cid, s, e = last
    want = [norm(w["w"]) for w in words.get(cid, []) if s - 0.06 <= w["s"] and w["e"] <= e + 0.2]
    want = [w for w in want if w]
    got = [norm(w) for w, _, _ in heard if norm(w)]
    # смех и междометия whisper не пишет словами — сверяем последние «настоящие» слова
    real = [w for w in want if not re.fullmatch(r"(а|х|ха|хa|ах|ы|э|о|м)+", w)]
    tail_words = real[-2:]
    found = all(any(t[:4] == g[:4] for g in got[-8:]) for t in tail_words) if tail_words else False
    notes.append(f"последняя фраза ({cid}): «{' '.join(want)}» — "
                 + ("конец слышен" if found else "⚠ конец НЕ слышен в последних словах ролика — проверь, договорена ли"))
if heard:
    tail = dur - heard[-1][2]
    notes.append(f"после последнего слова: {tail:.1f} с" + ("" if 1.2 <= tail <= 3.0 else
                 "  ⚠ нужен хвост 1,2–3 с: музыка громче, персонаж ещё двигается"))
open(os.path.join(rv, "review.txt"), "w").write("\n".join(notes) + "\n")
print("\n".join(notes))
print("кадры:", ", ".join(sorted(f for f in os.listdir(rv) if f.startswith("sheet"))))
