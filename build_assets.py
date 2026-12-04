"""Regenerates assets/*.svg (pixel-art README). Run: python3 -I build_assets.py
scores.svg reads public GitHub data and falls back to fixed numbers when offline."""
import json, math, os, urllib.request
from collections import Counter
from xml.sax.saxutils import escape as esc

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
os.makedirs(OUT, exist_ok=True)

# shades of blue, darkest to lightest
N0, N1, N2, N3, N4, N5, N6, N7 = "#040a1c", "#071230", "#0b1d4d", "#123a8c", "#1e6bff", "#4da3ff", "#9fd0ff", "#e6f2ff"
MONO = "ui-monospace,'SF Mono',SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"

FONT = {
"A":"01110 10001 10001 11111 10001 10001 10001","B":"11110 10001 10001 11110 10001 10001 11110","C":"01110 10001 10000 10000 10000 10001 01110",
"D":"11110 10001 10001 10001 10001 10001 11110","E":"11111 10000 10000 11110 10000 10000 11111","F":"11111 10000 10000 11110 10000 10000 10000",
"G":"01110 10001 10000 10111 10001 10001 01111","H":"10001 10001 10001 11111 10001 10001 10001","I":"01110 00100 00100 00100 00100 00100 01110",
"J":"00111 00010 00010 00010 00010 10010 01100","K":"10001 10010 10100 11000 10100 10010 10001","L":"10000 10000 10000 10000 10000 10000 11111",
"M":"10001 11011 10101 10101 10001 10001 10001","N":"10001 11001 10101 10011 10001 10001 10001","O":"01110 10001 10001 10001 10001 10001 01110",
"P":"11110 10001 10001 11110 10000 10000 10000","Q":"01110 10001 10001 10001 10101 10010 01101","R":"11110 10001 10001 11110 10100 10010 10001",
"S":"01111 10000 10000 01110 00001 00001 11110","T":"11111 00100 00100 00100 00100 00100 00100","U":"10001 10001 10001 10001 10001 10001 01110",
"V":"10001 10001 10001 10001 10001 01010 00100","W":"10001 10001 10001 10101 10101 10101 01010","X":"10001 10001 01010 00100 01010 10001 10001",
"Y":"10001 10001 01010 00100 00100 00100 00100","Z":"11111 00001 00010 00100 01000 10000 11111",
"0":"01110 10001 10011 10101 11001 10001 01110","1":"00100 01100 00100 00100 00100 00100 01110","2":"01110 10001 00001 00010 00100 01000 11111",
"3":"11110 00001 00001 01110 00001 00001 11110","4":"00010 00110 01010 10010 11111 00010 00010","5":"11111 10000 11110 00001 00001 10001 01110",
"6":"00110 01000 10000 11110 10001 10001 01110","7":"11111 00001 00010 00100 01000 01000 01000","8":"01110 10001 10001 01110 10001 10001 01110",
"9":"01110 10001 10001 01111 00001 00010 01100",
".":"00000 00000 00000 00000 00000 00000 00100",",":"00000 00000 00000 00000 00100 00100 01000","-":"00000 00000 00000 11111 00000 00000 00000",
":":"00000 00100 00000 00000 00100 00000 00000","/":"00001 00010 00010 00100 01000 01000 10000","!":"00100 00100 00100 00100 00100 00000 00100",
"?":"01110 10001 00001 00010 00100 00000 00100",">":"10000 01000 00100 00010 00100 01000 10000","#":"01010 01010 11111 01010 11111 01010 01010",
"+":"00000 00100 00100 11111 00100 00100 00000","%":"11001 11010 00010 00100 01000 01011 10011","'":"00100 00100 00000 00000 00000 00000 00000",
" ":"00000 00000 00000 00000 00000 00000 00000","x":"00000 00000 10001 01010 00100 01010 10001","_":"00000 00000 00000 00000 00000 00000 11111",
}


def ptext(s, x, y, sc, fill, extra=""):
    """pixel text; returns a single <path>"""
    d = []
    cx = x
    for ch in s.upper():
        g = FONT.get(ch, FONT["?"]).split()
        for r, row in enumerate(g):
            c = 0
            while c < 5:
                if row[c] == "1":
                    e = c
                    while e < 5 and row[e] == "1": e += 1
                    d.append(f"M{cx+c*sc},{y+r*sc}h{(e-c)*sc}v{sc}h{-(e-c)*sc}z")
                    c = e
                else:
                    c += 1
        cx += 6 * sc
    return f'<path d="{"".join(d)}" fill="{fill}" {extra}/>'


def pwidth(s, sc): return len(s) * 6 * sc - sc


def sprite(grid, pal, x, y, sc, extra=""):
    rows = grid.split()
    d = {}
    for r, row in enumerate(rows):
        c = 0
        while c < len(row):
            ch = row[c]
            if ch != "." and ch in pal:
                e = c
                while e < len(row) and row[e] == ch: e += 1
                d.setdefault(ch, []).append(f"M{x+c*sc},{y+r*sc}h{(e-c)*sc}v{sc}h{-(e-c)*sc}z")
                c = e
            else:
                c += 1
    return f'<g shape-rendering="crispEdges" {extra}>' + "".join(f'<path d="{"".join(v)}" fill="{pal[k]}"/>' for k, v in d.items()) + "</g>"


def mono(x, y, s, size=13, fill=N6, weight=400, anchor="start", extra=""):
    return f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'


def svg(name, w, h, body, defs=""):
    open(f"{OUT}/{name}.svg", "w", encoding="utf-8").write(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(name)}"><defs>{defs}</defs>{body}</svg>')


def frame(w, h, rx=0, fill=N1, stroke=N3, sw=3):
    return f'<rect x="{sw/2}" y="{sw/2}" width="{w-sw}" height="{h-sw}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def corners(w, h, col=N5, s=6):
    out = ""
    for (x, y) in [(10, 10), (w - 10 - s * 3, 10), (10, h - 10 - s), (w - 10 - s * 3, h - 10 - s)]:
        out += f'<rect x="{x}" y="{y}" width="{s*3}" height="{s}" fill="{col}"/>'
    return out


