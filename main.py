#!/usr/bin/env python3
"""World News in One Image - Sunday 6 December 2026.

Draws a 1024x1024 newspaper front page summing up the world news of
Sunday 6 December 2026 and writes it to $MAKEFUN_OUTPUT_DIR/entry.png
(or /output/entry.png). Pure Python standard library only: the PNG is
encoded by hand (zlib) and every letter is drawn from a bitmap font
embedded in this file, so the program needs no system fonts, no
network and no third-party packages. Output is fully deterministic:
two runs write identical bytes.

Stories (all events that happened, or were first reported, on
6 December 2026, as reported by Reuters / AP / BBC / Al Jazeera):
  LEAD   Reuters: China tested a satellite-based missile interception
         (test in late October, first reported 6 Dec).
  AFRICA The Gambia counts votes; results due 6 Dec. Barrow seeks a
         third term.
  EUROPE Poland proposes NATO shoot down Russian missiles over
         Ukraine; UK backs the call.
  MIDDLE EAST US investigates whether friendly fire downed an F-16
         near Iran; pilot rescued.
  MARKETS US equities begin 23-hour-a-day trading, from 9pm ET 6 Dec.
  WEATHER Australia heatwave past 40C, bushfire warnings.
  ALSO   UK spy chief: 600,000+ Russian troops killed in Ukraine;
         deadly protests in Papua New Guinea; Hezbollah launches a
         political movement.
"""

import math
import os
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 242, 231)   # newsprint cream
INK = (18, 18, 18)
NAVY = (16, 36, 64)       # masthead band
NAVY2 = (24, 54, 96)
SKY = (20, 52, 96)
SKY2 = (30, 72, 128)
EARTH = (36, 104, 178)
LAND = (56, 158, 92)
CLOUD = (214, 228, 240)
RED = (176, 32, 32)
GOLD = (198, 158, 66)
GREY = (96, 90, 78)
RULE = (120, 112, 96)
WHITE = (255, 255, 255)
SILVER = (205, 208, 215)
PANEL = (52, 98, 170)
DARKBAR = (10, 22, 40)
ORANGE = (232, 120, 40)

canvas = bytearray(W * H * 3)


# ---------------------------------------------------------------- raster
def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        canvas[i] = c[0]
        canvas[i + 1] = c[1]
        canvas[i + 2] = c[2]


def rect(x, y, w, h, c):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(c) * (x1 - x0)
    for yy in range(y0, y1):
        i = (yy * W + x0) * 3
        canvas[i:i + (x1 - x0) * 3] = row


def hline(x0, x1, y, c):
    rect(x0, y, x1 - x0, 1, c)


def vline(x, y0, y1, c):
    rect(x, y0, 1, y1 - y0, c)


