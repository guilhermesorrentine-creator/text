import os
# pyrefly: ignore [missing-import]
from flask import Flask, jsonify
from config import config
from app.database import init_db

def create_app():
    frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend'))
    app = Flask(__name__, static_folder=frontend_dir, static_url_path='')
    app.config.from_object(config)

    @app.route('/')
    def index():
        return app.send_static_file('landing.html')
    
    @app.route('/app')
    def dashboard():
        return app.send_static_file('index.html')

    
    # Initialization
    from app import models
    init_db(app)

    # Blueprints
    from app.blueprints.auth_routes import auth_bp
    from app.blueprints.whatsapp_webhook import whatsapp_bp
    from app.blueprints.painel_api import painel_bp
    from app.blueprints.stripe_api import stripe_bp
    from app.blueprints.plaid_api import plaid_bp
    from app.blueprints.integracoes_routes import integracoes_bp
    from app.blueprints.external_webhooks import webhooks_bp
    from app.blueprints.mercadopago_api import mercadopago_bp

    app.register_blueprint(auth_bp, url_prefix='/api/v1/auth')
    app.register_blueprint(whatsapp_bp, url_prefix='/webhook/whatsapp')
    app.register_blueprint(painel_bp, url_prefix='/api/v1')
    app.register_blueprint(stripe_bp, url_prefix='/api/v1/stripe')
    app.register_blueprint(plaid_bp, url_prefix='/api/v1/plaid')
    app.register_blueprint(integracoes_bp, url_prefix='/api/v1/integracoes')
    app.register_blueprint(webhooks_bp, url_prefix='/webhook/external')
    app.register_blueprint(mercadopago_bp, url_prefix='/api/v1/mercadopago')


    # Global Error Handlers
    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({"error": "Bad Request: " + str(e.description), "code": 400}), 400

    @app.errorhandler(401)
    def unauthorized(e):
        return jsonify({"error": "Unauthorized: " + str(e.description), "code": 401}), 401

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Not Found: " + str(e.description), "code": 404}), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return jsonify({"error": "Internal Server Error", "code": 500}), 500
        
    @app.errorhandler(Exception)
    def handle_exception(e):
        # Pass through HTTP errors
        if hasattr(e, 'code') and hasattr(e, 'description'):
            return jsonify({"error": str(e.description), "code": e.code}), e.code
        return jsonify({"error": str(e), "code": 500}), 500

    return app
