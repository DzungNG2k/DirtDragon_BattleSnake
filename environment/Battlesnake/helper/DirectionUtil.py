from os import stat
from typing import List, Optional, Iterable, Tuple, Type
from environment.Battlesnake.model.Position import Position
from environment.Battlesnake.model.Direction import Direction
from environment.Battlesnake.model.RelativeDirection import RelativeDirection

class DirectionUtil:

    @staticmethod
    def possible_actions(head_direction: Optional[Direction]) -> Optional[List[Direction]]:

        if head_direction is None:
            return [Direction.UP, Direction.DOWN, Direction.RIGHT, Direction.LEFT]
        elif head_direction == Direction.UP:
            return [Direction.UP, Direction.RIGHT, Direction.LEFT]
        elif head_direction == Direction.RIGHT:
            return [Direction.UP, Direction.RIGHT, Direction.DOWN]
        elif head_direction == Direction.DOWN:
            return [Direction.RIGHT, Direction.DOWN, Direction.LEFT]
        elif head_direction == Direction.LEFT:
            return [Direction.UP, Direction.DOWN, Direction.LEFT]
        else:
            print(f'ERROR unknown direction: {head_direction}')
            return None

    @staticmethod
    def direction_to_reach_field(from_position: Position, to_position: Position) -> Optional[Direction]:
        if to_position.x == from_position.x+1:
            return Direction.RIGHT
        elif to_position.x == from_position.x-1:
            return Direction.LEFT
        elif to_position.y == from_position.y+1:
            return Direction.UP
        elif to_position.y == from_position.y-1:
            return Direction.DOWN

        # wrapped case
        if to_position.x == 0 and from_position.x > 0:
            return Direction.RIGHT
        elif from_position.x == 0 and to_position.x > 0:
            return Direction.LEFT
        elif to_position.y == 0 and from_position.y > 0:
            return Direction.UP
        elif from_position.y == 0 and to_position.y > 0:
            return Direction.DOWN

    @staticmethod
    def direction_step(from_position: Position, to_position: Position) -> Optional[Direction]:

        delta_x = to_position.x - from_position.x
        delta_y = to_position.y - from_position.y

        if abs(delta_x) > abs(delta_y):
            # horizontale Bewegung

            if delta_x == 1:
                return Direction.RIGHT
            elif delta_x == -1:
                return Direction.LEFT
        else:
            if delta_y == 1:
                return Direction.UP
            elif delta_y == -1:
                return Direction.DOWN

    @staticmethod
    def neighbor_positions(pos: Position) -> List[Position]:

        return [
            Position(x=pos.x - 1, y=pos.y),
            Position(x=pos.x, y=pos.y - 1),
            Position(x=pos.x, y=pos.y + 1),
            Position(x=pos.x + 1, y=pos.y),
        ]

    @staticmethod
    def coordinates_to_position_list(coordinates: Iterable[Tuple[int, int]],
                                     *, class_: Type[Position] = Position) -> List[Position]:
        """
        Converts a list of coordinates to a list of positions.
        Can specify a `class_` if desired object class should not be a Position (e.g. Food)
        Examples:
            coordinates_to_position_list([(1,2), (3,4), (5,6)])
                -> [Position(1,2), Position(3,4), Position(5,6)]
            coordinates_to_position_list([(1,2), (3,4), (5,6)], class_=Food)
                -> [Food(1,2), Food(3,4), Food(5,6)]
        """
        return [class_(x, y) for x, y in coordinates]
        
    @staticmethod
    def direction_to_relative_direction(current_direction: Direction, next_direction: Direction) -> RelativeDirection:
        if current_direction == next_direction:
            return RelativeDirection.STRAIGHT
        elif current_direction == Direction.UP:
            if next_direction == Direction.RIGHT:
                return RelativeDirection.RIGHT
            elif next_direction == Direction.LEFT:
                return RelativeDirection.LEFT
        elif current_direction == Direction.RIGHT:
            if next_direction == Direction.DOWN:
                return RelativeDirection.RIGHT
            elif next_direction == Direction.UP:
                return RelativeDirection.LEFT
        elif current_direction == Direction.DOWN:
            if next_direction == Direction.LEFT:
                return RelativeDirection.RIGHT
            elif next_direction == Direction.RIGHT:
                return RelativeDirection.LEFT
        elif current_direction == Direction.LEFT:
            if next_direction == Direction.UP:
                return RelativeDirection.RIGHT
            elif next_direction == Direction.DOWN:
                return RelativeDirection.LEFT
        raise ValueError(f'Unknown direction {current_direction} to {next_direction}')
    
    @staticmethod
    def relative_direction_to_direction(current_direction: Direction, relative_direction: RelativeDirection) -> Direction:
        if relative_direction == RelativeDirection.STRAIGHT:
            return current_direction
        elif relative_direction == RelativeDirection.RIGHT:
            if current_direction == Direction.UP:
                return Direction.RIGHT
            elif current_direction == Direction.RIGHT:
                return Direction.DOWN
            elif current_direction == Direction.DOWN:
                return Direction.LEFT
            elif current_direction == Direction.LEFT:
                return Direction.UP
        elif relative_direction == RelativeDirection.LEFT:
            if current_direction == Direction.UP:
                return Direction.LEFT
            elif current_direction == Direction.RIGHT:
                return Direction.UP
            elif current_direction == Direction.DOWN:
                return Direction.RIGHT
            elif current_direction == Direction.LEFT:
                return Direction.DOWN
        raise ValueError(f'Unknown direction {current_direction} to {relative_direction}')