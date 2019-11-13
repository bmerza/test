import enum
import time
from typing import List, Tuple

import algo


class Cell(enum.Enum):
    WALL = "\033[1;31mX\033[0;0m"
    CLEAR = " "
    START = "\033[0;32mS\033[0;0m"
    EXIT = "\033[0;32mE\033[0;0m"

    def __eq__(self, other):
        return self.value == other.value


class Heading(enum.Enum):
    UP = "\033[0;32m\033[;1m↑\033[0;0m"
    LEFT = "\033[0;32m\033[;1m←\033[0;0m"
    RIGHT = "\033[0;32m\033[;1m→\033[0;0m"
    DOWN = "\033[0;32m\033[;1m↓\033[0;0m"


class Board:
    cells: List[List[Cell]]
    position: Tuple[int, int]
    heading: Heading
    skip_render: bool

    def __init__(self, skip_render: bool, cells: List[List[Cell]], position: Tuple[int, int], heading: Heading):
        self.skip_render = skip_render
        self.cells = cells
        self.position = position
        self.heading = heading

    def turn_left(self):
        if self.heading == Heading.UP:
            self.heading = Heading.LEFT
        elif self.heading == Heading.LEFT:
            self.heading = Heading.DOWN
        elif self.heading == Heading.DOWN:
            self.heading = Heading.RIGHT
        elif self.heading == Heading.RIGHT:
            self.heading = Heading.UP
        self.render()

    def turn_right(self):
        if self.heading == Heading.UP:
            self.heading = Heading.RIGHT
        elif self.heading == Heading.LEFT:
            self.heading = Heading.UP
        elif self.heading == Heading.DOWN:
            self.heading = Heading.LEFT
        elif self.heading == Heading.RIGHT:
            self.heading = Heading.DOWN
        self.render()

    def get_coordinates_ahead(self) -> Tuple[int, int]:
        if self.heading == Heading.UP:
            return self.position[0] - 1, self.position[1]
        elif self.heading == Heading.LEFT:
            return self.position[0], self.position[1] - 1
        elif self.heading == Heading.DOWN:
            return self.position[0] + 1, self.position[1]
        elif self.heading == Heading.RIGHT:
            return self.position[0], self.position[1] + 1

    def get_coordinates_left(self) -> Tuple[int, int]:
        if self.heading == Heading.UP:
            return self.position[0], self.position[1] - 1
        elif self.heading == Heading.LEFT:
            return self.position[0] + 1, self.position[1]
        elif self.heading == Heading.DOWN:
            return self.position[0], self.position[1] + 1
        elif self.heading == Heading.RIGHT:
            return self.position[0] - 1, self.position[1]

    def get_coordinates_right(self) -> Tuple[int, int]:
        if self.heading == Heading.UP:
            return self.position[0], self.position[1] + 1
        elif self.heading == Heading.LEFT:
            return self.position[0] - 1, self.position[1]
        elif self.heading == Heading.DOWN:
            return self.position[0], self.position[1] - 1
        elif self.heading == Heading.RIGHT:
            return self.position[0] + 1, self.position[1]

    def get_cell_at(self, coordinates: Tuple[int, int]) -> Cell:
        return self.cells[coordinates[0]][coordinates[1]]

    def get_cell_ahead(self) -> Cell:
        return self.get_cell_at(self.get_coordinates_ahead())

    def get_cell_left(self) -> Cell:
        return self.get_cell_at(self.get_coordinates_left())

    def get_cell_right(self) -> Cell:
        return self.get_cell_at(self.get_coordinates_right())

    def move(self):
        new_coordinates = self.get_coordinates_ahead()
        cell = self.get_cell_at(new_coordinates)
        if cell == Cell.WALL:
            raise Exception("We just hit a wall!")
        elif cell == Cell.EXIT:
            raise Exception("Congratulations!")
        self.position = new_coordinates
        self.render()

    def render(self):
        if self.skip_render:
            return
        line = 0
        column = 0
        for line_data in self.cells:
            for cell in line_data:
                if line == self.position[0] and column == self.position[1]:
                    print(self.heading.value, end="")
                else:
                    print(cell.value, end="")
                column += 1
            print("")
            line += 1
            column = 0
        time.sleep(1)


def load_from_file(filename: str) -> Board:
    line: int
    line = 0
    column = 0
    data: List[List[Cell]]
    data = []
    position = (0, 0)
    with open(filename) as f:
        line_data: List[Cell]
        line_data = []
        byte = f.read(1)
        while byte != "":
            byte = f.read(1)
            if byte == " ":
                line_data.append(Cell.CLEAR)
                column += 1
            elif byte == "S":
                line_data.append(Cell.START)
                position = (line, column)
                column += 1
            elif byte == "E":
                line_data.append(Cell.EXIT)
                column += 1
            elif byte == "X":
                line_data.append(Cell.WALL)
                column += 1
            elif byte == "\n":
                line += 1
                column = 0
                data.append(line_data)
                line_data = []
    data.append(line_data)
    return Board(False, data, position, Heading.UP)


def play(filename: str, algo):
    board = load_from_file(filename)
    board.render()
    while True:
        algo(board)


if __name__ == "__main__":
    play("maze.txt", algo.algo)
