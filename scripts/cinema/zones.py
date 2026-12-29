"""10_ten_of_64: what a sensor node has to send.

The coefficients of the 8 x 8 processor (bit-accurate model, W = 12) in zig-zag order.  Every coefficient is
one pattern; a block is the sum of its patterns.  After one, three, six and ten of 64 the picture has the
compression ratios of Figs. 12 and 13 of the paper.
"""
from __future__ import annotations

import math

import numpy as np
import skia

from figs.colors import CARD, FRAME, FRAME_TEXT, GROUND, INK, INK2, TEXT
from pdct import dct2d
from pdct.images import luma

from .kit import Film, Pen, ease_in_out, lerp, part
from .loop import begin_at

GX, GY, CELL, STEP = 40, 158, 37, 42                    # the 64 patterns
BX, BY, BS = 418, 232, 20                               # one block, enlarged
PX, PY, PK = 616, 128, 1.4                              # the picture and its scale
SPOT = (12, 18)                                         # the enlarged block: row, column (the eye)
RATIO = {1: "64 : 1", 3: "64 : 3", 6: "64 : 6", 10: "64 : 10"}


def image(a: np.ndarray) -> skia.Image:
    g = np.asarray(a, np.uint8)
    return skia.Image.fromarray(np.dstack([g, g, g, np.full_like(g, 255)]).copy(), colorType=skia.kRGBA_8888_ColorType)


