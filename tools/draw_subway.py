"""Рисует фон «Сабвей Сёрф в реальности» (assets/bg/subway.png) и поезд анфас (assets/bg/train.png, с прозрачностью)."""
import os, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG = os.path.join(ROOT, "assets", "bg")
W, H, HX, HY = 720, 1280, 360, 560   # горизонт и точка схода


def lane_x(k, y):
    """x рельса k (доля от -1.5 до 1.5) на высоте y: на горизонте сходятся в точку"""
    t = (y - HY) / (H - HY)
    return HX + k * 240 * t


def rails():
    out = []
    for lane in (-1, 0, 1):
        for side in (-0.32, 0.32):
            k = lane + side
            out.append(f'<line x1="{HX}" y1="{HY}" x2="{lane_x(k, H):.0f}" y2="{H}" stroke="#8a8f98" stroke-width="7"/>')
    for i in range(1, 22):             # шпалы, ближе — реже и толще
        t = (i / 21) ** 1.8
        y = HY + (H - HY) * t
        for lane in (-1, 0, 1):
            x0, x1 = lane_x(lane - 0.45, y), lane_x(lane + 0.45, y)
            out.append(f'<line x1="{x0:.0f}" y1="{y:.0f}" x2="{x1:.0f}" y2="{y:.0f}" stroke="#6b4a2b" stroke-width="{2 + 12 * t:.1f}"/>')
    return "".join(out)


def walls():
    tags = ["#ff3d7f", "#00d1ff", "#ffd400", "#7cff4f", "#ff7a00"]
    out = [f'<polygon points="0,{HY - 260} {HX - 30},{HY - 10} {HX - 30},{HY} 0,{H}" fill="#3b4a63"/>',
           f'<polygon points="{W},{HY - 260} {HX + 30},{HY - 10} {HX + 30},{HY} {W},{H}" fill="#34425a"/>']
    for i, c in enumerate(tags):      # граффити-пятна на стенах
        y = HY - 150 + i * 120
        out.append(f'<ellipse cx="{60 + (i % 2) * 40}" cy="{y}" rx="{50 + i * 6}" ry="{26 + i * 4}" fill="{c}" opacity="0.85"/>')
        out.append(f'<ellipse cx="{W - 70 - (i % 2) * 30}" cy="{y + 60}" rx="{46 + i * 5}" ry="{24 + i * 4}" fill="{tags[-1 - i]}" opacity="0.85"/>')
    return "".join(out)


bg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">
<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#36b6ff"/><stop offset="1" stop-color="#bfe9ff"/></linearGradient>
<linearGradient id="gr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9a8f80"/><stop offset="1" stop-color="#6e6458"/></linearGradient></defs>
<rect width="{W}" height="{HY}" fill="url(#sky)"/>
<ellipse cx="160" cy="150" rx="90" ry="30" fill="white" opacity="0.9"/><ellipse cx="540" cy="230" rx="110" ry="34" fill="white" opacity="0.9"/>
<rect y="{HY}" width="{W}" height="{H - HY}" fill="url(#gr)"/>
{walls()}{rails()}</svg>'''

train = '''<svg xmlns="http://www.w3.org/2000/svg" width="600" height="720">
<rect x="40" y="40" width="520" height="640" rx="70" fill="#f2c200" stroke="#1d1d1d" stroke-width="10"/>
<rect x="40" y="430" width="520" height="80" fill="#d9342b"/>
<rect x="95" y="100" width="410" height="250" rx="40" fill="#20303f" stroke="#1d1d1d" stroke-width="8"/>
<path d="M120 130 L250 130 L170 320 L120 320 Z" fill="#ffffff" opacity="0.18"/>
<circle cx="135" cy="580" r="44" fill="#fff6b0" stroke="#1d1d1d" stroke-width="8"/>
<circle cx="465" cy="580" r="44" fill="#fff6b0" stroke="#1d1d1d" stroke-width="8"/>
<rect x="240" y="545" width="120" height="70" rx="12" fill="#1d1d1d"/>
<text x="300" y="595" font-family="Arial" font-weight="bold" font-size="46" text-anchor="middle" fill="#f2c200">1337</text>
<rect x="250" y="10" width="100" height="40" rx="10" fill="#1d1d1d"/>
</svg>'''
for name, svg in (("subway", bg), ("train", train)):
    p = os.path.join(BG, name)
    open(p + ".svg", "w").write(svg)
    subprocess.run(["rsvg-convert", "-o", p + ".png", p + ".svg"], check=True)
print("готово")
