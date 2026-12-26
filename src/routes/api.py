from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request, session

from src.roles import list_actors

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _services():
    return current_app.extensions["offchain_store"], current_app.extensions["blockchain"]


def _parse_record_payload(body: dict) -> tuple[str, str, dict]:
    actor_id = str(body.get("actor_id") or session.get("actor_id") or "").strip()
    record_id = str(body.get("record_id", "")).strip()
    payload = {
        "record_id": record_id,
        "diagnosis": str(body.get("diagnosis", "")).strip(),
        "prescription": str(body.get("prescription", "")).strip(),
        "notes": str(body.get("notes", "")).strip(),
    }
    return actor_id, record_id, payload


@api_bp.route("/state", methods=["GET"])
def api_state():
    store, chain = _services()
    valid, info = chain.is_chain_valid()
    record_ids = chain.list_record_ids()
    local_versions = store.list_local_versions()
    return jsonify(
        {
            "actors": list_actors(),
            "current_actor_id": session.get("actor_id"),
            "chain_valid": valid,
            "chain_info": info,
            "chain": chain.get_chain_data(),
            "record_ids": record_ids,
            "local_versions": local_versions,
            "stats": {
                "blocks": len(chain.chain),
                "records": len(record_ids),
                "local_files": len(local_versions),
            },
        }
    )


@api_bp.route("/records/register", methods=["POST"])
def api_register():
    store, chain = _services()
    actor_id, record_id, payload = _parse_record_payload(request.get_json(force=True, silent=True) or {})
    try:
        if not payload["diagnosis"]:
            raise ValueError("حقل التشخيص التجريبي مطلوب")
        # Check before writing off-chain so a rejected tx leaves no orphan file.
        if chain.get_history(record_id):
            raise ValueError(
                f"رفض المعاملة السجل {record_id} مسجل مسبقًا استخدم زر اعتماد تحديث لإضافة إصدار جديد"
            )
        saved = store.save_record(record_id, 1, payload, actor_id)
        block = chain.register_record(record_id, saved["content_hash"], actor_id)
        return jsonify(
            {
                "ok": True,
                "message": f"تم تسجيل السجل {record_id} بالإصدار v1 بنجاح الكتلة #{block.index}",
                "saved": saved,
                "block": block.to_dict(),
            }
        )
    except (PermissionError, ValueError) as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@api_bp.route("/records/update", methods=["POST"])
def api_update():
    store, chain = _services()
    actor_id, record_id, payload = _parse_record_payload(request.get_json(force=True, silent=True) or {})
    try:
        if not payload["diagnosis"]:
            raise ValueError("حقل التشخيص التجريبي مطلوب للتحديث")
        history = chain.get_history(record_id)
        if not history:
            raise ValueError(f"رفض المعاملة السجل {record_id} غير مسجل مسبقًا")
        next_version = history[-1]["version"] + 1
        saved = store.save_record(record_id, next_version, payload, actor_id)
        block = chain.update_record(record_id, saved["content_hash"], actor_id)
        return jsonify(
            {
                "ok": True,
                "message": (
                    f"تم اعتماد الإصدار الجديد v{next_version} للسجل {record_id} "
                    f"مع حفظ الإصدارات السابقة الكتلة #{block.index}"
                ),
                "saved": saved,
                "block": block.to_dict(),
            }
        )
    except (PermissionError, ValueError) as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@api_bp.route("/records/<record_id>/history", methods=["GET"])
def api_history(record_id: str):
    _, chain = _services()
    return jsonify({"ok": True, "record_id": record_id, "history": chain.get_history(record_id)})


@api_bp.route("/records/read", methods=["POST"])
def api_read():
    store, _ = _services()
    body = request.get_json(force=True, silent=True) or {}
    actor_id = str(body.get("actor_id") or session.get("actor_id") or "").strip()
    record_id = str(body.get("record_id", "")).strip()
    try:
        version = int(body.get("version", 1))
        content = store.read_record(record_id, version, actor_id)
        return jsonify({"ok": True, "record_id": record_id, "version": version, "content": content})
    except (PermissionError, FileNotFoundError, ValueError) as exc:
        return jsonify({"ok": False, "error": str(exc)}), 403


