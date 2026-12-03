import atexit
import multiprocessing
import os

from environment.Battlesnake.agents.BaseAgent import BaseAgent
from typing import List, Optional, Sequence, Union
import pygame
import sys
import time
import traceback
from copy import deepcopy
from collections import Counter

from environment.Battlesnake.model.GameInfo import GameInfo
from environment.Battlesnake.model.RulesetSettings import RulesetSettings
from environment.Battlesnake.model.board_state import BoardState
from environment.Battlesnake.model.errors import AgentTimeoutError
from environment.Battlesnake.modes.Modes import GameMode
from environment.Battlesnake.modes.Royal import RoyalGame
from environment.Battlesnake.modes.Solo import SoloGame
from environment.Battlesnake.modes.Standard import StandardGame
from environment.Battlesnake.modes.Squad import SquadGame
from environment.Battlesnake.modes.AbstractGame import AbstractGame
from environment.Battlesnake.modes.Wrapped import WrappedGame
from environment.Battlesnake.modes.WrappedRoyale import WrappedRoyaleGame
from environment.Battlesnake.modes.ConstrictorGame import ConstrictorGame, WrappedConstrictorGame
from environment.renderer import LightFieldColor, DarkFieldColor
from environment.renderer import GameRenderer
from environment.Battlesnake.helper.helper import Helper
from environment.Battlesnake.exporter.Exporter import Exporter
from environment.Battlesnake.importer.Importer import Importer
import enum
from dataclasses import dataclass
from environment.Battlesnake.model.MoveResult import MoveResult


class AgentResultState(enum.Enum):
    SUCCESS = 0
    TIMEOUT = 1
    EXCEPTION = 2

@dataclass
class AgentMoveResult:
    snake_name: Optional[str]
    move_result: Optional[MoveResult]
    act_time: Optional[str]
    result_state: Optional[AgentResultState]


