import uuid

def generate_instance_id(player_id: str, card_id: str) -> str:
    
    # Generates a unique ID for a specific card instance on the board/hand.
    
    unique_suffix = str(uuid.uuid4())[:8]
    return f"inst-{player_id}-{card_id}-{unique_suffix}"

def generate_match_id() -> str:
    """Generates a unique match ID for logging."""
    return f"match-{str(uuid.uuid4())[:8]}"

def generate_request_id() -> str:
    """Generates a unique ID for request tracking."""
    return f"req-{str(uuid.uuid4())[:8]}"