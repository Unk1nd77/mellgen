"""Постановщик: сценарий словами → координаты для engine/puppet.py → готовый ролик.

Запуск: .venv/bin/python -m engine.stage <сценарий.yaml> [--check]
  --check  — только проверить и разложить, без рендера (быстро).
Ролик: work/videos/<name>/out.mp4, рядом stage.json (что ушло в puppet) и stage.txt (отчёт постановщика).

Сценарий (YAML):
  name: 51_lift                       # латиница, имя папки
  header: "Когда в Мурино сломался лифт"   # белая плашка сверху; *слово* — жёлтым
  music: s051                         # id из catalog/clips.md (раздел «Музыка»)
  music_vol: 0.26                     # 0.2–0.3
  cast:
    A: {label: "Курьер", idle: v043}            # idle — каким футажом стоит, пока молчит (кадр 0.3 с)
    B: {label: "Житель", idle: [n069, 0.2]}     # можно [футаж, секунда кадра]
  beats:
    - scene: room1                    # новое место (catalog/places.yaml); со 2-й сцены — растворение
      at: {A: bed, B: front_right}    # кто где стоит с начала сцены; остальных в кадре нет
      time: "3 недели спустя"         # надпись в углу (держится до смены; "" — убрать)
      say: {who: A, clip: v043, text: "Сыр, блядь, дай хотя бы хлеба"}
    - say: {who: B, clip: n026, text: "Ты на кого хлеб крошишь"}
      enter: {C: {to: front_left, from: left}}   # въехать (from: left|right|bottom|top)
    - hit: {who: B, target: A}        # удар v065: подход, удар со звуком, цель улетает с поворотом
                                      # (away: up — по умолчанию, down — вниз, side — вбок)
    - leave: {A: right}               # уйти за край: left|right|bottom|top
    - move: {A: front_left}           # перейти на другое место
    - fall: A                         # провалиться вниз
    - fly: A                          # улететь вверх с вращением
    - burn: A                         # сгореть: фигура тает, на её месте кучка углей
    - wait: 0.8                       # пауза: все стоят
    (в доле со scene можно tone: night | dawn — ночной/утренний свет на фон и фигуры)
    - prop: {img: train, from: [360, 600, 60], to: [360, 1700, 1300], time: 0.8, hit: A, at: 0.65, away: left}
                                      # предмет едет (растёт — на зрителя); hit — кого сбивает; move в той же доле — увернуться;
                                      # carry: true — уносит с собой (волна смывает); scream: true — сбитый кричит;
                                      # say в той же доле — предмет едет во время реплики
  Места — имя из places.yaml или [x, низ, высота] прямо в кадре 720x1280.
  В say вместо text можно from/to (секунды футажа). turn: {A: true} — отразить фигуру по горизонтали.
  idle: {A: v044} в доле — сменить, каким кадром роль стоит молча (тот же человек!). Немые футажи (гифки) в say
  можно: в доле будет тишина под музыку — задай from/to.
"""
import json, os, re, subprocess, sys
import yaml

from engine.paths import MEMES, ROOT, WORDS

W, H = 720, 1280
PUNCH = ("v065", 0.0, 1.6, 1.3)   # футаж, начало, конец, когда кулак (выбор владельца)
OUTRO = 1.6


class StageError(Exception):
    pass


# канон подписей (bible/canon.md): Я → Ч, Друг → Друн, остальным «-ность», имена из лора не трогаем
LORE_NAMES = {"Ч", "Друн", "Фог", "Артур", "Герман", "Мойдодыр"}
CANON_SWAP = {"я": "Ч", "друг": "Друн", "ты": "Ч"}


def canon_hint(label):
    w = label.split()[-1]
    if w.lower() in CANON_SWAP:
        return CANON_SWAP[w.lower()]
    if w.endswith("ник"):
        return w[:-2] + "ость"                  # начальник → начальность
    return w.rstrip("аяоеьй") + "ность"


def canon_ok(label):
    return label in LORE_NAMES or label.endswith(("ость", "ность"))


from engine.figures import box as figbox, figs  # noqa: E402
words = json.load(open(WORDS))
places = yaml.safe_load(open(os.path.join(ROOT, "catalog", "places.yaml")))
looks = yaml.safe_load(open(os.path.join(ROOT, "catalog", "looks.yaml")))["clips"]


def norm(w):
    return re.sub(r"[^a-zа-я0-9]", "", w.lower().replace("ё", "е"))


