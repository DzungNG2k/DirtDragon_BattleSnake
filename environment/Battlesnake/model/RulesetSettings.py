class RulesetSettings:

    def __init__(
            self,
            foodSpawnChance=15,
            minimumFood=1,
            hazardDamagePerTurn=14,
            royale_shrinkEveryNTurns=25,
            squad_allowBodyCollisions: bool=True,
            squad_sharedElimination: bool=True,
            squad_sharedHealth: bool=True,
            squad_sharedLength: bool=True,
            viewRadius: int = -1,
            laser_enabled: bool = False,
            laser_bodyDamage: int = 10,
            laser_headDamage: int = 50,
    ):
        self.foodSpawnChance = foodSpawnChance
        self.minimumFood = minimumFood
        self.hazardDamagePerTurn = hazardDamagePerTurn
        self.royale_shrinkEveryNTurns = royale_shrinkEveryNTurns
        self.squad_allowBodyCollisions = squad_allowBodyCollisions
        self.squad_sharedElimination = squad_sharedElimination
        self.squad_sharedHealth = squad_sharedHealth
        self.squad_sharedLength = squad_sharedLength
        self.viewRadius = viewRadius
        self.laser_enabled = laser_enabled
        self.laser_bodyDamage = laser_bodyDamage
        self.laser_headDamage = laser_headDamage

    def export_json(self):
        return {
            'foodSpawnChance': self.foodSpawnChance,
            'minimumFood': self.minimumFood,
            'hazardDamagePerTurn': self.hazardDamagePerTurn,
            'royale': {
                'shrinkEveryNTurns': self.royale_shrinkEveryNTurns
            },
            'squad': {
                'allowBodyCollisions': self.squad_allowBodyCollisions,
                'sharedElimination': self.squad_sharedElimination,
                'sharedHealth': self.squad_sharedHealth,
                'sharedLength': self.squad_sharedLength,
            },
            "viewRadius": self.viewRadius,
            "laser": {
                "enabled": self.laser_enabled,
                "bodyDamage": self.laser_bodyDamage,
                "headDamage": self.laser_headDamage,
            },
        }
