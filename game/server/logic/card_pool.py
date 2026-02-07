import random
import logging
import os
import orjson
from typing import List, Dict, Optional

class CardPool:
    def __init__(self):
        self.minion_db = {}
        self.available_cards = []
        self.cards_by_tier = {1: [], 2: [], 3: [], 4: [], 5: [], 6: []}
        self._load_minions_from_json()
        self._initialize_pool()

    def _load_minions_from_json(self):
        # Loads minion stats from data/minions.json
        try:
            file_path = os.path.join("data", "minions.json")
            with open(file_path, "rb") as f:
                self.minion_db = orjson.loads(f.read())
            logging.info(f"Loaded {len(self.minion_db)} minions from {file_path}")
        except FileNotFoundError:
            logging.error("CRITICAL: data/minions.json not found!")
            self.minion_db = {}

    def _initialize_pool(self):
        COPIES_BY_TIER = {1: 15, 2: 15, 3: 13, 4: 11, 5: 9, 6: 7}
        
        for card_id, data in self.minion_db.items():
            tier = data['tier']
            count = COPIES_BY_TIER.get(tier, 7)
            
            self.available_cards.extend([card_id] * count)
            self.cards_by_tier[tier].extend([card_id] * count)
            
        for tier in self.cards_by_tier:
            random.shuffle(self.cards_by_tier[tier])

    def roll_shop(self, tavern_tier: int, slot_count: int) -> List[Optional[Dict]]:
        #Generates a shop
        shop_offer = []
        
        ODDS = {
            1: {1: 1.00},
            2: {1: 0.70, 2: 0.30},
            3: {1: 0.55, 2: 0.33, 3: 0.12},
            4: {1: 0.45, 2: 0.35, 3: 0.10, 4: 0.10},
            5: {1: 0.30, 2: 0.30, 3: 0.20, 4: 0.15, 5: 0.05}, 
            6: {1: 0.20, 2: 0.20, 3: 0.20, 4: 0.20, 5: 0.15, 6: 0.05} 
        }

        current_odds = ODDS.get(tavern_tier, ODDS[1])

        for i in range(slot_count):
            target_tier = random.choices(
                population=list(current_odds.keys()),
                weights=list(current_odds.values()),
                k=1
            )[0]
            
            pool_for_tier = self.cards_by_tier.get(target_tier, [])
            
            if not pool_for_tier:
                shop_offer.append(None) # Should not happen unless pool empty
                continue
                
            card_id = random.choice(pool_for_tier)
            
            # Build Card Object
            card_stats = self.minion_db[card_id]
            shop_offer.append({
                "slot": i,
                "card_id": card_id,
                "name": card_stats["name"],
                "attack": card_stats["attack"],
                "health": card_stats["health"],
                "tier": card_stats["tier"],
                "keywords": card_stats["keywords"],
                "text": card_stats.get("text", ""),
                "cost": 3,
                "frozen": False
            })

        return shop_offer

    def return_to_pool(self, card_id: str):
        if card_id in self.minion_db:
            tier = self.minion_db[card_id]['tier']
            self.available_cards.append(card_id)
            self.cards_by_tier[tier].append(card_id)