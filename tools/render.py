#!/usr/bin/env python3
"""Draw "The World in One Day - 27 November 2026".

A morning broadsheet: one page, 1024x1024, paper background, ink text,
a big Gulf lead with a small schematic map, six region blocks carrying
34 dated stories, a day-in-order strip and a sport ticker.

Pure Python standard library only: the PNG bytes are encoded by hand
(zlib for the IDAT chunk) and every letter comes from the 5x7 bitmap
font table below, so the render is deterministic and needs no network
and no third-party package. Run it twice and the file is byte-identical.

Usage: python3 tools/render.py [output.png]
"""

import os
import struct
import sys
import zlib

W, H = 1024, 1024

PAPER = (246, 241, 227)   # newsprint
INK = (25, 25, 25)        # body ink
RED = (168, 35, 26)       # lead red
BLUE = (29, 78, 137)      # region blue
GOLD = (176, 124, 12)     # masthead rule
GRAY = (107, 107, 107)    # captions
PANEL = (255, 253, 245)   # card paper
LAND = (232, 220, 192)    # map land
SEA = (188, 211, 232)     # map sea
MAPLINE = (138, 122, 90)  # map outline

# 5x7 bitmap font. Each glyph is 7 rows of 5 bits, "1" = ink.
# Uppercase letters, digits and the punctuation used in the copy.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "{": ("00110", "01000", "01000", "11110", "01000", "01000", "00110"),
    "}": ("01100", "00010", "00010", "01111", "00010", "00010", "01100"),
    "\\": ("10000", "01000", "01000", "00100", "00010", "00010", "00001"),
    "^": ("00100", "01010", "10001", "00000", "00000", "00000", "00000"),
    "~": ("00000", "00000", "01001", "10110", "00000", "00000", "00000"),
    "`": ("01000", "00100", "00000", "00000", "00000", "00000", "00000"),
}


def text_width(text, scale):
    """Pixel width of text at a scale (6 units per glyph, 5 glyph + 1 gap)."""
    return len(text) * 6 * scale


