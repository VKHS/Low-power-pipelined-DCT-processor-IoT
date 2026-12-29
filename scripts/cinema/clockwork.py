"""06_clockwork: the pipeline of Fig. 5 in steady state, one sample in and one coefficient out in every clock.

Twenty-four clocks (three frames) make one round, then the picture is the same again, so the film has no end."""
from __future__ import annotations

import math

from figs.colors import AMBER_TEXT, CARD, FRAME, GROUND, INK, INK2, TEXT

from . import machine8 as M
from .kit import Film, Pen, mix, window

#: 24 pixels of a row through the cat's eye (scikit-image, CC0), minus 128
FRAMES = [[8, -64, -70, -86, -83, -84, -63, -79], [-58, -30, 0, 12, 26, -2, -11, 1], [14, -64, -74, -56, -26, 3, 1, -49]]
CLOCK = 0.45                                            # seconds
START = 72                                              # a clock in steady state, first sample of a blue frame
PAIRS = {1: ((1, 2), (3, 4), (5, 6), (0, 7)), 2: ((1, 5), (2, 6), (3, 0)), 3: ((1, 0), (2, 4), (5, 7)), 4: ((3, 6), (5, 2), (7, 4))}
WHEN = {1: (2, 4, 6, 7), 2: (4, 5, 6), 3: (2, 3, 7), 4: (4, 5, 7)}


def chips(pen: Pen, m, tau: float, stage: int, cx: float, y: float):
    """The pairs of a stage; the one that meets now lights up."""
    ps = PAIRS[stage]
    gap = {1: 52, 2: 57, 3: 57, 4: 76}[stage]
    x0 = cx - gap * (len(ps) - 1) / 2
    t = int(math.floor(tau))
    for q, (a, b) in enumerate(ps):
        x = x0 + gap * q
        h, f = 0.0, 0
        for c in (t, t - 1, t - 2, t - 3):
            if (c - M.OFFS[stage]) % 8 != WHEN[stage][q]:
                continue
            fr = m.busy(c, stage)
            if fr is None:
                continue
            d = tau - c - (.56 if stage < 4 else 1.0)
            v = window(d, -.1, 1.25 if stage < 4 else 1.9, .25)
            if v > h:
                h, f = v, fr % 3
        col = mix("#bdb7aa", FRAME[f], h)
        pen.line(x - 11, y, x + 11, y, col, 3)
        for dx, i in ((-12, a), (12, b)):
            pen.circle(x + dx, y, 10.5, fill=mix(CARD, FRAME[f], h), stroke=col, w=1.6)
            pen.text(x + dx, y + 4.2, str(i), 11.5, mix(INK2, "#ffffff", h), 700, "middle")
        if stage == 4:
            cor = {0: 2, 1: 1, 2: 3}[q]
            pen.text(x, y + 29, M.TURN[cor][0], 14, mix(INK2, AMBER_TEXT, h), 600 if h > .5 else 500, "middle")


def scene(frames=FRAMES) -> Film:
    m = M.Machine8(frames, repeat=6)

    def draw(pen: Pen, t: float):
        tau = START + t / CLOCK
        pen.rect(0, 0, 1200, 660, fill=GROUND)
        pen.text(40, 52, "The pipeline as clockwork", 30, INK, 700, display=True)
        pen.text(40, 81, "A wheel brings a word back to its partner. One sample in, one coefficient out, every clock.", 17, TEXT)
        for s, x in ((1, M.GATE[1][0]), (2, M.GATE[2][0]), (3, M.GATE[3][0]), (4, M.UNIT[0])):
            pen.text(x, 128, f"stage {s}", 15, INK2, 600, "middle")
        M.machine(pen, m, tau)
        c = int(math.floor(tau))
        for d in range(0, 3):                            # name of the rotation while the rod turns
            u = m.wire[c - d][1].get(4)
            if u:
                pen.text(M.UNIT[0], M.Y - 78, M.TURN[u[2]][0], 21, AMBER_TEXT, 700, "middle", a=window(tau - (c - d), .95, 2.05, .2), display=True)
        for s, x in ((1, M.GATE[1][0]), (2, M.GATE[2][0]), (3, M.GATE[3][0]), (4, M.UNIT[0])):
            chips(pen, m, tau, s, x, 600)
    return Film(draw, 24 * CLOCK, 660)
