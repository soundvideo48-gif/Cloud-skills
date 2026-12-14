"""Shared illustration library for the IGNITE 10 Dec reels (1080x1920 SVG, dusk-gold palette).

    python -I library.py <out dir> [name ...]     -> <name>.svg (all motifs when no names are given)
Captions sit in the top ~35% of every scene, so the art lives below y ~ 680.
Reuses the helpers and Short 10 scenes in base10.py.
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base10 as B
from base10 import W, H, GOLD, GOLD2, CREAM, svg, stars, palm, figure, jar, sack, egypt_band

SEA = ('<linearGradient id="sea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#16213f"/>'
       '<stop offset="1" stop-color="#05070f"/></linearGradient>')


def S(body, extra=""):
    s = svg(body)
    return s.replace("</defs>", extra + "</defs>", 1) if extra else s


def sky(kind="dusk", n=90, seed=1, ymax=900):
    return f'<rect width="{W}" height="{H}" fill="url(#{kind})"/>' + (stars(n, seed, ymax) if n else "")


def hills(y, col, amp=40, seed=0):
    r = random.Random(seed)
    pts = " ".join(f"{x},{y + r.uniform(-amp, amp):.0f}" for x in range(0, W + 120, 120))
    return f'<polyline points="0,{H} {pts} {W},{H}" fill="{col}"/>'


def waves(y, col, amp=26, n=8, phase=0):
    d = f"M0,{y}"
    step = W / n
    for i in range(n):
        x0 = i * step
        d += f" Q{x0 + step/4:.0f},{y - amp + (phase % 2) * 8} {x0 + step/2:.0f},{y} T{x0 + step:.0f},{y}"
    return f'<path d="{d} L{W},{H} L0,{H}Z" fill="{col}"/>'


def boat(x, y, s=1.0, col="#0b0705", sail="#e8d8b0"):
    return (f'<path d="M{x-120*s},{y} L{x+120*s},{y} L{x+80*s},{y+46*s} L{x-80*s},{y+46*s}Z" fill="{col}"/>'
            f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y-230*s}" stroke="{col}" stroke-width="{8*s}"/>'
            f'<path d="M{x+6*s},{y-220*s} L{x+6*s},{y-20*s} L{x+110*s},{y-20*s}Z" fill="{sail}"/>')


def bolt(x, y, s=1.0):
    return (f'<path d="M{x},{y} L{x-40*s},{y+150*s} L{x-6*s},{y+150*s} L{x-36*s},{y+300*s} L{x+40*s},{y+110*s} L{x+6*s},{y+110*s} L{x+30*s},{y}Z" '
            f'fill="#fff6c8"/><circle cx="{x}" cy="{y+150*s}" r="{160*s}" fill="url(#glow)" opacity=".35"/>')


def spark(x, y, s, col=GOLD):
    return (f'<path d="M{x},{y-s} L{x+s*.25},{y-s*.25} L{x+s},{y} L{x+s*.25},{y+s*.25} L{x},{y+s} L{x-s*.25},{y+s*.25} '
            f'L{x-s},{y} L{x-s*.25},{y-s*.25}Z" fill="{col}"/>')


def sparks(n, seed, y0=820, y1=1500):
    r = random.Random(seed)
    return "".join(spark(r.uniform(120, 960), r.uniform(y0, y1), r.uniform(8, 20)) for _ in range(n))


def ground(y=1660, col="#120a05"):
    return f'<rect x="0" y="{y}" width="{W}" height="{H-y}" fill="{col}"/>'


# ----------------------------------------------------------------------------- motifs
def m_storm_sea():
    b = sky("night", 0) + '<rect width="1080" height="900" fill="#0a0f1e" opacity=".5"/>'
    for cx, cy, r in [(200, 760, 220), (520, 720, 260), (860, 780, 230), (380, 820, 200), (720, 840, 220)]:
        b += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#1c2236" opacity=".95"/>'
    b += bolt(700, 880, 1.0)
    b += waves(1300, "#101a33", 60, 6) + boat(520, 1330, 1.1) + waves(1420, "#0a1226", 70, 5, 1) + waves(1600, "#060b18", 60, 7)
    return S(b)


def m_sinking():
    b = sky("night", 60, 11, 900)
    b += '<circle cx="540" cy="760" r="380" fill="url(#glow)" opacity=".55"/>'
    b += ('<path d="M560,1120 C590,1060 600,960 640,880 L668,890 C640,960 636,1060 620,1130Z" fill="#e8d2a8"/>'
          '<path d="M640,880 C650,840 700,840 700,870 C700,900 676,905 668,890Z" fill="#e8d2a8"/>')
    b += ('<path d="M470,1250 C470,1180 500,1120 540,1080 L566,1100 C536,1140 520,1190 520,1260Z" fill="#2a1c14"/>'
          '<path d="M540,1080 C548,1040 590,1040 590,1070 C590,1096 570,1104 566,1100Z" fill="#2a1c14"/>')
    b += waves(1230, "#101a33", 50, 6) + waves(1360, "#0a1226", 60, 5, 1) + waves(1560, "#060b18", 50, 7)
    return S(b)


def m_eye():
    b = sky("night", 80, 4, 900)
    b += '<circle cx="540" cy="1180" r="420" fill="url(#glow)" opacity=".35"/>'
    b += '<path d="M150,1180 Q540,860 930,1180 Q540,1500 150,1180Z" fill="#f3e6c8"/>'
    b += '<circle cx="540" cy="1180" r="170" fill="url(#goldmetal)"/><circle cx="540" cy="1180" r="80" fill="#0b0705"/>'
    b += '<circle cx="590" cy="1130" r="30" fill="#fff" opacity=".9"/>'
    b += '<path d="M150,1180 Q540,860 930,1180" fill="none" stroke="#0b0705" stroke-width="22"/>'
    b += spark(540, 760, 40, "#fff2b8")
    return S(b)


def m_target():
    b = sky("night", 70, 5, 800)
    for i, c in enumerate(["#3a1d10", "#F6C945", "#3a1d10", "#F6C945", "#c0392b"]):
        b += f'<circle cx="540" cy="1200" r="{330 - i * 66}" fill="{c}"/>'
    b += ('<g transform="rotate(-35 540 1200)"><line x1="540" y1="1200" x2="1000" y2="1200" stroke="#e8d8b0" stroke-width="12"/>'
          '<path d="M940,1200 L1010,1170 L990,1200 L1010,1230Z" fill="#c9a878"/></g>')
    b += '<circle cx="540" cy="1200" r="460" fill="url(#glow)" opacity=".25"/>'
    return S(b)


def m_lighthouse():
    b = sky("night", 100, 6, 1000)
    b += '<path d="M540,860 L1080,640 L1080,980Z" fill="#ffe9a0" opacity=".28"/><path d="M540,860 L0,700 L0,1000Z" fill="#ffe9a0" opacity=".18"/>'
    b += '<path d="M480,1480 L500,900 L580,900 L600,1480Z" fill="#e8dcc0"/>'
    for y in (1000, 1140, 1280):
        b += f'<path d="M{496 - (y-900)*.03:.0f},{y} L{584 + (y-900)*.03:.0f},{y} L{588 + (y-900)*.03:.0f},{y+50} L{492 - (y-900)*.03:.0f},{y+50}Z" fill="#b03a2e"/>'
    b += '<rect x="486" y="820" width="108" height="80" fill="#ffd36a"/><path d="M470,820 L540,760 L610,820Z" fill="#2a1c14"/>'
    b += '<circle cx="540" cy="860" r="150" fill="url(#glow)"/>'
    b += '<path d="M300,1480 L780,1480 L860,1560 L220,1560Z" fill="#1a120c"/>'
    b += waves(1520, "#0e1830", 30, 8) + waves(1640, "#070c1a", 34, 6, 1)
    return S(b)


def m_door():
    b = f'<rect width="{W}" height="{H}" fill="#120c0a"/>'
    for y in range(700, 1700, 90):
        off = 0 if (y // 90) % 2 else 70
        for x in range(-off, W, 140):
            b += f'<rect x="{x+3}" y="{y+3}" width="134" height="84" fill="#24170f"/>'
    b += '<path d="M380,1680 L700,1680 L1000,1920 L80,1920Z" fill="#ffd36a" opacity=".35"/>'
    b += '<rect x="380" y="980" width="320" height="700" fill="#fff1c0"/><rect x="380" y="980" width="320" height="700" fill="url(#glow)"/>'
    b += '<path d="M380,980 L300,1020 L300,1720 L380,1680Z" fill="#3a2414"/>'
    b += '<circle cx="540" cy="1300" r="420" fill="url(#glow)" opacity=".5"/>'
    b += figure(540, 1660, 1.5, "#2a1a10")
    return S(b)


def m_maze():
    b = f'<rect width="{W}" height="{H}" fill="#0d0a14"/>'
    r = random.Random(9)
    cell, x0, y0, n = 90, 90, 760, 10
    for i in range(n):
        for j in range(n):
            x, y = x0 + i * cell, y0 + j * cell
            if r.random() < .55:
                b += f'<line x1="{x}" y1="{y}" x2="{x+cell}" y2="{y}" stroke="#3a3356" stroke-width="14" stroke-linecap="round"/>'
            if r.random() < .55:
                b += f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y+cell}" stroke="#3a3356" stroke-width="14" stroke-linecap="round"/>'
    path = "M135,1625 L135,1445 L315,1445 L315,1265 L495,1265 L495,1085 L675,1085 L675,905 L945,905 L945,760"
    b += f'<path d="{path}" stroke="#F6C945" stroke-width="16" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    b += '<circle cx="945" cy="740" r="120" fill="url(#glow)"/>' + spark(945, 720, 30, "#fff2b8")
    return S(b)


def m_diamond():
    b = f'<rect width="{W}" height="{H}" fill="#08070a"/>'
    r = random.Random(3)
    for _ in range(26):
        x, y, s = r.uniform(80, 1000), r.uniform(1380, 1820), r.uniform(40, 90)
        b += f'<path d="M{x-s},{y} L{x-s*.4},{y-s*.8} L{x+s*.5},{y-s*.7} L{x+s},{y} L{x+s*.3},{y+s*.5} L{x-s*.6},{y+s*.4}Z" fill="#1c1a1e"/>'
    b += '<circle cx="540" cy="1150" r="420" fill="url(#glow)" opacity=".5"/>'
    b += ('<g transform="translate(540 1150)"><path d="M-200,-60 L-110,-160 L110,-160 L200,-60 L0,200Z" fill="#cfe8ff"/>'
          '<path d="M-200,-60 L200,-60 L0,200Z" fill="#9cc8f0"/><path d="M-110,-160 L-60,-60 L0,-160 L60,-60 L110,-160" fill="none" stroke="#ffffff" stroke-width="5"/>'
          '<path d="M-200,-60 L-60,-60 L0,200 L60,-60 L200,-60" fill="none" stroke="#e8f4ff" stroke-width="4"/></g>')
    b += spark(700, 1010, 36, "#ffffff") + spark(380, 1060, 22, "#ffffff")
    return S(b)


def m_furnace():
    b = f'<rect width="{W}" height="{H}" fill="url(#room)"/>'
    b += '<path d="M200,1800 L200,1100 Q540,880 880,1100 L880,1800Z" fill="#2a1a12"/>'
    b += '<path d="M300,1800 L300,1250 Q540,1080 780,1250 L780,1800Z" fill="#0a0503"/>'
    for c, s in [("#c0392b", 1.0), ("#e67e22", .8), ("#F6C945", .6), ("#fff2b8", .35)]:
        b += (f'<path d="M{540-200*s},1760 C{540-220*s},{1600-80*s} {540-80*s},{1500-120*s} {540},{1320+ (1-s)*260} '
              f'C{540+80*s},{1500-120*s} {540+220*s},{1600-80*s} {540+200*s},1760Z" fill="{c}"/>')
    b += '<path d="M400,1480 L680,1480 L640,1600 L440,1600Z" fill="#5a4a3a"/><ellipse cx="540" cy="1480" rx="140" ry="22" fill="url(#goldmetal)"/>'
    b += '<circle cx="540" cy="1500" r="380" fill="url(#glow)" opacity=".6"/>'
    return S(b)


def m_crack_flower():
    b = f'<rect width="{W}" height="{H}" fill="#14100e"/>'
    b += '<rect x="0" y="1300" width="1080" height="620" fill="#3a3330"/>'
    b += '<path d="M540,1300 L500,1420 L560,1520 L490,1660 L540,1920" stroke="#0a0806" stroke-width="18" fill="none"/>'
    b += '<path d="M540,1300 C530,1180 560,1080 545,960" stroke="#3f8a3a" stroke-width="12" fill="none"/>'
    b += '<path d="M545,1150 C470,1130 450,1080 470,1060 C510,1070 540,1100 545,1150Z" fill="#4fa64a"/>'
    b += '<path d="M548,1060 C620,1040 650,990 630,975 C590,985 560,1010 548,1060Z" fill="#4fa64a"/>'
    for a in range(0, 360, 45):
        r = math.radians(a)
        cx, cy = 545 + math.cos(r) * 46, 930 + math.sin(r) * 46
        b += f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="40" ry="22" transform="rotate({a} {cx:.0f} {cy:.0f})" fill="#F6C945"/>'
    b += '<circle cx="545" cy="930" r="30" fill="#b5651d"/><circle cx="545" cy="980" r="320" fill="url(#glow)" opacity=".45"/>'
    return S(b)


def m_rough_road():
    b = sky("dusk", 60, 7, 700)
    b += '<circle cx="540" cy="1120" r="300" fill="url(#sun)" opacity=".7"/>'
    b += hills(1150, "#2b170c", 50, 2)
    b += '<path d="M520,1150 L560,1150 C640,1300 420,1420 640,1580 C760,1680 900,1800 1000,1920 L120,1920 C260,1780 420,1660 360,1560 C240,1420 470,1300 520,1150Z" fill="#6b5236"/>'
    r = random.Random(12)
    for _ in range(40):
        x, y = r.uniform(250, 820), r.uniform(1300, 1900)
        s = (y - 1150) / 40
        b += f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{s*1.4:.0f}" ry="{s*.7:.0f}" fill="#3a2a1a"/>'
    b += palm(80, 1360, 1.0) + palm(980, 1330, .9)
    return S(b)


def m_smooth_road():
    b = sky("dusk", 60, 8, 700) + '<circle cx="540" cy="1120" r="300" fill="url(#sun)" opacity=".7"/>' + hills(1150, "#2b170c", 30, 3)
    b += '<path d="M525,1150 L555,1150 L900,1920 L180,1920Z" fill="#3a3a44"/>'
    for y in range(1180, 1920, 90):
        t = (y - 1150) / 770
        b += f'<rect x="{540 - 4 - 6*t:.0f}" y="{y}" width="{8 + 12*t:.0f}" height="{30 + 30*t:.0f}" fill="#F6C945"/>'
    return S(b)


def m_book_quill():
    b = f'<rect width="{W}" height="{H}" fill="url(#room)"/>' + '<circle cx="540" cy="1250" r="480" fill="url(#glow)" opacity=".55"/>'
    b += '<path d="M140,1500 Q340,1400 540,1460 Q740,1400 940,1500 L940,1560 Q740,1470 540,1530 Q340,1470 140,1560Z" fill="#6b4220"/>'
    b += '<path d="M160,1480 Q340,1380 540,1440 L540,1120 Q340,1060 160,1160Z" fill="#f3e6c8"/>'
    b += '<path d="M920,1480 Q740,1380 540,1440 L540,1120 Q740,1060 920,1160Z" fill="#ead9b4"/>'
    for i in range(7):
        y = 1180 + i * 38
        b += f'<path d="M200,{y + 10 - i*2} Q340,{y - 40} 500,{y}" stroke="#8a6a3a" stroke-width="5" fill="none" opacity=".7"/>'
        if i < 4:
            b += f'<path d="M580,{y} Q740,{y - 40} 880,{y + 10 - i*2}" stroke="#8a6a3a" stroke-width="5" fill="none" opacity=".7"/>'
    b += ('<g transform="rotate(30 760 1150)"><path d="M760,1350 C700,1150 720,900 820,780 C850,950 820,1150 770,1350Z" fill="#f8f2e0"/>'
          '<line x1="768" y1="1360" x2="800" y2="820" stroke="#c9a878" stroke-width="5"/></g>')
    b += sparks(6, 21, 900, 1150)
    return S(b)


def m_hourglass():
    b = f'<rect width="{W}" height="{H}" fill="url(#room)"/>' + '<circle cx="540" cy="1240" r="460" fill="url(#glow)" opacity=".5"/>'
    b += '<rect x="330" y="820" width="420" height="40" rx="10" fill="url(#goldmetal)"/><rect x="330" y="1640" width="420" height="40" rx="10" fill="url(#goldmetal)"/>'
    b += '<rect x="350" y="860" width="18" height="780" fill="#9a6a08"/><rect x="712" y="860" width="18" height="780" fill="#9a6a08"/>'
    b += '<path d="M400,860 L680,860 C680,1080 560,1180 560,1250 C560,1320 680,1420 680,1640 L400,1640 C400,1420 520,1320 520,1250 C520,1180 400,1080 400,860Z" fill="#cfe2ee" opacity=".35" stroke="#e8f4ff" stroke-width="4"/>'
    b += '<path d="M450,1000 L630,1000 C620,1100 560,1170 540,1210 C520,1170 460,1100 450,1000Z" fill="#e8c27a"/>'
    b += '<line x1="540" y1="1210" x2="540" y2="1560" stroke="#e8c27a" stroke-width="5"/>'
    b += '<path d="M430,1640 C440,1560 500,1520 540,1520 C580,1520 640,1560 650,1640Z" fill="#e8c27a"/>'
    return S(b)


def m_clock():
    b = sky("night", 60, 13, 800) + '<circle cx="540" cy="1220" r="460" fill="url(#glow)" opacity=".4"/>'
    b += '<circle cx="540" cy="1220" r="330" fill="#f3e6c8" stroke="url(#goldmetal)" stroke-width="34"/>'
    for i in range(12):
        a = math.radians(i * 30)
        b += f'<line x1="{540 + math.sin(a)*270:.0f}" y1="{1220 - math.cos(a)*270:.0f}" x2="{540 + math.sin(a)*300:.0f}" y2="{1220 - math.cos(a)*300:.0f}" stroke="#2a1c14" stroke-width="{12 if i % 3 == 0 else 6}"/>'
    b += '<line x1="540" y1="1220" x2="540" y2="1000" stroke="#2a1c14" stroke-width="16" stroke-linecap="round"/>'
    b += '<line x1="540" y1="1220" x2="700" y2="1300" stroke="#2a1c14" stroke-width="12" stroke-linecap="round"/><circle cx="540" cy="1220" r="20" fill="#9a6a08"/>'
    return S(b)


def m_sunrise():
    b = f'<rect width="{W}" height="{H}" fill="url(#dusk)"/>' + stars(40, 14, 500)
    b += '<circle cx="540" cy="1240" r="560" fill="url(#sun)" opacity=".9"/><circle cx="540" cy="1240" r="170" fill="#ffe9a0"/>'
    for a in range(-80, 81, 16):
        r = math.radians(a - 90)
        b += f'<line x1="{540 + math.cos(r)*230:.0f}" y1="{1240 + math.sin(r)*230:.0f}" x2="{540 + math.cos(r)*520:.0f}" y2="{1240 + math.sin(r)*520:.0f}" stroke="#ffe9a0" stroke-width="6" opacity=".35"/>'
    b += hills(1260, "#4a2a1a", 40, 5) + hills(1420, "#2b170c", 60, 6) + hills(1620, "#140a05", 50, 7)
    return S(b)


def m_map():
    b = f'<rect width="{W}" height="{H}" fill="url(#room)"/>'
    b += '<path d="M110,820 L970,800 L990,1760 L90,1780Z" fill="#e9d8b0"/><path d="M110,820 L970,800 L990,1760 L90,1780Z" fill="none" stroke="#8a6a3a" stroke-width="6"/>'
    b += '<path d="M220,1000 C300,950 380,1050 460,980 C520,940 560,1010 520,1060 C470,1110 380,1090 300,1130 C240,1160 200,1080 220,1000Z" fill="#c9b07a"/>'
    b += '<path d="M640,1300 C720,1240 860,1300 870,1400 C880,1500 760,1540 680,1500 C600,1460 580,1350 640,1300Z" fill="#c9b07a"/>'
    b += ('<path d="M200,1650 C320,1600 260,1480 400,1440 C540,1400 480,1260 620,1220 C760,1180 700,1020 860,960" '
          'stroke="#8a2a1a" stroke-width="10" fill="none" stroke-dasharray="26 18" stroke-linecap="round"/>')
    b += '<path d="M840,920 l30,30 M870,920 l-30,30" stroke="#8a2a1a" stroke-width="12" stroke-linecap="round"/>'
    b += ('<g transform="translate(270 1500)"><circle r="110" fill="#f3e6c8" stroke="#8a6a3a" stroke-width="6"/>'
          '<path d="M0,-95 L22,0 L0,95 L-22,0Z" fill="#8a2a1a"/><path d="M-95,0 L0,-22 L95,0 L0,22Z" fill="#5a4a3a"/>'
          '<circle r="10" fill="#F6C945"/></g>')
    return S(b)


def m_lantern():
    b = sky("night", 90, 15, 1000) + hills(1350, "#0e0c16", 40, 8)
    b += '<path d="M500,1350 C470,1500 600,1600 520,1920 L760,1920 C720,1650 560,1500 560,1350Z" fill="#2a2436"/>'
    b += '<circle cx="560" cy="1220" r="340" fill="url(#glow)" opacity=".7"/>'
    b += figure(470, 1500, 1.6, "#0b0806", staff=True)
    b += ('<g transform="translate(600 1210)"><line x1="0" y1="-120" x2="0" y2="-60" stroke="#2a1c14" stroke-width="6"/>'
          '<rect x="-40" y="-60" width="80" height="110" rx="10" fill="#ffd36a" stroke="#6b4220" stroke-width="8"/>'
          '<path d="M-50,-60 L50,-60 L30,-90 L-30,-90Z" fill="#6b4220"/><rect x="-50" y="50" width="100" height="16" fill="#6b4220"/></g>')
    return S(b)


def m_tent_stars():
    b = sky("night", 260, 16, 1300) + spark(760, 820, 46, "#fff2b8") + '<circle cx="760" cy="820" r="140" fill="url(#glow)" opacity=".5"/>'
    b += hills(1430, "#1a1426", 30, 9)
    b += '<path d="M260,1560 L470,1250 L680,1560Z" fill="#6b4a2a"/><path d="M470,1250 L680,1560 L560,1560Z" fill="#4a3018"/>'
    b += '<path d="M440,1560 L470,1400 L500,1560Z" fill="#ffd36a"/>'
    b += figure(780, 1560, 1.3, "#0b0806", staff=True)
    b += ground(1560, "#0c0a12")
    return S(b)


def m_ashes_flower():
    b = f'<rect width="{W}" height="{H}" fill="#0c0a0a"/>' + '<circle cx="540" cy="1150" r="420" fill="url(#glow)" opacity=".45"/>'
    b += '<path d="M120,1700 C260,1500 420,1460 540,1450 C660,1460 820,1500 960,1700Z" fill="#4a4646"/>'
    r = random.Random(17)
    for _ in range(60):
        b += f'<circle cx="{r.uniform(200, 880):.0f}" cy="{r.uniform(1480, 1690):.0f}" r="{r.uniform(3, 9):.0f}" fill="#7a7474" opacity=".8"/>'
    for _ in range(14):
        b += f'<circle cx="{r.uniform(300, 780):.0f}" cy="{r.uniform(1500, 1680):.0f}" r="{r.uniform(3, 6):.0f}" fill="#ff8a3a"/>'
    b += '<path d="M540,1460 C530,1320 560,1200 545,1080" stroke="#3f8a3a" stroke-width="12" fill="none"/>'
    b += '<path d="M545,1290 C470,1270 450,1220 470,1200 C510,1210 540,1240 545,1290Z" fill="#4fa64a"/>'
    for a in range(0, 360, 40):
        rr = math.radians(a)
        cx, cy = 545 + math.cos(rr) * 56, 1040 + math.sin(rr) * 56
        b += f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="52" ry="26" transform="rotate({a} {cx:.0f} {cy:.0f})" fill="#e8507a"/>'
    b += '<circle cx="545" cy="1040" r="34" fill="#F6C945"/>' + sparks(5, 18, 850, 1250)
    return S(b)


def m_candle():
    b = f'<rect width="{W}" height="{H}" fill="#050407"/>' + '<circle cx="540" cy="1080" r="520" fill="url(#glow)" opacity=".55"/>'
    b += '<rect x="470" y="1150" width="140" height="460" rx="16" fill="#f3e6c8"/><path d="M470,1170 C500,1200 520,1180 540,1220 C560,1180 580,1210 610,1170" fill="#ffffff" opacity=".6"/>'
    b += '<line x1="540" y1="1150" x2="540" y2="1110" stroke="#2a1c14" stroke-width="6"/>'
    b += '<path d="M540,960 C500,1040 510,1100 540,1115 C570,1100 580,1040 540,960Z" fill="#ffcf6a"/><path d="M540,1010 C525,1060 528,1095 540,1105 C552,1095 556,1060 540,1010Z" fill="#fff6d8"/>'
    b += '<ellipse cx="540" cy="1640" rx="230" ry="40" fill="#6b4220"/><rect x="310" y="1600" width="460" height="40" fill="#5a3418"/>'
    return S(b)


def m_finish_flag():
    b = sky("dusk", 70, 19, 800) + '<circle cx="740" cy="980" r="260" fill="url(#sun)" opacity=".6"/>'
    b += '<path d="M0,1920 L0,1600 C200,1500 400,1300 640,1000 C700,980 760,1000 800,1060 C900,1200 1000,1400 1080,1500 L1080,1920Z" fill="#2b170c"/>'
    b += '<path d="M250,1920 C300,1760 420,1640 480,1480 C540,1320 580,1200 650,1040" stroke="#c9a878" stroke-width="16" fill="none" stroke-dasharray="30 20" stroke-linecap="round"/>'
    b += '<line x1="650" y1="1040" x2="650" y2="820" stroke="#e8d8b0" stroke-width="10"/><path d="M655,825 L820,870 L655,930Z" fill="#F6C945"/>'
    b += figure(330, 1800, 1.2, "#0b0705", staff=True)
    return S(b)


def m_tangle():
    b = f'<rect width="{W}" height="{H}" fill="#0b0a12"/>'
    r = random.Random(23)
    d = "M100,1700"
    for _ in range(16):
        x, y = r.uniform(180, 900), r.uniform(1150, 1650)
        d += f" C{r.uniform(100, 980):.0f},{r.uniform(1100, 1700):.0f} {r.uniform(100, 980):.0f},{r.uniform(1100, 1700):.0f} {x:.0f},{y:.0f}"
    d += " C800,1000 900,900 980,780"
    b += f'<path d="{d}" stroke="#F6C945" stroke-width="10" fill="none" stroke-linecap="round" opacity=".9"/>'
    b += '<circle cx="100" cy="1700" r="20" fill="#F6C945"/><circle cx="980" cy="780" r="26" fill="#fff2b8"/><circle cx="980" cy="780" r="140" fill="url(#glow)"/>'
    return S(b)


def m_eden_tree():
    b = f'<rect width="{W}" height="{H}" fill="url(#dusk)"/>' + stars(40, 24, 500) + hills(1500, "#1f3a1c", 30, 10)
    b += '<path d="M500,1660 C510,1450 470,1300 520,1180 L560,1180 C610,1300 570,1450 580,1660Z" fill="#3a2414"/>'
    for cx, cy, rr in [(540, 1000, 260), (360, 1080, 170), (720, 1080, 170), (440, 900, 160), (650, 900, 160)]:
        b += f'<circle cx="{cx}" cy="{cy}" r="{rr}" fill="#2f5a2a"/>'
    for cx, cy, rr in [(540, 960, 200), (400, 1040, 120), (690, 1040, 120)]:
        b += f'<circle cx="{cx}" cy="{cy}" r="{rr}" fill="#3f7a36" opacity=".8"/>'
    r = random.Random(25)
    for _ in range(14):
        b += f'<circle cx="{r.uniform(300, 780):.0f}" cy="{r.uniform(860, 1180):.0f}" r="14" fill="#d9442e"/>'
    b += '<path d="M520,1560 C460,1520 600,1480 540,1430 C480,1380 620,1340 560,1290 C540,1272 520,1276 512,1262" stroke="#1a1a12" stroke-width="22" fill="none" stroke-linecap="round"/>'
    b += '<circle cx="508" cy="1258" r="16" fill="#1a1a12"/>' + ground(1640, "#12200f")
    return S(b)


def m_bridge_fire():
    b = sky("dusk", 50, 26, 600)
    b += '<path d="M0,1250 L320,1250 L320,1920 L0,1920Z" fill="#1c0f08"/><path d="M760,1250 L1080,1250 L1080,1920 L760,1920Z" fill="#1c0f08"/>'
    b += '<path d="M320,1290 Q540,1360 760,1290" stroke="#6b4220" stroke-width="14" fill="none"/>'
    for i in range(9):
        x = 340 + i * 48
        y = 1296 + 60 * math.sin(math.pi * (i + .5) / 9)
        b += f'<rect x="{x}" y="{y:.0f}" width="38" height="18" fill="#6b4220" transform="rotate({(i-4)*3} {x} {y:.0f})"/>'
    for c, s in [("#c0392b", 1.0), ("#e67e22", .75), ("#F6C945", .5)]:
        b += (f'<path d="M{540-190*s},1330 C{540-200*s},{1180-60*s} {540-60*s},{1110-90*s} {540},{980+(1-s)*200} '
              f'C{540+60*s},{1110-90*s} {540+200*s},{1180-60*s} {540+190*s},1330Z" fill="{c}"/>')
    b += '<circle cx="540" cy="1240" r="330" fill="url(#glow)" opacity=".55"/>'
    b += figure(200, 1250, 1.2, "#0b0705", staff=True)
    return S(b)


def m_butterfly():
    b = f'<rect width="{W}" height="{H}" fill="#0b0d10"/>' + '<circle cx="600" cy="1100" r="440" fill="url(#glow)" opacity=".4"/>'
    b += '<path d="M180,860 C320,900 360,980 330,1040" stroke="#5a3a22" stroke-width="14" fill="none"/>'
    b += '<path d="M330,1040 C290,1080 290,1240 330,1300 C370,1240 370,1080 330,1040Z" fill="#8a6a4a"/>'
    b += '<path d="M330,1100 C312,1130 312,1200 330,1230" stroke="#5a3a22" stroke-width="4" fill="none" opacity=".7"/>'
    b += ('<g transform="translate(680 1180) rotate(-12)">'
          '<path d="M0,0 C-40,-220 -300,-260 -280,-80 C-270,0 -120,40 0,0Z" fill="#F6C945"/>'
          '<path d="M0,0 C40,-220 300,-260 280,-80 C270,0 120,40 0,0Z" fill="#F6C945"/>'
          '<path d="M0,10 C-30,140 -220,200 -220,100 C-220,40 -100,20 0,10Z" fill="#e67e22"/>'
          '<path d="M0,10 C30,140 220,200 220,100 C220,40 100,20 0,10Z" fill="#e67e22"/>'
          '<circle cx="-170" cy="-110" r="34" fill="#2a1c14"/><circle cx="170" cy="-110" r="34" fill="#2a1c14"/>'
          '<rect x="-10" y="-90" width="20" height="200" rx="10" fill="#2a1c14"/>'
          '<path d="M-4,-90 C-30,-150 -60,-170 -80,-170 M4,-90 C30,-150 60,-170 80,-170" stroke="#2a1c14" stroke-width="5" fill="none"/></g>')
    b += sparks(6, 27, 800, 1500)
    return S(b)


def m_ladder():
    b = sky("night", 120, 28, 1200) + '<circle cx="540" cy="700" r="380" fill="url(#glow)" opacity=".8"/>'
    b += '<path d="M400,1920 L500,720 M680,1920 L580,720" stroke="#c9a878" stroke-width="16"/>'
    for i in range(14):
        t = i / 13
        y = 1880 - t * 1140
        b += f'<line x1="{400 + 100*t:.0f}" y1="{y:.0f}" x2="{680 - 100*t:.0f}" y2="{y:.0f}" stroke="#c9a878" stroke-width="12"/>'
    b += ground(1800, "#0a0a12")
    return S(b)


def m_eagle():
    b = sky("dusk", 40, 29, 600) + '<circle cx="540" cy="1250" r="300" fill="url(#sun)" opacity=".7"/>'
    b += '<path d="M0,1500 L200,1250 L330,1380 L520,1120 L700,1360 L860,1200 L1080,1480 L1080,1920 L0,1920Z" fill="#2b170c"/>'
    b += '<path d="M0,1650 L260,1450 L480,1620 L720,1430 L1080,1680 L1080,1920 L0,1920Z" fill="#140a05"/>'
    b += ('<g transform="translate(540 960)"><path d="M0,0 C-120,-80 -300,-90 -420,-30 C-300,-40 -200,0 -150,40 C-100,30 -40,20 0,30Z" fill="#0b0705"/>'
          '<path d="M0,0 C120,-80 300,-90 420,-30 C300,-40 200,0 150,40 C100,30 40,20 0,30Z" fill="#0b0705"/>'
          '<ellipse cx="0" cy="30" rx="40" ry="70" fill="#0b0705"/><circle cx="0" cy="-30" r="26" fill="#0b0705"/>'
          '<path d="M-30,100 L0,150 L30,100Z" fill="#0b0705"/></g>')
    return S(b)


def m_prison():
    b = f'<rect width="{W}" height="{H}" fill="#0e0d10"/>'
    for y in range(700, 1920, 110):
        off = 0 if (y // 110) % 2 else 90
        for x in range(-off, W, 180):
            b += f'<rect x="{x+4}" y="{y+4}" width="172" height="102" fill="#1c1a20"/>'
    b += '<rect x="300" y="900" width="480" height="560" fill="#ffe9a0"/><rect x="300" y="900" width="480" height="560" fill="url(#glow)"/>'
    b += '<path d="M300,1460 L780,1460 L980,1920 L100,1920Z" fill="#ffe9a0" opacity=".18"/>'
    for x in range(330, 780, 70):
        b += f'<rect x="{x}" y="890" width="22" height="580" fill="#2a2630"/>'
    b += '<rect x="290" y="890" width="500" height="26" fill="#2a2630"/><rect x="290" y="1450" width="500" height="26" fill="#2a2630"/>'
    return S(b)


def m_chains_broken():
    b = f'<rect width="{W}" height="{H}" fill="#0b0a0e"/>' + '<circle cx="540" cy="1250" r="430" fill="url(#glow)" opacity=".5"/>'
    for x, y, a in [(240, 1000, 30), (330, 1090, -30), (420, 1180, 30), (700, 1340, 30), (790, 1430, -30), (880, 1520, 30)]:
        b += f'<rect x="{x-60}" y="{y-34}" width="120" height="68" rx="34" fill="none" stroke="#b8b0a0" stroke-width="24" transform="rotate({a} {x} {y})"/>'
    b += ('<path d="M500,1210 C520,1230 530,1250 520,1270" stroke="#b8b0a0" stroke-width="24" fill="none" stroke-linecap="round"/>'
          '<path d="M620,1310 C600,1290 590,1270 600,1250" stroke="#b8b0a0" stroke-width="24" fill="none" stroke-linecap="round"/>')
    b += spark(560, 1260, 60, "#fff2b8") + sparks(7, 30, 1100, 1450)
    return S(b)


def m_grain():
    b = sky("dusk", 30, 31, 500) + '<circle cx="540" cy="1150" r="300" fill="url(#sun)" opacity=".75"/>'
    b += '<rect x="0" y="1250" width="1080" height="670" fill="#5a3a16"/>'
    r = random.Random(32)
    for _ in range(46):
        x = r.uniform(20, 1060)
        y = r.uniform(1300, 1880)
        s = .5 + (y - 1300) / 600
        b += f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x + r.uniform(-10, 10):.0f}" y2="{y - 140*s:.0f}" stroke="#c9a040" stroke-width="{4*s:.1f}"/>'
        b += f'<ellipse cx="{x:.0f}" cy="{y - 150*s:.0f}" rx="{10*s:.1f}" ry="{34*s:.1f}" fill="#e8c060"/>'
    return S(b)


def m_puzzle():
    b = f'<rect width="{W}" height="{H}" fill="#0c0b10"/>' + '<circle cx="540" cy="1250" r="460" fill="url(#glow)" opacity=".4"/>'

    def piece(x, y, c, rot=0):
        return (f'<g transform="translate({x} {y}) rotate({rot})"><path d="M-110,-110 L-30,-110 C-30,-160 30,-160 30,-110 L110,-110 L110,-30 '
                f'C160,-30 160,30 110,30 L110,110 L30,110 C30,60 -30,60 -30,110 L-110,110 L-110,30 C-60,30 -60,-30 -110,-30Z" fill="{c}" stroke="#0c0b10" stroke-width="6"/></g>')
    b += piece(430, 1140, "#F6C945") + piece(650, 1140, "#E0A800") + piece(430, 1360, "#c98a20") + piece(720, 1430, "#f3e6c8", 18)
    return S(b)


def m_runner_weight():
    b = sky("dusk", 40, 33, 600) + ground(1560, "#24150b")
    b += '<line x1="0" y1="1560" x2="1080" y2="1560" stroke="#c9a878" stroke-width="6"/>'
    b += ('<g transform="translate(560 1560)"><circle cx="20" cy="-330" r="34" fill="#0b0705"/>'
          '<path d="M0,-290 L60,-290 L50,-140 L10,-140Z" fill="#0b0705"/>'
          '<path d="M10,-150 L-60,-40 L-40,0 M50,-150 L90,-60 L140,-20" stroke="#0b0705" stroke-width="26" fill="none" stroke-linecap="round"/>'
          '<path d="M10,-270 L-40,-200 M50,-270 L100,-200" stroke="#0b0705" stroke-width="20" stroke-linecap="round"/>'
          '<rect x="-80" y="-330" width="90" height="150" rx="20" fill="#5a4030" transform="rotate(-8)"/></g>')
    b += '<path d="M500,1540 C400,1560 300,1580 220,1560" stroke="#7a7068" stroke-width="10" fill="none"/>'
    b += '<circle cx="190" cy="1500" r="70" fill="#2a2630"/><circle cx="170" cy="1480" r="16" fill="#4a4650"/>'
    return S(b)


def m_runner_free():
    b = sky("dusk", 40, 34, 600) + '<circle cx="540" cy="1220" r="380" fill="url(#sun)" opacity=".7"/>' + ground(1560, "#24150b")
    b += '<line x1="0" y1="1560" x2="1080" y2="1560" stroke="#c9a878" stroke-width="6"/>'
    b += '<line x1="120" y1="1340" x2="960" y2="1340" stroke="#f3e6c8" stroke-width="8"/>'
    b += ('<g transform="translate(540 1560)"><circle cx="0" cy="-360" r="34" fill="#0b0705"/>'
          '<path d="M-24,-320 L24,-320 L30,-160 L-30,-160Z" fill="#0b0705"/>'
          '<path d="M-20,-300 L-120,-400 M20,-300 L120,-400" stroke="#0b0705" stroke-width="22" stroke-linecap="round"/>'
          '<path d="M-20,-170 L-90,-60 L-60,0 M20,-170 L60,-70 L120,-40" stroke="#0b0705" stroke-width="26" fill="none" stroke-linecap="round"/></g>')
    return S(b)


def m_anchor():
    b = sky("night", 100, 35, 900) + '<circle cx="540" cy="1150" r="420" fill="url(#glow)" opacity=".35"/>'
    b += waves(1380, "#0e1830", 20, 8) + waves(1500, "#0a1226", 22, 6, 1)
    b += ('<g transform="translate(540 1200)"><circle cx="0" cy="-230" r="46" fill="none" stroke="url(#goldmetal)" stroke-width="22"/>'
          '<rect x="-14" y="-190" width="28" height="380" fill="url(#goldmetal)"/><rect x="-110" y="-120" width="220" height="24" rx="12" fill="url(#goldmetal)"/>'
          '<path d="M-180,80 C-150,200 -60,220 0,220 C60,220 150,200 180,80 L210,120 L190,30 L110,60 L150,80 C120,170 60,190 0,190 C-60,190 -120,170 -150,80 L-110,60 L-190,30 L-210,120Z" fill="url(#goldmetal)"/></g>')
    return S(b)


def m_calm_boat():
    b = sky("night", 140, 36, 1100) + '<circle cx="760" cy="780" r="70" fill="#f8ebd0"/><circle cx="760" cy="780" r="200" fill="url(#glow)" opacity=".4"/>'
    b += f'<rect x="0" y="1360" width="{W}" height="{H-1360}" fill="url(#sea)"/>'
    for i in range(8):
        b += f'<rect x="{700 - i*10}" y="{1400 + i*40}" width="{120 + i*20}" height="6" fill="#f8ebd0" opacity="{.5 - i*.05:.2f}"/>'
    b += boat(420, 1400, 1.0)
    return S(b, SEA)


def m_cross_hill():
    b = f'<rect width="{W}" height="{H}" fill="url(#dusk)"/>' + stars(40, 37, 500)
    b += '<circle cx="540" cy="1000" r="460" fill="url(#sun)" opacity=".7"/>'
    b += '<path d="M0,1920 L0,1500 C300,1300 420,1240 540,1240 C660,1240 780,1300 1080,1500 L1080,1920Z" fill="#1c0f08"/>'
    b += '<rect x="520" y="820" width="40" height="440" fill="#0b0705"/><rect x="430" y="920" width="220" height="36" fill="#0b0705"/>'
    return S(b)


def m_heart():
    b = f'<rect width="{W}" height="{H}" fill="#0c0708"/>' + '<circle cx="540" cy="1200" r="460" fill="url(#glow)" opacity=".55"/>'
    b += '<path d="M540,1480 C300,1320 260,1150 330,1060 C400,970 510,1000 540,1080 C570,1000 680,970 750,1060 C820,1150 780,1320 540,1480Z" fill="#c0392b"/>'
    b += '<path d="M400,1080 C430,1040 470,1040 490,1070" stroke="#ff8a7a" stroke-width="14" fill="none" stroke-linecap="round"/>'
    b += sparks(6, 38, 900, 1500)
    return S(b)


def m_mountain():
    b = sky("dusk", 60, 39, 700)
    b += '<path d="M0,1700 L380,900 L520,1080 L640,860 L1080,1700 L1080,1920 L0,1920Z" fill="#2b2030"/>'
    b += '<path d="M380,900 L440,1020 L400,1000 L360,1040Z M640,860 L710,980 L660,960 L610,1000Z" fill="#f3e6c8"/>'
    b += '<line x1="640" y1="860" x2="640" y2="720" stroke="#e8d8b0" stroke-width="8"/><path d="M644,724 L760,760 L644,800Z" fill="#F6C945"/>'
    b += hills(1720, "#140a05", 40, 11)
    return S(b)


def m_seed():
    b = f'<rect width="{W}" height="{H}" fill="#0b0908"/>' + '<circle cx="540" cy="1250" r="420" fill="url(#glow)" opacity=".45"/>'
    b += '<rect x="0" y="1450" width="1080" height="470" fill="#3a2414"/>'
    b += '<ellipse cx="540" cy="1520" rx="40" ry="26" fill="#8a6a3a"/>'
    b += '<path d="M540,1500 C540,1400 545,1300 540,1200" stroke="#4fa64a" stroke-width="12" fill="none"/>'
    b += '<path d="M540,1260 C460,1220 430,1150 460,1130 C510,1150 540,1200 540,1260Z" fill="#5ab854"/>'
    b += '<path d="M542,1210 C620,1170 660,1100 630,1080 C580,1100 545,1150 542,1210Z" fill="#5ab854"/>'
    return S(b)


def m_crown():
    b = f'<rect width="{W}" height="{H}" fill="url(#room)"/>' + '<circle cx="540" cy="1220" r="460" fill="url(#glow)" opacity=".6"/>'
    b += ('<g transform="translate(540 1240) scale(2.6)"><path d="M-90,40 L-90,-20 L-45,15 L0,-45 L45,15 L90,-20 L90,40Z" fill="url(#goldmetal)"/>'
          '<rect x="-90" y="36" width="180" height="22" rx="6" fill="#b07d10"/><circle cx="0" cy="-48" r="10" fill="#fff0b0"/>'
          '<circle cx="-90" cy="-24" r="8" fill="#fff0b0"/><circle cx="90" cy="-24" r="8" fill="#fff0b0"/>'
          '<circle cx="-40" cy="44" r="7" fill="#c0392b"/><circle cx="0" cy="44" r="7" fill="#2980b9"/><circle cx="40" cy="44" r="7" fill="#27ae60"/></g>')
    b += '<rect x="250" y="1460" width="580" height="60" rx="20" fill="#7a1f2a"/>' + sparks(7, 40, 850, 1450)
    return S(b)


def m_open_bible():
    b = f'<rect width="{W}" height="{H}" fill="#0a0708"/>' + '<circle cx="540" cy="1200" r="480" fill="url(#glow)" opacity=".7"/>'
    b += '<path d="M120,1560 L540,1500 L960,1560 L960,1620 L540,1560 L120,1620Z" fill="#4a1a12"/>'
    b += '<path d="M140,1540 Q340,1440 540,1500 L540,1120 Q340,1060 140,1150Z" fill="#f3e6c8"/>'
    b += '<path d="M940,1540 Q740,1440 540,1500 L540,1120 Q740,1060 940,1150Z" fill="#ead9b4"/>'
    for i in range(8):
        y = 1180 + i * 36
        b += f'<path d="M190,{y + 6} Q340,{y - 36} 500,{y}" stroke="#8a6a3a" stroke-width="4" fill="none" opacity=".6"/>'
        b += f'<path d="M580,{y} Q740,{y - 36} 890,{y + 6}" stroke="#8a6a3a" stroke-width="4" fill="none" opacity=".6"/>'
    for a in range(-70, 71, 14):
        r = math.radians(a - 90)
        b += f'<line x1="540" y1="1120" x2="{540 + math.cos(r)*520:.0f}" y2="{1120 + math.sin(r)*520:.0f}" stroke="#ffe9a0" stroke-width="5" opacity=".3"/>'
    return S(b)


def m_mockers():
    b = sky("dusk", 30, 41, 500) + hills(1500, "#2b170c", 30, 12)
    for x in (180, 300, 780, 900):
        b += figure(x, 1640, 1.3, "#0b0705")
        b += f'<path d="M{x-10},1440 l-40,-60 M{x+10},1440 l40,-60" stroke="#0b0705" stroke-width="12" stroke-linecap="round"/>'
    b += '<circle cx="540" cy="1380" r="220" fill="url(#glow)" opacity=".6"/>'
    b += figure(540, 1660, 1.7, "#1a0f08", staff=True) + ground(1660, "#100805")
    return S(b)


def m_double():
    b = f'<rect width="{W}" height="{H}" fill="url(#room)"/>' + '<circle cx="540" cy="1300" r="460" fill="url(#glow)" opacity=".5"/>'
    for k, cx in enumerate((340, 740)):
        for i in range(5 if k == 0 else 10):
            b += f'<ellipse cx="{cx}" cy="{1640 - i*44}" rx="130" ry="34" fill="url(#goldmetal)" stroke="#9a6a08" stroke-width="4"/>'
    b += '<path d="M470,1180 L590,1180 M560,1150 L600,1180 L560,1210" stroke="#F6C945" stroke-width="12" fill="none" stroke-linecap="round"/>'
    return S(b)


MOTIFS = {k[2:]: v for k, v in dict(globals()).items() if k.startswith("m_")}
# Short 10 scenes, re-exported for reuse
MOTIFS.update({"caravan": B.s_caravan, "house": B.s_house, "keys_bg": B.s_keys_bg, "store": B.s_store, "road_house": B.s_road,
               "coat": B.s_coat, "wall": B.s_wall})

if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    names = sys.argv[2:] or list(MOTIFS)
    for n in names:
        open(os.path.join(out, n + ".svg"), "w", encoding="utf-8").write(MOTIFS[n]())
    print(len(names), "svgs:", " ".join(names))
