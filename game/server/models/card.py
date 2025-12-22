from typing import List, Dict, Optional

class Minion:
    def __init__(self, instance_id: str, card_id: str, data: dict):
        self.instance_id = instance_id
        self.card_id = card_id
        
        # Base Stats 
        self.name: str = data.get("name", "Unknown")
        self.tier: int = data.get("tier", 1)
        
        # Current Stats
        self.attack: int = data.get("attack", 0)
        self.health: int = data.get("health", 0)
        self.max_health: int = self.health
        
        # Mechanics
        self.keywords: List[str] = list(data.get("keywords", []))
        self.deathrattle_effect = None # Placeholder 
        self.is_dead: bool = False
        
        # Status
        self.divine_shield: bool = "Divine Shield" in self.keywords
        self.taunt: bool = "Taunt" in self.keywords
        self.poisonous: bool = "Poisonous" in self.keywords
        self.reborn: bool = "Reborn" in self.keywords
        self.reborn_used: bool = data.get("reborn_used", False)
        self.windfury: bool = "Windfury" in self.keywords

        self.temp_reborn: bool = False  # For Lich King

    def take_damage(self, amount: int):
        
        # Handles damage logic including Divine Shield.
        
        if amount <= 0:
            return

        if self.divine_shield:
            self.divine_shield = False
            return 

        self.health -= amount
        if self.health <= 0:
            self.is_dead = True

    def clone(self):
        #Creates a copy of the minion for combat simulation.
        new_data = {
            "name": self.name,
            "tier": self.tier,
            "attack": self.attack,
            "health": self.health,
            "keywords": list(self.keywords),
            "reborn_used": self.reborn_used
        }
        if self.temp_reborn:
            if "Reborn" not in new_data["keywords"]:
                new_data["keywords"].append("Reborn")
        # Use a 'sim-' to distinguish combat clones from real cards
        return Minion(f"sim-{self.instance_id}", self.card_id, new_data)

    def to_dict(self) -> Dict:
        
        # Serializes for the Client
        
        return {
            "instance_id": self.instance_id,
            "card_id": self.card_id,
            "name": self.name,
            "attack": self.attack,
            "health": self.health,
            "keywords": self.keywords,
            # Extra fields useful for client animations
            "has_divine_shield": self.divine_shield,
            "reborn_used": self.reborn_used
        }