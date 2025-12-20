import logging
import asyncio
import time
import random
from models.player import Player
from core.server import broadcast, send_to_player

AVAILABLE_HEROES = {
    "hero_sylvanas": {
        "name": "Sylvanas Windrunner",
        "health": 30,  #
        "armor": 0,
        "hero_power": "Reclaimed Souls",
    },
    "hero_lich_king": {
        "name": "The Lich King",
        "health": 35,  #
        "armor": 5,  # Lich king has armor
        "hero_power": "Reborn Rites",
    },
    "hero_millhouse": {
        "name": "Millhouse Manastorm",
        "health": 40,
        "armor": 0,
        "hero_power": "Manastorm",
    },
    "hero_yogg": {
        "name": "Yogg-Saron",
        "health": 30,
        "armor": 0,
        "hero_power": "Puzzle Box",
    },
}


class GameManager:
    def __init__(self):
        self.players = {}
        self.ready_players = set()
        self.selection_deadline = 0.0

    async def start_hero_selection(self, raw_players_dict: dict):
        # Called when Lobby is full (4 players).
        # Converts raw dicts to Player objects and offers hero choices.
        logging.info("--- Starting Hero Selection ---")
        # Set 45sec deadline
        self.selection_deadline = time.time() + 45.0
        # Convert dicts to Player objects
        self.players.clear()
        for token, p_data in raw_players_dict.items():
            new_player = Player(token, p_data["player_id"])
            self.players[token] = new_player

        payload = {
            "type": "HERO_SELECTION_OFFER",
            "options": list(AVAILABLE_HEROES.values()),
        }
        await broadcast(payload)

    async def handle_hero_choice(self, token: str, hero_name: str):
        player = self.players.get(token)
        if not player:
            return

        # Validate the choice
        selected_hero_data = None
        for h_key, h_data in AVAILABLE_HEROES.items():
            if h_data["name"] == hero_name:
                selected_hero_data = h_data
                break

        if not selected_hero_data:
            logging.warning(f"Invalid hero choice by {player.player_id}: {hero_name}")
            return

        # Apply Hero Stats
        player.hero_name = selected_hero_data["name"]
        player.health = selected_hero_data["health"]
        player.armor = selected_hero_data["armor"]

        logging.info(f"{player.player_id} selected {player.hero_name}")
        self.ready_players.add(token)

        # Check if everyone is ready
        if len(self.ready_players) == len(self.players):
            await self.start_recruit_phase()

    async def force_random_picks(self):
        logging.info("--- Time is up! Auto-picking heroes... ---")

        hero_options = list(AVAILABLE_HEROES.values())

        for token, player in self.players.items():
            if token not in self.ready_players:
                random_hero = random.choice(hero_options)

                player.hero_name = random_hero["name"]
                player.health = random_hero["health"]
                player.armor = random_hero["armor"]

                logging.info(f"Auto-assigned {player.hero_name} to {player.player_id}")

                await send_to_player(
                    token, {"type": "FORCE_HERO_PICK", "hero": player.hero_name}
                )

        return await self.start_recruit_phase()

    async def start_recruit_phase(self):

        logging.info("--- All Heroes Selected. Starting Game! ---")

        for player in self.players.values():
            player.gold = 3
            player.max_gold = 3
            player.tavern_tier = 1

        game_state_payload = {
            "type": "GAME_STATE_UPDATE",
            "match_id": "match-live-001",
            "players": [p.to_dict() for p in self.players.values()],
        }

        await broadcast(game_state_payload)

        return "RECRUIT"
