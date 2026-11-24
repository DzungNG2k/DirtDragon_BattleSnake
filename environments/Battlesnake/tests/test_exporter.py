import pytest
import os

@pytest.fixture
def default_exporter():
    from environment.Battlesnake.exporter.Exporter import Exporter
    return Exporter(output_folder="replay_test")

@pytest.fixture
def basic_exporter():
    from environment.Battlesnake.exporter.Exporter import Exporter
    return Exporter(output_folder="replay_test", file_name="test.replay")

@pytest.fixture
def sample_env():
    from agents.RandomAgent.RandomAgent import RandomAgent
    from agents.SimpleAgent_solution.SimpleAgent_solution import SimpleAgent
    from environment.battlesnake_environment import BattlesnakeEnvironment
    
    agents = [RandomAgent(), SimpleAgent()]
    env = BattlesnakeEnvironment(
        width=15,
        height=15,
        agents=agents,
        act_timeout=0.2
    )
    env.reset()
    return env

def test_directory_created(basic_exporter):
    assert os.path.exists("replay_test")

# TODO tests for different GameInfos should be written. e.g. the different squad settings.

def test_game_info(basic_exporter):
    from environment.Battlesnake.model.GameInfo import GameInfo
    from environment.Battlesnake.model.RulesetSettings import RulesetSettings
    from environment.Battlesnake.model.board_state import BoardState
    g = GameInfo(game_id="test", ruleset_name="standard", ruleset_version="1.0.0", timeout=500, ruleset_settings=RulesetSettings())
    basic_exporter.add_initial_state(game_info=g, board=BoardState(0, 15, 15))
    basic_exporter.write_replay_to_file()

    expected = str({"game": g.export_json(), "total_turns": 1, "moves": [{"height": 15, "width": 15, "food": [], "hazards": [], "snakes": [], "dead_snakes": []}]}).replace("'",'"')
    with open("replay_test/test.replay", "r", encoding="utf-8") as f:
        result = f.read().replace("true", "True").replace("false", "False")

    print(expected)
    print(result)
    assert expected == result
    os.unlink("replay_test/test.replay")

def test_board_state_write(basic_exporter):
    from environment.Battlesnake.model.GameInfo import GameInfo
    from environment.Battlesnake.modes.Standard import StandardGame
    from environment.Battlesnake.model.Snake import Snake
    from environment.Battlesnake.model.RulesetSettings import RulesetSettings
    from environment.Battlesnake.model.Direction import Direction

    rs = RulesetSettings()
    g = GameInfo(game_id="test", ruleset_name="standard", ruleset_version="1.0.0", timeout=400, ruleset_settings=rs)
    
    game = StandardGame(rs)
    board = game.create_initial_board_state(width=15, height=15, snake_ids=["1", "2"])
    first_move = {
            "height": 15,
            "width": 15,
            "food": [f.export_json() for f in board.food],
            "hazards": [h.export_json() for h in board.hazards],
            "snakes": [s.export_json() for s in board.snakes],
            "dead_snakes": []
        }
    basic_exporter.add_initial_state(game_info=g, board=board)
    game.create_next_board_state(board, {"1":Direction.UP, "2":Direction.UP})
    basic_exporter.add_latest_game_step(board, False)
    basic_exporter.write_replay_to_file()

    expected = str({"game": g.export_json(), "total_turns": 2, "moves": [first_move,
        {
            "height": 15,
            "width": 15,
            "food": [f.export_json() for f in board.food],
            "hazards": [h.export_json() for h in board.hazards],
            "snakes": [s.export_json() for s in board.snakes],
            "dead_snakes": []
        }]}).replace("'", '"').replace("None", "null").replace("(", "[").replace(")", "]")

    with open("replay_test/test.replay", "r") as f:
        result = f.read().replace("true", "True").replace("false", "False")
    print(expected)
    print(result)
    assert expected == result
    os.unlink("replay_test/test.replay")

def test_full_replay_cycle():
    from environment.battlesnake_environment import BattlesnakeEnvironment
    from agents.RandomAgent.RandomAgent import RandomAgent
    from environment.Battlesnake.importer.Importer import Importer
    from environment.renderer.game_renderer import GameRenderer

    agents = [RandomAgent(), RandomAgent()]

    env = BattlesnakeEnvironment(
        width=15,
        height=15,
        agents=agents,
        act_timeout=0.1,
        export_games=True
    )

    env.reset()

    while not env.is_game_over():
        env.step()

    assert os.path.exists(env.exporter.outpath)
    assert os.path.getsize(env.exporter.outpath) > 0
    game, turns, move_list = Importer.load_replay_file(env.exporter.outpath)

    width, height = move_list[0].width, move_list[0].width
    num_snakes = len(move_list[0].snakes)

    renderer = GameRenderer(width, height, num_snakes, game_mode="standard")

    assert len(move_list) >= 1
    assert len(move_list) == turns
    assert game

    for move in move_list:
        renderer.display(move)
    
    os.unlink(env.exporter.outpath)

    # TODO: Could be moved special place, so that always at the end
    import shutil
    shutil.rmtree("replays", ignore_errors=True)
    shutil.rmtree("replay_test", ignore_errors=True)
    
    
def test_view_radius(basic_exporter):
    from environment.battlesnake_environment import BattlesnakeEnvironment
    from environment.Battlesnake.model.RulesetSettings import RulesetSettings
    from environment.Battlesnake.exporter.Exporter import Exporter
    from environment.Battlesnake.model.Position import Position
    from agents.RandomAgent.RandomAgent import RandomAgent

    agents = [RandomAgent(), RandomAgent()]

    env = BattlesnakeEnvironment(
        width=15,
        height=15,
        agents=agents,
        act_timeout=0.1,
        export_games=True,
        ruleset_settings=RulesetSettings(viewRadius=3)
    )

    env.reset()
    
    export = Exporter.export_request(env.game_info, 0, env.board, env.board.snakes[0])
    
    other_snake_body = export["board"]["snakes"][1]["body"]
    assert len(other_snake_body) == 1
    assert other_snake_body[0] == Position(x=-1, y=-1).export_json()
    
    import shutil
    shutil.rmtree("replays", ignore_errors=True)
    shutil.rmtree("replay_test", ignore_errors=True)