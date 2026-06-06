import logging
from flask import Blueprint, request, jsonify, g, abort
from app.services.mercadopago_service import MercadoPagoService
from app.blueprints.auth_middleware import require_api_key

mercadopago_bp = Blueprint('mercadopago', __name__)
logger = logging.getLogger(__name__)

@mercadopago_bp.route('/checkout', methods=['POST'])
@require_api_key
def checkout_mercadopago():
    """Gera a preferência de pagamento Pix/Cartão do Mercado Pago para o lojista."""
    data = request.get_json(silent=True) or {}
    plan_name = data.get("plan_name", "TextStock Pro")
    amount = data.get("amount", 99.00)
    
    try:
        url = MercadoPagoService.create_checkout_preference(g.tenant_id, plan_name, amount)
        return jsonify({"url": url}), 200
    except Exception as e:
        logger.error(f"Erro ao gerar link de pagamento Mercado Pago para tenant {g.tenant_id}: {e}")
        return jsonify({"error": str(e)}), 500

@mercadopago_bp.route('/webhook', methods=['POST'])
def mercadopago_webhook():
    """Recebe notificações instantâneas de liquidação de faturamento do Mercado Pago."""
    data_id = request.args.get("data.id")
    topic = request.args.get("type")
    
    # Fallback se a notificação vier estruturada dentro do JSON do body
    if not data_id or not topic:
        body = request.get_json(silent=True) or {}
        if body.get("data"):
            data_id = body["data"].get("id")
            topic = body.get("type")
            
    if not data_id or not topic:
        # Retorna 200 para confirmar o recebimento e evitar loops de reenvio da Stripe/Mercado Pago
        return jsonify({"status": "ignored", "reason": "Missing data ID or topic type"}), 200

    try:
        success = MercadoPagoService.handle_webhook_event(data_id, topic)
        if success:
            return jsonify({"status": "success", "message": "Faturamento processado e assinatura ativada!"}), 200
        return jsonify({"status": "received", "message": "Notificação processada com sucesso"}), 200
    except Exception as e:
        logger.error(f"Erro no processamento do webhook do Mercado Pago: {e}")
        return jsonify({"error": str(e)}), 500
