import time

from flask import Flask, g

from . import state
from .routes import bp


def create_app():
    app = Flask(__name__)
    app.register_blueprint(bp)

    @app.before_request
    def _start_timer():
        g.start_time = time.perf_counter()

    @app.after_request
    def _record_latency(response):
        if hasattr(g, "start_time"):
            state.record_latency(time.perf_counter() - g.start_time)
        return response

    return app
