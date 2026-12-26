from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.blockchain import HealthcareBlockchain
from src.offchain_store import OffChainStore, compute_canonical_hash


class TestHealthcareIntegritySystem(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        root = Path(self.tmp_dir.name)
        self.store = OffChainStore(root / "offchain")
        self.chain = HealthcareBlockchain(root / "blockchain.json")
        self.record_v1 = {
            "record_id": "REC-001",
            "diagnosis": "فحص دوري تجريبي - سليم",
            "prescription": "فيتامين د (مصطنع)",
            "notes": "بيانات طبية مصطنعة للعرض",
        }
        self.record_v2 = {
            "record_id": "REC-001",
            "diagnosis": "متابعة دورية تجريبية - تحديث معتمد",
            "prescription": "فيتامين د + راحة (مصطنع)",
            "notes": "تحديث مشروع بإصدار ثانٍ",
        }

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_T1_original_content_matches_same_version(self) -> None:
        saved = self.store.save_record("REC-001", 1, self.record_v1, "HOSP_AUTH_01")
        self.chain.register_record("REC-001", saved["content_hash"], "HOSP_AUTH_01")

        local_hash = self.store.compute_local_hash("REC-001", 1)
        result = self.chain.verify_record("REC-001", 1, local_hash, local_version=1)
        self.assertEqual(result["status"], "MATCH")
        self.assertTrue(result["matched"])

    def test_T2_tampered_local_content_fails_verification(self) -> None:
        saved = self.store.save_record("REC-001", 1, self.record_v1, "HOSP_AUTH_01")
        self.chain.register_record("REC-001", saved["content_hash"], "HOSP_AUTH_01")

        self.store.tamper_local_record("REC-001", 1)
        tampered_hash = self.store.compute_local_hash("REC-001", 1)
        result = self.chain.verify_record("REC-001", 1, tampered_hash, local_version=1)

        self.assertEqual(result["status"], "MISMATCH")
        self.assertFalse(result["matched"])
        # Original on-chain hash must stay unchanged.
        entry = self.chain.get_version_entry("REC-001", 1)
        self.assertEqual(entry["content_hash"], saved["content_hash"])

    def test_T3_authorized_update_creates_v2_and_preserves_v1(self) -> None:
        saved_v1 = self.store.save_record("REC-001", 1, self.record_v1, "HOSP_AUTH_01")
        self.chain.register_record("REC-001", saved_v1["content_hash"], "HOSP_AUTH_01")

        saved_v2 = self.store.save_record("REC-001", 2, self.record_v2, "HOSP_AUTH_01")
        self.chain.update_record("REC-001", saved_v2["content_hash"], "HOSP_AUTH_01")

        history = self.chain.get_history("REC-001")
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["version"], 1)
        self.assertEqual(history[0]["content_hash"], saved_v1["content_hash"])
        self.assertEqual(history[1]["version"], 2)
        self.assertEqual(history[1]["content_hash"], saved_v2["content_hash"])

    def test_T4_unauthorized_update_is_rejected_and_state_unchanged(self) -> None:
        saved_v1 = self.store.save_record("REC-001", 1, self.record_v1, "HOSP_AUTH_01")
        self.chain.register_record("REC-001", saved_v1["content_hash"], "HOSP_AUTH_01")

        fake_hash = compute_canonical_hash(self.record_v2)
        with self.assertRaises(PermissionError):
            self.chain.update_record("REC-001", fake_hash, "UNAUTH_USER")
        with self.assertRaises(PermissionError):
            self.chain.update_record("REC-001", fake_hash, "AUDITOR_01")

        self.assertEqual(len(self.chain.get_history("REC-001")), 1)
        self.assertEqual(len(self.chain.chain), 2)

    def test_T5_comparing_different_versions_reports_version_mismatch(self) -> None:
        saved_v1 = self.store.save_record("REC-001", 1, self.record_v1, "HOSP_AUTH_01")
        self.chain.register_record("REC-001", saved_v1["content_hash"], "HOSP_AUTH_01")
        saved_v2 = self.store.save_record("REC-001", 2, self.record_v2, "HOSP_AUTH_01")
        self.chain.update_record("REC-001", saved_v2["content_hash"], "HOSP_AUTH_01")

        local_v1_hash = self.store.compute_local_hash("REC-001", 1)
        result = self.chain.verify_record("REC-001", 2, local_v1_hash, local_version=1)
        self.assertEqual(result["status"], "VERSION_MISMATCH")
        self.assertFalse(result["matched"])

    def test_T6_unregistered_record_returns_not_registered(self) -> None:
        result = self.chain.verify_record("REC-999", 1, "a" * 64, local_version=1)
        self.assertEqual(result["status"], "NOT_REGISTERED")
        self.assertFalse(result["matched"])

    def test_T7_offchain_read_access_control(self) -> None:
        self.store.save_record("REC-001", 1, self.record_v1, "HOSP_AUTH_01")

        data = self.store.read_record("REC-001", 1, "AUDITOR_01")
        self.assertEqual(data["diagnosis"], self.record_v1["diagnosis"])

        with self.assertRaises(PermissionError):
            self.store.read_record("REC-001", 1, "UNAUTH_USER")

    def test_T8_duplicate_registration_is_rejected(self) -> None:
        saved_v1 = self.store.save_record("REC-001", 1, self.record_v1, "HOSP_AUTH_01")
        self.chain.register_record("REC-001", saved_v1["content_hash"], "HOSP_AUTH_01")

        with self.assertRaises(ValueError):
            self.chain.register_record("REC-001", saved_v1["content_hash"], "HOSP_AUTH_01")
        self.assertEqual(len(self.chain.get_history("REC-001")), 1)

    def test_T9_chain_integrity_detects_tampering_with_previous_block(self) -> None:
        saved_v1 = self.store.save_record("REC-001", 1, self.record_v1, "HOSP_AUTH_01")
        self.chain.register_record("REC-001", saved_v1["content_hash"], "HOSP_AUTH_01")
        saved_v2 = self.store.save_record("REC-001", 2, self.record_v2, "HOSP_AUTH_01")
        self.chain.update_record("REC-001", saved_v2["content_hash"], "HOSP_AUTH_01")

        valid_before, _ = self.chain.is_chain_valid()
        self.assertTrue(valid_before)

        self.chain.chain[1].data["content_hash"] = "f" * 64
        valid_after, info = self.chain.is_chain_valid()
        self.assertFalse(valid_after)
        self.assertEqual(info["failed_index"], 1)

    def test_canonical_hash_is_independent_of_key_order(self) -> None:
        a = {"diagnosis": "سليم", "notes": "اختبار", "record_id": "REC-002"}
        b = {"record_id": "REC-002", "notes": "اختبار", "diagnosis": "سليم"}
        self.assertEqual(compute_canonical_hash(a), compute_canonical_hash(b))


if __name__ == "__main__":
    unittest.main()
