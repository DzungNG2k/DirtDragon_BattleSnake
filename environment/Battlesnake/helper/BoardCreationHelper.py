"""
This file contains some helper for creating Boards in TestCases
"""
from pathlib import Path
from typing import Iterator, Tuple, List, Iterable, Type

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from environment.Battlesnake.helper.DirectionUtil import DirectionUtil
from environment.Battlesnake.model.Direction import Direction
from environment.Battlesnake.model.Food import Food
from environment.Battlesnake.model.Position import Position
from environment.Battlesnake.model.Snake import Snake
from environment.Battlesnake.model.board_state import BoardState
from environment.renderer.field_color import LightFieldColor as FieldColor, hexToRGB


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


def build_snake_from_coordinates(name: str, body: Iterator[Tuple[int, int]], health=100) -> Snake:
    """
    Creates a snake-object with given coordinates as body.
    Examples:
        snake1 = build_snake_from_coordinates("snake", [(0,0), (0,1), (0,2), (1,2)])
        snake2 = build_snake_from_coordinates("opponent", [(3,3), (2,3), (2,2)], health=27)
    """
    return Snake(name, body=coordinates_to_position_list(body), health=health)


def build_snake_from_array(name: str, field: List[List[int]], *, health=100) -> Snake:
    """
    Creates a snake object from a given array in "human-readable" representation.
    Rules for creating a snake with this function:
    * The array has to have a rectangular shape with no missing values.
    * Position (0,0) is in the bottom left corner (same as on screen e.g. in run_game.py).
    * Empty fields can be marked as `0`.
    * The tail is marked as `1`.
    * The highest number is the head.
    * All nonzero numbers have to be unique and greater than 0.
    * The body positions of the snake have to be incremented by 1 and must be valid (e.g. no diagonal moves)
    * => The highest number is also the length of the snake
    Examples:
        # Creates a snake named `you` with head at (2, 1), tail at (3, 2) and 100 health:
        you = build_snake_from_array("you", [
                    [0, 0, 2, 1],  # Y = 2
                    [0, 0, 3, 0],  # Y = 1
                    [0, 0, 0, 0],  # Y = 0
                ])
        #        X = 0  1  2  3
        # Invalid, because last row misses a value
        build_snake_from_array("invalid1", [
                    [0, 0, 2, 1],
                    [0, 0, 3, 0],
                    [0, 0, 0],
                ])
        # Invalid, because head connects diagonally to last body part
        build_snake_from_array("invalid2", [
                    [0, 0, 2, 1],
                    [0, 3, 0, 0],
                    [0, 0, 0, 0],
                ])
        # Invalid, because "3" is missing
        build_snake_from_array("invalid3", [
                    [0, 0, 2, 1],
                    [0, 0, 4, 0],
                    [0, 0, 0, 0],
                ])
    More examples can be seen in test cases
    """
    field = np.asarray(field)
    field = field[::-1]
    if not isinstance(field, np.ndarray):
        raise ValueError("Shape is not a rectangle")
    if np.any(field < 0):
        raise ValueError("Negative number in array not allowed")

    length = np.max(field)
    non_zero_fields = np.sum(field > 0)
    if non_zero_fields < length:
        raise ValueError(f"Missing numbers ({non_zero_fields} fields are non_zero, expected_length is {length})")
    if non_zero_fields > length:
        raise ValueError(f"Duplicate numbers ({non_zero_fields} fields are non_zero, expected_length is {length})")

    positions = []
    old_pos = None
    for i in range(1, length + 1):
        y, x = np.where(field == i)
        if old_pos is not None:
            # Check whether field is reachable
            old_x, old_y = old_pos
            total_change = abs(old_x - x) + abs(old_y - y)
            if total_change != 1:
                raise ValueError(f"Invalid move while creating board ({old_x}, {old_y}) -> ({x}, {y}) is not possible")

        positions.append((x.item(), y.item()))
        old_pos = (x, y)

    return build_snake_from_coordinates(name, reversed(positions), health=health)


def build_food_map(food_map: List[List[int]]) -> List[Food]:
    """
    Returns a list of Food-Objects with coordinates corresponding to the marked positions.
    0 = No food
    1 = Food
    (0,0) is in the bottom left corner (same as on screen)
    Examples:
        # Create food-objects at positions [(0,2), (1, 0), (1, 3), (3, 2), (4, 4)]
        build_food_map([
            [0, 0, 0, 0, 1],  # Y = 4
            [0, 1, 0, 0, 0],  # Y = 3
            [1, 0, 0, 1, 0],  # Y = 2
            [0, 0, 0, 0, 0],  # Y = 1
            [0, 1, 0, 0, 0],  # Y = 0
        ])
        # X= 0  1  2  3  4
    """
    food_map = np.asarray(food_map)
    food_map = food_map[::-1]
    if np.any(food_map < 0):
        raise ValueError("Negative number in array not allowed")

    length = np.sum(food_map)
    non_zero_fields = np.sum(food_map > 0)
    if non_zero_fields != length:
        raise ValueError(f"Only 0/1 allowed in foodmap")

    food_list = []
    yy, xx = np.where(food_map == 1)
    for x, y in zip(xx, yy):
        food_list.append(Food(x.item(), y.item()))

    return food_list


