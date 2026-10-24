"""Серийный режим: много сценариев → проверка → очередь рендера → одна страница, где владелец выбирает.

  .venv/bin/python tools/series.py check  <серия>      проверить все сценарии, отказы → <серия>/refused.md
  .venv/bin/python tools/series.py render <серия> [-j 2] собрать прошедшие (по 2 одновременно), сделать gallery.html
  .venv/bin/python tools/series.py liked  <серия> 3 7 12 одобренные владельцем → refs/liked/ (примеры для следующих серий)

Серия — папка work/series/<имя>/ со сценариями scen/*.yaml. Без whisper и без судьи: что звучит, движок знает сам,
а качество выбирает владелец. Память: каждый рендер — один процесс ffmpeg за раз, одновременно не больше -j.
"""
import html, json, os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = os.path.join(ROOT, ".venv", "bin", "python")


def scenarios(d):
    sd = os.path.join(d, "scen")
    return sorted(os.path.join(sd, f) for f in os.listdir(sd) if f.endswith(".yaml"))


def stage(path, check):
    args = [PY, "-m", "engine.stage", path] + (["--check"] if check else [])
    r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    return r.returncode == 0, out


def name_of(path):
    m = re.search(r"^name:\s*(\S+)", open(path).read(), re.M)
    return m.group(1) if m else os.path.splitext(os.path.basename(path))[0]


def header_of(path):
    m = re.search(r'^header:\s*"?(.*?)"?\s*$', open(path).read(), re.M)
    return m.group(1) if m else ""


def cmd_check(d):
    bad = []
    for p in scenarios(d):
        ok, out = stage(p, True)
        if not ok:
            bad.append(f"## {os.path.basename(p)}\n{out.splitlines()[-1]}\n")
    open(os.path.join(d, "refused.md"), "w").write("".join(bad) or "все прошли\n")
    n = len(scenarios(d))
    print(f"прошли {n - len(bad)} из {n}" + (f"; отказы — {d}/refused.md" if bad else ""))
    return not bad


def cmd_render(d, jobs):
    t0 = time.time()
    outd = os.path.join(d, "out")
    os.makedirs(outd, exist_ok=True)
    todo = [p for p in scenarios(d) if stage(p, True)[0]]

    def one(p):
        n = name_of(p)
        ok, out = stage(p, False)
        src = os.path.join(ROOT, "work", "videos", n, "out.mp4")
        if ok and os.path.exists(src):
            shutil.copy(src, os.path.join(outd, n + ".mp4"))
            shutil.rmtree(os.path.join(ROOT, "work", "tmp", n), ignore_errors=True)   # промежуточные куски
        print(("✓ " if ok else "✗ ") + n, flush=True)
        return n, ok, out

    with ThreadPoolExecutor(jobs) as ex:
        res = list(ex.map(one, todo))
    gallery(d, [(p, n) for p, (n, ok, _) in zip(todo, res) if ok])
    print(f"собрано {sum(ok for _, ok, _ in res)} из {len(todo)} за {time.time() - t0:.0f} с → {d}/gallery.html")


def gallery(d, items):
    cards = []
    for i, (p, n) in enumerate(items, 1):
        cards.append(f'''<div class="c" id="c{i}"><div class="t"><b>{i}</b> {html.escape(header_of(p))}</div>
<video src="out/{n}.mp4" controls preload="metadata" playsinline></video>
<label><input type="checkbox" data-i="{i}"> годно</label></div>''')
    open(os.path.join(d, "gallery.html"), "w").write(f'''<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Серия {html.escape(os.path.basename(d))}</title>
<style>
:root{{--bg:#111;--fg:#eee;--card:#1c1c1c;--acc:#f5c400}}
body{{background:var(--bg);color:var(--fg);font:15px system-ui;margin:0;padding:16px}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:14px}}
.c{{background:var(--card);border-radius:10px;padding:8px}} .c.on{{outline:3px solid var(--acc)}}
.t{{min-height:2.6em;margin-bottom:6px}} video{{width:100%;aspect-ratio:9/16;background:#000;border-radius:6px}}
label{{display:block;margin-top:6px;cursor:pointer}}
#bar{{position:sticky;top:0;background:var(--bg);padding:8px 0 12px;z-index:2}}
button{{background:var(--acc);border:0;border-radius:8px;padding:8px 14px;font-weight:700;cursor:pointer}}
</style></head><body>
<div id="bar">Отметь годные и нажми — список скопируется, вставь его в чат. <button id="b">Скопировать выбор</button> <span id="s"></span></div>
<div class="g">{"".join(cards)}</div>
<script>
const key="series-{html.escape(os.path.basename(d))}";
let saved={{}};try{{saved=JSON.parse(localStorage.getItem(key)||"{{}}")}}catch(e){{}}
document.querySelectorAll("input[data-i]").forEach(x=>{{
  x.checked=!!saved[x.dataset.i];x.closest(".c").classList.toggle("on",x.checked);
  x.onchange=()=>{{saved[x.dataset.i]=x.checked;x.closest(".c").classList.toggle("on",x.checked);
    try{{localStorage.setItem(key,JSON.stringify(saved))}}catch(e){{}}}};
}});
document.getElementById("b").onclick=()=>{{
  const ids=[...document.querySelectorAll("input[data-i]:checked")].map(x=>x.dataset.i);
  const t="годные в серии {html.escape(os.path.basename(d))}: "+ids.join(" ");
  navigator.clipboard.writeText(t).then(()=>document.getElementById("s").textContent="скопировано: "+ids.length,
    ()=>document.getElementById("s").textContent=t);
}};
</script></body></html>''')
    json.dump([n for _, n in items], open(os.path.join(d, "gallery.json"), "w"), ensure_ascii=False)


def cmd_liked(d, nums):
    order = json.load(open(os.path.join(d, "gallery.json")))
    dst = os.path.join(ROOT, "refs", "liked")
    os.makedirs(dst, exist_ok=True)
    by_name = {name_of(p): p for p in scenarios(d)}
    for k in nums:
        n = order[int(k) - 1]
        shutil.copy(by_name[n], os.path.join(dst, n + ".yaml"))
        print("→ refs/liked/" + n + ".yaml")


if __name__ == "__main__":
    cmd, d = sys.argv[1], os.path.abspath(sys.argv[2])
    if cmd == "check":
        sys.exit(0 if cmd_check(d) else 1)
    elif cmd == "render":
        j = int(sys.argv[sys.argv.index("-j") + 1]) if "-j" in sys.argv else 2
        cmd_render(d, j)
    elif cmd == "liked":
        cmd_liked(d, sys.argv[3:])
