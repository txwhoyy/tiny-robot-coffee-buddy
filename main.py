#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam — draws a cute flat-illustration robot
holding a cup of coffee and writes /output/entry.png (1024x1024, < 1 MiB).

Pure Python 3.13 stdlib only (zlib + struct for PNG encoding). No network,
no third-party packages. A tiny software rasterizer with 2x2 supersampling
for clean anti-aliased edges.
"""

import math
import os
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------- palette
CREAM_CENTER = (255, 247, 230)
CREAM_EDGE = (243, 222, 184)
DISC = (250, 232, 196)
RING = (232, 196, 138)
BODY = (245, 165, 92)        # warm peachy orange robot body
BODY_DARK = (232, 143, 62)   # arms / ears / feet
BODY_LIGHT = (252, 201, 135)  # soft highlight
OUTLINE = (122, 74, 34)      # warm brown outline
DARK = (58, 42, 30)          # eyes / smile
BLUSH = (242, 125, 107)
CUP = (255, 246, 230)
CUP_BAND = (224, 120, 86)
COFFEE = (74, 44, 23)
COFFEE_LIGHT = (107, 66, 38)
BULB = (255, 214, 107)
BEAN = (107, 66, 38)
HEART = (224, 120, 86)
DOT = (232, 200, 143)

buf = bytearray(W * H * 3)


def blend_pixel(x, y, r, g, b, a):
    """Composite src colour over the buffer at (x, y) with opacity a (0..1)."""
    if a <= 0.0 or x < 0 or x >= W or y < 0 or y >= H:
        return
    i = (y * W + x) * 3
    if a >= 1.0:
        buf[i] = r
        buf[i + 1] = g
        buf[i + 2] = b
        return
    inv = 1.0 - a
    buf[i] = int(r * a + buf[i] * inv + 0.5)
    buf[i + 1] = int(g * a + buf[i + 1] * inv + 0.5)
    buf[i + 2] = int(b * a + buf[i + 2] * inv + 0.5)


def paint(inside, x0, y0, x1, y1, color, alpha=1.0):
    """Fill a region given by inside(sx, sy) -> bool, 2x2 supersampled."""
    r, g, b = color
    x0 = max(0, int(math.floor(x0)))
    y0 = max(0, int(math.floor(y0)))
    x1 = min(W - 1, int(math.ceil(x1)))
    y1 = min(H - 1, int(math.ceil(y1)))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c = 0
            if inside(x + 0.25, y + 0.25):
                c += 1
            if inside(x + 0.75, y + 0.25):
                c += 1
            if inside(x + 0.25, y + 0.75):
                c += 1
            if inside(x + 0.75, y + 0.75):
                c += 1
            if c:
                blend_pixel(x, y, r, g, b, alpha * c * 0.25)


def paint_ring(dist_fn, radius, halfw, x0, y0, x1, y1, color, alpha=1.0):
    """Stroke a shape given by a distance function (0 on the curve)."""
    r, g, b = color
    x0 = max(0, int(math.floor(x0)))
    y0 = max(0, int(math.floor(y0)))
    x1 = min(W - 1, int(math.ceil(x1)))
    y1 = min(H - 1, int(math.ceil(y1)))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            cov = 0.0
            for sx, sy in ((x + 0.25, y + 0.25), (x + 0.75, y + 0.25),
                           (x + 0.25, y + 0.75), (x + 0.75, y + 0.75)):
                d = abs(dist_fn(sx, sy) - radius)
                cov += max(0.0, min(1.0, (halfw + 0.7 - d) / 1.4))
            cov *= 0.25
            if cov > 0.0:
                blend_pixel(x, y, r, g, b, alpha * cov)


# ---------------------------------------------------------------- shapes
def circle(cx, cy, r):
    return lambda x, y: (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def ellipse(cx, cy, rx, ry):
    return lambda x, y: ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0


def rrect(x0, y0, x1, y1, r):
    def inside(x, y):
        cx = min(max(x, x0 + r), x1 - r)
        cy = min(max(y, y0 + r), y1 - r)
        return (x - cx) ** 2 + (y - cy) ** 2 <= r * r
    return inside


def sdf_rrect(x0, y0, x1, y1, r):
    """Signed distance to a rounded-rectangle outline (0 on the edge)."""
    def dist(x, y):
        qx = abs(x - (x0 + x1) / 2.0) - (x1 - x0) / 2.0 + r
        qy = abs(y - (y0 + y1) / 2.0) - (y1 - y0) / 2.0 + r
        ax = max(qx, 0.0)
        ay = max(qy, 0.0)
        return math.hypot(ax, ay) + min(max(qx, qy), 0.0) - r
    return dist


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def polyline_dist(points):
    def dist(x, y):
        best = float("inf")
        for i in range(len(points) - 1):
            d = seg_dist(x, y, points[i][0], points[i][1],
                         points[i + 1][0], points[i + 1][1])
            if d < best:
                best = d
        return best
    return dist


def stroke_polyline(points, halfw, color, alpha=1.0, pad=4):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    paint_ring(polyline_dist(points), 0.0, halfw,
               min(xs) - halfw - pad, min(ys) - halfw - pad,
               max(xs) + halfw + pad, max(ys) + halfw + pad,
               color, alpha)


def arc_points(cx, cy, r, a0_deg, a1_deg, n=28):
    pts = []
    for i in range(n + 1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * i / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def bezier(p0, p1, p2, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1.0 - t
        pts.append((mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                    mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]))
    return pts


def heart(cx, cy, s, color):
    """Small heart from two circles and a diamond, centred at (cx, cy)."""
    paint(circle(cx - 0.32 * s, cy - 0.18 * s, 0.34 * s),
          cx - s, cy - s, cx + s, cy + s, color)
    paint(circle(cx + 0.32 * s, cy - 0.18 * s, 0.34 * s),
          cx - s, cy - s, cx + s, cy + s, color)
    pts = [(cx - 0.62 * s, cy - 0.05 * s), (cx + 0.62 * s, cy - 0.05 * s),
           (cx, cy + 0.72 * s)]
    def inside(x, y, pts=pts):
        # point-in-polygon (ray casting)
        n = len(pts)
        c = False
        j = n - 1
        for i in range(n):
            xi, yi = pts[i]
            xj, yj = pts[j]
            if ((yi > y) != (yj > y)) and \
               (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
                c = not c
            j = i
        return c
    paint(inside, cx - s, cy - s, cx + s, cy + s, color)


def sparkle(cx, cy, s, color, alpha=0.9):
    """A tiny four-point star: two thin diamonds crossed, for a warm
    indie-game twinkle. Reads even when the picture is shrunk to an icon."""
    def diamond(w, h):
        return lambda x, y: (abs(x - cx) / w + abs(y - cy) / h) <= 1.0
    paint(diamond(s, s * 0.28), cx - s - 2, cy - s - 2,
          cx + s + 2, cy + s + 2, color, alpha)
    paint(diamond(s * 0.28, s), cx - s - 2, cy - s - 2,
          cx + s + 2, cy + s + 2, color, alpha)


def coffee_bean(cx, cy, rx, ry, color):
    paint(ellipse(cx, cy, rx, ry), cx - rx - 2, cy - ry - 2,
          cx + rx + 2, cy + ry + 2, color)
    pts = bezier((cx - rx * 0.55, cy - ry * 0.6), (cx + rx * 0.3, cy),
                 (cx - rx * 0.55, cy + ry * 0.6), n=16)
    stroke_polyline(pts, 3.0, (232, 196, 150), alpha=0.9)


# ---------------------------------------------------------------- scene
def background():
    # Warm radial glow: light cream centre fading to a deeper cream edge.
    dx2 = [((x - 512.0) / 512.0) ** 2 for x in range(W)]
    for y in range(H):
        dy = (y - 500.0) / 512.0
        dy2 = dy * dy
        row = y * W * 3
        for x in range(W):
            t = dx2[x] + dy2
            if t > 1.0:
                t = 1.0
            buf[row] = int(CREAM_CENTER[0] + (CREAM_EDGE[0] - CREAM_CENTER[0]) * t)
            buf[row + 1] = int(CREAM_CENTER[1] + (CREAM_EDGE[1] - CREAM_CENTER[1]) * t)
            buf[row + 2] = int(CREAM_CENTER[2] + (CREAM_EDGE[2] - CREAM_CENTER[2]) * t)
            row += 3
    # Soft framing disc + thin ring behind the robot.
    paint(circle(512, 520, 410), 90, 98, 934, 942, DISC, alpha=0.55)
    paint_ring(lambda x, y: math.hypot(x - 512, y - 520), 410, 3.0,
               95, 105, 930, 935, RING, alpha=0.9)


def decorations():
    # Scattered dots.
    for cx, cy, r in ((150, 420, 10), (880, 430, 12), (300, 150, 9),
                      (720, 140, 11), (880, 640, 9), (140, 660, 8)):
        paint(circle(cx, cy, r), cx - r - 2, cy - r - 2,
              cx + r + 2, cy + r + 2, DOT)
    # Floating hearts.
    heart(200, 220, 30, HEART)
    heart(830, 250, 24, HEART)
    heart(868, 180, 16, HEART)
    # Warm sparkles: small twinkles that keep the scene lively at icon size.
    sparkle(268, 300, 14, (255, 214, 107))
    sparkle(766, 268, 11, (255, 214, 107))
    sparkle(846, 560, 9, (255, 214, 107), alpha=0.8)
    # Coffee beans resting near the bottom corners.
    coffee_bean(180, 830, 34, 22, BEAN)
    coffee_bean(852, 812, 30, 20, BEAN)
    coffee_bean(238, 872, 24, 16, BEAN)


def robot():
    # Soft ground shadow.
    paint(ellipse(512, 802, 250, 30), 250, 768, 774, 836,
          OUTLINE, alpha=0.20)

    # Antenna: glowing bulb + stem (behind the body top).
    paint(circle(512, 232, 46), 462, 182, 562, 282, BULB, alpha=0.22)
    stroke_polyline([(512, 322), (512, 252)], 5.0, OUTLINE)
    paint(circle(512, 232, 28), 482, 202, 542, 262, BULB)
    paint_ring(lambda x, y: math.hypot(x - 512, y - 232), 28, 3.0,
               480, 200, 544, 264, OUTLINE)
    paint(circle(502, 222, 9), 491, 211, 513, 233, (255, 255, 255))

    # Side ears / bolts.
    for ex in (366, 658):
        paint(circle(ex, 470, 24), ex - 26, 444, ex + 26, 496, BODY_DARK)
        paint(circle(ex, 470, 12), ex - 14, 456, ex + 14, 484, (201, 111, 46))

    # Body: one round capsule.
    paint(rrect(372, 320, 652, 760, 140), 370, 318, 654, 762, BODY)
    paint_ring(sdf_rrect(372, 320, 652, 760, 140), 0.0, 4.0,
               366, 314, 658, 766, OUTLINE)
    # Soft light on the upper-left of the body.
    paint(ellipse(452, 420, 92, 58), 356, 358, 548, 482,
          BODY_LIGHT, alpha=0.35)
    # Warm rim light along the top-right edge of the capsule, so the body
    # has a confident highlight and the round form reads at icon size.
    stroke_polyline(arc_points(512, 540, 138, -72, 18, n=26), 7.0,
                    BODY_LIGHT, alpha=0.55)
    # Gentle grounding shade at the bottom of the capsule.
    paint(ellipse(512, 724, 130, 34), 378, 686, 646, 762,
          BODY_DARK, alpha=0.16)

    # Feet peeking out under the capsule.
    for fx in (452, 572):
        paint(ellipse(fx, 758, 42, 18), fx - 44, 738, fx + 44, 778, BODY_DARK)

    # Face: big glossy eyes, warm smile, rosy cheeks.
    for ex in (452, 572):
        paint(circle(ex, 470, 36), ex - 38, 432, ex + 38, 508, DARK)
        paint(circle(ex - 12, 456, 12), ex - 26, 442, ex + 2, 470,
              (255, 255, 255))
        paint(circle(ex + 12, 482, 5), ex + 5, 475, ex + 19, 489,
              (255, 255, 255))
    stroke_polyline(arc_points(512, 505, 52, 25, 155), 4.5, DARK)
    paint(ellipse(412, 540, 34, 20), 376, 518, 448, 562, BLUSH, alpha=0.55)
    paint(ellipse(612, 540, 34, 20), 576, 518, 648, 562, BLUSH, alpha=0.55)

    # Little heart emblem on the chest, clear of the steam.
    heart(512, 596, 19, HEART)

    # Arms reaching forward to the cup, outlined so they read against
    # the body.
    stroke_polyline([(392, 622), (448, 656)], 21.0, OUTLINE)
    stroke_polyline([(632, 622), (576, 656)], 21.0, OUTLINE)
    stroke_polyline([(392, 622), (448, 656)], 17.0, BODY_DARK)
    stroke_polyline([(632, 622), (576, 656)], 17.0, BODY_DARK)
    paint(circle(452, 660, 20), 430, 638, 474, 682, BODY)
    paint(circle(572, 660, 20), 550, 638, 594, 682, BODY)
    paint_ring(lambda x, y: math.hypot(x - 452, y - 660), 20, 2.5,
               428, 636, 476, 684, OUTLINE)
    paint_ring(lambda x, y: math.hypot(x - 572, y - 660), 20, 2.5,
               548, 636, 596, 684, OUTLINE)

    # Cup held in front of the chest.
    paint(rrect(436, 618, 588, 742, 26), 434, 616, 590, 744, CUP)
    paint(lambda x, y: 436 <= x <= 588 and 668 <= y <= 700,
          434, 666, 590, 702, CUP_BAND)
    # Glossy highlight stripe down the left side of the mug, so the cup
    # reads as ceramic rather than flat paper.
    paint(ellipse(462, 682, 10, 44), 450, 636, 474, 728,
          (255, 255, 255), alpha=0.35)
    paint_ring(sdf_rrect(436, 618, 588, 742, 26), 0.0, 3.0,
               430, 612, 594, 748, OUTLINE)
    # Handle (hole shows the body colour behind it).
    paint(circle(614, 680, 36), 576, 642, 652, 718, CUP)
    paint(circle(614, 680, 20), 592, 658, 636, 702, BODY)
    paint_ring(lambda x, y: math.hypot(x - 614, y - 680), 36, 3.0,
               574, 640, 654, 720, OUTLINE)
    paint_ring(lambda x, y: math.hypot(x - 614, y - 680), 20, 3.0,
               590, 656, 638, 704, OUTLINE)
    # Coffee surface inside a cream rim, so the cup's opening reads.
    paint_ring(lambda x, y: math.hypot((x - 512) / 76.0, (y - 620) / 16.0),
               1.0, 4.0, 432, 600, 592, 640, CUP)
    paint(ellipse(512, 620, 64, 11), 446, 607, 578, 633, COFFEE)
    paint(ellipse(512, 620, 46, 7), 464, 611, 560, 629, COFFEE_LIGHT)
    stroke_polyline(arc_points(512, 620, 32, 200, 340, n=14), 2.5,
                    (232, 196, 150), alpha=0.9)
    paint_ring(lambda x, y: math.hypot((x - 512) / 76.0, (y - 620) / 16.0),
               1.0, 2.5, 432, 600, 592, 640, OUTLINE)

    # Curling steam above the cup, arcing outward so it never crosses
    # the smile or the chest heart. The curls stay clear of the face:
    # their tips sit at y=500, outside the smile arc's sweep.
    steam1 = bezier((478, 610), (440, 566), (470, 500), n=22)
    steam2 = bezier((546, 610), (584, 566), (554, 500), n=22)
    stroke_polyline(steam1, 5.0, (255, 255, 255), alpha=0.5)
    stroke_polyline(steam2, 5.0, (255, 255, 255), alpha=0.5)


def write_png(path, width, height, data):
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)  # filter: none
        raw += data[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)

    def chunk(tag, payload):
        c = struct.pack(">I", len(payload)) + tag + payload
        return c + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    background()
    decorations()
    robot()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
    except OSError:
        out = os.path.join("output", "entry.png")
        os.makedirs("output", exist_ok=True)
    size = write_png(out, W, H, buf)
    print(f"wrote {out}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
