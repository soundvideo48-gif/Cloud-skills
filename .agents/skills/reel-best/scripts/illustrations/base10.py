"""Short 10 illustrated scenes (1080x1920 SVG), dusk-gold Egyptian palette.

    python -I make_illustrations.py <out dir>      -> <name>.svg for each scene + icon layers
Captions sit in the top ~35% of each scene, so the art lives below it.
"""
import math, os, random, sys

W, H = 1080, 1920
GOLD, GOLD2, CREAM = "#F6C945", "#E0A800", "#F8EBD0"

DEFS = """
<defs>
 <linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#070a16"/><stop offset=".38" stop-color="#151a33"/>
  <stop offset=".62" stop-color="#4a2a3a"/><stop offset=".78" stop-color="#b8612a"/><stop offset="1" stop-color="#e7a24a"/>
 </linearGradient>
 <linearGradient id="night" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#05070f"/><stop offset=".55" stop-color="#101833"/><stop offset="1" stop-color="#26244a"/>
 </linearGradient>
 <linearGradient id="room" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#0c0806"/><stop offset=".5" stop-color="#2a170d"/><stop offset="1" stop-color="#3d2312"/>
 </linearGradient>
 <radialGradient id="sun" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#fff2b8"/><stop offset=".35" stop-color="#F6C945"/><stop offset="1" stop-color="#F6C945" stop-opacity="0"/>
 </radialGradient>
 <radialGradient id="glow" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#ffcf6a" stop-opacity=".85"/><stop offset="1" stop-color="#ffcf6a" stop-opacity="0"/>
 </radialGradient>
 <linearGradient id="goldmetal" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#fff0b0"/><stop offset=".45" stop-color="#F6C945"/><stop offset="1" stop-color="#9a6a08"/>
 </linearGradient>
 <linearGradient id="clay" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#6b3418"/><stop offset=".45" stop-color="#c06a32"/><stop offset="1" stop-color="#5a2a12"/>
 </linearGradient>
 <linearGradient id="sack" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#7a6040"/><stop offset=".5" stop-color="#c9a878"/><stop offset="1" stop-color="#6d5234"/>
 </linearGradient>
 <linearGradient id="wall" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#0a1416"/><stop offset="1" stop-color="#14262a"/>
 </linearGradient>
 <filter id="grain" x="0" y="0" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4" result="n"/>
  <feColorMatrix type="saturate" values="0"/>
  <feComponentTransfer><feFuncA type="table" tableValues="0 .10"/></feComponentTransfer>
 </filter>
 <filter id="soft"><feGaussianBlur stdDeviation="18"/></filter>
 <filter id="blur6"><feGaussianBlur stdDeviation="6"/></filter>
</defs>"""


def svg(body, bg=True):
    g = f'<rect width="{W}" height="{H}" filter="url(#grain)" fill="#fff"/>' if bg else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{DEFS}{body}{g}</svg>'


def stars(n, seed, ymax):
    r = random.Random(seed)
    return "".join(f'<circle cx="{r.uniform(0, W):.0f}" cy="{r.uniform(0, ymax):.0f}" r="{r.choice([1.2, 1.6, 2.2, 3])}" '
                   f'fill="{CREAM}" opacity="{r.uniform(.3, .9):.2f}"/>' for _ in range(n))


def palm(x, y, s, col="#140b08"):
    trunk = f'<path d="M{x},{y} C{x+12*s},{y-120*s} {x-8*s},{y-240*s} {x+22*s},{y-360*s}" stroke="{col}" stroke-width="{16*s}" fill="none" stroke-linecap="round"/>'
    tx, ty = x + 22 * s, y - 360 * s
    fr = ""
    for a in (-160, -125, -90, -55, -20, 15, 200, 240):
        r = math.radians(a)
        ex, ey = tx + math.cos(r) * 150 * s, ty + math.sin(r) * 80 * s + 40 * s
        cx, cy = tx + math.cos(r) * 80 * s, ty + math.sin(r) * 70 * s - 30 * s
        fr += f'<path d="M{tx},{ty} Q{cx},{cy} {ex},{ey} Q{cx},{cy+18*s} {tx},{ty+6*s}Z" fill="{col}"/>'
    return trunk + fr