def find_phrase(cid, text):
    """кусок текста → (начало, конец) в секундах футажа"""
    ws = words.get(cid)
    if not ws:
        raise StageError(f"у {cid} нет распознанных слов — задай from/to")
    want = [norm(w) for w in text.split() if norm(w)]
    have = [norm(w["w"]) for w in ws]
    for i in range(len(have) - len(want) + 1):
        if have[i:i + len(want)] == want:
            s, e = ws[i]["s"], ws[i + len(want) - 1]["e"]
            nxt = ws[i + len(want)]["s"] if i + len(want) < len(ws) else figs[cid]["dur"]
            return s, min(e + 0.15, nxt - 0.1, figs[cid]["dur"])
    raise StageError(f"в {cid} нет фразы «{text}». Там: {' '.join(w['w'] for w in ws)}")


def cidof(shot):
    return shot if isinstance(shot, str) else shot[0]


def vis(shot, flip=False):
    """shot — футаж или (футаж, с, до): рамка фигуры только за тот кусок, что идёт в кадре"""
    if isinstance(shot, str):
        return tuple(figbox(shot, flip=flip))
    # по высоте — рамка за весь клип (масштаб фигуры не скачет от кадра к кадру),
    # по ширине — только за показанный кусок (так соседи не расталкиваются из-за жеста в другом месте клипа)
    x0, _, x1, _ = figbox(shot[0], shot[1], shot[2], flip)
    _, y0, _, y1 = figbox(shot[0], flip=flip)
    return (x0, y0, x1, y1)


def clip_coords(shot, x, bottom, hv, flip):
    """где поставить клип, чтобы видимая фигура встала центром в x, низом в bottom и была высотой hv"""
    f = figs[cidof(shot)]
    x0, y0, x1, y1 = vis(shot, flip)
    hc = hv / max(0.05, y1 - y0)
    wc = hc * (f["w"] - 6) / (f["h"] - 6)
    return round(x - wc * ((x0 + x1) / 2 - 0.5), 1), round(bottom + hc * (1 - y1), 1), round(hc, 1)


def vis_box(shot, x, bottom, hv, flip):
    f = figs[cidof(shot)]
    x0, y0, x1, y1 = vis(shot, flip)
    wv = hv / max(0.05, y1 - y0) * (x1 - x0) * (f["w"] - 6) / (f["h"] - 6)
    return (x - wv / 2, bottom - hv, x + wv / 2, bottom)


def fit(cid, p, flip):
    """фигура на месте не должна вылезать вбок: сдвигаем внутрь, а если шире кадра — уменьшаем.
    Фигуру за краем кадра (въезжает, уходит) не трогаем."""
    x, b, hv = p
    if x < 0 or x > W or b > H + 10 or b < 0:
        return p
    bx = vis_box(cid, x, b, hv, flip)
    wv = bx[2] - bx[0]
    if wv > W - 16:
        hv *= (W - 16) / wv
        wv = W - 16
    x = min(max(x, 8 + wv / 2), W - 8 - wv / 2)
    return [x, b, hv]


def onscreen(p):
    return 0 <= p[0] <= W and 0 <= p[1] <= H + 10


def resolve(P, shown, flips):
    """раздвинуть фигуры, которые налезают друг на друга: сначала разводим в стороны,
    не помогло — обе чуть уменьшаем. Так фигуры никогда не накладываются (правило владельца)."""
    P = {r: fit(shown[r], p, flips[r]) for r, p in P.items()}
    rs = [r for r in P if onscreen(P[r])]
    for _ in range(40):
        bad = False
        for i in range(len(rs)):
            for j in range(i + 1, len(rs)):
                a, c = rs[i], rs[j]
                A_ = vis_box(shown[a], *P[a], flips[a]); C_ = vis_box(shown[c], *P[c], flips[c])
                if min(A_[3], C_[3]) - max(A_[1], C_[1]) <= 12:
                    continue
                ov = min(A_[2], C_[2]) - max(A_[0], C_[0]) + 16
                if ov <= 16 + 12 - 12 or ov <= 0:
                    continue
                bad = True
                L, R = (a, c) if P[a][0] <= P[c][0] else (c, a)
                P[L] = fit(shown[L], [P[L][0] - ov / 2, P[L][1], P[L][2]], flips[L])
                P[R] = fit(shown[R], [P[R][0] + ov / 2, P[R][1], P[R][2]], flips[R])
                A_ = vis_box(shown[a], *P[a], flips[a]); C_ = vis_box(shown[c], *P[c], flips[c])
                if min(A_[2], C_[2]) - max(A_[0], C_[0]) > 0:
                    for r in (L, R):
                        P[r] = fit(shown[r], [P[r][0], P[r][1], P[r][2] * 0.94], flips[r])
        if not bad:
            break
    return P


