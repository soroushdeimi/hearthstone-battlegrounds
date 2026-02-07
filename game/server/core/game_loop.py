import asyncio
import time
import logging
from core.server import GAME_QUEUE, broadcast, send_to_player
from logic.state_machine import GameManager
from logic.shop_manager import ShopManager 
from core.event_handler import EventHandler
from logic.combat_manager import CombatManager

# Game Constants
PHASE_LOBBY = "LOBBY"
PHASE_HERO_SELECT = "HERO_SELECT"
PHASE_RECRUIT = "RECRUIT"
PHASE_COMBAT = "COMBAT"

# Global Game State
GAME_STATE = {
    "phase": PHASE_LOBBY,
    "players": {},  # {token: {"id": "p1", "hero": None, ...}}
    "turn_timer": 0.0,
    "is_running": True,
}

GAME_MANAGER = GameManager()
# Initialize ShopManager using the CardPool created inside GameManager
SHOP_MANAGER = ShopManager(GAME_MANAGER.card_pool) 
EVENT_HANDLER = EventHandler(GAME_MANAGER, SHOP_MANAGER)
COMBAT_MANAGER = CombatManager()


async def process_action(token: str, action_data: dict):
    # Decides what to do with a specific message from a player.
    action_type = action_data.get("action")
    payload = action_data.get("payload", {})

    logging.info(f"Processing action '{action_type}' from {token}")

    # LOBBY LOGIC
    if GAME_STATE["phase"] == PHASE_LOBBY:
        if action_type == "JOIN_GAME":
            # Add player if not exists
            if token not in GAME_STATE["players"]:
                # Assign a simple ID (p1, p2, p3, p4)
                player_count = len(GAME_STATE["players"])
                player_id = f"p{player_count + 1}"

                GAME_STATE["players"][token] = {"player_id": player_id, "ready": False}

                logging.info(f"{token} joined as {player_id}")

                # Tell the player they joined
                await send_to_player(
                    token,
                    {
                        "type": "LOBBY_UPDATE",
                        "message": f"Welcome! You are {player_id}",
                        "player_count": len(GAME_STATE["players"]),
                    },
                )

                # Check if we have 4 players to start
                if len(GAME_STATE["players"]) >= 4:
                    logging.info("Lobby full! Switching to Hero Selection...")
                    GAME_STATE["phase"] = PHASE_HERO_SELECT
                    # Broadcast to everyone 
                    await broadcast(
                        {"type": "PHASE_CHANGE", "phase": PHASE_HERO_SELECT}
                    )
                    await GAME_MANAGER.start_hero_selection(GAME_STATE["players"])

    # HERO SELECT LOGIC
    elif GAME_STATE["phase"] == PHASE_HERO_SELECT:
        if action_type == "SELECT_HERO":
            hero_name = payload.get("hero")

            new_phase = await GAME_MANAGER.handle_hero_choice(token, hero_name)

            if new_phase == "RECRUIT":
                GAME_STATE["phase"] = PHASE_RECRUIT
                GAME_STATE["turn_timer"] = 30.0  # Set 30s for first turn
                
                for p in GAME_MANAGER.players.values():
                    SHOP_MANAGER.start_turn_update(p)
                await broadcast({
                    "type": "GAME_STATE_UPDATE",
                    "players": [p.to_dict() for p in GAME_MANAGER.players.values()]
                })

    # RECRUIT LOGIC
    elif GAME_STATE["phase"] == PHASE_RECRUIT:
       await EVENT_HANDLER.handle_recruit_action(token, action_type, payload)

async def game_loop():
    logging.info("Game Loop Started...")
    last_tick = time.time()

    while GAME_STATE["is_running"]:
        now = time.time()
        delta = now - last_tick
        last_tick = now

        # TIMER LOGIC

        # Hero Selection Timer
        if GAME_STATE["phase"] == PHASE_HERO_SELECT:
            # Check if deadline passed
            if now > GAME_MANAGER.selection_deadline:
                logging.info("Hero Selection Timeout! Auto-picking...")
                new_phase = await GAME_MANAGER.force_random_picks()
                if new_phase == "RECRUIT":
                    GAME_STATE["phase"] = PHASE_RECRUIT
                    GAME_STATE["turn_timer"] = 30.0
                    
                    for p in GAME_MANAGER.players.values():
                        SHOP_MANAGER.start_turn_update(p)
                    await broadcast({
                        "type": "GAME_STATE_UPDATE",
                        "players": [p.to_dict() for p in GAME_MANAGER.players.values()]
                    })

        # Turn Timer
        elif GAME_STATE["phase"] == PHASE_RECRUIT:
            if GAME_STATE["turn_timer"] > 0:
                GAME_STATE["turn_timer"] -= delta
                if GAME_STATE["turn_timer"] <= 0:
                    logging.info("Recruit Timer Up! Starting Combat...")
                    GAME_STATE["phase"] = PHASE_COMBAT
                    # COMBAT PHASE LOGIC
                    players = list(GAME_MANAGER.players.values())
                    
                    # Pairing
                    if len(players) >= 2:
                        matchups = []
                        for i in range(0, len(players), 2):
                            if i + 1 < len(players):
                                matchups.append((players[i], players[i+1]))
                        
                        for p_a, p_b in matchups:
                            # Run Simulation
                            sim_output = COMBAT_MANAGER.start_combat(p_a, p_b)
                            events = sim_output["events"]
                            result = sim_output["result"]
                            
                            # Apply Damage to Heroes
                            for target_pid, dmg_val in result["damage"].items():
                                target_p = p_a if p_a.player_id == target_pid else p_b
                                target_p.health -= dmg_val
                                
                            # Send to players
                            for evt in events:
                                await send_to_player(p_a.token, evt)    
                                await send_to_player(p_b.token, evt)

                            await send_to_player(p_a.token, result)
                            await send_to_player(p_b.token, result)

                    GAME_STATE["phase"] = PHASE_COMBAT
                    GAME_STATE["turn_timer"] = 10.0
                            
        elif GAME_STATE["phase"] == PHASE_COMBAT:
            if GAME_STATE["turn_timer"] > 0:
                GAME_STATE["turn_timer"] -= delta
                
                # COMBAT ENDS -> BACK TO RECRUIT
                if GAME_STATE["turn_timer"] <= 0:
                    logging.info("Combat Animation finished. Back to Recruit.")
                    GAME_STATE["phase"] = PHASE_RECRUIT
                    GAME_STATE["turn_timer"] = 30.0
                    
                    # Setup Next Turn
                    for p in GAME_MANAGER.players.values():
                        SHOP_MANAGER.start_turn_update(p)
                        
                    await broadcast({
                        "type": "GAME_STATE_UPDATE",
                        "players": [p.to_dict() for p in GAME_MANAGER.players.values()]
                    })
                     
                    
                    
                    for p in GAME_MANAGER.players.values():
                        SHOP_MANAGER.start_turn_update(p)
                        
                    await broadcast({
                        "type": "GAME_STATE_UPDATE",
                        "players": [p.to_dict() for p in GAME_MANAGER.players.values()]
                    })

        # Process the Queue
        while not GAME_QUEUE.empty():
            try:
                token, data = GAME_QUEUE.get_nowait()
                await process_action(token, data)
                GAME_QUEUE.task_done()
            except asyncio.QueueEmpty:
                break
            except Exception as e:
                logging.error(f"Error processing action: {e}")

        await asyncio.sleep(0.1)