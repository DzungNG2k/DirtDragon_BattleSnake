from typing import Tuple, Optional
import re

from environment.Battlesnake.model.Food import Food
from environment.Battlesnake.model.GameInfo import GameInfo
from environment.Battlesnake.model.Hazard import Hazard
from environment.Battlesnake.model.Direction import Direction
from environment.Battlesnake.model.Laser import Laser
from environment.Battlesnake.model.Position import Position
from environment.Battlesnake.model.RulesetSettings import RulesetSettings
from environment.Battlesnake.model.Snake import Snake
from environment.Battlesnake.model.board_state import BoardState
from environment.Battlesnake.model.EliminationEvent import EliminationEvent
from environment.Battlesnake.model.EliminationEvent import EliminatedCause


_COLOR_PATTERN = re.compile(r"^#[0-9a-f]{6}$")


class CaseInsensitiveDict(dict):
    @classmethod
    def _k(cls, key):
        return key.lower() if isinstance(key, str) else key

    def __init__(self, *args, **kwargs):
        super(CaseInsensitiveDict, self).__init__(*args, **kwargs)
        self._convert_keys()

    def __getitem__(self, key):
        return super(CaseInsensitiveDict, self).__getitem__(self.__class__._k(key))

    def __setitem__(self, key, value):
        super(CaseInsensitiveDict, self).__setitem__(self.__class__._k(key), value)

    def __delitem__(self, key):
        return super(CaseInsensitiveDict, self).__delitem__(self.__class__._k(key))

    def __contains__(self, key):
        return super(CaseInsensitiveDict, self).__contains__(self.__class__._k(key))

    def has_key(self, key):
        return super(CaseInsensitiveDict, self).has_key(self.__class__._k(key))

    def pop(self, key, *args, **kwargs):
        return super(CaseInsensitiveDict, self).pop(self.__class__._k(key), *args, **kwargs)

    def get(self, key, *args, **kwargs):
        return super(CaseInsensitiveDict, self).get(self.__class__._k(key), *args, **kwargs)

    def setdefault(self, key, *args, **kwargs):
        return super(CaseInsensitiveDict, self).setdefault(self.__class__._k(key), *args, **kwargs)

    def update(self, E={}, **F):
        super(CaseInsensitiveDict, self).update(self.__class__(E))
        super(CaseInsensitiveDict, self).update(self.__class__(**F))

    def _convert_keys(self):
        for k in list(self.keys()):
            v = super(CaseInsensitiveDict, self).pop(k)
            self.__setitem__(k, v)


def gg(l, d: dict):
    for k in l:
        if k in d:
            return d[k]
    return None


