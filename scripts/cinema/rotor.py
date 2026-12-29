"""08_one_rotation_unit: how the shared unit turns a pair of words without a multiplier.

    (p + jq)(a + jb) = a z + b jz

a and b are sums of powers of two (Table 1 of the paper), so the product is a chain of shifted copies of z,
some along the vector and some across.  The three rotations use the same shifts and adders with other switches.
Lengths and angles are those of the constants in ``pdct.rotator``; the vectors that come in are examples.
"""
from __future__ import annotations

import cmath
import math

from figs.colors import AMBER, CARD, DOT, EDGE, FRAME, GROUND, INK, INK2, LINE, PANEL, STAGE, TEXT
from pdct.rotator import MODES

from .kit import Film, Pen, clamp, ease_in_out, ease_out, lerp, mix, part, pulse, spring
from .loop import begin_at

SPAN = 4.4                                              # seconds per rotation
ORDER = (2, 1, 3)                                       # as they start in the hardware: phases 4, 5 and 7
COMES = {2: 19.0, 1: 63.0, 3: 13.0}                     # angle of the vector that comes in
OX, OY, RAD = 84, 612, 440
ALONG, ACROSS = AMBER, STAGE[2]
BX, BY, CELL, STEP = 706, 300, 60, 70
NAMES = {1: "−π/16", 2: "π/8", 3: "3π/16"}


def binary(v: int):
    """The shifts of Fig. 5: plain binary digits, one sign for all."""
    s = 1 if v >= 0 else -1
    return [(b, s) for b in range(7, -1, -1) if abs(v) >> b & 1]