def figure(x, y, s, col="#120a07", staff=False, bundle=False):
    p = (f'<circle cx="{x}" cy="{y-118*s}" r="{15*s}" fill="{col}"/>'
         f'<path d="M{x-14*s},{y-100*s} L{x+14*s},{y-100*s} L{x+28*s},{y} L{x-28*s},{y}Z" fill="{col}"/>')
    if staff:
        p += f'<line x1="{x+30*s}" y1="{y-140*s}" x2="{x+34*s}" y2="{y}" stroke="{col}" stroke-width="{5*s}" stroke-linecap="round"/>'
    if bundle:
        p += f'<ellipse cx="{x-4*s}" cy="{y-150*s}" rx="{26*s}" ry="{14*s}" fill="{col}"/>'
    return p


def jar(x, y, s, fill="url(#clay)"):
    return (f'<path d="M{x-16*s},{y-120*s} L{x+16*s},{y-120*s} L{x+14*s},{y-104*s} C{x+52*s},{y-90*s} {x+50*s},{y-30*s} {x+20*s},{y} '
            f'L{x-20*s},{y} C{x-50*s},{y-30*s} {x-52*s},{y-90*s} {x-14*s},{y-104*s}Z" fill="{fill}"/>'
            f'<path d="M{x-16*s},{y-120*s} L{x+16*s},{y-120*s}" stroke="#2a1208" stroke-width="{4*s}"/>'
            f'<path d="M{x-30*s},{y-70*s} Q{x},{y-62*s} {x+30*s},{y-70*s}" stroke="#3a1a0a" stroke-width="{3*s}" fill="none" opacity=".6"/>'
            f'<ellipse cx="{x-14*s}" cy="{y-78*s}" rx="{6*s}" ry="{20*s}" fill="#ffd9a0" opacity=".25"/>')


def sack(x, y, s, slump=False):
    if slump:
        return (f'<path d="M{x-70*s},{y} C{x-80*s},{y-40*s} {x-40*s},{y-70*s} {x},{y-62*s} C{x+50*s},{y-70*s} {x+80*s},{y-36*s} {x+76*s},{y}Z" fill="url(#sack)"/>'
                f'<path d="M{x-6*s},{y-62*s} l-8,-18 l26,0 l-6,18" fill="#6d5234"/>')
    return (f'<path d="M{x-52*s},{y} C{x-66*s},{y-90*s} {x-40*s},{y-150*s} {x-18*s},{y-168*s} L{x+18*s},{y-168*s} '
            f'C{x+40*s},{y-150*s} {x+66*s},{y-90*s} {x+52*s},{y}Z" fill="url(#sack)"/>'
            f'<path d="M{x-24*s},{y-168*s} Q{x},{y-190*s} {x+24*s},{y-168*s}" stroke="#4a3520" stroke-width="{6*s}" fill="none"/>')


def egypt_band(y, h=40, col=GOLD2, op=.55):
    out = f'<rect x="0" y="{y}" width="{W}" height="{h}" fill="none" stroke="{col}" stroke-width="3" opacity="{op}"/>'
    for i in range(0, W, 60):
        out += f'<path d="M{i+10},{y+h-8} L{i+30},{y+8} L{i+50},{y+h-8}" stroke="{col}" stroke-width="3" fill="none" opacity="{op}"/>'
    return out


