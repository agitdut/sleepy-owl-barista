#!/usr/bin/env python3
"""Brewed to Perfection: a sleepy owl barista's first latte art.

One cozy storybook picture, drawn procedurally with the standard library
only: a tiny ruffled owl in a cafe apron, one eye half-shut, pouring
steamed milk into an oversized ceramic mug whose foam heart came out
hilariously crooked. Rendered at 2x and box-downsampled for soft edges;
fully deterministic, writes /output/entry.png (1024x1024).
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
CW, CH = W * SS, H * SS


def C(hexs):
    return tuple(int(hexs[i:i + 2], 16) for i in (0, 2, 4))


# warm morning palette
CREAM = C("f7e8cf")
WALL = C("f3ddba")
WALL_D = C("e8c99b")
WOOD = C("9a6238")
WOOD_D = C("7a4a28")
WOOD_L = C("b57f4c")
INK = C("4a3220")
OWL = C("a9744f")
OWL_D = C("7d5233")
OWL_L = C("c08d5f")
BELLY = C("f6e3c2")
FACE = C("f9ecd2")
APRON = C("7fa08a")
APRON_D = C("5f826c")
TERRA = C("c96f4a")
MUG = C("b8513c")
MUG_D = C("96402e")
MUG_L = C("d1715a")
COFFEE = C("6b3f22")
FOAM = C("fff6e3")
MILK = C("fffdf6")
STEEL = C("c9ccd2")
STEEL_D = C("9aa0a8")
PINK = C("f0a58e")
GOLD = C("e9b558")
SAGE = C("9db89a")
SKY = C("f9d9a8")


class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CH * 3)

    def _span(self, y, x0, x1, col):
        if y < 0 or y >= CH:
            return
        x0 = max(0, x0)
        x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        i = (y * CW + x0) * 3
        n = (x1 - x0 + 1) * 3
        self.px[i:i + n] = bytes(col) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, col):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, int(x * SS), int((x + w) * SS) - 1, col)

    def ellipse(self, cx, cy, rx, ry, col, rot=0.0):
        # scanline fill of a (possibly rotated) ellipse
        cr, sr = math.cos(rot), math.sin(rot)
        ext = math.sqrt((rx * cr) ** 2 + (ry * sr) ** 2)
        exty = math.sqrt((rx * sr) ** 2 + (ry * cr) ** 2)
        for yy in range(int((cy - exty) * SS), int((cy + exty) * SS) + 1):
            dy = (yy + 0.5) / SS - cy
            # solve quadratic for x extent on this row
            a = (cr / rx) ** 2 + (sr / ry) ** 2
            b = 2 * dy * (cr * sr / rx ** 2 - sr * cr / ry ** 2)
            cc = (sr * dy / rx) ** 2 + (cr * dy / ry) ** 2 - 1
            disc = b * b - 4 * a * cc
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            x0 = cx + (-b - sq) / (2 * a)
            x1 = cx + (-b + sq) / (2 * a)
            self._span(yy, int(x0 * SS), int(x1 * SS), col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def poly(self, pts, col):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i]), int(nodes[i + 1]), col)

    def line(self, x0, y0, x1, y1, w, col):
        # capsule: distance-to-segment test inside the bounding box
        r = w / 2
        for yy in range(int((min(y0, y1) - r) * SS), int((max(y0, y1) + r) * SS) + 1):
            py = (yy + 0.5) / SS
            # x range where distance <= r, via coarse scan of candidate span
            lo = int((min(x0, x1) - r) * SS)
            hi = int((max(x0, x1) + r) * SS)
            dx, dy = x1 - x0, y1 - y0
            ll = dx * dx + dy * dy or 1.0
            run = None
            for xx in range(lo, hi + 2):
                px = (xx + 0.5) / SS
                t = max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / ll))
                d2 = (px - (x0 + t * dx)) ** 2 + (py - (y0 + t * dy)) ** 2
                inside = d2 <= r * r
                if inside and run is None:
                    run = xx
                elif not inside and run is not None:
                    self._span(yy, run, xx - 1, col)
                    run = None

    def curve(self, pts, w, col):
        # polyline through Catmull-Rom sampled points, tapering optional
        ext = [pts[0]] + list(pts) + [pts[-1]]
        prev = None
        for i in range(len(ext) - 3):
            p0, p1, p2, p3 = ext[i:i + 4]
            for s in range(24):
                t = s / 24
                t2, t3 = t * t, t * t * t
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                           (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                           (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                           (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                           (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
                if prev is not None:
                    self.line(prev[0], prev[1], x, y, w, col)
                prev = (x, y)

    def outline_ellipse(self, cx, cy, rx, ry, w, col, rot=0.0):
        steps = 90
        cr, sr = math.cos(rot), math.sin(rot)
        prev = None
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            p = (cx + ex * cr - ey * sr, cy + ex * sr + ey * cr)
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], w, col)
            prev = p


def heart_points(cx, cy, s, squash=1.0, rot=0.0, skew=0.0):
    """Classic parametric heart, optionally squashed/skewed for the gag."""
    pts = []
    cr, sr = math.cos(rot), math.sin(rot)
    for i in range(72):
        t = 2 * math.pi * i / 72
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        x = x * s + skew * y * s
        y = -y * s * squash
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return pts


def background(cv):
    # wall gradient
    for y in range(H):
        t = y / H
        col = tuple(int(WALL[i] + (WALL_D[i] - WALL[i]) * t) for i in range(3))
        cv.rect(0, y, W, 1, col)
    # arched dawn window, left (sampled arch so it reads round, not faceted)
    def arch(cx, top, half_w, bottom):
        pts = [(cx - half_w, bottom), (cx - half_w, top + half_w)]
        for i in range(17):
            a = math.pi - math.pi * i / 16
            pts.append((cx + half_w * math.cos(a),
                        top + half_w - half_w * math.sin(a)))
        pts.append((cx + half_w, bottom))
        return pts
    cv.poly(arch(230, 92, 162, 562), WOOD_D)
    cv.poly(arch(230, 112, 140, 545), SKY)
    cv.circle(300, 250, 46, GOLD)                      # rising sun
    cv.ellipse(215, 512, 118, 40, C("e8b07e"))          # rooftops / hills
    cv.ellipse(305, 528, 64, 28, C("d99a68"))
    cv.rect(223, 118, 14, 427, WOOD_D)                  # mullions
    cv.rect(90, 330, 280, 13, WOOD_D)
    # hanging lamps
    for lx, ly in ((560, 120), (800, 92)):
        cv.line(lx, 0, lx, ly, 6, INK)
        cv.poly([(lx - 52, ly + 58), (lx + 52, ly + 58), (lx + 24, ly),
                 (lx - 24, ly)], TERRA)
        cv.circle(lx, ly + 66, 17, C("ffe6ae"))
        cv.ellipse(lx, ly + 120, 90, 42, C("f6dcae"))
    # shelf with cups, right, kept quiet
    cv.rect(700, 300, 280, 16, WOOD)
    for i, col in enumerate((SAGE, TERRA, GOLD)):
        x = 730 + i * 86
        cv.poly([(x, 300), (x + 8, 258), (x + 54, 258), (x + 62, 300)], col)
        cv.ellipse(x + 31, 258, 23, 7, CREAM)
    # bunting across the top
    cols = (TERRA, GOLD, SAGE, C("d98a68"))
    for i in range(9):
        x = 430 + i * 66
        y = 44 + 26 * math.sin(i / 8 * math.pi)
        cv.poly([(x, y), (x + 44, y + 4), (x + 22, y + 52)], cols[i % 4])
    # counter
    cv.rect(0, 800, W, 224, WOOD)
    cv.rect(0, 800, W, 26, WOOD_L)
    for i in range(6):
        cv.line(40 + i * 170, 880, 150 + i * 170, 880, 7, WOOD_D)
        cv.line(90 + i * 170, 950, 210 + i * 170, 950, 7, WOOD_D)


def mug_and_latte(cv):
    # saucer + giant ceramic mug, foreground right
    cv.ellipse(700, 928, 265, 42, C("e8dcc4"))
    cv.ellipse(700, 918, 225, 34, CREAM)
    # handle behind body
    cv.outline_ellipse(925, 770, 62, 92, 34, MUG_D)
    cv.outline_ellipse(925, 770, 62, 92, 20, MUG)
    # body: tapered, rounded bottom
    cv.poly([(492, 640), (908, 640), (888, 855), (845, 912), (560, 912),
             (518, 858)], MUG)
    cv.poly([(492, 640), (585, 640), (575, 912), (560, 912), (518, 858)],
            MUG_L)
    cv.poly([(838, 640), (908, 640), (888, 855), (845, 912), (820, 912)],
            MUG_D)
    # cream stripe + dots on the mug
    cv.poly([(518, 838), (882, 838), (876, 872), (524, 872)], CREAM)
    for x in (600, 700, 800):
        cv.circle(x, 772, 17, CREAM)
    # coffee surface (perspective ellipse)
    cv.ellipse(700, 640, 208, 62, MUG_D)
    cv.ellipse(700, 636, 192, 54, COFFEE)
    cv.ellipse(700, 634, 178, 48, C("7d4c28"))
    # THE crooked heart: readable heart first, gag second -- one fat lobe,
    # one stunted lobe, whole thing leaning, point dragging a smear
    cv.poly(heart_points(665, 618, 6.1, squash=0.62, rot=-0.14, skew=0.20),
            FOAM)
    # carve the heart's cleft back in with coffee so it reads as a heart
    cv.ellipse(688, 580, 20, 12, C("7d4c28"), rot=-0.14)
    cv.ellipse(796, 606, 34, 15, FOAM, rot=0.55)        # the failed little lobe
    cv.curve([(726, 656), (776, 668), (818, 660)], 14, FOAM)  # smear tail
    cv.circle(836, 654, 9, FOAM)                        # escaped droplet
    cv.circle(574, 612, 7, FOAM)
    # thin coffee swirl line so the foam shape pops off the surface
    cv.curve([(548, 648), (620, 672), (740, 674), (838, 640)], 6,
             C("8a5a30"))
    # steam curls
    for x, ph in ((762, 2), (852, 4)):
        pts = [(x + 22 * math.sin(ph + i * 1.15), 585 - i * 42)
               for i in range(5)]
        cv.curve(pts, 11, C("fff3da"))


def pitcher_and_stream(cv):
    # milk stream first: it must fall FROM the spout lip into the foam heart
    cv.curve([(636, 522), (652, 578), (676, 620), (688, 642)], 16, MILK)
    cv.curve([(636, 522), (652, 578), (676, 620), (688, 642)], 7,
             C("ffffff"))
    for x, y, r in ((648, 566, 6), (706, 600, 6), (660, 626, 5)):
        cv.circle(x, y, r, MILK)
    # steel pitcher tipped hard toward the mug: rim high on the left,
    # spout pinched down at lower-right where the stream leaves it
    cv.poly([(498, 372), (636, 402), (668, 500), (640, 532), (560, 540),
             (500, 492)], STEEL)
    cv.poly([(498, 372), (552, 382), (540, 534), (560, 540), (500, 492)],
            C("dde0e5"))
    cv.poly([(600, 392), (636, 402), (668, 500), (640, 532), (606, 536)],
            STEEL_D)
    cv.poly([(640, 500), (676, 516), (640, 534)], STEEL_D)   # spout beak
    cv.ellipse(568, 386, 74, 25, STEEL_D, rot=0.20)     # rim
    cv.ellipse(570, 384, 62, 19, MILK, rot=0.20)        # milk surface
    # handle arc up on the left, where the wing grips it
    cv.curve([(502, 404), (448, 430), (452, 492), (504, 500)], 17, STEEL_D)


def owl(cv):
    cx = 330
    # feet on the counter
    for fx in (262, 392):
        for toe in (-26, 0, 26):
            cv.line(fx, 812, fx + toe, 838, 15, GOLD)
    # tail feathers peeking left
    cv.poly([(196, 690), (128, 770), (196, 790)], OWL_D)
    cv.poly([(200, 640), (140, 700), (205, 730)], OWL)
    # round body + head, one plump silhouette
    cv.ellipse(cx, 600, 172, 222, OWL)
    cv.ellipse(cx, 452, 152, 140, OWL)
    cv.ellipse(cx - 66, 560, 62, 150, OWL_L)
    # ruffled feather tufts, bases ON the head ellipse so they stay attached
    for ang, ln in ((-2.75, 44), (-2.35, 62), (-1.95, 40), (-1.55, 58),
                    (-1.15, 42), (-0.78, 60), (-0.40, 44)):
        bx = cx + 146 * math.cos(ang)
        by = 452 + 134 * math.sin(ang)
        tx = cx + (146 + ln) * math.cos(ang + 0.22)
        ty = 452 + (134 + ln) * math.sin(ang + 0.22)
        px, py = -math.sin(ang) * 26, math.cos(ang) * 26
        cv.poly([(bx - px, by - py), (tx, ty), (bx + px, by + py)], OWL_D)
    # face disc
    cv.ellipse(cx, 456, 128, 116, FACE)
    cv.ellipse(cx - 58, 448, 66, 74, C("fdf3dd"))
    cv.ellipse(cx + 60, 448, 66, 74, C("fdf3dd"))
    # belly
    cv.ellipse(cx, 678, 118, 138, BELLY)
    for i, (dx, dy) in enumerate(((-52, -60), (8, -78), (58, -48),
                                  (-30, -6), (36, -14), (-58, 44),
                                  (4, 30), (60, 48))):
        cv.ellipse(cx + dx, 678 + dy, 15, 9, C("e5c99c"))
    # apron: soft trapezoid bib + skirt, straps tucked behind the cheeks
    cv.line(cx - 82, 560, cx - 118, 486, 18, APRON_D)   # neck straps
    cv.line(cx + 82, 560, cx + 118, 486, 18, APRON_D)
    cv.poly([(cx - 92, 552), (cx + 92, 552), (cx + 118, 700),
             (cx + 124, 812), (cx - 124, 812), (cx - 118, 700)], APRON)
    cv.poly([(cx - 92, 552), (cx - 38, 552), (cx - 52, 812),
             (cx - 124, 812), (cx - 118, 700)], C("8fb29c"))
    cv.poly([(cx - 122, 648), (cx + 122, 648), (cx + 124, 674),
             (cx - 124, 674)], APRON_D)                 # waist tie band
    cv.poly([(cx - 58, 706), (cx + 58, 706), (cx + 46, 788),
             (cx - 46, 788)], APRON_D)                  # pocket
    cv.poly(heart_points(cx, 742, 1.15, squash=0.95), CREAM)  # stitched heart
    # left wing tucked at the side, right wing up gripping the pitcher handle
    cv.ellipse(cx - 156, 656, 38, 102, OWL_D, rot=0.30)
    cv.ellipse(cx - 162, 650, 23, 78, OWL, rot=0.30)
    for i in range(3):                                   # feather grooves
        cv.curve([(cx - 172 + i * 16, 592), (cx - 184 + i * 16, 664),
                  (cx - 166 + i * 14, 726)], 6, OWL_D)
    cv.curve([(cx + 128, 606), (cx + 168, 532), (cx + 150, 472)], 58, OWL)
    cv.curve([(cx + 128, 606), (cx + 168, 532), (cx + 150, 472)], 36, OWL_L)
    for i in range(3):                                   # wing-tip feathers
        cv.line(cx + 138 + i * 14, 466, cx + 126 + i * 20, 430, 14, OWL_D)
    # eyes: left half-shut and drowsy, right wide, watching the pour
    cv.circle(cx - 62, 446, 34, C("ffffff"))
    cv.circle(cx + 64, 446, 36, C("ffffff"))
    cv.circle(cx - 56, 456, 17, INK)
    cv.circle(cx + 76, 452, 18, INK)
    cv.circle(cx - 50, 449, 6, C("ffffff"))
    cv.circle(cx + 83, 444, 7, C("ffffff"))
    # heavy lid over the left eye: sampled arc cap, not a polygon wedge
    lid = []
    for i in range(15):
        a = math.pi + math.pi * i / 14
        lid.append((cx - 62 + 38 * math.cos(a), 450 + 40 * math.sin(a)))
    lid += [(cx - 30, 456), (cx - 62, 466), (cx - 94, 456)]
    cv.poly(lid, OWL_L)
    cv.curve([(cx - 98, 448), (cx - 62, 466), (cx - 26, 448)], 9, INK)
    for dx in (-84, -62, -40):
        cv.line(cx + dx, 454, cx + dx - 6, 470, 7, INK)
    # raised worried brow over the wide eye
    cv.curve([(cx + 30, 398), (cx + 66, 384), (cx + 100, 396)], 10, OWL_D)
    # tiny beak, open in concentration
    cv.poly([(cx - 18, 486), (cx + 20, 486), (cx + 2, 516)], GOLD)
    cv.poly([(cx - 12, 504), (cx + 14, 504), (cx + 2, 528)], C("c97e35"))
    # blush
    cv.ellipse(cx - 108, 500, 30, 17, PINK)
    cv.ellipse(cx + 112, 500, 30, 17, PINK)
    # sleepy Zzz drifting up-left
    for zx, zy, s, col in ((150, 300, 30, C("b08a5e")),
                           (104, 224, 42, C("9a744c")),
                           (48, 132, 56, C("85603c"))):
        cv.line(zx, zy, zx + s, zy, 11, col)
        cv.line(zx + s, zy, zx, zy + s, 11, col)
        cv.line(zx, zy + s, zx + s, zy + s, 11, col)


def render():
    cv = Canvas()
    background(cv)
    mug_and_latte(cv)
    owl(cv)
    pitcher_and_stream(cv)
    # box downsample 2x -> 1024, with a whisper of warm vignette
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i00 = ((2 * y) * CW + 2 * x) * 3
            i01 = i00 + 3
            i10 = i00 + CW * 3
            i11 = i10 + 3
            o = (y * W + x) * 3
            dx = (x - 512) / 512
            dy = (y - 500) / 512
            shade = 1.0 - 0.10 * max(0.0, dx * dx + dy * dy - 0.55)
            for k in range(3):
                v = (cv.px[i00 + k] + cv.px[i01 + k] +
                     cv.px[i10 + k] + cv.px[i11 + k]) / 4
                out[o + k] = max(0, min(255, int(v * shade)))
    return bytes(out)


def write_png(path, rgb):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


if __name__ == "__main__":
    write_png("/output/entry.png", render())
