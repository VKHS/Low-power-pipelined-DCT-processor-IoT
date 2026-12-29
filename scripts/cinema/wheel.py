"""07_one_adder_pair: stage 2 in slow motion.

Four registers as the four seats of a wheel.  A word waits one round for its partner; the sum leaves at once,
the difference takes the seat that has just become free and waits its own round.  On the right the seats over
time: every seat always has a passenger.  Words, values and clocks from the trace of the cycle-accurate model.
"""
from __future__ import annotations

import math

import numpy as np

from figs.colors import CARD, EDGE, FRAME, FRAME_PALE, FRAME_SOFT, GROUND, INK, INK2, LINE, PANEL, TEXT

from . import machine8 as M
from .clockwork import FRAMES
from .kit import Film, Pen, ease_in, ease_out, lerp, mix, smooth

CLOCK = 0.80
START = 67                                              # phase 0 of stage 2 in steady state (first word of a blue frame)
CX, CY, R, N = 330, 316, 146, 4
GX, GY = 330, 560
GAP = 112
CW, CH = 66, 54
NAMES = "ABCD"


def card(pen: Pen, x, y, w, scale=1.0, a=1.0, waits=False):
    """A word: the bars say which samples are in it, up when added, down when subtracted."""
    if a <= 0:
        return
    f = w.frame % 2
    pen.save()
    pen.move(x, y)
    pen.zoom(scale)
    if a < 1:
        pen.layer(a)
    col = FRAME[f]
    pen.rect(-CW / 2, -CH / 2, CW, CH, 11, fill=CARD, stroke=col, sw=2.4)
    s = "x" + "′″"[w.stage - 1] + str(w.index)
    pen.text(0, CH / 2 - 7, s, 15, INK, 700, "middle")
    m = np.abs(w.recipe).max()
    p = (CW - 16) / 8
    y0 = -9.5
    pen.line(-(CW - 16) / 2, y0, (CW - 16) / 2, y0, col, 1.0, .45, cap="butt")
    for i, v in enumerate(w.recipe):
        if abs(v) > .04 * m:
            h = 11.5 * abs(v) / m
            pen.rect(-(CW - 16) / 2 + p * (i + .14), y0 - (h if v > 0 else 0), p * .72, h, 0, fill=col, a=1 if v > 0 else .55)
    if a < 1:
        pen.restore()
    pen.restore()


