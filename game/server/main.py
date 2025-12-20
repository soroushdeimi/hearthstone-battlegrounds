import asyncio
import logging
from core.server import start_server

from core.game_loop import game_loop


async def main():
    server_task = asyncio.create_task(start_server())
    game_task = asyncio.create_task(game_loop())

    print("🚀 Server and Game Loop are running. Press Ctrl+C to stop.")

    await asyncio.gather(server_task, game_task)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Server stopped manually.")
