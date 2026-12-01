#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam — entry generator.

Draws the tiniest, cutest robot buddy holding a cup of coffee: a round
teal robot with a happy LED face, a mustard scarf, little arms wrapped
around a steaming cup, in a warm cafe glow. Drawn entirely in code with
only the Python standard library. Renders at 2x and downsamples for clean
edges, then writes a square PNG to /output/entry.png (1024x1024, well
under the 1 MiB gate).

No network, no third-party packages: the sandbox has neither.
"""

import math
import os
import struct
import zlib

SS = 2
W, H = 1024 * SS, 1024 * SS


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = rgb

    def blend(self, x, y, rgb, a):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            for c in range(3):
                self.px[i + c] = int(self.px[i + c] * (1 - a) + rgb[c] * a)

    def hspan(self, x0, x1, y, rgb):
        x0 = max(0, int(x0)); x1 = min(self.w - 1, int(x1))
        if x1 < x0 or y < 0 or y >= self.h:
            return
        i = (y * self.w + x0) * 3
        r, g, b = rgb
        for x in range(x0, x1 + 1):
            self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b
            i += 3

    def hspan_blend(self, x0, x1, y, rgb, a):
        x0 = max(0, int(x0)); x1 = min(self.w - 1, int(x1))
        if x1 < x0 or y < 0 or y >= self.h:
            return
        for x in range(x0, x1 + 1):
            self.blend(x, y, rgb, a)

    def fill_circle(self, cx, cy, r, rgb, alpha=None):
        r2 = r * r
        for y in range(int(cy - r), int(cy + r) + 1):
            dy = y - cy
            dx = math.sqrt(max(0, r2 - dy * dy))
            if alpha is None:
                self.hspan(cx - dx, cx + dx, y, rgb)
            else:
                self.hspan_blend(cx - dx, cx + dx, y, rgb, alpha)

    def fill_ellipse(self, cx, cy, rx, ry, rgb, alpha=None):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            dy = (y - cy) / ry
            dx = rx * math.sqrt(max(0, 1 - dy * dy))
            if alpha is None:
                self.hspan(cx - dx, cx + dx, y, rgb)
            else:
                self.hspan_blend(cx - dx, cx + dx, y, rgb, alpha)

    def fill_rect(self, x0, y0, x1, y1, rgb):
        for y in range(int(y0), int(y1) + 1):
            self.hspan(x0, x1, y, rgb)

    def rounded_rect(self, x0, y0, x1, y1, r, rgb):
        self.fill_rect(x0 + r, y0, x1 - r, y1, rgb)
        self.fill_rect(x0, y0 + r, x1, y1 - r, rgb)
        for (cx, cy) in [(x0 + r, y0 + r), (x1 - r, y0 + r),
                         (x0 + r, y1 - r), (x1 - r, y1 - r)]:
            self.fill_circle(cx, cy, r, rgb)

    def fill_triangle(self, p0, p1, p2, rgb):
        pts = sorted([p0, p1, p2], key=lambda p: p[1])
        (x0, y0), (x1, y1), (x2, y2) = pts
        def interp(xa, ya, xb, yb, y):
            if yb == ya:
                return xa
            return xa + (xb - xa) * (y - ya) / (yb - ya)
        for y in range(int(y0), int(y2) + 1):
            xa = interp(x0, y0, x2, y2, y)
            xb = interp(x0, y0, x1, y1, y) if y <= y1 else interp(x1, y1, x2, y2, y)
            self.hspan(min(xa, xb), max(xa, xb), y, rgb)

    def thick_line(self, x0, y0, x1, y1, width, rgb):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / max(1.0, width * 0.5)))
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.fill_circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, rgb)

    def polyline(self, pts, width, rgb):
        for a, b in zip(pts, pts[1:]):
            self.thick_line(a[0], a[1], b[0], b[1], width, rgb)

    def arc(self, cx, cy, r, a0, a1, width, rgb):
        steps = max(8, int(abs(a1 - a0) * r / 6))
        pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / steps),
                cy + r * math.sin(a0 + (a1 - a0) * i / steps))
               for i in range(steps + 1)]
        self.polyline(pts, width, rgb)


# ---- palette ----
BG_TOP = (255, 233, 200)
BG_BOT = (250, 214, 176)
GLOW = (255, 244, 214)
TABLE = (176, 124, 74)
TABLE_D = (146, 98, 56)
TEAL = (95, 184, 166)
TEAL_D = (70, 150, 134)
TEAL_L = (140, 210, 196)
FACE = (255, 243, 214)
DARK = (52, 58, 64)
WHITE = (255, 255, 255)
BLUSH = (255, 150, 150)
SCARF = (242, 183, 73)
SCARF_D = (214, 150, 40)
CUP = (255, 250, 240)
SLEEVE = (217, 123, 79)
COFFEE = (107, 66, 38)
STEAM = (255, 255, 255)
HEART = (255, 140, 160)
BEAN = (120, 82, 52)

S = SS  # coordinates below are in 1024-space, scaled by S


def draw() -> Canvas:
    c = Canvas(W, H)

    # --- warm cafe gradient ---
    for y in range(H):
        t = y / (H - 1)
        rgb = tuple(int(BG_TOP[i] * (1 - t) + BG_BOT[i] * t) for i in range(3))
        c.hspan(0, W - 1, y, rgb)

    # --- soft glow behind the robot ---
    c.fill_circle(512 * S, 520 * S, 340 * S, GLOW, alpha=0.55)
    c.fill_circle(512 * S, 520 * S, 250 * S, GLOW, alpha=0.45)

    # --- faint bokeh + coffee beans drifting in the background ---
    for (bx, by, br, a) in [(150, 170, 24, 0.25), (880, 150, 30, 0.22),
                            (915, 360, 18, 0.25), (105, 400, 16, 0.22),
                            (880, 900, 22, 0.18), (120, 880, 20, 0.18)]:
        c.fill_circle(bx * S, by * S, br * S, WHITE, alpha=a)
    for (bx, by, ang) in [(820, 250, 0.5), (180, 300, -0.4), (900, 620, 0.9)]:
        c.fill_ellipse(bx * S, by * S, 16 * S, 11 * S, BEAN, alpha=0.30)

    # --- wooden table ---
    c.fill_rect(0, 868 * S, W - 1, H - 1, TABLE)
    c.fill_rect(0, 868 * S, W - 1, 880 * S, TABLE_D)
    c.thick_line(0, 930 * S, W - 1, 930 * S, 3 * S, TABLE_D)

    # --- robot: tiny feet ---
    c.rounded_rect(430 * S, 800 * S, 492 * S, 872 * S, 18 * S, TEAL_D)
    c.rounded_rect(532 * S, 800 * S, 594 * S, 872 * S, 18 * S, TEAL_D)

    # --- robot: body (rounded, slightly tapered) ---
    c.rounded_rect(392 * S, 620 * S, 632 * S, 830 * S, 60 * S, TEAL)
    c.fill_ellipse(512 * S, 660 * S, 96 * S, 52 * S, TEAL_L, alpha=0.5)
    # (the chest stays plain: the coffee cup covers its centre)

    # --- scarf around the neck ---
    c.rounded_rect(392 * S, 596 * S, 632 * S, 648 * S, 24 * S, SCARF)
    # scarf tail fluttering to the side (one neat tapered tail)
    c.thick_line(606 * S, 622 * S, 656 * S, 668 * S, 34 * S, SCARF)
    c.thick_line(646 * S, 656 * S, 672 * S, 684 * S, 30 * S, SCARF_D)

    # --- antenna ---
    c.thick_line(512 * S, 330 * S, 512 * S, 268 * S, 10 * S, TEAL_D)
    c.fill_circle(512 * S, 252 * S, 22 * S, (255, 190, 80))
    c.fill_circle(512 * S, 252 * S, 22 * S, WHITE, alpha=0.35)

    # --- ear discs ---
    c.fill_circle(338 * S, 452 * S, 26 * S, TEAL_D)
    c.fill_circle(686 * S, 452 * S, 26 * S, TEAL_D)
    c.fill_circle(338 * S, 452 * S, 14 * S, SCARF)
    c.fill_circle(686 * S, 452 * S, 14 * S, SCARF)

    # --- head: big round dome ---
    c.fill_circle(512 * S, 452 * S, 174 * S, TEAL)
    # face screen
    c.fill_ellipse(512 * S, 462 * S, 138 * S, 118 * S, FACE)

    # --- happy closed eyes (joyful arcs) + open smile ---
    c.arc(452 * S, 448 * S, 26 * S, math.pi * 1.15, math.pi * 1.85, 9 * S, DARK)
    c.arc(572 * S, 448 * S, 26 * S, math.pi * 1.15, math.pi * 1.85, 9 * S, DARK)
    c.arc(512 * S, 500 * S, 34 * S, math.pi * 0.15, math.pi * 0.85, 9 * S, DARK)
    # blush
    c.fill_ellipse(402 * S, 512 * S, 26 * S, 15 * S, BLUSH, alpha=0.55)
    c.fill_ellipse(622 * S, 512 * S, 26 * S, 15 * S, BLUSH, alpha=0.55)

    # --- arms reaching forward to hug the cup ---
    c.thick_line(400 * S, 700 * S, 448 * S, 742 * S, 34 * S, TEAL)
    c.thick_line(624 * S, 700 * S, 576 * S, 742 * S, 34 * S, TEAL)

    # --- coffee cup held at chest level, in front of the body ---
    # cup body (slightly tapered): draw as stacked rects + rounded bottom
    c.rounded_rect(446 * S, 700 * S, 578 * S, 838 * S, 26 * S, CUP)
    c.fill_rect(446 * S, 700 * S, 578 * S, 716 * S, CUP)
    # coffee surface
    c.fill_ellipse(512 * S, 712 * S, 58 * S, 12 * S, COFFEE)
    # cozy sleeve
    c.fill_rect(446 * S, 748 * S, 578 * S, 800 * S, SLEEVE)
    c.fill_ellipse(512 * S, 774 * S, 18 * S, 12 * S, WHITE, alpha=0.85)
    # cup handle (right side)
    c.arc(586 * S, 752 * S, 26 * S, -math.pi * 0.5, math.pi * 0.5, 12 * S, CUP)
    # little paws gripping the cup edges
    c.fill_circle(448 * S, 742 * S, 20 * S, TEAL)
    c.fill_circle(576 * S, 742 * S, 20 * S, TEAL)

    # --- short steam wisps rising from the cup (kept in the gap between
    # cup rim and scarf so they read as steam, not strings from the chin) ---
    for x0, ph in [(486, 0.0), (512, 1.2), (538, 2.4)]:
        pts = []
        for i in range(13):
            t = i / 12
            y = 696 - t * 46
            x = x0 + 10 * math.sin(t * math.pi * 2 + ph)
            pts.append((x * S, y * S))
        c.polyline(pts, 6 * S, STEAM)

    # --- tiny sparkles ---
    for (sx, sy, sr) in [(250, 280, 15), (790, 260, 12), (740, 180, 10)]:
        sx, sy, sr = sx * S, sy * S, sr * S
        c.fill_triangle((sx - sr, sy), (sx + sr, sy), (sx, sy - sr * 0.35), (255, 214, 130))
        c.fill_triangle((sx - sr, sy), (sx + sr, sy), (sx, sy + sr * 0.35), (255, 214, 130))
        c.fill_triangle((sx, sy - sr), (sx, sy + sr), (sx - sr * 0.35, sy), (255, 214, 130))
        c.fill_triangle((sx, sy - sr), (sx, sy + sr), (sx + sr * 0.35, sy), (255, 214, 130))

    return c


def downsample(c: Canvas) -> bytes:
    out = bytearray(1024 * 1024 * 3)
    src = c.px
    sw = c.w
    for y in range(1024):
        for x in range(1024):
            i0 = ((2 * y) * sw + 2 * x) * 3
            i1 = i0 + 3
            i2 = ((2 * y + 1) * sw + 2 * x) * 3
            i3 = i2 + 3
            o = (y * 1024 + x) * 3
            for k in range(3):
                out[o + k] = (src[i0 + k] + src[i1 + k] +
                              src[i2 + k] + src[i3 + k] + 2) // 4
    return bytes(out)


def write_png(rgb: bytes, w: int, h: int, path: str):
    def chunk(tag: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + rgb[y * w * 3:(y + 1) * w * 3]
                   for y in range(h))
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    canvas = draw()
    rgb = downsample(canvas)
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        size = write_png(rgb, 1024, 1024, path)
    except OSError:
        os.makedirs("output", exist_ok=True)
        path = os.path.join("output", "entry.png")
        size = write_png(rgb, 1024, 1024, path)
    print(f"wrote {path} ({size} bytes, 1024x1024 PNG)")


if __name__ == "__main__":
    main()