def wrap(text, max_chars):
    """Greedy word wrap to lines of at most max_chars characters."""
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= max_chars:
            cur += " " + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg)) * (w * h)

    def _put(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def fill_rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def hline(self, x, y, w, color, thick=1):
        self.fill_rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.fill_rect(x, y, thick, h, color)

    def rect(self, x, y, w, h, color, thick=1):
        self.hline(x, y, w, color, thick)
        self.hline(x, y + h - thick, w, color, thick)
        self.vline(x, y, h, color, thick)
        self.vline(x + w - thick, y, h, color, thick)

    def line(self, x0, y0, x1, y1, color):
        """Bresenham line."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self._put(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def dot(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self._put(xx, yy, color)

    def fill_poly(self, points, color):
        """Even-odd scanline fill for a simple polygon."""
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    x = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
                    xs.append(x)
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                for x in range(int(xs[j]), int(xs[j + 1]) + 1):
                    self._put(x, y, color)

    def polyline(self, points, color):
        for i in range(len(points) - 1):
            self.line(points[i][0], points[i][1],
                      points[i + 1][0], points[i + 1][1], color)
        self.line(points[-1][0], points[-1][1],
                  points[0][0], points[0][1], color)

    def text(self, x, y, s, scale, color, bold=False):
        """Draw text; unknown glyphs become '?'. Returns width in pixels."""
        s = s.upper()
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT["?"])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, color)
                        if bold:
                            self.fill_rect(cx + col * scale + 1,
                                           y + row * scale, scale, scale,
                                           color)
            cx += 6 * scale
        return cx - x

    def text_center(self, cx, y, s, scale, color, bold=False):
        w = text_width(s, scale)
        return self.text(cx - w // 2, y, s, scale, color, bold)


def _chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data +
            struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))


def save_png(path, canvas):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.px[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    blob = (b"\x89PNG\r\n\x1a\n" +
            _chunk(b"IHDR", ihdr) +
            _chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(blob)
    return len(blob)


# ----------------------------------------------------------------------
# The day's stories. Every headline and figure below was checked against
# reporting published on 27 November 2026 (Reuters via SPA, AP, BBC,
# UKMTO, PowerOutage.us, Sky Sports, LiveScore and others) before the
# render. Nothing here is invented.
# ----------------------------------------------------------------------

LEAD_HEAD = "THE GULF IGNITES"
LEAD_SUB = "REFINERY HIT, TWO DEAD IN KUWAIT, MISSILES DOWNED"
LEAD_FACTS = [
    "JAZAN: ARAMCO REFINERY HIT, 1 WORKER DEAD",
    "KUWAIT: DRONES KILL 2 ITALIAN TECHNICIANS",
    "RIYADH: 2 MISSILES AND 2 DRONES DOWNED",
    "BRENT CRUDE NEARS $98 A BARREL",
]
LEAD_BODY = ("SAUDI ARABIA SAID A HOSTILE PROJECTILE STRUCK THE "
             "400,000-BARREL-A-DAY JAZAN REFINERY ON THURSDAY, KILLING "
             "ONE NEPALI WORKER AND HALTING SOME OPERATIONS. THE "
             "COALITION BLAMED THE HOUTHIS AND SAID IT DESTROYED THE "
             "LAUNCH PLATFORM IN HODEIDAH.")

# (region, color, [(headline, deck), ...])
REGIONS = [
    ("MIDDLE EAST", RED, [
        ("KUWAIT: 2 ITALIANS KILLED",
         "Drone attack on military sites; Kuwait blames Iran, Tehran denies it and offers a joint probe."),
        ("RIYADH: MISSILES DOWNED",
         "Air defences destroy 2 ballistic missiles and 2 drones; alert lifted after blasts heard."),
        ("HORMUZ: TANKER STRUCK",
         "Crew safe after hit 18 miles east of Khasab; IRGC claims 2 more tankers hit mines."),
        ("MECCA PACT RATIFIED",
         "Erdogan approves joint defence deal with Pakistan and Saudi Arabia."),
        ("GAZA: 10 KILLED",
         "Israeli strikes kill 10 Palestinians, including senior Hamas official Khaled Abu Nada."),
        ("LEBANON: STRIKES SOUTH",
         "Israeli airstrikes and shelling in the south; drones fly over Beirut."),
        ("GULF OF OMAN: SHIP HIT",
         "US says it 'neutralized' a blockade-runner freighter, CENTCOM says."),
    ]),
    ("EUROPE", BLUE, [
        ("EU SUMMIT: NO DEAL",
         "No budget or EUR 45BN Ukraine loan agreed; 24 states backed it, decision in December."),
        ("GERMANY: BUDGET PASSED",
         "Bundestag approves 2027 budget with about EUR 12BN for Ukraine."),
        ("ECB: ANOTHER RISE LIKELY",
         "Minutes say a rate rise is likely unless the inflation outlook improves."),
        ("SPAIN: CAMPAIGN ENDS",
         "Voters head to the polls as the general election campaign concludes."),
        ("UK MIGRATION DOWN 90%",
         "Net migration lowest since 1997, down more than 90% from its record peak."),
        ("UK CALLS UP RESERVISTS",
         "100,000 reservists told to update their records and join exercises."),
        ("SABOTAGE RISES IN EUROPE",
         "Russian sabotage incidents increase across Europe, a report says."),
    ]),
    ("AMERICAS", (34, 120, 60), [
        ("THANKSGIVING: 1M IN DARK",
         "Storm leaves nearly 1M without power; Macy's parade put off, a first in 100 years."),
        ("TRUMP: PUTIN WELCOME",
         "Trump says he would welcome Putin at the G20 summit in Florida."),
        ("TRUMP TO VISIT PHOENIX",
         "Dec 4 trip for the TSMC Arizona expansion groundbreaking."),
        ("US: HYPERSONIC DEPLOYED",
         "Army fields its first long-range 'Dark Eagle' hypersonic battery."),
    ]),
    ("ASIA-PACIFIC", (120, 60, 120), [
        ("CHINA: DEFENCE PLAN",
         "Five-year plan to expand national defence education through 2030."),
        ("JAPAN: JERA IN AI TALKS",
         "Power giant in talks with Meta and Anthropic on data centres near plants."),
        ("MYANMAR REJECTS ICJ",
         "Min Aung Hlaing refuses some measures after the genocide ruling."),
        ("SEOUL RETURNS DEFECTORS",
         "Six North Koreans found in a drifting fishing boat are sent back."),
        ("KARACHI: 7 DEAD",
         "Building collapse death toll rises to 7; 14 people still missing."),
        ("NZ: COALITION SHORT",
         "Ruling bloc holds 65 of 130 seats, one short of a majority."),
        ("TAIWAN VOTES SATURDAY",
         "Local elections test Lai's DPP ahead of the 2028 race."),
    ]),
    ("AFRICA", (150, 100, 20), [
        ("CONGO: EBOLA 12,000+",
         "Outbreak passes 12,000 cases; 12,021 infections and 5,904 deaths."),
        ("CAIRO: TANKER FIRE",
         "Fuel tanker overturns on the Ring Road; 31 killed, 21 injured."),
        ("NIGER: 13 SOLDIERS KILLED",
         "ISIS attack in the southwest as raids increase."),
        ("SUDAN: UAV SHOT DOWN",
         "Military says it downed a drone in South Kordofan."),
    ]),
    ("MARKETS & SPORT", GOLD, [
        ("BRENT NEARS $98",
         "Crude about $97.71 a barrel; first weekly gain in four weeks."),
        ("NORSE ATLANTIC GROUNDED",
         "Airline suspends all flights and says it will file for bankruptcy."),
        ("FOREST BEAT CHELSEA 3-2",
         "Gibbs-White scores twice in a Premier League thriller."),
        ("BREMEN DRAW 3-3",
         "Werder Bremen fight back against Borussia M'gladbach."),
    ]),
]

# Three columns of region blocks, in reading order.
COLUMNS = [
    [REGIONS[0], REGIONS[4]],   # Middle East + Africa
    [REGIONS[1], REGIONS[2]],   # Europe + Americas
    [REGIONS[3], REGIONS[5]],   # Asia-Pacific + Markets & Sport
]

DAY_ORDER = [
    ("OVERNIGHT", "155 Russian drones at Ukraine; 110 downed"),
    ("EARLY THU", "2 missiles at Riyadh downed"),
    ("THU", "Jazan refinery hit; 1 dead"),
    ("THU", "Kuwait drone attack; 2 dead"),
    ("THU EVE", "980,000 in the dark in the US"),
    ("FRI", "EU summit ends with no deal"),
    ("FRI", "Brent $97.71, first weekly gain"),
]

TICKER = ("FOREST 3-2 CHELSEA | BREMEN 3-3 GLADBACH | "
          "VENEZIA 0-0 BOLOGNA | BREST 1-0 PARIS")

FOOTER = ("ALL STORIES REPORTED 27 NOVEMBER 2026 | SOURCES: REUTERS, AP, "
          "BBC, SPA, UKMTO, POWEROUTAGE.US")


def draw_masthead(c):
    c.hline(24, 16, 976, INK, 2)
    c.text_center(512, 24, "THE WORLD IN ONE DAY", 5, INK, bold=True)
    c.text_center(512, 66, "FRIDAY 27 NOVEMBER 2026", 2, RED, bold=True)
    c.text_center(512, 86, "34 STORIES | 6 REGIONS", 2, INK)
    c.hline(24, 106, 976, GOLD, 3)
    c.hline(24, 112, 976, INK, 1)


def draw_lead(c):
    # Headline and facts, left of the map.
    c.fill_rect(24, 124, 150, 22, RED)
    c.text(34, 129, "LEAD", 2, PANEL, bold=True)
    c.text(186, 129, "MIDDLE EAST", 2, RED, bold=True)
    c.text(24, 152, LEAD_HEAD, 5, INK, bold=True)
    c.text(24, 196, LEAD_SUB, 2, RED, bold=True)
    y = 222
    for fact in LEAD_FACTS:
        c.text(24, y, fact, 2, INK, bold=True)
        y += 16
    body_lines = wrap(LEAD_BODY, 100)
    y += 2
    for line in body_lines:
        c.text(24, y, line, 1, GRAY)
        y += 9

    # Schematic map of the Gulf, right of the lead.
    mx, my, mw, mh = 656, 124, 344, 206
    c.fill_rect(mx, my, mw, mh, PANEL)
    c.rect(mx, my, mw, mh, INK, 2)
    c.text(mx + 12, my + 8, "THE GULF, 26-27 NOV", 1, INK, bold=True)
    c.hline(mx + 12, my + 20, mw - 24, GRAY, 1)
    # Sea shapes.
    c.fill_poly([(668, 210), (678, 250), (686, 300), (672, 318),
                 (662, 280), (660, 230)], SEA)                    # Red Sea
    c.fill_poly([(872, 168), (920, 172), (958, 196), (936, 208),
                 (890, 198)], SEA)                                 # Persian Gulf
    # Arabian Peninsula, rough outline.
    peninsula = [(700, 176), (760, 164), (830, 172), (898, 198),
                 (946, 246), (938, 296), (884, 318), (806, 306),
                 (736, 284), (694, 238), (682, 196)]
    c.fill_poly(peninsula, LAND)
    c.polyline(peninsula, MAPLINE)
    spots = [
        ("JAZAN", 742, 288, "L"),
        ("HODEIDAH", 712, 268, "L"),
        ("RIYADH", 828, 238, "R"),
        ("KUWAIT", 902, 188, "R"),
        ("HORMUZ", 946, 222, "L"),
    ]
    for name, x, y, side in spots:
        c.dot(x, y, 4, RED)
        c.dot(x, y, 2, PANEL)
        if side == "L":
            c.text(x + 9, y - 3, name, 1, INK, bold=True)
        else:
            c.text(x - 9 - text_width(name, 1), y - 3, name, 1, INK,
                   bold=True)
    c.text(mx + 12, my + mh - 16,
           "RED DOTS: WHERE THE DAY'S NEWS HAPPENED", 1, GRAY)


def draw_region_block(c, x, y, width, name, color, stories):
    """Draw one region block; return the y just below it."""
    c.fill_rect(x, y, width, 24, color)
    c.text(x + 10, y + 5, name, 2, PANEL, bold=True)
    y += 30
    for head, deck in stories:
        head_lines = wrap(head, width // 12)
        for line in head_lines:
            c.text(x, y, line, 2, INK, bold=True)
            y += 15
        deck_lines = wrap(deck, width // 6)
        for line in deck_lines[:2]:
            c.text(x, y, line, 1, GRAY)
            y += 9
        y += 8
    return y


def draw_columns(c):
    col_x = [24, 356, 688]
    col_w = 312
    top = 344
    bottom = 868
    for i, blocks in enumerate(COLUMNS):
        x = col_x[i]
        y = top
        for name, color, stories in blocks:
            y = draw_region_block(c, x, y, col_w, name, color, stories)
            y += 10
        # Thin rule down the right side of each column but the last.
        if i < 2:
            c.vline(x + col_w + 10, top, bottom - top, GRAY, 1)
    c.hline(24, bottom, 976, INK, 2)


def draw_day_order(c):
    y = 880
    c.text(24, y, "THE DAY, IN ORDER", 2, INK, bold=True)
    c.hline(24, y + 16, 976, GRAY, 1)
    cell_w = 976 // len(DAY_ORDER)
    for i, (when, what) in enumerate(DAY_ORDER):
        x = 24 + i * cell_w + 4
        c.text(x, y + 22, when, 1, RED, bold=True)
        lines = wrap(what, (cell_w - 10) // 6)
        yy = y + 32
        for line in lines[:3]:
            c.text(x, yy, line, 1, INK)
            yy += 9
        if i:
            c.vline(24 + i * cell_w, y + 22, 44, GRAY, 1)


def draw_ticker(c):
    c.fill_rect(24, 956, 976, 38, RED)
    c.text_center(512, 966, TICKER, 2, PANEL, bold=True)
    c.text_center(512, 1002, FOOTER, 1, GRAY)


def render():
    c = Canvas(W, H, PAPER)
    draw_masthead(c)
    draw_lead(c)
    draw_columns(c)
    draw_day_order(c)
    draw_ticker(c)
    return c


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "entry.png"
    canvas = render()
    size = save_png(out, canvas)
    print("wrote %s (%d bytes)" % (out, size))


if __name__ == "__main__":
    main()
