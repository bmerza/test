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

No third-party dependencies.

## Run

```bash
python3 main.py
```

The demo uses `maze.txt` and the algorithm in `algo.py`. Each step is rendered
with a one-second delay.

Reaching the exit raises `Exception("Congratulations!")` and therefore ends the
program with a traceback — that is the intended "you win" path. Hitting a wall
raises `Exception("We just hit a wall!")`.

## Maze format

A maze is a text file where every character is one cell:

| Character | Meaning      |
|-----------|--------------|
| `X`       | Wall         |
| `S`       | Start        |
| `E`       | Exit         |
| space     | Empty cell   |

Rows are separated by newlines. All rows should have the same length, and the
maze should be fully enclosed by walls, since the robot has no bounds checks.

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

> **Note:** the loader reads and discards the first character of the file, which
> is why `maze.txt` starts with an empty line. Keep that leading blank line when
> writing your own mazes.

## Writing an algorithm

Implement `algo(board)` in `algo.py`. The default stub just walks forward:

```python
from main import Board, Cell


def algo(board: Board):
    board.move()
```

A right-hand wall follower that escapes the sample maze:

```python
from main import Board, Cell


def algo(board: Board):
    if board.get_cell_right() != Cell.WALL:
        board.turn_right()
        board.move()
    elif board.get_cell_ahead() != Cell.WALL:
        board.move()
    else:
        board.turn_left()
```

Keep the function fast: it is called in a loop until the robot reaches the exit,
gets stuck, or hits a wall.

## Board API

| Member | Description |
|--------|-------------|
| `board.position` | Current `(row, column)` |
| `board.heading` | Current `Heading` (`UP`, `DOWN`, `LEFT`, `RIGHT`) |
| `board.move()` | Step one cell forward (raises on wall or exit) |
| `board.turn_left()` / `board.turn_right()` | Rotate 90° in place |
| `board.get_cell_ahead()` | `Cell` in front of the robot |
| `board.get_cell_left()` / `board.get_cell_right()` | `Cell` to the side |
| `board.get_coordinates_ahead()` / `_left()` / `_right()` | Neighbouring coordinates |
| `board.get_cell_at((row, column))` | `Cell` at absolute coordinates |

Cells are `Cell.WALL`, `Cell.CLEAR`, `Cell.START` and `Cell.EXIT`. Each one
carries its own ANSI-colored representation, which is why the board renders
itself simply by printing cells.

## Project structure

```text
.
├── main.py    # Cell/Heading/Board, maze loader, renderer, game loop
├── algo.py    # your algorithm — the only file you need to edit
├── maze.txt   # example maze
├── LICENSE    # GNU GPL v3.0
└── README.md
```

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