class Stage:
    def __init__(self, sc):
        self.sc = sc
        self.name = sc["name"]
        self.cast = sc["cast"]
        self.pos = {}       # роль -> [x, низ, высота видимой фигуры]
        self.face = {}      # роль -> [футаж, секунда] — каким кадром стоит молча
        self.flip = {}
        self.place = None
        self.beats = []     # для puppet
        self.extra_roles = {}
        self.drawn = {}
        self.props = []     # картинки-предметы в кадре (угли)
        self.tone = None    # свет сцены: night | dawn
        self.report = []
        self.t = 0.0
        self.last_say = None
        for r, c in self.cast.items():
            lab = c.get("label")
            if lab and not canon_ok(lab) and not sc.get("free_labels"):
                raise StageError(f"подпись «{lab}» не по канону (bible/canon.md) — например, «{canon_hint(lab)}»")
            idle = c.get("idle")
            if not idle:
                raise StageError(f"у роли {r} нет idle")
            self.face[r] = [idle, 0.3] if isinstance(idle, str) else list(idle)
            self.flip[r] = bool(c.get("flip"))
            self._check_clip(self.face[r][0])

    def _check_clip(self, cid):
        if cid not in figs:
            raise StageError(f"футажа {cid} нет среди фигурок (catalog/clips.md)")
        if cid in ("v038",):
            raise StageError(f"{cid} не брать (пометка владельца в catalog/notes.yaml)")

    def spot(self, v):
        if isinstance(v, list):
            return [float(a) for a in v]
        spots = places[self.place]["spots"]
        if v not in spots:
            raise StageError(f"на «{self.place}» нет места «{v}». Есть: {', '.join(spots)}")
        return [float(a) for a in spots[v]]

    def offscreen(self, r, side, at):
        x, b, hv = at
        shot = (self.face[r][0], self.face[r][1], self.face[r][1])
        bx = vis_box(shot, x, b, hv, self.flip[r])
        half = (bx[2] - bx[0]) / 2
        return {"left": [-half - 30, b, hv], "right": [W + half + 30, b, hv],
                "bottom": [x, H + hv + 30, hv], "top": [x, -40, hv]}[side]

    # ---- одна «доля» для puppet ----
    def emit(self, dur=None, say=None, moves=None, extra=None, label=""):
        """moves: роль -> (куда [x,b,hv], с, до, поворот, сглаживание).
        self.pos — где роль должна стоять по сценарию; self.drawn — где её реально нарисовали в конце прошлой доли
        (после раздвигания). Если раскладка изменилась — фигура плавно переезжает, а не прыгает."""
        moves = dict(moves or {})
        orig = dict(moves)
        self.drawn = {r: v for r, v in self.drawn.items() if r in self.pos}
        b = dict(extra or {})
        place, move, still = {}, {}, {}
        # что именно показывает каждая роль в эту долю: кусок футажа говорящего или застывший кадр молчащего
        shown = {}
        for r in self.pos:
            if say and say[0] == r:
                shown[r] = (say[1], max(0, say[2] - 0.05), say[2] + (dur if dur is not None else say[3] - say[2] + 0.12))
            else:
                shown[r] = (self.face[r][0], self.face[r][1], self.face[r][1])
        flying = {r for r, m in moves.items() if m[3] or m[4] == "lin"}
        if b.get("touch"):          # удар и угли: фигуры нарочно вплотную — не раздвигать
            flying |= set(self.pos)
        end = resolve({r: (moves[r][0] if r in moves else p) for r, p in self.pos.items() if r not in flying},
                      shown, self.flip)
        starts = {}
        for r in self.pos:
            fl = self.flip[r]
            cid = shown[r]
            if r in orig and not onscreen(self.pos[r]):
                frm = self.pos[r]                       # въезжает из-за края
            elif r in self.drawn:
                frm = self.drawn[r]
            else:
                frm = end.get(r, self.pos[r])          # только что поставлен — сразу на разложенное место
            frm = fit(cid, frm, fl)
            starts[r] = frm
        # в начале доли у говорящего новый футаж другой ширины — места, разложенные под прошлый кадр,
        # могут налезть; раскладываем начало заново (на склейке фигура и так меняется)
        on = {r: p for r, p in starts.items() if onscreen(p) and r not in flying}
        starts.update(resolve(on, shown, self.flip))
        for r in self.pos:
            fl = self.flip[r]
            cid = shown[r]
            frm = starts[r]
            place[r] = list(clip_coords(cid, *frm, fl))
            if r in moves:
                to, a, bnd, rot, kind = moves[r]
                to = end.get(r, to)
                moves[r] = (to, a, bnd, rot, kind)
            elif r in end and max(abs(u - v) for u, v in zip(frm, end[r])) > 4:
                moves[r] = (end[r], 0, 0.4, 0, "smooth")   # подвинуться, чтобы всем хватило места
            if r in moves:
                to, a, bnd, rot, kind = moves[r]
                move[r] = [*clip_coords(cid, *fit(cid, to, fl), fl), a, bnd, rot, kind]
            if not (say and say[0] == r):
                still[r] = list(self.face[r])
            self.drawn[r] = frm
        b.update(place=place, still=still)
        if move:
            b["move"] = move
        flips = [r for r in self.pos if self.flip[r]]
        if flips:
            b["flip"] = flips
        if say:
            b["say"] = list(say)
        if dur is not None:
            b["dur"] = round(dur, 3)
        self.drawn_start = {r: v for r, v in self.drawn.items() if r in self.pos}
        self._check_layout(b, shown, moves, label)
        self.beats.append(b)
        d = b.get("dur", (say[3] - max(0, say[2] - 0.05) + 0.12) if say else 1.0)
        self.t += d
        for r, m in moves.items():
            self.drawn[r] = list(m[0])
        for r, m in orig.items():
            self.pos[r] = list(m[0])        # куда шёл по сценарию (без раздвигания)
        if say:
            self.face[say[0]] = [say[1], max(say[2], say[3] - 0.08)]
        return d

    def _check_layout(self, b, shown, moves, label):
        """фигуры не накладываются, не вылезают вбок, действие занимает кадр"""
        when = [("начало", {r: self.drawn_start[r] for r in self.pos})]
        if moves:
            when.append(("конец", {r: (moves[r][0] if r in moves else self.drawn_start[r]) for r in self.pos}))
        for tag, pp in when:
            boxes = {}
            for r, p in pp.items():
                m = moves.get(r)
                if m and (m[3] or m[4] == "lin"):      # улетает/падает — не считаем
                    continue
                if m and tag == "конец" and (p[0] < 0 or p[0] > W or p[1] > H + 10 or p[1] < 0):
                    continue                          # уходит за край
                if tag == "начало" and (p[0] < 0 or p[0] > W or p[1] > H + 10):
                    continue                          # ещё за краем — въезжает
                boxes[r] = vis_box(shown[r], *fit(shown[r], p, self.flip[r]), self.flip[r])
            if b.get("touch"):
                continue
            rs = list(boxes)
            for i in range(len(rs)):
                for j in range(i + 1, len(rs)):
                    a, c = boxes[rs[i]], boxes[rs[j]]
                    ov = min(a[2], c[2]) - max(a[0], c[0])
                    ovy = min(a[3], c[3]) - max(a[1], c[1])
                    if ov > 12 and ovy > 12:
                        raise StageError(f"{label}: {rs[i]} и {rs[j]} накладываются на {ov:.0f} px ({tag}). "
                                         f"Раздвинь места или уменьши фигуры.")
            for r, bx in boxes.items():
                if bx[0] < -15 or bx[2] > W + 15:
                    raise StageError(f"{label}: {r} вылезает за край кадра ({tag}): {bx[0]:.0f}…{bx[2]:.0f}. "
                                     f"Сдвинь место или уменьши.")
                if bx[1] < 150:
                    self.report.append(f"  {label}: {r} заходит под плашку сверху (верх {bx[1]:.0f})")
            # размер действия меряем там, где доля кончается (въезды и раздвигания к этому моменту закончились)
            if boxes and tag == when[-1][0]:
                tallest = max(bx[3] - bx[1] for bx in boxes.values())
                span = max(bx[2] for bx in boxes.values()) - min(bx[0] for bx in boxes.values())
                # планка — «Общага» и «Баня» владельца: один на кровати 300 px; трое на полках по 210–240
                ok = tallest >= 300 or (span >= 0.8 * W and tallest >= 260) or (len(boxes) >= 3 and tallest >= 200 and span >= 0.6 * W)
                if not ok:
                    raise StageError(f"{label}: действие слишком мелкое ({tag}) — самая большая фигура "
                                     f"{tallest:.0f} px, вместе по ширине {span:.0f} px. Нужно: кто-то ≥ 300 px "
                                     f"(или трое и больше по ≥ 200 на ≥ 430 px ширины). Возьми места крупнее, "
                                     f"футаж поуже или убери лишнего из кадра.")

    # ---- действия сценария ----
    def run(self):
        for i, beat in enumerate(self.sc["beats"]):
            label = f"доля {i + 1}"
            try:
                self.do(beat, label)
            except StageError as e:
                raise StageError(str(e) if str(e).startswith("доля") else f"{label}: {e}")
        self.outro()

    def do(self, beat, label):
        extra = {}
        moves = {}
        if "scene" in beat:
            first = self.place is None
            self.place = beat["scene"]
            if self.place not in places:
                raise StageError(f"места «{self.place}» нет в catalog/places.yaml")
            # puppet берёт .png раньше .jpg: два файла с одним именем подменяют фон (так купе получило рисунок поезда)
            if all(os.path.exists(os.path.join(ROOT, "assets", "bg", self.place + e)) for e in (".png", ".jpg")):
                raise StageError(f"у фона «{self.place}» два файла (.png и .jpg) — оставь один")
            extra["bg"] = self.place
            if not first:
                extra["xfade"] = True
            gone = [r for r in self.pos if r not in beat.get("at", {})] + list(self.props)
            self.props = []
            if gone:
                extra["hide"] = gone
            for r in gone:
                self.pos.pop(r, None)
            for r, v in beat.get("at", {}).items():
                self.pos[r] = self.spot(v)
                self.drawn.pop(r, None)
        if "scene" in beat:
            self.tone = beat.get("tone")              # свет держится до смены места
        if self.tone:
            extra["tone"] = self.tone
        if "time" in beat:
            extra["corner"] = beat["time"]
        if "header" in beat:
            extra["header"] = beat["header"]
        for r, v in (beat.get("idle") or {}).items():   # сменить, каким кадром роль стоит молча
            v = [v, 0.3] if isinstance(v, str) else list(v)
            self._check_clip(v[0])
            self.face[r] = v
        for r, v in (beat.get("turn") or {}).items():
            self.flip[r] = bool(v)
        say = None
        if "say" in beat:
            s = beat["say"]
            self._check_clip(s["clip"])
            if s["who"] not in self.pos and s["who"] not in (beat.get("enter") or {}):
                raise StageError(f"{s['who']} говорит, но его нет в кадре")
            if "text" in s:
                a, e = find_phrase(s["clip"], s["text"])
            else:
                a, e = float(s.get("from", 0)), float(s.get("to", figs[s["clip"]]["dur"]))
                # слово длиннее 1,2 с — это растянутый whisper'ом крик или пауза, его не считаем
                cut = [w for w in words.get(s["clip"], []) if w["e"] - w["s"] < 1.2 and
                       (w["s"] < e - 0.05 < w["e"] - 0.1 or w["s"] < a < w["e"] - 0.1)]
                if cut:
                    raise StageError(f"фраза {s['clip']} {a}–{e} режет слово «{cut[0]['w']}» "
                                     f"({cut[0]['s']}–{cut[0]['e']}). Задай text или сдвинь from/to.")
            fr = figs[s["clip"]].get("frames") or []
            part = fr[int(a * 4):int(e * 4) + 1]
            if part and sum(1 for x in part if not x) > len(part) / 2:
                raise StageError(f"в {s['clip']} на {a}–{e} с фигуры почти нет в кадре — возьми другой кусок")
            say = [s["who"], s["clip"], round(a, 2), round(e, 2)]
            self.last_say = say
        for r, v in (beat.get("enter") or {}).items():
            to = self.spot(v["to"])
            self.pos[r] = self.offscreen(r, v.get("from", "left"), to)
            moves[r] = (to, 0, float(v.get("time", 0.7)), 0, "smooth")
        for r, v in (beat.get("move") or {}).items():
            moves[r] = (self.spot(v), 0, 0.6, 0, "smooth")
        for r, side in (beat.get("leave") or {}).items():
            moves[r] = (self.offscreen(r, side, self.pos[r]), 0, 0.6, 0, "accel")
        if "hit" in beat:
            return self.hit(beat["hit"], extra, label)
        if "prop" in beat:
            return self.prop(beat["prop"], extra, moves, label, say)
        for kind in ("fall", "fly", "burn"):
            if kind in beat:
                return getattr(self, kind)(beat[kind], extra, moves, label)
        dur = beat.get("dur", beat.get("wait"))
        if not say and dur is None:
            dur = max([m[2] for m in moves.values()] + [1.0]) + 0.1
        self.emit(dur=dur, say=say, moves=moves, extra=extra, label=label)
        for r, side in (beat.get("leave") or {}).items():
            self.beats[-1].setdefault("hide_after", []).append(r)
            del self.pos[r]

    def hit(self, h, extra, label):
        who, tgt = h["who"], h["target"]
        for r in (who, tgt):
            if r not in self.pos:
                raise StageError(f"удар: {r} нет в кадре")
        cid, a, e, fist = PUNCH
        # кулак у v065 направлен вправо; если цель слева — отражаем
        tleft = self.pos[tgt][0] < self.pos[who][0]
        self.flip[who] = tleft
        hp, tp = self.drawn.get(who, self.pos[who]), self.drawn.get(tgt, self.pos[tgt])
        hb = vis_box((cid, a, e), *hp, tleft)
        tb = vis_box((self.face[tgt][0], self.face[tgt][1], self.face[tgt][1]), *tp, self.flip[tgt])
        # У v065 фигура срезана краем клипа со спины. Бьющий встаёт спиной к краю кадра (как в эталоне «Общага»),
        # в один ряд с целью (её низ, рост не меньше 380 — удар крупно), цель подходит под кулак.
        b0 = tp[1]
        hv = max(tp[2], min(380.0, H - 40), hp[2]) if b0 >= H - 20 else max(tp[2], hp[2] * 0.8)
        hb = vis_box((cid, a, e), W / 2, b0, hv, tleft)
        half = (hb[2] - hb[0]) / 2
        hx = W - 4 - half if tleft else 4 + half
        hto = [hx, b0, hv]
        hb = vis_box((cid, a, e), *hto, tleft)
        th = (tb[2] - tb[0]) / 2
        tx = hb[0] + 20 - th if tleft else hb[2] - 20 + th
        tx = min(max(tx, th + 4), W - 4 - th)
        tto = [tx, tp[1], tp[2]]
        far = max(abs(hto[0] - hp[0]), abs(hto[1] - hp[1]), abs(hto[2] - hp[2]), abs(tto[0] - tp[0])) > 15
        if far:
            self.emit(dur=0.55, moves={who: (hto, 0, 0.5, 0, "smooth"), tgt: (tto, 0, 0.5, 0, "smooth")},
                      extra=dict(extra, touch=True), label=label + " (подход)")
            extra = {}
        extra = dict(extra, touch=True, sfx=[["hit", fist]])
        self.emit(say=[who, cid, a, e], extra=extra, label=label + " (удар)")
        x, b, hv = self.drawn.get(tgt, self.pos[tgt])
        # куда улетает: по умолчанию вверх-вбок от удара; away: down — вниз (падение), side — вбок по прямой
        side = h.get("away", "up")
        away = {"up": [-250 if tleft else W + 250, -250, hv * 0.6],
                "down": [x + (-200 if tleft else 200), H + hv + 200, hv * 0.8],
                "side": [-500 if tleft else W + 500, b, hv]}[side]
        self.face[who] = [cid, 1.5]
        # отлёт видно ~1,3 с (судьи: «вылет меньше 0,5 с — не видно»)
        self.emit(dur=1.45, moves={tgt: (away, 0, 1.35, -720 if tleft else 720, "lin")}, extra={"touch": True},
                  label=label + " (отлёт)")
        self.beats[-1]["hide_after"] = [tgt]
        del self.pos[tgt]

    def prop(self, pr, extra, moves, label, say=None):
        """картинка-предмет (assets/bg/<img>.png) едет из from в to за time с (растёт — значит едет на зрителя);
        hit: роль, которую он сбивает в момент at (роль улетает с вращением); move/enter/leave в той же доле —
        увернуться. Пример поезда в «Сабвей Сёрфе»: from [360, 600, 60] → to [360, 1700, 1300]."""
        img = pr["img"]
        name = "p%d_%s" % (len(self.extra_roles), img)
        self.extra_roles[name] = {"img": img}
        t = float(pr.get("time", 0.8))
        extra = dict(extra, touch=True, place_img={name: [float(v) for v in pr["from"]]},
                     move_img={name: [*[float(v) for v in pr["to"]], 0, t, 0, pr.get("kind", "accel")]})
        sfx = [[pr.get("sfx", "whoosh"), max(0.0, t - 0.45)]]
        dur = t + 0.15
        tgt = pr.get("hit")
        if tgt:
            if tgt not in self.pos:
                raise StageError(f"prop: {tgt} нет в кадре")
            at = float(pr.get("at", t * 0.8))
            x, b, hv = self.drawn.get(tgt, self.pos[tgt])
            side = -1 if pr.get("away", "left") == "left" else 1
            if pr.get("carry"):        # смывает/уносит: едет вместе с предметом за край, чуть кувыркаясь
                moves[tgt] = ([x + side * 900, b - 60, hv], at, t, side * 90, "lin")
            else:
                moves[tgt] = ([x + side * 700, -250, hv * 0.6], at, at + 1.2, side * 720, "lin")
            if not pr.get("carry"):
                sfx.append(["hit", at])
                dur = max(dur, at + 1.3)
        if pr.get("scream"):       # сбитый кричит в момент удара (крик из каталога звуков)
            sfx.append(["scream", float(pr.get("at", t * 0.8))])
        extra["sfx"] = sfx
        if say:                    # предмет едет во время чьей-то реплики (например, волна, пока сосед танцует)
            dur = max(dur, say[3] - max(0, say[2] - 0.05) + 0.12)
        self.emit(dur=dur, say=say, moves=moves, extra=extra, label=label)
        self.beats[-1]["hide_after"] = [name] + ([tgt] if tgt else [])
        if tgt:
            del self.pos[tgt]

    def fall(self, r, extra, moves, label):
        x, b, hv = self.pos[r]
        moves[r] = ([x, H + hv + 60, hv], 0, 0.7, 25, "accel")
        self.emit(dur=0.8, moves=moves, extra=extra, label=label)
        self.beats[-1]["hide_after"] = [r]
        del self.pos[r]

    def fly(self, r, extra, moves, label):
        x, b, hv = self.pos[r]
        moves[r] = ([x, -200, hv * 0.6], 0, 1.0, 720, "lin")
        self.emit(dur=1.1, moves=moves, extra=extra, label=label)
        self.beats[-1]["hide_after"] = [r]
        del self.pos[r]

    def burn(self, r, extra, moves, label):
        x, b, hv = self.pos[r]
        coal = "c_" + r
        self.extra_roles[coal] = {"img": "coal"}
        self.props.append(coal)          # кучка углей остаётся до смены места
        extra = dict(extra, touch=True, fadein={coal: 1.1}, fadeout={r: 1.1})
        # кучка углей — шириной с фигуру, на том же низу
        cb = vis_box((self.face[r][0], self.face[r][1], self.face[r][1]), x, b, hv, self.flip[r])
        cw = max(160, (cb[2] - cb[0]) * 0.9)
        extra["place_img"] = {coal: [x, min(b, H) + 5, cw * 230 / 420]}
        self.emit(dur=1.4, moves=moves, extra=extra, label=label)
        self.beats[-1]["hide_after"] = [r]
        del self.pos[r]

    def outro(self):
        """хвост: последний говоривший ещё двигается без звука, музыка громче и уходит"""
        if not self.last_say:
            raise StageError("в ролике никто не говорит")
        r, cid, a, e = self.last_say
        if r in self.pos and self.sc.get("tail") != "still":
            # в хвосте футаж идёт дальше без звука — значит, там не должно быть слов (иначе видно немой рот)
            more = [w["w"] for w in words.get(cid, []) if e - 0.05 < w["s"] < e + OUTRO]
            end = min(figs[cid]["dur"], e + OUTRO)
            if not more and end - e > 0.8:
                self.emit(say=[r, cid, e, end], dur=OUTRO, extra={"mute": True}, label="хвост")
                return
            # дальше в футаже говорят (вышел бы немой рот) или футаж кончился — последний кадр медленно наезжает
            # наезд идёт к месту, которое роль должна занимать по сценарию (её могли ужать, пока рядом были другие)
            x, b, hv = self.pos[r] if onscreen(self.pos[r]) else self.drawn.get(r, self.pos[r])
            self.report.append(f"  хвост: {cid} дальше говорит/кончается — в хвосте медленный наезд на последний кадр")
            self.emit(dur=OUTRO, moves={r: ([x, b, hv * 1.07], 0, OUTRO, 0, "smooth")}, label="хвост")
        else:
            self.emit(dur=OUTRO, label="хвост")

    def to_puppet(self):
        """перевод в формат puppet: hide_after → hide в следующей доле, картинки — в place"""
        out, pending = [], []
        for b in self.beats:
            b = dict(b)
            hide = b.pop("hide_after", [])
            if pending:
                # puppet сначала прячет, потом ставит — так ушедший может тут же въехать снова
                b["hide"] = b.get("hide", []) + pending
            pending = hide
            for k, v in b.pop("place_img", {}).items():
                b["place"][k] = v
            for k, v in b.pop("move_img", {}).items():
                b.setdefault("move", {})[k] = v
            out.append(b)
        roles = {r: {"label": c.get("label"), "face": self.face_initial[r]} for r, c in self.cast.items()}
        roles.update(self.extra_roles)
        return {"name": self.name, "music": self.sc.get("music", "s051"),
                "music_vol": self.sc.get("music_vol", 0.26), "header": self.sc.get("header", ""),
                "outro": OUTRO, "outro_boost": 1.5, "roles": roles, "beats": out}


