import logging
from typing import Dict, Tuple
from models.player import Player
from logic.card_pool import CardPool
from utils.id_generator import generate_instance_id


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
            
        # NOTE: Battlecries,... would trigger here.
        
        
        return True, f"Played {card_data['name']}"

    def start_turn_update(self, player: Player):
    
        #Called at the start of every Recruit Phase.
        #Reduces upgrade cost by 1 (Discount).
        base, min_cost = UPGRADE_RULES.get(player.tavern_tier, (0, 0))
        
        if player.tavern_tier < 6:
            # Apply Discount
            player.upgrade_cost -= 1
            # Enforce Minimum Floor
            if player.upgrade_cost < min_cost:
                player.upgrade_cost = min_cost
        
        # Refresh Gold
        player.gold = min(player.max_gold + 1, 10) 
        player.max_gold = player.gold 

    def upgrade_tavern(self, player: Player) -> Tuple[bool, str]:
        if player.tavern_tier >= 6:
            return False, "Already Max Tier."

        cost = player.upgrade_cost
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
            
        if player.gold < 3: # Minions always cost 3
            return False, "Not enough gold."
            
        if len(player.hand) >= 10:
            return False, "Hand is full!"

        # Transaction
        player.gold -= 3
        
        player.shop[shop_index] = None

        new_id = generate_instance_id(player.player_id, shop_item['card_id'])

        
        minion_card = {
            "instance_id": new_id,
            "card_id": shop_item["card_id"],
            "name": shop_item["name"],
            "attack": shop_item["attack"],
            "health": shop_item["health"],
            "keywords": shop_item["keywords"],
            
        }
        player.hand.append(minion_card)
        
        return True, f"Bought {shop_item['name']}"

    def refresh_shop(self, player: Player) -> Tuple[bool, str]:
        #Rerolls the shop minions.
        if player.gold < 1:
            return False, "Not enough gold."
            
        # 1. Return current non-frozen minions to pool (Optional logic)
        # For simplicity in this phase, we just overwrite them.
        
        player.gold -= 1
        
        slots = 3 if player.tavern_tier == 1 else 4
        if player.tavern_tier >= 4:
            slots = 5
            
        player.shop = self.card_pool.roll_shop(player.tavern_tier, slots)
        
        return True, "Shop refreshed."

    def freeze_shop(self, player: Player) -> Tuple[bool, str]:
        player.shop_frozen = not player.shop_frozen
        status = "Frozen" if player.shop_frozen else "Unfrozen"
        return True, f"Shop {status}"