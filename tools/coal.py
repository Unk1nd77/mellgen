"""Рисует кучку тлеющих углей (PNG с прозрачностью) для сцены в бане."""
import math, random, subprocess, sys
out = sys.argv[1]
random.seed(7)
W, H = 420, 230
lumps, glow = [], []
# угли укладываются горкой: чем выше ряд, тем он уже
rows = 8
for r in range(rows):
    y = H - 30 - r * 23
    half = 190 * (1 - r / (rows + 0.6)) ** 0.8
    n = max(2, int(half / 17))
    for i in range(n):
        x = W / 2 - half + (2 * half) * (i + random.uniform(0.15, 0.85)) / n
        rx, ry = random.uniform(22, 34), random.uniform(16, 24)
        pts = []
        k = random.randint(6, 8)
        for j in range(k):
            a = 2 * math.pi * j / k + random.uniform(-0.25, 0.25)
            rr = random.uniform(0.75, 1.1)
            pts.append(f"{x + rx * rr * math.cos(a):.1f},{y + ry * rr * math.sin(a):.1f}")
        shade = random.randint(22, 52)
        lumps.append((y, f'<polygon points="{" ".join(pts)}" fill="rgb({shade},{shade-4},{shade-6})" stroke="#0c0a09" stroke-width="2"/>'
                         f'<path d="M{x-rx*0.5:.0f},{y-ry*0.55:.0f} q{rx*0.4:.0f},-{ry*0.35:.0f} {rx*0.9:.0f},0" stroke="rgb({shade+45},{shade+42},{shade+40})" stroke-width="3" fill="none" stroke-linecap="round" opacity="0.7"/>'))
        if r < 3 and random.random() < 0.7:
            glow.append(f'<ellipse cx="{x + random.uniform(-10, 10):.0f}" cy="{y + ry * 0.6:.0f}" rx="{rx*0.7:.0f}" ry="{ry*0.45:.0f}" fill="url(#ember)"/>')
lumps.sort()
sparks = "".join(f'<circle cx="{random.uniform(80, 340):.0f}" cy="{random.uniform(40, 150):.0f}" r="{random.uniform(1.5, 3.5):.1f}" fill="#ffb347" opacity="0.9"/>' for _ in range(9))
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">
<defs><radialGradient id="ember"><stop offset="0" stop-color="#fff2a0"/><stop offset="0.35" stop-color="#ff8a1a"/><stop offset="1" stop-color="#ff3d00" stop-opacity="0"/></radialGradient>
<radialGradient id="base" cx="0.5" cy="1" r="0.6"><stop offset="0" stop-color="#ff5a00" stop-opacity="0.85"/><stop offset="1" stop-color="#ff5a00" stop-opacity="0"/></radialGradient></defs>
<ellipse cx="{W/2}" cy="{H-14}" rx="200" ry="22" fill="#1a1412" opacity="0.8"/>
<ellipse cx="{W/2}" cy="{H-30}" rx="170" ry="70" fill="url(#base)"/>
{"".join(glow)}{"".join(l for _, l in lumps)}{"".join(glow[:4])}{sparks}</svg>'''
open(out.replace(".png", ".svg"), "w").write(svg)
subprocess.run(["rsvg-convert", "-o", out, out.replace(".png", ".svg")], check=True)