# ---------------------------------------------------------------- scenes
def s_caravan():
    b = f'<rect width="{W}" height="{H}" fill="url(#dusk)"/>' + stars(70, 1, 700)
    b += f'<circle cx="{W/2}" cy="1260" r="420" fill="url(#sun)" opacity=".9"/><circle cx="{W/2}" cy="1260" r="120" fill="#ffe7a0"/>'
    b += '<path d="M120,1330 L330,1040 L540,1330Z" fill="#3a1f16"/><path d="M330,1040 L540,1330 L410,1330Z" fill="#5a3020"/>'
    b += '<path d="M600,1330 L760,1110 L920,1330Z" fill="#33190f"/><path d="M760,1110 L920,1330 L820,1330Z" fill="#4e2a19"/>'
    b += '<path d="M0,1330 C260,1290 520,1360 1080,1300 L1080,1920 L0,1920Z" fill="#2b170c"/>'
    b += '<path d="M0,1480 C300,1420 700,1520 1080,1450 L1080,1920 L0,1920Z" fill="#1c0f08"/>'
    b += '<path d="M0,1650 C380,1590 640,1700 1080,1620 L1080,1920 L0,1920Z" fill="#100805"/>'
    b += palm(80, 1500, 1.15) + palm(990, 1480, 1.0) + palm(930, 1520, .7)
    xs = [300, 430, 560, 690]
    for i, x in enumerate(xs):
        b += figure(x, 1560 - i * 6, 1.25, staff=(i == 0), bundle=(i > 0))
    b += f'<path d="M{xs[0]+20},1490 Q{(xs[0]+xs[-1])/2},1530 {xs[-1]-20},1468" stroke="#c9a878" stroke-width="4" fill="none" opacity=".8"/>'
    return svg(b)


def s_house():
    b = f'<rect width="{W}" height="{H}" fill="url(#night)"/>' + stars(120, 2, 900)
    b += f'<circle cx="850" cy="660" r="62" fill="{CREAM}" opacity=".95"/><circle cx="850" cy="660" r="180" fill="url(#glow)" opacity=".35"/>'
    b += '<rect x="140" y="900" width="800" height="560" fill="#1b1a2c"/><rect x="110" y="860" width="860" height="56" fill="#2a2840"/>'
    b += '<rect x="110" y="852" width="860" height="10" fill="#E0A800" opacity=".7"/>'
    for x in (200, 340, 690, 830):
        b += f'<rect x="{x}" y="930" width="54" height="530" fill="#2e2c46"/>'
        b += f'<path d="M{x-14},930 Q{x+27},880 {x+68},930Z" fill="#E0A800" opacity=".85"/>'
    b += '<rect x="400" y="1000" width="280" height="520" fill="url(#glow)" opacity=".7" filter="url(#soft)"/>'
    b += '<rect x="440" y="1060" width="200" height="400" rx="100" ry="100" fill="#ffcf6a"/>'
    b += '<rect x="440" y="1160" width="200" height="300" fill="#ffcf6a"/>'
    b += '<rect x="0" y="1460" width="1080" height="460" fill="#0b0d1a"/>'
    b += '<rect x="170" y="1520" width="740" height="250" fill="#121a36"/>'
    b += ''.join(f'<rect x="{500 - i*6}" y="{1540 + i*34}" width="{80 + i*12}" height="6" fill="#ffcf6a" opacity="{.55 - i*.08:.2f}"/>' for i in range(6))
    b += palm(60, 1480, 1.3, "#06070d") + palm(1010, 1470, 1.2, "#06070d")
    return svg(b)


def s_keys_bg():
    b = f'<rect width="{W}" height="{H}" fill="url(#room)"/>'
    b += f'<circle cx="540" cy="1150" r="460" fill="url(#glow)" opacity=".45"/>'
    b += egypt_band(1700, 46, GOLD2, .45)
    for i in range(7):
        b += jar(110 + i * 145, 1690, .9 + (i % 2) * .12)
    return svg(b)


def l_key():
    k = ('<g transform="translate(540 1130) rotate(-28)">'
         '<circle cx="-250" cy="0" r="120" fill="none" stroke="url(#goldmetal)" stroke-width="44"/>'
         '<circle cx="-250" cy="0" r="46" fill="none" stroke="url(#goldmetal)" stroke-width="16"/>'
         '<rect x="-140" y="-26" width="430" height="52" rx="12" fill="url(#goldmetal)"/>'
         '<rect x="200" y="20" width="40" height="110" fill="url(#goldmetal)"/><rect x="260" y="20" width="34" height="80" fill="url(#goldmetal)"/>'
         '<rect x="-120" y="-40" width="26" height="80" rx="6" fill="#b07d10"/></g>')
    ring = '<ellipse cx="540" cy="1130" rx="380" ry="380" fill="none" stroke="#F6C945" stroke-width="2" opacity=".25"/>'
    return svg(ring + k, bg=False)