# ------------------------------------------------------------------ sprites
HERO_PAL = {"k": N0, "h": N4, "H": N3, "s": N6, "w": N7}
HERO_TOP = """..kkkkkk..
.kHhhhhHk.
kHhhhhhhHk
kHhssssHhk
kwhswswhwk
kwhssssHwk
.khssssHk.
.kHhhhhHk.
kshhhhhhsk
.kHhhhhHk.
.kkHhhHkk."""
HERO_A = HERO_TOP + """
.kHk..kHk.
.kHk..kHk.
kkkk..kkkk"""
HERO_B = HERO_TOP + """
..kHkkHk..
..kHkkHk..
..kkkkkk.."""
COIN = """..kkkk..
.kwNNwk.
kwNNNNwk
kNNwwNNk
kNNwwNNk
kwNNNNwk
.kwNNwk.
..kkkk.."""
COIN_PAL = {"k": N3, "w": N7, "N": N5}
HEART = """.kk.kk.
kwwkNNk
kwNNNNk
kNNNNNk
.kNNNk.
..kNk..
...k..."""
HEART_PAL = {"k": N0, "w": N7, "N": N5}

ICONS = {
"zombie": ("""..kkkkkkkk..
.kssssssssk.
kssssssssssk
ksskssssksSk
kssksssskssk
ksssssssssSk
kssskkkkksSk
ksskwkwkwkSk
.kssssssssk.
..kSkkkkSk..
..kSk..kSk..
..kkk..kkk..""", {"k": N0, "s": N5, "S": N3, "w": N7}),
"fruit": ("""....kkkk....
..kkNNNNkk..
.kNNNwNNNNk.
kNNNwNNNNNNk
kNNwNNNNNNNk
kNNNNNNNNNNk
kNNNNNNNNNNk
kNNNNNNNNSSk
.kNNNNNNSSk.
..kkNNNSSk..
....kkkkk...
............""", {"k": N0, "N": N5, "w": N7, "S": N3}),
"tank": ("""............
......kkkk..
.....kNNNNkk
.....kNNNNNN
..kkkkNNNNkk
.kNNNNNNNNk.
kNNNNNNNNNNk
kSkSkSkSkSSk
kSSSSSSSSSSk
.kkkkkkkkkk.
............
............""", {"k": N0, "N": N5, "S": N3}),
"aim": ("""....kkkk....
....kwwk....
....kwwk....
.kk..ww..kk.
kwww.ww.wwwk
kwwwwNNwwwwk
kwwwwNNwwwwk
kwww.ww.wwwk
.kk..ww..kk.
....kwwk....
....kwwk....
....kkkk....""", {"k": N0, "w": N6, "N": N7}),
"term": ("""kkkkkkkkkkkk
kNNNNNNNNNNk
kNwNNNNNNNNk
kNNwNNNNNNNk
kNwNNNNNNNNk
kNNNNNNNNNNk
kNNNNwwwNNNk
kNNNNNNNNNNk
kNNNNNNNNNNk
kkkkkkkkkkkk
...kkkkkk...
..kkkkkkkk..""", {"k": N0, "N": N3, "w": N6}),
"ball": ("""....kkkk....
..kkNNNNkk..
.kNNNNNNNNk.
.kNNNNNNNNk.
kNNNNNNNNNNk
kkkkkwwkkkkk
kwwwwwkkwwwk
kwwwwwwwwwwk
.kwwwwwwwwk.
.kwwwwwwwwk.
..kkwwwwkk..
....kkkk....""", {"k": N0, "N": N5, "w": N7}),
"lock": ("""....kkkk....
...kwwwwk...
..kw....wk..
..kw....wk..
.kkkkkkkkkk.
kNNNNNNNNNNk
kNNNNkkNNNNk
kNNNNkkNNNNk
kNNNNNkNNNNk
kNNNNNNNNNNk
.kkkkkkkkkk.
............""", {"k": N0, "N": N3, "w": N5}),
}


# ------------------------------------------------------------------ colours + characters
MINT, PINK, AMBER, VIOLET, CORAL, CYAN = "#3df5b0", "#ff5fa2", "#ffc93c", "#9b7bff", "#ff7a59", "#38e1ff"
ACC = [MINT, CYAN, VIOLET, PINK, AMBER, CORAL]
RB = f'<linearGradient id="rb" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="760" y2="0"><stop offset="0" stop-color="{MINT}"/><stop offset=".3" stop-color="{CYAN}"/><stop offset=".55" stop-color="{VIOLET}"/><stop offset=".8" stop-color="{PINK}"/><stop offset="1" stop-color="{AMBER}"/></linearGradient>'
GRAD_T = "url(#rb)"
HEART_P = {"k": N0, "w": "#ffd0e4", "N": PINK}
COIN_P = {"k": "#8a5a00", "w": "#fff4d6", "N": AMBER}

# ---- standing avatar (black tee, blue jeans, messy swept-back black hair)
AV_PAL = {"K": "#14121c", "L": "#2d2a3a", "s": "#e2ab84", "S": "#c68e66", "B": "#1b130f", "E": "#0a0a10", "w": "#f0e6dc", "m": "#b9655a", "n": "#cf9a74",
          "W": "#1b1d28", "x": "#2f3446", "J": "#2d62d1", "j": "#1f4aa6", "h": "#e6e6ef", "H": "#9aa7c2"}
