import asyncio
import logging
from websockets.server import serve
from websockets.exceptions import ConnectionClosedError
from utils.serializer import from_bytes, to_bytes


HOST = "0.0.0.0"
PORT = 8888

# Store active connections: { "token_uuid": websocket_object }
CONNECTED_CLIENTS = {}

GAME_QUEUE = asyncio.Queue()


async def handle_connection(websocket):

    client_token = None

    try:
        async for message in websocket:
            # Decode
            data = from_bytes(message)

            # Extract Token
            token = data.get("token")

            if not token:
                logging.warning(
                    f"Ignored message without token from {websocket.remote_address}"
                )
                continue

            # Zombie Killing Logic (Reconnection)
            if token in CONNECTED_CLIENTS:
                existing_socket = CONNECTED_CLIENTS[token]
                if existing_socket != websocket:
                    logging.info(
                        f"Zombie Detected! Killing old socket for token: {token}"
                    )
                    try:
                        await existing_socket.close()
                    except Exception:
                        pass

            CONNECTED_CLIENTS[token] = websocket
            client_token = token

            # Pass to Game Loop
            logging.info(f"Action received from {token}: {data.get('action')}")
            await GAME_QUEUE.put((token, data))

    except ConnectionClosedError:
        logging.info(f"Connection lost for token: {client_token}")
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
    finally:
        pass


async def send_to_player(token: str, payload: dict):
    # send a message to a specific player.
    ws = CONNECTED_CLIENTS.get(token)
    if ws and ws.open:
        try:
            await ws.send(to_bytes(payload))
        except Exception as e:
            logging.error(f"Failed to send to {token}: {e}")


async def broadcast(payload: dict):
    # send a message to ALL connected players.
    tasks = []
    for token, ws in CONNECTED_CLIENTS.items():
        if ws.open:
            tasks.append(ws.send(to_bytes(payload)))

    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)


async def start_server():
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
    )

    logging.info(f"Server listening on ws://{HOST}:{PORT}")

    # Start the server
    async with serve(handle_connection, HOST, PORT):
        await asyncio.Future()  # Run forever