def render_board(board: BoardState, pixel_per_field: int = 40) -> Image.Image:
    """
    Copied and adjusted for PIL from PyGame Renderer
    Draws (0,0) in bottom left corner
    """
    GAME_HEIGHT = board.height
    GAME_WIDTH = board.width
    IMAGE_WIDTH = GAME_WIDTH * pixel_per_field
    IMAGE_HEIGHT = GAME_HEIGHT * pixel_per_field
    font_file = (
            Path(__file__).parent.parent / "fonts" / "karla" /
            "Karla-Regular.ttf"
    )
    FONT = ImageFont.truetype(str(font_file), int(pixel_per_field * 0.9))

    def game_to_pixel_coordinates(pts: np.ndarray):
        """
        Umrechnung der Spielfeldkoordinaten in Pixelkoordinaten
        """
        pts[..., 1] = GAME_HEIGHT - pts[..., 1]

        return (pts * pixel_per_field).astype(np.int32)

    def draw_border_in_direction(box, direction: Direction):
        min_x, min_y, max_x, max_y = box
        if direction == Direction.UP:
            coords = min_x, min_y, max_x, min_y
        elif direction == Direction.RIGHT:
            coords = max_x, min_y, max_x, max_y
        elif direction == Direction.DOWN:
            coords = max_x, max_y, min_x, max_y
        elif direction == Direction.LEFT:
            coords = min_x, max_y, min_x, min_y,
        else:
            return
        draw.line(coords, (0, 0, 0), width=int(pixel_per_field / 10))

    image = Image.new("RGB", (IMAGE_WIDTH, IMAGE_HEIGHT), FieldColor.background)
    draw = ImageDraw.Draw(image)

    for hazard in board.hazards:
        pts = [
            [hazard.x, hazard.y],
            [hazard.x + 1, hazard.y + 1]
        ]

        pts = np.array(pts)
        pts_pg = game_to_pixel_coordinates(pts)

        p_x_min = min(pts_pg[:, 0])
        p_x_max = max(pts_pg[:, 0])

        p_y_min = min(pts_pg[:, 1])
        p_y_max = max(pts_pg[:, 1])

        draw.rectangle((p_x_min, p_y_min, p_x_max, p_y_max), FieldColor.hazard, width=0)

    # Draw Snakes
    for i, snake in enumerate(board.get_alive_and_dead_snakes()):
        # Filter dead snake
        if not snake.is_alive():
            continue

        # Filter dummy snake
        invalid = False
        for body_part in snake.body:
            if body_part.x < 0 or body_part.y < 0:
                invalid = True
                break
        if invalid:
            continue

        # Get snake settings
        snake_body = snake.body
        snake_length = len(snake_body)

        # Snake color
        snake_color = snake.snake_color
        if snake_color is None:
            snake_color = FieldColor.SNAKE_COLORS[i]
        else:
            snake_color = hexToRGB(snake_color)

        directions = []

        for i in range(snake_length - 1):
            body_cur = snake_body[i]
            body_last = snake_body[i + 1]
            d = DirectionUtil.direction_to_reach_field(from_position=body_last, to_position=body_cur)

            # body may have overlapping parts in the beginning
            if d is None:
                snake_length = i + 1
                break

            directions.append(d)

        if len(directions) == 0:
            directions.append(Direction.UP)

        # copy last direction for tail
        directions.append(directions[len(directions) - 1])
        next_direction = None
        for body_idx in range(snake_length):
            body_part = snake_body[body_idx]

            x_min, y_min, x_max, y_max = body_part.x, body_part.y, body_part.x + 1, body_part.y + 1

            # TODO draw a little bit darker if on a hazard
            pts = [
                [x_min, y_min],
                [x_max, y_max]
            ]

            pts = np.array(pts)
            pts_pg = game_to_pixel_coordinates(pts)

            p_x_min = min(pts_pg[:, 0])
            p_x_max = max(pts_pg[:, 0])

            p_y_min = min(pts_pg[:, 1])
            p_y_max = max(pts_pg[:, 1])

            box = (p_x_min, p_y_min, p_x_max, p_y_max)
            draw.rectangle(box, snake_color, width=0)
            current_direction = directions[body_idx]

            # Draw sides
            for direction in Direction:
                if (
                        (direction == current_direction.opposite_direction) or
                        (direction == next_direction)
                ):
                    continue
                draw_border_in_direction(box, direction)

            if body_idx == 0:  # Head
                draw.text(((p_x_min + p_x_max) / 2, (p_y_min + p_y_max) / 2), "H", fill=(0, 0, 0), anchor="mm",
                          font=FONT)
                draw_border_in_direction(box, current_direction)
            if body_idx == snake_length - 1:  # Tail:
                draw_border_in_direction(box, current_direction.opposite_direction)

            next_direction = current_direction

    # draw food
    for f in board.food:
        center = np.array([
            f.x + 0.5, f.y + 0.5
        ])

        radius_pg = int(0.8 * pixel_per_field / 2)
        center_pg = game_to_pixel_coordinates(center)

        # TODO draw a little bit darker if on a hazard
        draw.text(center_pg, "O", FieldColor.food, anchor="mm", font=FONT)

    return image
