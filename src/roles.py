from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Actor:
    actor_id: str
    display_name: str
    role_label: str
    can_write_chain: bool
    can_read_offchain: bool


# Fixed demo accounts for the local presentation environment
ACTORS: dict[str, Actor] = {
    "HOSP_AUTH_01": Actor(
        actor_id="HOSP_AUTH_01",
        display_name="جهة صحية مخولة HOSP_AUTH_01",
        role_label="تسجيل السجلات واعتماد الإصدارات وقراءة المحتوى",
        can_write_chain=True,
        can_read_offchain=True,
    ),
    "AUDITOR_01": Actor(
        actor_id="AUDITOR_01",
        display_name="مدقق وطبيب مصرح له AUDITOR_01",
        role_label="قراءة المحتوى والتحقق من البصمة فقط",
        can_write_chain=False,
        can_read_offchain=True,
    ),
    "UNAUTH_USER": Actor(
        actor_id="UNAUTH_USER",
        display_name="حساب غير مخول UNAUTH_USER",
        role_label="بدون صلاحيات كتابة أو قراءة",
        can_write_chain=False,
        can_read_offchain=False,
    ),
}


def get_actor(actor_id: str) -> Actor | None:
    return ACTORS.get(actor_id)


def can_write_chain(actor_id: str) -> bool:
    actor = get_actor(actor_id)
    return bool(actor and actor.can_write_chain)


def can_read_offchain(actor_id: str) -> bool:
    actor = get_actor(actor_id)
    return bool(actor and actor.can_read_offchain)


def list_actors() -> list[dict]:
    return [
        {
            "actor_id": a.actor_id,
            "display_name": a.display_name,
            "role_label": a.role_label,
            "can_write_chain": a.can_write_chain,
            "can_read_offchain": a.can_read_offchain,
        }
        for a in ACTORS.values()
    ]
