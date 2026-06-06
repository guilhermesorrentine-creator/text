# pyrefly: ignore [missing-import]
from flask import Blueprint, request, jsonify, g, abort
from app.services.bank_sync_service import BankSyncService
from app.blueprints.auth_middleware import require_api_key
import logging

plaid_bp = Blueprint('plaid', __name__)
logger = logging.getLogger(__name__)

@plaid_bp.route('/create-link-token', methods=['POST'])
@require_api_key
def create_link_token():
    try:
        link_token = BankSyncService.create_link_token(g.tenant_id)
        return jsonify({"link_token": link_token}), 200
    except Exception as e:
        logger.error(f"Error creating Plaid link token: {e}")
        if "client_id" in str(e) or "client_id must be" in str(e):
            return jsonify({"error": "Plaid não configurado. Atualize o .env com PLAID_CLIENT_ID e PLAID_SECRET."}), 400
        return jsonify({"error": str(e)}), 500

@plaid_bp.route('/exchange-token', methods=['POST'])
@require_api_key
def exchange_token():
    data = request.get_json()
    public_token = data.get('public_token')
    if not public_token:
        abort(400, description="public_token é obrigatório")
        
    try:
        BankSyncService.exchange_public_token(g.tenant_id, public_token)
        # Sincroniza logo em seguida
        BankSyncService.sync_transactions(g.tenant_id)
        return jsonify({"status": "success"}), 200
    except Exception as e:
        logger.error(f"Error exchanging Plaid token: {e}")
        return jsonify({"error": str(e)}), 500

@plaid_bp.route('/webhook', methods=['POST'])
def plaid_webhook():
    payload = request.get_json()
    if not payload:
        return jsonify({"error": "No payload"}), 400

    try:
        BankSyncService.handle_webhook(payload)
        return jsonify({"status": "success"}), 200
    except Exception as e:
        logger.error(f"Plaid Webhook error: {e}")
        return jsonify({"error": str(e)}), 400
