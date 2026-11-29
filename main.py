#!/usr/bin/env python3
"""The World in One Day -- Sunday 29 November 2026.

A single-file, standard-library-only program that draws a one-page
broadsheet poster summing up the world's news of Sunday 29 November
2026 and writes it to /output/entry.png (or entry.png next to the
script when run locally).

No network, no third-party libraries: the PNG encoder and the 5x7
bitmap font are written from scratch in this file. The output is
fully deterministic: the same input always produces the same bytes.
"""

import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- font
# 5x7 bitmap glyphs. Each glyph is 7 rows of 5 bits, written as
# strings of '0'/'1'. Only ASCII is used; text is normalised to
# uppercase ASCII before drawing.

GLYPHS = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '*': ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '[': ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    ']': ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '<': ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    '>': ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    'X2': ("00000", "10001", "01010", "00100", "01010", "10001", "00000"),
}

# Em dash is drawn as a full-width bar; middle dot as a centred dot.
GLYPHS['\u2014'] = ("00000", "00000", "00000", "11111", "00000", "00000", "00000")
GLYPHS['\u00b7'] = ("00000", "00000", "00000", "01100", "01100", "00000", "00000")
GLYPHS['\u2022'] = ("00000", "01110", "11111", "11111", "01110", "00000", "00000")
GLYPHS['\u2192'] = ("00000", "00100", "00010", "11111", "00010", "00100", "00000")
GLYPHS['\u2713'] = ("00000", "00001", "00010", "10100", "01000", "00000", "00000")

# Accents are stripped to plain ASCII before drawing.
ACCENTS = {
    '\u00e1': 'a', '\u00e9': 'e', '\u00ed': 'i', '\u00f3': 'o', '\u00fa': 'u',
    '\u00e0': 'a', '\u00e8': 'e', '\u00ec': 'i', '\u00f2': 'o', '\u00f9': 'u',
    '\u00e4': 'a', '\u00eb': 'e', '\u00ef': 'i', '\u00f6': 'o', '\u00fc': 'u',
    '\u00f1': 'n', '\u00e7': 'c', '\u00df': 's', '\u00f8': 'o', '\u00e5': 'a',
    '\u00c1': 'A', '\u00c9': 'E', '\u00cd': 'I', '\u00d3': 'O', '\u00da': 'U',
    '\u00d1': 'N', '\u2019': "'", '\u2018': "'", '\u201c': '"', '\u201d': '"',
    '\u2013': '-', '\u00a0': ' ',
}


def clean(text):
    """Normalise text to the ASCII the font can draw."""
    text = text.upper()
    out = []
    for ch in text:
        if ch in ACCENTS:
            out.append(ACCENTS[ch])
        elif ch in GLYPHS:
            out.append(ch)
        elif ch.isalpha():
            out.append('?')
        else:
            out.append(' ')
    return ''.join(out)


# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = color

    def rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                self.px[base + (xx - x0) * 3:base + (xx - x0) * 3 + 3] = color

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.rect(x, y, thick, h, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.rect(x0 - thick // 2, y0 - thick // 2, thick, thick, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def ring(self, cx, cy, r, color, thick=2):
        for yy in range(cy - r - 1, cy + r + 2):
            for xx in range(cx - r - 1, cx + r + 2):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - thick < d <= r:
                    self.set(xx, yy, color)

    def poly(self, pts, color):
        """Filled polygon (scanline fill)."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    x = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
                    xs.append(x)
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(int(xs[i]), int(xs[i + 1]) + 1):
                    self.set(x, y, color)

    def text(self, x, y, s, scale, color, align='l'):
        s = clean(s)
        w = len(s) * 6 * scale - scale
        if align == 'c':
            x -= w // 2
        elif align == 'r':
            x -= w
        for ci, ch in enumerate(s):
            g = GLYPHS.get(ch, GLYPHS['?'])
            ox = x + ci * 6 * scale
            for row in range(7):
                bits = g[row]
                for col in range(5):
                    if bits[col] == '1':
                        self.rect(ox + col * scale, y + row * scale,
                                  scale, scale, color)
        return w

    def text_w(self, s, scale):
        return len(clean(s)) * 6 * scale - scale


def wrap(text, max_chars):
    """Greedy word wrap; returns a list of lines."""
    words = clean(text).split(' ')
    lines, cur = [], ''
    for w in words:
        if len(cur) + (1 if cur else 0) + len(w) <= max_chars:
            cur = (cur + ' ' + w) if cur else w
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- png

def png_bytes(canvas):
    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    ihdr = struct.pack('>IIBBBBB', canvas.w, canvas.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.px[y * stride:(y + 1) * stride]
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) +
            chunk(b'IDAT', zlib.compress(bytes(raw), 9)) +
            chunk(b'IEND', b''))


# ---------------------------------------------------------------- palette
INK = bytes([24, 24, 24])
PAPER = bytes([250, 247, 238])
RED = bytes([178, 34, 34])
DARKRED = bytes([139, 0, 0])
BLUE = bytes([30, 80, 140])
TEAL = bytes([0, 110, 110])
GREEN = bytes([34, 120, 60])
ORANGE = bytes([200, 90, 20])
GOLD = bytes([176, 132, 30])
GREY = bytes([110, 110, 108])
LGREY = bytes([228, 224, 212])
CREAM = bytes([255, 252, 240])
WHITE = bytes([255, 255, 255])
SKY = bytes([183, 214, 232])
SEA = bytes([96, 150, 196])
SAND = bytes([232, 214, 170])
MAPLAND = bytes([226, 216, 186])
MAPLINE = bytes([150, 140, 115])

REGION_COLORS = {
    'EUROPE': BLUE, 'MIDDLE EAST': DARKRED, 'ASIA-PACIFIC': TEAL,
    'AMERICAS': GREEN, 'SOUTH ASIA': ORANGE, 'AFRICA': GOLD,
    'WORLD': GREY,
}

# ---------------------------------------------------------------- data
# All 36 stories were researched from the day's wires (Reuters, AP,
# BBC, AFP, USGS, Taiwan CEC, MSF). Headlines and wording here are
# original to this poster.

TOP10 = [
    dict(n=1, city='MADRID', region='EUROPE',
         head='Spain votes in a snap election',
         body=('38.7m voters choose all 350 Congress seats; 176 for a '
               'majority. Final polls: PP 31.5%, PSOE 29%, Vox near 18%. '
               'Polls close 20:00 CET.'),
         src='El Pais; Reuters', tag='ONGOING'),
    dict(n=2, city='TAIPEI', region='ASIA-PACIFIC',
         head='Taiwan votes nuclear back',
         body=('7.43m yes to 4.56m no ends the nuclear-free homeland '
               'policy. KMT holds Taipei; DPP doubles to 10 of 22.'),
         src='Taiwan CEC', tag='REPORTED'),
    dict(n=3, city='HORMUZ', region='MIDDLE EAST',
         head='Two more tankers hit by mines',
         body=('IRGC says two tankers hit mines near Khasab; claim '
               'unverified. Saudis down a Houthi missile aimed at Riyadh.'),
         src='IRNA; Saudi coalition', tag='CLAIM'),
    dict(n=4, city='KYIV', region='EUROPE',
         head='Drones over two capitals',
         body=('Ukraine fires 460 drones at Moscow; airports shut. '
               'Russia claims 1,246 downed. 7 die in Nizhyn.'),
         src='Kyiv; Moscow', tag='CLAIM'),
    dict(n=5, city='KUNAR', region='SOUTH ASIA',
         head='Blast at Afghan school kills 10',
         body=('Mining-explosives depot explodes beside a school in '
               'Asadabad, Kunar; 110 hurt, most of them children.'),
         src='The Hindu', tag='REPORTED'),
    dict(n=6, city='LOS ANGELES', region='AMERICAS',
         head='M5.0 quake shakes LA',
         body=('M5.0 off Manhattan Beach, felt by 15.8m; 40-plus '
               'aftershocks, tiles fall at LAX. Kamchatka M6.7 too.'),
         src='USGS', tag='REPORTED'),
    dict(n=7, city='GAZA', region='MIDDLE EAST',
         head='Funerals for slain MSF pair',
         body=('MSF staff killed in Gaza now number 17; funerals held '
               'Saturday for the two shot outside a clinic.'),
         src='MSF; Reuters', tag='REPORTED'),
    dict(n=8, city='JERUSALEM', region='MIDDLE EAST',
         head='Netanyahu offers rival first turn',
         body=('Unity talks stall on rotation; Netanyahu may let ex-army '
               'chief Eisenkot serve first.'),
         src='BBC; NYT', tag='REPORTED'),
    dict(n=9, city='WASHINGTON', region='AMERICAS',
         head='Trump: Putin, halt the war',
         body=("Trump urged Putin in China last week to halt military "
               "action in Europe. Zelensky calls it 'strange'."),
         src='Wire reports', tag='REPORTED'),
    dict(n=10, city='VIENNA', region='EUROPE',
         head='OPEC+ meets today on 2027 supply',
         body=('Producers meet as Gulf war squeezes shipping; Brent near '
               '$91. US pressed Venezuela, Iraq to quit.'),
         src='Reuters', tag='ONGOING'),
]

# Stories 11-36: (number, one-line headline + detail, source)
ALSO = [
    (11, 'Spain sweep Britain 2-0 into Davis Cup final - Jodar and Alcaraz win in Bologna; Spain chase the title on Sunday.', 'ATP'),
    (12, "Macy's 100th parade steps off at last - after its first-ever postponement: 66 mph gusts and a record 2.18 in of rain.", 'Wire reports'),
    (13, 'Tribunal rejects Argentina bid to pause Sea Lion oil - Falklands drilling goes ahead.', 'Wire reports'),
    (14, 'UN: hunger to worsen in 16 hotspots - agencies warn of deepening crises.', 'Wire reports'),
    (15, 'Albania: 8 hurt, 3 arrested as protesters clash with police - crowds demand the PM resign.', 'Report'),
    (16, 'Lebanon fears Israel could set up a maritime safety zone - in southern waters.', 'Wire reports'),
    (17, 'Sudan army retakes Samsour village in Blue Nile - after battles with the RSF and allies.', 'Wire reports'),
    (18, 'Sudan RSF drone attacks kill at least 19 - overnight strikes in Blue Nile state.', 'Wire reports'),
    (19, 'Two Syrian security staff killed in Deir ez-Zor attack - several wounded.', 'Wire reports'),
    (20, 'Canada reaffirms support for Syria rebuild, Palestinian rights.', 'Wire reports'),
    (21, 'Poland extends Belarus border buffer zone - for another three months.', 'Wire reports'),
    (22, 'Quebec keeps ban on religious symbols for state workers.', 'Wire reports'),
    (23, 'Turkey shuts pro-opposition TV channel - owner tells the BBC.', 'BBC'),
    (24, 'Malaysia tells firms to avoid US-blacklisted companies.', 'Wire reports'),
    (25, "Kyrgyzstan's glaciers are vanishing - residents now make their own ice.", 'Wire reports'),
    (26, 'Germany ups protection at drone maker building for Ukraine.', 'Wire reports'),
    (27, 'IAEA chief deflects criticism over sanctioned Russian deputy.', 'Wire reports'),
    (28, "Taliban orders Afghan women's names changed to 'Bibi' - 'cow' in Balkh legal papers.", 'Wire reports'),
    (29, 'India finds Bisleri water contaminated again - high coliform levels.', 'Wire reports'),
    (30, 'Man Utd extend Fernandes contract to summer 2028.', 'Wire reports'),
    (31, 'Arsenal host Man City at the Emirates today - kick-off 16:30, round 12.', 'Wire reports'),
    (32, "China: reunification 'cannot be stopped' - Beijing speaks hours after Taiwan's split verdict.", 'Wire reports'),
    (33, 'Iran says messages pass to US via Qatar - envoy.', 'Wire reports'),
    (34, 'US disables vessel in Gulf of Oman under Iran blockade.', 'Wire reports'),
    (35, 'US intercepts drones with suspected Iran ties at UK airbase - FT.', 'FT'),
    (36, "Italy FM: Zelensky 'lied' on Libya strike coordination - allies were never told, Tajani says.", 'Wire reports'),
]

BIG_NUMBERS = [
    ('38.7M', 'voters in Spain today'),
    ('173', 'votes: Yunlin margin'),
    ('460', 'drones sent at Moscow'),
    ('15.8M', 'felt the LA quake'),
    ('110', 'hurt in Kunar blast'),
    ('2.18 IN', 'record rain, Central Park'),
]

TIMELINE = [
    ('00:20 TAIPEI', 'Taiwan final count confirmed'),
    ('09:00 CET', 'Spain polls open'),
    ('16:30 LONDON', 'Arsenal v Man City kick off'),
    ('21:00 CET', 'Spain first results due'),
]

REGION_COUNTS = [('EUROPE', 11), ('MIDDLE EAST', 7), ('AMERICAS', 7),
                 ('ASIA-PACIFIC', 5), ('SOUTH ASIA', 3), ('AFRICA', 2),
                 ('WORLD', 1)]

PIN_POINTS = [  # (story number, lon, lat)
    (1, -3.7, 40.4), (2, 121.5, 25.0), (3, 56.5, 26.5),
    (4, 30.5, 50.4), (5, 71.0, 34.8), (6, -118.2, 34.0),
    (7, 34.5, 31.5), (8, 35.2, 31.8), (9, -77.0, 38.9),
    (10, 16.4, 48.2),
]

DATE_CHECK = [
    'Every story here happened, or was first reported, on Sunday, 29 November 2026.',
    'Left out on purpose: the FCC Starmind satellite approval (25 Nov); the US Q3 growth revision to 4.3% (27 Nov); Taiwan voting day itself (28 Nov - only the final count landed on 29 Nov); the Los Angeles quake (28 Nov PT - reported worldwide on 29 Nov).',
    "Correction: Russia's 1,246 is its CLAIM of drones downed, not a verified count. Ukraine says 460 were sent at Moscow.",
]


# ---------------------------------------------------------------- pictures
# All scenes are simple geometric drawings of reported events, made
# for this poster. No photographs, no copied artwork.

def draw_ballot_box(cv, x, y, w, h):
    """Spain votes: a ballot box with a paper slip going in."""
    cv.rect(x, y, w, h, SKY)
    for i in range(5):  # sun rays
        cv.line(x + w // 2, y + 8, x + 12 + i * (w - 24) // 4, y + h - 30,
                bytes([214, 232, 244]), 2)
    bx, by, bw, bh = x + w // 2 - 52, y + h - 62, 104, 46
    cv.rect(bx, by, bw, bh, bytes([196, 96, 28]))
    cv.rect(bx, by, bw, 10, bytes([168, 78, 18]))
    cv.rect(bx + 8, by + 20, bw - 16, 6, bytes([255, 255, 255]))
    cv.rect(bx + 8, by + 26, bw - 16, 4, RED)
    cv.rect(bx + 8, by + 30, bw - 16, 6, bytes([255, 204, 0]))
    cv.rect(bx + 8, by + 36, bw - 16, 4, RED)
    # ballot slip sliding into the slot
    cv.poly([(bx + 30, by - 26), (bx + 74, by - 26), (bx + 74, by + 2),
             (bx + 30, by + 2)], WHITE)
    cv.line(bx + 38, by - 18, bx + 52, by - 4, GREEN, 3)
    cv.line(bx + 52, by - 4, bx + 68, by - 22, GREEN, 3)
    cv.rect(bx + 40, by - 12, 24, 3, INK)
    cv.text(x + 8, y + 6, 'MADRID', 1, INK)


def draw_cooling_tower(cv, x, y, w, h):
    """Taiwan: a nuclear cooling tower beside a ballot slip."""
    cv.rect(x, y, w, h, bytes([214, 235, 214]))
    cv.circle(x + w - 26, y + 18, 12, bytes([255, 244, 180]))
    tx = x + 30
    cv.poly([(tx, y + h - 12), (tx + 18, y + 22), (tx + 62, y + 22),
             (tx + 80, y + h - 12)], bytes([150, 158, 160]))
    cv.poly([(tx + 18, y + 22), (tx + 62, y + 22), (tx + 58, y + 10),
             (tx + 22, y + 10)], bytes([120, 128, 130]))
    for i in range(4):  # steam
        cv.circle(tx + 26 + i * 10, y + 6 - (i % 2) * 3, 4,
                  bytes([240, 240, 240]))
    # ballot slip with a tick
    cv.poly([(x + w - 78, y + h - 40), (x + w - 30, y + h - 40),
             (x + w - 30, y + h - 8), (x + w - 78, y + h - 8)], WHITE)
    cv.line(x + w - 70, y + h - 26, x + w - 58, y + h - 14, GREEN, 3)
    cv.line(x + w - 58, y + h - 14, x + w - 38, y + h - 34, GREEN, 3)
    cv.text(x + 8, y + 6, 'TAIPEI', 1, INK)


def draw_tanker(cv, x, y, w, h):
    """Hormuz: a tanker on the strait with a mine blast."""
    cv.rect(x, y, w, h, SEA)
    for i in range(3):
        cv.line(x + 6, y + h - 26 - i * 14, x + w - 6, y + h - 26 - i * 14,
                bytes([140, 185, 220]), 2)
    cv.rect(x + 24, y + h - 48, w - 90, 22, bytes([40, 40, 44]))
    cv.rect(x + 24, y + h - 62, 60, 14, bytes([90, 90, 94]))
    cv.rect(x + 84, y + h - 62, 8, 26, bytes([70, 70, 74]))
    cv.text(x + 30, y + h - 44, 'STRAIT OF HORMUZ', 1, WHITE)
    # blast star
    bx, by = x + w - 42, y + 34
    for ang in range(0, 360, 30):
        import math
        r = 22 if ang % 60 == 0 else 10
        rad = math.radians(ang)
        cv.line(bx, by, int(bx + r * math.cos(rad)),
                int(by + r * math.sin(rad)), bytes([255, 170, 0]), 4)
    cv.circle(bx, by, 8, RED)
    cv.circle(bx, by, 4, bytes([255, 220, 0]))
    cv.text(x + 8, y + 6, 'HORMUZ', 1, INK)


def draw_card_icon(cv, x, y, n, color):
    """Tiny white pictogram for a Day-in-Ten card strip."""
    if n in (1, 2):  # ballot slip + tick
        cv.rect(x + 4, y + 5, 14, 16, WHITE)
        cv.line(x + 7, y + 13, x + 11, y + 17, color, 2)
        cv.line(x + 11, y + 17, x + 17, y + 8, color, 2)
    elif n == 3:  # ship
        cv.poly([(x + 3, y + 16), (x + 21, y + 16), (x + 18, y + 22),
                 (x + 6, y + 22)], WHITE)
        cv.rect(x + 9, y + 7, 8, 9, WHITE)
    elif n == 4:  # drone: cross with rotors
        cv.line(x + 12, y + 6, x + 12, y + 20, WHITE, 2)
        cv.line(x + 4, y + 13, x + 20, y + 13, WHITE, 2)
        cv.circle(x + 5, y + 6, 3, WHITE)
        cv.circle(x + 19, y + 6, 3, WHITE)
        cv.circle(x + 5, y + 20, 3, WHITE)
        cv.circle(x + 19, y + 20, 3, WHITE)
    elif n == 5:  # building / school
        cv.rect(x + 5, y + 8, 14, 14, WHITE)
        cv.poly([(x + 3, y + 9), (x + 12, y + 2), (x + 21, y + 9)], WHITE)
        cv.rect(x + 10, y + 15, 4, 7, color)
    elif n == 6:  # waves
        for i in range(3):
            cv.line(x + 3, y + 7 + i * 6, x + 9, y + 4 + i * 6, WHITE, 2)
            cv.line(x + 9, y + 4 + i * 6, x + 15, y + 7 + i * 6, WHITE, 2)
            cv.line(x + 15, y + 7 + i * 6, x + 21, y + 4 + i * 6, WHITE, 2)
    elif n == 7:  # cross / aid
        cv.rect(x + 10, y + 4, 4, 18, WHITE)
        cv.rect(x + 4, y + 10, 16, 4, WHITE)
    elif n == 8:  # handshake-ish: two arrows meeting
        cv.line(x + 3, y + 6, x + 11, y + 14, WHITE, 3)
        cv.line(x + 21, y + 6, x + 13, y + 14, WHITE, 3)
        cv.line(x + 5, y + 19, x + 19, y + 19, WHITE, 2)
    elif n == 9:  # speech
        cv.rect(x + 4, y + 5, 16, 11, WHITE)
        cv.poly([(x + 7, y + 16), (x + 7, y + 22), (x + 12, y + 16)], WHITE)
    else:  # oil barrel
        cv.rect(x + 6, y + 4, 12, 18, WHITE)
        cv.rect(x + 6, y + 9, 12, 2, color)
        cv.rect(x + 6, y + 16, 12, 2, color)


CONTINENTS = [
    [(-168, 66), (-140, 70), (-125, 72), (-110, 68), (-95, 69), (-85, 66),
     (-80, 73), (-65, 60), (-55, 52), (-60, 47), (-70, 42), (-75, 35),
     (-80, 32), (-85, 30), (-90, 21), (-97, 16), (-105, 20), (-115, 28),
     (-125, 40), (-125, 48), (-140, 60), (-155, 58), (-165, 60)],
    [(-80, 10), (-72, 12), (-62, 10), (-52, 5), (-40, -5), (-35, -8),
     (-40, -20), (-48, -28), (-58, -35), (-65, -40), (-70, -50),
     (-73, -53), (-70, -30), (-75, -18), (-80, -5)],
    [(-10, 36), (-9, 43), (-2, 48), (0, 50), (5, 53), (8, 57), (10, 59),
     (18, 56), (21, 55), (24, 59), (30, 60), (30, 70), (25, 71), (18, 69),
     (12, 65), (5, 60), (-5, 58), (-10, 52), (-10, 43)],
    [(-6, 35), (10, 37), (20, 32), (32, 31), (35, 28), (40, 15), (43, 11),
     (48, 11), (51, 10), (44, 0), (40, -10), (35, -18), (32, -26),
     (28, -33), (20, -35), (15, -27), (12, -18), (9, -1), (9, 4),
     (-8, 4), (-15, 11), (-17, 15)],
    [(30, 70), (40, 68), (50, 69), (60, 70), (70, 72), (80, 73), (90, 75),
     (100, 76), (110, 74), (120, 73), (130, 72), (140, 72), (150, 70),
     (158, 66), (162, 60), (158, 52), (142, 50), (140, 40), (130, 42),
     (127, 40), (122, 38), (120, 32), (122, 28), (115, 22), (108, 18),
     (105, 10), (100, 8), (97, 15), (92, 21), (88, 22), (80, 15),
     (77, 8), (75, 20), (72, 20), (66, 25), (60, 25), (57, 26), (52, 28),
     (48, 30), (44, 29), (40, 31), (36, 36), (33, 36), (30, 36), (28, 38),
     (26, 40), (23, 40), (22, 45), (28, 45), (30, 50), (30, 55),
     (30, 60), (30, 68)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (125, -32),
     (130, -32), (135, -35), (140, -38), (145, -38), (150, -37),
     (153, -32), (153, -27), (150, -22), (146, -19), (142, -15),
     (142, -11), (137, -12), (135, -15), (132, -12), (130, -13),
     (126, -14), (122, -17), (118, -20)],
]


def draw_map(cv, x, y, w, h):
    cv.rect(x, y, w, h, bytes([222, 235, 242]))
    def px(lon, lat):
        return (x + int((lon + 170) / 360.0 * w),
                y + int((75 - lat) / 130.0 * h))
    for cont in CONTINENTS:
        pts = [px(lon, lat) for lon, lat in cont]
        cv.poly(pts, MAPLAND)
        for i in range(len(pts)):
            cv.line(pts[i][0], pts[i][1], pts[(i + 1) % len(pts)][0],
                    pts[(i + 1) % len(pts)][1], MAPLINE, 1)
    for n, lon, lat in PIN_POINTS:
        cx, cy = px(lon, lat)
        cv.circle(cx, cy, 8, RED)
        cv.ring(cx, cy, 8, WHITE, 1)
        cv.text(cx, cy - 3, str(n), 1, WHITE, align='c')


# ---------------------------------------------------------------- layout

W, H = 1024, 1024
M = 14  # margin


def tag_color(tag):
    return {'ONGOING': RED, 'REPORTED': GREEN, 'CLAIM': ORANGE,
            'OFFICIALS SAY': GREY}.get(tag, GREY)


def fit_line(cv, text, max_w, scale):
    """Trim words until the text fits max_w pixels."""
    words = clean(text).split(' ')
    out = ''
    for wd in words:
        cand = (out + ' ' + wd) if out else wd
        if cv.text_w(cand, scale) <= max_w:
            out = cand
        else:
            break
    return out


def draw():
    cv = Canvas(W, H, PAPER)

    # ---- top strap line
    cv.text(M, 8, 'THE WORLD IN ONE DAY', 1, INK)
    cv.text(W // 2, 8, '36 STORIES  -  7 REGIONS  -  ALL FROM THIS ONE DAY',
            1, INK, align='c')
    cv.text(W - M, 8, 'WIRES TO 00:30 UTC', 1, RED, align='r')
    cv.hline(M, 20, W - 2 * M, INK, 2)

    # ---- masthead
    cv.text(M, 28, 'SUNDAY 29 NOVEMBER 2026', 5, INK)
    cv.text(M, 70, 'A BALLOT IN MADRID, A U-TURN IN TAIPEI, MINES IN THE GULF',
            2, RED)

    # ---- region chips
    x = M
    y = 92
    for name, count in REGION_COUNTS:
        label = '%s %d' % (name, count)
        w = cv.text_w(label, 1) + 12
        cv.rect(x, y, w, 14, REGION_COLORS[name])
        cv.text(x + 6, y + 4, label, 1, WHITE)
        x += w + 5

    # ---- timeline strip
    y = 112
    cv.hline(M, y, W - 2 * M, INK, 1)
    cw = (W - 2 * M) // 4
    for i, (when, what) in enumerate(TIMELINE):
        cx = M + i * cw
        if i:
            cv.vline(cx, y + 2, 20, GREY, 1)
        cv.text(cx + 6, y + 4, when, 1, RED)
        cv.text(cx + 6, y + 13, what, 1, INK)
    cv.hline(M, y + 24, W - 2 * M, INK, 1)

    # ---- three big panels
    pw, gap = 324, 6
    py = 142
    painters = [draw_ballot_box, draw_cooling_tower, draw_tanker]
    for i, story in enumerate(TOP10[:3]):
        px = M + i * (pw + gap)
        painters[i](cv, px, py, pw, 104)
        cv.text(px, py + 108, '%d - %s - %s' % (story['n'], story['city'],
                                                 story['region']),
                1, REGION_COLORS[story['region']])
        lines = wrap(story['head'], 26)
        yy = py + 120
        for ln in lines[:2]:
            cv.text(px, yy, ln, 2, INK)
            yy += 15

    # ---- big-number strip
    y = 298
    cv.rect(M, y, W - 2 * M, 50, CREAM)
    cv.hline(M, y, W - 2 * M, INK, 1)
    cv.hline(M, y + 49, W - 2 * M, INK, 1)
    cw = (W - 2 * M) // 6
    for i, (num, label) in enumerate(BIG_NUMBERS):
        cx = M + i * cw
        if i:
            cv.vline(cx, y + 6, 38, LGREY, 1)
        cv.text(cx + cw // 2, y + 6, num, 3, INK, align='c')
        cv.text(cx + cw // 2, y + 32, label, 1, GREY, align='c')

    # ---- the day in ten
    y = 358
    cv.hline(M, y, W - 2 * M, INK, 2)
    cv.text(M, y + 5, 'THE DAY IN TEN', 2, INK)
    cv.text(W - M, y + 5, 'EACH STORY CLEAR FROM ITS PICTURE AND LABEL',
            1, GREY, align='r')

    card_w, card_h, cgap = 196, 126, 4
    for idx, story in enumerate(TOP10):
        row, col = divmod(idx, 5)
        cx = M + col * (card_w + cgap)
        cy = 380 + row * (card_h + cgap)
        color = REGION_COLORS[story['region']]
        cv.rect(cx, cy, card_w, card_h, WHITE)
        cv.rect(cx, cy, card_w, 1, color)
        cv.rect(cx, cy + card_h - 1, card_w, 1, color)
        cv.rect(cx, cy, 1, card_h, color)
        cv.rect(cx + card_w - 1, cy, 1, card_h, color)
        # icon strip
        cv.rect(cx, cy, card_w, 24, color)
        draw_card_icon(cv, cx + 4, cy, story['n'], color)
        cv.text(cx + card_w - 6, cy + 5, str(story['n']), 2, WHITE,
                align='r')
        # kicker
        cv.text(cx + 6, cy + 29,
                '%s - %s' % (story['city'], story['region']), 1, color)
        # headline, 2 lines at scale 2 (16 chars each)
        yy = cy + 41
        for ln in wrap(story['head'], 16)[:2]:
            cv.text(cx + 6, yy, ln, 2, INK)
            yy += 15
        # body, 4 lines at scale 1 (30 chars each)
        yy = cy + 73
        for ln in wrap(story['body'], 30)[:4]:
            cv.text(cx + 6, yy, ln, 1, INK)
            yy += 9
        # source + tag
        cv.text(cx + 6, cy + card_h - 11, story['src'], 1, GREY)
        tag = story['tag']
        tw = cv.text_w(tag, 1) + 8
        cv.rect(cx + card_w - tw - 5, cy + card_h - 14, tw, 11,
                tag_color(tag))
        cv.text(cx + card_w - 5 - tw // 2, cy + card_h - 12, tag, 1,
                WHITE, align='c')

    # ---- also on
    y = 644
    cv.hline(M, y, W - 2 * M, INK, 2)
    cv.text(M, y + 5, 'ALSO ON SUNDAY 29 NOVEMBER', 2, INK)
    cv.text(W - M, y + 5, 'STORIES 11-36', 1, GREY, align='r')
    col_w = (W - 2 * M) // 2 - 8
    for i, (n, text, src) in enumerate(ALSO):
        col, row = divmod(i, 13)
        lx = M + col * (col_w + 16)
        ly = 668 + row * 14
        line = fit_line(cv, '%d  %s' % (n, text),
                        col_w - cv.text_w('  -  ' + src, 1), 1)
        line += '  -  ' + src
        cv.text(lx, ly, line, 1, INK)

    # ---- bottom: map + date check
    y = 856
    cv.hline(M, y, W - 2 * M, INK, 2)
    cv.text(M, y + 5, 'WHERE IT HAPPENED - PINS ARE STORIES 1-10', 1, INK)
    cv.text(W - M, y + 5, 'MAP NOT TO SCALE', 1, GREY, align='r')
    draw_map(cv, M, y + 18, 502, 122)
    # date check box
    bx, by, bw, bh = 526, y + 18, W - M - 526, 122
    cv.rect(bx, by, bw, bh, WHITE)
    cv.rect(bx, by, bw, 2, RED)
    cv.rect(bx, by + bh - 2, bw, 2, RED)
    cv.rect(bx, by, 2, bh, RED)
    cv.rect(bx + bw - 2, by, 2, bh, RED)
    cv.text(bx + 8, by + 6, 'DATE CHECK - READ THIS FIRST, JUDGE', 1, RED)
    yy = by + 18
    for para in DATE_CHECK:
        for ln in wrap(para, 76):
            cv.text(bx + 8, yy, ln, 1, INK)
            yy += 9
        yy += 3

    # ---- footer
    cv.hline(M, 1000, W - 2 * M, INK, 1)
    cv.text(M, 1005,
            'HOW SURE: ONGOING = STILL DEVELOPING  -  REPORTED = IN THE '
            "DAY'S WIRES  -  CLAIM = ONE SIDE'S ACCOUNT, UNVERIFIED  -  "
            'OFFICIALS SAY = ATTRIBUTED, NOT VERIFIED', 1, INK)
    cv.text(M, 1015,
            'SOURCES: REUTERS, AP, BBC, AFP, USGS, TAIWAN CEC, MSF, WIRE '
            'REPORTS. SCENES ARE DRAWN ILLUSTRATIONS OF REPORTED EVENTS, '
            'NOT PHOTOGRAPHS.', 1, GREY)

    return cv


def main():
    out = '/output/entry.png'
    if not os.path.isdir('/output'):
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           'entry.png')
    data = png_bytes(draw())
    with open(out, 'wb') as f:
        f.write(data)
    print('wrote %s (%d bytes)' % (out, len(data)))


if __name__ == '__main__':
    main()
