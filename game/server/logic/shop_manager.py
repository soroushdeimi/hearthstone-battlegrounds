import logging
from typing import Dict, Tuple
from models.player import Player
from logic.card_pool import CardPool
from utils.id_generator import generate_instance_id
from logic.mechanics import MechanicsHandler


UPGRADE_RULES = {
    1: (5, 2),  # Cost to go 1->2
    2: (7, 4),  # Cost to go 2->3
    3: (8, 5),  # Cost to go 3->4
    4: (9, 6),  # Cost to go 4->5
    5: (11, 8), # Cost to go 5->6 
    6: (0, 0)   # Max tier
}

class ShopManager:
    def __init__(self, card_pool: CardPool):
        self.card_pool = card_pool
        self.mechanics = MechanicsHandler()

    def play_minion(self, player: Player, hand_index: int, target_slot: int) -> Tuple[bool, str]:
        # Moves a minion from Hand -> Board.
        # Validation
        if len(player.board) >= 7:
            return False, "Board is full!"
        
        if hand_index < 0 or hand_index >= len(player.hand):
            return False, "Invalid hand slot."
            
        # Move Card
        card_data = player.hand.pop(hand_index)
        
        # Insert into Board
        if 0 <= target_slot <= len(player.board):
            player.board.insert(target_slot, card_data)
        else:
            player.board.append(card_data)
            
        logs = []
        logs.append(f"Played {card_data['name']}")

        # 1. TRIGGER BATTLECRY
        bc_msg = self.mechanics.trigger_battlecry(player, card_data, target_slot)
        if bc_msg:
            logs.append(bc_msg)

        # 2. TRIGGER ON-PLAY EFFECTS (Wrath Weaver)
        op_msgs = self.mechanics.trigger_on_play(player, card_data)
        if op_msgs:
            logs.extend(op_msgs)
        
        
        return True, ". ".join(logs)

    def start_turn_update(self, player: Player):
    
        #Called at the start of every Recruit Phase.
        #Reduces upgrade cost by 1 (Discount).
        base, min_cost = UPGRADE_RULES.get(player.tavern_tier, (0, 0))
        player.hero_power_used = False
        
        if player.tavern_tier < 6:
            # Apply Discount
            player.upgrade_cost -= 1
            # Enforce Minimum Floor
            if player.upgrade_cost < min_cost:
                player.upgrade_cost = min_cost
        
        # Refresh Gold
        player.gold = min(player.max_gold + 1, 10) 
        player.max_gold = player.gold 

        for minion in player.board:
            if hasattr(minion, "temp_reborn"):
                minion.temp_reborn = False

        if not player.shop_frozen:
            self.refresh_shop(player, free=True)
        else:
            player.shop_frozen = False


    def upgrade_tavern(self, player: Player) -> Tuple[bool, str]:
        if player.tavern_tier >= 6:
            return False, "Already Max Tier."

        cost = player.upgrade_cost
        # MILLHOUSE RULE: Upgrades cost 1 more
        if player.hero_name == "Millhouse Manastorm":
            cost += 1

        if player.gold < cost:
            return False, "Not enough gold."
        


        player.gold -= cost
        player.tavern_tier += 1
        
        
        new_base, new_min = UPGRADE_RULES.get(player.tavern_tier, (0, 0))
        player.upgrade_cost = new_base
        
        return True, f"Upgraded to Tier {player.tavern_tier}"
    
    def sell_minion(self, player: Player, board_index: int) -> Tuple[bool, str]:
        
        # Removes a minion from Board -> Returns 1 Gold -> Returns card to Pool.
        
        # Validation
        if board_index < 0 or board_index >= len(player.board):
            return False, "Invalid board slot."
            
        # Process Sale
        sold_minion = player.board.pop(board_index)
        
        # Economy
        if player.gold < 10:
            player.gold += 1
            
        # Recycle: Return to Card Pool
        card_id = sold_minion.get("card_id")
        if card_id:
            self.card_pool.return_to_pool(card_id)
            
        return True, f"Sold {sold_minion['name']}"

    def buy_minion(self, player: Player, shop_index: int) -> Tuple[bool, str]:
        
        # Handles buying a minion from the shop slot.
        # Validation
        if shop_index < 0 or shop_index >= len(player.shop):
            return False, "Invalid shop slot."
        
        shop_item = player.shop[shop_index]
        if shop_item is None:
            return False, "Slot is empty."
        
        cost = 2 if player.hero_name == "Millhouse Manastorm" else 3
            
        if player.gold < cost:
            return False, "Not enough gold."
            
        if len(player.hand) >= 10:
            return False, "Hand is full!"

        # Transaction
        player.gold -= cost
        
        player.shop[shop_index] = None

        # Check Beetle Buff
        if self.mechanics._is_beetle(shop_item):
             shop_item["attack"] += player.beetle_buff_attack
             shop_item["health"] += player.beetle_buff_health

        if self.mechanics._is_undead(shop_item):
             shop_item["attack"] += player.undead_bonus_attack

        new_id = generate_instance_id(player.player_id, shop_item['card_id'])

        
        minion_card = {
            "instance_id": new_id,
            "card_id": shop_item["card_id"],
            "name": shop_item["name"],
            "attack": shop_item["attack"],
            "health": shop_item["health"],
            "keywords": shop_item["keywords"],
            "tier": shop_item["tier"]
            
        }
        player.hand.append(minion_card)
        
        return True, f"Bought {shop_item['name']}"

    def refresh_shop(self, player: Player, free: bool = False) -> Tuple[bool, str]:
        # MILLHOUSE RULE: Refresh costs 2
        cost = 0
        if not free:
            cost = 2 if player.hero_name == "Millhouse Manastorm" else 1

        if player.gold < cost:
            return False, "Not enough gold."

        player.gold -= cost
        
        # Roll new cards
        count = self._get_shop_size(player.tavern_tier)
        player.shop = self.card_pool.roll_shop(player.tavern_tier, count)
        
        return True, "Shop refreshed."

    def freeze_shop(self, player: Player) -> Tuple[bool, str]:
        player.shop_frozen = not player.shop_frozen
        status = "Frozen" if player.shop_frozen else "Unfrozen"
        return True, f"Shop {status}"