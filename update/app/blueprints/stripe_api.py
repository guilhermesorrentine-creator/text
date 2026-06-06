# pyrefly: ignore [missing-import]
from flask import Blueprint, request, jsonify, g, abort
from app.services.stripe_service import StripeService
from app.blueprints.auth_middleware import require_api_key
import logging

stripe_bp = Blueprint('stripe', __name__)
logger = logging.getLogger(__name__)

@stripe_bp.route('/connect', methods=['GET'])
@require_api_key
def connect_stripe():
    try:
        url = StripeService.create_connect_onboarding_link(g.tenant_id)
        return jsonify({"url": url}), 200
    except Exception as e:
        logger.error(f"Error creating Stripe Connect link: {e}")
        if "Invalid API Key" in str(e) or "sk_test_" in str(e):
            return jsonify({"error": "Stripe não configurado. Atualize o .env."}), 400
        return jsonify({"error": str(e)}), 500

@stripe_bp.route('/checkout', methods=['POST'])
@require_api_key
def checkout_subscription():
    data = request.get_json()
    price_id = data.get('price_id')
    if not price_id:
        abort(400, description="price_id é obrigatório")
        
    try:
        url = StripeService.create_checkout_session(g.tenant_id, price_id)
        return jsonify({"url": url}), 200
    except Exception as e:
        logger.error(f"Error creating Stripe Checkout session: {e}")
        if "Invalid API Key" in str(e) or "sk_test_" in str(e):
            return jsonify({"error": "Stripe não configurado. Atualize o .env."}), 400
        return jsonify({"error": str(e)}), 500

@stripe_bp.route('/portal', methods=['POST'])
@require_api_key
def billing_portal():
    try:
        url = StripeService.create_customer_portal_session(g.tenant_id)
        return jsonify({"url": url}), 200
    except Exception as e:
        logger.error(f"Error creating Stripe Customer Portal session: {e}")
        return jsonify({"error": str(e)}), 500

@stripe_bp.route('/webhook', methods=['POST'])
def stripe_webhook():
    payload = request.get_data()
    sig_header = request.headers.get('Stripe-Signature')
    
    if not sig_header:
        # In development, you might not pass a signature
        import os
        if os.environ.get('STRIPE_WEBHOOK_SECRET'):
            return jsonify({"error": "Missing signature"}), 400

    try:
        StripeService.handle_webhook_event(payload, sig_header)
        return jsonify({"status": "success"}), 200
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return jsonify({"error": str(e)}), 400