class Importer:

    @staticmethod
    def parse_request(json):
        game_json = json['game']
        turn = json['turn']
        board_json = json['board']
        you_json = json['you']

        game = Importer.parse_game_info(game_json)
        board = Importer.parse_board(board_json, turn=turn)
        you = Importer.parse_snake(you_json)

        return game, turn, board, you

    @staticmethod
    def parse_game_info(json):
        game_id = json['id']
        ruleset = json['ruleset']
        ruleset_name = ruleset['name'] if ruleset is not None else None
        ruleset_version = ruleset['version'] if ruleset is not None else None
        ruleset_settings_raw = ruleset['settings'] if ruleset is not None else None
        timeout = json['timeout']
        source = json['source']

        ruleset_settings = Importer.parse_ruleset_settings(ruleset_settings_raw)

        return GameInfo(
            game_id=game_id,
            ruleset_name=ruleset_name,
            ruleset_version=ruleset_version,
            timeout=timeout,
            ruleset_settings=ruleset_settings,
            source=source
        )

    @staticmethod
    def parse_ruleset_settings(json):

        data = {}

        if json:
            if 'foodSpawnChance' in json:
                data['foodSpawnChance'] = json['foodSpawnChance']
            if 'minimumFood' in json:
                data['minimumFood'] = json['minimumFood']
            if 'hazardDamagePerTurn' in json:
                data['hazardDamagePerTurn'] = json['hazardDamagePerTurn']
            if 'royale' in json:
                royale = json['royale']
                data['royale_shrinkEveryNTurns'] = royale['shrinkEveryNTurns']

            if 'squad' in json:
                squad = json['squad']
                data['squad_allowBodyCollisions'] = squad['allowBodyCollisions']
                data['squad_sharedElimination'] = squad['sharedElimination']
                data['squad_sharedHealth'] = squad['sharedHealth']
                data['squad_sharedLength'] = squad['sharedLength']
            
            if "viewRadius" in json:
                data["viewRadius"] = json["viewRadius"]

            if "laser" in json:
                laser = json["laser"]
                data["laser_enabled"] = laser["enabled"]
                data["laser_bodyDamage"] = laser["bodyDamage"]
                data["laser_headDamage"] = laser["headDamage"]

        return RulesetSettings(**data)

    @staticmethod
    def parse_board(json, turn: int, default_width=None, default_height=None):
        json = CaseInsensitiveDict(json)

        height = json['height'] if 'height' in json else default_height
        width = json['width'] if 'width' in json else default_width
        food_json_list = json['food']
        hazards_json_list = json['hazards'] if 'hazards' in json else []
        snakes_json_list = json['snakes']
        # kilab specific attribute
        dead_snakes_json_list = json['dead_snakes'] if 'dead_snakes' in json else []
        # kilab specific attribute (laser mode)
        lasers_json_list = json['lasers'] if 'lasers' in json else []

        food = Importer.parse_food_array(food_json_list)
        hazards = Importer.parse_hazard_array(hazards_json_list)
        snakes = Importer.parse_snake_array(snakes_json_list)
        dead_snakes = Importer.parse_snake_array(dead_snakes_json_list)

        snakes_alive = [s for s in snakes if s.is_alive()]
        also_dead_snakes = [s for s in snakes if not s.is_alive()]

        dead_snakes.extend(also_dead_snakes)

        board = BoardState(
            turn=turn,
            width=width,
            height=height,
            food=food,
            hazards=hazards,
            snakes=snakes_alive,
            dead_snakes=dead_snakes,
            lasers=[Importer.parse_laser(l) for l in lasers_json_list],
        )

        return board

    @staticmethod
    def parse_laser(json):
        return Laser(
            snake_id=json['snake_id'],
            # origin and direction are None in the limited view mode if the origin is not visible
            origin=Importer.parse_position(json['origin']) if json['origin'] is not None else None,
            direction=Direction(json['direction']) if json['direction'] is not None else None,
            cells=Importer.parse_position_array(json['cells']),
        )

    @staticmethod
    def parse_snake(json):
        json = CaseInsensitiveDict(json)

        snake_id = json['id']
        snake_name = json['name']
        # kilab specific attribute
        health = json['health']
        body_json_list = json['body']
        latency = json.get('latency')
        # length = json['length']
        shout = json.get('shout')
        squad = json.get('squad')
        if squad == '': squad = None

        customizations = json.get('customizations') or {}
        head_icon = customizations.get('head')
        tail_icon = customizations.get('tail')
        snake_color_raw = customizations.get('color')

        snake_color = Importer.parse_color_to_rgb(snake_color_raw)
        body = Importer.parse_position_array(body_json_list)

        snake = Snake(
            snake_id=snake_id,
            snake_name=snake_name,
            snake_color=snake_color,
            health=health,
            body=body,
            latency=latency,
            shout=shout,
            squad=squad,
            snake_head_icon=head_icon,
            snake_tail_icon=tail_icon
        )

        death_json = gg(("elimination_event", "death"), json)

        if death_json is not None:
            snake.elimination_event = Importer.parse_snake_death(death_json)

        return snake

    @staticmethod
    def parse_snake_death(json):
        json = CaseInsensitiveDict(json)

        cause = json["cause"]
        turn = json["turn"]
        by = gg(("by", "EliminatedBy"), json)

        event = EliminationEvent(EliminatedCause(cause), turn, by)

        return event

    @staticmethod
    def parse_color_to_rgb(json, strict: bool = False) -> Optional[Tuple[int, int, int]]:
        """
        Parse a JSON supplied color to RGB tuple
        :param json: Some JSON object
        :param strict: If strict, only accept strings of form "#[0-9a-f]{6}"
        :return: The tuple if successfully parsed, otherwise None
        """
        if strict and (not isinstance(json, str) or len(json) != 7 or not _COLOR_PATTERN.match(json)):
            return None

        if json is None or json == "":
            return None

        if isinstance(json, str):
            json = json.lstrip('#')
            return tuple(int(json[i:i+2], 16) for i in (0, 2, 4))

        # tuple or list
        return json

    @staticmethod
    def parse_snake_array(json_list):
        return list(map(Importer.parse_snake, json_list))

    @staticmethod
    def parse_position(json):
        json = CaseInsensitiveDict(json)

        x = json['x']
        y = json['y']

        return Position(x=x, y=y)

    @staticmethod
    def parse_position_array(json_list):
        return list(map(Importer.parse_position, json_list))

    @staticmethod
    def parse_food(json):
        json = CaseInsensitiveDict(json)

        x = json['x']
        y = json['y']
        spawn_turn = json['spawn_turn'] if 'spawn_turn' in json else None

        return Food(x=x, y=y, spawn_turn=spawn_turn)

    @staticmethod
    def parse_food_array(json_list):
        return list(map(Importer.parse_food, json_list))

    @staticmethod
    def parse_hazard(json):
        json = CaseInsensitiveDict(json)

        x = json['x']
        y = json['y']

        return Hazard(x=x, y=y)

    @staticmethod
    def parse_hazard_array(json_list):
        return list(map(Importer.parse_hazard, json_list))

    @staticmethod
    def load_replay_file(filepath):
        import json
        with open(filepath, "r") as f:
            json_data = json.load(f)
        return Importer.parse_replay(json_data)

    @staticmethod
    def parse_replay(json):
        game = Importer.parse_game_info(json['game'])
        turns = json['total_turns']
        move_list = [Importer.parse_board(b, turn=i) for i,b in enumerate(json['moves'])]

        return game, turns, move_list
