import math
from collections import deque
from typing import Dict, List, Optional, Tuple, Set

import numpy as np
from environment.Battlesnake.agents.BaseAgent import BaseAgent
from environment.Battlesnake.helper.DirectionUtil import DirectionUtil
from environment.Battlesnake.model.board_state import BoardState
from environment.Battlesnake.model.Direction import Direction
from environment.Battlesnake.model.GameInfo import GameInfo
from environment.Battlesnake.model.grid_map import GridMap
from environment.Battlesnake.model.MoveResult import MoveResult
from environment.Battlesnake.model.Occupant import Occupant
from environment.Battlesnake.model.Position import Position
from environment.Battlesnake.model.Snake import Snake
from environment.Battlesnake.util.kl_priority_queue import KLPriorityQueue
from environment.Battlesnake.exporter.Exporter import Exporter

ENEMY_HEAD_PENALTY = 18  # Penalty for moving into a cell adjacent to an enemy head
TOUCHING_MAYBE = 9 # Penalty ratio for moving near wall or snake body, but not into it.
LOVESPACE = 7.5 # This is our burrow.
CENTER = 4 # Score for moving towards the center of the board.
HUNGRY = 95 
LASER_HEAD_DAMAGE = 50
LASER_BODY_DAMAGE = 10
LASER_SCORE_WEIGHT = 0.8  # Weight for scoring laser hits on enemies
ENEMY_LASER_PROBABILITY = 0.85 
ENEMY_LASER_PENALTY = ENEMY_LASER_PROBABILITY * LASER_SCORE_WEIGHT * LASER_HEAD_DAMAGE 
MEMORY_MAX_AGE = 20
FOOD_STALE_PENALTY = 7
HIDDEN_HEAD_MAX_AGE = 2
HIDDEN_HEAD_PENALTY = 7
class KILabAgent(BaseAgent):
    def __init__(self):
        self.reset_memory()
    def reset_memory(self):
        self.food_memory: Dict[Position, int] = {}
        self.enemy_memory: Dict[str, Tuple[Position, int]] = {}
        self.memory_turn: Optional[int] = None

    def get_name(self):
        return "Dirt DRAGON"

    def get_head(self):
        return "happy"

    def get_tail(self):
        return "coffee"

    def start(self, game_info: GameInfo, turn: int, board: BoardState, you: Snake):
        self.reset_memory()

    def update_memory(self, game_info: GameInfo, turn: int, board: BoardState, you: Snake):
        if self.memory_turn == turn:
            return #already updated this turn
        self.memory_turn = turn
        radius = game_info.ruleset_settings.viewRadius
        visible = None if radius == -1 else set(Exporter.get_view_kernel(board, you, radius))

        def seen(pos: Position) -> bool:
            return visible is None or pos in visible

        current_food = self.food_positions(board)
        for pos in list(self.food_memory):
            if seen(pos) and pos not in current_food:
                del self.food_memory[pos]
            elif turn - self.food_memory[pos] > MEMORY_MAX_AGE:
                del self.food_memory[pos]
        for cell in current_food:
            self.food_memory[cell] = turn

        alive_enemies = set()
        for snake in board.snakes:
            if snake.snake_id == you.snake_id:
                continue
            alive_enemies.add(snake.snake_id)
            if snake.body and not board.is_out_of_bounds(snake.body[0]):
                self.enemy_memory[snake.snake_id] = (snake.body[0], turn)
        for sid in list(self.enemy_memory):
            _, seen_turn = self.enemy_memory[sid]
            if sid not in alive_enemies or turn - seen_turn > MEMORY_MAX_AGE:
                del self.enemy_memory[sid]                        

    def move(
        self, game_info: GameInfo, turn: int, board: BoardState, you: Snake
    ) -> MoveResult:
        self.update_memory(game_info, turn, board, you)
        grid_map: GridMap[Occupant] = board.generate_grid_map()
        if you.health < HUNGRY:
            food_action = self.follow_food(you, board, grid_map)
            if food_action is not None:
                return MoveResult(direction=food_action)

        explore_action = self.explore_action(you, board, grid_map)
        if explore_action is not None:
            return MoveResult(direction=explore_action)

        random_action = self.random_action(you, board, grid_map)
        if random_action is not None:
            return MoveResult(direction=random_action)

        return MoveResult(direction=Direction.DOWN)

    def end(self, game_info: GameInfo, turn: int, board: BoardState, you: Snake):
        pass

    @staticmethod
    def manhattan(a: Position, b: Position) -> int:
        return abs(a.x - b.x) + abs(a.y-b.y)

    def hidden_head_risk(self, cell: Position) -> bool:
        turn = self.memory_turn
        for head, seen_turn in self.enemy_memory.values():
            age = turn -seen_turn
            if 1<= age <= HIDDEN_HEAD_MAX_AGE and self.manhattan(cell, head) <= age + 1:
                return True
        return False    

    @staticmethod
    def proximity_collision_warning(check_location: Position, board: BoardState, grid_map: GridMap) -> int:
        alert = 0
        for direction in (
            Direction.UP,
            Direction.RIGHT,
            Direction.DOWN,
            Direction.LEFT,
        ):
            checked = check_location.advanced(direction)
            if board.is_out_of_bounds(checked):
                alert += 1
            if grid_map.get_value_at_position(checked) == Occupant.Snake:
                alert += 2    
        return alert
    
    def occupied_cells(self, you: Snake, board: BoardState) -> Set[Position]:
        occupied = set()
        for snake in board.snakes:
            body = snake.body
            is_you = snake.snake_id == you.snake_id
            for i, part in enumerate(body):
                if board.is_out_of_bounds(part):
                    continue  # hidden segment
                if is_you and i == len(body) - 1 and len(body) >= 2 and body[-1] != body[-2]:
                    continue  # our tail moves away this turn
                occupied.add(part)
        return occupied

    def flood_fill(self, start: Position, occupied: Set[Position], board: BoardState) -> int:
            visited = {start}
            queue = deque([start])
            while queue:
                current = queue.popleft()
                for nb in DirectionUtil.neighbor_positions(current):
                    if nb in visited or board.is_out_of_bounds(nb) or nb in occupied:
                        continue
                    visited.add(nb)
                    queue.append(nb)
            return len(visited) - 1

    def enemy_head_positions(self, you: Snake, board: BoardState) -> Set[Position]:
        enemy_heads = set()
        for snake in board.snakes:
            if snake.snake_id != you.snake_id and snake.body:
                head = snake.body[0]
                if not board.is_out_of_bounds(head):
                    enemy_heads.add(head)
        return enemy_heads

    @staticmethod
    def food_positions(board: BoardState) -> Set[Position]:
        return {Position(food.x, food.y) for food in board.food}
    
    @staticmethod
    def laser_positions(origin: Position, direction: Direction, board: BoardState) ->  Set[Position]:
        laser_positions = set()      
        ray = origin.advanced(direction)
        while ray is not None and not board.is_out_of_bounds(ray):
            laser_positions.add(ray)
            ray = ray.advanced(direction)
        return laser_positions

    def visible_enemy_damage(self, board: BoardState, you: Snake) -> Dict[Position, int]:
        damage: Dict[Position, int] = {}
        for snake in board.snakes:
            if snake.snake_id == you.snake_id:
                continue
            for i, part in enumerate(snake.body):
                if board.is_out_of_bounds(part):
                    continue
                value = LASER_HEAD_DAMAGE if i == 0 else LASER_BODY_DAMAGE
                damage[part] = max(damage.get(part, 0), value)
        return damage

    def predict_enemy_laser(self, you: Snake, board: BoardState) -> Set[Position]:
            threat: Set[Position] = set()
            food_positions = self.food_positions(board)
            for snake in board.snakes:
                if snake.snake_id == you.snake_id or not snake.body:
                    continue
                head = snake.body[0]
                if board.is_out_of_bounds(head):
                    continue 
                for direction in (Direction.UP, Direction.RIGHT, Direction.DOWN, Direction.LEFT):
                    food_cell = head.advanced(direction)
                    if food_cell not in food_positions:
                        continue
                    threat |= self.laser_positions(food_cell, direction, board)
            return threat

    def own_laser_score(self, origin: Position, direction: Direction, board: BoardState, 
                        you: Snake, enemy_damage: Dict[Position, int] ) -> int:
        own_body = set(you.body)
        score = 0
        for cell in self.laser_positions(origin, direction, board):
            score += enemy_damage.get(cell, 0)
            if cell in own_body:
                score -= LASER_BODY_DAMAGE
        return LASER_SCORE_WEIGHT * score

    @staticmethod
    def distance_to_center(location: Position, board: BoardState) -> int:
        center = Position(board.width // 2, board.height // 2)
        return abs(location.x - center.x) + abs(location.y - center.y)
        
    def follow_food(self, snake: Snake, board: BoardState, grid_map: GridMap):
        if not self.food_memory:
            return None

        turn = self.memory_turn
        head = snake.get_head()
        occupied = self.occupied_cells(snake, board)
        enemy_heads = self.enemy_head_positions(snake, board)
        enemy_damage = self.visible_enemy_damage(board, snake)
        enemy_laser_threats = self.predict_enemy_laser(snake, board)
        visible_food_positions = self.food_positions(board)
        possible_actions = snake.possible_actions() or []

        best_score = - math.inf
        best_direction = None
        for food, seen_turn in self.food_memory.items():
            age = turn - seen_turn
            distance, path = KILabAgent.a_star_search(head, food, board, grid_map)
            if distance is None or not path:
                continue

            direction = path[0][1]
            if direction not in possible_actions:
                continue

            next_position = head.advanced(direction)
            if board.is_out_of_bounds(next_position):
                continue
            if grid_map.get_value_at_position(next_position) == Occupant.Snake:
                continue

            proximity = KILabAgent.proximity_collision_warning(next_position, board, grid_map)
            space = self.flood_fill(next_position, occupied, board)
            distance_to_center = KILabAgent.distance_to_center(next_position, board)
            score = - distance - proximity * TOUCHING_MAYBE / 10 + space * LOVESPACE / 10 + distance_to_center * CENTER / 10
            score -= FOOD_STALE_PENALTY * age

            if next_position in enemy_heads:
                score -= ENEMY_HEAD_PENALTY  # prioritize avoiding enemy heads
            if self.hidden_head_risk(next_position):
                score -= HIDDEN_HEAD_PENALTY
            if next_position in visible_food_positions:
                score += self.own_laser_score(next_position, direction, board, snake, enemy_damage)
            if next_position in enemy_laser_threats:
                score -= ENEMY_LASER_PENALTY  # prioritize avoiding enemy laser threats

            if score >  best_score:
                best_score = score
                best_direction = direction

        return best_direction      
            
    def random_action(self, snake: Snake, board: BoardState, grid_map: GridMap):
        # select a random action from the possible actions without hitting a wall
        
        possible_actions = snake.possible_actions()
        head = snake.get_head()
        
        if possible_actions is None:
            return Direction.UP

        possible_actions_filtered = []
        for action in possible_actions:
            neighbor_position = head.advanced(action)

            if board.is_out_of_bounds(neighbor_position):
                continue
            if grid_map.get_value_at_position(neighbor_position) == Occupant.Snake:
                continue
            possible_actions_filtered.append(action)

        if len(possible_actions_filtered) == 0:
            return Direction.RIGHT

        return np.random.choice(possible_actions_filtered)
        
    def explore_action(self, snake: Snake, board: BoardState, grid_map: GridMap):
        head = snake.get_head()
        occupied = self.occupied_cells(snake, board)
        enemy_heads = self.enemy_head_positions(snake, board)
        enemy_damage = self.visible_enemy_damage(board, snake)
        enemy_laser_threats = self.predict_enemy_laser(snake, board)
        food_positions = self.food_positions(board)
        best_direction, best_score = None, None

        for direction in snake.possible_actions() or []:
            nxt = head.advanced(direction)
            if board.is_out_of_bounds(nxt) or nxt in occupied:
                continue

            space = self.flood_fill(nxt, occupied, board)
            proximity = self.proximity_collision_warning(nxt, board, grid_map)
            distance_to_center = KILabAgent.distance_to_center(nxt, board)
            score = min(space, 2 * len(snake.body)) - proximity * TOUCHING_MAYBE - distance_to_center * CENTER / 10

            if nxt in enemy_heads:
                score -= ENEMY_HEAD_PENALTY  # avoid enemy heads
            if self.hidden_head_risk(nxt):
                score -= HIDDEN_HEAD_PENALTY    
            if nxt in food_positions:
                # Higher score is better here, so a positive laser value raises the score
                score += self.own_laser_score(nxt, direction, board, snake, enemy_damage)
            if nxt in enemy_laser_threats:
                score -= ENEMY_LASER_PENALTY  # prioritize avoiding enemy laser threats

            if best_score is None or score > best_score:
                best_score = score
                best_direction = direction

        return best_direction
    
    @staticmethod
    def a_star_search(
        start_field: Position,
        search_field: Position,
        board: BoardState,
        grid_map: GridMap,
    ) -> Tuple[int, List[Tuple[Position, Direction]]]:
        queue = KLPriorityQueue()
        came_from = {}
        cost_so_far = {}


        # Berechnung des Pfades
        cost = None
        path: List[Tuple[Position, Direction]] = None
        queue.put(0,start_field)
        came_from[start_field] = (None, None)
        cost_so_far[start_field] = 0

        while not queue.empty():
            current_field: Position = queue.get()
            if current_field == search_field:
                break
            for neighbor in DirectionUtil.neighbor_positions(current_field):
                if board.is_out_of_bounds(neighbor):
                    continue
                if grid_map.get_value_at_position(neighbor) == Occupant.Snake:
                    continue
                new_cost = cost_so_far[current_field] + 1
                if neighbor not in cost_so_far or new_cost < cost_so_far[neighbor]:
                    cost_so_far[neighbor] = new_cost
                    heuristic = abs(neighbor.x - search_field.x) + abs(neighbor.y - search_field.y)
                    queue.put(new_cost + heuristic + 0.001, neighbor)
                    came_from[neighbor] = (current_field,
                        DirectionUtil.direction_to_reach_field(current_field, neighbor),
                    )

        if search_field not in came_from:
            return None, None

        curr: Optional[Position] = search_field
        path: List[Tuple[Position, Direction]] = []
        while curr != start_field:
            prev, direction = came_from[curr]
            path.append((curr, direction))
            curr = prev

        path.reverse()
        cost = cost_so_far[search_field]
        return cost, path
