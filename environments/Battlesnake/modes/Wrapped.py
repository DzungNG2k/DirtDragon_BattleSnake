from typing import Dict

from environment.Battlesnake.model.Direction import Direction
from environment.Battlesnake.model.Position import Position
from environment.Battlesnake.model.board_state import BoardState
from environment.Battlesnake.modes.Standard import StandardGame


class WrappedGame(StandardGame):
    @staticmethod
    def ruleset_name():
        return 'wrapped'

    @staticmethod
    def maybe_wrap_position(position: Position, board: BoardState) -> Position:
        return Position(position.x % board.width, position.y % board.height)
