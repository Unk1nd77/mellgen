# mellgen

Сюжетные мем-ролики с Меллом в стиле TikTok-«сезонов мелстройности» (общага, баня, Мурино…): вырезанные
фигурки из реальных футажей говорят реальными фразами внутри места и разыгрывают историю с концовкой-действием.
Цель — автономность: идеи, сценарии и проверка делаются агентами, владелец смотрит только готовое.

**Быстро много роликов — серийный режим** (основной с 24.10): агент series-writer пишет 30 сценариев по примерам
(refs/liked), `tools/series.py check|render|liked` проверяет, собирает по 2 одновременно и делает gallery.html,
владелец отмечает годные, они становятся примерами следующей серии. Серия s1: 30 роликов за 9 минут.

**Медленно и по одному: навык make-video** (.claude/skills/make-video/SKILL.md) — цепочка агентов .claude/agents/:
шутник → отборщик → сценарист-постановщик → слепой судья. Приём взят из videogen (~/Downloads/videogen):
у каждого агента одна работа, брак возвращается тому же агенту с причиной, судья не видит заметок.

## Карта
```
bible/         taste.md — вкус владельца (единственный источник правил качества) · seasons.md — сезоны и механики
               шуток · told.md — что уже сделано
catalog/       clips.md — все футажи-фигурки с фразами и временем слов (собирает tools/catalog.py) ·
               places.yaml — фоны и места на них · notes.yaml — пометки владельца к футажам ·
               figures.json, words.json — замеры (tools/figures.py, tools/transcribe.py) · sheets/ — листы-картинки
engine/        stage.py — сценарий словами → координаты (раскладка, проверки) · puppet.py — рендер ffmpeg
tools/         review.py (кадры + whisper), sheets.py, catalog.py, figures.py, transcribe.py, wm.py (фоны с Wikimedia), coal.py
refs/          approved/ — эталоны владельца (кадры + как звучат) · stage/ — сценарии на языке постановщика ·
               scenarios/ — старые сценарии с координатами (23–24.10)
assets/bg/     фоны (CREDITS.md — авторы)
old/           архив временной папки сессии 23–24.10 (не в git): старые движки, футажи-исследования, ролики out3/
work/          прогоны (не в git)
```
Футажи лежат в сайте Бурмалды `~/Downloads/sand-jar/site/memes` (другой проект, только чтение; путь — engine/paths.py,
можно переопределить MELLGEN_MEMES).

## Запуск
```bash
.venv/bin/python -m engine.stage <сценарий.yaml> [--check]
.venv/bin/python tools/review.py work/videos/<name>
```
Нужны ffmpeg (с libvpx), rsvg-convert, Python из .venv (mlx-whisper, pillow, pyyaml).

## Правила
- Коммиты — от Unk1nd77 <d.a.shahov1@gmail.com>, по ходу работы, локально. Push и выкладка — только по команде.
- Чужие футажи и готовые ролики в git не кладём (work/, old/, out/ — вне git).
- Фоны с Wikimedia: автора и лицензию — в assets/bg/CREDITS.md сразу при скачивании.
- Правка движка проверяется на эталоне refs/stage/31_obshaga.yaml.
- Звук на слух не слушает никто из агентов — владельцу говорить об этом.
