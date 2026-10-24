"""Мем-ролик в стиле TikTok-«сезонов»: персонажи — вырезанные фигурки, вставленные в сцену.
Они стоят на своих местах, переезжают, падают и улетают; сцены меняются растворением.

Запуск: .venv/bin/python -m engine.puppet <сценарий.json> <готовый.mp4>
Обычно его зовёт engine/stage.py — там сценарий пишется словами, а не координатами.

Сценарий:
{"name": "...", "music": "s051", "music_vol": 0.3, "header": "Когда решил сходить в баньку",
 "roles": {"A": {"label": "1-й курс", "face": ["v043", 0.3]}},
 "beats": [
   {"bg": "room1", "xfade": true,
    "place": {"A": [x, низ, высота]},                 — поставить сразу
    "move":  {"A": [x, низ, высота, с, до, поворот, "lin|smooth|accel"]},  — переехать за время с..до (сек.)
    "hide":  ["A"],                                    — убрать
    "still": {"A": ["v055", 0.0]},                     — каким кадром стоит молчащий
    "say":   ["A", "v043", 0.0, 2.6],                  — фраза (клип, начало, конец)
    "dur": 1.2, "header": "...", "corner": "8867 этаж"}
 ]}
Координаты — в кадре 720x1280: x — центр фигуры, низ — где фигура кончается снизу.
"""
import json, os, subprocess, sys

from engine.paths import BG, MEMES, ROOT, SFX, SITE

SCEN, FINAL = sys.argv[1], sys.argv[2]
W, H, FPS = 720, 1280, 30
FONT = "Arial"

sc = json.load(open(SCEN))
items = json.load(open(os.path.join(MEMES, "memes.json")))["items"]
from engine.figures import box as figbox, figs
name = sc["name"]
tmp = os.path.join(ROOT, "work", "tmp", name); os.makedirs(tmp, exist_ok=True)


def run(args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-3000:])


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


_png = {}
def png(svg):
    if svg in _png:
        return _png[svg]
    p = os.path.join(tmp, f"t{len(_png)}")
    open(p + ".svg", "w").write(svg)
    subprocess.run(["rsvg-convert", "-o", p + ".png", p + ".svg"], check=True)
    _png[svg] = p + ".png"
    return p + ".png"


def wrap(text, n):
    lines, cur = [], ""
    for w in text.split():
        if len(cur) + len(w) + 1 > n and cur:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    return lines + [cur]


def header_png(text):
    """белая плашка по размеру текста, как в TikTok; *слово* — выделить жёлтым"""
    fs, lh = 38, 46
    lines = wrap(text, 30)
    width = max(len(l.replace("*", "")) for l in lines) * fs * 0.56 + 40
    hgt = lh * len(lines) + 22
    x0 = (W - width) / 2
    rows = []
    for i, l in enumerate(lines):
        parts = l.split("*")
        spans = "".join(f'<tspan fill="{"#e8a400" if j % 2 else "black"}">{esc(p)}</tspan>' for j, p in enumerate(parts))
        rows.append(f'<text x="{W/2}" y="{90 + 14 + fs * 0.9 + i * lh:.0f}" font-family="{FONT}" font-weight="bold" '
                    f'font-size="{fs}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    return png(f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{90 + hgt + 10}">
<rect x="{x0:.0f}" y="90" width="{width:.0f}" height="{hgt}" rx="14" fill="white"/>{"".join(rows)}</svg>''')


def label_png(text):
    fs = min(34, int(280 / max(1, len(text) * 0.58)))   # длинная подпись — мельче, но целиком
    return png(f'''<svg xmlns="http://www.w3.org/2000/svg" width="300" height="56">
<text x="150" y="40" font-family="{FONT}" font-weight="bold" font-size="{fs}" text-anchor="middle" fill="white"
 stroke="black" stroke-width="6" paint-order="stroke" stroke-linejoin="round">{esc(text)}</text></svg>''')


def corner_png(text):
    return png(f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="80">
<text x="34" y="56" font-family="{FONT}" font-weight="bold" font-size="44" fill="white"
 stroke="black" stroke-width="7" paint-order="stroke" stroke-linejoin="round">{esc(text)}</text></svg>''')


def clip_src(cid):
    if cid.startswith("img:"):
        return os.path.join(BG, cid[4:] + ".png")
    return os.path.join(SITE, items[cid]["alpha"]["webm"])


