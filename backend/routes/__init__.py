"""Blueprint registration helper."""

from routes.assistant_routes import assistant_bp
from routes.auth_routes import auth_bp
from routes.bid_routes import bid_bp
from routes.crm_routes import crm_bp
from routes.dashboard_routes import dashboard_bp
from routes.tender_routes import tender_bp


def register_blueprints(app):
    """Attach all API blueprints to the Flask application."""
    app.register_blueprint(auth_bp)
    app.register_blueprint(tender_bp)
    app.register_blueprint(bid_bp)
    app.register_blueprint(crm_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(assistant_bp)