_AV_ROWS = [
    "KKKKKK",
    "KKKKKKKKKK",
    "KKKKKLKKKKKKK",
    "KKKKKKKLKKKKKKK",
    "KKKKKKKKKKKKKKK",
    "KKKKsssssKKKKK",
    "KKsssssssssKKK",
    "KKssssssssssKK",
    "KsBBBssBBBsK",
    "KsEEEssEEEsK",
    "KsEwEssEwEsK",
    "KssssssssssK",
    "ssssnnssss",
    "sssnnnnsss",
    "ssssssssss",
    "sssmmmmsss",
    "ssssssssss",
    "ssssssss",
    "ssssss",
    "SSSSSS",
    "WWWWsssssWWWW",
    "WWWWWWsssWWWWWW",
    "WWWWWWWWWWWWWWWW",
    "WWWWWxWWWWxWWWWW",
    "WWWWWWWWWWWWWWWW",
    "ss.WWWWWWWWWW.ss",
    "ss.WWxWWWWxWW.ss",
    "ss.WWWWWWWWWW.ss",
    "ss.WWWWWWWWWW.ss",
    "ss.WWWWWWWWWW.ss",
    "jjjjjjjjjj",
    "JJJJJJJJJJ",
    "JJJJJJJJJJ",
    "JJJJJJJJJJ",
    "JJJJ..JJJJ",
    "JJJJ..JJJJ",
    "JJJJ..JJJJ",
    "JJJJ..JJJJ",
    "JJJJ..JJJJ",
    "JJjJ..JjJJ",
    "hhhhh..hhhhh",
    "HHHHH..HHHHH",
]
AV = " ".join((" " * 0 + "." * ((20 - len(r)) // 2) + r).ljust(20, ".") for r in _AV_ROWS)
assert all(len(r) <= 20 for r in _AV_ROWS)


def make_rider():
    W, H = 48, 40
    g = [["."] * W for _ in range(H)]

    def put(x, y, c):
        x, y = int(round(x)), int(round(y)) + 4
        if 0 <= x < W and 0 <= y < H: g[y][x] = c

    def rect(x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1): put(x, y, c)

    def disc(cx, cy, r, c):
        for y in range(H):
            for x in range(W):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r: put(x, y, c)

    def ring(cx, cy, r0, r1, c):
        for y in range(H):
            for x in range(W):
                d = (x - cx) ** 2 + (y - cy) ** 2
                if r0 * r0 <= d <= r1 * r1: put(x, y, c)

    def line(x0, y0, x1, y1, c, t=1):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 3) + 1
        for i in range(n + 1):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            for dx in range(t):
                for dy in range(t): put(x + dx - t // 2, y + dy - t // 2, c)

    RW, FW = (11, 27), (38, 27)
    for (cx, cy) in (RW, FW):
        ring(cx, cy, 6.0, 8.3, "k"); ring(cx, cy, 4.5, 6.0, "o"); ring(cx, cy, 2.6, 3.5, "y"); disc(cx, cy, 1.4, "k")
    # bike
    line(2, 19, 9, 18, "k", 1); rect(9, 18, 14, 20, "k"); rect(13, 20, 25, 21, "k"); rect(9, 17, 12, 17, "B")
    line(26, 21, 18, 24, "o"); line(27, 22, 31, 27, "o"); line(14, 21, 18, 26, "o")
    rect(17, 23, 27, 28, "k"); rect(20, 24, 22, 25, "y"); rect(24, 26, 26, 27, "y")
    line(15, 21, 16, 25, "x"); line(12, 27, 19, 27, "k", 2); line(25, 21, 19, 25, "o"); line(22, 22, 22, 27, "o")
    line(13, 25, 22, 28, "k", 3); line(13, 24, 21, 27, "y")
    for y, (a, b2) in {15: (27, 32), 16: (26, 33)}.items(): rect(a, y, b2, y, "B")
    rect(25, 17, 35, 19, "B"); rect(25, 20, 34, 20, "b"); rect(27, 16, 30, 16, "x"); rect(26, 18, 28, 18, "x")
    rect(24, 21, 32, 23, "x"); rect(32, 21, 36, 24, "B"); rect(33, 25, 36, 25, "b"); rect(30, 22, 31, 22, "r")
    rect(37, 15, 39, 18, "x"); put(39, 16, "r"); rect(35, 13, 37, 14, "k")
    line(36, 15, 38, 27, "g", 2); line(35, 13, 37, 12, "k"); line(37, 12, 38, 10, "k"); rect(37, 9, 38, 9, "y")
    rect(38, 18, 45, 19, "B")
    # cyber-samurai rider
    line(18, 20, 26, 22, "A", 4); line(18, 21, 25, 22, "c"); line(26, 22, 20, 28, "A", 3); rect(18, 28, 22, 29, "A"); rect(18, 30, 22, 30, "c")
    line(23, 10, 15, 13, "z", 2); line(15, 13, 11, 11, "z", 2); put(10, 10, "z")
    line(17, 19, 24, 11, "A", 4); line(18, 18, 23, 13, "c")
    line(24, 12, 29, 15, "A", 2); line(29, 15, 35, 13, "p", 2); rect(35, 12, 36, 14, "A")
    rect(21, 9, 27, 11, "p"); rect(21, 9, 27, 9, "g"); rect(22, 12, 23, 12, "p")
    disc(26, 6, 3.8, "M"); rect(21, 2, 31, 4, "A"); rect(20, 4, 23, 8, "A"); rect(19, 7, 22, 9, "p"); rect(21, 1, 31, 1, "g")
    line(26, 1, 22, -2, "g"); line(26, 1, 30, -2, "g"); put(26, 0, "c"); put(26, -1, "c")
    rect(27, 5, 30, 5, "c"); put(28, 6, "c"); rect(26, 8, 29, 8, "p")
    # kabuto wings + wider crest, layered sode, katana on the back
    rect(19, 2, 20, 5, "g"); rect(32, 2, 33, 5, "g"); line(26, 1, 20, -3, "g"); line(26, 1, 32, -3, "g")
    rect(22, 10, 26, 10, "g"); rect(22, 11, 26, 11, "p"); rect(23, 12, 25, 12, "g")
    line(29, 7, 13, 18, "k", 2); line(29, 7, 13, 18, "A", 1); put(28, 8, "g"); put(27, 8, "g"); line(30, 6, 32, 3, "p", 2); put(31, 3, "g")
    line(27, 9, 15, 17, "c")
    return "\n".join("".join(r) for r in g), (RW[0], RW[1] + 4), (FW[0], FW[1] + 4)


RIDER, RWC, FWC = make_rider()
RIDER_PAL = {"k": "#0a0f24", "A": "#14203d", "p": "#7f93b8", "g": "#e6b84a", "c": "#4de1ff", "M": "#1b2745", "z": "#5c7ca8",
             "B": "#1e6bff", "b": "#123a8c", "o": "#ff5a2a", "x": "#e6f2ff", "y": "#9aa7c2", "r": "#ff3b30", "e": "#0a0f24", "h": "#e6e6ef", "H": "#9aa7c2", "S": "#9d6b43", "s": "#e2ab84"}


def rider(x, y, sc):
    """pixel you, on the pixel BMW. wheels spin."""
    out = f'<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -{sc*.4:.1f};0 0" dur=".35s" repeatCount="indefinite"/>'
    out += sprite(RIDER, RIDER_PAL, x, y, sc)
    for (cx, cy) in (RWC, FWC):
        px, py = x + cx * sc + sc / 2, y + cy * sc + sc / 2
        sp = "".join(f'<rect x="{px-sc*.5:.1f}" y="{py-4.6*sc:.1f}" width="{sc}" height="{4.6*sc:.1f}" fill="#ff5a2a" transform="rotate({a} {px:.1f} {py:.1f})"/>' for a in (0, 72, 144, 216, 288))
        out += f'<g shape-rendering="crispEdges">{sp}<animateTransform attributeName="transform" type="rotate" from="0 {px:.1f} {py:.1f}" to="360 {px:.1f} {py:.1f}" dur=".5s" repeatCount="indefinite"/></g>'
    return out + "</g>"


def wave_path(w, cy, amp, per, ph):
    return "M" + " L".join(f"{x},{cy + amp*math.sin(x/per*2*math.pi+ph):.1f}" for x in range(0, w + 1, 20))


# ------------------------------------------------------------------ header
def city(W, gy, rnd, layers):
    """seamless skyline layers: list of (min_h, max_h, colour, windows)"""
    out = []
    for (hmin, hmax, col, win, seed) in layers:
        r = __import__("random").Random(seed)
        x, g = 0, ""
        while x < W:
            w = r.choice([36, 48, 60, 72, 84, 96])
            if W - x < 120: w = W - x
            h = r.randrange(hmin, hmax, 12)
            if r.random() < .12: h = hmax + 60  # a tall tower
            top = gy - h
            g += f'<rect x="{x}" y="{top}" width="{w}" height="{h+4}" fill="{col}"/>'
            if h > hmax:  # spire + beacon
                g += f'<rect x="{x+w//2-3}" y="{top-36}" width="6" height="36" fill="{col}"/><rect x="{x+w//2-4}" y="{top-44}" width="8" height="8" fill="{PINK}"><animate attributeName="opacity" values="1;.1;1" dur="1.6s" repeatCount="indefinite"/></rect>'
            elif r.random() < .3:
                g += f'<rect x="{x+w//2-2}" y="{top-18}" width="4" height="18" fill="{col}"/><rect x="{x+w//2-3}" y="{top-24}" width="6" height="6" fill="{CORAL}"><animate attributeName="opacity" values="1;.15;1" dur="{1.2+r.random():.1f}s" repeatCount="indefinite"/></rect>'
            if win:
                for wy in range(top + 14, gy - 10, 18):
                    for wx in range(x + 8, x + w - 10, 14):
                        if r.random() < .42:
                            c = r.choice([AMBER, AMBER, CYAN, "#fff4d6", PINK, MINT])
                            g += f'<rect x="{wx}" y="{wy}" width="6" height="8" fill="{c}" opacity=".85"/>'
                            if r.random() < .06:
                                g += f'<rect x="{wx}" y="{wy}" width="6" height="8" fill="{N0}"><animate attributeName="opacity" values="0;1;0" dur="{3+r.random()*4:.1f}s" begin="{r.random()*3:.1f}s" repeatCount="indefinite"/></rect>'
            x += w
        out.append(g)
    return out


def header():
    import random
    W, H = 1200, 440
    gy = 360
    rnd = random.Random(7)
    b = f'<rect width="{W}" height="{H}" fill="url(#sky)"/>'
    for i, (col, y0, ph) in enumerate([(MINT, 110, 0), (VIOLET, 150, 2), (PINK, 190, 4)]):
        b += f'<g opacity=".13"><path d="{wave_path(W+400, y0, 26, 500, ph)}" fill="none" stroke="{col}" stroke-width="46"><animateTransform attributeName="transform" type="translate" values="-200 0;-60 14;-200 0" dur="{14+i*3}s" repeatCount="indefinite"/></path></g>'
    for i in range(80):
        x, y = rnd.randrange(0, W, 6), rnd.randrange(0, 200, 6)
        sz = rnd.choice([3, 3, 3, 6])
        col = rnd.choice([N7, N6, N6, MINT, AMBER, PINK, CYAN])
        b += f'<rect x="{x}" y="{y}" width="{sz}" height="{sz}" fill="{col}"><animate attributeName="opacity" values="1;.15;1" dur="{1.5+rnd.random()*3:.1f}s" begin="{rnd.random()*3:.1f}s" repeatCount="indefinite"/></rect>'
    mx, my, mr = 1040, 70, 8
    moon = ""
    for yy in range(-mr, mr + 1):
        w_ = int(math.sqrt(mr * mr - yy * yy))
        moon += f'<rect x="{mx-w_*6}" y="{my+yy*6}" width="{(2*w_+1)*6}" height="6" fill="#fff4d6"/>'
    for yy, xx, ww in [(-3, 2, 3), (1, -3, 3), (4, 3, 2)]:
        moon += f'<rect x="{mx+xx*6}" y="{my+yy*6}" width="{ww*6}" height="6" fill="#ffe29a"/>'
    b += f'<g shape-rendering="crispEdges">{moon}</g>'

    def scroller(inner, dur):
        return (f'<g><animateTransform attributeName="transform" type="translate" from="0 0" to="-{W} 0" dur="{dur}s" repeatCount="indefinite"/>'
                f'<g>{inner}</g><g transform="translate({W} 0)">{inner}</g></g>')

    far, near = city(W, gy, rnd, [(130, 250, "#161c52", False, 5), (80, 190, "#0e2466", True, 9)])
    b += f'<g shape-rendering="crispEdges">{scroller(far, 60)}{scroller(near, 26)}</g>'
    # ground
    ground = f'<rect x="0" y="{gy}" width="{W}" height="{H-gy}" fill="{N2}"/><rect x="0" y="{gy}" width="{W}" height="12" fill="{MINT}"/><rect x="0" y="{gy+12}" width="{W}" height="6" fill="{CYAN}"/>'
    for x in range(0, W, 60):
        ground += f'<rect x="{x}" y="{gy+30}" width="30" height="12" fill="{N3}"/><rect x="{x+30}" y="{gy+54}" width="30" height="12" fill="#241a66"/>'
    b += f'<g shape-rendering="crispEdges">{scroller(ground, 6)}</g>'
    # collectibles that really get collected by the bike
    SPD = W / 6.0
    CX = 860
    items = [(100, 304, "c"), (190, 272, "c"), (280, 304, "c"), (380, 288, "h"), (470, 304, "c"), (560, 272, "c"), (650, 304, "c"), (740, 288, "h"), (830, 304, "c"), (940, 272, "c"), (1030, 304, "c"), (1120, 272, "c")]
    pops = ""
    col_layer = ""
    for k, (x, y, kind) in enumerate(items):
        sp = (sprite(COIN, COIN_P, 0, 0, 5) if kind == "c" else sprite(HEART, HEART_P, 0, 0, 5))
        xs = x if x > CX else x + W
        f = (xs - CX) / SPD / 6.0  # fraction of the loop when it reaches the bike
        f = min(max(f, 0.001), 0.998)
        bob = f'<animateTransform attributeName="transform" type="translate" values="0 0;0 -8;0 0" dur="1.2s" begin="{k*.13:.2f}s" repeatCount="indefinite"/>'
        col_layer += (f'<g shape-rendering="crispEdges" transform="translate({xs} {y})"><animateTransform attributeName="transform" type="translate" from="{xs} {y}" to="{xs-W} {y}" dur="6s" repeatCount="indefinite"/>'
                      f'<g>{bob}<g><animate attributeName="opacity" values="1;1;0;0" keyTimes="0;{f:.4f};{min(f+.004,.999):.4f};1" dur="6s" repeatCount="indefinite"/>{sp}</g></g></g>')
        pops += (f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{f:.4f};{min(f+.004,.99):.4f};{min(f+.05,.99):.4f};{min(f+.09,.995):.4f};1" dur="6s" repeatCount="indefinite"/>'
                 f'<animateTransform attributeName="transform" type="translate" values="0 0;0 0;0 -34;0 -34" keyTimes="0;{f:.4f};{min(f+.09,.995):.4f};1" dur="6s" repeatCount="indefinite"/>'
                 f'{ptext("+1" if kind == "c" else "+HP", CX - 24, y - 16, 3, AMBER if kind == "c" else PINK)}</g>')
    b += col_layer
    b += rider(640, gy - 40 * 5, 5)
    b += pops
    b += ptext("PLAYER ONE", 64, 48, 3, MINT)
    b += ptext("SWARUP S A", 72, 98, 10, "#3b1d8a") + ptext("SWARUP S A", 64, 90, 10, GRAD_T)
    b += ptext("I BUILD GAMES. I BUILD AI THAT SEES.", 64, 176, 3, N7)
    b += ptext("GAMES", 64, 216, 3, CORAL) + ptext("+", 64 + 6 * 3 * 5 + 8, 216, 3, N6) + ptext("AI/ML", 64 + 6 * 3 * 7, 216, 3, MINT) + ptext("+", 64 + 6 * 3 * 12 + 8, 216, 3, N6) + ptext("COMPUTER VISION", 64 + 6 * 3 * 14, 216, 3, VIOLET)
    b += f'<g>{ptext("> PRESS START", 64, 262, 3, AMBER)}<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1.2s" repeatCount="indefinite"/></g>'
    b += f'<rect width="{W}" height="6" fill="url(#rbw)"/>'
    defs = (f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{N0}"/><stop offset=".55" stop-color="#101a54"/><stop offset="1" stop-color="{N3}"/></linearGradient>'
            + RB + f'<linearGradient id="rbw" x1="0" x2="1"><stop offset="0" stop-color="{MINT}"/><stop offset=".25" stop-color="{CYAN}"/><stop offset=".5" stop-color="{VIOLET}"/><stop offset=".75" stop-color="{PINK}"/><stop offset="1" stop-color="{AMBER}"/></linearGradient>')
    svg("header", W, H, b, defs)


# ------------------------------------------------------------------ player card (real terminal, powerline prompt)
def player():
    W, H = 1000, 640
    T = 18.0  # loop length, seconds
    CW = 15 * 0.602  # char width at 15px
    b = f'<rect width="{W}" height="{H}" rx="14" fill="#070d22" stroke="{N3}" stroke-width="3"/>'
    b += f'<rect x="1.5" y="1.5" width="{W-3}" height="40" rx="13" fill="#0e1736"/><rect x="1.5" y="26" width="{W-3}" height="16" fill="#0e1736"/>'
    b += f'<circle cx="26" cy="21" r="7" fill="{CORAL}"/><circle cx="50" cy="21" r="7" fill="{AMBER}"/><circle cx="74" cy="21" r="7" fill="{MINT}"/>'
    b += mono(W / 2, 26, "swarup — zsh — 100×34", 13, N5, anchor="middle")
    b += f'<rect x="3" y="43" width="{W-6}" height="{H-46}" fill="url(#scan)" opacity=".5"/>'
    n = [0]

    def reveal(inner, x, y, w, t0, t1):
        n[0] += 1
        return (f'<clipPath id="c{n[0]}"><rect x="{x-2}" y="{y-20}" width="{w:.0f}" height="30"><animate attributeName="width" values="0;0;{w:.0f};{w:.0f}" keyTimes="0;{t0:.4f};{t1:.4f};1" dur="{T}s" repeatCount="indefinite"/></rect></clipPath>'
                f'<g clip-path="url(#c{n[0]})">{inner}</g>')

    def typed(x, y, parts, t0, t1):
        total = sum(len(t_) for t_, _, _ in parts)
        inner, cx = "", x
        for t_, col, wt in parts:
            inner += mono(cx, y, t_, 15, col, wt, extra='xml:space="preserve"')
            cx += len(t_) * CW
        return reveal(inner, x, y, total * CW + 10, t0, t1)

    def powerline(x, y, segs):
        """segs: [(text, bg, fg)] -> (svg, end_x). arrow-tipped coloured segments like a zsh/p10k prompt."""
        xs, rects, tris, texts = [], "", "", ""
        cx = x
        for t_, bg, fg in segs:
            w = len(t_) * CW + 22
            xs.append((cx, w, bg))
            cx += w
        for i, (sx, w, bg) in enumerate(xs):
            rects += f'<rect x="{sx:.1f}" y="{y-17}" width="{w+(12 if i < len(xs)-1 else 0):.1f}" height="25" fill="{bg}"/>'
            tris += f'<polygon points="{sx+w:.1f},{y-17} {sx+w+12:.1f},{y-4.5} {sx+w:.1f},{y+8}" fill="{bg}"/>'
            texts += mono(sx + 11, y, segs[i][0], 15, segs[i][2], 800, extra='xml:space="preserve"')
        return rects + tris + texts, cx + 12

    def prompt(y, cmd, t0, t1):
        bar, ex = powerline(30, y, [(" ◆ ", N3, N7), (" ~/swarup/portfolio ", N4, "#ffffff"), (" main ?!1 ", AMBER, "#1a1200")])
        out = reveal(bar, 30, y, ex - 20, t0, t0 + .008)
        out += typed(ex + 8, y, [(cmd, N7, 600)], t0 + .008, t1)
        return out

    L = 30
    b += prompt(80, "ls -la", .01, .04)
    ls = [("drwxr-xr-x", "games/", CORAL), ("drwxr-xr-x", "ai-ml/", MINT), ("drwxr-xr-x", "vision/", VIOLET), ("-rw-r--r--", "profile.txt", N7)]
    for i, (perm, name, col) in enumerate(ls):
        t0 = .05 + i * .02
        b += typed(L, 108 + i * 24, [(f"{perm}  1 swarup  staff   ", N5, 400), ("2.6K  " if "." in name else " 128B  ", N6, 400), (name, col, 800)], t0, t0 + .02)
    b += prompt(226, "cat profile.txt", .15, .2)
    rows = [("class", "game developer + ai/ml & computer vision engineer", MINT), ("origin", "bengaluru, in", CYAN), ("day job", "deep learning for medical imaging", VIOLET),
            ("side quest", "games, and teaching them to see", PINK), ("passive", "works in the dark to serve the light", AMBER)]
    for i, (k, v, col) in enumerate(rows):
        t0 = .21 + i * .035
        b += typed(L, 254 + i * 24, [(f"{k:<12}", col, 800), (v, N7, 500)], t0, t0 + .032)
    b += prompt(394, "stats --self-rated", .4, .46)
    stats = [("coding", 96, MINT), ("gaming", 99, CORAL), ("ai/ml", 94, PINK), ("vision", 95, AMBER), ("maths", 98, VIOLET), ("music", 90, CYAN), ("rgb", 100, "rgb")]
    BARN = 24
    for i, (nme, v, col) in enumerate(stats):
        y = 424 + i * 26
        t0 = .48 + i * .04
        seg, ex = powerline(L, y, [(f" {nme:<7}", col if col != "rgb" else VIOLET, "#0a0f24")])
        filled = round(BARN * v / 100)
        bar = ""
        for k in range(BARN):
            if k < filled:
                c = col if col != "rgb" else ACC[k % 6]
                bar += f'<tspan fill="{c}">█</tspan>'
            else:
                bar += f'<tspan fill="#26336e">░</tspan>'
        inner = seg + f'<text x="{ex+6:.1f}" y="{y}" font-family="{MONO}" font-size="15" font-weight="700" xml:space="preserve">{bar}<tspan fill="{N7}"> {"MAX" if v == 100 else str(v)+"%"}</tspan></text>'
        b += reveal(inner, L, y, ex + 6 + (BARN + 5) * CW, t0, t0 + .035)
    b += f'<g><text x="{L}" y="{H-24}" font-family="{MONO}" font-size="15" fill="{MINT}" font-weight="800">❯</text><rect x="{L+18}" y="{H-39}" width="10" height="18" fill="{N7}"><animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1s" repeatCount="indefinite"/></rect></g>'
    b += mono(W - 30, H - 14, "stats are self-rated. nobody has audited them.", 11, N4, anchor="end")
    svg("player", W, H, b, RB + f'<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#1a2760"/></pattern>')


# ------------------------------------------------------------------ quotes (fortune, rotating)
QUOTES = [
    ("What I cannot create, I do not understand.", "Richard Feynman", MINT),
    ("The best way to predict the future is to invent it.", "Alan Kay", CYAN),
    ("Talk is cheap. Show me the code.", "Linus Torvalds", AMBER),
    ("Fall seven times, stand up eight.", "Japanese proverb", PINK),
]


def quotes():
    W, H = 1000, 290
    T = 5.0 * len(QUOTES)
    CW = 15 * 0.602
    b = f'<rect width="{W}" height="{H}" rx="14" fill="#070d22" stroke="{N3}" stroke-width="3"/>'
    b += f'<rect x="1.5" y="1.5" width="{W-3}" height="40" rx="13" fill="#0e1736"/><rect x="1.5" y="26" width="{W-3}" height="16" fill="#0e1736"/>'
    b += f'<circle cx="26" cy="21" r="7" fill="{CORAL}"/><circle cx="50" cy="21" r="7" fill="{AMBER}"/><circle cx="74" cy="21" r="7" fill="{MINT}"/>'
    b += mono(W / 2, 26, "swarup — zsh — fortune", 13, N5, anchor="middle")
    b += f'<rect x="3" y="43" width="{W-6}" height="{H-46}" fill="url(#scan)" opacity=".5"/>'
    y = 84
    segs = [(" ◆ ", N3, N7), (" ~/swarup/portfolio ", N4, "#ffffff"), (" main ?!1 ", AMBER, "#1a1200")]
    cx, rects, tris, texts = 30, "", "", ""
    for i, (t_, bg, fg) in enumerate(segs):
        w = len(t_) * CW + 22
        rects += f'<rect x="{cx:.1f}" y="{y-17}" width="{w+(12 if i < 2 else 0):.1f}" height="25" fill="{bg}"/>'
        tris += f'<polygon points="{cx+w:.1f},{y-17} {cx+w+12:.1f},{y-4.5} {cx+w:.1f},{y+8}" fill="{bg}"/>'
        texts += mono(cx + 11, y, t_, 15, fg, 800, extra='xml:space="preserve"')
        cx += w
    b += rects + tris + texts + mono(cx + 20, y, "fortune", 15, N7, 600)
    for i, (q, who, col) in enumerate(QUOTES):
        f0, f1 = i / len(QUOTES), (i + 1) / len(QUOTES)
        e = .012
        kt = [0, max(f0 - e, 0), f0, f1 - e, f1, 1]
        vals = ["0", "0", "1", "1", "0", "0"] if i else ["1", "1", "1", "1", "0", "0"]
        if i == 0: kt, vals = [0, f1 - e, f1, 1], ["1", "1", "0", "0"]
        elif i == len(QUOTES) - 1: kt, vals = [0, f0 - e, f0, 1], ["0", "0", "1", "1"]
        else: kt, vals = [0, f0 - e, f0, f1 - e, f1, 1], ["0", "0", "1", "1", "0", "0"]
        kts = ";".join(f"{k:.4f}" for k in kt)
        g = f'<g opacity="{1 if i == 0 else 0}"><animate attributeName="opacity" values="{";".join(vals)}" keyTimes="{kts}" dur="{T}s" repeatCount="indefinite"/>'
        g += mono(36, 150, "“", 54, col, 800)
        g += mono(84, 168, q, 25, N7, 700)
        g += mono(84, 206, "— " + who, 15, col, 700)
        g += f'<rect x="84" y="218" width="0" height="3" fill="{col}"><animate attributeName="width" values="0;{min(len(who)*14+60, 340)};0" keyTimes="0;.9;1" dur="5s" begin="{i*5}s" repeatCount="indefinite"/></rect>'
        b += g + "</g>"
    b += f'<g><text x="30" y="{H-26}" font-family="{MONO}" font-size="15" fill="{MINT}" font-weight="800">❯</text><rect x="48" y="{H-41}" width="10" height="18" fill="{N7}"><animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1s" repeatCount="indefinite"/></rect></g>'
    svg("quotes", W, H, b, f'<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#1a2760"/></pattern>')


# ------------------------------------------------------------------ footer
def footer():
    W, H = 1200, 240
    b = f'<rect width="{W}" height="{H}" fill="url(#f)"/>'
    for i in range(3):
        b += sprite(HEART, HEART_P, 40 + i * 56, 26, 6)
    b += ptext("GAME OVER?", 68, 94, 6, "#3b1d8a") + ptext("GAME OVER?", 62, 88, 6, GRAD_T)
    b += f'<g>{ptext("INSERT COIN TO CONTINUE", 62, 148, 3, AMBER)}<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1.4s" repeatCount="indefinite"/></g>'
    b += f'<rect y="{H-30}" width="{W}" height="12" fill="{MINT}"/><rect y="{H-18}" width="{W}" height="18" fill="{N3}"/>'
    b += f'<g><animateTransform attributeName="transform" type="translate" values="-260 0;{W+20} 0" dur="8s" repeatCount="indefinite"/>{rider(0, H-30-40*3, 3)}</g>'
    b += mono(W - 30, 40, "// dev - hari om swarup //", 13, VIOLET, anchor="end")
    grad = f'<linearGradient id="f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{N0}"/><stop offset="1" stop-color="#1b1559"/></linearGradient>'
    svg("footer", W, H, b, grad + RB)


# ------------------------------------------------------------------ inventory (equipment screen)
IC = {
"sword": ("....kk....\n...kwwk...\n...kwwk...\n...kBwk...\n...kBwk...\n...kBwk...\n..kkkkkk..\n....kSk...\n....kSk...\n...kkkk...", None),
"book": ("kkkkkkkkkk\nkBBBBBBBBk\nkBBBwwBBBk\nkBBwwwwBBk\nkBBBwwBBBk\nkBBBBBBBBk\nkSSSSSSSSk\nkkkkkkkkkk", None),
"gem": ("...kkkk...\n..kwBBBk..\n.kwBBBBBk.\nkkkkkkkkkk\nkBBBBBBBBk\n.kBBBBBBk.\n..kBBBBk..\n...kBBk...\n....kk....", None),
"shield": ("kkkkkkkkkk\nkBBBBBBBBk\nkBBBwwBBBk\nkBBBwwBBBk\nkBBBBBBBBk\n.kBBBBBBk.\n..kBBBBk..\n...kBBk...\n....kk....", None),
"cart": (".kkkkkkkk.\nkBBBBBBBBk\nkBwwwwwwBk\nkBwDDDDwBk\nkBwDDDDwBk\nkBwwwwwwBk\nkBBBBBBBBk\nkSSSSSSSSk\n.kkkkkkkk.", None),
}
CATS = [
    ("WEAPONS", "languages", MINT, "sword", [("PYTHON", 5), ("C#", 4), ("C", 4), ("C++", 3), ("JAVASCRIPT", 4), ("JAVA", 3), ("BASH", 3)]),
    ("SPELLBOOKS", "ai / ml / vision", PINK, "book", [("PYTORCH", 4), ("OPENCV", 4), ("TENSORFLOW", 3), ("SCIKIT-LEARN", 4), ("NUMPY", 5), ("PANDAS", 4), ("LANGCHAIN", 3)]),
    ("ENGINES", "games + design", AMBER, "gem", [("UNITY", 4), ("BLENDER", 3), ("FLUTTER", 3), ("REACT", 3), ("FIGMA", 3)]),
    ("GEAR", "dev tools", CYAN, "shield", [("GIT", 4), ("LINUX", 4), ("DOCKER", 3), ("AWS", 3), ("MYSQL", 4), ("REDIS", 2)]),
    ("CARTRIDGES", "games i built", CORAL, "cart", [("SURVIVE-NIGHTS", 0), ("NINJA-FRUIT", 0), ("TANK-HAVOC", 0), ("SHOOTING-GAME", 0), ("CLI-QUIZ", 0), ("POKELLM", 0)]),
]
CART_COL = [CORAL, MINT, AMBER, PINK, CYAN, VIOLET]


def inventory():
    sw, gap, rowh = 104, 8, 128
    W, H = 1000, 70 + len(CATS) * rowh + 30
    b = frame(W, H, 0, N1, N3, 4) + corners(W, H, AMBER)
    b += ptext("INVENTORY", 28, 24, 3, GRAD_T) + mono(W - 28, 40, "equipped: all of it. weight limit: none.", 11, N5, anchor="end")
    for ri, (name, sub, col, icon, items) in enumerate(CATS):
        y0 = 66 + ri * rowh
        b += f'<rect x="28" y="{y0}" width="6" height="{rowh-22}" fill="{col}"/>'
        b += ptext(name, 44, y0 + 4, 2, col) + mono(44, y0 + 38, sub, 11, N6)
        grid = IC[icon][0]
        for i, (it, lvl) in enumerate(items):
            x = 176 + i * (sw + gap)
            ic = col if icon != "cart" else CART_COL[i % 6]
            b += f'<rect x="{x}" y="{y0}" width="{sw}" height="{rowh-22}" fill="{N0}" stroke="{ic}" stroke-width="2"/>'
            b += f'<rect x="{x+2}" y="{y0+2}" width="{sw-4}" height="{rowh-26}" fill="{ic}" opacity=".07"/>'
            gw = max(len(r) for r in grid.split("\n")) * 4
            pal = {"k": "#0a0f24", "w": "#fff4d6", "B": ic, "S": N3, "D": N0}
            b += f'<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -3;0 0" dur="{2+(i%3)*.4:.1f}s" begin="{i*.2}s" repeatCount="indefinite"/>{sprite(grid.replace(chr(10), " "), pal, x + (sw - gw) / 2, y0 + 12, 4)}</g>'
            b += mono(x + sw / 2, y0 + 70, it, 10.5, N7, 700, "middle")
            if lvl:
                for p in range(5):
                    b += f'<rect x="{x+sw/2-27+p*11}" y="{y0+80}" width="8" height="8" fill="{ic if p < lvl else N2}"/>'
            else:
                b += mono(x + sw / 2, y0 + 88, "PLAYABLE", 9, ic, 700, "middle", extra='letter-spacing="1"')
    svg("inventory", W, H, b, RB)


# ------------------------------------------------------------------ settings
def settings():
    W, H = 1000, 410
    b = frame(W, H, 0, N1, N3, 4) + corners(W, H, CYAN)
    b += ptext("SETTINGS", 28, 24, 3, GRAD_T) + mono(W - 28, 40, "(true nature, unlocked)", 12, N5, anchor="end")
    opts = [("DARK MODE", True, VIOLET), ("RGB LIGHTING", True, PINK), ("MUSIC", True, CYAN), ("BUILDING GAMES", True, CORAL), ("AI / ML", True, MINT), ("COMPUTER VISION", True, AMBER),
            ("PHOTOGRAPHY", True, CYAN), ("MOTORCYCLE", True, CORAL), ("LIGHT MODE", False, N3), ("EARLY SLEEP", False, N3)]
    for i, (n, on, col) in enumerate(opts):
        c, rw = i % 2, i // 2
        x, y = 40 + c * 470, 80 + rw * 52
        b += ptext(n, x, y, 2, "#fff4d6" if on else N4)
        tx = x + 250
        b += f'<rect x="{tx}" y="{y-6}" width="76" height="28" fill="{N0}" stroke="{col}" stroke-width="3"/>'
        if on:
            b += f'<rect x="{tx+42}" y="{y-3}" width="31" height="22" fill="{col}"/>' + ptext("ON", tx + 4, y + 1, 2, col)
            b += f'<rect x="{tx+42}" y="{y-3}" width="31" height="22" fill="#fff" opacity="0"><animate attributeName="opacity" values="0;.5;0" dur="2.6s" begin="{i*.3}s" repeatCount="indefinite"/></rect>'
        else:
            b += f'<rect x="{tx+3}" y="{y-3}" width="31" height="22" fill="{N3}"/>' + ptext("OFF", tx + 40, y + 1, 2, N3)
    b += mono(40, H - 22, "LIGHT MODE: LOCKED.  EARLY SLEEP: NOT FOUND.", 12, N4)
    svg("settings", W, H, b, RB)


# ------------------------------------------------------------------ high scores
def scores():
    W, H = 1000, 300
    d = dict(repos=37, followers=30, stars=33, year=2021, langs=[("JavaScript", 11), ("Python", 10), ("C", 2), ("HTML", 2), ("C#", 1)])
    try:
        u = json.load(urllib.request.urlopen("https://api.github.com/users/NyanCyanide", timeout=10))
        rs = json.load(urllib.request.urlopen("https://api.github.com/users/NyanCyanide/repos?per_page=100", timeout=10))
        c = Counter(r["language"] for r in rs if r["language"] and not r["fork"])
        d = dict(repos=u["public_repos"], followers=u["followers"], stars=sum(r["stargazers_count"] for r in rs), year=int(u["created_at"][:4]), langs=c.most_common(5))
    except Exception as e:
        print("scores: using fallback numbers", e)
    b = frame(W, H, 0, N1, N3, 4) + corners(W, H, PINK)
    b += ptext("HIGH SCORES", 28, 24, 3, GRAD_T)
    for i, ((lab, val), col) in enumerate(zip([("REPOS BUILT", d["repos"]), ("STARS COLLECTED", d["stars"]), ("PLAYERS FOLLOWING", d["followers"]), ("PLAYING SINCE", d["year"])], [MINT, AMBER, PINK, CYAN])):
        y = 84 + i * 52
        b += ptext(lab, 40, y, 2, N6)
        num = str(val) if lab == "PLAYING SINCE" else f"{val:05d}"
        b += ptext(num, 330, y - 6, 4, col)
    b += f'<rect x="560" y="64" width="3" height="200" fill="{N2}"/>'
    b += ptext("TOP CLASSES", 590, 70, 2, VIOLET)
    mx = max(n for _, n in d["langs"]) or 1
    for i, (lang, n) in enumerate(d["langs"]):
        y = 112 + i * 36
        col = ACC[i % 6]
        b += ptext(f"{i+1}.", 590, y, 2, col) + ptext(lang.replace("Jupyter Notebook", "JUPYTER"), 630, y, 2, N7)
        w = 150 * n / mx
        b += f'<rect x="780" y="{y-2}" width="150" height="18" fill="{N2}"/><rect x="780" y="{y-2}" width="{w:.0f}" height="18" fill="{col}"><animate attributeName="width" values="0;{w:.0f};{w:.0f}" keyTimes="0;.5;1" dur="3.5s" repeatCount="indefinite"/></rect>'
        b += mono(940, y + 12, str(n), 12, N6, 700)
    svg("scores", W, H, b, RB)


# ------------------------------------------------------------------ lobby buttons
def lobby():
    for name, label, col in [("linkedin", "LINKEDIN", CYAN), ("instagram", "INSTAGRAM", PINK), ("x", "X", VIOLET), ("website", "SWARUPSA.DEV", MINT)]:
        sc = 3
        w = pwidth("> " + label, sc) + 48
        b = f'<rect x="2" y="2" width="{w-4}" height="52" fill="{N1}" stroke="{col}" stroke-width="4"/>'
        b += f'<rect x="8" y="8" width="{w-16}" height="40" fill="{col}" opacity=".12"/>'
        b += f'<g>{ptext(">", 24, 18, sc, col)}<animateTransform attributeName="transform" type="translate" values="0 0;5 0;0 0" dur=".9s" repeatCount="indefinite"/></g>'
        b += ptext(label, 24 + 12 * sc, 18, sc, "#fff4d6")
        svg(f"btn-{name}", w, 56, b)


for f in os.listdir(OUT):
    if f.endswith(".svg"): os.remove(os.path.join(OUT, f))
header(); player(); quotes(); inventory(); settings(); scores(); lobby(); footer()
print(sorted(os.listdir(OUT)))