def s_store():
    b = f'<rect width="{W}" height="{H}" fill="url(#room)"/>'
    b += '<circle cx="190" cy="760" r="260" fill="url(#glow)" opacity=".8"/>'
    b += '<path d="M150,790 Q190,700 230,790 Q190,820 150,790Z" fill="#7a4a1a"/><path d="M190,720 q-14,-30 0,-56 q14,26 0,56Z" fill="#ffd36a"/>'
    for y in (1040, 1330):
        b += f'<rect x="60" y="{y}" width="960" height="22" fill="#5a3418"/><rect x="60" y="{y+22}" width="960" height="8" fill="#1a0c05"/>'
    for i in range(6):
        b += jar(140 + i * 160, 1040, 1.15)
    for i in range(6):
        b += jar(140 + i * 160, 1330, 1.0 + (i % 3) * .08)
    b += '<rect x="0" y="1600" width="1080" height="320" fill="#1a0e07"/>'
    b += sack(220, 1760, 1.2) + sack(400, 1770, 1.05) + sack(690, 1780, 1.0, slump=True)
    r = random.Random(7)
    for _ in range(70):
        b += f'<ellipse cx="{r.gauss(800, 60):.0f}" cy="{r.uniform(1765, 1800):.0f}" rx="5" ry="3" fill="#f2e4c4" opacity=".9"/>'
    return svg(b)


def s_wall():
    b = f'<rect width="{W}" height="{H}" fill="url(#wall)"/>'
    b += egypt_band(760, 40, GOLD2, .5) + egypt_band(1820, 40, GOLD2, .5)
    for y in (1000, 1290, 1580):
        b += f'<circle cx="540" cy="{y}" r="128" fill="#0d1b1e" stroke="#E0A800" stroke-width="4" opacity=".9"/>'
    return svg(b)


def l_icon(kind, y):
    g = f'<circle cx="540" cy="{y}" r="150" fill="url(#glow)" opacity=".55"/>'
    if kind == "scroll":
        g += (f'<rect x="440" y="{y-70}" width="200" height="140" fill="{CREAM}"/>'
              f'<rect x="420" y="{y-86}" width="34" height="172" rx="17" fill="url(#goldmetal)"/><rect x="626" y="{y-86}" width="34" height="172" rx="17" fill="url(#goldmetal)"/>'
              + "".join(f'<line x1="470" y1="{y-40+i*22}" x2="{610-(i%2)*30}" y2="{y-40+i*22}" stroke="#7a5a2a" stroke-width="6"/>' for i in range(5)))
    elif kind == "crook":
        g += (f'<path d="M560,{y+100} L560,{y-40} C560,{y-110} 470,{y-110} 470,{y-50} C470,{y-20} 500,{y-14} 512,{y-34}" '
              f'stroke="url(#goldmetal)" stroke-width="22" fill="none" stroke-linecap="round"/>'
              f'<rect x="520" y="{y+100}" width="80" height="16" rx="8" fill="#9a6a08"/>')
    else:  # scales
        g += (f'<line x1="540" y1="{y-90}" x2="540" y2="{y+90}" stroke="url(#goldmetal)" stroke-width="14"/>'
              f'<rect x="490" y="{y+88}" width="100" height="16" rx="8" fill="url(#goldmetal)"/>'
              f'<line x1="440" y1="{y-60}" x2="640" y2="{y-60}" stroke="url(#goldmetal)" stroke-width="12" stroke-linecap="round"/>'
              f'<circle cx="540" cy="{y-96}" r="12" fill="#F6C945"/>'
              + "".join(f'<line x1="{cx}" y1="{y-60}" x2="{cx-34}" y2="{y+10}" stroke="#F6C945" stroke-width="3"/>'
                        f'<line x1="{cx}" y1="{y-60}" x2="{cx+34}" y2="{y+10}" stroke="#F6C945" stroke-width="3"/>'
                        f'<path d="M{cx-44},{y+10} Q{cx},{y+50} {cx+44},{y+10}Z" fill="url(#goldmetal)"/>' for cx in (440, 640)))
    return svg(g, bg=False)


