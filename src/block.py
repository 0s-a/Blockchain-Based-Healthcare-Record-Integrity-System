from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

GENESIS_PREVIOUS_HASH = "0" * 64


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


@dataclass
class Block:
    index: int
    timestamp: str
    tx_type: str
    data: dict
    previous_hash: str
    block_hash: str = ""

    def compute_hash(self) -> str:
        payload = {
            "index": self.index,
            "timestamp": self.timestamp,
            "tx_type": self.tx_type,
            "data": self.data,
            "previous_hash": self.previous_hash,
        }
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict) -> Block:
        return cls(
            index=int(raw["index"]),
            timestamp=str(raw["timestamp"]),
            tx_type=str(raw["tx_type"]),
            data=dict(raw["data"]),
            previous_hash=str(raw["previous_hash"]),
            block_hash=str(raw["block_hash"]),
        )
