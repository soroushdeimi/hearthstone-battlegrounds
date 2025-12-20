import asyncio
import websockets
import json
import uuid

SERVER_URL = "ws://localhost:8888"


async def run_player(player_name):
    """
    Simulates a single player connecting, joining, and listening.
    """
    # Generate a random identity for this player
    my_token = str(uuid.uuid4())

    print(f"🔵 {player_name} connecting... (Token: {my_token[:8]})")

    try:
        async with websockets.connect(SERVER_URL) as websocket:

            # 1. Construct the JOIN_GAME message

            msg = {"action": "JOIN_GAME", "token": my_token, "payload": {}}

            # 2. Send the message (Encoding to string/bytes)
            await websocket.send(json.dumps(msg))
            print(f"🟢 {player_name} sent JOIN_GAME")

            # 3. Listen for responses forever
            while True:
                response = await websocket.recv()
                data = json.loads(response)

                # Pretty print the response
                msg_type = data.get("type", "UNKNOWN")
                print(f"📩 {player_name} received [{msg_type}]: {data}")

    except ConnectionRefusedError:
        print(f"❌ {player_name} could not connect. Is the server running?")
    except websockets.exceptions.ConnectionClosed:
        print(f"🔴 {player_name} disconnected from server.")


async def main():
    print("--- Starting 4-Player Simulation ---")

    # asyncio.gather runs these 4 functions CONCURRENTLY (at the same time)
    await asyncio.gather(
        run_player("Player 1"),
        run_player("Player 2"),
        run_player("Player 3"),
        run_player("Player 4"),
    )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nTest stopped.")
