"""EduLead application factory."""
import os

from flask import Flask

from . import db, routes


def create_app(config=None):
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-change-me"),
        DATABASE=os.path.join(app.instance_path, "edulead.db"),
    )
    if config:
        app.config.update(config)
    os.makedirs(app.instance_path, exist_ok=True)
    app.teardown_appcontext(db.close_db)
    app.register_blueprint(routes.bp)
    with app.app_context():
        db.init_db()
    return app
