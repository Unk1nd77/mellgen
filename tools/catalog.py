"""Собирает catalog/clips.md — список всех футажей-фигурок: что в кадре, что говорят (со временем слов),
сколько длится, и пометки владельца (catalog/notes.yaml). Плюс музыка для фона.

Запуск: .venv/bin/python tools/catalog.py
"""
import json, os, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine.paths import MEMES, WORDS  # noqa: E402

items = json.load(open(os.path.join(MEMES, "memes.json")))["items"]
words = json.load(open(WORDS))
figs = json.load(open(os.path.join(ROOT, "catalog", "figures.json")))
notes = yaml.safe_load(open(os.path.join(ROOT, "catalog", "notes.yaml"))) or {}

out = ["# Футажи-фигурки",
       "",
       "Собрано tools/catalog.py — не править руками. Лица — на catalog/sheets/clips_*.png.",
       "Колонки: id · что в кадре · сказанное (число — секунда начала слова) · длина, с · форма фигуры · пометка.",
       "«форма» — ширина видимой фигуры к её высоте: >1 широкая (сидит, разводит руками), <0.7 узкая.",
       "Фраза в сценарии задаётся куском текста отсюда — движок сам найдёт время начала и конца.",
       ""]
for cid in sorted(figs):
    it, f = items[cid], figs[cid]
    x0, y0, x1, y1 = f["box"]
    shape = (x1 - x0) * f["w"] / max(1e-6, (y1 - y0) * f["h"])
    said = " ".join(f'{w["w"]}({w["s"]:g})' for w in words.get(cid, []))
    note = notes.get(cid, "")
    out.append(f"- **{cid}** · {it.get('t', '')} · {said or '— без слов'} · {f['dur']:g} · {shape:.2f}"
               + (f" · ⚠ {note}" if note else ""))
out += ["", "# Музыка (поле music сценария)", ""]
for cid, it in sorted(items.items()):
    if it.get("k") == "sound" and not it.get("p"):
        out.append(f"- **{cid}** · {it.get('t', '')} · {it.get('d')} с")
out += ["", "Звуки-эффекты (engine/sfx): " + ", ".join(sorted(os.path.splitext(f)[0]
        for f in os.listdir(os.path.join(ROOT, "engine", "sfx"))))]
open(os.path.join(ROOT, "catalog", "clips.md"), "w").write("\n".join(out) + "\n")
print(len(figs), "футажей")
