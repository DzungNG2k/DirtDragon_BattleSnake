from typing import List

from environment.Battlesnake.model.Position import Position
from environment.Battlesnake.model.board_state import BoardState
from environment.Battlesnake.modes.Standard import StandardGame
from environment.Battlesnake.modes.Wrapped import WrappedGame


class ConstrictorGame(StandardGame):
    """
    Same as the official constrictor rules: There is no food on the board. After every turn, all snakes have max
    health and grow by one segment (except if their tail is already stacked, e.g. at the beginning of the game).
    The food related ruleset settings (foodSpawnChance, minimumFood) are ignored.
    """

    @staticmethod
    def ruleset_name():
        return 'constrictor'

    def create_initial_board_state(self, width: int, height: int, snake_ids: List[str]):
        board = super().create_initial_board_state(width=width, height=height, snake_ids=snake_ids)
        # the official rules also run the constrictor stages on initialization
        self.after_elimination(board)
        return board

    def after_elimination(self, board: BoardState):
        # Remove all food from the board
        board.food = []

        # Set all snakes to max health and ensure they grow next turn
        for snake in board.snakes:
            if not snake.is_alive():
                continue

            if len(snake.body) <= 0:
                raise ValueError('snake is length zero')

            snake.health = self.snake_max_health

            if len(snake.body) >= 2 and snake.body[-1] != snake.body[-2]:
                self.grow_snake(snake)

    def maybe_spawn_food(self, board: BoardState):
        # No food in constrictor
        pass


class WrappedConstrictorGame(ConstrictorGame):
    @staticmethod
    def ruleset_name():
        return 'wrapped_constrictor'

    def maybe_wrap_position(self, position: Position, board: BoardState) -> Position:
        return WrappedGame.maybe_wrap_position(position, board)
