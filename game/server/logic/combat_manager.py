import random
import logging
from typing import List, Dict, Tuple
from models.player import Player
from models.card import Minion
from utils.id_generator import generate_match_id

class CombatManager:
    def start_combat(self, player_1: Player, player_2: Player) -> Dict:
        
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
                attacker_id = player_1.player_id
                defender_id = player_2.player_id
            else:
                attacking_board = p2_board
                defending_board = p1_board
                attacker_ptr = p2_attack_idx
                attacker_id = player_2.player_id
                defender_id = player_1.player_id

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

            # Handle Deaths (Clean up boards backwards)
            for board, pid in [(attacking_board, attacker_id), (defending_board, defender_id)]:
                for i in range(len(board) - 1, -1, -1):
                    minion = board[i]
                    if minion.is_dead:
                        combat_log.append({
                            "type": "combat_event",
                            "step": step_count,
                            "payload": {
                                "kind": "minion_died",
                                "player": pid,
                                "slot": i 
                            }
                        })
                        board.pop(i)
                        # TODO: Will Handle Reborn/Deathrattles here 

            # 6. Advance Pointer (Only if attacker lived)
            if not attacker.is_dead:
                if attacker_idx == 0:
                    p1_attack_idx += 1
                else:
                    p2_attack_idx += 1
            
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
            "result": result_payload
        }