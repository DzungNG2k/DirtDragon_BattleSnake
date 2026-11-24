from environment.Battlesnake.model.Position import Position
from environment.Battlesnake.model.Direction import Direction
from typing import List, Optional, Tuple, Union
from .EliminationEvent import EliminationEvent
from environment.Battlesnake.helper.DirectionUtil import DirectionUtil


class Snake:

    def __init__(
            self,
            snake_id: str,
            snake_name: Optional[str] = None,
            snake_color: Optional[Tuple[int, int, int]] = None,
            snake_head_icon: Optional[str] = None,
            snake_tail_icon: Optional[str] = None,
            health: int = 100,
            body: Optional[List[Position]] = None,
            latency: Optional[str] = None,
            shout: Optional[str] = None,
            squad: Optional[str] = None,
    ):

        self.snake_id = snake_id
        self.snake_name = snake_name
        self.snake_color = snake_color
        # if self.snake_color is None:
        #     self.snake_color = (randint(0,255), randint(0,255), randint(0,255))
        self.snake_head_icon = snake_head_icon
        self.snake_tail_icon = snake_tail_icon
        self.body: List[Position] = body if body is not None else []
        self.health = health
        self.latency = latency
        self.shout = shout
        self.squad = squad
        self.elimination_event: Optional[EliminationEvent] = None

    def __eq__(self, other: Union['Snake', str]):
        if isinstance(other, str):
            return self.snake_id == other
        return self.snake_id == other.snake_id

    def __str__(self):
        return f'{self.snake_name}: {str(self.body)}'

    def __repr__(self):
        return str(self)

    def is_alive(self):
        return self.elimination_event is None

    def get_head(self, check_alive=True) -> Optional[Position]:
        if not check_alive or self.is_alive():
            return self.body[0]
        else:
            return None

    def get_tail(self, check_alive=True) -> Optional[Position]:
        if not check_alive or self.is_alive():
            return self.body[len(self.body) - 1]
        else:
            return None

    def get_length(self):
        # if the view is limited, the length of other snakes only counts the visible parts
        return len(self.body)

    def get_current_direction(self) -> Optional[Direction]:
        if not self.is_alive() or len(self.body) <= 1:
            return None

        current_position = self.body[0]
        previous_position = self.body[1]

        return DirectionUtil.direction_to_reach_field(previous_position, current_position)

    def set_initial_position(self, starting_position: Position, n=1):
        self.body = [starting_position] * n

    def possible_actions(self):
        """
        Gibt alle erlaubten Richtungen zurück, in die sich die Schlange bewegen darf
        :return: Typ Direction
        """
        head_direction = self.get_current_direction()

        return DirectionUtil.possible_actions(head_direction)

    def export_json(self, view_kernel: Optional[List[Position]] = None):
        if view_kernel is not None:
            # add only the parts of the body that are in the view kernel and summarize the collections of parts
            # that are not in the view kernel with a dummy Position object
            body_exported = []
            for i, part in enumerate(self.body):
                if part in view_kernel:
                    body_exported.append(part.export_json())
                else:
                    if i == 0 or (i > 0 and self.body[i - 1] in view_kernel):
                        body_exported.append(Position(-1, -1).export_json())
            if len(body_exported) == 0:
                body_exported.append(Position(-1, -1).export_json())
        else:
            body_exported = [part.export_json() for part in self.body]
        return {
            "id": self.snake_id,
            "name": self.snake_name or "Unknown",
            "health": self.health if view_kernel is None else None, # Do not show health in imperfect mode, otherwise the length of the snake is revealed
            "latency": self.latency,
            "body": body_exported,
            "length": len(body_exported),
            "elimination_event": self.elimination_event.export_json() if self.elimination_event is not None else None, # not in the official API
            "head": body_exported[0] if not view_kernel or body_exported[0] != Position(-1, -1).export_json() else None,
            "squad": str(self.squad) if self.squad is not None else None,
            "customizations": {"head": self.snake_head_icon, "tail": self.snake_tail_icon, "color": self.snake_color or (0, 0, 0)}
        }
