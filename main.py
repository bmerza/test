"""Command-line entry point: run the algorithm from algo.py on a maze."""

import argparse
import sys
from typing import Callable, List, Optional

import algo
from maze import Board, ExitReached, WallHit, load_from_file

Algorithm = Callable[[Board], None]
DEFAULT_MAX_STEPS = 1000


def play(
    filename: str,
    algorithm: Algorithm,
    *,
    delay: float = 1.0,
    max_steps: int = DEFAULT_MAX_STEPS,
) -> int:
    """Run ``algorithm`` on the maze and return a process exit code.

    0 means the exit was reached, 1 means the run was aborted (wall hit or
    step limit). Invalid input raises before the loop starts.
    """
    board = load_from_file(filename)
    board.render_delay = delay

    if delay > 0 and sys.stdout.isatty():
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()
    board.render()

    for step in range(1, max_steps + 1):
        try:
            algorithm(board)
        except ExitReached:
            print(f"\nReached the exit after {step} step(s).")
            return 0
        except WallHit:
            row, column = board.get_coordinates_ahead()
            print(f"\nHit a wall at ({row}, {column}) after {step} step(s).")
            return 1

    print(f"\nStep limit of {max_steps} reached at {board.position}.")
    return 1


def _non_negative_float(value: str) -> float:
    try:
        parsed = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{value!r} is not a number") from None
    if parsed < 0:
        raise argparse.ArgumentTypeError("must be zero or greater")
    return parsed


def _positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{value!r} is not an integer") from None
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be one or greater")
    return parsed


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the maze-solving algorithm from algo.py."
    )
    parser.add_argument(
        "maze",
        nargs="?",
        default="maze.txt",
        help="maze file (default: maze.txt)",
    )
    parser.add_argument(
        "-d",
        "--delay",
        type=_non_negative_float,
        default=1.0,
        metavar="SECONDS",
        help="seconds between frames (default: 1.0; 0 disables the animation)",
    )
    parser.add_argument(
        "-s",
        "--max-steps",
        type=_positive_int,
        default=DEFAULT_MAX_STEPS,
        metavar="N",
        help=f"algorithm calls before giving up (default: {DEFAULT_MAX_STEPS})",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    try:
        return play(
            args.maze,
            algo.algo,
            delay=args.delay,
            max_steps=args.max_steps,
        )
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
