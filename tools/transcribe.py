"""Распознаёт речь во всех футажах с прозрачностью: слова с таймкодами -> words.json"""
import json, os, sys, mlx_whisper
memes, out = sys.argv[1], sys.argv[2]
items = json.load(open(os.path.join(memes, "memes.json")))["items"]
res = json.load(open(out)) if os.path.exists(out) else {}
for k, v in items.items():
    if k in res or v.get("k") != "video" or not v.get("alpha") or not v.get("voice"):
        continue
    src = os.path.join(os.path.dirname(memes), v["alpha"]["webm"])
    r = mlx_whisper.transcribe(src, path_or_hf_repo="mlx-community/whisper-large-v3-turbo",
                               language="ru", word_timestamps=True, initial_prompt=v.get("p") or None)
    res[k] = [{"w": w["word"].strip(), "s": round(w["start"], 2), "e": round(w["end"], 2)}
              for seg in r["segments"] for w in seg.get("words", [])]
    json.dump(res, open(out, "w"), ensure_ascii=False)
    print(k, " ".join(x["w"] for x in res[k])[:100], flush=True)
