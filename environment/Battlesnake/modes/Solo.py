from environment.Battlesnake.modes.Standard import StandardGame
from environment.Battlesnake.model.RulesetSettings import RulesetSettings


class SoloGame(StandardGame):

    def __init__(
            self,
            ruleset_settings: RulesetSettings,
            solo: bool = True,
    ):
        # A solo game always uses the solo game over condition (game ends once all snakes are eliminated)
        super().__init__(ruleset_settings, solo=True)

    @staticmethod
    def ruleset_name():
        return 'solo'
