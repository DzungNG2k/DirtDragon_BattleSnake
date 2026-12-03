from enum import Enum
from typing import Tuple

class Direction(Enum):
    UP = 'up'
    RIGHT = 'right'
    DOWN = 'down'
    LEFT = 'left'

    @property
    def opposite_direction(self) -> 'Direction':
        if self is Direction.DOWN:
            return Direction.UP
        if self is Direction.UP:
            return Direction.DOWN
        if self is Direction.LEFT:
            return Direction.RIGHT
        if self is Direction.RIGHT:
            return Direction.LEFT

    @property
    def board_delta(self) -> Tuple[int, int]:
        if self is Direction.DOWN:
            return 0, -1
        if self is Direction.UP:
            return 0, 1
        if self is Direction.LEFT:
            return -1, 0
        if self is Direction.RIGHT:
            return 1, 0