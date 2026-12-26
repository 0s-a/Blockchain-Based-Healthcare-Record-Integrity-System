from __future__ import annotations

from functools import wraps

from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for

from src.roles import get_actor, list_actors

auth_bp = Blueprint("auth", __name__)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        actor_id = session.get("actor_id")
        if not actor_id or not get_actor(actor_id):
            return redirect(url_for("auth.login_page"))
        return view(*args, **kwargs)

    return wrapped


@auth_bp.route("/login", methods=["GET", "POST"])
def login_page():
    error = None
    if request.method == "POST":
        actor_id = str(request.form.get("actor_id", "")).strip()
        if get_actor(actor_id):
            session["actor_id"] = actor_id
            return redirect(url_for("pages.home"))
        error = "معرّف الحساب غير صالح استخدم أحد الحسابات التجريبية الثلاثة أدناه"
    return render_template("login.html", actors=list_actors(), error=error)


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    session.pop("actor_id", None)
    return redirect(url_for("auth.login_page"))


@auth_bp.route("/api/session/switch", methods=["POST"])
def api_switch_session():
    body = request.get_json(force=True, silent=True) or {}
    actor_id = str(body.get("actor_id", "")).strip()
    if not get_actor(actor_id):
        return jsonify({"ok": False, "error": "الحساب غير موجود"}), 400
    session["actor_id"] = actor_id
    return jsonify({"ok": True, "actor_id": actor_id})
