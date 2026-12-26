"""
AutoPredict LK - Flask backend.
Run from the 'backend' folder:  python app.py
"""

import logging
import os

from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

import models  # noqa: F401  (makes sure the database table is registered)
from config import INSTANCE_DIR, Config
from extensions import db
from routes.api import api_bp
from services.predictor_service import get_predictor


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    logging.basicConfig(level=logging.INFO)

    # Only the websites listed in CORS_ORIGINS may call the API from a browser
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    # Database: create the table the first time the app starts
    try:
        INSTANCE_DIR.mkdir(exist_ok=True)
    except OSError:
        pass  # read-only file system (for example on Vercel); the database then uses /tmp
    db.init_app(app)
    with app.app_context():
        try:
            db.create_all()
            app.logger.info("Database ready.")
        except Exception:
            app.logger.exception("Could not set up the database.")

    # Load the model ONCE, when the server starts
    try:
        app.extensions["predictor"] = get_predictor()
        app.logger.info("Model loaded successfully.")
    except Exception:
        app.logger.exception("Could not load the model.")
        app.extensions["predictor"] = None

    app.register_blueprint(api_bp)

    # ---- Friendly JSON errors (no file paths, no stack traces) ----
    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return jsonify(success=False, error=error.description), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.exception("Unexpected error")
        return jsonify(success=False, error="Something went wrong on the server."), 500

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port, debug=app.config["DEBUG"])