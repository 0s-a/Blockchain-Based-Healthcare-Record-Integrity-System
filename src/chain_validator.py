from __future__ import annotations

from src.block import GENESIS_PREVIOUS_HASH, Block


def validate_chain(chain: list[Block]) -> tuple[bool, dict]:
    if not chain:
        return False, {"failed_index": None, "reason": "السلسلة فارغة ولا تحتوي على كتلة التكوين"}

    genesis = chain[0]
    if genesis.index != 0 or genesis.previous_hash != GENESIS_PREVIOUS_HASH:
        return False, {"failed_index": 0, "reason": "كتلة التكوين Genesis غير صالحة"}
    if genesis.block_hash != genesis.compute_hash():
        return False, {"failed_index": 0, "reason": "بصمة كتلة التكوين Genesis لا تطابق محتواها"}

    for idx in range(1, len(chain)):
        current = chain[idx]
        previous = chain[idx - 1]
        if current.index != idx:
            return False, {"failed_index": idx, "reason": f"تسلسل رقم الكتلة غير صحيح عند #{idx}"}
        if current.block_hash != current.compute_hash():
            return False, {
                "failed_index": idx,
                "reason": f"تم التلاعب ببيانات الكتلة #{idx} البصمة المحسوبة لا تطابق البصمة المخزنة",
            }
        if current.previous_hash != previous.block_hash:
            return False, {
                "failed_index": idx,
                "reason": f"انكسار رابط السلسلة عند الكتلة #{idx} previous_hash لا يطابق block_hash للكتلة #{idx - 1}",
            }

    return True, {"blocks_checked": len(chain), "reason": "جميع الكتل وبصماتها وروابطها سليمة"}
