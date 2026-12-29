"""09_safe_scaling: the sum on the way to X0, bit by bit, in words of eight bits.

Left: the additions of the three stages with the numbers of the bit-accurate model.  After every stage the word
moves one place to the right.  The last bit leaves (it is OR-ed into its neighbour, which keeps the rounding
fair) and the sign fills the free place at the top, where the next sum may grow.
Right: the largest possible input.  The register is full after every sum, and never more than full.
"""
from __future__ import annotations

import math

import numpy as np

from figs.colors import AMBER, AMBER_TEXT, CARD, DOT, FRAME, FRAME_SOFT, GROUND, INK, INK2, LINE, PANEL, STAGE, TEXT
from pdct import core8
from pdct.core8 import Config
from pdct.fixedpoint import rno

from .clockwork import FRAMES
from .kit import Film, Pen, ease_in, ease_in_out, ease_out, lerp, mix, part, pulse, spring, window
from .loop import begin_at

W = 8
C, G = 50, 6                                            # a bit and the gap between two
X0, YA, YB, YS = 150, 176, 252, 352
RED = STAGE[2]
D = 3.35                                                # seconds per stage
END = 1.9
PRIME = ("", "′", "″", "‴")


def bits(v: int) -> list[int]:
    """Two's complement, the sign first."""
    return [(v >> (W - 1 - k)) & 1 for k in range(W)]


def place(k: float) -> float:
    return X0 + (C + G) * k


