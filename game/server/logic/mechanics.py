import random
import logging
from typing import Tuple, List, Dict
from models.player import Player

class MechanicsHandler:
    def trigger_battlecry(self, player: Player, minion: dict, target_index: int = -1) -> str:
        
        # Executes the Battlecry of the played minion.
        
        card_id = minion.get("card_id")
        
        # 1. Forest Rover (BG31_801)
        # Battlecry: Give your Beetles +1/+1 this game.
        if card_id == "BG31_801":
            return self._forest_rover(player)

        # 2. Sprightly Scarab (BG27_084)
        # Battlecry: Give a Beast +1/+1 and Reborn.
        
        elif card_id == "BG27_084":
            return self._sprightly_scarab(player, target_index)

        # 3. Furious Driver (BG31_874)
        # Battlecry: Your other Demons consume a minion from Tavern.
        elif card_id == "BG31_874":
            return self._furious_driver(player, minion)
            
        # 4. Nerubian Deathswarmer (BG25_011)
        # Battlecry: Give your Undead +1 Attack this game.
        elif card_id == "BG25_011":
            return self._nerubian_deathswarmer(player)

        return "" 

    def trigger_on_play(self, player: Player, played_minion: dict) -> List[str]:
        
        # Checks the BOARD for minions that trigger when *another* minion is played.
        
        logs = []
        played_keywords = played_minion.get("keywords", [])
        played_name = played_minion.get("name", "")

        # Is the played minion a Demon?
        is_demon = self._is_demon(played_minion)

        for board_minion in player.board:
            
            if board_minion["instance_id"] == played_minion["instance_id"]:
                continue

            # Wrath Weaver (BGS_004)
            if board_minion["card_id"] == "BGS_004" and is_demon:
                # Deal 1 damage to hero
                player.health -= 1
                # Gain +2/+2
                board_minion["attack"] += 2
                board_minion["health"] += 2
                board_minion["max_health"] += 2
                logs.append(f"Wrath Weaver triggered: +2/+2 and dealt 1 dmg.")

        return logs



    def _forest_rover(self, player: Player) -> str:
        
        player.beetle_buff_attack += 1
        player.beetle_buff_health += 1
        
   
        count = 0
        for m in player.board:
            if self._is_beetle(m):
                m["attack"] += 1
                m["health"] += 1
                m["max_health"] += 1
                count += 1
        return f"Beetles buffed +1/+1 ({count} on board)."

    def _sprightly_scarab(self, player: Player, target_idx: int) -> str:
       
        
        target = None
        for m in player.board:
            if self._is_beast(m) and m["card_id"] != "BG27_084":
                target = m
                break
        
        if target:
            target["attack"] += 1
            target["health"] += 1
            target["max_health"] += 1
            if "Reborn" not in target["keywords"]:
                target["keywords"].append("Reborn")
            return f"Gave {target['name']} +1/+1 and Reborn."
        return "No Beast found to buff."

    def _furious_driver(self, player: Player, self_minion: dict) -> str:
        # "Your OTHER Demons consume a minion"
        
        logs = []
        shop_minions = [item for item in player.shop if item is not None]
        
        if not shop_minions:
            return "Shop is empty."

        for m in player.board:
            # Skip self and non-Demons
            if m["instance_id"] == self_minion["instance_id"]:
                continue
            if not self._is_demon(m):
                continue
                
            if not shop_minions:
                break
                
            # Eat random shop minion
            victim = random.choice(shop_minions)
            shop_minions.remove(victim) # Remove from temp list
            
            # Find index to remove from real shop
            for i, s_item in enumerate(player.shop):
                if s_item == victim:
                    player.shop[i] = None
                    break
            
            # Gain stats
            m["attack"] += victim["attack"]
            m["health"] += victim["health"]
            m["max_health"] += victim["health"]
            logs.append(f"{m['name']} ate {victim['name']}")
            
        return ", ".join(logs) if logs else "No other Demons."

    def _nerubian_deathswarmer(self, player: Player) -> str:
        player.undead_bonus_attack += 1
        
        count = 0
        for m in player.board:
            if self._is_undead(m):
                m["attack"] += 1
                count += 1
        return f"Undeads buffed +1 Attack ({count} on board)."

    # --- HELPERS ---
    def _is_demon(self, minion):
        # List of IDs from your table + Tokens
        demons = ["BGS_004", "BGS_044", "BG29_140", "BG31_874", "BG21_005"]
        return minion.get("card_id") in demons or "Demon" in minion.get("keywords", [])

    def _is_beetle(self, minion):
        beetles = ["BG31_803", "BG31_801", "BG27_084", "BG31_809", "BG31_807"]
        
        return minion.get("card_id") in beetles or "Beetle" in minion.get("name")

    def _is_undead(self, minion):
        undeads = ["BG28_300", "BG25_010", "BG25_011", "BG25_008", "BG25_009", "BG30_129", "BG25_354"]
        return minion.get("card_id") in undeads or "Undead" in minion.get("keywords", [])
    
    def _is_beast(self, minion):
        beasts = ["BG31_801", "BG27_084", "BG31_809", "BGS_078"] 
        return minion.get("card_id") in beasts or "Beast" in minion.get("keywords", [])