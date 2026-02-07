import logging
from core.server import broadcast, send_to_player
from logic.state_machine import GameManager
from logic.shop_manager import ShopManager
from logic.hero_manager import HeroManager

class EventHandler:
    def __init__(self, game_manager: GameManager, shop_manager: ShopManager):
        self.game_manager = game_manager
        self.shop_manager = shop_manager
        self.hero_manager = HeroManager(game_manager.card_pool)

    async def handle_recruit_action(self, token: str, action_type: str, payload: dict):
        # Handles all actions for the RECRUIT phase.

        player = self.game_manager.players.get(token)
        if not player:
            return

        success = False
        msg = ""

        if action_type == "BUY_MINION":
            slot = payload.get("shop_slot", -1)
            success, msg = self.shop_manager.buy_minion(player, slot)

        elif action_type == "PLAY_MINION":
            hand_idx = payload.get("hand_index")
            target_idx = payload.get("target_index", -1)
            success, msg = self.shop_manager.play_minion(player, hand_idx, target_idx)

        elif action_type == "SELL_MINION":
            board_idx = payload.get("board_index")
            success, msg = self.shop_manager.sell_minion(player, board_idx)

        elif action_type == "UPGRADE_TAVERN":
            success, msg = self.shop_manager.upgrade_tavern(player)

        elif action_type == "REFRESH_SHOP":
            success, msg = self.shop_manager.refresh_shop(player)

        elif action_type == "FREEZE_SHOP":
            success, msg = self.shop_manager.freeze_shop(player)
        
        elif action_type == "USE_HERO_POWER":
            success, msg = self.hero_manager.use_hero_power(player, payload)
            
            if success:
                await send_to_player(token, {"type": "ACTION_SUCCESS", "message": msg})
                await broadcast({
                    "type": "GAME_STATE_UPDATE",
                    "players": [p.to_dict() for p in self.game_manager.players.values()]
                })
            else:
                await send_to_player(token, {"type": "ERROR", "message": msg})

        # Response Handling
        if success:
            # Acknowledge the player
            await send_to_player(token, {"type": "ACTION_SUCCESS", "message": msg})
            
            # Broadcast the State Update
            await broadcast({
                "type": "GAME_STATE_UPDATE",
                "players": [p.to_dict() for p in self.game_manager.players.values()]
            })
        else:
            
            await send_to_player(token, {"type": "ERROR", "message": msg})