import os
import json
from datetime import datetime
from typing import List, Set

import numpy as np


from environment.Battlesnake.model.Position import Position
from environment.Battlesnake.model.GameInfo import GameInfo
from environment.Battlesnake.model.Snake import Snake
from environment.Battlesnake.model.board_state import BoardState


class Exporter:
    def __init__(
        self,
        output_folder="replays",
        file_name=None,
        append_date=False,
        view_radius: int = -1,
    ):
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)

        date = datetime.now().strftime("%y-%m-%d_%H-%M-%S-%f")
        filename = file_name or date
        if append_date:
            filename += date

        if not filename.endswith(".replay"):
            filename += ".replay"

        self.outpath = os.path.join(output_folder, filename)
        self.tempfile = os.path.join(
            output_folder, filename.replace(".replay", ".temp")
        )
        self.view_radius = view_radius

        self.game_meta_info = {}
        self.history = []

    def add_initial_state(self, game_info: GameInfo, board: BoardState):
        self.game_meta_info = game_info.export_json()
        self.history.append(board.export_json(None, True))

    def add_latest_game_step(self, board: BoardState, is_game_over: bool):
        self.history.append(board.export_json(None, True))

        if is_game_over:
            self.write_replay_to_file()

    def write_replay_to_file(self):
        with open(self.tempfile, "w+") as f:
            json.dump(
                {
                    "game": self.game_meta_info,
                    "total_turns": len(self.history),
                    "moves": self.history,
                },
                f,
            )

        os.rename(self.tempfile, self.outpath)
        print(f"Success! Wrote to {self.outpath}")

    @staticmethod
    def get_view_kernel(
        board: BoardState, you: Snake, view_radius: int
    ) -> List[Position]:
        # compute the view kernel around the snake's head
        snake_head = you.body[0]
        view_kernel: Set[Position] = set()
        for x_offset in range(-view_radius, view_radius + 1):
            for y_offset in range(-view_radius, view_radius + 1):
                manhattan_distance = abs(x_offset) + abs(y_offset)
                if manhattan_distance <= view_radius:
                    position = Position(
                        x_offset + snake_head.x,
                        y_offset + snake_head.y,
                    )
                    if not board.is_out_of_bounds(position):
                        view_kernel.add(position)

        # laser mode: the cells hit by lasers in the last turn are revealed to all snakes. The origin of a laser (where the
        # food was eaten) is not part of the cells and stays hidden, such that the shooter is not revealed.
        for laser in board.lasers:
            view_kernel.update(laser.cells)

        return list(view_kernel)

    @staticmethod
    def export_request(game_info: GameInfo, turn: int, board: BoardState, you: Snake):
        view_radius = game_info.ruleset_settings.viewRadius
        return {
            "game": game_info.export_json(),
            "turn": turn,
            "board": board.export_json(
                you=you,
                view_kernel=Exporter.get_view_kernel(
                    board, you, view_radius
                ) if view_radius != -1 else None
            ),
            "you": you.export_json(),
        }
