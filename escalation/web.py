"""The dashboard."""

from flask import Flask, render_template

from .store import Store


def create_app(store: Store) -> Flask:
    app = Flask(__name__)

    @app.get("/")
    def dashboard():
        return render_template(
            "dashboard.html", stats=store.stats(), log=store.recent_log()
        )

    return app