_audio = {}
def has_audio(src):
    """у немых футажей (гифки) нет звуковой дорожки — тогда в доле тишина"""
    if src not in _audio:
        o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                            "-of", "csv=p=0", src], capture_output=True, text=True).stdout.strip()
        _audio[src] = bool(o)
    return _audio[src]


_dims = {}
def clip_dims(cid):
    if cid not in _dims:
        o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", clip_src(cid)], capture_output=True, text=True).stdout.split(",")
        _dims[cid] = (int(o[0]), int(o[1]))
    return _dims[cid]


def ease(kind, a, b):
    """доля пути 0..1 за время a..b"""
    u = f"min(1,max(0,(t-{a})/{max(0.01, b - a)}))"
    if kind == "lin":
        return u
    if kind == "accel":
        return f"pow({u},2)"
    return f"({u})*({u})*(3-2*({u}))"


roles = sc["roles"]
order = list(roles)
state = {}     # роль -> dict(x, yb, h, rot)
# предмет-картинка (например, кучка углей) — роль с "img"
face = {r: (["img:" + v["img"], 0] if v.get("img") else v.get("face")) for r, v in roles.items()}
bg_name, header, corner = None, sc.get("header", ""), ""
parts, sfx_events = [], []
prev_last = None
tcur = 0.0

