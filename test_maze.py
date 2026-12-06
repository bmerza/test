"""Tests for the maze engine, parsing and the game loop."""

import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

import main
from maze import (
    Board,
    Cell,
    ExitReached,
    Heading,
    WallHit,
    load_from_file,
    parse_maze,
)

MAZE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "maze.txt")

SIMPLE_MAZE = "\n".join(
    [
        "XXXXX",
        "XS  X",
        "X X X",
        "X  EX",
        "XXXXX",
    ]
)


def wall_follower(board: Board) -> None:
    """Right-hand rule: keep the wall on the right."""
    if board.get_cell_right() is not Cell.WALL:
        board.turn_right()
        board.move()
    elif board.get_cell_ahead() is not Cell.WALL:
        board.move()
    else:
        board.turn_left()


class ParseMazeTests(unittest.TestCase):
    def test_finds_start_and_dimensions(self):
        board = parse_maze(SIMPLE_MAZE)
        self.assertEqual(board.position, (1, 1))
        self.assertIs(board.heading, Heading.UP)
        self.assertEqual(len(board.cells), 5)
        self.assertTrue(all(len(row) == 5 for row in board.cells))

    def test_accepts_windows_line_endings(self):
        board = parse_maze(SIMPLE_MAZE.replace("\n", "\r\n"))
        self.assertEqual(board.position, (1, 1))

    def test_accepts_trailing_newline(self):
        board = parse_maze(SIMPLE_MAZE + "\n")
        self.assertEqual(board.position, (1, 1))

    def test_rejects_empty_text(self):
        with self.assertRaisesRegex(ValueError, "empty"):
            parse_maze("")

    def test_rejects_unknown_character(self):
        with self.assertRaisesRegex(ValueError, "unknown character"):
            parse_maze("XXX\nX?X\nXXX")

    def test_rejects_ragged_rows(self):
        with self.assertRaisesRegex(ValueError, "expected 3"):
            parse_maze("XXX\nXX\nXXX")

    def test_rejects_missing_start(self):
        with self.assertRaisesRegex(ValueError, "no start"):
            parse_maze("XXX\nXEX\nXXX")

    def test_rejects_missing_exit(self):
        with self.assertRaisesRegex(ValueError, "no exit"):
            parse_maze("XXX\nXSX\nXXX")

    def test_rejects_multiple_starts(self):
        with self.assertRaisesRegex(ValueError, "more than one start"):
            parse_maze("XXXX\nXSSX\nXEEX\nXXXX")

    def test_loads_repository_sample_maze(self):
        board = load_from_file(MAZE_FILE)
        self.assertEqual(board.position, (7, 10))
        self.assertEqual(len(board.cells), 9)
        self.assertEqual(len(board.cells[0]), 18)


class BoardTests(unittest.TestCase):
    def setUp(self):
        self.board = parse_maze(SIMPLE_MAZE)
        self.board.skip_render = True

    def test_outside_board_counts_as_wall(self):
        self.assertIs(self.board.get_cell_at((-1, 0)), Cell.WALL)
        self.assertIs(self.board.get_cell_at((0, -1)), Cell.WALL)
        self.assertIs(self.board.get_cell_at((99, 99)), Cell.WALL)

    def test_heading_rotation_wraps_around(self):
        self.assertIs(Heading.UP.turned(-1), Heading.LEFT)
        self.assertIs(Heading.LEFT.turned(1), Heading.UP)
        self.assertIs(Heading.UP.turned(4), Heading.UP)

    def test_turning_does_not_move(self):
        start = self.board.position
        self.board.turn_right()
        self.assertIs(self.board.heading, Heading.RIGHT)
        self.board.turn_right()
        self.board.turn_left()
        self.assertIs(self.board.heading, Heading.RIGHT)
        self.board.turn_left()
        self.assertIs(self.board.heading, Heading.UP)
        self.assertEqual(self.board.position, start)

    def test_relative_cells_follow_heading(self):
        # Facing up from (1, 1): wall ahead and to the left, free space right.
        self.assertIs(self.board.get_cell_ahead(), Cell.WALL)
        self.assertIs(self.board.get_cell_left(), Cell.WALL)
        self.assertIs(self.board.get_cell_right(), Cell.CLEAR)
        self.assertEqual(self.board.get_coordinates_ahead(), (0, 1))
        self.assertEqual(self.board.get_coordinates_left(), (1, 0))
        self.assertEqual(self.board.get_coordinates_right(), (1, 2))

    def test_move_updates_position(self):
        board = parse_maze("XXXXX\nXS EX\nXXXXX")
        board.skip_render = True
        board.turn_right()
        board.move()
        self.assertEqual(board.position, (1, 2))

    def test_move_into_wall_raises_and_stays_put(self):
        with self.assertRaises(WallHit):
            self.board.move()
        self.assertEqual(self.board.position, (1, 1))

    def test_move_into_exit_raises(self):
        board = parse_maze("XXXX\nXSEX\nXXXX")
        board.skip_render = True
        board.turn_right()
        with self.assertRaises(ExitReached):
            board.move()
        self.assertEqual(board.position, (1, 1))


class PlayTests(unittest.TestCase):
    def test_wall_follower_solves_sample_maze(self):
        with redirect_stdout(io.StringIO()) as output:
            code = main.play(MAZE_FILE, wall_follower, delay=0)
        self.assertEqual(code, 0)
        self.assertIn("Reached the exit", output.getvalue())

    def test_hitting_a_wall_reports_failure(self):
        def forward(board: Board) -> None:
            board.move()

        with redirect_stdout(io.StringIO()) as output:
            code = main.play(MAZE_FILE, forward, delay=0)
        self.assertEqual(code, 1)
        self.assertIn("Hit a wall", output.getvalue())

    def test_step_limit_stops_a_runaway_algorithm(self):
        def spin(board: Board) -> None:
            board.turn_right()

        with redirect_stdout(io.StringIO()) as output:
            code = main.play(MAZE_FILE, spin, delay=0, max_steps=5)
        self.assertEqual(code, 1)
        self.assertIn("Step limit of 5", output.getvalue())

    def test_missing_file_returns_error_code(self):
        with redirect_stderr(io.StringIO()) as error:
            code = main.main([os.path.join(MAZE_FILE, "missing.txt")])
        self.assertEqual(code, 2)
        self.assertIn("error:", error.getvalue())

    def test_invalid_maze_returns_error_code(self):
        handle = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False)
        self.addCleanup(os.unlink, handle.name)
        with handle:
            handle.write("XXX\nX?X\nXXX")
        with redirect_stderr(io.StringIO()) as error:
            code = main.main([handle.name])
        self.assertEqual(code, 2)
        self.assertIn("unknown character", error.getvalue())


if __name__ == "__main__":
    unittest.main()
