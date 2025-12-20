import asyncio
import time
import logging
from core.server import GAME_QUEUE, broadcast, send_to_player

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
            else:
                pass

    # RECRUIT LOGIC (Placeholder)
    elif GAME_STATE["phase"] == PHASE_RECRUIT:
        if action_type == "BUY_MINION":
            # Will impliment later
            pass


async def game_loop():
    logging.info("Game Loop Started...")

    last_tick = time.time()

    while GAME_STATE["is_running"]:
        # Calculate Delta Time (Heartbeat)
        now = time.time()
        delta = now - last_tick
        last_tick = now

        # Update Timers
        if GAME_STATE["turn_timer"] > 0:
            GAME_STATE["turn_timer"] -= delta
            if GAME_STATE["turn_timer"] <= 0:
                logging.info("Time's up! Switching phase...")
                # Recruit -> Combat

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
