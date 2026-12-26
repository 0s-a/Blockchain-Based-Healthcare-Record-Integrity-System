from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from src.roles import can_read_offchain, can_write_chain

RECORD_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,40}$")
VERSION_FILE_PATTERN = re.compile(r"^([A-Za-z0-9_-]+)_v(\d+)\.json$")


def canonical_json(payload: dict) -> str:
    # Sort keys and strip extra whitespace so identical data always hashes the same.
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def compute_canonical_hash(payload: dict) -> str:
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def _validate_record_id(record_id: str) -> str:
    cleaned = (record_id or "").strip()
    if not RECORD_ID_PATTERN.match(cleaned):
        raise ValueError("معرّف السجل يجب أن يكون بين 3 و40 حرفًا أحرف إنجليزية أو أرقام أو شرطة")
    return cleaned


def _validate_version(version: int) -> int:
    if not isinstance(version, int) or version < 1:
        raise ValueError("رقم الإصدار يجب أن يكون عددًا صحيحًا أكبر من أو يساوي 1")
    return version


class OffChainStore:
    def __init__(self, base_dir: str | Path) -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _record_path(self, record_id: str, version: int) -> Path:
        safe_id = _validate_record_id(record_id)
        safe_ver = _validate_version(version)
        return self.base_dir / f"{safe_id}_v{safe_ver}.json"

    def save_record(self, record_id: str, version: int, payload: dict, actor_id: str) -> dict:
        if not can_write_chain(actor_id):
            raise PermissionError(f"مرفوض الحساب {actor_id} غير مخول بكتابة أو تعديل السجلات")
        if not isinstance(payload, dict) or not payload:
            raise ValueError("محتوى السجل يجب أن يكون غير فارغ")

        path = self._record_path(record_id, version)
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        return {
            "record_id": record_id.strip(),
            "version": version,
            "path": str(path),
            "filename": path.name,
            "content_hash": compute_canonical_hash(payload),
        }

    def read_record(self, record_id: str, version: int, actor_id: str) -> dict:
        # Enforce read permission at the store layer, not only in the UI.
        if not can_read_offchain(actor_id):
            raise PermissionError(
                f"رفض الوصول في طبقة المخزن Off-chain الحساب {actor_id} غير مصرح له بقراءة المحتوى الطبي"
            )

        path = self._record_path(record_id, version)
        if not path.exists():
            raise FileNotFoundError(f"لم يُعثر على الملف المحلي للسجل {record_id} الإصدار v{version}")

        return json.loads(path.read_text(encoding="utf-8"))

    def compute_local_hash(self, record_id: str, version: int) -> str:
        # Reads file internally just to return its SHA-256 digest without exposing content.
        path = self._record_path(record_id, version)
        if not path.exists():
            raise FileNotFoundError(f"لم يُعثر على الملف المحلي للسجل {record_id} الإصدار v{version}")
        payload = json.loads(path.read_text(encoding="utf-8"))
        return compute_canonical_hash(payload)

    def tamper_local_record(self, record_id: str, version: int, note_suffix: str = " [تعديل غير موثق]") -> dict:
        # Used only to simulate unauthorized local file edits during the T2 demo.
        path = self._record_path(record_id, version)
        if not path.exists():
            raise FileNotFoundError(f"لم يُعثر على الملف المحلي للسجل {record_id} الإصدار v{version}")

        payload = json.loads(path.read_text(encoding="utf-8"))
        original_hash = compute_canonical_hash(payload)
        payload["notes"] = str(payload.get("notes", "")) + note_suffix
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        return {
            "record_id": record_id.strip(),
            "version": version,
            "filename": path.name,
            "original_hash": original_hash,
            "tampered_hash": compute_canonical_hash(payload),
        }

    def list_local_versions(self, record_id: str | None = None) -> list[dict]:
        entries: list[dict] = []
        for path in sorted(self.base_dir.glob("*.json")):
            match = VERSION_FILE_PATTERN.match(path.name)
            if not match:
                continue
            rid, ver = match.group(1), int(match.group(2))
            if record_id and rid != record_id:
                continue
            entries.append({"record_id": rid, "version": ver, "filename": path.name})
        entries.sort(key=lambda item: (item["record_id"], item["version"]))
        return entries

    def clear_store(self) -> None:
        for path in self.base_dir.glob("*.json"):
            path.unlink(missing_ok=True)
