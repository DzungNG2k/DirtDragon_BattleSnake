import math
from collections import deque
from typing import List, Optional, Tuple, Set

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

ENEMY_HEAD_PENALTY = 8  # Penalty for moving into a cell adjacent to an enemy head
TOUCHING_MAYBE = 5 # Penalty ratio for moving near wall or snake body, but not into it. This is a "maybe" collision, because the snake may move away next turn.
LOVESPACE = 3 # This is our burrow.
CENTER = 2 # Score for moving towards the center of the board. This is a "maybe" collision, because the snake may move away next turn.
HUNGRY = 80 
class KILabAgent(BaseAgent):
    def get_name(self):
        return "Dirt DRAGON"

    def get_head(self):
        return "happy"

    def get_tail(self):
        return "coffee"

    def start(self, game_info: GameInfo, turn: int, board: BoardState, you: Snake):
        pass

    def move(
        self, game_info: GameInfo, turn: int, board: BoardState, you: Snake
    ) -> MoveResult:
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
        """Returns a set of all occupied cells on the board, excluding moving tails."""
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
        """Returns a set of all enemy head positions on the board."""
        enemy_heads = set()
        for snake in board.snakes:
            if snake.snake_id != you.snake_id and snake.body:
                head = snake.body[0]
                if not board.is_out_of_bounds(head):
                    enemy_heads.add(head)
        return enemy_heads
    
    def observed_area(self, snake: Snake, board: BoardState, grid_map: GridMap) -> List[Position]:
        #return observed_area
        pass
    
    def controlled_overall_area(self, snake: Snake, board: BoardState, grid_map: GridMap) -> int:
        #return score
        return None
    
    def distance_to_center(self, location: Position, board: BoardState) -> int:
        center = Position(board.width // 2, board.height // 2)
        return abs(location.x - center.x) + abs(location.y - center.y)

    def follow_food(self, snake: Snake, board: BoardState, grid_map: GridMap):
        head = snake.get_head()
        if not board.food:
            return None
        min_distance = math.inf
        min_path = None
        for food in board.food:
            distance, path = KILabAgent.a_star_search(head, food, board, grid_map)
            if distance is not None and distance < min_distance:
                if path and path[0][1] in snake.possible_actions():
                    next_position = head.advanced(path[0][1])
                    if not board.is_out_of_bounds(next_position):
                        next_value = grid_map.get_value_at_position(next_position)
                        if next_value != Occupant.Snake:
                            proximity = KILabAgent.proximity_collision_warning(next_position, board, grid_map)
                            space = self.flood_fill(next_position, self.occupied_cells(snake, board), board)
                            distance_to_center = self.distance_to_center(next_position, board)
                            score = distance + proximity * TOUCHING_MAYBE/10 - space * LOVESPACE/10 - distance_to_center * CENTER/10
                            if next_position in self.enemy_head_positions(snake, board):
                                score += ENEMY_HEAD_PENALTY  # prioritize avoiding enemy heads
                            if score < min_distance:
                                min_distance = score
                                min_path = path[0][1]
        if min_path is not None:
            return min_path
        return None        
            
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
        best_direction, best_score = None, None

        for direction in snake.possible_actions() or []:
            nxt = head.advanced(direction)
            if board.is_out_of_bounds(nxt) or nxt in occupied:
                continue
            
            space = self.flood_fill(nxt, occupied, board)
            proximity = self.proximity_collision_warning(nxt, board, grid_map)
            distance_to_center = self.distance_to_center(nxt, board)
            score = min(space, 2 * len(snake.body)) - proximity * TOUCHING_MAYBE - distance_to_center * CENTER/10  # enough room is enough, don't over-value it
            if nxt in self.enemy_head_positions(snake, board):
                score -= ENEMY_HEAD_PENALTY  # avoid enemy heads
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
                    queue.put(new_cost + heuristic, neighbor)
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