for bi, b in enumerate(sc["beats"]):
    bg_name = b.get("bg", bg_name)
    header = b.get("header", header)
    corner = b.get("corner", corner)
    for r in b.get("hide", []):
        state.pop(r, None)
    for r, p in b.get("place", {}).items():
        state[r] = {"x": p[0], "yb": p[1], "h": p[2], "rot": p[3] if len(p) > 3 else 0}
    say = b.get("say")
    if say:
        role, cid, s, e = say
        s = max(0.0, s - 0.05)
        dur = e - s + 0.12
    else:
        role, dur = None, 1.0
    dur = b.get("dur", dur)
    moves = b.get("move", {})
    for r, still in b.get("still", {}).items():
        face[r] = still

    def box(r, p, fcid):
        iw_, ih_ = clip_dims(fcid)
        w = p["h"] * (iw_ - 6) / (ih_ - 6)
        return (p["x"] - w / 2, p["yb"] - p["h"], p["x"] + w / 2, p["yb"])
    for when in ("start", "end"):
        boxes = []
        for r in order:
            if r not in state:
                continue
            p = dict(state[r])
            mv = moves.get(r)
            if when == "end" and mv:
                p.update(x=mv[0], yb=mv[1], h=mv[2], rot=mv[5] if len(mv) > 5 else p["rot"])
            if p["rot"] or (mv and len(mv) > 5 and mv[5]):
                continue
            fcid = cid if role == r else face[r][0]
            boxes.append((r, box(r, p, fcid)))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                (ra, a), (rb, c) = boxes[i], boxes[j]
                if a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3] and not b.get("touch"):
                    print(f"  ВНИМАНИЕ: сцена {bi + 1} ({when}) — {ra} и {rb} накладываются: "
                          f"{[round(v) for v in a]} / {[round(v) for v in c]}", flush=True)

    args, fc = [], []
    bgfile = os.path.join(BG, bg_name + (".png" if os.path.exists(os.path.join(BG, bg_name + ".png")) else ".jpg"))
    args += ["-loop", "1", "-t", f"{dur:.3f}", "-i", bgfile]
    # свет сцены: night — фон темнее и синее, фигуры подкрашены под него (как ночная казарма у memstudio)
    TONES = {"night": ("eq=brightness=-0.22:saturation=0.65:gamma=0.85,colorbalance=bs=0.18:bm=0.12:rs=-0.05",
                       "eq=brightness=-0.10:saturation=0.75,colorbalance=bs=0.14:bm=0.08"),
             "dawn": ("eq=brightness=-0.10:saturation=0.85,colorbalance=rs=0.08:bs=0.06",
                      "eq=brightness=-0.05,colorbalance=rs=0.05")}
    tone_bg, tone_fig = TONES.get(b.get("tone"), ("", ""))
    fc.append(f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS}"
              f"{',' + tone_bg if tone_bg else ''},format=yuv420p[bg]")
    cur, idx = "bg", 1
    spk_idx = None
    for r in order:
        if r not in state:
            continue
        st = state[r]
        mv = moves.get(r)
        speaking = (r == role)
        if speaking:
            args += ["-c:v", "libvpx-vp9", "-ss", f"{s:.3f}", "-t", f"{dur:.3f}", "-i", clip_src(cid)]
            vin = f"[{idx}:v]setpts=PTS-STARTPTS,"
            spk_idx = idx
            fcid = cid
        elif face[r][0].startswith("img:"):
            fcid = face[r][0]
            args += ["-loop", "1", "-t", f"{dur:.3f}", "-i", clip_src(fcid)]
            vin = f"[{idx}:v]"
        else:
            fcid, ft = face[r]
            args += ["-c:v", "libvpx-vp9", "-ss", f"{ft:.3f}", "-i", clip_src(fcid)]
            vin = f"[{idx}:v]trim=end_frame=1,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={dur:.3f},"
        # положение, размер и поворот — как выражения от времени
        if mv:
            tx, tyb, th, a, bnd = mv[:5]
            trot = mv[5] if len(mv) > 5 else st["rot"]
            k = ease(mv[6] if len(mv) > 6 else "smooth", a, bnd)
            X = f"({st['x']}+({tx}-{st['x']})*{k})"
            YB = f"({st['yb']}+({tyb}-{st['yb']})*{k})"
            Hh = f"({st['h']}+({th}-{st['h']})*{k})"
            R = f"({st['rot']}+({trot}-{st['rot']})*{k})"
            end = {"x": tx, "yb": tyb, "h": th, "rot": trot}
        else:
            X, YB, Hh, R = str(st["x"]), str(st["yb"]), str(st["h"]), str(st["rot"])
            end = dict(st)
        iw_, ih_ = clip_dims(fcid)
        moving_size = mv and (mv[2] != st["h"])
        rotating = (mv and (len(mv) > 5 and mv[5] != st["rot"])) or st["rot"] != 0
        # сначала постоянный размер и поворот, потом уже уменьшение — иначе rotate ломает кадр
        h0 = int(max(st["h"], mv[2]) if mv else st["h"])
        chain = f"scale=-2:{h0}"
        if rotating:
            chain += f",format=rgba,rotate=a='({R})*PI/180':ow='2*trunc(hypot(iw,ih)/2)':oh=ow:c=0x00000000"
        if moving_size:
            chain += f",scale=w='max(2,trunc(iw*{Hh}/{h0}/2)*2)':h=-2:eval=frame"
        # срезаем 3 px по краям: на кромке клипов бывает светлая полоса
        if r in b.get("flip", []):
            chain = "hflip," + chain
        # обрезать край клипа (доли: слева, сверху, справа, снизу) и высветлить тёмный футаж
        if r in b.get("cropclip", {}):
            l_, t_, r_, b_ = b["cropclip"][r]
            chain = f"crop=iw*{r_ - l_}:ih*{b_ - t_}:iw*{l_}:ih*{t_}," + chain
        if r in b.get("fadein", {}):
            chain += f",format=rgba,fade=in:st=0:d={b['fadein'][r]}:alpha=1"
        if r in b.get("fadeout", {}):
            chain += f",format=rgba,fade=out:st=0:d={b['fadeout'][r]}:alpha=1"
        if r in b.get("gamma", {}):
            chain = f"eq=gamma={b['gamma'][r]}:brightness=0.04," + chain
        if tone_fig:
            chain = chain + f",format=yuva420p,{tone_fig}"
        fc.append(f"{vin}format=yuva420p,crop=iw-6:ih-6:3:3,{chain},fps={FPS}[c{idx}]")
        # центр фигуры: x, низ минус половина высоты
        fc.append(f"[{cur}][c{idx}]overlay=x='{X}-w/2':y='{YB}-{Hh}/2-h/2':eval=frame:eof_action=repeat:format=auto[o{idx}]")
        cur = f"o{idx}"; idx += 1
        lab = roles[r].get("label")
        if lab and not rotating:
            # подпись — над видимой головой, а не над краем клипа (у клипа бывают пустые поля)
            t0 = s if speaking else (face[r][1] if not fcid.startswith("img:") else 0)
            bx = figbox(fcid, t0, t0 + (dur if speaking else 0), r in b.get("flip", []))
            cx = (bx[0] + bx[2]) / 2 - 0.5
            asp = (iw_ - 6) / (ih_ - 6)
            # подпись видна, только пока в футаже видна фигура (иначе «Ч» висит над пустым местом)
            fr = figs.get(fcid, {}).get("frames") or []
            gone = []
            if speaking and fr:
                k = 0
                while k * 0.25 < dur:
                    i = int((s + k * 0.25) * 4)
                    if i >= len(fr) or not fr[i]:
                        gone.append(f"between(t,{k * 0.25:.2f},{k * 0.25 + 0.25:.2f})")
                    k += 1
            en = f":enable='not({'+'.join(gone)})'" if gone else ""
            args += ["-loop", "1", "-t", f"{dur:.3f}", "-i", label_png(lab)]
            fc.append(f"[{cur}][{idx}:v]overlay=x='min({W - 300},max(0,{X}+{Hh}*{asp:.4f}*{cx:.4f}-150))':"
                      f"y='max(0,{YB}-{Hh}*{1 - bx[1]:.4f}-50)':eval=frame{en}[o{idx}]")
            cur = f"o{idx}"; idx += 1
        state[r] = end
    if corner:
        args += ["-loop", "1", "-t", f"{dur:.3f}", "-i", corner_png(corner)]
        fc.append(f"[{cur}][{idx}:v]overlay=0:{70 if not header else 200}[o{idx}]"); cur = f"o{idx}"; idx += 1
    if header:
        args += ["-loop", "1", "-t", f"{dur:.3f}", "-i", header_png(header)]
        fc.append(f"[{cur}][{idx}:v]overlay=0:0[o{idx}]"); cur = f"o{idx}"; idx += 1
    # растворение из прошлой сцены
    if b.get("xfade") and prev_last:
        args += ["-loop", "1", "-t", f"{dur:.3f}", "-i", prev_last]
        fc.append(f"[{idx}:v]format=rgba,fade=out:st=0:d=0.4:alpha=1[pv]")
        fc.append(f"[{cur}][pv]overlay=0:0[o{idx}]"); cur = f"o{idx}"; idx += 1
    fc.append(f"[{cur}]format=yuv420p[v]")
    if spk_idx is not None and not b.get("mute") and has_audio(clip_src(cid)):
        fc.append(f"[{spk_idx}:a]asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,apad=whole_dur={dur:.3f}[a]")
        amap = "[a]"
    else:
        args += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        amap = f"{idx}:a"
    part = os.path.join(tmp, f"b{bi:02d}.mov")
    run([*args, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", amap, "-t", f"{dur:.3f}",
         "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", part])
    parts.append(part)
    prev_last = os.path.join(tmp, f"b{bi:02d}_last.png")
    run(["-sseof", "-0.05", "-i", part, "-frames:v", "1", "-update", "1", prev_last])
    for k_, t_ in b.get("sfx", []):
        sfx_events.append((k_, tcur + t_))
    if role:
        face[role] = [cid, max(s, e - 0.08)]
    tcur += dur
    print(f"{name}: {bi + 1}/{len(sc['beats'])} {dur:.2f}s", flush=True)

