#!/usr/bin/env python3
"""The moving pictures of the repository, drawn from the cycle-accurate models -> animations/

    python3 scripts/make_animations.py              # the drawings: animated SVG, and the index animations/README.md
    python3 scripts/make_animations.py flow         # one of them: flow, block, silicon
    python3 scripts/make_animations.py --film       # also MP4 and GIF of each (rsvg-convert, ffmpeg; about ten minutes)
    python3 scripts/make_animations.py --film clockwork     # one of the films 05 to 10 (skia-python, ffmpeg, gifsicle; a minute)
    python3 scripts/make_animations.py --check      # the committed files equal a fresh drawing, and the films show it

flow     01_pipeline    one 8-point DCT: every word of three frames (pdct_apps.trace)
block    02_block_8x8   an 8 x 8 block: rows, 64-word memory, columns (pdct.pipeline2d)
silicon  03_artix7      the same three frames inside the Artix-7 (experiments/results/floorplan.json)

The SVG files run in every browser, also as <img> of a README, and need no script.  A film is made by
stepping the clock of the same scene.  ``films.json`` notes the drawing that each film shows.
04_photograph comes from scripts/make_hero.py.

05 to 10 explain the method of the paper step by step: graph, clockwork, wheel, rotor, bits, zones.  They exist
as GIF and MP4 only; their scenes are the modules of scripts/cinema, and ``films.json`` notes the digest of the
sources from which each film was made.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "python"), str(ROOT / "scripts")]
OUT = ROOT / "animations"

#: 24 pixels of a row through the cat's eye (scikit-image, CC0), minus 128
FRAMES = [[8, -64, -70, -86, -83, -84, -63, -79], [-58, -30, 0, 12, 26, -2, -11, 1], [14, -64, -74, -56, -26, 3, 1, -49]]


def flow():
    from figs import flow8
    return "01_pipeline", flow8.scene(FRAMES)[0]


def block():
    from figs import block8x8
    return "02_block_8x8", block8x8.scene()


def silicon():
    from figs import silicon as s
    return "03_artix7", s.scene(FRAMES)


SCENES = {"flow": flow, "block": block, "silicon": silicon}

#: films of the method: file, module of scripts/cinema, settings of the GIF
CINEMA = {
    "graph": ("05_graph_to_pipeline", "fold", {}),
    "clockwork": ("06_clockwork", "clockwork", {}),
    "wheel": ("07_one_adder_pair", "wheel", {"gif_fps": 20}),
    "rotor": ("08_one_rotation_unit", "rotor", {"lossy": 0}),
    "bits": ("09_safe_scaling", "bits", {"lossy": 0}),
    "zones": ("10_ten_of_64", "zones", {"colours": 200}),
}

#: the index: file, title, what it shows, where it comes from, chapter that explains it
INDEX = [
    ("01_pipeline", "The pipeline, clock by clock",
     "Three frames of eight pixels in the 8-point processor. Each card is a word in a register: its bars show how the eight samples enter it, its number is its value. "
     "The words meet in one adder pair per stage and turn in one rotation unit; after the last stage the bars are the cosines of the DCT.",
     "`python3 scripts/make_animations.py flow`, from the trace `pdct_apps.trace`, which is compared with every register of the cycle-accurate model at every clock",
     "[`docs/clock_by_clock.md`](../docs/clock_by_clock.md)"),
    ("02_block_8x8", "An 8 × 8 block, clock by clock",
     "Three blocks of a photograph in the 2-D processor: rows, one memory of 64 words, columns. Each new word takes the place of the word that is read in the same clock. "
     "On the right the picture is rebuilt from the coefficients.",
     "`python3 scripts/make_animations.py block`, from the cycle-accurate model `pdct.pipeline2d`",
     "[`docs/clock_by_clock.md`](../docs/clock_by_clock.md#7-an-8--8-block)"),
    ("03_artix7", "On the Artix-7, clock by clock",
     "The same three frames of eight pixels on the placed design. A cell is lit while it holds or computes a bit of a frame.",
     "`python3 scripts/make_animations.py silicon`, from the placement and the netlist simulation in `experiments/results/floorplan.json`",
     "[`docs/fpga.md`](../docs/fpga.md)"),
    ("04_photograph", "A photograph through the Verilog",
     "A photograph of 384 × 288 pixels goes through the Verilog of the 2-D processor, pixel by pixel, and comes back from its coefficients.",
     "`python3 scripts/make_hero.py`, from a simulation of the RTL with Verilator",
     "[`docs/evaluation.md`](../docs/evaluation.md)"),
    ("05_graph_to_pipeline", "From Loeffler's graph to the pipeline",
     "The three ideas of the paper in one move: the rotations change places with an adder pair, three rotations become one unit, and samples that come "
     "one by one need only one adder pair per stage. The coefficients stay the same all the way.",
     "`python3 scripts/make_animations.py --film graph`; both graphs are checked against the DCT, the second half runs on the trace of the cycle-accurate model",
     "[`docs/implementation.md`](../docs/implementation.md#3-flow-graph)"),
    ("06_clockwork", "The pipeline as clockwork",
     "Fig. 5 of the paper in steady state, without beginning or end. Every wheel is a delay line with one seat per register, every disc a word, every tile a coefficient.",
     "`python3 scripts/make_animations.py --film clockwork`, from the trace `pdct_apps.trace`",
     "[`docs/clock_by_clock.md`](../docs/clock_by_clock.md)"),
    ("07_one_adder_pair", "One adder pair, four seats",
     "Stage 2 in slow motion. The sum leaves at once, the difference takes the seat that has just become free. The bars of a card are the samples in the word.",
     "`python3 scripts/make_animations.py --film wheel`, from the trace `pdct_apps.trace`",
     "[`docs/implementation.md`](../docs/implementation.md#4-schedule-of-the-8-point-pipeline-fig-5)"),
    ("08_one_rotation_unit", "One unit, three rotations, no multiplier",
     "A rotation as a chain of shifted copies of the vector, for the three Gaussian integers of Table 1. The same shifts and adders, other switches.",
     "`python3 scripts/make_animations.py --film rotor`, from the constants in `pdct.rotator`",
     "[`docs/implementation.md`](../docs/implementation.md#6-rotation-unit-and-constants)"),
    ("09_safe_scaling", "Safe scaling",
     "The three sums on the way to X0, bit by bit, in words of eight bits. Every halving gives the next sum one free place, so the register is never more than full.",
     "`python3 scripts/make_animations.py --film bits`, from the bit-accurate model `pdct.core8`",
     "[`docs/implementation.md`](../docs/implementation.md#2-rounding-rules)"),
    ("10_ten_of_64", "Ten of 64 numbers carry the picture",
     "The coefficients of the 8 × 8 processor in zig-zag order, with the compression ratios of Figs. 12 and 13 of the paper: 64:1, 64:3, 64:6 and 64:10.",
     "`python3 scripts/make_animations.py --film zones`, from the words of the bit-accurate 8 × 8 processor, W = 12",
     "[`docs/results.md`](../docs/results.md#zonal-compression)"),
]
KINDS = (("svg", "SVG"), ("mp4", "MP4"), ("gif", "GIF"))


def digest(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def cinema_digest(which: str) -> str:
    """Digest of the files that draw a film of scripts/cinema: its scene, what the scene imports there, the colours."""
    base, seen, todo = ROOT / "scripts" / "cinema", {}, [CINEMA[which][1], "kit"]
    while todo:
        m = todo.pop()
        if m not in seen:
            seen[m] = (base / f"{m}.py").read_text(encoding="utf-8")
            for line in re.findall(r"^from \.(\w*) import (.+)$", seen[m], flags=re.M):
                todo += [line[0]] if line[0] else [n.split(" as ")[0].strip() for n in line[1].split(",")]
    seen["colors"] = (ROOT / "scripts" / "figs" / "colors.py").read_text(encoding="utf-8")
    return hashlib.sha256("\0".join(f"{k}\0{seen[k]}" for k in sorted(seen)).encode()).hexdigest()


def size(p: Path) -> str:
    b = p.stat().st_size
    return f"{b / 1e6:.1f} MB" if b >= 1e6 else f"{b / 1e3:.0f} kB"


def index() -> str:
    """animations/README.md: what each animation shows, its files and where it comes from."""
    films = json.loads((OUT / "films.json").read_text(encoding="utf-8")) if (OUT / "films.json").exists() else {}
    files = lambda n: " · ".join(f"[{name}]({n}.{e}) ({size(OUT / f'{n}.{e}')})" for e, name in KINDS if (OUT / f"{n}.{e}").exists())         # noqa: E731
    s = ["# Animations", "",
         "The processor at work, drawn from the models and the netlist of this repository. All numbers and positions are computed; nothing is drawn by hand.", "",
         "| | Animation | Length | Files |", "|---:|---|---:|---|"]
    slug = lambda t: "".join(c for c in t.lower() if c.isalnum() or c in " -_").replace(" ", "-")                                            # noqa: E731
    for i, (n, title, *_) in enumerate(INDEX, 1):
        s.append(f"| {i} | [{title}](#{slug(f'{i}. {title}')}) | {films.get(n, {}).get('seconds', '–')} s | {files(n)} |")
    s += ["", "**Which file for what:** SVG for web pages and Markdown (sharp at every size, runs without a script), MP4 for slides and talks, GIF where neither plays. "
          "Free to use when [the paper](../README.md#citation) is cited: the code is under the [MIT license](../LICENSE), animations and figures are under "
          "[CC BY 4.0](LICENSE.md), which asks for the citation.", ""]
    for i, (n, title, what, source, chapter) in enumerate(INDEX, 1):
        s += [f"## {i}. {title}", "", f"![{title}]({n}.{'svg' if (OUT / f'{n}.svg').exists() else 'gif'})", "", what, "", f"* Files: {files(n)}", f"* Made by {source}", f"* Explained in {chapter}", ""]
    s += ["## Make them again", "", "```bash", "make animations          # the SVG files and this index", "make films               # MP4 and GIF as well",
          "python3 scripts/make_animations.py --film clockwork     # one of them",
          "python3 scripts/make_animations.py --check", "```", "",
          "The films 5 to 10 are drawn by the modules in [`scripts/cinema`](../scripts/cinema) and need `pip install skia-python`, ffmpeg and gifsicle. "
          "The check compares the SVG files with a fresh drawing and `films.json` with the drawings that the films show; CI runs it. All colours are in "
          "[`scripts/figs/colors.py`](../scripts/figs/colors.py)."]
    return "\n".join(s) + "\n"


def note_film(name: str, seconds: float, source: Path | None = None) -> None:
    """Writes the length of a film and the drawing it shows to films.json."""
    p = OUT / "films.json"
    d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    d[name] = {"seconds": round(seconds)} | ({"drawing_sha256": digest(source)} if source else {})
    p.write_text(json.dumps(dict(sorted(d.items())), indent=1) + "\n", encoding="utf-8")


def film(name: str, sc, fps: int = 30, width: int = 1920) -> None:
    """Steps the clock of a scene and encodes the pictures."""
    from figs.film import encode, palette
    height = round(width * sc.h / sc.w / 2) * 2
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)

        def one(i: int) -> None:
            svg = t / f"{i:05d}.svg"
            svg.write_text(sc.still(i / fps), encoding="utf-8")
            subprocess.run(["rsvg-convert", "-w", str(width), "-h", str(height), "-b", "white", str(svg), "-o", str(svg.with_suffix(".png"))], check=True)
            svg.unlink()
        with ThreadPoolExecutor(os.cpu_count() or 1) as ex:
            list(ex.map(one, range(int(sc.dur * fps))))
        encode(t / "%05d.png", str(fps), OUT / name, palette())
    note_film(name, sc.dur, OUT / f"{name}.svg")


def cinema(which: str) -> None:
    """Renders one of the films 05 to 10 as GIF and MP4."""
    import importlib
    from cinema import kit
    name, module, how = CINEMA[which]
    f = kit.render(importlib.import_module(f"cinema.{module}").scene, (), OUT / name, **how)
    p = OUT / "films.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d[name] = {"seconds": round(f.seconds), "source_sha256": cinema_digest(which)}
    p.write_text(json.dumps(dict(sorted(d.items())), indent=1) + "\n", encoding="utf-8")


def check(which) -> int:
    films = json.loads((OUT / "films.json").read_text(encoding="utf-8"))
    bad = 0
    for w in [w for w in which if w in CINEMA]:
        name = CINEMA[w][0]
        same = films.get(name, {}).get("source_sha256") == cinema_digest(w)
        print(f"animations/{name}.gif, .mp4: " + ("made from the present scene" if same else f"made from another version of the scene; run: python3 scripts/make_animations.py --film {w}"))
        bad += not same
    for w in [w for w in which if w in SCENES]:
        name, sc = SCENES[w]()
        p = OUT / f"{name}.svg"
        same = p.exists() and p.read_text(encoding="utf-8") == sc.animated()
        shown = same and films.get(name, {}).get("drawing_sha256") == digest(p)
        print(f"animations/{name}.svg: {'up to date' if same else 'differs; run: python3 scripts/make_animations.py'}"
              + ("" if not same else ", the films show it" if shown else "; the films show another drawing; run: python3 scripts/make_animations.py --film"))
        bad += not shown
    same = (OUT / "README.md").read_text(encoding="utf-8") == index()
    print(f"animations/README.md: {'up to date' if same else 'differs; run: python3 scripts/make_animations.py'}")
    return 1 if bad or not same else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("which", nargs="*", choices=[*SCENES, *CINEMA, []], help="flow, block, silicon; with --film also graph, clockwork, wheel, rotor, bits, zones (all when left out)")
    ap.add_argument("--film", action="store_true", help="also the MP4 and GIF files")
    ap.add_argument("--check", action="store_true", help="compare with the committed files, write nothing")
    a = ap.parse_args()
    everything = [*SCENES, *CINEMA]
    if a.check:
        return check(a.which or everything)
    OUT.mkdir(exist_ok=True)
    for w in a.which or everything:
        if w in CINEMA:
            if a.film:
                cinema(w)
                name = CINEMA[w][0]
                print("animations/" + ", ".join(f"{name}.{e} ({size(OUT / f'{name}.{e}')})" for e, _ in KINDS if (OUT / f"{name}.{e}").exists()))
            continue
        name, sc = SCENES[w]()
        (OUT / f"{name}.svg").write_text(sc.animated(), encoding="utf-8")
        if a.film:
            film(name, sc)
        print("animations/" + ", ".join(f"{name}.{e} ({size(OUT / f'{name}.{e}')})" for e, _ in KINDS if (OUT / f"{name}.{e}").exists()))
    (OUT / "README.md").write_text(index(), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
