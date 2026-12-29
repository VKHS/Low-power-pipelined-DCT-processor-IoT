# Animations

The processor at work, drawn from the models and the netlist of this repository. All numbers and positions are computed; nothing is drawn by hand.

| | Animation | Length | Files |
|---:|---|---:|---|
| 1 | [The pipeline, clock by clock](#1-the-pipeline-clock-by-clock) | 32 s | [SVG](01_pipeline.svg) (397 kB) · [MP4](01_pipeline.mp4) (2.4 MB) · [GIF](01_pipeline.gif) (2.7 MB) |
| 2 | [An 8 × 8 block, clock by clock](#2-an-8--8-block-clock-by-clock) | 29 s | [SVG](02_block_8x8.svg) (338 kB) · [MP4](02_block_8x8.mp4) (1.2 MB) · [GIF](02_block_8x8.gif) (1.2 MB) |
| 3 | [On the Artix-7, clock by clock](#3-on-the-artix-7-clock-by-clock) | 32 s | [SVG](03_artix7.svg) (524 kB) · [MP4](03_artix7.mp4) (1.6 MB) · [GIF](03_artix7.gif) (5.0 MB) |
| 4 | [A photograph through the Verilog](#4-a-photograph-through-the-verilog) | 9 s | [MP4](04_photograph.mp4) (414 kB) · [GIF](04_photograph.gif) (593 kB) |
| 5 | [From Loeffler's graph to the pipeline](#5-from-loefflers-graph-to-the-pipeline) | 27 s | [MP4](05_graph_to_pipeline.mp4) (3.8 MB) · [GIF](05_graph_to_pipeline.gif) (5.9 MB) |
| 6 | [The pipeline as clockwork](#6-the-pipeline-as-clockwork) | 11 s | [MP4](06_clockwork.mp4) (2.9 MB) · [GIF](06_clockwork.gif) (4.7 MB) |
| 7 | [One adder pair, four seats](#7-one-adder-pair-four-seats) | 13 s | [MP4](07_one_adder_pair.mp4) (2.4 MB) · [GIF](07_one_adder_pair.gif) (4.6 MB) |
| 8 | [One unit, three rotations, no multiplier](#8-one-unit-three-rotations-no-multiplier) | 13 s | [MP4](08_one_rotation_unit.mp4) (591 kB) · [GIF](08_one_rotation_unit.gif) (930 kB) |
| 9 | [Safe scaling](#9-safe-scaling) | 12 s | [MP4](09_safe_scaling.mp4) (534 kB) · [GIF](09_safe_scaling.gif) (896 kB) |
| 10 | [Ten of 64 numbers carry the picture](#10-ten-of-64-numbers-carry-the-picture) | 14 s | [MP4](10_ten_of_64.mp4) (1.5 MB) · [GIF](10_ten_of_64.gif) (3.2 MB) |

**Which file for what:** SVG for web pages and Markdown (sharp at every size, runs without a script), MP4 for slides and talks, GIF where neither plays. Free to use when [the paper](../README.md#citation) is cited: the code is under the [MIT license](../LICENSE), animations and figures are under [CC BY 4.0](LICENSE.md), which asks for the citation.

## 1. The pipeline, clock by clock

![The pipeline, clock by clock](01_pipeline.svg)

Three frames of eight pixels in the 8-point processor. Each card is a word in a register: its bars show how the eight samples enter it, its number is its value. The words meet in one adder pair per stage and turn in one rotation unit; after the last stage the bars are the cosines of the DCT.

* Files: [SVG](01_pipeline.svg) (397 kB) · [MP4](01_pipeline.mp4) (2.4 MB) · [GIF](01_pipeline.gif) (2.7 MB)
* Made by `python3 scripts/make_animations.py flow`, from the trace `pdct_apps.trace`, which is compared with every register of the cycle-accurate model at every clock
* Explained in [`docs/clock_by_clock.md`](../docs/clock_by_clock.md)

## 2. An 8 × 8 block, clock by clock

![An 8 × 8 block, clock by clock](02_block_8x8.svg)

Three blocks of a photograph in the 2-D processor: rows, one memory of 64 words, columns. Each new word takes the place of the word that is read in the same clock. On the right the picture is rebuilt from the coefficients.

* Files: [SVG](02_block_8x8.svg) (338 kB) · [MP4](02_block_8x8.mp4) (1.2 MB) · [GIF](02_block_8x8.gif) (1.2 MB)
* Made by `python3 scripts/make_animations.py block`, from the cycle-accurate model `pdct.pipeline2d`
* Explained in [`docs/clock_by_clock.md`](../docs/clock_by_clock.md#7-an-8--8-block)

## 3. On the Artix-7, clock by clock

![On the Artix-7, clock by clock](03_artix7.svg)

The same three frames of eight pixels on the placed design. A cell is lit while it holds or computes a bit of a frame.

* Files: [SVG](03_artix7.svg) (524 kB) · [MP4](03_artix7.mp4) (1.6 MB) · [GIF](03_artix7.gif) (5.0 MB)
* Made by `python3 scripts/make_animations.py silicon`, from the placement and the netlist simulation in `experiments/results/floorplan.json`
* Explained in [`docs/fpga.md`](../docs/fpga.md)

## 4. A photograph through the Verilog

![A photograph through the Verilog](04_photograph.gif)

A photograph of 384 × 288 pixels goes through the Verilog of the 2-D processor, pixel by pixel, and comes back from its coefficients.

* Files: [MP4](04_photograph.mp4) (414 kB) · [GIF](04_photograph.gif) (593 kB)
* Made by `python3 scripts/make_hero.py`, from a simulation of the RTL with Verilator
* Explained in [`docs/evaluation.md`](../docs/evaluation.md)

## 5. From Loeffler's graph to the pipeline

![From Loeffler's graph to the pipeline](05_graph_to_pipeline.gif)

The three ideas of the paper in one move: the rotations change places with an adder pair, three rotations become one unit, and samples that come one by one need only one adder pair per stage. The coefficients stay the same all the way.

* Files: [MP4](05_graph_to_pipeline.mp4) (3.8 MB) · [GIF](05_graph_to_pipeline.gif) (5.9 MB)
* Made by `python3 scripts/make_animations.py --film graph`; both graphs are checked against the DCT, the second half runs on the trace of the cycle-accurate model
* Explained in [`docs/implementation.md`](../docs/implementation.md#3-flow-graph)

## 6. The pipeline as clockwork

![The pipeline as clockwork](06_clockwork.gif)

Fig. 5 of the paper in steady state, without beginning or end. Every wheel is a delay line with one seat per register, every disc a word, every tile a coefficient.

* Files: [MP4](06_clockwork.mp4) (2.9 MB) · [GIF](06_clockwork.gif) (4.7 MB)
* Made by `python3 scripts/make_animations.py --film clockwork`, from the trace `pdct_apps.trace`
* Explained in [`docs/clock_by_clock.md`](../docs/clock_by_clock.md)

## 7. One adder pair, four seats

![One adder pair, four seats](07_one_adder_pair.gif)

Stage 2 in slow motion. The sum leaves at once, the difference takes the seat that has just become free. The bars of a card are the samples in the word.

* Files: [MP4](07_one_adder_pair.mp4) (2.4 MB) · [GIF](07_one_adder_pair.gif) (4.6 MB)
* Made by `python3 scripts/make_animations.py --film wheel`, from the trace `pdct_apps.trace`
* Explained in [`docs/implementation.md`](../docs/implementation.md#4-schedule-of-the-8-point-pipeline-fig-5)

## 8. One unit, three rotations, no multiplier

![One unit, three rotations, no multiplier](08_one_rotation_unit.gif)

A rotation as a chain of shifted copies of the vector, for the three Gaussian integers of Table 1. The same shifts and adders, other switches.

* Files: [MP4](08_one_rotation_unit.mp4) (591 kB) · [GIF](08_one_rotation_unit.gif) (930 kB)
* Made by `python3 scripts/make_animations.py --film rotor`, from the constants in `pdct.rotator`
* Explained in [`docs/implementation.md`](../docs/implementation.md#6-rotation-unit-and-constants)

## 9. Safe scaling

![Safe scaling](09_safe_scaling.gif)

The three sums on the way to X0, bit by bit, in words of eight bits. Every halving gives the next sum one free place, so the register is never more than full.

* Files: [MP4](09_safe_scaling.mp4) (534 kB) · [GIF](09_safe_scaling.gif) (896 kB)
* Made by `python3 scripts/make_animations.py --film bits`, from the bit-accurate model `pdct.core8`
* Explained in [`docs/implementation.md`](../docs/implementation.md#2-rounding-rules)

## 10. Ten of 64 numbers carry the picture

![Ten of 64 numbers carry the picture](10_ten_of_64.gif)

The coefficients of the 8 × 8 processor in zig-zag order, with the compression ratios of Figs. 12 and 13 of the paper: 64:1, 64:3, 64:6 and 64:10.

* Files: [MP4](10_ten_of_64.mp4) (1.5 MB) · [GIF](10_ten_of_64.gif) (3.2 MB)
* Made by `python3 scripts/make_animations.py --film zones`, from the words of the bit-accurate 8 × 8 processor, W = 12
* Explained in [`docs/results.md`](../docs/results.md#zonal-compression)

## Make them again

```bash
make animations          # the SVG files and this index
make films               # MP4 and GIF as well
python3 scripts/make_animations.py --film clockwork     # one of them
python3 scripts/make_animations.py --check
```

The films 5 to 10 are drawn by the modules in [`scripts/cinema`](../scripts/cinema) and need `pip install skia-python`, ffmpeg and gifsicle. The check compares the SVG files with a fresh drawing and `films.json` with the drawings that the films show; CI runs it. All colours are in [`scripts/figs/colors.py`](../scripts/figs/colors.py).
