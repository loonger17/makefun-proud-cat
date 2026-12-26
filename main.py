import math
import os
import struct
import zlib
from pathlib import Path


SIZE = 1024
SCALE = 3
W = SIZE * SCALE
INK = (69, 47, 39)
FUR = (211, 139, 74)
FUR_LIGHT = (239, 183, 111)
FUR_DARK = (157, 91, 53)
CREAM = (255, 226, 178)
SOIL = (87, 58, 43)
LEAF = (89, 139, 82)
LEAF_LIGHT = (133, 176, 103)


class Canvas:
    def __init__(self):
        self.pixels = bytearray((239, 226, 207)) * (W * W)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = (int(v * SCALE) for v in (cx, cy, rx, ry))
        y0, y1 = max(0, cy - ry), min(W, cy + ry + 1)
        for y in range(y0, y1):
            dy = (y - cy) / max(1, ry)
            if abs(dy) > 1:
                continue
            half = int(rx * math.sqrt(max(0, 1 - dy * dy)))
            self.span(y, cx - half, cx + half + 1, color)

    def span(self, y, x0, x1, color):
        x0, x1 = max(0, x0), min(W, x1)
        if x0 >= x1 or y < 0 or y >= W:
            return
        start = (y * W + x0) * 3
        self.pixels[start:(y * W + x1) * 3] = bytes(color) * (x1 - x0)

    def polygon(self, points, color):
        pts = [(int(x * SCALE), int(y * SCALE)) for x, y in points]
        y0 = max(0, min(y for _, y in pts))
        y1 = min(W - 1, max(y for _, y in pts))
        for y in range(y0, y1 + 1):
            scan = y + 0.5
            hits = []
            for i, (x1, yy1) in enumerate(pts):
                x2, yy2 = pts[(i + 1) % len(pts)]
                if (yy1 <= scan < yy2) or (yy2 <= scan < yy1):
                    hits.append(x1 + (scan - yy1) * (x2 - x1) / (yy2 - yy1))
            hits.sort()
            for i in range(0, len(hits) - 1, 2):
                self.span(y, int(hits[i]), int(hits[i + 1]) + 1, color)

    def stroke(self, points, color, radius):
        r = max(1, int(radius * SCALE))
        pts = [(x * SCALE, y * SCALE) for x, y in points]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            length = max(1, int(math.hypot(x1 - x0, y1 - y0) / max(1, r // 2)))
            for i in range(length + 1):
                t = i / length
                self.ellipse((x0 + (x1 - x0) * t) / SCALE,
                             (y0 + (y1 - y0) * t) / SCALE,
                             radius, radius, color)

    def finish(self):
        # Box-filter the supersampled RGB image into the final 1024px raster.
        out = bytearray(SIZE * SIZE * 3)
        n = SCALE * SCALE
        for y in range(SIZE):
            for x in range(SIZE):
                sums = [0, 0, 0]
                for sy in range(SCALE):
                    base = (((y * SCALE + sy) * W) + x * SCALE) * 3
                    for sx in range(SCALE):
                        p = base + sx * 3
                        sums[0] += self.pixels[p]
                        sums[1] += self.pixels[p + 1]
                        sums[2] += self.pixels[p + 2]
                q = (y * SIZE + x) * 3
                out[q:q + 3] = bytes((sums[0] // n, sums[1] // n, sums[2] // n))
        raw = b"".join(b"\0" + out[y * SIZE * 3:(y + 1) * SIZE * 3]
                       for y in range(SIZE))
        return b"\x89PNG\r\n\x1a\n" + \
            png_chunk(b"IHDR", struct.pack(">2I5B", SIZE, SIZE, 8, 2, 0, 0, 0)) + \
            png_chunk(b"IDAT", zlib.compress(raw, 9)) + png_chunk(b"IEND", b"")


def png_chunk(kind, data):
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xffffffff)


def draw_scene():
    c = Canvas()

    # Quiet warm room; the floor line and soft oval shadow anchor the gag.
    c.ellipse(540, 918, 405, 54, (193, 151, 116))
    c.polygon([(0, 777), (1024, 777), (1024, 1024), (0, 1024)], (211, 165, 122))
    c.stroke([(0, 778), (1024, 778)], (143, 99, 72), 3)
    c.stroke([(0, 936), (1024, 936)], (183, 132, 91), 2)

    # Spilled soil, little crumbs, and the tipped terracotta pot.
    c.ellipse(350, 793, 214, 48, (118, 81, 58))
    c.ellipse(333, 770, 177, 38, (104, 68, 48))
    c.ellipse(333, 748, 116, 42, SOIL)
    c.ellipse(236, 793, 25, 11, (104, 68, 48))
    c.ellipse(449, 786, 20, 10, (104, 68, 48))
    c.ellipse(486, 758, 13, 8, (104, 68, 48))
    c.polygon([(132, 678), (177, 745), (397, 639), (357, 557)], (174, 82, 51))
    c.polygon([(151, 681), (186, 729), (376, 637), (346, 574)], (201, 104, 66))
    c.stroke([(174, 686), (198, 719), (222, 708)], (224, 137, 89), 6)
    c.stroke([(327, 606), (349, 644), (380, 630)], (224, 137, 89), 6)
    # Tilted pot opening, angled toward the spilled soil.
    rim = [(x, y) for x, y in
           [(344 + 54 * math.cos(t) * 0.88 + 54 * math.sin(t) * 0.48,
             613 - 54 * math.cos(t) * 0.48 + 54 * math.sin(t) * 0.88)
            for t in (i * math.pi / 24 for i in range(48))]]
    c.polygon(rim, (120, 57, 43))
    inner = [(344 + 41 * math.cos(t) * 0.88 + 41 * math.sin(t) * 0.48,
              613 - 41 * math.cos(t) * 0.48 + 41 * math.sin(t) * 0.88)
             for t in (i * math.pi / 24 for i in range(48))]
    c.polygon(inner, (72, 52, 41))
    c.ellipse(331, 621, 18, 9, (102, 70, 47))

    # Flopped plant: a bent stem and broad, distinct leaves.
    c.stroke([(345, 606), (322, 570), (291, 548), (273, 526)], (72, 111, 67), 8)
    c.stroke([(322, 570), (357, 552), (387, 530)], (72, 111, 67), 6)
    c.stroke([(300, 555), (285, 580), (260, 592)], (72, 111, 67), 6)
    c.polygon([(275, 529), (256, 492), (218, 475), (227, 514), (249, 538)], LEAF)
    c.polygon([(279, 532), (307, 497), (340, 500), (321, 530), (296, 545)], LEAF_LIGHT)
    c.polygon([(289, 562), (265, 548), (230, 553), (241, 579), (271, 584)], LEAF)
    c.polygon([(357, 552), (375, 521), (410, 510), (402, 539), (379, 559)], LEAF_LIGHT)
    c.stroke([(245, 500), (270, 523)], (181, 204, 124), 2)
    c.stroke([(316, 506), (291, 530)], (181, 204, 124), 2)

    # A short trail of unmistakable paw prints leads from the spill to the cat.
    for x, y, s in [(425, 866, 1.45), (461, 910, 1.5), (505, 949, 1.45)]:
        c.ellipse(x, y, 15 * s, 12 * s, SOIL)
        for dx, dy in [(-14, -15), (0, -21), (14, -15), (23, -3)]:
            c.ellipse(x + dx * s, y + dy * s, 6 * s, 7.5 * s, SOIL)
    for x, y, r in [(441, 892, 5), (484, 933, 6), (530, 975, 4)]:
        c.ellipse(x, y, r, r * 0.7, (111, 74, 53))

    # Curled tail behind the proud seated body.
    c.stroke([(757, 790), (835, 760), (866, 704), (855, 649),
              (820, 627), (790, 647), (800, 678)], FUR_DARK, 34)
    c.stroke([(757, 790), (835, 760), (866, 704), (855, 649),
              (820, 627), (790, 647), (800, 678)], FUR, 23)

    # Broad chest and haunch, posed upright with tucked feet.
    c.ellipse(661, 674, 169, 208, FUR_DARK)
    c.ellipse(651, 654, 158, 199, FUR)
    c.ellipse(631, 695, 108, 151, FUR_LIGHT)
    c.ellipse(564, 826, 112, 54, FUR_DARK)
    c.ellipse(563, 819, 106, 47, FUR)
    c.ellipse(719, 837, 116, 53, FUR_DARK)
    c.ellipse(715, 829, 108, 48, FUR)
    c.ellipse(640, 847, 49, 29, CREAM)
    c.ellipse(719, 847, 49, 29, CREAM)

    # Head, pointed ears, warm inner ears, cheeks, and face markings.
    c.polygon([(530, 430), (522, 322), (595, 366), (651, 348),
               (718, 364), (791, 315), (780, 435)], FUR_DARK)
    c.polygon([(545, 416), (541, 342), (594, 384), (636, 365),
               (705, 380), (769, 338), (765, 424)], FUR)
    c.polygon([(552, 385), (549, 352), (580, 379)], (190, 93, 77))
    c.polygon([(729, 382), (761, 350), (757, 389)], (190, 93, 77))
    c.ellipse(653, 447, 139, 118, FUR)
    c.ellipse(645, 470, 109, 77, FUR_LIGHT)
    c.ellipse(584, 484, 42, 28, CREAM)
    c.ellipse(715, 484, 42, 28, CREAM)

    # Uneven sleepy lids, side-glancing pupils, and a raised brow sell the smug look.
    c.ellipse(591, 461, 21, 25, (73, 50, 39))
    c.ellipse(713, 461, 21, 25, (73, 50, 39))
    c.ellipse(596, 465, 5, 6, (255, 242, 215))
    c.ellipse(708, 465, 5, 6, (255, 242, 215))
    c.polygon([(561, 451), (581, 442), (603, 446), (612, 457),
               (590, 453), (574, 458)], FUR_LIGHT)
    c.polygon([(693, 445), (714, 438), (737, 447), (730, 456),
               (708, 453), (692, 454)], FUR_LIGHT)
    c.polygon([(693, 461), (712, 466), (733, 459), (730, 473),
               (714, 477), (697, 471)], FUR_LIGHT)
    c.stroke([(557, 439), (581, 430), (609, 438)], FUR_DARK, 7)
    c.stroke([(692, 440), (714, 425), (744, 433)], FUR_DARK, 7)
    c.polygon([(641, 485), (654, 485), (648, 495)], (124, 69, 60))
    c.stroke([(648, 493), (646, 507), (632, 512), (626, 509)], INK, 3.5)
    c.stroke([(646, 507), (658, 512), (670, 504), (675, 498)], INK, 4)
    c.ellipse(563, 496, 8, 4, (203, 117, 91))
    c.ellipse(733, 496, 8, 4, (203, 117, 91))

    # Whiskers, cheek tufts, forehead stripes, and small chest ruff.
    for side in (-1, 1):
        c.stroke([(612 if side < 0 else 681, 493),
                  (612 + side * 46, 485), (612 + side * 78, 489)], CREAM, 2)
        c.stroke([(612 if side < 0 else 681, 503),
                  (612 + side * 48, 508), (612 + side * 73, 519)], CREAM, 2)
    c.stroke([(618, 391), (628, 405)], FUR_DARK, 5)
    c.stroke([(646, 382), (651, 399)], FUR_DARK, 5)
    c.stroke([(677, 389), (674, 405)], FUR_DARK, 5)
    for x, y in [(561, 548), (583, 560), (608, 568), (687, 568), (710, 558), (733, 545)]:
        c.stroke([(x, y), (x + (x - 647) * 0.12, y + 17)], CREAM, 4)

    # One conspicuously dusty front paw; the other is neatly tucked.
    c.ellipse(534, 788, 41, 23, FUR_LIGHT)
    c.ellipse(532, 804, 29, 10, (108, 73, 53))
    c.ellipse(614, 789, 43, 25, FUR_LIGHT)

    return c.finish()


def main():
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "entry.png"
    target.write_bytes(draw_scene())


if __name__ == "__main__":
    main()
