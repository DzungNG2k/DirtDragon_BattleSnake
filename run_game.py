import time

from agents.KILabAgentGroup2.KILabAgent import KILabAgent
from agents.KILabAgentGroup2_ver1.KILabAgentvr1 import KILabAgent as KiLabAgentvr1
from agents.RandomAgent.RandomAgent import RandomAgent
from environment.Battlesnake.model.RulesetSettings import RulesetSettings
from environment.Battlesnake.modes.Modes import GameMode
from environment.battlesnake_environment import BattlesnakeEnvironment
from environment.Battlesnake.agents.RemoteAgent import RemoteAgent

if __name__ == "__main__":
    agent1 = KILabAgent()
    agent2 = KiLabAgentvr1()
    agent3 = RandomAgent()
    agents = [agent1, agent2, agent3]
    # remote_agent = RemoteAgent(url='130.75.31.196:8000')
    # agents.append(remote_agent)

    env = BattlesnakeEnvironment(
        width=15,
        height=15,
        agents=agents,
        act_timeout=0.5,
        export_games=True,
        mode=GameMode.STANDARD,
        ruleset_settings=RulesetSettings(viewRadius=5, laser_enabled=True),
        dark_mode=False,
        multiprocessing_step=False
    )

    env.reset()
    env.render()

    while True:
        step_start_time = time.time()
        env.handle_input()
        env.step()
        env.render()
        step_time = int((time.time() - step_start_time) * 1000)

        env.wait_after_step(step_time)
