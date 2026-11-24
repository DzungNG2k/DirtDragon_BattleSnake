from environment.Battlesnake.helper.DirectionUtil import DirectionUtil
from environment.Battlesnake.helper.helper import Helper
from environment.Battlesnake.model.EliminationEvent import EliminatedCause, EliminationEvent
from environment.Battlesnake.model.Food import Food
from environment.Battlesnake.model.Laser import Laser
from environment.Battlesnake.model.GameInfo import GameInfo
from environment.Battlesnake.model.RulesetSettings import RulesetSettings
from environment.Battlesnake.model.grid_map import GridMap
from environment.Battlesnake.modes.AbstractGame import AbstractGame
from typing import List, Optional, Dict
from environment.Battlesnake.model.Snake import Snake
from environment.Battlesnake.model.board_state import BoardState
from environment.Battlesnake.model.Position import Position
from environment.Battlesnake.model.Direction import Direction
import random
import numpy as np


class CollisionElimination:

    def __init__(self, snake_id: str, cause: EliminatedCause, by: str):
        self.snake_id = snake_id
        self.cause = cause
        self.by = by


class StandardGame(AbstractGame):
    BOARD_SIZE_SMALL = 7
    BOARD_SIZE_MEDIUM = 11
    BOARD_SIZE_LARGE = 19

    def __init__(
            self,
            ruleset_settings: RulesetSettings,
            solo: bool = False,
    ):
        """
        :param ruleset_settings: Settings of the ruleset
        :param solo: If True, the game only ends once all snakes are eliminated (instead of when at most one snake is
            left). The official engine does this for every ruleset if fewer than two snakes play.
        """

        super().__init__(ruleset_settings)

        self.food_spawn_chance = ruleset_settings.foodSpawnChance
        self.minimumFood = ruleset_settings.minimumFood
        self.snake_max_health = 100
        self.snake_start_size = 3
        self.solo = solo

    @staticmethod
    def ruleset_name():
        return 'standard'

    def create_initial_board_state(self, width: int, height: int, snake_ids: List[str]):

        board: BoardState = BoardState(width=width, height=height, turn=0)

        for snake_id in snake_ids:
            board.add_snake(Snake(snake_id=snake_id))

        self.place_snakes(board)
        self.place_food(board)

        return board

    def place_snakes(self, board: BoardState):
        # Same case distinction as the official rules (rules.PlaceSnakesAutomatically)
        num_snakes = len(board.snakes)
        if board.width == board.height:
            # we don't allow > 8 snakes on very small boards
            if num_snakes > 8 and board.width < StandardGame.BOARD_SIZE_SMALL:
                raise ValueError("Too many snakes for fixed start positions")

            # we can do fixed placement for up to 8 snakes on minimum sized boards
            if num_snakes <= 8 and board.width >= StandardGame.BOARD_SIZE_SMALL:
                return self.place_snakes_fixed(board=board)

            # for > 8 snakes, we can do distributed placement
            if board.width >= StandardGame.BOARD_SIZE_MEDIUM:
                return self.place_many_snakes_distributed(board=board)

        # last resort for unexpected board sizes we'll just randomly place snakes
        return self.place_snakes_randomly(board=board)

    def place_snakes_fixed(self, board: BoardState):
        # Create start 8 points
        width = board.width
        mn, md, mx = 1, int((width - 1) / 2), width - 2

        corner_points = [
            Position(mn, mn),
            Position(mn, mx),
            Position(mx, mn),
            Position(mx, mx),
        ]
        cardinal_points = [
            Position(mn, md),
            Position(md, mn),
            Position(md, mx),
            Position(mx, md),
        ]

        # Sanity check
        if len(board.snakes) > len(corner_points) + len(cardinal_points):
            raise ValueError(
                f"Too many snakes for this method (max snakes: {len(corner_points) + len(cardinal_points)})")

        # Randomly order them
        random.shuffle(corner_points)
        random.shuffle(cardinal_points)

        if random.random() < 0.5:
            starting_positions = corner_points + cardinal_points
        else:
            starting_positions = cardinal_points + corner_points

        # Assign to snakes in order given
        for i in range(len(board.snakes)):
            board.snakes[i].set_initial_position(starting_positions[i], n=self.snake_start_size)

    def place_many_snakes_distributed(self, board: BoardState):
        if len(board.snakes) > 16:
            raise ValueError("Too many snakes for this method (max snakes: 16)")

        quad_h_space = int(board.width / 2)
        quad_v_space = int(board.height / 2)

        h_offset = int(quad_h_space / 3)
        v_offset = int(quad_v_space / 3)

        # Quad 1
        quads = [[
            Position(h_offset, v_offset),
            Position(quad_h_space - h_offset, v_offset),
            Position(h_offset, quad_v_space - v_offset),
            Position(quad_h_space - h_offset, quad_v_space - v_offset)
        ]]

        # Quad 2
        quads.append([Position(board.width - point.x - 1, point.y) for point in quads[0]])

        # Quad 3
        quads.append([Position(point.x, board.height - point.y - 1) for point in quads[0]])

        # Quad 4
        quads.append([Position(board.width - point.x - 1, board.height - point.y - 1) for point in quads[0]])

        # Evenly distribute snakes across quadrants, randomly, by rotating through the quadrants. Within a quadrant,
        # a random free position is taken.
        current_quad = random.randint(0, 3)
        for snake in board.snakes:
            quad = quads[current_quad]
            position = quad.pop(random.randrange(len(quad)))
            snake.set_initial_position(position, n=self.snake_start_size)
            current_quad = (current_quad + 1) % len(quads)

    def place_snakes_randomly(self, board: BoardState):
        center = Position(x=(board.width - 1) // 2, y=(board.height - 1) // 2)

        for snake in board.snakes:
            # Recompute for every snake, such that already placed snakes are taken into account
            unoccupied_points = [p for p in self.get_even_unoccupied_points(board) if p != center]
            if len(unoccupied_points) == 0:
                raise ValueError('not enough space to place snake')

            snake.set_initial_position(random.choice(unoccupied_points), n=self.snake_start_size)

    def place_food(self, board: BoardState):
        if board.width == board.height and board.width >= StandardGame.BOARD_SIZE_SMALL:
            return self.place_food_fixed(board=board)

        return self.place_food_randomly(board=board)

    def place_food_fixed(self, board: BoardState):

        # Same as the official rules (rules.PlaceFoodFixed)
        center_position = Position(x=(board.width - 1) // 2, y=(board.height - 1) // 2)

        is_small_board = board.width * board.height < StandardGame.BOARD_SIZE_MEDIUM * StandardGame.BOARD_SIZE_MEDIUM

        # Up to 4 snakes can be placed such that food is nearby on small boards.
        # Otherwise, we skip this and only try to place food in the center.
        if len(board.snakes) <= 4 or not is_small_board:
            # Place 1 food within exactly 2 moves of each snake, but never towards the center or in a corner
            for s in board.snakes:
                snake_head = s.get_head()
                assert snake_head is not None

                possible_food_locations = [
                    Position(x=snake_head.x - 1, y=snake_head.y - 1),
                    Position(x=snake_head.x - 1, y=snake_head.y + 1),
                    Position(x=snake_head.x + 1, y=snake_head.y - 1),
                    Position(x=snake_head.x + 1, y=snake_head.y + 1),
                ]

                available_food_locations = []

                for p in possible_food_locations:
                    # Don't place in the center
                    if p == center_position:
                        continue

                    # Ignore points already occupied by food
                    if board.is_occupied_by_food(p):
                        continue

                    # Food must be further than snake from center on at least one axis
                    is_away_from_center = (
                        (p.x < snake_head.x < center_position.x)
                        or (center_position.x < snake_head.x < p.x)
                        or (p.y < snake_head.y < center_position.y)
                        or (center_position.y < snake_head.y < p.y)
                    )
                    if not is_away_from_center:
                        continue

                    # Don't spawn food in corners
                    if p.x in (0, board.width - 1) and p.y in (0, board.height - 1):
                        continue

                    available_food_locations.append(p)

                if len(available_food_locations) <= 0:
                    raise ValueError('not enough space to place food')

                food_position = random.choice(available_food_locations)
                food = Food.from_position(food_position, board.turn)
                board.add_food(food)

        # Finally, always place 1 food in center of board for dramatic purposes

        if board.is_occupied(center_position):
            raise ValueError('not enough space to place food')

        center_food = Food.from_position(center_position, board.turn)
        board.add_food(center_food)

    def place_food_randomly(self, board: BoardState):
        self.spawn_food(board=board, n=len(board.snakes))

    def is_known_board_size(self, board: BoardState):
        h = board.height
        w = board.width

        known_sizes = (StandardGame.BOARD_SIZE_SMALL, StandardGame.BOARD_SIZE_MEDIUM, StandardGame.BOARD_SIZE_LARGE)

        if h == w and h in known_sizes:
            return True
        else:
            return False

    def create_next_board_state(self, board: BoardState, moves: Dict[str, Direction], only_deterministic: bool = False):
        """
        Calculate the next board state in place. You should clone the board state before calling this method if you want
        to maintain the old state.

        :param board: Board state to operate on
        :param moves: Moves per agent to carry out
        :param only_deterministic: Only perform deterministic board updates, for example if mode supports non deterministic
        food spawn, disable if True
        """

        board.turn += 1
        board.lasers = []

        self.move_snakes(board=board, moves=moves)
        self.reduce_snake_health(board=board)
        self.maybe_damage_hazards(board=board)

        food_before_feeding = list(board.food)
        self.maybe_feed_snakes(board=board)

        if self.ruleset_settings.laser_enabled:
            self.fire_lasers(board=board, food_before_feeding=food_before_feeding)

        self.maybe_eliminate_snakes(board=board)

        now_dead_snakes = []

        for s in board.snakes:
            if not s.is_alive():
                now_dead_snakes.append(s)

        for s in now_dead_snakes:
            board.snakes.remove(s)
            board.dead_snakes.append(s)

        self.after_elimination(board=board)

        # As in the official rules, food is spawned after the eliminations, i.e. the bodies of snakes eliminated in
        # this turn do not block the food spawn anymore.
        if not only_deterministic:
            self.maybe_spawn_food(board=board)

    def fire_lasers(self, board: BoardState, food_before_feeding: List[Food]):
        """
        Laser mode: Every snake which ate food in this turn shoots a laser from its head in its current direction over
        the full board (wrapping around in wrapped modes). Every snake hit takes damage for every cell of its body on
        the laser (head cells take more damage). All lasers are fired simultaneously. Snakes running out of health are
        eliminated before the collision checks (like out of health or hazard eliminations).
        """
        shooters = [s for s in board.snakes if s.is_alive() and s.get_head() in food_before_feeding]

        # damage[victim_id][shooter_id]
        damage: Dict[str, Dict[str, int]] = {}
        for shooter in shooters:
            origin = shooter.get_head()
            direction = shooter.get_current_direction()
            cells = self.laser_cells(board=board, origin=origin, direction=direction)
            board.lasers.append(Laser(snake_id=shooter.snake_id, origin=origin, direction=direction, cells=cells))

            for snake in board.snakes:
                if not snake.is_alive():
                    continue
                # every cell counts once, even if multiple body parts are stacked on it
                hit_cells = set(cells) & set(snake.body)
                dmg = sum(self.ruleset_settings.laser_headDamage if c == snake.get_head()
                          else self.ruleset_settings.laser_bodyDamage for c in hit_cells)
                if dmg > 0:
                    damage.setdefault(snake.snake_id, {})[shooter.snake_id] = dmg

        for snake in board.snakes:
            if snake.snake_id not in damage:
                continue
            damage_by_shooter = damage[snake.snake_id]
            snake.health = max(snake.health - sum(damage_by_shooter.values()), 0)

            if self.snake_is_out_of_health(snake):
                # attributed to the shooter with the most damage, ties are broken by length, then by order
                by = max(damage_by_shooter,
                         key=lambda shooter_id: (damage_by_shooter[shooter_id], len(board.get_snake_by_id(shooter_id).body)))
                snake.elimination_event = EliminationEvent(cause=EliminatedCause.EliminatedByLaser, turn=board.turn, by=by)

    def laser_cells(self, board: BoardState, origin: Position, direction: Direction) -> List[Position]:
        """ Cells hit by a laser from origin (excluded) in direction until the border or (in wrapped modes) the origin
        is reached """
        cells = []
        p = self.maybe_wrap_position(origin.advanced(direction), board)
        while not board.is_out_of_bounds(p) and p != origin:
            cells.append(p)
            p = self.maybe_wrap_position(p.advanced(direction), board)
        return cells

    def after_elimination(self, board: BoardState):
        """ Deterministic hook which is executed after the eliminations and before the food spawn. Used e.g. by
        constrictor modes. """
        pass

    def move_snakes(self, board: BoardState, moves: Dict[str, Direction]):

        for i, snake in enumerate(board.snakes):

            if not snake.is_alive():
                continue

            if len(snake.body) == 0:
                raise ValueError('found snake with zero size body')

            move = moves[snake.snake_id]
            head = snake.get_head()

            try:
                new_head = head.advanced(move)
            except ValueError:

                current_direction = snake.get_current_direction()

                if current_direction is not None:
                    move = current_direction
                else:
                    move = Direction.UP

                new_head = head.advanced(move)

            # Append new head, pop old tail
            new_head = self.maybe_wrap_position(new_head, board)
            snake.body.insert(0, new_head)
            snake.body.pop()

    def reduce_snake_health(self, board: BoardState):

        for snake in board.snakes:
            snake.health -= 1

    def maybe_wrap_position(self, position: Position, board: BoardState) -> Position:
        """ Used in wrapped modes """
        return position

    def maybe_damage_hazards(self, board: BoardState):

        for snake in board.snakes:
            if not snake.is_alive():
                continue

            head = snake.get_head()
            assert head is not None
            
            for h in board.hazards:
                if h.is_position_equal_to(head):

                    foundFood = False
                    for food in board.food:
                        if food.is_position_equal_to(head):
                            foundFood = True

                    if foundFood:
                        continue

                    # Snake is in a hazard, reduce health. Negative damage heals, but never above max health.
                    snake.health = snake.health - self.ruleset_settings.hazardDamagePerTurn
                    snake.health = min(max(snake.health, 0), self.snake_max_health)

                    if self.snake_is_out_of_health(snake):
                        ee = EliminationEvent(cause=EliminatedCause.EliminatedByHazard, turn=board.turn, by=None)
                        snake.elimination_event = ee

    def maybe_eliminate_snakes(self, board: BoardState):

        # First order snake indices by length.
        # In multi-collision scenarios we want to always attribute elimination to the longest snake.
        snakes_by_length = sorted(board.snakes, key=lambda s: len(s.body))

        # First, iterate over all non-eliminated snakes and eliminate the ones
        # that are out of health or have moved out of bounds.
        for snake in board.snakes:
            if not snake.is_alive():
                continue

            if len(snake.body) <= 0:
                raise ValueError('snake is length zero')

            if self.snake_is_out_of_health(snake):
                # snake.eliminated_cause = EliminatedCause.EliminatedByOutOfHealth
                ee = EliminationEvent(cause=EliminatedCause.EliminatedByOutOfHealth, turn=board.turn, by=None)
                snake.elimination_event = ee
                continue

            if self.snake_is_out_of_bounds(snake, board_width=board.width, board_height=board.height):
                # snake.eliminated_cause = EliminatedCause.EliminatedByOutOfBounds
                ee = EliminationEvent(cause=EliminatedCause.EliminatedByOutOfBounds, turn=board.turn, by=None)
                snake.elimination_event = ee

                continue

        # Next, look for any collisions. Note we apply collision eliminations
        # after this check so that snakes can collide with each other and be properly eliminated.

        collision_eliminations: List[CollisionElimination] = []

        for snake in board.snakes:
            if not snake.is_alive():
                continue

            if len(snake.body) <= 0:
                raise ValueError('snake is length zero')

            # Check for self-collisions first
            if self.snake_has_body_collided(snake, snake):
                collision_eliminations.append(CollisionElimination(
                    snake_id=snake.snake_id,
                    cause=EliminatedCause.EliminatedBySelfCollision,
                    by=snake.snake_id))
                continue

            # Check for body collisions with other snakes second
            has_body_collided = False

            for other_snake in snakes_by_length:
                if snake.snake_id == other_snake.snake_id:
                    continue

                if not other_snake.is_alive():
                    continue

                if self.snake_has_body_collided(snake, other_snake):
                    collision_eliminations.append(CollisionElimination(
                        snake_id=snake.snake_id,
                        cause=EliminatedCause.EliminatedByCollision,
                        by=other_snake.snake_id))
                    has_body_collided = True
                    break

            if has_body_collided:
                continue

            # Check for head-to-heads last
            has_head_collided = False

            for other_snake in snakes_by_length:
                if snake.snake_id == other_snake.snake_id:
                    continue

                if not other_snake.is_alive():
                    continue

                if self.snake_has_lost_head_to_head(snake, other_snake):
                    collision_eliminations.append(CollisionElimination(
                        snake_id=snake.snake_id,
                        cause=EliminatedCause.EliminatedByHeadToHeadCollision,
                        by=other_snake.snake_id))
                    has_head_collided = True
                    break

            if has_head_collided:
                continue

        # Apply collision eliminations
        for elimination in collision_eliminations:
            for snake in board.snakes:
                if snake.snake_id == elimination.snake_id:
                    ee = EliminationEvent(cause=elimination.cause, turn=board.turn, by=elimination.by)
                    snake.elimination_event = ee

                    break

    def snake_is_out_of_health(self, s: Snake):
        return s.health <= 0

    def snake_is_out_of_bounds(self, s: Snake, board_width: int, board_height: int):

        head = s.get_head()
        assert head is not None

        if head.x < 0 or head.x >= board_width:
            return True
        elif head.y < 0 or head.y >= board_height:
            return True

        return False

    def snake_has_body_collided(self, s: Snake, other: Snake):

        head = s.get_head()
        assert head is not None

        for i, body in enumerate(other.body):
            if i == 0:
                continue
            elif body.x == head.x and body.y == head.y:
                return True

        return False

    def snake_has_lost_head_to_head(self, s: Snake, other: Snake):
        head = s.get_head()
        other_head = other.get_head()
        assert head is not None
        assert other_head is not None

        if head.x == other_head.x and head.y == other_head.y:
            return len(s.body) <= len(other.body)

        return False

    def maybe_feed_snakes(self, board: BoardState):

        food_not_eaten = []

        for f in board.food:

            food_has_been_eaten = False
            for snake in board.snakes:

                # Ignore eliminated and zero-length snakes, they can't eat.
                if not snake.is_alive() or len(snake.body) == 0:
                    continue

                head = snake.get_head()
                if head.is_position_equal_to(f):
                    self.feed_snake(snake)
                    food_has_been_eaten = True

            if not food_has_been_eaten:
                food_not_eaten.append(f)

        board.food = food_not_eaten

    def feed_snake(self, snake: Snake):
        self.grow_snake(snake)
        snake.health = self.snake_max_health

    def grow_snake(self, snake: Snake):
        if len(snake.body) > 0:
            tail = snake.get_tail()
            assert tail is not None
            snake.body.append(tail)

    def maybe_spawn_food(self, board: BoardState):

        num_current_food = len(board.food)

        if num_current_food < self.minimumFood:
            return self.spawn_food(board=board, n=self.minimumFood - num_current_food)
        # Same roll as the official rules (maps.StandardMap). Note that this results in an effective
        # spawn probability of (foodSpawnChance - 1) percent.
        elif self.food_spawn_chance > 0 and (100 - np.random.randint(100)) < self.food_spawn_chance:
            return self.spawn_food(board=board, n=1)

    def spawn_food(self, board: BoardState, n):

        unoccupied_points = self.get_unoccupied_points(board=board, include_possible_moves=False)
        n = min(n, len(unoccupied_points))

        if n > 0:
            point_indices = np.random.choice(len(unoccupied_points), size=n, replace=False)

            for i in range(n):
                food = Food.from_position(unoccupied_points[point_indices[i]], board.turn)
                board.add_food(food)

    def get_unoccupied_points(self, board: BoardState, include_possible_moves) -> List[Position]:

        occupied: GridMap[bool] = GridMap(width=board.width, height=board.height)

        for f in board.food:
            occupied.set_value_at_position(f, True)

        for snake in board.snakes:
            for i, p in enumerate(snake.body):
                occupied.set_value_at_position(p, True, check_range=True)

                if i == 0 and not include_possible_moves:
                    for n in DirectionUtil.neighbor_positions(p):
                        occupied.set_value_at_position(n, True, check_range=True)

        unoccupied_points = []
        for y in range(board.height):
            for x in range(board.width):
                if not occupied.get_value_at(x=x, y=y):
                    unoccupied_points.append(Position(x=x, y=y))

        return unoccupied_points

    def get_even_unoccupied_points(self, board: BoardState) -> List[Position]:

        unoccupied_points = self.get_unoccupied_points(board=board, include_possible_moves=True)
        even_unoccupied_points = list(filter(lambda c: (c.x + c.y) % 2 == 0, unoccupied_points))
        return even_unoccupied_points

    def is_game_over(self, board: BoardState) -> bool:
        num_snakes_remaining = 0

        for s in board.snakes:
            if s.is_alive():
                num_snakes_remaining += 1

        if self.solo:
            return num_snakes_remaining == 0

        return num_snakes_remaining <= 1
