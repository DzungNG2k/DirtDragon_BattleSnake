from environment.Battlesnake.model.Position import Position
from environment.Battlesnake.model.board_state import BoardState
from environment.Battlesnake.modes.Royal import RoyalGame
from environment.Battlesnake.modes.Wrapped import WrappedGame


class WrappedRoyaleGame(RoyalGame):
    @staticmethod
    def ruleset_name():
        return 'wrapped_royale'

    def maybe_wrap_position(self, position: Position, board: BoardState) -> Position:
        return WrappedGame.maybe_wrap_position(position, board)