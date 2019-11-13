from main import Board, Cell


def algo(board: Board):
    if board.get_cell_ahead() == Cell.WALL:
        board.turn_left()
    else:
        board.move()
