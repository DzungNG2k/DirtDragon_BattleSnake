import logging
import time
from typing import Optional

from flask import Flask
from flask import request

from environment.Battlesnake.agents.BaseAgent import BaseAgent
from environment.Battlesnake.importer.Importer import Importer
from environment.Battlesnake.model.Direction import Direction


class BattlesnakeServer:

    @staticmethod
    def decode_direction(d: Direction):
        if d == Direction.UP:
            return 'up'
        elif d == Direction.DOWN:
            return 'down'
        elif d == Direction.LEFT:
            return 'left'
        elif d == Direction.RIGHT:
            return 'right'
        else:
            return None

    @staticmethod
    def encode_direction(s: str, fail_on_error=False) -> Optional[Direction]:
        if s == 'up':
            return Direction.UP
        elif s == 'down':
            return Direction.DOWN
        elif s == 'left':
            return Direction.LEFT
        elif s == 'right':
            return Direction.RIGHT
        else:
            if fail_on_error:
                raise ValueError
            else:
                return None

    @staticmethod
    def start_server(agent: BaseAgent, port):
        if port is None:
            raise ValueError('please select your port')

        app = Flask("Battlesnake")

        @app.get("/")
        def on_info():
            # This function is called when you register your Battlesnake on play.battlesnake.com
            # It controls your Battlesnake appearance and author permissions.
            # TIP: If you open your Battlesnake URL in browser you should see this data
            data = {
                "apiversion": "1",
                "author": agent.get_author(),
                "color": agent.get_color_hex(),
                "head": agent.get_head(),
                "tail": agent.get_tail()
            }

            # filter None values
            data = {k: v for k, v in data.items() if v is not None}

            if 'kilab' in request.args:
                name = agent.get_name()
                data['name'] = name

            return data

        @app.post("/start")
        def on_start():
            data = request.get_json()
            game_info, turn, board, you = Importer.parse_request(data)
            agent.start(game_info=game_info, turn=turn, board=board, you=you)
            print("START")
            return "ok"

        @app.post("/move")
        def on_move():
            start = time.time()
            data = request.get_json()
            # This function is called on every turn of a game. It's how your snake decides where to move.
            # Valid moves are "up", "down", "left", or "right".
            # print(data)
            game_info, turn, board, you = Importer.parse_request(data)
            move_result = agent.move(game_info=game_info, turn=turn, board=board, you=you)
            move = move_result.direction
            move = move.value

            print(f"MOVE: {move}, {time.time() - start}")
            return {
                "move": move
            }

        @app.post("/end")
        def on_end():
            data = request.get_json()
            # This function is called when a game your snake was in ends.
            # It's purely for informational purposes, you don't have to make any decisions here.
            game_info, turn, board, you = Importer.parse_request(data)
            agent.end(game_info=game_info, turn=turn, board=board, you=you)
            print("END")
            return "ok"

        host = "0.0.0.0"

        logging.getLogger("werkzeug").setLevel(logging.ERROR)

        print(f"\nRunning Battlesnake at http://{host}:{port}")
        app.run(host=host, port=port)
