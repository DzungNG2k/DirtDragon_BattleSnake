import math
from typing import List, Optional, Tuple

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


class KILabAgent(BaseAgent):
    def get_name(self):
        return "Dirt DRAGON"

    def get_head(self):
        return "viper"

    def get_tail(self):
        return "bolt"

    def start(self, game_info: GameInfo, turn: int, board: BoardState, you: Snake):
        pass

    def move(
        self, game_info: GameInfo, turn: int, board: BoardState, you: Snake
    ) -> MoveResult:
        grid_map: GridMap[Occupant] = board.generate_grid_map()

        food_action = self.follow_food(you, board, grid_map)
        if food_action is not None:
            return MoveResult(direction=food_action)

        random_action = self.random_action(you, board, grid_map)
         
        return MoveResult(direction=random_action)

    def end(self, game_info: GameInfo, turn: int, board: BoardState, you: Snake):
        pass

    @staticmethod
    def proximity_collision_warning(
        check_location: Position, board: BoardState, grid_map: GridMap
    ) -> int:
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
            elif grid_map.get_value_at_position(checked) == Occupant.Snake:
                alert += 1
        return alert
        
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
                            proximity = KILabAgent.proximity_collision_warning(
                                next_position, board, grid_map
                            )
                            score = distance + proximity * 0.25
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
