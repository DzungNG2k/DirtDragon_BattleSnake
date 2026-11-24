import copy

from .Food import Food
from .Hazard import Hazard
from .Laser import Laser
from .Snake import Snake
from typing import List, Optional
from .Position import Position
from .grid_map import GridMap
from .Occupant import Occupant
import time


class BoardState:

    def __init__(
            self,
            turn: int,
            width: int,
            height: int,
            snakes: Optional[List[Snake]] = None,
            dead_snakes: Optional[List[Snake]] = None,
            food: Optional[List[Food]] = None,
            hazards: Optional[List[Hazard]] = None,
            royale_seed=None,
            lasers: Optional[List[Laser]] = None,
    ):

        if width < 3 or height < 3:
            raise Exception("World size must be at least 3x3")

        self.snakes: List[Snake] = snakes if snakes is not None else []  # contains only alive snakes
        self.dead_snakes: List[Snake] = dead_snakes if dead_snakes is not None else []
        self.food: List[Food] = food if food is not None else []
        self.hazards: List[Hazard] = hazards if hazards is not None else []
        self.lasers: List[Laser] = lasers if lasers is not None else []  # lasers fired in the last turn
        self.height = height
        self.width = width
        self.turn = turn
        self.royale_seed = royale_seed if royale_seed else int(time.time())

    def get_alive_and_dead_snakes(self):
        return self.snakes + self.dead_snakes

    def add_snake(self, snake: Snake):
        self.snakes.append(snake)

    def add_food(self, f: Food):
        self.food.append(f)

    def get_snake_by_id(self, snake_id) -> Optional[Snake]:
        for s in self.snakes:
            if s.snake_id == snake_id:
                return s

        return None

    def get_dead_snake_by_id(self, snake_id) -> Optional[Snake]:
        for s in self.dead_snakes:
            if s.snake_id == snake_id:
                return s

        return None

    def get_alive_or_dead_snake_by_id(self, snake_id) -> Optional[Snake]:
        return self.get_snake_by_id(snake_id) or self.get_dead_snake_by_id(snake_id)

    def is_out_of_bounds(self, p: Position):

        if p.x < 0 or p.x >= self.width:
            return True
        if p.y < 0 or p.y >= self.height:
            return True

        return False

    def is_occupied_by_food(self, p: Position):
        """Returns if the field is occupied by food"""

        for f in self.food:
            if f == p:
                return True
        return False

    def is_occupied_by_snake(self, p: Position):
        """Returns if the field is occupied by snake"""

        for s in self.snakes:
            for b in s.body:
                if b == p:
                    return True

        return False

    def is_occupied(self, p: Position):
        return self.is_occupied_by_food(p) or self.is_occupied_by_snake(p)

    def generate_grid_map(self) -> GridMap[Occupant]:

        grid_cache: GridMap = GridMap(self.width, self.height)

        for f in self.food:
            grid_cache.set_value_at_position(f, Occupant.Food)

        for snake in self.snakes:
            if not snake.is_alive():
                continue

            for b in snake.body:
                grid_cache.set_value_at_position(b, Occupant.Snake, True)

        return grid_cache

    def finished(self):
        # TODO: does not work in squad mode
        return len(self.snakes) <= 1

    def get_all_snakes_sorted(self, reverse=False):

        def c(s: Snake):
            if s.elimination_event is None:
                return 9999999
            else:
                return s.elimination_event.turn

        all_snakes = self.get_alive_and_dead_snakes()
        snakes = sorted(all_snakes, key=c, reverse=reverse)
        return snakes

    def export_json(self, you: Optional[Snake], include_dead_snakes=False, view_kernel: Optional[List[Position]] = None):
        viewable_food = []
        for f in self.food:
            if view_kernel is None or f in view_kernel or f.spawn_turn is None or f.spawn_turn == self.turn:
                viewable_food.append(f.export_json())
        data = {
            "height": self.height,
            "width": self.width,
            "food": viewable_food,
            "hazards": [h.export_json() for h in self.hazards if view_kernel is None or (h in view_kernel)],
            "snakes": [s.export_json(view_kernel=view_kernel if you and you.snake_id != s.snake_id else None) for s in self.snakes],
        }
        # laser mode, not in the official API. In the limited view mode, only the visible part of the lasers is exported
        lasers = [l.export_json(view_kernel=view_kernel) for l in self.lasers]
        lasers = [l for l in lasers if l is not None]
        if lasers:
            data["lasers"] = lasers
        if include_dead_snakes:
            data.update({"dead_snakes": [s.export_json() for s in self.dead_snakes]})
        return data

    def clone(self):
        return copy.deepcopy(self)

    @staticmethod
    def is_obstacle(o: Occupant):
        if o == Occupant.Snake:
            return True
        return False