def s_road():
    b = f'<rect width="{W}" height="{H}" fill="url(#dusk)"/>' + stars(90, 3, 800)
    b += '<path d="M0,1180 C300,1150 700,1200 1080,1160 L1080,1920 L0,1920Z" fill="#2b170c"/>'
    b += '<path d="M470,1920 C470,1700 640,1600 560,1460 C500,1360 560,1250 548,1190 L532,1190 C540,1250 470,1360 520,1460 C580,1600 300,1700 230,1920Z" fill="#c9a878" opacity=".55"/>'
    b += '<circle cx="545" cy="1150" r="90" fill="url(#glow)" opacity=".8"/>'
    b += '<rect x="510" y="1120" width="70" height="60" fill="#1a0f0a"/><path d="M500,1122 L545,1090 L590,1122Z" fill="#1a0f0a"/>'
    b += '<rect x="534" y="1146" width="18" height="34" fill="#ffcf6a"/>'
    b += palm(140, 1300, .9) + palm(950, 1320, 1.0)
    b += '<path d="M0,1700 C300,1660 640,1740 1080,1680 L1080,1920 L0,1920Z" fill="#100805" opacity=".9"/>'
    return svg(b)


def s_coat():
    b = f'<rect width="{W}" height="{H}" fill="url(#room)"/>'
    b += '<circle cx="540" cy="1250" r="520" fill="url(#glow)" opacity=".5"/>'
    b += '<rect x="300" y="780" width="480" height="24" rx="12" fill="#6b4220"/><circle cx="540" cy="770" r="18" fill="#6b4220"/>'
    coat = "M420,800 L660,800 L800,900 L760,1000 L690,960 L720,1640 L360,1640 L390,960 L320,1000 L280,900Z"
    cols = ["#c0392b", "#e67e22", "#f1c40f", "#27ae60", "#2980b9", "#8e44ad", "#d35400", "#16a085", "#c0392b", "#f39c12"]
    b += f'<clipPath id="cc"><path d="{coat}"/></clipPath><g clip-path="url(#cc)">'
    for i, c in enumerate(cols * 2):
        b += f'<rect x="{270+i*28}" y="780" width="28" height="900" fill="{c}"/>'
    b += '<rect x="270" y="780" width="560" height="900" fill="url(#room)" opacity=".18"/></g>'
    b += f'<path d="{coat}" fill="none" stroke="#2a150a" stroke-width="6"/>'
    b += '<path d="M500,800 L540,900 L580,800" fill="#2a150a"/>'
    b += ('<g transform="translate(540 700)"><path d="M-90,40 L-90,-20 L-45,15 L0,-45 L45,15 L90,-20 L90,40Z" fill="url(#goldmetal)"/>'
          '<rect x="-90" y="36" width="180" height="22" rx="6" fill="#b07d10"/><circle cx="0" cy="-48" r="10" fill="#fff0b0"/></g>')
    r = random.Random(5)
    for _ in range(9):
        x, y, s = r.uniform(180, 900), r.uniform(820, 1500), r.uniform(10, 22)
        b += f'<path d="M{x},{y-s} L{x+s*.25},{y-s*.25} L{x+s},{y} L{x+s*.25},{y+s*.25} L{x},{y+s} L{x-s*.25},{y+s*.25} L{x-s},{y} L{x-s*.25},{y-s*.25}Z" fill="#F6C945"/>'
    b += '<rect x="0" y="1660" width="1080" height="260" fill="#120a05"/>'
    return svg(b)


SCENES = {"il_caravan": s_caravan, "il_house": s_house, "il_keys_bg": s_keys_bg, "il_key": l_key, "il_store": s_store,
          "il_wall": s_wall, "il_scroll": lambda: l_icon("scroll", 1000), "il_crook": lambda: l_icon("crook", 1290),
          "il_scales": lambda: l_icon("scales", 1580), "il_road": s_road, "il_coat": s_coat}

if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for n, fn in SCENES.items():
        open(os.path.join(out, n + ".svg"), "w", encoding="utf-8").write(fn())
    print(len(SCENES), "svgs")