def main():
    path = sys.argv[1]
    sc = yaml.safe_load(open(path))
    try:
        st = Stage(sc)
        st.face_initial = {r: list(v) for r, v in st.face.items()}
        st.run()
    except StageError as e:
        sys.exit(f"ПОСТАНОВЩИК ОТКАЗАЛ: {e}")
    # образы ролей: у разных ролей — разные образы (иначе зритель путает персонажей), удар v065 не считаем
    used = {}
    for b in st.beats:
        sy = b.get("say")
        if sy and sy[1] != PUNCH[0]:
            used.setdefault(sy[0], []).append(looks.get(sy[1], "?"))
    for r, c in st.cast.items():
        used.setdefault(r, []).insert(0, looks.get(st.face_initial[r][0], "?"))
    seen = {}
    for r, ls in used.items():
        for lk in dict.fromkeys(ls):
            if lk in seen and seen[lk] != r and lk not in ("?", "unclear"):
                sys.exit(f"ПОСТАНОВЩИК ОТКАЗАЛ: образ {lk} у двух ролей ({seen[lk]} и {r}) — зритель их спутает. "
                         f"Возьми другому персонажу футажи другого образа (catalog/clips.md, «Образы»).")
            seen[lk] = r
    # владелец: «Общага в 4 утра» с четырьмя образами у роли — «как-то спутано» (24.10)
    for r, ls in used.items():
        u = list(dict.fromkeys(ls))
        if len(u) > 2 and not sc.get("many_looks"):
            sys.exit(f"ПОСТАНОВЩИК ОТКАЗАЛ: у роли {r} {len(u)} образа ({', '.join(u)}) — больше двух зритель путает. "
                     f"Оставь один-два образа: смени реплики на фразы этих образов.")
    pj = st.to_puppet()
    d = os.path.join(ROOT, "work", "videos", st.name)
    os.makedirs(d, exist_ok=True)
    json.dump(pj, open(os.path.join(d, "stage.json"), "w"), ensure_ascii=False, indent=1)
    rep = [f"{st.name}: {len(pj['beats'])} долей, ≈{st.t:.1f} с"] + st.report
    for r, ls in used.items():
        u = list(dict.fromkeys(ls))
        rep.append(f"  образ {r}: {', '.join(u)}")
    if st.t > 45:
        rep.append("  длинно: больше 45 с — режь")
    if st.t < 12:
        rep.append("  коротко: меньше 12 с")
    open(os.path.join(d, "stage.txt"), "w").write("\n".join(rep) + "\n")
    print("\n".join(rep))
    if "--check" in sys.argv:
        return
    out = os.path.join(d, "out.mp4")
    r = subprocess.run([sys.executable, "-m", "engine.puppet", os.path.join(d, "stage.json"), out], cwd=ROOT)
    if r.returncode:
        sys.exit("рендер упал")
    print(out)


if __name__ == "__main__":
    main()