@api_bp.route("/records/verify", methods=["POST"])
def api_verify():
    store, chain = _services()
    body = request.get_json(force=True, silent=True) or {}
    record_id = str(body.get("record_id", "")).strip()
    try:
        onchain_version = int(body.get("onchain_version", 1))
        local_version = int(body.get("local_version", onchain_version))
        # Return NOT_REGISTERED cleanly even when no local file exists (T6).
        if not chain.get_version_entry(record_id, onchain_version):
            result = chain.verify_record(record_id, onchain_version, local_hash="—", local_version=local_version)
            return jsonify({"ok": True, "result": result})

        local_hash = store.compute_local_hash(record_id, local_version)
        result = chain.verify_record(record_id, onchain_version, local_hash, local_version=local_version)
        return jsonify({"ok": True, "result": result})
    except (FileNotFoundError, ValueError) as exc:
        return jsonify({"ok": False, "error": str(exc)}), 404


@api_bp.route("/records/tamper", methods=["POST"])
def api_tamper():
    store, _ = _services()
    body = request.get_json(force=True, silent=True) or {}
    record_id = str(body.get("record_id", "")).strip()
    try:
        version = int(body.get("version", 1))
        info = store.tamper_local_record(record_id, version)
        return jsonify(
            {
                "ok": True,
                "message": f"تم تعديل الملف المحلي {info['filename']} دون اعتماد إصدار جديد محاكاة عبث T2",
                "info": info,
            }
        )
    except (FileNotFoundError, ValueError) as exc:
        return jsonify({"ok": False, "error": str(exc)}), 404


@api_bp.route("/chain/validate", methods=["GET"])
def api_validate_chain():
    _, chain = _services()
    valid, info = chain.is_chain_valid()
    return jsonify({"ok": True, "chain_valid": valid, "info": info})


@api_bp.route("/chain/tamper", methods=["POST"])
def api_tamper_chain():
    _, chain = _services()
    if len(chain.chain) < 2:
        return jsonify({"ok": False, "error": "أضف سجلًا واحدًا على الأقل الكتلة #1 لتجربة العبث بسلسلة الكتل"}), 400
    # Mutate in memory only so restarting the server does not corrupt the saved ledger.
    chain.chain[1].data["content_hash"] = "0" * 63 + "f"
    valid, info = chain.is_chain_valid()
    return jsonify(
        {
            "ok": True,
            "message": "تم تعديل محتوى الكتلة #1 داخل الذاكرة لمحاكاة عبث T9 دون المساس ببصمة block_hash",
            "chain_valid": valid,
            "info": info,
            "chain": chain.get_chain_data(),
        }
    )


@api_bp.route("/demo/seed", methods=["POST"])
def api_seed_demo():
    store, chain = _services()
    if chain.get_history("REC-001"):
        return jsonify({"ok": False, "error": "السجل REC-001 موجود بالفعل أعد تهيئة العرض أولًا إذا أردت البدء من جديد"}), 400
    v1 = {
        "record_id": "REC-001",
        "diagnosis": "فحص دوري تجريبي سليم",
        "prescription": "فيتامين د مصطنع",
        "notes": "بيانات طبية مصطنعة للعرض",
    }
    v2 = {
        "record_id": "REC-001",
        "diagnosis": "متابعة دورية تجريبية تحديث معتمد",
        "prescription": "فيتامين د وراحة مصطنع",
        "notes": "تحديث مشروع بإصدار ثانٍ",
    }
    s1 = store.save_record("REC-001", 1, v1, "HOSP_AUTH_01")
    chain.register_record("REC-001", s1["content_hash"], "HOSP_AUTH_01")
    s2 = store.save_record("REC-001", 2, v2, "HOSP_AUTH_01")
    chain.update_record("REC-001", s2["content_hash"], "HOSP_AUTH_01")
    return jsonify({"ok": True, "message": "تم إنشاء بيانات عرض تجريبية REC-001 بالإصدارين v1 و v2"})


@api_bp.route("/demo/reset", methods=["POST"])
def api_reset_demo():
    store, chain = _services()
    store.clear_store()
    chain.reset_chain()
    return jsonify({"ok": True, "message": "تمت إعادة تهيئة العرض إلى كتلة التكوين Block #0 فقط"})
