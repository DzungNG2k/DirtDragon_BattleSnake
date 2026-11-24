from typing import Optional

from environment.Battlesnake.model.Position import Position
from .Direction import Direction

class Food(Position):
    def __init__(self, x: int, y: int, spawn_turn: Optional[int]):
        super().__init__(x, y)
        self.spawn_turn: Optional[int] = spawn_turn  # necessary to render food outside of view radius for one turn

    @classmethod
    def from_position(cls, position: Position, spawn_turn: int):
        return cls(position.x, position.y, spawn_turn)

    def export_json(self) -> dict[str, int]:
        exported_dict = {
            'x': self.x,
            'y': self.y,
            'spawn_turn': self.spawn_turn,
        }
        if self.spawn_turn is not None:
            exported_dict['spawn_turn'] = self.spawn_turn
        return exported_dict

    def __str__(self) -> str:
        return f'{self.__class__.__name__} ({self.x}, {self.y}, {self.spawn_turn})'

    def advanced(self, d: Direction) -> 'Food':
        if not isinstance(d, Direction):
            raise ValueError(f"Invalid direction: {d}")

        x_delta, y_delta = d.board_delta
        return Food(self.x + x_delta, self.y + y_delta, self.spawn_turn)

    def is_position_equal_to(self, c: 'Position') -> bool:
        return self.x == c.x and self.y == c.y

    def to_tuple(self) -> tuple[int, int, int]:
        return self.x, self.y, self.spawn_turn
