import random
import logging
from typing import List, Dict, Tuple, Optional
from models.player import Player
from models.card import Minion
from utils.id_generator import generate_match_id

class CombatManager:
    def start_combat(self, player_1: Player, player_2: Player) -> Dict:
        
        player_1.graveyard = []
        player_2.graveyard = []
        # Simulates a full battle. Returns the Log and Result.
        
        # 1. Snapshot: Clone boards
        p1_board = [m.clone() for m in player_1.board]
        p2_board = [m.clone() for m in player_2.board]
        match_id = generate_match_id()
        
        # Determine First Attacker (More minions -> First)
        if len(p1_board) > len(p2_board):
            attacker_idx = 0 # Player 1
        elif len(p2_board) > len(p1_board):
            attacker_idx = 1 # Player 2
        else:
            attacker_idx = random.choice([0, 1])

        combat_log = []
        combat_log.append({
            "type": "combat_start",
            "match_id": match_id,
            "pairing": [player_1.player_id, player_2.player_id],
            "first_attacker": player_1.player_id if attacker_idx == 0 else player_2.player_id,
            "combat_seed": random.randint(100000, 999999),
            "boards": {
                player_1.player_id: [m.to_dict() for m in p1_board],
                player_2.player_id: [m.to_dict() for m in p2_board]
            }
        })

        self.apply_start_of_combat(p1_board, player_1, combat_log)
        self.apply_start_of_combat(p2_board, player_2, combat_log)

        p1_attack_idx = 0
        p2_attack_idx = 0
        step_count = 0

        # COMBAT LOOP
        while len(p1_board) > 0 and len(p2_board) > 0:
            step_count += 1
            
            # Setup pointers
            if attacker_idx == 0:
                attacking_board = p1_board
                defending_board = p2_board
                attacker_ptr = p1_attack_idx
                attacker_id = player_1
                defender_id = player_2
            else:
                attacking_board = p2_board
                defending_board = p1_board
                attacker_ptr = p2_attack_idx
                attacker_id = player_2
                defender_id = player_1

            # 1. Select Attacker
            if attacker_ptr >= len(attacking_board):
                attacker_ptr = 0
            
            attacker = attacking_board[attacker_ptr]
            
            # 2. Select Target (Taunt Priority)
            taunt_minions = [m for m in defending_board if m.taunt]
            if taunt_minions:
                target = random.choice(taunt_minions)
            else:
                target = random.choice(defending_board)

            # 3. Calculate Damage
            dmg_to_target = attacker.attack
            dmg_to_attacker = target.attack

            attacker.take_damage(dmg_to_attacker)
            target.take_damage(dmg_to_target)

            # Log Event
            combat_log.append({
                "type": "combat_event",
                "event_uuid": f"evt-{step_count}",
                "step": step_count,
                "payload": {
                    "kind": "attack_start",
                    "attacker": {"player_id": attacker_id, "instance_id": attacker.instance_id},
                    "defender": {"player_id": defender_id, "instance_id": target.instance_id}
                }
            })
            # For simplicity, the client handles the math
            # RESOLVE DEATHS (Reborn & Deathrattles)
            # We check both boards because the attacker OR defender could have died
            self.resolve_deaths(attacking_board, attacker_id, combat_log, step_count)
            self.resolve_deaths(defending_board, defender_id, combat_log, step_count)

            # ADVANCE TURN
            if not attacker.is_dead:
                if attacker_idx == 0: p1_attack_idx += 1
                else: p2_attack_idx += 1
            
            # Swap turns
            attacker_idx = 1 - attacker_idx

        # CALCULATE WINNER
        winner_id = None
        damage_info = {}
        
        if len(p1_board) > 0:
            winner_id = player_1.player_id
            damage_dealt = player_1.tavern_tier + sum(m.tier for m in p1_board)
            damage_info[player_2.player_id] = damage_dealt
        elif len(p2_board) > 0:
            winner_id = player_2.player_id
            damage_dealt = player_2.tavern_tier + sum(m.tier for m in p2_board)
            damage_info[player_1.player_id] = damage_dealt
        else:
            winner_id = "DRAW"
            damage_info = {}

        result_payload = {
            "type": "combat_result",
            "match_id": match_id,
            "pairing": [player_1.player_id, player_2.player_id],
            "damage": damage_info,
            "survivors": {
                player_1.player_id: [m.to_dict() for m in p1_board],
                player_2.player_id: [m.to_dict() for m in p2_board]
            },
            "digest": "sha256:mock-digest-value" # Placeholder
        }

        return {
            "events": combat_log,
            "result": result_payload,
            "duration": (step_count * 1.5) + 3.0
        }
    def resolve_deaths(self, board: List[Minion], player: Player, events: List, step: int):
        # Iterates backwards to handle deaths, Reborn, and Deathrattles.
        for i in range(len(board) - 1, -1, -1):
            minion = board[i]
            if minion.is_dead:
                # 1. Update Player Stats
                # Eternal Knight check
                if minion.card_id == "BG25_008":
                    player.dead_eternal_knights += 1
                
                # Add to Graveyard (Sylvanas needs this)
                player.graveyard.append(minion.to_dict())
                # 2. Log Death
                events.append({
                    "type": "combat_event", 
                    "step": step,
                    "payload": {"kind": "minion_died", "player": player.player_id, "slot": i}
                })
                
                # Remove the dead body
                board.pop(i)
                
                # 3. Handle Reborn (Priority over Deathrattle usually)
                if minion.reborn and not minion.reborn_used:
                    if len(board) < 7:
                        # Create Reborn Copy (1 HP)
                        reborn_minion = minion.clone()
                        reborn_minion.health = 1
                        reborn_minion.reborn_used = True
                        reborn_minion.instance_id = f"{minion.instance_id}-reborn"
                        slot_refilled = True
                        
                        # Insert at same index
                        board.insert(i, reborn_minion)
                        
                        events.append({
                            "type": "combat_event",
                            "step": step,
                            "payload": {
                                "kind": "reborn_spawn", 
                                "player": player.player_id, 
                                "slot": i,
                                "card_id": minion.card_id
                            }
                        })
                # 4. Handle Deathrattles
                summon_list = self.get_deathrattle_summons(minion.card_id)
                
                insert_idx = i + 1 if slot_refilled else i
                
                for token_data in summon_list:
                    if len(board) < 7:
                        new_token = Minion(
                            f"tok-{random.randint(1000,9999)}", 
                            token_data["card_id"], 
                            token_data
                        )
                        board.insert(insert_idx, new_token)
                        
                        events.append({
                            "type": "combat_event",
                            "step": step,
                            "payload": {
                                "kind": "summon", 
                                "player": player.player_id, 
                                "card_id": new_token.card_id,
                                "slot": insert_idx
                            }
                        })
                        insert_idx += 1

    def get_deathrattle_summons(self, card_id: str) -> List[Dict]:
        summons = []
        
        # Buzzing Vermin -> Summon 2/2 Beetle
        if card_id == "BG31_803":
            summons.append({"name": "Beetle", "card_id": "BG_TOKEN_BEETLE", "attack": 2, "health": 2, "keywords": [], "tier": 1})
            
        # Harmless Bonehead -> Summon two 1/1 Skeletons
        elif card_id == "BG28_300":
            skel = {"name": "Skeleton", "card_id": "BG_TOKEN_SKEL", "attack": 1, "health": 1, "keywords": [], "tier": 1}
            summons.append(skel)
            summons.append(skel)
            
        # Handless Forsaken -> Summon 2/1 Hand (Reborn)
        elif card_id == "BG25_010":
            summons.append({"name": "Hand", "card_id": "BG_TOKEN_HAND", "attack": 2, "health": 1, "keywords": ["Reborn"], "tier": 1})
            
        # Nest Swarmer -> Summon three 2/2 Beetles
        elif card_id == "BG31_807":
            beetle = {"name": "Beetle", "card_id": "BG_TOKEN_BEETLE", "attack": 2, "health": 2, "keywords": [], "tier": 1}
            summons.append(beetle)
            summons.append(beetle)
            summons.append(beetle)

        # Eternal Summoner -> Summon Eternal Knight
        elif card_id == "BG25_009":
            summons.append({"name": "Eternal Knight", "card_id": "BG25_008", "attack": 3, "health": 1, "keywords": [], "tier": 2})

        # Impo Mama -> Summon Random Demon (Simplified: Just a 3/2 Imp for now)
        elif card_id == "BGS_044":
             summons.append({"name": "Imp", "card_id": "BG_TOKEN_IMP", "attack": 3, "health": 2, "keywords": ["Taunt"], "tier": 1})

        return summons
    
    def apply_start_of_combat(self, board: List[Minion], player: Player, events: List):
        
        # Scans the board for 'Start of Combat' triggers and applies them.
        
        for i, minion in enumerate(board):
            # Logic for Eternal Knight: Gain +1/+1 for every friendly Eternal Knight that died this game.
            if minion.card_id == "BG25_008":  # Eternal Knight ID
                dead_knights = getattr(player, "dead_eternal_knights", 0)
                
                if dead_knights > 0:
                    buff_amount = dead_knights
                    minion.attack += buff_amount
                    minion.health += buff_amount
                    minion.max_health += buff_amount
                    
                
                    events.append({
                        "type": "combat_event",
                        "step": 0,  # Step 0 implies "Before first attack"
                        "payload": {
                            "kind": "stat_change",
                            "player_id": player.player_id,
                            "instance_id": minion.instance_id,
                            "attack_change": buff_amount,
                            "health_change": buff_amount,
                            "log": f"Eternal Knight gains +{buff_amount}/+{buff_amount}"
                        }
                    })