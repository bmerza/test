# Maze Runner

A tiny Python playground for writing maze-solving "robots".

The robot lives on a grid loaded from a plain-text file. It can only move forward,
turn left or right, and peek at the cells directly ahead, to its left and to its
right. Your job is to implement the algorithm that gets it from `S` to `E` —
without walking into walls.

The maze is rendered in the terminal with ANSI colors and directional arrows, so
you can watch your algorithm think one step at a time.

![Python](https://img.shields.io/badge/python-3.6%2B-blue)

## Requirements

- Python 3.6 or newer
- A terminal that supports ANSI escape codes and UTF-8 (for the arrows `↑ ← → ↓`)
- No third-party dependencies

## Run

```bash
python3 main.py                       # sample maze, one frame per second
python3 main.py --delay 0.1           # same maze, faster
python3 main.py custom-maze.txt -d 0  # your maze, no delay
```

| Argument | Default | Description |
|----------|---------|-------------|
| `maze` | `maze.txt` | maze file to load |
| `-d`, `--delay SECONDS` | `1.0` | seconds between frames; `0` disables the animation |
| `-s`, `--max-steps N` | `1000` | algorithm calls before giving up |

Exit codes: `0` when the exit is reached, `1` on a wall hit or step limit, `2`
for an unreadable or invalid maze file.

The demo runs the algorithm from `algo.py`. Reaching `E` is reported as a win
instead of a traceback, and a wrong algorithm is stopped by the step limit
instead of spinning forever.

## Maze format

A maze is a text file where every character is one cell:

| Character | Meaning      |
|-----------|--------------|
| `X`       | Wall         |
| `S`       | Start        |
| `E`       | Exit         |
| space     | Empty cell   |

`maze.txt`:

```text
       XXXXXXXXXXX
       X   X XX  X
       X XEX  X XX
       X XXXX X  X
       X         X
       X X X XXXXX
       X X X XXX X
       X XSX     X
       XXXXXXXXXXX
```

Rows must all have the same width. A maze must contain exactly one `S` and at
least one `E`; the loader rejects anything else — uneven rows, unknown
characters, a missing start — with an error naming the offending row and
column. LF and CRLF line endings both work, and no leading blank line is needed
anymore (the original loader had that quirk; see
[Why the engine was refactored](#why-the-engine-was-refactored)).

If you want to build boards in your own scripts or tests, use
`maze.load_from_file(path)` or `maze.parse_maze(text)`.

## Writing an algorithm

Implement `algo(board)` in `algo.py`. The default stub just walks forward:

```python
from maze import Board, Cell


def algo(board: Board) -> None:
    board.move()
```

A right-hand wall follower that escapes the sample maze:

```python
from maze import Board, Cell


def algo(board: Board) -> None:
    if board.get_cell_right() is not Cell.WALL:
        board.turn_right()
        board.move()
    elif board.get_cell_ahead() is not Cell.WALL:
        board.move()
    else:
        board.turn_left()
```

`move()` raises `WallHit` or `ExitReached`; the game loop catches them and turns
them into a result, so your algorithm should not catch them. The right-hand rule
solves simply-connected mazes; on a maze with islands it can loop, which is what
`--max-steps` is for.

## Board API

| Member | Description |
|--------|-------------|
| `board.position` | Current `(row, column)` |
| `board.heading` | Current `Heading` (`UP`, `DOWN`, `LEFT`, `RIGHT`) |
| `board.move()` | Step one cell forward; raises `WallHit` or `ExitReached` |
| `board.turn_left()` / `board.turn_right()` | Rotate 90° in place |
| `board.get_cell_ahead()` | `Cell` in front of the robot |
| `board.get_cell_left()` / `board.get_cell_right()` | `Cell` to the side |
| `board.get_coordinates_ahead()` / `_left()` / `_right()` | Neighbouring coordinates |
| `board.get_cell_at((row, column))` | `Cell` at absolute coordinates |

Cells are `Cell.WALL`, `Cell.CLEAR`, `Cell.START` and `Cell.EXIT`, compared by
identity (`cell is Cell.WALL`). Coordinates outside the board read as
`Cell.WALL`, so a malformed border cannot crash a run. Display data lives in
`maze.CELL_SYMBOLS` and `maze.HEADING_ARROWS` if you want to customize the
rendering.

## Project structure

```text
.
├── maze.py       # Cell, Heading, Board, maze parser, rendering
├── main.py       # command line and game loop
├── algo.py       # your algorithm — the only file you need to edit
├── maze.txt      # example maze
├── test_maze.py  # unit tests
├── LICENSE       # GNU GPL v3.0
└── README.md
```

## Why the engine was refactored

The first version was a single-file exercise that only ran as
`python3 main.py`. It worked for the demo, but several of its shortcuts turned
into real defects as soon as the project became public and testable. This
section records exactly what was wrong and what replaced it.

| Before | Why it was a problem | Now |
|--------|----------------------|-----|
| `main.py` imported `algo`, and `algo.py` imported `Board`/`Cell` from `main` | Circular import. Running the script loaded `main` twice, as `__main__` and as `main`, so two separate copies of every class existed. `import main` failed with `ImportError`, which made the project impossible to test or reuse. | The model lives in `maze.py`: `main.py` → `algo.py` → `maze.py` is a one-way dependency. |
| `Cell` defined `__eq__` but no `__hash__` | Python sets `__hash__ = None` when `__eq__` is defined, so cells were unhashable (`hash(Cell.WALL)` raised `TypeError`), and comparing a cell with anything that is not a cell crashed. The custom equality existed only to paper over the duplicated classes. | `Cell` is a plain enum compared by identity; ANSI colors moved out of the model into `CELL_SYMBOLS` / `HEADING_ARROWS`. |
| The loader read the file one character at a time and discarded the first character | Every maze had to start with a dummy blank line. Uneven rows and unknown characters were silently accepted, and the loader appended an extra empty row at the bottom. | `parse_maze()` uses `splitlines()` and validates row widths, characters, the single start and the exit, with row/column in the error message. |
| `move()` raised `Exception("We just hit a wall!")` and `Exception("Congratulations!")` | Generic exceptions used as control flow: a finished run printed a traceback, and callers could not tell a win from a crash. | `WallHit` and `ExitReached` carry the meaning; `main.py` catches them and prints a one-line result with a proper exit code. |
| `while True: algo(board)` | A wrong algorithm spun forever at one frame per second. | `--max-steps` (default 1000) stops runaway runs. |
| `render()` called `print()` once per cell, about 190 writes per frame, and scrolled the terminal | Slow and flickery output, with `sleep(1)` hardcoded inside the renderer. | One `"\n".join(...)` and one `sys.stdout.write` per frame, cursor-home redraw, configurable `--delay`. |
| Five methods each repeated a four-branch `if`/`elif` over the heading | Duplicated direction math in about 60 lines, easy to get wrong when adding a direction. | Direction vectors plus `Heading.turned()` with modulo rotation, about 15 lines. |
| `play(filename, algo)` | The parameter shadowed the imported `algo` module. | The parameter is `algorithm`, and the maze path, delay and step limit come from `argparse`. |

The exercise itself is unchanged: `algo.py` still only steers the robot.
Existing algorithms keep working after changing their import from
`from main import Board, Cell` to `from maze import Board, Cell`.

## Tests

```bash
python3 -m unittest -v
```

The suite covers maze parsing and validation (including CRLF files and ragged
rows), bounds handling, turning and relative lookups, the `WallHit` /
`ExitReached` contract, CLI error codes, and a full right-hand-rule run on
`maze.txt`.

## Contributing

Ideas that fit the spirit of the project: more sample mazes, a dead-end trap, a
maze generator, or a set of algorithms (wall follower, BFS, Tremaux). Open an
issue or send a pull request.

## License

Copyright (C) 2019 bmerza.

This program is free software: you can redistribute it and/or modify it under
the terms of the GNU General Public License as published by the Free Software
Foundation, either version 3 of the License, or (at your option) any later
version.

This program is distributed in the hope that it will be useful, but **without
any warranty**; without even the implied warranty of merchantability or fitness
for a particular purpose. See the [GNU General Public License](LICENSE) for more
details.

You should have received a copy of the GNU General Public License along with
this program. If not, see <https://www.gnu.org/licenses/>.
