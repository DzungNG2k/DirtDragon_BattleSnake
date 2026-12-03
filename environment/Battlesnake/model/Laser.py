from typing import List, Optional

from .Direction import Direction
from .Position import Position


class Laser:
    """
    A laser shot by a snake after eating food (laser mode).
    In the limited view mode, snake_id, origin and direction are None if the origin is not visible and cells only
    contains the visible cells.
    """

    def __init__(self, snake_id: Optional[str], origin: Optional[Position], direction: Optional[Direction],
                 cells: List[Position]):
        self.snake_id = snake_id  # id of the shooting snake
        self.origin = origin  # head of the shooting snake, not part of the cells hit by the laser
        self.direction = direction
        self.cells = cells  # all cells hit by the laser

    def export_json(self, view_kernel: Optional[List[Position]] = None) -> Optional[dict]:
        """ Returns None if the laser is not visible at all in the view kernel """
        cells = self.cells
        origin_visible = True
        if view_kernel is not None:
            cells = [c for c in self.cells if c in view_kernel]
            origin_visible = self.origin in view_kernel
            if not origin_visible and len(cells) == 0:
                return None

        return {
            "snake_id": self.snake_id if origin_visible else None,
            "origin": self.origin.export_json() if origin_visible else None,
            "direction": self.direction.value if origin_visible else None,
            "cells": [c.export_json() for c in cells],
        }
