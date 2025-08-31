import os
import logging
from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.DEBUG)

def create_app():
    app = Flask(__name__)
    app.secret_key = os.environ.get("SESSION_SECRET", "bilge-wellness-tracker-secret-key")
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

    # Configure the database
    database_url = os.environ.get("DATABASE_URL", "sqlite:///bilge_wellness.db")
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_recycle": 300,
        "pool_pre_ping": True,
    }
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Initialize extensions
    from extensions import db
    db.init_app(app)

    # Register blueprints and create tables WITHIN app context
    with app.app_context():
        # Import models here to ensure they're registered after db is initialized
        # This prevents the "already has a primary mapper" error
        from models import ActivitySession, DailySummary, WellnessNotification, UserSettings
        
        # Create all tables
        db.create_all()
        
        # Register routes
        from routes import routes
        app.register_blueprint(routes)

    return app