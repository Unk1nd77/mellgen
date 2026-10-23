"""Где в футаже видна фигура — за нужный кусок времени (catalog/figures.json, мерит tools/figures.py)."""
import json, os

from engine.paths import ROOT

_path = os.path.join(ROOT, "catalog", "figures.json")
figs = json.load(open(_path)) if os.path.exists(_path) else {}


def box(cid, t0=None, t1=None, flip=False):
    """[x0, y0, x1, y1] долями кадра клипа: где фигура бывает видна между t0 и t1 (секунды клипа).
    Без времени — за весь клип."""
    f = figs.get(cid)
    if not f:
        return [0.0, 0.0, 1.0, 1.0]
    bx = f["box"]
    fr = f.get("frames")
    if fr and t0 is not None:
        t1 = t0 if t1 is None else t1
        i0, i1 = max(0, int(t0 * 4) - 1), min(len(fr) - 1, int(t1 * 4) + 1)
        got = [b for b in fr[i0:i1 + 1] if b]
        if got:
            bx = [min(b[0] for b in got), min(b[1] for b in got), max(b[2] for b in got), max(b[3] for b in got)]
    return [1 - bx[2], bx[1], 1 - bx[0], bx[3]] if flip else list(bx)
