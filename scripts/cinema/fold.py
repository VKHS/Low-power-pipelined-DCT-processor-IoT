"""05_graph_to_pipeline: the three ideas of the paper in one move.

    Loeffler's graph (Fig. 1)      ten adder pairs, three rotations in the middle of the graph
    the modified graph (Fig. 3)    the rotations change places with an adder pair and stand in the last stage
    one unit                       the three rotations fall into one
    samples in order               in each stage no two adder pairs ever work at the same time
    the pipeline (Fig. 5)          so one adder pair per stage is enough, with a line that lets words wait

Both graphs are checked against the DCT when the scene is built, the serial part runs on the trace of the
cycle-accurate model.
"""
from __future__ import annotations

import math

import numpy as np

from figs.colors import AMBER, AMBER_TEXT, CARD, DOT, FRAME, FRAME_SOFT, GROUND, INK, INK2, LINE, TEXT
from pdct import flowgraph, reference

from . import machine8 as M
from .clockwork import FRAMES
from .kit import Film, Pen, clamp, curve, ease_in, ease_out, lerp, mix, part, pulse, smooth, window
from .loop import begin_at

X0 = [8, -64, -70, -86, -83, -84, -63, -79]
TOP, PITCH = 160, 52                                    # lane 0 and the distance of two lanes
REG = ((108, 308), (338, 518), (548, 728), (790, 970))  # the four columns of the graph
TILE, OUTX = 66, 1006
Y = M.Y


def lane(i: float) -> float:
    return TOP + PITCH * i


# butterflies: (column, upper lane, lower lane, shift of the hub) in Fig. 1 and in Fig. 3
FLY = [((0, 0, 7, -45), (0, 0, 7, -36)), ((0, 1, 6, -9), (0, 1, 2, 24)), ((0, 2, 5, 27), (0, 5, 6, 24)), ((0, 3, 4, 63), (0, 3, 4, 24)),
       ((1, 0, 3, -28), (1, 0, 3, -44)), ((1, 1, 2, 28), (1, 1, 5, 0)), ((2, 0, 1, 0), (2, 0, 1, 0)), ((2, 4, 6, -28), (2, 2, 4, 0)),
       ((2, 5, 7, 28), (2, 5, 7, 0)), ((3, 4, 7, 0), (1, 2, 6, 44))]
# rotations: name in Fig. 1, name in Fig. 3, places
ROT = [("3π/16", "3π/16", (1, 4, 7, -34), (3, 4, 7, 38)), ("π/16", "−π/16", (1, 5, 6, 34), (3, 2, 5, -38)), ("3π/8", "π/8", (2, 2, 3, 0), (3, 3, 6, 0))]
OUT_A = {0: 0, 1: 4, 2: 2, 3: 6, 4: 1, 5: 3, 6: 5, 7: 7}      # lane -> coefficient, Fig. 1
OUT_B = {0: 0, 1: 4, 2: 1, 3: 6, 4: 3, 5: 7, 6: 2, 7: 5}      # Fig. 3: {0, 4, 1, 6, 3, 7, 2, 5}


def loeffler(x):
    """The graph of Fig. 1, lane by lane: what FLY and ROT of the first drawing compute."""
    v = np.array(x, float)
    for col in range(4):
        n = v.copy()
        for (c, i, j, _), _b in FLY:
            if c == col:
                up, lo = v[i], v[j]
                n[i], n[j] = up + lo, (up - lo if c != 2 or (i, j) != (5, 7) else lo + up)
                if (c, i, j) == (2, 5, 7):
                    n[5], n[7] = v[7] - v[5], v[7] + v[5]
                if (c, i, j) == (3, 4, 7):
                    n[4], n[7] = v[7] + v[4], v[7] - v[4]
        for (a, _b, (c, i, j, _), _), ang, g in zip(ROT, (3 * np.pi / 16, np.pi / 16, 3 * np.pi / 8), (1, 1, math.sqrt(2))):
            if c == col:
                n[i], n[j] = g * (v[i] * math.cos(ang) + v[j] * math.sin(ang)), g * (v[j] * math.cos(ang) - v[i] * math.sin(ang))
        if col == 3:
            n[5], n[6] = math.sqrt(2) * v[5], math.sqrt(2) * v[6]
        v = n
    return np.array([v[l] for l, _ in sorted(OUT_A.items(), key=lambda kv: kv[1])]) / math.sqrt(8)


