import orjson
from typing import Union, Dict, List, Any


def to_bytes(data: Union[Dict, List]) -> bytes:
    # Converts a Python Dictionary or List to JSON Bytes.
    return orjson.dumps(data)


def from_bytes(data: Union[bytes, str]) -> Any:
    # Converts JSON Bytes (or string) back to a Python object.
    return orjson.loads(data)
