from typing import List, Dict, Any


class Player:
    def __init__(self, token: str, player_id: str, name: str = "Unknown"):
        # Identity
        self.token = token
        self.player_id = player_id

        # Hero Stats
        self.hero_name: str = "Unknown"
        self.health: int = 40
        self.armor: int = 0

        # Economy
        self.gold: int = 3
        self.tavern_tier: int = 1
        self.upgrade_cost: int = 5
        self.max_gold: int = 3

        # Game State
        self.timer_ms: int = 30000
        self.shop: List[Dict] = []
        self.board: List[Dict] = []
        self.hand: List[Dict] = []

        # Flags
        self.shop_frozen: bool = False
        self.ready: bool = False
        self.hero_power_used = False

        self.dead_eternal_knights = 0
        # For Sylvanas Hero Power: List of minions died in the MOST RECENT combat
        self.graveyard = []


        self.beetle_buff_attack = 0
        self.beetle_buff_health = 0
        self.undead_bonus_attack = 0

    def to_dict(self) -> Dict[str, Any]:
        # Converts to dictionary.
        return {
            "player_id": self.player_id,
            "hero": self.hero_name,
            "health": self.health,
            "armor": self.armor,
            "tavern_tier": self.tavern_tier,
            "gold": self.gold,
            "timer_ms": self.timer_ms,
            "max_gold": self.max_gold,
            "upgrade_cost": self.upgrade_cost,
            "shop": self.shop,
            "board": self.board,
            "hand": self.hand,
            "flags": {"shop_frozen": self.shop_frozen, "ready": self.ready},
            "dead_eternal_knights": self.dead_eternal_knights,
            "stats": {
                "dead_knights": self.dead_eternal_knights,
                "beetle_buff": f"+{self.beetle_buff_attack}/+{self.beetle_buff_health}",
                "undead_buff": f"+{self.undead_bonus_attack}/+0"
            }
        }
