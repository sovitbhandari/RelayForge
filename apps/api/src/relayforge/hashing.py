import json
from typing import Any

from relayforge.security import sha256_hex


def canonical_hash(payload: dict[str, Any] | list[Any]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return sha256_hex(encoded)
