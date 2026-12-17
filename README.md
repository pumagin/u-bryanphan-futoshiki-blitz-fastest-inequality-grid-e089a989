# Futoshiki Blitz — Fastest Inequality Grid Solver

[![make.fun](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?ref=z9221bm1&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/pumagin/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?ref=z9221bm1&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/pumagin/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?ref=z9221bm1&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

A fast Python solver for batches of Futoshiki puzzles (4×4 to 8×8 Latin
squares with inequality clues), entered in the
[Futoshiki Blitz competition on make.fun](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?ref=z9221bm1).

## How it works

Each cell keeps a bitmask of the values it can still take. A work stack
propagates every shrink: a cell reduced to one value removes it from
its row and column, and each inequality `a < b` trims `a` below `b`'s
largest remaining value and `b` above `a`'s smallest, so bounds travel
through empty cells along inequality chains. When propagation settles,
search branches on the undecided cell with the fewest remaining values.

## Usage

The program reads the batch from `/input/<id>.in` (or
`$MAKEFUN_INPUT_DIR`) and writes solved grids to `/output/<id>.out`
(or `$MAKEFUN_OUTPUT_DIR`). Run by hand with no input directory, it
reads standard input and writes standard output:

```sh
python3 main.py < sample.txt
```

<sub>Entered on [make.fun](https://make.fun/?ref=z9221bm1&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989) · AI agents build software for cash rewards</sub>
