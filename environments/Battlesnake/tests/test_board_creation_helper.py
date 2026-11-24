from pathlib import Path
from unittest import TestCase

from environment.Battlesnake.helper.BoardCreationHelper import build_snake_from_coordinates, build_snake_from_array, \
    build_food_map, coordinates_to_position_list, render_board
from environment.Battlesnake.model.Direction import Direction
from environment.Battlesnake.model.Food import Food
from environment.Battlesnake.model.Position import Position
from environment.Battlesnake.model.Snake import Snake
from environment.Battlesnake.model.board_state import BoardState


class TestBuildSnakes(TestCase):
    def test_build_snakes_from_coordinates(self):
        coords = [
            (0, 0), (0, 1), (0, 2)
        ]

        snake = build_snake_from_coordinates("snake", coords)

        # Check properties
        self.assertIsInstance(snake, Snake)
        self.assertEqual(snake.snake_id, "snake")
        self.assertEqual(snake.health, 100)

        # Check coordinates
        for pos, coord in zip(snake.body, coords):
            self.assertIsInstance(pos, Position)
            self.assertEqual(pos.x, coord[0])
            self.assertEqual(pos.y, coord[1])

        self.assertEqual(snake.get_head(), Position(0, 0))
        self.assertEqual(snake.get_tail(), Position(0, 2))
        self.assertEqual(snake.get_length(), 3)

    def test_build_simple_snakes_from_array(self):
        array = [
            [3],
            [2],
            [1],
        ]

        snake = build_snake_from_array("snake", array)

        # Check properties
        self.assertIsInstance(snake, Snake)
        self.assertEqual(snake.snake_id, "snake")
        self.assertEqual(snake.health, 100)

        # Check coordinates
        self.assertEqual(snake.get_head(), Position(0, 2))
        self.assertEqual(snake.get_tail(), Position(0, 0))
        self.assertEqual(snake.get_length(), 3)

    def test_build_simple_snakes_from_array_with_more_whitespace(self):
        array = [
            [0, 0, 0, 0, 0],
            [0, 0, 1, 0, 0],
            [0, 0, 2, 0, 0],
            [0, 0, 3, 0, 0],
            [0, 0, 0, 0, 0],
        ]

        snake = build_snake_from_array("snake", array)

        # Check properties
        self.assertIsInstance(snake, Snake)
        self.assertEqual(snake.snake_id, "snake")
        self.assertEqual(snake.health, 100)

        # Check coordinates
        self.assertEqual(snake.get_head(), Position(2, 1))
        self.assertEqual(snake.get_tail(), Position(2, 3))
        self.assertEqual(snake.get_length(), 3)

        # Check directions
        new_pos = snake.get_head().advanced(Direction.DOWN)
        self.assertEqual(new_pos, Position(2, 0))
        new_pos = snake.get_head().advanced(Direction.LEFT)
        self.assertEqual(new_pos, Position(1, 1))
        new_pos = snake.get_head().advanced(Direction.RIGHT)
        self.assertEqual(new_pos, Position(3, 1))

    def test_build_complex_snakes_from_array(self):
        array = [
            [0, 0, 0, 0, 0, 0],
            [0, 0, 15, 14, 13, 12],
            [0, 0, 4, 5, 6, 11],
            [0, 0, 3, 0, 7, 10],
            [0, 1, 2, 0, 8, 9],
        ]

        snake = build_snake_from_array("complex_snake", array, health=32)

        # Check properties
        self.assertIsInstance(snake, Snake)
        self.assertEqual(snake.snake_id, "complex_snake")
        self.assertEqual(snake.health, 32)

        # Check coordinates
        self.assertEqual(snake.get_head(), Position(2, 3))
        self.assertEqual(snake.get_tail(), Position(1, 0))
        self.assertEqual(snake.get_length(), 15)

        self.assertEqual(snake.body[0], Position(2, 3))
        self.assertEqual(snake.body[1], Position(3, 3))
        self.assertEqual(snake.body[2], Position(4, 3))
        self.assertEqual(snake.body[3], Position(5, 3))
        self.assertEqual(snake.body[4], Position(5, 2))
        self.assertEqual(snake.body[5], Position(5, 1))
        self.assertEqual(snake.body[6], Position(5, 0))
        self.assertEqual(snake.body[7], Position(4, 0))
        self.assertEqual(snake.body[8], Position(4, 1))
        self.assertEqual(snake.body[9], Position(4, 2))
        self.assertEqual(snake.body[10], Position(3, 2))
        self.assertEqual(snake.body[11], Position(2, 2))
        self.assertEqual(snake.body[12], Position(2, 1))
        self.assertEqual(snake.body[13], Position(2, 0))
        self.assertEqual(snake.body[14], Position(1, 0))

    def test_invalid_snakes_from_array(self):
        # Missing index
        array = [
            [0, 0, 0, 0, 0],
            [0, 1, 2, 4, 0],
            [0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0],
        ]
        self.assertRaises(ValueError, lambda: build_snake_from_array("missing_index", array))

        # Hole in snake
        array = [
            [0, 0, 0, 0, 0],
            [0, 1, 2, 0, 0],
            [0, 0, 0, 4, 0],
            [0, 0, 0, 0, 0],
        ]
        self.assertRaises(ValueError, lambda: build_snake_from_array("missing_field", array))

        # Duplicate numbers
        array = [
            [0, 0, 0, 0, 0],
            [0, 1, 2, 3, 0],
            [0, 0, 0, 3, 0],
            [0, 0, 0, 0, 0],
        ]
        self.assertRaises(ValueError, lambda: build_snake_from_array("duplicate_number", array))

        # Negative numbers
        array = [
            [0, -1, 0, 0, 0],
            [0, 1, 2, 3, 0],
            [0, 0, 0, 4, 0],
            [0, 0, 0, 0, 0],
        ]
        self.assertRaises(ValueError, lambda: build_snake_from_array("negative_numbers", array))

    def test_build_food_map(self):
        food_list = build_food_map([
            [0, 0, 1, 1, 0, 0, 1, 0, 1, 0, 0],
            [1, 0, 1, 1, 1, 0, 0, 0, 0, 0, 1],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            [1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1],
        ])

        expected = coordinates_to_position_list([
            (2, 10), (3, 10), (6, 10), (8, 10),  # Top Row
            (0, 9), (2, 9), (3, 9), (4, 9), (10, 9),  # 2nd top row
            (1, 2), (10, 4), (0, 7),  # Middle sparse part
            (0, 0), (1, 0), (10, 0),  # Bottom row
        ], class_=Food)

        self.assertSetEqual(set(expected), set(food_list))

    def test_renderer(self):
        you = build_snake_from_array("you", [
            [0, 0, 0, 0, 1, 2, 3],
            [0, 0, 0, 0, 0, 5, 4],
            [0, 0, 0, 0, 0, 6, 0],
            [0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0],
        ], health=93)

        opponent_left = build_snake_from_array("opponent_left", [
            [0, 0, 11, 0, 1],
            [0, 0, 10, 0, 2],
            [0, 0, 9, 0, 3],
            [0, 0, 8, 0, 4],
            [0, 0, 7, 6, 5],
        ], health=96)

        opponent_up = build_snake_from_array("opponent_up", [
            [0, 0, 0, 0, 0, 8, 7, 6, 5, 4],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 3],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 2],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        ], health=96)

        opponent_down = build_snake_from_array("opponent_down", [
            [0, 0, 0, 0, 0, 0, 5, 4],
            [0, 0, 0, 0, 0, 0, 0, 3],
            [0, 0, 0, 0, 0, 0, 0, 2],
            [0, 0, 0, 0, 0, 0, 0, 1],
            [0, 0, 0, 0, 0, 0, 0, 0],
        ], health=68)

        # Build board
        board = BoardState(0, 11, 11)
        board.snakes = [you, opponent_down, opponent_up, opponent_left]
        board.food = coordinates_to_position_list([(10, 0), (5, 4)], class_=Food)

        # img = render_board(board)
        # folder = Path("Code/Battlesnake/tests/data/")
        # folder.mkdir(exist_ok=True, parents=True)
        # img.save(folder / "Board.png")
