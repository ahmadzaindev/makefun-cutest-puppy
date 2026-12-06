"""Draw the Cutest Puppy.

One 1024x1024 PNG of a cute puppy, drawn entirely with code using
only the Python standard library: a tiny scanline rasteriser
(ellipses, rotated ellipses, polygons, thick strokes) on a 2x
supersampled canvas, box-downsampled for smooth edges, and a
hand-rolled PNG encoder. The puppy sits front and centre: an
oversized head, long floppy ears, huge glossy eyes, a cream
muzzle, a small pink tongue, blush cheeks, tiny paws, and a red
collar with a gold heart tag, on a soft warm background with
floating hearts.
"""

import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = 1024 * S
H = 1024 * S
canvas = [bytearray(W * 3) for _ in range(H)]


def _span(y, x0, x1, color, alpha):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    row = canvas[y]
    if alpha >= 1.0:
        row[x0 * 3:(x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)
    else:
        r, g, b = color
        ia = 1.0 - alpha
        for x in range(x0, x1 + 1):
            i = x * 3
            row[i] = int(r * alpha + row[i] * ia)
            row[i + 1] = int(g * alpha + row[i + 1] * ia)
            row[i + 2] = int(b * alpha + row[i + 2] * ia)


def ellipse(cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    if rot == 0.0:
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            _span(y, cx - dx, cx + dx, color, alpha)
    else:
        c, s = math.cos(rot), math.sin(rot)
        reach = math.hypot(rx, ry)
        for y in range(int(cy - reach), int(cy + reach) + 1):
            dy = y - cy
            # ((dx*c + dy*s)/rx)^2 + ((-dx*s + dy*c)/ry)^2 <= 1
            a = (c / rx) ** 2 + (s / ry) ** 2
            b = 2 * dy * (c * s / rx ** 2 - s * c / ry ** 2)
            k = (dy * s / rx) ** 2 + (dy * c / ry) ** 2 - 1
            disc = b * b - 4 * a * k
            if disc < 0:
                continue
            root = math.sqrt(disc)
            _span(y, cx + (-b - root) / (2 * a), cx + (-b + root) / (2 * a),
                  color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def polygon(points, color, alpha=1.0):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(y, nodes[i], nodes[i + 1], color, alpha)


def stroke(points, width, color, alpha=1.0):
    pts = [(x * S, y * S) for x, y in points]
    w = width * S / 2
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 3))
        for j in range(steps + 1):
            x = x1 + (x2 - x1) * j / steps
            y = y1 + (y2 - y1) * j / steps
            for yy in range(int(y - w), int(y + w) + 1):
                t = (yy - y) / w if w else 0
                if abs(t) <= 1:
                    dx = w * math.sqrt(1 - t * t)
                    _span(yy, x - dx, x + dx, color, alpha)


def heart(cx, cy, size, color, alpha=1.0):
    circle(cx - size * 0.32, cy - size * 0.18, size * 0.34, color, alpha)
    circle(cx + size * 0.32, cy - size * 0.18, size * 0.34, color, alpha)
    polygon([(cx - size * 0.62, cy - size * 0.05),
             (cx + size * 0.62, cy - size * 0.05),
             (cx, cy + size * 0.75)], color, alpha)


def background():
    top = (255, 243, 214)
    bottom = (255, 205, 178)
    for y in range(H):
        t = y / H
        col = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        canvas[y][:] = bytes(col) * W
    # soft bokeh
    for (x, y, r, a) in [(140, 150, 90, 0.18), (880, 120, 70, 0.16),
                         (920, 420, 110, 0.12), (90, 520, 80, 0.12),
                         (820, 820, 90, 0.10), (180, 880, 70, 0.10)]:
        circle(x, y, r, (255, 255, 255), a)
    # ground shadow
    ellipse(512, 905, 300, 42, (196, 120, 80), 0.35)


def puppy():
    fur = (217, 160, 102)
    fur_dark = (169, 113, 63)
    cream = (247, 227, 195)
    ink = (58, 38, 28)

    # tail, wagging out to the right
    stroke([(700, 820), (785, 785), (835, 720), (845, 672)], 44, fur_dark)
    circle(845, 668, 24, cream)

    # body
    ellipse(512, 800, 215, 165, fur)
    ellipse(512, 830, 140, 120, cream)          # belly
    # front paws
    ellipse(420, 930, 62, 34, fur)
    ellipse(604, 930, 62, 34, fur)
    for px in (420, 604):
        stroke([(px - 18, 918), (px - 18, 940)], 5, fur_dark)
        stroke([(px + 18, 918), (px + 18, 940)], 5, fur_dark)

    # floppy ears behind the head
    ellipse(318, 430, 78, 190, fur_dark, rot=0.22)
    ellipse(706, 430, 78, 190, fur_dark, rot=-0.22)
    ellipse(330, 450, 44, 140, (196, 138, 86), rot=0.22)
    ellipse(694, 450, 44, 140, (196, 138, 86), rot=-0.22)

    # big round head
    ellipse(512, 445, 245, 225, fur)
    # forehead patch, kept clear of the eyebrows
    ellipse(618, 272, 72, 44, fur_dark, alpha=0.85, rot=-0.3)
    # little fur tuft on top
    stroke([(478, 228), (486, 204)], 9, fur_dark)
    stroke([(512, 222), (516, 196)], 9, fur_dark)
    stroke([(546, 228), (540, 204)], 9, fur_dark)

    # muzzle
    ellipse(512, 545, 128, 92, cream)
    # nose
    ellipse(512, 512, 42, 30, ink)
    ellipse(498, 502, 14, 9, (255, 255, 255), alpha=0.55)
    # mouth: two small arcs and a tongue
    stroke([(512, 540), (512, 560)], 6, ink)
    stroke([(512, 560), (488, 576), (468, 572)], 6, ink)
    stroke([(512, 560), (536, 576), (556, 572)], 6, ink)
    ellipse(512, 606, 28, 30, (244, 139, 154))
    stroke([(512, 586), (512, 620)], 4, (214, 104, 122))

    # huge glossy eyes
    for ex in (408, 616):
        ellipse(ex, 440, 46, 56, ink)
        circle(ex - 14, 420, 15, (255, 255, 255))
        circle(ex + 12, 458, 8, (255, 255, 255), alpha=0.9)
    # worried-cute eyebrows
    stroke([(372, 372), (408, 362), (444, 372)], 8, fur_dark)
    stroke([(580, 372), (616, 362), (652, 372)], 8, fur_dark)

    # blush and freckles
    ellipse(352, 520, 44, 24, (244, 139, 154), alpha=0.45)
    ellipse(672, 520, 44, 24, (244, 139, 154), alpha=0.45)
    for (fx, fy) in [(452, 540), (470, 552), (574, 540), (556, 552)]:
        circle(fx, fy, 4, fur_dark, alpha=0.7)

    # pink bow on the left ear
    polygon([(332, 268), (288, 240), (292, 296)], (244, 139, 154))
    polygon([(332, 268), (376, 240), (372, 296)], (244, 139, 154))
    circle(332, 268, 13, (214, 104, 122))

    # red collar with a gold heart tag
    ellipse(512, 672, 150, 40, (214, 69, 65))
    ellipse(512, 660, 150, 40, fur)
    heart(512, 702, 40, (245, 197, 66))
    circle(512, 680, 7, (196, 150, 40))


def accents():
    heart(150, 300, 26, (244, 139, 154), alpha=0.85)
    heart(880, 280, 32, (244, 139, 154), alpha=0.85)
    heart(830, 560, 20, (244, 139, 154), alpha=0.7)
    heart(180, 600, 18, (244, 139, 154), alpha=0.7)
    for (x, y) in [(250, 180), (790, 170), (880, 700), (120, 760)]:
        stroke([(x - 14, y), (x + 14, y)], 5, (245, 197, 66), alpha=0.9)
        stroke([(x, y - 14), (x, y + 14)], 5, (245, 197, 66), alpha=0.9)


def downsample():
    out = []
    for y in range(1024):
        row = bytearray(1024 * 3)
        r0 = canvas[2 * y]
        r1 = canvas[2 * y + 1]
        for x in range(1024):
            i = x * 6
            o = x * 3
            row[o] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) // 4
            row[o + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) // 4
            row[o + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) // 4
        out.append(bytes(row))
    return out


def write_png(path, rows):
    raw = b"".join(b"\x00" + r for r in rows)
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    background()
    puppy()
    accents()
    rows = downsample()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
        size = write_png(os.path.join(out_dir, "entry.png"), rows)
    except OSError:
        size = write_png("entry.png", rows)
    assert size <= 1048576, f"gate: {size} bytes"
    print(f"entry.png {size} bytes")


if __name__ == "__main__":
    main()