def _way(state: int):
    """Lane l at place x, for the first (0) or the second (1) graph: straight, or through the hub of its adder pair."""
    tab = []
    for l in range(8):
        xs, ys = [TILE], [lane(l)]
        for c in range(4):
            a, b = REG[c]
            hub = next((((a + b) / 2 + p[state][3], (lane(p[state][1]) + lane(p[state][2])) / 2) for p in FLY
                        if p[state][0] == c and l in p[state][1:3]), None)
            if hub is None:
                xs += [a, b]
                ys += [lane(l)] * 2
                continue
            for p0, p1 in (((a, lane(l)), hub), (hub, (b, lane(l)))):
                for s in np.linspace(0, 1, 16):
                    m = (p0[0] + p1[0]) / 2
                    xs.append((1 - s) ** 3 * p0[0] + 3 * (1 - s) ** 2 * s * m + 3 * (1 - s) * s * s * m + s ** 3 * p1[0])
                    ys.append((1 - s) ** 3 * p0[1] + 3 * (1 - s) ** 2 * s * p0[1] + 3 * (1 - s) * s * s * p1[1] + s ** 3 * p1[1])
        tab.append((np.array(xs + [OUTX]), np.array(ys + [lane(l)])))
    return tab


WAY = (_way(0), _way(1))


# --------------------------------------------------------------------------------------- time table
CUE = dict(run1=0.8, trade=3.3, run2=6.2, one=8.5, serial=9.9, fold=15.2, stream=17.2)
RUN = 2.0                                               # a wave through the parallel graph
SER = 0.19                                              # seconds per clock, samples in order through the graph
STR = 0.20                                              # seconds per clock in the pipeline
TOTAL = 26.6


def grey(v: float) -> str:
    g = int(clamp((v + 128) / 255) * 255)
    return f"#{g:02x}{g:02x}{g:02x}"


def bar_len(v: float) -> float:
    return math.copysign(min(abs(v), 200) ** 0.55 / 200 ** 0.55, v)