class BattlesnakeEnvironment:
    def __init__(
            self,
            width: int,
            height: int,
            agents: Sequence[BaseAgent],
            act_timeout: float,
            act_timeout_grace_factor: float = 0.0,
            start_paused: bool = False,
            speed_initial: int = 1,
            do_render: bool = True,
            mode: Union[str, GameMode] = GameMode.STANDARD,
            ruleset_settings: RulesetSettings = RulesetSettings(),
            squad_assignments: List[int] = [],
            export_games: bool = False,
            replay_name_prefix: str = "",
            replay_folder: str = "replays",
            dark_mode: bool = False,
            multiprocessing_step: bool = False,
            verbose: bool = True,
    ):
        self.width = width
        self.height = height
        self.num_snakes = len(agents)
        self.snake_ids = None
        self.agents: Sequence[BaseAgent] = agents
        self.game: Optional[AbstractGame] = None
        self.game_info: Optional[GameInfo] = None
        self.board: Optional[BoardState] = None
        self.game_renderer = None
        self.act_timeout = act_timeout
        self.act_timeout_grace_factor = act_timeout_grace_factor
        self.default_snake_colors = None
        self.do_render = do_render
        self.verbose = verbose
        self.mode = GameMode(mode)
        self.ruleset_settings = ruleset_settings
        self.squad_assignments = squad_assignments
        self.dark_mode = dark_mode
        if self.mode == GameMode.SQUAD:
            self.num_squads = len(set(squad_assignments))
            if self.num_snakes < 4:
                raise ValueError(
                    "In squad mode at least 4 players are required.")
            if (not squad_assignments or
                    len(squad_assignments) != self.num_snakes or
                    self.num_squads < 2 or
                    any(count < 2 for count in Counter(squad_assignments).values())):
                raise ValueError("In squad mode at least 2 squads are required."
                                 " Every snake needs a squad and every squad two snakes.")

        self.speed = speed_initial
        self.paused = start_paused

        if self.paused:
            print("Press P to start game")

        self.export_games = export_games
        self.replay_name_prefix = replay_name_prefix
        self.replay_folder = replay_folder
        self.exporter = None
        self.ongoing_connections = []
        if multiprocessing_step:
            self.pool = multiprocessing.Pool(len(self.agents))
            atexit.register(lambda: self.pool.terminate() if self.pool is not None else None)
        else:
            self.pool = None

    def __del__(self):
        # prevent unnecessary instances running in connected remote snakes
        # TODO: not really working 100% of the time
        if len(self.ongoing_connections) > 0:
            assert self.board and self.game_info
            for idx, snake_id in enumerate(self.ongoing_connections):
                agent = self.agents[idx]
                snake = self.board.get_alive_or_dead_snake_by_id(snake_id)
                if snake:
                    agent.end(self.game_info, self.board.turn, self.board, snake)
    
    def cleanup(self):
        if self.pool is not None:
            self.pool.terminate()
            self.pool = None

    def reset(self):
        self.snake_ids = [Helper.generate_snake_id()
                          for _ in range(self.num_snakes)]
        self.default_snake_colors = (
            DarkFieldColor.SNAKE_COLORS if self.dark_mode else LightFieldColor.SNAKE_COLORS).copy()

        def make_filename(s): return "".join(x for x in s if x.isalnum())
        replay_name = "_".join(make_filename(sn.get_name())
                               for sn in self.agents) + "_"
        if self.replay_name_prefix:
            replay_name = self.replay_name_prefix + "_" + replay_name
        self.exporter = (
            Exporter(
                file_name=replay_name,
                output_folder=os.path.join(self.replay_folder, self.replay_name_prefix),
                append_date=True,
            )
            if self.export_games
            else None
        )

        if self.mode == GameMode.STANDARD:
            game_class = StandardGame
        elif self.mode == GameMode.SOLO:
            game_class = SoloGame
        elif self.mode == GameMode.SQUAD:
            game_class = SquadGame
        elif self.mode == GameMode.ROYAL:
            game_class = RoyalGame
        elif self.mode == GameMode.WRAPPED:
            game_class = WrappedGame
        elif self.mode == GameMode.WRAPPED_ROYALE:
            game_class = WrappedRoyaleGame
        elif self.mode == GameMode.CONSTRICTOR:
            game_class = ConstrictorGame
        elif self.mode == GameMode.WRAPPED_CONSTRICTOR:
            game_class = WrappedConstrictorGame
        else:
            raise ValueError('unknown mode:', self.mode)

        # As in the official engine, games with fewer than two snakes only end once all snakes are eliminated
        self.game = game_class(ruleset_settings=self.ruleset_settings, solo=self.num_snakes < 2)
        self.game_info = self.create_game_info(
            timeout=int(self.act_timeout * 1000), game=self.game)

        self.board = self.game.create_initial_board_state(
            width=self.width, height=self.height, snake_ids=self.snake_ids
        )

        self.update_snake_infos()
        if self.do_render:
            self.game_renderer = GameRenderer(self.width, self.height, self.num_snakes, game_class.ruleset_name(),
                                              self.dark_mode, self.ruleset_settings.viewRadius)
        else:
            self.game_renderer = None
            
        if self.exporter is not None:
            self.exporter.add_initial_state(self.game_info, self.board)

    def update_snake_infos(self):

        colors = self.default_snake_colors
        if self.mode == GameMode.SQUAD:
            squad_colors = {squad: None for squad in set(self.squad_assignments)}
            for squad in squad_colors:
                if squad_colors[squad] is None:
                    color = colors.pop(0)
                    colors.append(color)
                    squad_colors[squad] = color

        for idx, agent in enumerate(self.agents):
            snake_id = self.snake_ids[idx]
            snake = self.board.get_alive_or_dead_snake_by_id(snake_id)
            name = agent.get_name()
            color = agent.get_color()
            snake.snake_head_icon = agent.get_head()
            snake.snake_tail_icon = agent.get_tail()

            snake.snake_name = name

            if self.mode == GameMode.SQUAD:
                snake.squad = self.squad_assignments[idx]

            if snake.snake_color is None:
                if self.mode == GameMode.SQUAD:
                    snake.snake_color = squad_colors[snake.squad]
                else:
                    if color is None:
                        color = colors.pop(0)
                        colors.append(color)

                    snake.snake_color = color

    def handle_input(self):

        for event in pygame.event.get():

            if event.type == pygame.KEYDOWN:
                # print(event.key)
                self.user_key_pressed(event.key)

            elif event.type == pygame.QUIT:
                print("Game quit by user!")
                pygame.quit()
                sys.exit()

    def step(self, return_results=False):
        """
        :return: Gibt zurück, ob das Spiel beendet wurde
        """

        if self.paused:
            return

        assert self.game is not None
        assert self.board is not None
        
        if self.game.is_game_over(self.board):
            return True

        actions = {}
        game_info = self.game_info
        turn = self.board.turn
        
        def get_individual_board_state(snake):
            board_export = Exporter.export_request(game_info, turn, self.board, snake)["board"]
            return Importer.parse_board(board_export, turn=turn)

        for idx, snake_id in enumerate(self.snake_ids):
            agent = self.agents[idx]
            snake = self.board.get_alive_or_dead_snake_by_id(snake_id)

            if turn == 0:
                BattlesnakeEnvironment.copy_and_call(
                    agent.start,
                    timeout=2,
                    snake_name=snake.snake_name,
                    kwargs=dict(
                        game_info=game_info,
                        turn=turn,
                        board=get_individual_board_state(snake),
                        you=snake
                    ),
                    verbose=self.verbose,
                )
                self.ongoing_connections.append(snake_id)

            if not snake.is_alive():
                continue

        alive_snakes_agents = [(self.board.get_alive_or_dead_snake_by_id(snake_id), self.agents[idx]) for idx, snake_id in enumerate(
            self.snake_ids) if self.board.get_alive_or_dead_snake_by_id(snake_id).is_alive()]

        # FEAT: eventually handle stuck agents by introducing a timeout (only problem in local mode)
        if self.pool is not None:
            from functools import partial
            results = self.pool.starmap(partial(BattlesnakeEnvironment.copy_and_call, verbose=self.verbose), list((agent.move, self.act_timeout * (1.0 + self.act_timeout_grace_factor),
                                        snake.snake_name, dict(game_info=game_info, turn=turn, board=get_individual_board_state(snake), you=snake)) for snake, agent in alive_snakes_agents))
        else:
            results = [BattlesnakeEnvironment.copy_and_call(agent.move, self.act_timeout * (1.0 + self.act_timeout_grace_factor), snake.snake_name, dict(
                game_info=game_info, turn=turn, board=get_individual_board_state(snake), you=snake), verbose=self.verbose) for snake, agent in alive_snakes_agents]

        for (snake, agent), result in zip(alive_snakes_agents, results):
            # On timeout/exception the move is None, the game then continues in the current direction
            # (same as the official rules). Must be reset per snake, otherwise a failing snake would inherit
            # the move of the previous snake.
            agent_action = result.move_result.direction if result.move_result is not None else None
            actions[snake.snake_id] = agent_action
            snake.latency = result.act_time

        self.game.create_next_board_state(board=self.board, moves=actions)
        is_game_over = self.game.is_game_over(self.board)

        if self.export_games:
            self.exporter.add_latest_game_step(
                self.board, is_game_over=is_game_over)

        for idx, snake_id in enumerate(self.snake_ids):
            agent = self.agents[idx]
            snake = self.board.get_alive_or_dead_snake_by_id(snake_id)

            call_end = False
            if not snake.is_alive() and snake.elimination_event.turn == turn:
                # check if snake dead in this turn
                call_end = True

            elif is_game_over:
                # notify alive snake that game has ended
                call_end = True

            if call_end:
                BattlesnakeEnvironment.copy_and_call(
                    agent.end,
                    timeout=2,
                    snake_name=snake.snake_name,
                    kwargs=dict(game_info=game_info,
                                turn=turn,
                                board=get_individual_board_state(snake),
                                you=snake),
                    verbose=self.verbose,
                )
                if snake_id in self.ongoing_connections:
                    self.ongoing_connections.remove(snake_id)
        
        if return_results:
            return is_game_over, results
        else:
            return is_game_over

    def render(self):
        if self.game_renderer:
            self.game_renderer.display(self.board)

    def wait_after_step(self, action_time=0):

        if self.game.is_game_over(self.board):
            wait_time = 100
        else:

            if self.speed == 3:
                wait_time = 0
            elif self.speed == 2:
                wait_time = 100
            else:
                wait_time = 250

        final_wait_time = max(0, wait_time - action_time)
        if final_wait_time > 0:
            pygame.time.wait(final_wait_time)

    def wait_after_round(self):

        if self.speed == 3:
            wait_time = 500
        elif self.speed == 2:
            wait_time = 1000
        else:
            wait_time = 1500

        if wait_time > 0:
            pygame.time.wait(wait_time)

    def user_key_pressed(self, key):

        if key == pygame.K_r:
            print("user pressed reset")
            self.reset()

        elif key == pygame.K_1:
            print("set speed: 1")
            self.speed = 1

        elif key == pygame.K_2:
            print("set speed: 2")
            self.speed = 2

        elif key == pygame.K_3:
            print("set speed: 3")
            self.speed = 3

        elif key == pygame.K_p:
            print("toggle pause")
            self.paused = not self.paused

        elif key == pygame.K_9:
            if self.game_renderer:
                print("toggle dark mode")
                self.dark_mode = not self.dark_mode
                self.game_renderer.dark_mode = self.dark_mode
                self.game_renderer.update_dark_mode()

        else:
            for agent in self.agents:
                agent.user_key_pressed(key)

    def is_game_over(self):
        return self.game.is_game_over(self.board)

    def create_game_info(self, timeout, game: AbstractGame):
        game_id = Helper.generate_game_id()
        return GameInfo(game_id=game_id, ruleset_name=game.ruleset_name(), ruleset_version='v1.0.0', timeout=timeout,
                        ruleset_settings=game.ruleset_settings)

    @ staticmethod
    def copy_and_call(func, timeout=None, snake_name=None, kwargs=None, verbose=True) -> AgentMoveResult:
        if kwargs is None:
            kwargs = dict()
        kwargs = deepcopy(kwargs)
        agent_result_state = None

        try:

            result, act_time = BattlesnakeEnvironment.call_sync(
                func=func, timeout=timeout, **kwargs
            )

            return AgentMoveResult(snake_name, result, act_time, AgentResultState.SUCCESS)
            # return result, act_time, AgentResultState.SUCCESS

        except AgentTimeoutError as e:
            if verbose:
                print(f"snake {snake_name}: timeout after {e.timeout} seconds (allowed {e.acting_time} seconds)", file=sys.stderr)
            agent_result_state = AgentResultState.TIMEOUT
        except Exception:
            if verbose:
                traceback.print_exc()
                print(f"snake {snake_name}: Exception raised in act method of agent", file=sys.stderr)
            agent_result_state = AgentResultState.EXCEPTION

        # result, act_time
        return AgentMoveResult(snake_name, None, None, agent_result_state)
        # return None, None, agent_result_state

    @ staticmethod
    def call_sync(func, timeout=None, **kwargs):

        act_start_time = time.time()
        result = func(**kwargs)
        act_time = time.time() - act_start_time

        if timeout is not None:
            if act_time > timeout:
                raise AgentTimeoutError(act_time, timeout)

        act_time = str(int(act_time * 1000))

        return result, act_time
