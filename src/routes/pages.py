from __future__ import annotations

from flask import Blueprint, render_template, session

from src.roles import get_actor, list_actors
from src.routes.auth import login_required

pages_bp = Blueprint("pages", __name__)


def _page_context(active_page: str) -> dict:
    return {
        "actors": list_actors(),
        "current_actor": get_actor(session.get("actor_id", "")),
        "active_page": active_page,
    }


@pages_bp.route("/")
@login_required
def home():
    return render_template("home.html", **_page_context("home"))


@pages_bp.route("/records")
@login_required
def records_page():
    return render_template("records.html", **_page_context("records"))


@pages_bp.route("/verify")
@login_required
def verify_page():
    return render_template("verify.html", **_page_context("verify"))


@pages_bp.route("/history")
@login_required
def history_page():
    return render_template("history.html", **_page_context("history"))


@pages_bp.route("/explorer")
@login_required
def explorer_page():
    return render_template("explorer.html", **_page_context("explorer"))
