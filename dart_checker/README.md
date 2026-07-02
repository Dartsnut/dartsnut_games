# Dart Checker

`dart_checker` is a Dartsnut hardware diagnostic game for validating bullet and dart detection.

## Modes

- Bullet Check
  - Counts every new hit event as one bullet detection.
  - Press `A` to finish and open summary.
- Dart Check
  - Runs 4 color checks in order: `blue`, `red`, `green`, `yellow`.
  - For each color, place all 3 darts of that color on the board:
    - blue: `0,4,8`
    - red: `1,5,9`
    - green: `2,6,10`
    - yellow: `3,7,11`
  - Screen shows detection progress (`found: N/3`) and completion status.
  - Press `A` to confirm and continue (only advances when `3/3` found).
  - Press `B` to skip this color and mark it failed.

## Controls

- Mode Select:
  - `B`: switch mode
  - `A`: start selected mode
- Summary:
  - `A`: return to mode select

## Run

From repository root:

`python dart_checker/main.py`

## Font

For consistent readability across devices, place a bundled font file at:

`dart_checker/assets/font.ttf`

The game loads this file first; if it is missing, it falls back to pygame default font.