class Rotor:
    def __init__(self):
        rot = MODES["paper"].rotations
        self.jobs = []
        for k in ORDER:
            r = rot[k]
            unit = cmath.exp(1j * math.radians(COMES[k]))
            chain, at = [], 0j
            for row, v, d in ((0, r.a, unit), (1, r.b, unit * 1j)):
                for b, s in binary(v):
                    step = s * 2 ** b * d / r.radius
                    chain.append((row, b, s, at, at + step))
                    at += step
            assert abs(at - unit * complex(r.a, r.b) / r.radius) < 1e-12
            assert sum(s * 2 ** b for row, b, s, *_ in chain if row == 0) == r.a and sum(s * 2 ** b for row, b, s, *_ in chain if row == 1) == r.b
            self.jobs.append(dict(k=k, r=r, z=unit, chain=chain, end=at, err=math.degrees(r.realised_angle - r.angle), size=1 / r.gain, copies=len(chain)))

    # ------------------------------------------------------------------ the plane
    @staticmethod
    def xy(c: complex, k: float = 1.0):
        return OX + RAD * k * c.real, OY - RAD * k * c.imag

    def draw(self, pen: Pen, sec: float):
        pen.rect(0, 0, 1200, 676, fill=GROUND)
        pen.text(40, 52, "One unit, three rotations, no multiplier", 30, INK, 700, display=True)
        pen.text(40, 81, "A rotation is a sum of shifted copies of the vector: some along it, some across it.", 17, TEXT)
        n = int(sec // SPAN) % 3
        t = sec % SPAN
        job = self.jobs[n]
        self.plane(pen)
        self.board(pen, job, t)
        self.tabs(pen, n, t)
        self.turn(pen, job, t)

    def plane(self, pen):
        """A quarter of the plane, with a mark every five degrees."""
        pen.pie(OX, OY, RAD, -90, 90, PANEL, .8)
        pen.line(OX, OY, OX + RAD + 34, OY, LINE, 2)
        pen.line(OX, OY, OX, OY - RAD - 34, LINE, 2)
        for k in range(1, 18):
            r0 = RAD - (15 if k % 3 == 0 else 8)
            a = math.radians(5 * k)
            pen.line(OX + r0 * math.cos(a), OY - r0 * math.sin(a), OX + RAD * math.cos(a), OY - RAD * math.sin(a), DOT, 1.5, .7, cap="butt")
        pen.arc(OX, OY, RAD, -90, 90, LINE, 2.6)

    def times(self, job):
        """When each copy leaves its switch."""
        n = job["copies"]
        gap = min(.30, 1.55 / n)
        return [.75 + gap * q for q in range(n)], .75 + gap * (n - 1) + .50

    def turn(self, pen, job, t):
        out = 1 - part(t, SPAN - .35, SPAN)
        z, end = job["z"], job["end"]
        starts, done = self.times(job)
        swell = lerp(1.0, 1.10, part(t, .6, .9)) if t < done + .15 else lerp(1.10, 1.0, part(t, done + .15, done + .65, lambda f: spring(f, 1.0)))
        # the vector that comes in
        came = part(t, 0.02, .5, ease_out)
        pen.layer(out)
        if came > 0:
            dim = 1 - .62 * part(t, .75, 1.3)
            pen.arrow(OX, OY, *self.xy(z, job["size"] * came), FRAME[0], 7, dim, head=24)
            x, y = self.xy(z * cmath.exp(-.085j / job["size"]), job["size"] * came * .97)
            pen.text(x, y + 6, "z", 24, FRAME[0], 700, "middle", a=came * dim, display=True)
        # the copies: from their switch to the end of the chain
        for (row, b, s, p0, p1), t0 in zip(job["chain"], starts):
            f = part(t, t0, t0 + .42, ease_in_out)
            if f <= 0:
                continue
            c = (ALONG, ACROSS)[row]
            a0, a1 = self.xy(p0, swell), self.xy(p1, swell)
            cx, cy = BX + STEP * (5 - b) + CELL / 2, BY + 92 * row + CELL / 2
            mx, my = lerp(cx, (a0[0] + a1[0]) / 2, f), lerp(cy, (a0[1] + a1[1]) / 2, f) - 70 * math.sin(math.pi * f)
            k = lerp(.25, 1.0, f)
            dx, dy = (a1[0] - a0[0]) / 2 * k, (a1[1] - a0[1]) / 2 * k
            fade = 1 - .55 * part(t, done + .5, done + .9)
            ln = 2 * math.hypot(dx, dy)
            pen.arrow(mx - dx, my - dy, mx + dx, my + dy, c, 6.5, fade, head=clamp(ln * .8, 4, 19))
        # the vector that goes out, and the angle between the two
        g = part(t, done - .05, done + .35, ease_out)
        if g > 0:
            pen.arrow(OX, OY, *self.xy(end * g, swell), INK, 8, 1.0, head=27)
            a0, a1 = math.degrees(cmath.phase(z)), math.degrees(cmath.phase(end))
            d = (a1 - a0 + 180) % 360 - 180
            h = part(t, done + .35, done + .85)
            pen.arc(OX, OY, 190, -a0, -d * h, INK, 4)
            am = math.radians(a0 + d / 2)
            r0 = 234 if job["k"] != 1 else 240
            pen.text(OX + r0 * math.cos(am), OY - r0 * math.sin(am) + 8, NAMES[job["k"]], 23, INK, 700, "middle", a=h, display=True)
            x, y = self.xy(end)
            fl = pulse(t, done + .62, .12, .5)
            if fl > 0:
                pen.halo(x, y, 34, FRAME[0], .5 * fl)
            w = part(t, done + .55, done + .95)           # the two outputs: its coordinates
            if w > 0:
                i, j = job["r"].outputs
                pen.line(x, y, x, lerp(y, OY, w), FRAME[0], 2.4, .8, dash=(6, 6))
                pen.line(x, y, lerp(x, OX, w), y, FRAME[0], 2.4, .8, dash=(6, 6))
                for px, py, k in ((x, OY + 26, i), (OX - 30, y, j)):
                    pen.rect(px - 21 * w, py - 15 * w, 42 * w, 30 * w, 7, fill=FRAME[0])
                    if w > .7:
                        pen.text(px, py + 6, f"X{k}", 17, "#ffffff", 700, "middle", a=(w - .7) / .3)
        pen.restore()

    # ------------------------------------------------------------------ the switches
    def board(self, pen, job, t):
        starts, done = self.times(job)
        off = 1 - part(t, SPAN - .35, SPAN - .05)
        pen.text(BX - 18, BY - 20, "shift", 15, INK2, 500, "end")
        for q in range(6):
            pen.text(BX + STEP * q + CELL / 2, BY - 20, f"≪ {5 - q}", 15, INK2, 500, "middle")
        for row, lab in ((0, "along"), (1, "across")):
            y = BY + 92 * row
            pen.text(BX - 18, y + CELL / 2 + 6, lab, 16, (ALONG, ACROSS)[row], 650, "end")
            pen.line(BX - 6, y + CELL / 2, BX + STEP * 6 + 4, y + CELL / 2, EDGE, 4, cap="butt")
            for q in range(6):
                b = 5 - q
                hit = next(((s, t0) for (r, bb, s, *_), t0 in zip(job["chain"], starts) if r == row and bb == b), None)
                f = part(t, hit[1] - .42, hit[1] - .10, lambda v: spring(v, 2.0)) * off if hit else 0.0
                x = BX + STEP * q
                c = (ALONG, ACROSS)[row]
                g = 3 * f
                pen.rect(x - g, y - g, CELL + 2 * g, CELL + 2 * g, 14, fill=mix(CARD, c, clamp(f)), stroke=mix(LINE, c, clamp(f)), sw=1.8)
                lab = str(2 ** b)
                if hit and hit[0] < 0 and f > .3:
                    lab = "−" + lab
                pen.text(x + CELL / 2, y + CELL / 2 + 8, lab, 22, mix("#b5afa2", "#ffffff", clamp(f)), 700, "middle", display=True)
        # the sums
        r = job["r"]
        y = BY + 208
        y += 14
        for row, x in ((0, BX), (1, BX + 128)):
            got = [(s * 2 ** b) for (rr, b, s, *_), t0 in zip(job["chain"], starts) if rr == row and t > t0 + .1]
            total = sum(got)
            pen.digits(x, y, f"{total}".replace("-", "−") if got else "0", 34, (ALONG, ACROSS)[row], 700, a=off if got else .25 * off, display=True)
            pen.text(x, y + 26, ("along", "across")[row], 15, INK2)
        a = part(t, done + .15, done + .5) * off
        pen.text(BX + 430, y, f"length ÷ {r.radius:.0f}", 26, INK, 700, "end", a=a, display=True)
        pen.text(BX + 430, y + 26, "by shifts too", 15, INK2, 400, "end", a=a)

    def tabs(self, pen, n, t):
        for q, job in enumerate(self.jobs):
            on = 0.0
            if q == n:
                on = part(t, 0, .3)
            elif q == (n - 1) % 3:
                on = 1 - part(t, 0, .3)
            x, y, w = BX + 146 * q, 124, 134
            pen.rect(x, y, w, 88, 14, fill=mix(CARD, "#fdf1dc", on), stroke=mix(LINE, AMBER, on), sw=1.8 + on)
            pen.text(x + w / 2, y + 34, NAMES[job["k"]], 23, mix(INK2, INK, on), 700, "middle", display=True)
            r = job["r"]
            pen.text(x + w / 2, y + 57, f"{r.a} {'+' if r.b > 0 else '−'} j{abs(r.b)}", 16, mix(INK2, INK, on), 600, "middle")
            pen.text(x + w / 2, y + 76, f"error {abs(job['err']):.2f}°", 12.5, INK2, 500, "middle")


def scene() -> Film:
    r = Rotor()
    return begin_at(Film(r.draw, 3 * SPAN, 676), 3 * SPAN - 1.0)                      # a finished rotation