class Zones:
    def __init__(self):
        from skimage import data
        self.img = luma(data.chelsea()[4:292, 20:404])
        self.coef = dct2d.image_coefficients(self.img, 12, "paper", 8)
        self.zz = [tuple(int(v) for v in rc) for rc in dct2d.zigzag(8)]
        self.pics, self.psnr, self.block = {0: image(np.full(self.img.shape, 128))}, {0: 0.0}, {0: np.full((8, 8), 128)}
        r, c = SPOT
        # first ten one by one, then whole diagonals
        self.keeps = [*range(1, 11), 15, 21, 28, 36, 43, 49, 54, 58, 61, 63, 64]
        for k in self.keeps:
            rec = np.clip(np.round(dct2d.reconstruct(self.coef * dct2d.zonal_mask(8, k), self.img.shape)), 0, 255)
            self.pics[k] = image(rec)
            self.psnr[k] = dct2d.psnr(self.img, rec)
            self.block[k] = rec[8 * r:8 * r + 8, 8 * c:8 * c + 8]
        n = np.arange(8)
        cos = np.cos(np.pi * (2 * n[None] + 1) * n[:, None] / 16)
        self.pat = {(u, v): image(np.round(127.5 + 118 * np.outer(cos[u], cos[v]))) for u in range(8) for v in range(8)}
        # time table: (land, k)
        t, self.when = 1.0, []
        for k in self.keeps:
            self.when.append((t, k))
            t += .52 if k in (1, 2, 4, 5, 7, 8, 9) else 1.25 if k in (3, 6) else 2.0 if k == 10 else .26
        self.end = t + 1.7

    def state(self, t):
        """(coefficients that have landed, the step before, time since the landing)"""
        k0 = prev = 0
        since = t
        for a, k in self.when:
            if t >= a:
                prev, k0, since = k0, k, t - a
        return k0, prev, since

    def cell(self, i):
        u, v = self.zz[i]
        return GX + STEP * v, GY + STEP * u

    def draw(self, pen: Pen, t: float):
        pen.rect(0, 0, 1200, 676, fill=GROUND)
        pen.text(40, 52, "Ten of 64 numbers carry the picture", 30, INK, 700, display=True)
        pen.text(40, 81, "Every coefficient is a pattern. A block is the sum of its patterns.", 17, TEXT)
        k, prev, since = self.state(t)
        out = 1 - part(t, self.end - .4, self.end)
        # patterns
        fly = [(a, kk, q) for q, (a, kk) in enumerate(self.when) if a - .42 <= t < a]
        for i in range(64):
            x, y = self.cell(i)
            sent = i < k
            f = (part(since, -.01, .25) if i >= prev else 1.0) * out if sent else 0.0
            pen.image(self.pat[self.zz[i]], x, y, CELL, CELL, .22 + .78 * f, crisp=True)
            if f > 0:
                pen.rect(x - 1.5, y - 1.5, CELL + 3, CELL + 3, 4, stroke=FRAME[0], sw=2.6, sa=f)
        # path of the scan
        for i in range(63):
            if i + 1 < k and out > .5:
                x0, y0 = self.cell(i)
                x1, y1 = self.cell(i + 1)
                h = CELL / 2
                pen.line(x0 + h, y0 + h, x1 + h, y1 + h, FRAME[0], 2.2, .55)
        # one block
        side = 8 * BS
        pen.rect(BX - 7, BY - 7, side + 14, side + 14, 10, fill=CARD, stroke=FRAME[0], sw=2.4)
        a, b = self.block[prev], self.block[k]
        now = lerp(a, b, part(since, 0, .22))
        pen.image(image(np.round(lerp(np.full((8, 8), 128.0), now, out))), BX, BY, side, side, crisp=True)
        pen.text(BX + side / 2, BY + side + 34, "one block", 15, INK2, 500, "middle")
        # the picture: a line sweeps over it and leaves the better version behind
        w, h = self.img.shape[1] * PK, self.img.shape[0] * PK
        pen.image(self.pics[prev], PX, PY, w, h)
        s = part(since, .05, .42, ease_in_out)
        if s > 0:
            pen.save()
            pen.clip(PX, PY, w * s, h)
            pen.image(self.pics[k], PX, PY, w, h)
            pen.restore()
            if s < 1:
                pen.line(PX + w * s, PY, PX + w * s, PY + h, FRAME[0], 3, cap="butt")
        if out < 1:
            pen.image(self.pics[0], PX, PY, w, h, 1 - out)
        r, c = SPOT
        q = 8 * PK
        ex, ey = PX + q * c, PY + q * r
        pen.line(BX + side + 7, BY - 7 + 10, ex, ey, FRAME[0], 1.6, .8)
        pen.line(BX + side + 7, BY + side - 3, ex, ey + q, FRAME[0], 1.6, .8)
        pen.rect(ex - 1, ey - 1, q + 2, q + 2, 0, stroke=FRAME[0], sw=2.6)
        # the patterns on their way to the block
        for a0, kk, idx in fly:
            f = ease_in_out((t - a0 + .42) / .42)
            first = self.when[idx - 1][1] if idx else 0
            for i in range(first, kk):
                x, y = self.cell(i)
                tx, ty = BX + side / 2 - CELL / 2, BY + side / 2 - CELL / 2
                px, py = lerp(x, tx, f), lerp(y, ty, f) - 60 * math.sin(math.pi * f)
                z = 1 + .9 * math.sin(math.pi * f)
                sz = CELL * z
                pen.image(self.pat[self.zz[i]], px + CELL / 2 - sz / 2, py + CELL / 2 - sz / 2, sz, sz, 1 - .5 * part(f, .8, 1), crisp=True)
                pen.rect(px + CELL / 2 - sz / 2, py + CELL / 2 - sz / 2, sz, sz, 3, stroke=FRAME[0], sw=2.6, sa=1 - .5 * part(f, .8, 1))
        # numbers
        y = 604
        pen.digits(40, y, str(k), 40, FRAME_TEXT[0], 700, display=True, a=out)
        x = 40 + (60 if k > 9 else 35)
        pen.text(x, y, "of 64 numbers per block", 18, INK2, 500, a=out)
        name = next((RATIO[j] for j in (10, 6, 3, 1) if k == j), None)
        if name:
            pen.text(BX + side / 2, y, name, 40, INK, 700, "middle", a=out * part(since, 0, .2), display=True)
        if k:
            pen.text(PX, y, "PSNR", 18, INK2, 500, a=out)
            pen.digits(PX + 56, y, f"{self.psnr[k]:.1f}", 40, INK, 700, display=True, a=out)
            pen.text(PX + 150, y, "dB", 18, INK2, 500, a=out)
        pen.text(PX + w, y, "from the words of the processor", 15, INK2, 400, "end")


def scene() -> Film:
    z = Zones()
    return begin_at(Film(z.draw, z.end, 676), dict((k, a) for a, k in z.when)[10] + 1.0)      # ten of 64