class Bits:
    def __init__(self):
        x = np.array(FRAMES[0])
        trace: dict = {}
        out = core8.dct8_fixed(x[None], Config(w=W), trace)[0]
        v = [int(a[0]) for a in trace["in"]]
        s1, s2, s3 = ([int(a[0]) for a in trace[k]] for k in ("s1", "s2", "s3"))
        h = lambda a: int(rno(a, 1))                     # noqa: E731
        # the way to X0: x0 + x7, then + x'3, then + x''1
        self.steps = [(v[0], v[7], s1[0], "x0", "x7", "x′0"), (h(s1[0]), h(s1[3]), s2[0], "x′0 ÷ 2", "x′3 ÷ 2", "x″0"), (h(s2[0]), h(s2[1]), s3[0], "x″0 ÷ 2", "x″1 ÷ 2", "X0")]
        for a, b, s, *_ in self.steps:
            assert a + b == s and -128 <= s <= 127
        assert self.steps[-1][2] == int(out[0])
        # the largest input: every sample at the end of its range
        t2: dict = {}
        core8.dct8_fixed(np.full((1, 8), -128), Config(w=W), t2)
        self.full = [abs(int(t2["in"][0][0])), abs(int(t2["s1"][0][0])), abs(int(t2["s2"][0][0])), abs(int(t2["s3"][0][0]))]
        assert self.full == [64, 128, 128, 128]

    def cell(self, pen, x, y, b, a=1.0, hot=0.0, k=1.0, free=0.0):
        if a <= .01:
            return
        q = C * k
        ox, oy = x + (C - q) / 2, y + (C - q) / 2
        fill = FRAME[0] if b else CARD
        pen.rect(ox, oy, q, q, 10 * k, fill=fill, a=a, stroke=mix(FRAME[0] if b else LINE, AMBER, max(hot, free)), sw=1.8 + 1.8 * max(hot, free))
        pen.text(x + C / 2, y + C / 2 + 8 * k, str(b), 23 * k, "#ffffff" if b else DOT, 700, "middle", a=a, display=True)

    def label(self, pen, y, name, v, a=1.0):
        pen.text(X0 - 20, y + C / 2 + 6, name, 18, INK, 600, "end", a=a)
        pen.digits(place(W) + 16, y + C / 2 + 8, f"{v}".replace("-", "−"), 22, INK2, 600, a=a)

    def draw(self, pen: Pen, t: float):
        pen.rect(0, 0, 1200, 600, fill=GROUND)
        pen.text(40, 52, "Safe scaling: one bit leaves, one place is free", 30, INK, 700, display=True)
        pen.text(40, 81, "Two words of eight bits may need nine. So every word is halved before the next adder.", 17, TEXT)
        n = min(int(t // D), 2)
        u = t - n * D
        last = n == 2
        gone = 1 - part(t, 3 * D + END - .6, 3 * D + END - .1)
        a, b, s, na, nb, ns = self.steps[n]
        ba, bb, bs = bits(a), bits(b), bits(s)
        # which stage
        for k in range(3):
            on = 1.0 if k == n else 0.0
            x = X0 + 24 + 150 * k
            pen.circle(x, 124, 15, fill=mix(CARD, FRAME_SOFT[0], on), stroke=mix(LINE, FRAME[0], on), w=2)
            pen.line(x - 5.5, 121.5, x + 5.5, 121.5, INK, 2.2, cap="butt")
            pen.line(x, 116, x, 127, INK, 2.2, cap="butt")
            pen.line(x - 5.5, 131, x + 5.5, 131, INK, 2.2, cap="butt")
            pen.text(x + 24, 130, f"stage {k + 1}", 16, mix(INK2, INK, on), 700 if on else 500)
        come = part(u, .05, .50, ease_out)
        t0, dt = .62, .125                               # the carry runs from the last bit to the first
        half = 0.0 if last else part(u, 2.05, 2.55, ease_in_out)
        rise = 0.0 if last else part(u, 2.72, 3.30, ease_in_out)
        fade = (1 - part(u, 1.95, 2.25)) * gone
        # operands
        free = (n > 0) * window(u, .0, 1.3, .3)
        for k in range(W):
            hot = pulse(u, t0 + dt * (W - 1 - k) + .05, .05, .16)
            self.cell(pen, place(k), YA, ba[k], fade if n or u > 0 else 0, hot, free=free if k == 0 else 0)
            self.cell(pen, place(k) + 46 * (1 - come), YB, bb[k], come * fade, hot, free=free * come if k == 0 else 0)
        self.label(pen, YA, na, a, fade * (part(u, 0, .25) if n == 0 else 1))
        self.label(pen, YB, nb, b, come * fade)
        pen.text(X0 - 96, YB + C / 2 + 8, "+", 26, INK2, 600, "middle", a=0)
        pen.line(X0 - 6, YS - 24, place(W) + 6, YS - 24, INK2, 2.4, fade)
        # carries
        c = 0
        for k in range(W - 1, -1, -1):
            tk = t0 + dt * (W - 1 - k)
            c_in = c
            c = (ba[k] + bb[k] + c) >> 1
            if c_in:
                f = part(u, tk - dt, tk, ease_in_out)
                al = window(u, tk - dt, tk + .28, .08) * fade
                pen.circle(lerp(place(k + 1), place(k), f) + C / 2, YS - 38 - 9 * math.sin(math.pi * f), 7.5, fill=AMBER, a=al)
        # the sum, its halving and its way up
        y = lerp(YS, YA, rise)
        for k in range(W):
            tk = t0 + dt * (W - 1 - k)
            pop = part(u, tk, tk + .16, lambda f: spring(f, 2.2))
            if pop <= 0:
                continue
            bit = bs[k]
            if half <= 0:
                self.cell(pen, place(k), y, bit, gone, k=max(.05, pop))
            elif k < W - 1:                              # one place to the right
                goal = bs[W - 2] | bs[W - 1] if k == W - 2 else bit
                self.cell(pen, place(k + half), y, goal if half > .9 else bit, gone, hot=pulse(u, 2.62, .1, .3) if k == W - 2 else 0)
            else:                                        # the last bit falls out and is OR-ed into its neighbour
                f = part(u, 2.05, 2.60, ease_in)
                self.cell(pen, place(k) + 46 * f, y + 66 * f, bit, (1 - f) * gone, k=1 - .35 * f)
        if half > 0:                                     # the sign fills the free place
            self.cell(pen, place(0), y, bs[0], half * gone, k=lerp(.4, 1, half), free=half)
            pen.text(place(0) + C / 2, YS + C + 30, "free place", 16, AMBER_TEXT, 650, "middle", a=window(u, 2.3, 3.05, .2))
            pen.text(place(W) + 20, YS + C + 52, "last bit", 16, INK2, 600, "start", a=window(u, 2.2, 2.95, .2))
        got = part(u, t0 + dt * W, t0 + dt * W + .25) * (1 - part(u, 1.95, 2.2) if not last else 1)
        self.label(pen, YS, ns, s, got * gone)
        if half > 0:
            nx = self.steps[n + 1]
            self.label(pen, y, nx[3], nx[0], part(half, .6, 1))
        # note below the sum: the rule
        pen.text(X0, 520, "÷ 2", 34, FRAME[0], 700, a=window(u, 2.0, 3.2, .2) if not last else 0, display=True)
        if last:
            f = part(u, t0 + dt * W + .1, t0 + dt * W + .5)
            pen.rect(X0 - 12, YS - 12, (C + G) * W + 18, C + 24, 16, stroke=FRAME[0], sw=3, sa=f * gone)
        self.gauge(pen, t, n, u, gone)

    # ------------------------------------------------------------------ the largest input
    def gauge(self, pen, t, n, u, gone):
        x0, x1, base, k = 770, 1160, 524, .70            # pixels per unit
        lim = base - 128 * k
        pen.text(x0, 130, "The largest input", 17, INK, 650)
        pen.rect(x0, 150, x1 - x0, lim - 150, 0, fill=RED, a=.07)
        pen.rect(x0, lim, x1 - x0, base - lim, 0, fill=PANEL)
        pen.line(x0, base, x1, base, LINE, 2)
        pen.line(x0, lim, x1, lim, RED, 2.4)
        pen.text(x1 - 8, lim - 10, "end of the register", 14.5, RED, 600, "end")
        col = (x1 - x0) / 3
        t0, dt = .62, .125
        up = part(u, t0, t0 + dt * W, ease_in_out)       # the sum grows
        dn = 0.0 if n == 2 else part(u, 2.05, 2.55, ease_in_out)
        # with scaling
        px, py = [x0], [base - 64 * k]
        for q in range(n + 1):
            a = x0 + col * q
            f = 1.0 if q < n else up
            px += [a + col * .18, a + col * (.18 + .30 * f)]
            py += [base - 64 * k, base - 64 * k * (1 + f)]
            if q < n or (u > 2.0 and n < 2):
                g = 1.0 if q < n else dn
                px += [a + col * .66, a + col * (.66 + .34 * g)]
                py += [base - 128 * k, base - lerp(128, 64, g) * k]
            elif q == n and u > t0 + dt * W:
                px.append(a + col * lerp(.48, .66, part(u, t0 + dt * W, 2.0)))
                py.append(base - 128 * k)
        for q in range(len(px) - 1):
            pen.line(px[q], py[q], px[q + 1], py[q + 1], FRAME[0], 5, gone)
        pen.circle(px[-1], py[-1], 8.5, fill=FRAME[0], stroke=GROUND, w=2, a=gone)
        # without
        qx, qy = [x0], [base - 64 * k]
        for q in range(n + 1):
            a = x0 + col * q
            f = 1.0 if q < n else up
            lo = 64 * 2 ** q
            qx += [a + col * .18, a + col * (.18 + .30 * f)]
            qy += [base - lo * k, base - lo * k * (1 + f)]
        pen.save()
        pen.clip(x0, 150, x1 - x0, base - 150)
        for q in range(len(qx) - 1):
            pen.line(qx[q], qy[q], qx[q + 1], qy[q + 1], RED, 3.4, .9 * gone, dash=(9, 8), cap="butt")
        pen.restore()
        pen.text(x0 + 6, base + 28, "÷ 2 after every sum", 15, FRAME[0], 650)
        pen.text(x1, base + 28, "without", 15, RED, 650, "end")


def scene() -> Film:
    b = Bits()
    return begin_at(Film(b.draw, 3 * D + END, 600), 3 * D + .5)                       # after the last stage
