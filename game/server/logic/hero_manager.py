import random
import logging
from typing import Tuple, Dict
from models.player import Player
from logic.card_pool import CardPool
from utils.id_generator import generate_instance_id

class HeroManager:
    def __init__(self, card_pool: CardPool):
        self.card_pool = card_pool

    def use_hero_power(self, player: Player, payload: dict) -> Tuple[bool, str]:
        # Executes the hero power if requirements are met.
        
        # Validation
        if player.hero_power_used:
            return False, "Hero power already used this turn."

        hero_name = player.hero_name
        
        # Route to specific logic
        if hero_name == "Sylvanas Windrunner":
            return self._power_sylvanas(player)
        elif hero_name == "The Lich King":
            target_id = payload.get("target_instance_id")
            return self._power_lich_king(player, target_id)
        elif hero_name == "Millhouse Manastorm":
            return False, "Passive Hero Power cannot be activated."
        elif hero_name == "Yogg-Saron":
            return self._power_yogg(player)
        
        return False, "Unknown Hero."

        

    # SPECIFIC POWERS

    def _power_sylvanas(self, player: Player) -> Tuple[bool, str]:
        # Cost: 1 Gold
        if player.gold < 1:
            return False, "Not enough gold."
        
        # Effect: +2/+1 to minions that died last combat.
        
        
        if not player.graveyard:
            return False, "No minions died last combat!"

        dead_ids = set()
        for m_data in player.graveyard:
            raw_id = m_data["instance_id"]
            # Remove 'sim-' prefix to match Recruit board
            clean_id = raw_id.replace("sim-", "")
            dead_ids.add(clean_id)

        buff_count = 0
        for minion in player.board:
            if minion.instance_id in dead_ids:
                minion.attack += 2
                minion.health += 1
                buff_count += 1

        if buff_count == 0:
            return False, "None of your dead minions are currently on the board."

        player.gold -= 1
        player.hero_power_used = True
        return True, f"Buffed {buff_count} minions (+2/+1)."
    

    def _power_lich_king(self, player: Player, target_id: str) -> Tuple[bool, str]:
        # Cost: 1 Gold
        if player.gold < 1:
            return False, "Not enough gold."
        
        if not target_id:
            return False, "Target required."

        # Find Minion 
        target = next((m for m in player.board if m.instance_id == target_id), None)
        if not target: return False, "Minion not found."
        
        if "Reborn" in target.keywords:
            return False, "Minion already has Reborn."

        target.temp_reborn = True
        player.gold -= 1
        player.hero_power_used = True
        return True, f"Gave temporary Reborn to {target.name}."

    def _power_yogg(self, player: Player) -> Tuple[bool, str]:
        # Cost: 2 Gold
        if player.gold < 2:
            return False, "Not enough gold."
        
        if len(player.hand) >= 10:
            return False, "Hand is full."

        # Effect: Add random minion from current Tier
        # We need to roll from CardPool
        # Get a single slot shop roll
        rolled_shop = self.card_pool.roll_shop(player.tavern_tier, 1)
        if not rolled_shop or rolled_shop[0] is None:
            return False, "Pool is empty!" 

        card_data = rolled_shop[0]
        
        player.gold -= 2
        player.hero_power_used = True
        
        # Create Instance
        new_id = generate_instance_id(player.player_id, card_data["card_id"])
        
        hand_card = {
            "instance_id": new_id,
            "card_id": card_data["card_id"],
            "name": card_data["name"],
            "attack": card_data["attack"],
            "health": card_data["health"],
            "keywords": card_data["keywords"],
            "tier": card_data["tier"]
        }
        player.hand.append(hand_card)
        
        return True, f"Yogg's Puzzle Box gave {hand_card['name']}"