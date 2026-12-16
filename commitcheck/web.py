"""The Flask app. Settings come from environment variables."""

from __future__ import annotations

import os
from collections.abc import Mapping

from flask import Flask, jsonify, render_template, request
from flask.typing import ResponseReturnValue

from . import __version__
from .checker import DEFAULT_TYPES, Config, check, check_many

MAX_CHARS = 20000


def config_from_env(env: Mapping[str, str] | None = None) -> Config:
    """Build the rules from environment variables, or stop with a clear message."""
    source = os.environ if env is None else env
    raw = source.get("MAX_HEADER_LENGTH", "72")
    try:
        max_length = int(raw)
    except ValueError:
        raise ValueError(f"MAX_HEADER_LENGTH must be a whole number, got '{raw}'") from None
    if max_length < 10:
        raise ValueError(f"MAX_HEADER_LENGTH must be at least 10, got {max_length}")
    types = source.get("ALLOWED_TYPES", ",".join(DEFAULT_TYPES))
    return Config(
        allowed_types=tuple(t.strip().lower() for t in types.split(",") if t.strip()),
        max_length=max_length,
        require_scope=source.get("REQUIRE_SCOPE", "false").strip().lower() in ("1", "true", "yes"),
    )


def create_app(config: Config | None = None) -> Flask:
    cfg = config or config_from_env()
    app_name = os.environ.get("APP_NAME", "Commit Check")
    commit = os.environ.get("GIT_SHA", "dev")
    app = Flask(__name__)

    def read_text(key: str) -> tuple[str, str | None]:
        data = request.get_json(silent=True)
        value = data.get(key, "") if isinstance(data, dict) else ""
        if not isinstance(value, str):
            return "", f"{key} must be text"
        if len(value) > MAX_CHARS:
            return "", f"{key} is too long ({MAX_CHARS} characters at most)"
        return value, None

    @app.get("/")
    def index() -> str:
        return render_template(
            "index.html", app_name=app_name, max_len=cfg.max_length, commit=commit[:7]
        )

    @app.post("/api/check")
    def api_check() -> ResponseReturnValue:
        text, error = read_text("message")
        if error:
            return jsonify(error=error), 400
        return jsonify(check(text, cfg).to_dict())

    @app.post("/api/batch")
    def api_batch() -> ResponseReturnValue:
        text, error = read_text("messages")
        if error:
            return jsonify(error=error), 400
        return jsonify(check_many(text, cfg))

    @app.get("/config")
    def show_config() -> ResponseReturnValue:
        return jsonify(
            version=__version__,
            max_header_length=cfg.max_length,
            allowed_types=list(cfg.allowed_types),
            require_scope=cfg.require_scope,
        )

    @app.get("/health")
    def health() -> ResponseReturnValue:
        return jsonify(status="ok", version=__version__, commit=commit)

    return app
