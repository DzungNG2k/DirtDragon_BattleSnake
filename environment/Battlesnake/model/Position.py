from typing import Tuple, Dict
from .Direction import Direction


class Position:

    def __init__(self, x: int, y: int):
        # Convert x, y to integer. Raise error if that is not possible
        if int(x) != x or int(y) != y:
            raise TypeError(f"Cannot convert ({x}, {y}) to integers (would result in ({int(x)}, {int(y)})")

        self.x = int(x)
        self.y = int(y)

    def __eq__(self, other: 'Position') -> bool:
        return self.x == other.x and self.y == other.y

    def __str__(self) -> str:
        return f'{self.__class__.__name__} ({self.x}, {self.y})'

    def __hash__(self):
        return hash((self.x, self.y))

    def __repr__(self):
        return str(self)

    @classmethod
    def from_position(cls, position: 'Position'):
        return cls(position.x, position.y)

    def export_json(self) -> Dict[str, int]:
        return {
            'x': self.x,
            'y': self.y
        }

    def advanced(self, d: Direction) -> 'Position':
        if not isinstance(d, Direction):
            raise ValueError(f"Invalid direction: {d}")

        x_delta, y_delta = d.board_delta
        return Position(self.x + x_delta, self.y + y_delta)

    def is_position_equal_to(self, c: 'Position') -> bool:
        return self == c

    def to_tuple(self) -> Tuple[int, int]:
        return self.x, self.y
