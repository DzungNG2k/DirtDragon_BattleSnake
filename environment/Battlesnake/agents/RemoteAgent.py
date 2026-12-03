import sys

import requests

from environment.Battlesnake.agents.BaseAgent import BaseAgent
from environment.Battlesnake.exporter.Exporter import Exporter
from environment.Battlesnake.importer.Importer import Importer
from environment.Battlesnake.model.GameInfo import GameInfo
from environment.Battlesnake.model.MoveResult import MoveResult
from environment.Battlesnake.model.Snake import Snake
from environment.Battlesnake.model.board_state import BoardState
from environment.Battlesnake.server import BattlesnakeServer


class RemoteAgent(BaseAgent):
    def __init__(self, url: str, ignore_argument=False, force_name=None, timeout_grace_factor=0.0, allow_failure=False,
                 may_raise=False, allow_shouts=True, strict=False, allow_author=True, allow_parts=True):
        if not url.startswith('http'):
            url = 'http://' + url

        # customization
        self.name = force_name
        self.author = None
        self.color = None
        self.head = None
        self.tail = None
        self.timeout_grace_factor = timeout_grace_factor
        self.remote_root_ok = False  # Whether the GET request to the root endpoint was ok
        self.may_raise = may_raise
        self.allow_shouts = allow_shouts
        self.strict = strict  # Toggle certain parsing functions more strict

        if ignore_argument:
            self.url = url
        else:
            self.url = RemoteAgent.urljoin(url, '?kilab=1')
        self.url_start = RemoteAgent.urljoin(url, 'start')
        self.url_move = RemoteAgent.urljoin(url, 'move')
        self.url_end = RemoteAgent.urljoin(url, 'end')

        try:
            result = requests.get(self.url, timeout=0.5, allow_redirects=False)

            if result.status_code != 200:
                raise ValueError('RemoteAgent did not return status 200. Got status {}: \n\n{}'.format(result.status_code, result.text))

            data = result.json()

            if 'name' in data and self.name is None:
                self.name = data['name']
            if 'color' in data:
                self.color = Importer.parse_color_to_rgb(data['color'], strict=strict)

            if allow_author:
                if 'author' in data:
                    self.author = data['author']

            if allow_parts:
                if 'head' in data:
                    self.head = data['head']
                if 'tail' in data:
                    self.tail = data['tail']

            self.remote_root_ok = True
        except requests.RequestException:
            if not allow_failure:
                raise ValueError('agent did not respond ({})'.format(self.url))
            else:
                print('RemoteAgent ({} did not respond initially)'.format(self.url), file=sys.stderr)

    def get_name(self):
        if self.name:
            return self.name

        return 'RemoteBattlesnake'

    def get_color(self):
        return self.color

    def user_key_pressed(self, key):
        pass

    def get_author(self):
        return self.author

    def get_head(self):
        return self.head

    def get_tail(self):
        return self.tail

    def start(self, game_info: GameInfo, turn: int, board: BoardState, you: Snake):

        json_data = Exporter.export_request(game_info=game_info, turn=turn, board=board, you=you)

        try:
            result = requests.post(self.url_start, json=json_data, timeout=game_info.timeout / 1000 * (1 + self.timeout_grace_factor), allow_redirects=False)
        except requests.RequestException:
            if self.may_raise:
                raise
            print('RemoteAgent ({} raises request exception)'.format(self.url), file=sys.stderr)
            return None

        if result.status_code != 200:
            if self.may_raise:
                raise IOError("Unexpected status code from start call")
            print('ERROR: agent did not return 200 on start call', file=sys.stderr)

    def move(self, game_info: GameInfo, turn: int, board: BoardState, you: Snake) -> MoveResult:

        json_data = Exporter.export_request(game_info=game_info, turn=turn, board=board, you=you)

        try:
            result = requests.post(self.url_move, json=json_data, timeout=game_info.timeout / 1000 * (1 + self.timeout_grace_factor), allow_redirects=False)
        except requests.RequestException:
            if self.may_raise:
                raise
            print('RemoteAgent ({} raises request exception)'.format(self.url), file=sys.stderr)
            return None

        if result.status_code == 200:
            data = result.json()

            if data:
                if self.may_raise:
                    direction = BattlesnakeServer.encode_direction(data['move'], fail_on_error=True)
                else:
                    move = data['move'] if 'move' in data else None
                    direction = BattlesnakeServer.encode_direction(move)

                shout = data.get('shout', None) if self.allow_shouts else None

                return MoveResult(direction=direction, shout=shout)

        if self.may_raise:
            raise IOError("Unexpected reply")

    def end(self, game_info: GameInfo, turn: int, board: BoardState, you: Snake):

        json_data = Exporter.export_request(game_info=game_info, turn=turn, board=board, you=you)

        try:
            result = requests.post(self.url_end, json=json_data, timeout=game_info.timeout / 1000 * (1 + self.timeout_grace_factor), allow_redirects=False)
        except requests.RequestException:
            if self.may_raise:
                raise
            print('RemoteAgent ({} raises request exception)'.format(self.url), file=sys.stderr)
            return None

        if result.status_code != 200:
            if self.may_raise:
                raise IOError("Unexpected status code from end call")
            print('ERROR: agent did not return 200 on end call', file=sys.stderr)

    def urljoin(*args):
        """
        Joins given arguments into an url. Trailing but not leading slashes are
        stripped for each argument.
        """

        return "/".join(map(lambda x: str(x).rstrip('/'), args))
