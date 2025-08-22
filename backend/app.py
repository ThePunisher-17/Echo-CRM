#!/usr/bin/env python3
"""
Echo-CRM Flask Application
AI-driven call center and CRM system with Twilio integration
"""

import os
import logging
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from app.config import get_config
from app.services import (
    get_ollama_client, 
    get_agent_orchestrator,
    get_redis_client,
    get_session_manager,
    get_message_queue
)

# Initialize extensions
db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()

def create_app(config_name=None):
    """Create and configure Flask application"""
    
    app = Flask(__name__)
    
    # Load configuration
    config = get_config(config_name)
    app.config.from_object(config)
    
    # Initialize configuration validation
    config.validate_config()
    config.init_app(app)
    
    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    
    # Configure CORS
    if app.config.get('ENABLE_CORS', True):
        CORS(app, origins=app.config.get('CORS_ORIGINS', ['*']))
    
    # Configure logging
    setup_logging(app)
    
    # Initialize services
    initialize_services(app)
    
    # Register blueprints
    register_blueprints(app)
    
    # Register error handlers
    register_error_handlers(app)
    
    # Health check endpoint
    @app.route('/health')
    def health_check():
        """Application health check"""
        try:
            # Check database connection
            from sqlalchemy import text
            db.session.execute(text('SELECT 1'))
            
            # Check Redis connection  
            redis_client = get_redis_client()
            redis_client.ping()
            
            # Check Ollama connection
            ollama_client = get_ollama_client()
            ollama_status = ollama_client._test_connection()
            
            return jsonify({
                'status': 'healthy',
                'services': {
                    'database': 'up',
                    'redis': 'up',
                    'ollama': 'up' if ollama_status else 'down'
                },
                'version': '1.0.0'
            }), 200
            
        except Exception as e:
            app.logger.error(f"Health check failed: {e}")
            return jsonify({
                'status': 'unhealthy',
                'error': str(e)
            }), 503
    
    return app


def setup_logging(app):
    """Configure application logging"""
    
    log_level = getattr(logging, app.config.get('LOG_LEVEL', 'INFO').upper())
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Configure file handler
    if app.config.get('LOG_FILE'):
        file_handler = logging.FileHandler(app.config['LOG_FILE'])
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        app.logger.addHandler(file_handler)
    
    # Configure console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    app.logger.addHandler(console_handler)
    
    app.logger.setLevel(log_level)
    app.logger.info("Echo-CRM application starting...")


def initialize_services(app):
    """Initialize core services"""
    
    with app.app_context():
        try:
            # Initialize Redis client
            redis_client = get_redis_client()
            app.logger.info("✅ Redis client initialized")
            
            # Initialize session manager
            session_manager = get_session_manager(redis_client)
            app.logger.info("✅ Session manager initialized")
            
            # Initialize message queue
            message_queue = get_message_queue()
            app.logger.info("✅ Message queue initialized")
            
            # Initialize Ollama client
            ollama_client = get_ollama_client()
            app.logger.info("✅ Ollama client initialized")
            
            # Initialize agent orchestrator
            orchestrator = get_agent_orchestrator(
                ollama_client=ollama_client,
                redis_client=redis_client,
                session_manager=session_manager,
                message_queue=message_queue
            )
            app.logger.info("✅ Agent orchestrator initialized")
            
            # Store service references for easy access
            app.redis_client = redis_client
            app.session_manager = session_manager
            app.message_queue = message_queue
            app.ollama_client = ollama_client
            app.orchestrator = orchestrator
            
        except Exception as e:
            app.logger.error(f"❌ Service initialization failed: {e}")
            raise


def register_blueprints(app):
    """Register Flask blueprints"""
    
    # Import blueprints
    from app.routes.api import api_bp
    from app.routes.twilio_webhooks import twilio_bp
    from app.routes.admin import admin_bp
    from app.routes.auth import auth_bp
    
    # Register with API prefix
    api_prefix = app.config.get('API_PREFIX', '/api/v1')
    
    app.register_blueprint(auth_bp, url_prefix=f'{api_prefix}/auth')
    app.register_blueprint(api_bp, url_prefix=f'{api_prefix}')
    app.register_blueprint(twilio_bp, url_prefix='/webhooks/twilio')
    app.register_blueprint(admin_bp, url_prefix=f'{api_prefix}/admin')
    
    app.logger.info("✅ Blueprints registered")


def register_error_handlers(app):
    """Register global error handlers"""
    
    @app.errorhandler(404)
    def not_found_error(error):
        return jsonify({
            'error': 'Not found',
            'message': 'The requested resource was not found'
        }), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        app.logger.error(f"Internal server error: {error}")
        return jsonify({
            'error': 'Internal server error',
            'message': 'An unexpected error occurred'
        }), 500
    
    @app.errorhandler(400)
    def bad_request_error(error):
        return jsonify({
            'error': 'Bad request',
            'message': 'The request could not be understood'
        }), 400
    
    @app.errorhandler(403)
    def forbidden_error(error):
        return jsonify({
            'error': 'Forbidden',
            'message': 'You do not have permission to access this resource'
        }), 403
    
    @app.errorhandler(401)
    def unauthorized_error(error):
        return jsonify({
            'error': 'Unauthorized',
            'message': 'Authentication required'
        }), 401


# Create application instance
app = create_app()

if __name__ == '__main__':
    app.run(
        host=app.config.get('FLASK_HOST', '0.0.0.0'),
        port=app.config.get('FLASK_PORT', 5001),
        debug=app.config.get('FLASK_DEBUG', True)
    )
