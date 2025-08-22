"""
Echo-CRM Application Package
Main Flask application factory and initialization
"""

from flask import Flask
from flask_cors import CORS
from app.config import get_config

def create_app(config_name=None):
    """Create and configure Flask application"""
    app = Flask(__name__)
    
    # Load configuration
    config = get_config(config_name)
    app.config.from_object(config)
    
    # Initialize configuration
    config.init_app(app)
    
    # Initialize CORS if enabled
    if config.ENABLE_CORS:
        CORS(app, origins=config.CORS_ORIGINS)
    
    # Initialize database
    from app.models import db
    db.init_app(app)
    
    return app