class Wheel:
    def __init__(self):
        self.m = M.Machine8(FRAMES[:2], repeat=9)
        self.tr = self.m.tr

    def held(self, t: int, reg: str):
        return self.tr.registers[t][reg][0]

    def flies(self, t: int) -> bool:
        return 4 <= (t - 3) % 8 < 7

    # ------------------------------------------------------------------ the wheel
    def draw(self, pen: Pen, sec: float):
        tau = START + sec / CLOCK
        t = int(math.floor(tau))
        go = M.step(tau - t)
        pen.rect(0, 0, 1200, 676, fill=GROUND)
        pen.text(40, 52, "One adder pair, four seats", 30, INK, 700, display=True)
        pen.text(40, 81, "The sum leaves at once. The difference takes the free seat and waits its round.", 17, TEXT)
        # line and wheel
        pen.line(-10, GY, 740, GY, LINE, 2.6)
        step = 360 / N
        pen.circle(CX, CY, R + 44, fill=PANEL)
        pen.save()
        pen.move(CX, CY)
        pen.turn(step * (t + go))
        for k in range(48):
            a, b = M.on_circle(0, 0, R + 44, 7.5 * k), M.on_circle(0, 0, R + 50, 7.5 * k)
            pen.line(*a, *b, LINE, 5, cap="butt")
        pen.circle(0, 0, R + 44, stroke=LINE, w=2)
        pen.circle(0, 0, R, stroke=EDGE, w=9)
        pen.restore()
        for k in range(N):                               # seats: they keep their letter while they go round
            ang = M.seat_angle(k + go, N)
            x, y = M.on_circle(CX, CY, R, ang)
            pen.rect(x - 40, y - 34, 80, 68, 17, fill=GROUND, stroke=LINE, sw=1.8)
            lx, ly = M.on_circle(CX, CY, R - 62, ang)
            pen.text(lx, ly + 6, NAMES[(t - 1 - k) % N], 17, INK2, 700, "middle")
        # adder pair
        heat, fr = 0.0, 0
        for c in (t, t - 1):
            if self.flies(c):
                d = tau - c - M.HALF
                h = smooth((d + .16) / .16) if -.16 < d < 0 else (1 - smooth(d / .75) if 0 <= d < .75 else 0)
                if h > heat:
                    heat, fr = h, self.held(c, "O1").frame % 2
        if heat > 0:
            pen.halo(GX, GY, 80, FRAME[fr], .42 * heat)
        pen.circle(GX, GY, 34, fill=mix(CARD, FRAME_SOFT[fr], heat), stroke=mix(LINE, FRAME[fr], heat), w=2.4 + heat)
        for k in range(8):
            pen.arc(GX, GY, 44, -90 + 45 * k + 4, 37, INK2 if k in (4, 5, 6) else EDGE, 4.6, cap="butt")
        px, py = M.on_circle(GX, GY, 44, -90 + 45 * ((t + go - 3) % 8))
        pen.circle(px, py, 6, fill=INK, stroke=GROUND, w=2)
        pen.line(GX - 12, GY - 5, GX + 12, GY - 5, INK, 4, cap="butt")
        pen.line(GX, GY - 17, GX, GY + 7, INK, 4, cap="butt")
        pen.line(GX - 12, GY + 15, GX + 12, GY + 15, INK, 4, cap="butt")
        self.cards(pen, t, go)
        self.roll(pen, t + go)

    def seat(self, k: float):
        return M.on_circle(CX, CY, R, M.seat_angle(k, N))

    def cards(self, pen, t, go):
        for k in range(N - 1):                           # those that only ride
            card(pen, *self.seat(k + go), self.held(t, f"F4.{k}"))
        old, new = self.held(t, "F4.3"), self.held(t, "O1")
        # words on the line: those of stage 1 still to come, those that have left
        for k in range(1, 4):
            w = self.held(t + k, "O1")
            card(pen, GX - GAP * (k + 1 - go), GY, w)
        for k in range(0, 4):
            w = self.held(t - k, "O2")
            x = GX + GAP * (k + 1 + go)
            card(pen, x, GY, w, a=1 - smooth((x - 640) / 80))
        gate = (GX, GY)
        if self.flies(t):
            if go < .5:
                q = 1 - .42 * ease_in(2 * go)
                card(pen, *lerp((GX - GAP, GY), gate, smooth(2 * go)), new, q)
                card(pen, *lerp(self.seat(N - 1 + go), gate, smooth((go - .12) / .38)), old, q)
            else:
                f = 2 * go - 1
                s, d = self.held(t + 1, "O2"), self.held(t + 1, "F4.0")
                q = .58 + .42 * ease_out(f)
                card(pen, *lerp(gate, (GX + GAP, GY), ease_out(f)), s, q)
                card(pen, *lerp(gate, self.seat(go - 1), smooth((go - .5) / .32)), d, q)
        else:                                            # nobody to meet: one gets off, the next one gets on
            w1, w2 = self.held(t + 1, "O2"), self.held(t + 1, "F4.0")
            off, on = (CX + 40, CY + R + 66), (CX - 40, CY + R + 66)
            if go < .5:
                card(pen, *lerp((GX - GAP, GY), on, smooth(2 * go)), new)
                card(pen, *lerp(self.seat(N - 1 + go), off, smooth((go - .22) / .28)), old)
            else:
                card(pen, *lerp(off, (GX + GAP, GY), smooth(2 * go - 1)), w1)
                card(pen, *lerp(on, self.seat(go - 1), smooth((go - .5) / .30)), w2)

    # ------------------------------------------------------------------ the seats over time
    def roll(self, pen, tau):
        x0, x1, now, px = 790, 1164, 1118, 37.0
        rows = [182 + 62 * k for k in range(4)]
        pen.text(x0, 150, "The seats over time: never empty", 17, INK, 650)
        pen.save()
        pen.clip(x0, 160, x1 - x0, 420)
        for k, y in enumerate(rows):
            pen.rect(x0, y - 2, x1 - x0, 48, 0, fill=PANEL)
        t = int(math.floor(tau))
        for c in range(t - 16, t + 1):
            w = self.held(c + 1, "F4.0") if c >= 0 else None
            if w is None:
                continue
            y = rows[c % N]
            a = now - (tau - (c + .5)) * px
            b = min(now, now - (tau - (c + N + .5)) * px)
            if a >= now or b <= x0:
                continue
            f = w.frame % 2
            diff = w.stage == 2
            pen.rect(a + 1.5, y, b - a - 3, 44, 7, fill=FRAME_PALE[f] if diff else FRAME[f])
            if b - a > 46 and min(b, x1) - max(a, x0) > 30:
                mid = (max(a, x0) + min(b, now)) / 2
                pen.text(mid, y + 28, ("x″" if diff else "x′") + str(w.index), 16, INK if diff else "#ffffff", 700, "middle", a=smooth((b - a - 46) / 20))
        y = rows[-1] + 84
        pen.rect(x0, y - 2, x1 - x0, 30, 0, fill=PANEL)
        for c in range(t - 16, t + 1):
            if c >= 0 and self.flies(c):
                a = now - (tau - c) * px
                b = min(now, a + px)
                if a < now:
                    pen.rect(a + 1.5, y, b - a - 3, 26, 5, fill=INK2)
        pen.restore()
        pen.line(now, 164, now, y + 34, INK, 2.4)
        pen.circle(now, 164, 5, fill=INK)
        for k, y1 in enumerate(rows):
            pen.text(x0 - 14, y1 + 28, NAMES[k], 17, INK2, 700, "end")
        cy = y + 13
        pen.circle(x0 - 21, cy, 12, fill=CARD, stroke=LINE, w=1.8)
        pen.line(x0 - 26, cy - 2, x0 - 16, cy - 2, INK, 2, cap="butt")
        pen.line(x0 - 21, cy - 7, x0 - 21, cy + 3, INK, 2, cap="butt")
        pen.line(x0 - 26, cy + 6, x0 - 16, cy + 6, INK, 2, cap="butt")
        pen.rect(x0, 548, 22, 16, 4, fill=FRAME[0])
        pen.text(x0 + 30, 562, "word from stage 1", 15, INK2)
        pen.rect(x0 + 186, 548, 22, 16, 4, fill=FRAME_PALE[0])
        pen.text(x0 + 216, 562, "difference", 15, INK2)


def scene() -> Film:
    w = Wheel()
    return Film(w.draw, 16 * CLOCK, 676)
