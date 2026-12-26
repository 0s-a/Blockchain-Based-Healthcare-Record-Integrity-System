from __future__ import annotations

import json
from pathlib import Path

from src.block import GENESIS_PREVIOUS_HASH, Block, utc_now
from src.chain_validator import validate_chain
from src.roles import can_write_chain


class HealthcareBlockchain:
    """Educational linked-block ledger storing record hashes, versions, and issuers."""

    def __init__(self, ledger_path: str | Path) -> None:
        self.ledger_path = Path(ledger_path)
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        self.chain: list[Block] = []
        if self.ledger_path.exists():
            self._load()
        else:
            self.reset_chain()

    def _create_genesis_block(self) -> Block:
        genesis = Block(
            index=0,
            timestamp=utc_now(),
            tx_type="GENESIS",
            data={"note": "G2-P6 Educational Healthcare Integrity Chain Genesis Block"},
            previous_hash=GENESIS_PREVIOUS_HASH,
        )
        genesis.block_hash = genesis.compute_hash()
        return genesis

    def _save(self) -> None:
        serialized = [block.to_dict() for block in self.chain]
        self.ledger_path.write_text(json.dumps(serialized, ensure_ascii=False, indent=2), encoding="utf-8")

    def _load(self) -> None:
        raw_list = json.loads(self.ledger_path.read_text(encoding="utf-8"))
        self.chain = [Block.from_dict(item) for item in raw_list]
        if not self.chain:
            self.reset_chain()

    def reset_chain(self) -> Block:
        self.chain = [self._create_genesis_block()]
        self._save()
        return self.chain[0]

    def _append_block(self, tx_type: str, data: dict) -> Block:
        prev_block = self.chain[-1]
        block = Block(
            index=len(self.chain),
            timestamp=utc_now(),
            tx_type=tx_type,
            data=data,
            previous_hash=prev_block.block_hash,
        )
        block.block_hash = block.compute_hash()
        self.chain.append(block)
        self._save()
        return block

    # State-changing transactions

    def register_record(self, record_id: str, content_hash: str, actor_id: str) -> Block:
        if not can_write_chain(actor_id):
            raise PermissionError(f"رفض المعاملة الحساب {actor_id} غير مخول بتسجيل سجل جديد")

        rid = (record_id or "").strip()
        digest = (content_hash or "").strip()
        if not rid or not digest:
            raise ValueError("معرّف السجل والبصمة مطلوبان")

        if self.get_history(rid):
            raise ValueError(f"رفض المعاملة السجل {rid} مسجل مسبقًا استخدم عملية التحديث لاعتماد إصدار جديد")

        data = {
            "record_id": rid,
            "version": 1,
            "content_hash": digest,
            "approved_by": actor_id,
        }
        return self._append_block("REGISTER_RECORD", data)

    def update_record(self, record_id: str, new_hash: str, actor_id: str) -> Block:
        if not can_write_chain(actor_id):
            raise PermissionError(f"رفض المعاملة الحساب {actor_id} غير مخول باعتماد تحديث جديد")

        rid = (record_id or "").strip()
        digest = (new_hash or "").strip()
        if not rid or not digest:
            raise ValueError("معرّف السجل والبصمة الجديدة مطلوبان")

        history = self.get_history(rid)
        if not history:
            raise ValueError(f"رفض المعاملة السجل {rid} غير مسجل مسبقًا قم بتسجيله أولًا")

        # Always append a new version so earlier entries remain verifiable.
        data = {
            "record_id": rid,
            "version": history[-1]["version"] + 1,
            "content_hash": digest,
            "approved_by": actor_id,
        }
        return self._append_block("UPDATE_RECORD", data)

    # Read-only queries (do not modify chain state)

    def get_history(self, record_id: str) -> list[dict]:
        rid = (record_id or "").strip()
        history: list[dict] = []
        for block in self.chain:
            if block.tx_type not in ("REGISTER_RECORD", "UPDATE_RECORD"):
                continue
            if block.data.get("record_id") != rid:
                continue
            history.append(
                {
                    "block_index": block.index,
                    "timestamp": block.timestamp,
                    "tx_type": block.tx_type,
                    "record_id": block.data["record_id"],
                    "version": int(block.data["version"]),
                    "content_hash": block.data["content_hash"],
                    "approved_by": block.data["approved_by"],
                }
            )
        history.sort(key=lambda item: item["version"])
        return history

    def get_version_entry(self, record_id: str, version: int) -> dict | None:
        for entry in self.get_history(record_id):
            if entry["version"] == int(version):
                return entry
        return None

    def list_record_ids(self) -> list[str]:
        return sorted(
            {
                block.data["record_id"]
                for block in self.chain
                if block.tx_type in ("REGISTER_RECORD", "UPDATE_RECORD") and block.data.get("record_id")
            }
        )

    def verify_record(
        self,
        record_id: str,
        onchain_version: int,
        local_hash: str,
        local_version: int | None = None,
    ) -> dict:
        entry = self.get_version_entry(record_id, onchain_version)
        if not entry:
            return {
                "status": "NOT_REGISTERED",
                "matched": False,
                "record_id": record_id,
                "onchain_version": int(onchain_version),
                "local_version": local_version,
                "local_hash": local_hash,
                "registered_hash": None,
                "message": f"السجل {record_id} أو الإصدار v{onchain_version} غير مسجل على السلسلة",
            }

        registered_hash = entry["content_hash"]
        if local_hash == registered_hash:
            return {
                "status": "MATCH",
                "matched": True,
                "record_id": record_id,
                "onchain_version": int(onchain_version),
                "local_version": local_version,
                "local_hash": local_hash,
                "registered_hash": registered_hash,
                "approved_by": entry["approved_by"],
                "block_index": entry["block_index"],
                "message": f"تطابق كامل للبصمة مع الإصدار المسجل v{onchain_version} الكتلة #{entry['block_index']}",
            }

        # Distinguish cross-version comparison from tampering on the same version.
        if local_version is not None and int(local_version) != int(onchain_version):
            return {
                "status": "VERSION_MISMATCH",
                "matched": False,
                "record_id": record_id,
                "onchain_version": int(onchain_version),
                "local_version": int(local_version),
                "local_hash": local_hash,
                "registered_hash": registered_hash,
                "approved_by": entry["approved_by"],
                "block_index": entry["block_index"],
                "message": (
                    f"عدم تطابق ناتج عن مقارنة نسختين مختلفتين ملف محلي v{local_version} مقابل "
                    f"إصدار مسجل v{onchain_version} المقارنة مع إصدار مختلف لا تكفي للحكم بوجود عبث"
                ),
            }

        return {
            "status": "MISMATCH",
            "matched": False,
            "record_id": record_id,
            "onchain_version": int(onchain_version),
            "local_version": local_version,
            "local_hash": local_hash,
            "registered_hash": registered_hash,
            "approved_by": entry["approved_by"],
            "block_index": entry["block_index"],
            "message": f"تحذير عبث البصمة المحلية لا تطابق البصمة المسجلة للإصدار v{onchain_version}",
        }

    def is_chain_valid(self) -> tuple[bool, dict]:
        return validate_chain(self.chain)

    def get_chain_data(self) -> list[dict]:
        return [block.to_dict() for block in self.chain]
