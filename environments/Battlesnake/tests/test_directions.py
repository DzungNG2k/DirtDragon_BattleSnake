import unittest

from environment.Battlesnake.helper.DirectionUtil import DirectionUtil
from environment.Battlesnake.model.Direction import Direction
from environment.Battlesnake.model.Food import Food
from environment.Battlesnake.model.Hazard import Hazard
from environment.Battlesnake.model.Position import Position


class TestPositions(unittest.TestCase):
    def test_init(self):
        # Use __init__
        pos = Position(1, 2)
        self.assertEqual(1, pos.x)
        self.assertEqual(2, pos.y)
        self.assertIsInstance(pos, Position)

        # Use from_position method
        pos2 = Position.from_position(pos)
        self.assertEqual(1, pos2.x)
        self.assertEqual(2, pos2.y)
        self.assertIsInstance(pos2, Position)

        # Use food instead
        food = Food(3, 4)
        self.assertEqual(3, food.x)
        self.assertEqual(4, food.y)
        self.assertIsInstance(food, Food)

        food2 = Food.from_position(pos)
        self.assertEqual(1, food2.x)
        self.assertEqual(2, food2.y)
        self.assertIsInstance(food2, Food)

        # Use hazard instead
        hazard = Hazard(6, 8)
        self.assertEqual(6, hazard.x)
        self.assertEqual(8, hazard.y)
        self.assertIsInstance(hazard, Hazard)

        hazard2 = Hazard.from_position(pos)
        self.assertEqual(1, hazard2.x)
        self.assertEqual(2, hazard2.y)
        self.assertIsInstance(hazard2, Hazard)

        # Try to use valid float numbers
        pos = Position(1.0, 2.0)
        self.assertEqual(1, pos.x)
        self.assertEqual(2, pos.y)
        self.assertIsInstance(pos, Position)

        # Try invalid combinations
        self.assertRaises(TypeError, lambda: Position(0.4, 4))
        self.assertRaises(TypeError, lambda: Position(0, 4.9))

    def test_equality(self):
        # Equality
        self.assertEqual(Position(1, 2), Position(1, 2))
        self.assertEqual(Position(1, 2), Position.from_position(Position(1, 2)))
        self.assertEqual(Position(5, 5), Position(5, 5))
        self.assertEqual(Food(4, 5), Food(4, 5))

        # Use other function
        self.assertTrue(Position(1, 2).is_position_equal_to(Position(1, 2)))

        # Equality only checks positions, not class:
        self.assertEqual(Position(1, 2), Food(1, 2))
        self.assertEqual(Food(1, 2), Position(1, 2))

        # Inequality
        self.assertNotEqual(Position(1, 2), Position(2, 1))
        self.assertNotEqual(Position(1, 2), Position(1, 3))
        self.assertNotEqual(Position(1, 2), Position(3, 2))

    def test_advance(self):
        pos = Position(5, 5)

        self.assertEqual(Position(5, 6), pos.advanced(Direction.UP))
        self.assertEqual(Position(5, 4), pos.advanced(Direction.DOWN))
        self.assertEqual(Position(4, 5), pos.advanced(Direction.LEFT))
        self.assertEqual(Position(6, 5), pos.advanced(Direction.RIGHT))

    def test_coordinates_to_position_list(self):
        coordinates = [(1, 2), (3, 4), (5, 6)]
        # Default: Position
        positions = DirectionUtil.coordinates_to_position_list(coordinates)
        self.assertEqual(Position(1, 2), positions[0])
        self.assertEqual(Position(3, 4), positions[1])
        self.assertEqual(Position(5, 6), positions[2])
        for pos in positions:
            self.assertIsInstance(pos, Position)

        # Create Food
        foods = DirectionUtil.coordinates_to_position_list(coordinates, class_=Food)
        self.assertEqual(Food(1, 2), foods[0])
        self.assertEqual(Food(3, 4), foods[1])
        self.assertEqual(Food(5, 6), foods[2])
        for food in foods:
            self.assertIsInstance(food, Food)

    def test_neighbor_positions(self):
        pos = Position(3, 6)
        neighbors = DirectionUtil.coordinates_to_position_list([(3, 7), (3, 5), (2, 6), (4, 6)])

        self.assertEqual(set(neighbors), set(DirectionUtil.neighbor_positions(pos)))


class TestDirections(unittest.TestCase):
    def test_deltas(self):
        """ Test whether deltas are correct """
        self.assertEqual(Direction.UP.board_delta, (0, 1))
        self.assertEqual(Direction.DOWN.board_delta, (0, -1))
        self.assertEqual(Direction.LEFT.board_delta, (-1, 0))
        self.assertEqual(Direction.RIGHT.board_delta, (1, 0))

    def test_opposite(self):
        """ Test whether opposite directions are determined correctly """
        self.assertEqual(Direction.DOWN, Direction.UP.opposite_direction)
        self.assertEqual(Direction.UP, Direction.DOWN.opposite_direction)
        self.assertEqual(Direction.RIGHT, Direction.LEFT.opposite_direction)
        self.assertEqual(Direction.LEFT, Direction.RIGHT.opposite_direction)

    def test_possible_actions(self):
        """ Test whether opposite directions are determined correctly """
        all_directions = set(Direction)
        # When no heading given -> Return all directions
        self.assertEqual(all_directions, set(DirectionUtil.possible_actions(None)))

        # When heading given -> Return all directions except the one we are coming from
        def check(direction: Direction):
            directions_except_coming_from = all_directions.difference({direction.opposite_direction})
            self.assertEqual(directions_except_coming_from,
                             set(DirectionUtil.possible_actions(direction)))

        check(Direction.UP)
        check(Direction.DOWN)
        check(Direction.LEFT)
        check(Direction.RIGHT)

        # When Direction invalid: Return None
        self.assertIsNone(DirectionUtil.possible_actions("Up"))
