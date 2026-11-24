from agents.KILabAgentGroup2.KILabAgent import KILabAgent
from environment.Battlesnake.server import BattlesnakeServer

agent = KILabAgent()  # TODO select your agent
port = 8002  # TODO set your port

BattlesnakeServer.start_server(agent=agent, port=port)