lst = os.path.join(tmp, "list.txt")
open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
joined = os.path.join(tmp, "joined.mov")
run(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])

# голоса + музыка, которая тише под голос
args = ["-i", joined]
fc = ["[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[voice][key]"]
mix = ["[voice]"]
# звуки удара и т.п. (engine/sfx)
for i, (k_, t_) in enumerate(sfx_events):
    args += ["-i", os.path.join(SFX, k_ + ".wav")]
    fc.append(f"[{i + 1}:a]volume=0.8,adelay={int(t_ * 1000)}|{int(t_ * 1000)}[s{i}]")
    mix.append(f"[s{i}]")
mus = sc.get("music")
if mus:
    args += ["-stream_loop", "-1", "-i", os.path.join(SITE, items[mus]["src"])]
    fc.append(f"[{len(sfx_events) + 1}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{tcur:.2f},volume='{sc.get('music_vol', 0.3)}*(1+{sc.get('outro_boost', 2.0)}*gte(t,{tcur - sc.get('outro', 0):.2f}))':eval=frame[m0]")
    fc.append("[m0][key]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=300[m]")
    mix.append("[m]")
# в конце музыка плавно уходит, а не обрывается
fc.append("".join(mix) + f"amix=inputs={len(mix)}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.0,"
          f"afade=t=out:st={max(0, tcur - 0.8):.2f}:d=0.8[aout]")
final = FINAL
os.makedirs(os.path.dirname(final), exist_ok=True)
run([*args, "-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[aout]",
     "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-movflags", "+faststart",
     "-c:a", "aac", "-b:a", "160k", final])
print(final, f"{tcur:.1f}s")