class Fold:
    def __init__(self):
        x = np.array(X0, float)
        self.X = reference.dct(x[None])[0]
        assert np.allclose(loeffler(x), self.X)
        assert np.allclose(flowgraph.dct8_graph(x) * math.sqrt(2), self.X)
        self.m = M.Machine8(FRAMES[:2])
        self.DCT = [reference.dct(np.array(f, float)[None])[0] for f in FRAMES]
        self.words = self.m.tr

    # ---------------------------------------------------------------------------------- pieces
    def spokes(self, pen, xa, xb, yi, yj, hx, hy, a=1.0, w=2.0, c=LINE):
        for p, q in (((xa, yi), (hx, hy)), ((xa, yj), (hx, hy)), ((hx, hy), (xb, yi)), ((hx, hy), (xb, yj))):
            pen.path(curve(p, q), c, w, a)

    def graph(self, pen, t, f, one, fold):
        """The parallel graph: f = 0 Fig. 1, f = 1 Fig. 3; one: the rotations fall together; fold: lanes fall into one line."""
        ly = lambda i: lerp(lane(i), Y, fold)            # noqa: E731
        gx = [M.GATE[1][0], M.GATE[2][0], M.GATE[3][0], M.UNIT[0]]
        wire = mix(LINE, DOT, .5)
        for i in range(8):                               # wires: full where no adder pair takes the word, faint behind one
            pen.line(lerp(TILE, M.PORT[0], fold), ly(i), lerp(OUTX, M.OUT[0], fold), ly(i), LINE, 1.4, .35 * (1 - fold) + .1)
            ends = [lerp(TILE, M.PORT[0], fold)] + [lerp(REG[c][q], gx[c] + (-40, 40)[q], fold) for c in range(4) for q in (0, 1)] + [lerp(OUTX, M.OUT[0], fold)]
            for c in range(5):
                pen.line(ends[2 * c], ly(i), ends[2 * c + 1], ly(i), wire, 2.0, 1.0, cap="butt")
            for c in range(4):
                was, now = (float(any(p[st][0] == c and i in p[st][1:3] for p in FLY)) for st in (0, 1))
                pen.line(ends[2 * c + 1], ly(i), ends[2 * c + 2], ly(i), wire, 2.0, 1 - lerp(was, now, smooth(f)), cap="butt")
        beats = self.beats(t)
        order = sorted(range(10), key=lambda k: FLY[k][0][0])
        for k in order:
            (ca, ia, ja, da), (cb, ib, jb, db) = FLY[k]
            late = .30 if k == 9 else .04 * (k % 5)
            g = smooth(clamp((f * 1.45 - late) / 1.0))
            c = lerp(ca, cb, g)
            i, j = lerp(ia, ib, g), lerp(ja, jb, g)
            a0, b0 = REG[ca]
            a1, b1 = REG[cb]
            xa, xb = lerp(a0, a1, g), lerp(b0, b1, g)
            hx, hy = lerp((a0 + b0) / 2 + da, (a1 + b1) / 2 + db, g), (ly(i) + ly(j)) / 2
            if k == 9:
                hy += 26 * math.sin(math.pi * g) * (1 - fold)
            hx = lerp(hx, gx[cb], fold)
            xa, xb = lerp(xa, gx[cb] - 40, fold), lerp(xb, gx[cb] + 40, fold)
            self.spokes(pen, xa, xb, ly(i), ly(j), hx, hy, 1.0, 2.0, wire)
            h = beats.get(("fly", k), 0.0)
            self.hub(pen, hx, hy, h, lerp(16.5, 25, fold))
        # factors sqrt 2: on two outputs of Fig. 1, in front of two adder pairs of Fig. 3
        for la, lb, k in ((5, 4, 0), (6, 7, 1)):
            g = smooth(clamp(f * 1.35 - .2))
            x, y = lerp(880, 538, g), lerp(lane(la), lane(lb), g) - 40 * math.sin(math.pi * g) * (1 if k else -1) * .5
            al = 1 - part(fold, 0, .5)
            if al > 0:
                s = "×√2" if g < .5 else "×√2/2"
                pen.rect(x - 24, ly((y - TOP) / PITCH) - 12, 48, 24, 12, fill=CARD, a=al, stroke=DOT, sw=1.4)
                pen.text(x, ly((y - TOP) / PITCH) + 4.6, s, 12.5, INK2, 600, "middle", a=al)
        self.rotors(pen, t, f, one, fold, beats)

    def hub(self, pen, x, y, h, r):
        if h > 0:
            pen.halo(x, y, r + 20 * h, FRAME[0], .34 * h)
        pen.circle(x, y, r, fill=mix(CARD, FRAME_SOFT[0], h), stroke=mix(DOT, FRAME[0], h), w=1.8 + h)
        k = r / 25
        pen.line(x - 9 * k, y - 4 * k, x + 9 * k, y - 4 * k, INK, 3.2 * k + .4, cap="butt")
        pen.line(x, y - 13 * k, x, y + 5 * k, INK, 3.2 * k + .4, cap="butt")
        pen.line(x - 9 * k, y + 11 * k, x + 9 * k, y + 11 * k, INK, 3.2 * k + .4, cap="butt")

    def rotors(self, pen, t, f, one, fold, beats):
        ux, uy = 880, lane(4.5)
        ex, ey = M.UNIT
        order = (0, 2, 1) if f < .5 else (1, 2, 0)
        for r in order:
            na, nb, (ca, ia, ja, da), (cb, ib, jb, db) = ROT[r]
            late = (.0, .12, .24)[r]
            g = smooth(clamp((f * 1.45 - late) / 1.0))
            a0, b0 = REG[ca]
            a1, b1 = REG[cb]
            x = lerp((a0 + b0) / 2 + da, (a1 + b1) / 2 + db, g)
            y0, y1 = lane(lerp(ia, ib, g)), lane(lerp(ja, jb, g))
            lift = -30 * math.sin(math.pi * g) * (1 if r != 2 else -1.0)
            y0, y1 = y0 + lift, y1 + lift
            h = beats.get(("rot", r), 0.0)
            # the pill between its two lanes; then all pills into one round unit, then the box of the pipeline
            w, hh, cx, cy = 50.0, y1 - y0 + 40, x, (y0 + y1) / 2
            s = one
            w, hh, cx, cy = lerp(w, 124, s), lerp(hh, 124, s), lerp(cx, ux, s), lerp(cy, uy, s)
            w, hh, cx, cy = lerp(w, 152, fold), lerp(hh, 110, fold), lerp(cx, ex, fold), lerp(cy, ey, fold)
            rad = min(w, hh) / 2 if fold <= 0 else lerp(62, 32, fold)
            if s >= 1 and r != order[-1]:
                continue
            if h > 0:
                pen.rect(cx - w / 2 - 13 * h, cy - hh / 2 - 13 * h, w + 26 * h, hh + 26 * h, rad + 13 * h, fill=AMBER, a=.17 * h)
            pen.rect(cx - w / 2, cy - hh / 2, w, hh, rad, fill=mix(CARD, "#fbeed6", .55 + .45 * h), a=.95, stroke=AMBER, sw=2.2 + h)
            if s < 1:
                for yy in (y0, y1):
                    pen.circle(cx, lerp(yy, cy, s), 4.2, fill=AMBER, a=1 - s)
            lab = 1 - part(s, 0, .5)
            if lab > 0:
                ang = beats.get(("spin", r), 0.0)
                self.dial(pen, cx, cy - 11, 11, (33.75, -11.25, 22.5)[r] * ang, lab)
                pen.text(cx, cy + 19, na if g < .5 else nb, 13, AMBER_TEXT, 700, "middle", a=lab)
        if one > 0:
            c = clamp(one * 2 - 1)
            cx, cy = lerp(ux, ex, fold), lerp(uy, ey, fold)
            s, deg, name, seen = (t - CUE["serial"]) / SER, 0.0, "", 0.0
            for u in range(27):                          # samples in order: the unit turns by one angle after the other
                w = self.words.units[u].get(4)
                if w and w[2].frame == 0:
                    v = window(s - u, .7, 2.6, .5)
                    if v > seen:
                        seen, name = v, M.TURN[w[1]][0]
                        deg = M.TURN[w[1]][1] * part(s - u, .9, 1.9)
            a = c * (1 - part(fold, 0, .5))
            self.dial(pen, cx, cy - 13 * seen, 26 - 5 * seen, 360 * smooth(clamp((t - CUE["one"]) / 1.4)) + deg * 2 if fold <= 0 else 0, a)
            pen.text(cx, cy + 38, name, 19, AMBER_TEXT, 700, "middle", a=a * seen, display=True)

    @staticmethod
    def dial(pen, x, y, r, deg, a):
        """An arrow round a circle: something turns here."""
        if a <= 0:
            return
        pen.save()
        pen.move(x, y)
        pen.turn(-deg)
        pen.arc(0, 0, r, -60, 285, AMBER, max(2.0, r * .16), a)
        ex, ey = M.on_circle(0, 0, r, -60)
        k = r * .52
        pen.poly([(ex - k * .95, ey - k * .55), (ex + k * .42, ey - k * .62), (ex + k * .1, ey + k * .72)], AMBER, a)
        pen.restore()

    # ---------------------------------------------------------------------------------- what flashes when
    def beats(self, t) -> dict:
        out = {}
        for cue, st in ((CUE["run1"], 0), (CUE["run2"], 1)):
            if cue - .1 <= t <= cue + RUN + .6:
                for k, p in enumerate(FLY):
                    c, i, j, d = p[st]
                    hx = sum(REG[c]) / 2 + d
                    out["fly", k] = pulse(t, self.when(cue, hx), .12, .45)
                for r, q in enumerate(ROT):
                    c, i, j, d = q[2 + st]
                    hx = sum(REG[c]) / 2 + d
                    w = self.when(cue, hx)
                    out["rot", r] = pulse(t, w, .12, .55)
                    out["spin", r] = window(t, w - .1, w + .9, .35)
        s = (t - CUE["serial"]) / SER
        if -1 < s < 32:
            for u in range(27):
                for stage, what in self.words.units[u].items():
                    if stage < 4:
                        a = what[1]
                        if a.frame == 0:
                            i, j = sorted((what[1].index, what[2].index))
                            k = next(k for k, p in enumerate(FLY) if p[1][:3] == (stage - 1, i, j))
                            out["fly", k] = max(out.get(("fly", k), 0), pulse(s, u + .62, .16, .9))
                    elif what[2].frame == 0:
                        for r in range(3):
                            out["rot", r] = max(out.get(("rot", r), 0), pulse(s, u + 1.2, .3, 1.6))
        return out

    @staticmethod
    def when(cue, x) -> float:
        return cue + RUN * (x - TILE) / (OUTX - TILE)

    # ---------------------------------------------------------------------------------- words
    def wave(self, pen, t, cue, st):
        """Eight samples at once."""
        f = (t - cue) / RUN
        if not 0 <= f <= 1.0:
            return
        x = lerp(TILE, OUTX, f)
        for l in range(8):
            xs, ys = WAY[st][l]
            tail = np.linspace(max(TILE, x - 58), x, 9)
            yy = np.interp(tail, xs, ys)
            for q in range(8):
                pen.line(tail[q], yy[q], tail[q + 1], yy[q + 1], FRAME[0], 3 + q * .6, .06 + .06 * q, cap="butt")
        for l in range(8):
            xs, ys = WAY[st][l]
            y = float(np.interp(x, xs, ys))
            pen.circle(x, y, 12.5, fill=FRAME[0])
            k = (OUT_A if st == 0 else OUT_B)[l] if x > REG[3][1] - 40 else l
            pen.text(x, y + 4.8, str(k), 13, "#ffffff", 700, "middle")

    def serial(self, pen, t):
        """The samples one by one through the graph of Fig. 3, on the clocks of the pipeline."""
        s = (t - CUE["serial"]) / SER
        if not -1.5 < s < 30:
            return
        lane_of = {k: l for l, k in OUT_B.items()}
        hub_c = (880, lane(4.5))
        spot = lambda st, i: (REG[st][0] - 11, lane(i))  # noqa: E731
        pairs = {}
        for st in range(3):
            for p in FLY:
                c, i, j, d = p[1]
                if c == st:
                    h = (sum(REG[c]) / 2 + d, (lane(i) + lane(j)) / 2)
                    pairs[st, i], pairs[st, j] = h, h
        for (fr, st, i), w in self.words.words.items():
            if fr:
                continue
            if st == 0:
                a, b = (TILE, lane(i)), spot(0, i)
                t0, t1 = i - .7, i + .25
            elif st < 4:
                a, b = pairs.get((st - 1, i), spot(st - 1, i)), spot(st, i)
                t0, t1 = w.born - .38, w.born + .1
                if (st - 1, i) not in pairs:
                    t0 = w.born - .8
            else:
                a, b = (hub_c if i not in (0, 4) else spot(3, lane_of[i])), (OUTX - 26, lane(lane_of[i]))
                t0 = (w.parents[0].used + 2.2) if i not in (0, 4) else w.used - 2.4
                t1 = t0 + .8
            leave = w.used + .34
            if st == 4:
                leave = w.used - .9
            if s < t0:
                continue
            if s < leave:
                x, y = lerp(a, b, ease_out(clamp((s - t0) / (t1 - t0))))
                k = 1.0 if st == 0 else .6 + .4 * clamp((s - t0) / (t1 - t0))
            else:
                if st == 4:
                    goal, d = (1056, lane(lane_of[i])), .8
                elif st == 3:
                    goal, d = (hub_c, .7) if i not in (0, 1) else (None, 0)
                else:
                    goal, d = (pairs[st, i], .30) if (st, i) in pairs else (None, 0)
                if goal is None or s > leave + d:
                    continue
                x, y = lerp(b, goal, ease_in((s - leave) / d))
                k = 1 - .4 * clamp((s - leave) / d)
            r = 12.5 * k
            if st == 4:
                pen.rect(x - r, y - r, 2 * r, 2 * r, 4.5, fill=FRAME[0])
            else:
                pen.circle(x, y, r, fill=FRAME[0])
            if k > .6:
                pen.text(x, y + 4.8 * k, str(i), 13 * k, "#ffffff", 700, "middle")

    # ---------------------------------------------------------------------------------- input and output
    def ends(self, pen, t, f, fold):
        g = part(f, .25, .9)
        a_in = 1 - part(fold, 0, .6)
        for i in range(8):
            y = lerp(lane(i), Y, fold)
            if a_in > 0:
                pen.rect(TILE - 46, y - 15, 30, 30, 6, fill=grey(X0[i]), a=a_in, stroke=FRAME[0], sw=2)
        inv = {k: l for l, k in OUT_A.items()}, {k: l for l, k in OUT_B.items()}
        for k in range(8):
            l = lerp(inv[0][k], inv[1][k], g)
            y = lane(l) + (18 * math.sin(math.pi * g) * (1 if inv[1][k] > inv[0][k] else -1) if inv[0][k] != inv[1][k] else 0)
            amount, col = self.level(t, k)
            v = bar_len(self.now(t)[k]) * amount
            bx, bw = 1106, 62 * v                        # beside its lane
            cx, cy = 1022 + 21.5 * k, 214                # in the chart above the belt
            h = 62 * v
            x0, y0 = lerp(min(bx, bx + bw), cx - 7.5, fold), lerp(y - 9, cy - max(h, 0), fold)
            ww, hh = lerp(abs(bw), 15, fold), lerp(18, abs(h), fold)
            ax0, ay0, ax1, ay1 = lerp(bx, cx - 9, fold), lerp(y - 12, cy, fold), lerp(bx, cx + 9, fold), lerp(y + 12, cy, fold)
            pen.line(ax0, ay0, ax1, ay1, DOT, 1.6)
            if amount > 0:
                pen.rect(x0, y0, max(ww, .8), max(hh, .8), 3, fill=col)
            tx, ty = lerp(1032, cx, fold), lerp(y + 5.5, cy + 82, fold)
            pen.text(tx, ty, f"X{k}" if fold < .5 else str(k), lerp(15.5, 12.5, fold), INK2, 600, "middle")

    def now(self, t):
        s = (t - CUE["stream"]) / STR - 4
        fr = int(s >= 27)
        return self.DCT[fr] if t > CUE["stream"] else self.X

    def level(self, t, k):
        """How far bar k has grown, and its colour."""
        if t < CUE["trade"]:
            return part(t, CUE["run1"] + RUN - .05, CUE["run1"] + RUN + .45, ease_out), FRAME[0]
        if t < CUE["run2"] + RUN - .1:
            return 1 - part(t, CUE["run2"] - .1, CUE["run2"] + .4), FRAME[0]
        if t < CUE["serial"] - .1:
            return part(t, CUE["run2"] + RUN - .05, CUE["run2"] + RUN + .45, ease_out), FRAME[0]
        if t < CUE["stream"]:
            w = self.words.word(0, 4, k)
            gone = 1 - part(t, CUE["serial"] - .1, CUE["serial"] + .5)
            s = (t - CUE["serial"]) / SER
            back = part(s, w.used - .2, w.used + 1.8, ease_out)
            return max(gone if s < 8 else 0, back) * 1.0, FRAME[0]
        s = (t - CUE["stream"]) / STR - 4
        keep = 1 - part(t, CUE["stream"], CUE["stream"] + .5)
        fr = int(s >= 27)
        u = 19 + 8 * fr + k
        up = part(s, u - .2, u + 1.6, ease_out)
        if fr and s < u:                                 # the bar of the frame before stays until the new one comes
            return 0.0, FRAME[fr]
        return max(keep if s < 6 else 0, up), FRAME[fr]

    # ---------------------------------------------------------------------------------- counters
    def counts(self, pen, t, one, fold):
        y = 628
        pen.text(40, y + 5, "wires", 15, INK2, 500)
        for i in range(8):
            yy = lerp(y - 15.4 + 4.4 * i, y, fold)
            pen.line(90, yy, 134, yy, INK2, 1.7, cap="butt")
        self.number(pen, 148, y, 8, 1, fold)
        pen.text(262, y + 5, "adder pairs", 15, INK2, 500)
        home = {0: 0, 1: 0, 2: 0, 3: 0, 4: 1, 5: 1, 9: 1, 6: 2, 7: 2, 8: 2}
        for q, k in enumerate((0, 1, 2, 3, 4, 5, 9, 6, 7, 8)):
            x = lerp(362 + 25 * q, 362 + 25 * home[k], fold)
            self.hub(pen, x, y, 0, 10)
        self.number(pen, lerp(362 + 25 * 10, 362 + 25 * 3, fold) - 4, y, 10, 3, fold)
        pen.text(752, y + 5, "rotation units", 15, INK2, 500)
        for r in range(3):
            x = lerp(872 + 30 * r, 872, one)
            pen.rect(x - 11, y - 14, 22, 28, 11, fill="#fdf4e3", stroke=AMBER, sw=2)
            self.dial(pen, x, y, 5.6, 0, 1.0)
        self.number(pen, lerp(872 + 90, 872 + 30, one) - 8, y, 3, 1, one)

    @staticmethod
    def number(pen, x, y, a, b, f):
        g = part(f, .3, .8)
        up = 14 * g
        if g < 1:
            pen.text(x, y + 8 - up, str(a), 23, INK, 700, a=1 - g, display=True)
        if g > 0:
            pen.text(x, y + 22 - up, str(b), 23, FRAME[0], 700, a=g, display=True)

    # ---------------------------------------------------------------------------------- picture
    def draw(self, pen: Pen, t: float):
        pen.rect(0, 0, 1200, 676, fill=GROUND)
        pen.text(40, 52, "From Loeffler's graph to the pipeline", 30, INK, 700, display=True)
        for a, b, s in ((-1, CUE["trade"], "Loeffler's graph: eight samples at once, three rotations on the way."),
                        (CUE["trade"], CUE["one"], "The rotations change places with an adder pair. The coefficients stay the same."),
                        (CUE["one"], CUE["serial"], "In the last stage three rotations become one unit."),
                        (CUE["serial"], CUE["fold"], "Samples come one by one: no two adder pairs of a stage work at the same time."),
                        (CUE["fold"], CUE["stream"] + .3, "So one adder pair per stage is enough."),
                        (CUE["stream"] + .3, TOTAL + 1, "One sample in, one coefficient out, every clock.")):
            pen.text(40, 81, s, 17, TEXT, a=window(t, a, b, .28) if a > 0 else 1 - part(t, b - .28, b))
        f = part(t, CUE["trade"], CUE["trade"] + 2.5, lambda v: clamp(v))
        one = part(t, CUE["one"] + .1, CUE["one"] + 1.2)
        fold = part(t, CUE["fold"] + .15, CUE["fold"] + 1.75)
        run = t - CUE["stream"]
        if fold < 1:
            self.graph(pen, t, f, one, fold)
        if fold > 0:
            wheels = part(t, CUE["fold"] + .9, CUE["fold"] + 2.0, smooth)
            if fold < 1:
                pen.layer(part(t, CUE["fold"] + 1.0, CUE["fold"] + 1.75))
            tau = run / STR - 4
            if tau < 0:
                self.idle(pen, tau, wheels)
            else:
                M.machine(pen, self.m, min(tau, self.m.clocks - .01), wheels)
            if fold < 1:
                pen.restore()
        self.ends(pen, t, f, fold)
        self.wave(pen, t, CUE["run1"], 0)
        self.wave(pen, t, CUE["run2"], 1)
        if fold <= 0:
            self.serial(pen, t)
        self.counts(pen, t, one, fold)
        veil = max(part(t, TOTAL - .45, TOTAL), 1 - part(t, 0, .35))
        if veil > 0:
            pen.rect(0, 92, 1200, 584, fill=GROUND, a=veil)

    def idle(self, pen, tau, wheels):
        """The machine before the first sample: empty wheels turn, the samples come."""
        turn = math.floor(tau) + M.step(tau - math.floor(tau))
        M.lines(pen)
        for s, (name, cx, cy, r, n) in M.WHEEL.items():
            if wheels > 0:
                M.gear(pen, M.GATE[s][0], lerp(M.GATE[s][1], cy, max(.02, wheels)), r, n, turn, a=clamp(wheels * 1.5), scale=max(.02, wheels))
        M.seats(pen)
        M.unit_box(pen)
        for s, (gx, gy) in M.GATE.items():
            M.gate(pen, gx, gy, 0, 0, (turn - M.OFFS[s]) % 8, M.BUSY[s])
        for k in range(8):
            x = M.PORT[0] - M.PITCH * (k - turn)
            if x > -20 and x <= M.PORT[0] + 1:
                M.disc(pen, x, Y, (0, 0, k))


def scene() -> Film:
    s = Fold()
    return begin_at(Film(s.draw, TOTAL, 676), CUE["run1"] - .05)                    # the whole graph
