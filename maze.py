"""Core maze model: cells, headings, board state and text parsing."""

import enum
import sys
import time
from typing import Dict, List, Optional, Tuple

Coordinate = Tuple[int, int]


class Cell(enum.Enum):
    """One maze cell.

    Cells carry no display data: compare them by identity (`cell is Cell.WALL`)
    and let the renderer decide how to draw them.
    """

    WALL = "wall"
    CLEAR = "clear"
    START = "start"
    EXIT = "exit"


class Heading(enum.Enum):
    """Direction the robot faces.

    Values are clockwise indices, so turning is a modulo operation.
    """

    UP = 0
    RIGHT = 1
    DOWN = 2
    LEFT = 3

    def turned(self, quarter_turns: int) -> "Heading":
        """Return this heading rotated by 90 degrees * quarter_turns."""
        return Heading((self.value + quarter_turns) % len(Heading))


CELL_SYMBOLS: Dict[Cell, str] = {
    Cell.WALL: "\033[1;31mX\033[0;0m",
    Cell.CLEAR: " ",
    Cell.START: "\033[0;32mS\033[0;0m",
    Cell.EXIT: "\033[0;32mE\033[0;0m",
}

HEADING_ARROWS: Dict[Heading, str] = {
    Heading.UP: "\033[0;32m\033[;1m↑\033[0;0m",
    Heading.RIGHT: "\033[0;32m\033[;1m→\033[0;0m",
    Heading.DOWN: "\033[0;32m\033[;1m↓\033[0;0m",
    Heading.LEFT: "\033[0;32m\033[;1m←\033[0;0m",
}

_DELTAS: Dict[Heading, Coordinate] = {
    Heading.UP: (-1, 0),
    Heading.RIGHT: (0, 1),
    Heading.DOWN: (1, 0),
    Heading.LEFT: (0, -1),
}


class WallHit(Exception):
    """Raised by :meth:`Board.move` when the cell ahead is a wall."""


class ExitReached(Exception):
    """Raised by :meth:`Board.move` when the cell ahead is the exit."""


class Board:
    """Mutable maze state: cells, robot position, heading and rendering."""

    def __init__(
        self,
        cells: List[List[Cell]],
        position: Coordinate,
        heading: Heading = Heading.UP,
        *,
        skip_render: bool = False,
        render_delay: float = 0.0,
    ) -> None:
        self.cells = cells
        self.position = position
        self.heading = heading
        self.skip_render = skip_render
        self.render_delay = render_delay

    def turn_left(self) -> None:
        """Rotate 90 degrees counter-clockwise, in place."""
        self.heading = self.heading.turned(-1)
        self.render()

    def turn_right(self) -> None:
        """Rotate 90 degrees clockwise, in place."""
        self.heading = self.heading.turned(1)
        self.render()

    def _coordinates(self, quarter_turns: int) -> Coordinate:
        delta = _DELTAS[self.heading.turned(quarter_turns)]
        return self.position[0] + delta[0], self.position[1] + delta[1]

    def get_coordinates_ahead(self) -> Coordinate:
        return self._coordinates(0)

    def get_coordinates_left(self) -> Coordinate:
        return self._coordinates(-1)

    def get_coordinates_right(self) -> Coordinate:
        return self._coordinates(1)

    def get_cell_at(self, coordinates: Coordinate) -> Cell:
        """Return the cell at absolute coordinates; outside the board is a wall."""
        row, column = coordinates
        if 0 <= row < len(self.cells) and 0 <= column < len(self.cells[row]):
            return self.cells[row][column]
        return Cell.WALL

    def get_cell_ahead(self) -> Cell:
        return self.get_cell_at(self.get_coordinates_ahead())

    def get_cell_left(self) -> Cell:
        return self.get_cell_at(self.get_coordinates_left())

    def get_cell_right(self) -> Cell:
        return self.get_cell_at(self.get_coordinates_right())

    def move(self) -> None:
        """Step one cell forward.

        Raises :class:`WallHit` or :class:`ExitReached` instead of walking
        through walls or past the exit; the position stays unchanged.
        """
        coordinates = self.get_coordinates_ahead()
        cell = self.get_cell_at(coordinates)
        if cell is Cell.WALL:
            raise WallHit(coordinates)
        if cell is Cell.EXIT:
            raise ExitReached(coordinates)
        self.position = coordinates
        self.render()

    def render(self) -> None:
        """Draw the board once, reusing the current terminal frame."""
        if self.skip_render:
            return

        arrow = HEADING_ARROWS[self.heading]
        lines = []
        for row_index, row in enumerate(self.cells):
            line = []
            for column_index, cell in enumerate(row):
                if (row_index, column_index) == self.position:
                    line.append(arrow)
                else:
                    line.append(CELL_SYMBOLS[cell])
            lines.append("".join(line))

        # One write per frame instead of one per cell; returning to the home
        # position keeps the animation in place instead of scrolling.
        prefix = "\033[H" if sys.stdout.isatty() else ""
        sys.stdout.write(prefix + "\n".join(lines) + "\n")
        sys.stdout.flush()
        if self.render_delay > 0:
            time.sleep(self.render_delay)


_CELL_FROM_CHAR: Dict[str, Cell] = {
    "X": Cell.WALL,
    " ": Cell.CLEAR,
    "S": Cell.START,
    "E": Cell.EXIT,
}


def parse_maze(text: str) -> Board:
    """Build a board from maze text, validating its structure."""
    lines = text.splitlines()
    if not lines:
        raise ValueError("maze is empty")

    width = len(lines[0])
    if width == 0:
        raise ValueError("first maze row is empty")

    cells: List[List[Cell]] = []
    start: Optional[Coordinate] = None
    has_exit = False

    for row_index, line in enumerate(lines):
        if len(line) != width:
            raise ValueError(
                f"row {row_index + 1} has {len(line)} characters, expected {width}"
            )

        row: List[Cell] = []
        for column_index, char in enumerate(line):
            try:
                cell = _CELL_FROM_CHAR[char]
            except KeyError:
                raise ValueError(
                    f"unknown character {char!r} at row {row_index + 1}, "
                    f"column {column_index + 1}"
                ) from None

            if cell is Cell.START:
                if start is not None:
                    raise ValueError("maze contains more than one start (S)")
                start = (row_index, column_index)
            elif cell is Cell.EXIT:
                has_exit = True
            row.append(cell)
        cells.append(row)

    if start is None:
        raise ValueError("maze has no start (S)")
    if not has_exit:
        raise ValueError("maze has no exit (E)")
    return Board(cells, start)


def load_from_file(filename: str) -> Board:
    """Read and parse a maze file (UTF-8, LF or CRLF line endings)."""
    with open(filename, encoding="utf-8") as maze_file:
        return parse_maze(maze_file.read())
