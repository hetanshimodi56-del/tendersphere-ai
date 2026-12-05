"""Flask application entry point for TenderSphere AI."""

import os
from pathlib import Path
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from config import Config
from extensions import db, migrate
import models  # noqa: F401 - ensure SQLAlchemy registers all models
from routes import register_blueprints


def create_app(config_class=Config):
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["BACKUP_FOLDER"], exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
    )

    register_blueprints(app)

    frontend_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
    if frontend_dist.is_dir():
        @app.get("/", defaults={"path": ""})
        @app.get("/<path:path>")
        def serve_spa(path: str):
            if path.startswith("api/") or path == "api":
                return jsonify({"error": "Resource not found."}), 404
            target = frontend_dist / path
            if path and target.is_file():
                max_age = 31536000 if path.startswith("assets/") else 300
                return send_from_directory(frontend_dist, path, max_age=max_age)
            return send_from_directory(frontend_dist, "index.html", max_age=0)

    @app.after_request
    def apply_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    @app.errorhandler(404)
    def not_found(_err):
        return jsonify({"error": "Resource not found."}), 404

    @app.errorhandler(413)
    def payload_too_large(_err):
        return jsonify({"error": "Uploaded file exceeds maximum allowed size."}), 413

    with app.app_context():
        db.create_all()

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "1") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