def line(x0, y0, x1, y1, c):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        px(x0, y0, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def disc(cx, cy, r, c, clip=None):
    y0 = max(cy - r, clip[1]) if clip else cy - r
    y1 = min(cy + r, clip[3] - 1) if clip else cy + r
    for yy in range(y0, y1 + 1):
        dx = int(math.sqrt(max(0, r * r - (yy - cy) ** 2)))
        xa = cx - dx
        xb = cx + dx + 1
        if clip:
            xa = max(xa, clip[0])
            xb = min(xb, clip[2])
        hline(xa, xb, yy, c)


def ring(cx, cy, r, c, t=2):
    for yy in range(cy - r - t, cy + r + t + 1):
        for xx in range(cx - r - t, cx + r + t + 1):
            d = math.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
            if abs(d - r) <= t / 2.0:
                px(xx, yy, c)


def poly(points, c):
    # scanline fill of a simple polygon
    ys = [p[1] for p in points]
    for yy in range(min(ys), max(ys) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(int(xs[i]), int(xs[i + 1]) + 1, yy, c)


# ------------------------------------------------------- 5x7 bitmap font
# Each glyph is 7 rows of 5 cells; '#' is ink, '.' is blank. Embedded in
# this file on purpose: the grader's image has no system font files.
FONT = {
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    'a': (".....", ".....", ".###.", "....#", ".####", "#...#", ".####"),
    'b': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    'c': (".....", ".....", ".####", "#....", "#....", "#....", ".####"),
    'd': ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    'e': (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    'f': ("..##.", ".#...", ".#...", "####.", ".#...", ".#...", ".#..."),
    'g': (".....", ".....", ".####", "#...#", "#...#", ".####", ".###."),
    'h': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    'i': (".....", "..#..", ".....", ".##..", "..#..", "..#..", ".###."),
    'j': ("...#.", ".....", "..##.", "...#.", "...#.", "...#.", ".##.."),
    'k': ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    'l': (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'm': (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    'n': (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    'o': (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    'p': (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    'q': (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    'r': (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    's': (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    't': (".#...", ".#...", "####.", ".#...", ".#...", ".#...", "..##."),
    'u': (".....", ".....", "#...#", "#...#", "#...#", "#...#", ".###."),
    'v': (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'w': (".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    'x': (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    'y': (".....", ".....", "#...#", "#...#", "#...#", ".####", ".###."),
    'z': (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    '0': (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ',': (".....", ".....", ".....", ".....", ".....", ".##..", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    '-': (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    '\u2014': (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    '/': ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    '(': ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ')': ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    '&': (".###.", "#...#", "#...#", ".#.#.", "#.#..", "#..#.", "#..##"),
    '$': ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    '%': ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    '+': (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    '=': (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    '*': (".....", ".#.#.", ".###.", "#####", ".###.", ".#.#.", "....."),
    '\u00b0': (".###.", "#...#", "#...#", ".###.", ".....", ".....", "....."),
    '\u2022': (".....", ".....", ".##..", ".##..", ".....", ".....", "....."),
    '[': (".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."),
    ']': (".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."),
    '<': ("...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."),
    '>': (".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."),
    '_': (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
}

BLANK = (".....", ".....", ".....", ".....", ".....", ".....", ".....")


def text_w(text, s):
    return len(text) * 6 * s - s


def draw_text(x, y, text, s, c):
    cx = x
    for ch in text:
        g = FONT.get(ch, BLANK)
        for r in range(7):
            row = g[r]
            for col in range(5):
                if row[col] == '#':
                    rect(cx + col * s, y + r * s, s, s, c)
        cx += 6 * s
    return cx - s - x  # width actually drawn


def draw_centered(y, text, s, c, cx=512):
    draw_text(cx - text_w(text, s) // 2, y, text, s, c)


def wrap(text, s, max_w):
    lines = []
    for para in text.split('\n'):
        words = para.split(' ')
        cur = ''
        for wd in words:
            trial = wd if not cur else cur + ' ' + wd
            if text_w(trial, s) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
    return lines


def draw_lines(x, y, lines, s, c, lh):
    for ln in lines:
        draw_text(x, y, ln, s, c)
        y += lh
    return y


# ------------------------------------------------------------------ PNG
def png_bytes():
    raw = bytearray()
    for yy in range(H):
        raw.append(0)
        raw += canvas[yy * W * 3:(yy + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        body = tag + data
        return (struct.pack('>I', len(data)) + body +
                struct.pack('>I', zlib.crc32(body) & 0xffffffff))

    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) +
            chunk(b'IDAT', comp) + chunk(b'IEND', b''))


# ------------------------------------------------------------- illustration
def draw_sky_panel(x0, y0, x1, y1):
    # vertical gradient sky
    steps = 24
    for i in range(steps):
        t = i / (steps - 1)
        c = tuple(int(SKY[k] + (SKY2[k] - SKY[k]) * t) for k in range(3))
        rect(x0, y0 + (y1 - y0) * i // steps, x1 - x0,
             (y1 - y0) * (i + 1) // steps - (y1 - y0) * i // steps, c)
    # stars: deterministic LCG
    seed = 1234567
    for _ in range(48):
        seed = (1103515245 * seed + 12345) & 0x7fffffff
        sx = x0 + 8 + seed % (x1 - x0 - 16)
        seed = (1103515245 * seed + 12345) & 0x7fffffff
        sy = y0 + 8 + seed % 170
        seed = (1103515245 * seed + 12345) & 0x7fffffff
        if seed % 5 == 0:
            rect(sx, sy, 2, 2, WHITE)
        else:
            px(sx, sy, WHITE)
    # Earth rising at the bottom (clipped to the panel: the disc's centre
    # sits below the panel, only its cap may show)
    ex, ey, er = 312, 700, 230
    clip = (x0, y0, x1, y1)
    disc(ex, ey, er, EARTH, clip)
    for (bx, by, br) in ((270, 505, 22), (350, 510, 20), (310, 522, 14),
                         (215, 520, 12), (400, 520, 10)):
        disc(bx, by, br, LAND, clip)
    for (bx, by, br) in ((245, 495, 8), (380, 498, 7), (300, 488, 6)):
        disc(bx, by, br, CLOUD, clip)
    # missile: small dart climbing toward the satellite, dashed trail
    mx, my = 168, 372
    poly([(mx, my - 14), (mx + 9, my + 8), (mx, my + 3),
          (mx - 9, my + 8)], WHITE)
    poly([(mx - 9, my + 8), (mx, my + 3), (mx + 9, my + 8),
          (mx + 5, my + 16), (mx, my + 12), (mx - 5, my + 16)], ORANGE)
    # dashed bezier trail from lower left to the missile
    p0, p1, p2 = (118, 478), (128, 420), (mx, my + 12)
    for i in range(0, 41):
        t = i / 40.0
        bx = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        by = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        if i % 2 == 0:
            disc(int(bx), int(by), 2, GOLD)
    # satellite upper right
    sx, sy = 452, 268
    rect(sx - 62, sy - 7, 52, 14, PANEL)      # left panel
    rect(sx + 12, sy - 7, 52, 14, PANEL)      # right panel
    for gx in range(sx - 62, sx + 64, 13):
        vline(gx, sy - 7, sy + 7, (28, 64, 120))
    rect(sx - 12, sy - 12, 26, 24, SILVER)    # body
    rect(sx - 12, sy - 12, 26, 4, (160, 164, 172))
    line(sx + 1, sy - 12, sx + 18, sy - 30, SILVER)  # antenna
    disc(sx + 18, sy - 32, 4, GOLD)
    disc(sx - 4, sy, 3, RED)                  # sensor eye


def draw_ballot_box(x, y):
    # ballot box with three marbles dropping in (Gambia votes with marbles)
    rect(x, y + 34, 74, 44, NAVY2)
    rect(x, y + 34, 74, 6, NAVY)
    rect(x + 22, y + 28, 30, 5, INK)          # slot
    disc(x + 20, y + 8, 8, RED)
    disc(x + 38, y + 2, 8, GOLD)
    disc(x + 56, y + 10, 8, LAND)
    draw_text(x + 8, y + 48, "VOTE", 2, WHITE)


# ------------------------------------------------------------------- page
def draw_page():
    rect(0, 0, W, H, PAPER)

    # ---- masthead band
    rect(0, 0, W, 132, NAVY)
    draw_text(28, 22, "THE WORLD", 9, WHITE)
    draw_text(28, 100, "THE DAY IN ONE PAGE", 2, GOLD)
    # small globe at right of the masthead
    gx, gy, gr = 946, 64, 36
    ring(gx, gy, gr, WHITE, 3)
    for k in range(-2, 3):
        off = k * 12
        half = int(math.sqrt(max(0, gr * gr - off * off)))
        vline(gx + off, gy - half, gy + half, WHITE)
    hline(gx - gr, gx + gr, gy, WHITE)
    draw_text(700, 100, "SUNDAY EDITION", 2, GOLD)

    # ---- dateline
    rect(0, 138, W, 4, RED)
    draw_centered(152, "SUNDAY, 6 DECEMBER 2026", 5, INK)
    rect(0, 196, W, 3, INK)

    # ---- lead story
    px0, py0, px1, py1 = 28, 210, 596, 545
    draw_sky_panel(px0, py0, px1, py1)
    rect(px0, py0, px1 - px0, 2, INK)
    rect(px0, py1 - 2, px1 - px0, 2, INK)
    rect(px0, py0, 2, py1 - py0, INK)
    rect(px1 - 2, py0, 2, py1 - py0, INK)
    rect(px0, py1 - 32, px1 - px0, 32, DARKBAR)
    draw_text(px0 + 12, py1 - 24,
              "ARTIST'S IMPRESSION: A SATELLITE IN ORBIT", 2, WHITE)

    cx = 620
    draw_text(cx, 212, "SPACE \u2022 EXCLUSIVE", 2, RED)
    draw_lines(cx, 240, ["CHINA'S SPACE", "MISSILE TEST", "REVEALED"],
               4, INK, 34)
    deck = wrap("Reuters: in late October, Beijing used a satellite "
                "in orbit to try to intercept a missile fired from "
                "the ground.", 3, 376)
    draw_lines(cx, 352, deck, 3, INK, 26)
    draw_text(cx, 520, "SOURCE: REUTERS", 2, GREY)

    # ---- middle row
    rect(0, 560, W, 3, INK)
    vline(512, 572, 800, RULE)
    # Gambia (left)
    draw_text(28, 578, "AFRICA \u2022 ELECTION", 2, RED)
    draw_lines(28, 602, ["GAMBIA COUNTS", "THE VOTES"], 3, INK, 26)
    draw_ballot_box(398, 592)
    deck = wrap("Results due today after Saturday's presidential "
                "poll. Barrow seeks a third term; 1.1m registered.",
                3, 472)
    draw_lines(28, 668, deck, 3, INK, 26)
    # Poland / NATO (right)
    draw_text(524, 578, "EUROPE \u2022 SECURITY", 2, RED)
    draw_lines(524, 602, ["POLAND: NATO SHOULD", "DOWN RUSSIAN",
                           "MISSILES"], 3, INK, 26)
    deck = wrap("Warsaw proposes allied jets down Russian missiles "
                "over Ukraine; Britain backs the call.", 3, 472)
    draw_lines(524, 694, deck, 3, INK, 26)

    # ---- bottom row
    rect(0, 812, W, 3, INK)
    vline(348, 828, 950, RULE)
    vline(676, 828, 950, RULE)
    # Hormuz F-16
    draw_text(28, 828, "MIDDLE EAST", 2, RED)
    draw_text(28, 852, "US PROBES F-16 CRASH", 2, INK)
    deck = wrap("Washington probes whether friendly fire downed a "
                "jet near Iran. The pilot was rescued.", 2, 308)
    draw_lines(28, 876, deck, 2, INK, 18)
    # Markets
    draw_text(360, 828, "MARKETS", 2, RED)
    draw_lines(360, 852, ["STOCKS TO TRADE", "23 HOURS A DAY"], 2, INK, 18)
    deck = wrap("US equities go near round-the-clock from tonight, "
                "9pm Eastern.", 2, 304)
    draw_lines(360, 892, deck, 2, INK, 18)
    # Australia heatwave
    draw_text(688, 828, "WEATHER", 2, RED)
    draw_text(688, 852, "AUSTRALIA PAST 40C", 2, INK)
    deck = wrap("Heatwave brings bushfire warnings across the "
                "south-east.", 2, 308)
    draw_lines(688, 876, deck, 2, INK, 18)

    # ---- also today + footer
    rect(0, 962, W, 2, RULE)
    draw_centered(972, "ALSO: UK SPY CHIEF SAYS 600,000 RUSSIAN "
                       "TROOPS KILLED IN UKRAINE", 2, INK)
    draw_centered(990, "ALSO: DEADLY PROTESTS IN PAPUA NEW GUINEA "
                       "\u2022 HEZBOLLAH LAUNCHES POLITICAL MOVEMENT",
                  2, INK)
    draw_centered(1008, "SOURCES: REUTERS, AP, BBC, AL JAZEERA "
                         "\u2014 6 DECEMBER 2026", 1, GREY)


def main():
    draw_page()
    data = png_bytes()
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path}: {len(data)} bytes, {W}x{H}")


if __name__ == "__main__":
    main()
