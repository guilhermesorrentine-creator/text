import os

def update_backend_files():
    print("Iniciando a atualizacao e sincronizacao dos arquivos do backend...")

    # 1. Escrever app/__init__.py
    init_path = 'app/__init__.py'
    init_code = '''import os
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
'''
    os.makedirs(os.path.dirname(init_path), exist_ok=True)
    with open(init_path, 'w', encoding='utf-8') as f:
        f.write(init_code)
    print("[SUCCESS] app/__init__.py atualizado!")

    # 2. Escrever app/blueprints/painel_api.py
    painel_path = 'app/blueprints/painel_api.py'
    painel_code = '''# pyrefly: ignore [missing-import]
from flask import Blueprint, request, jsonify, g, abort
from app.database import db
from app.models import Tenant, Product, Transaction, BankTransaction
from app.blueprints.auth_middleware import require_api_key
import datetime

painel_bp = Blueprint('painel', __name__)

@painel_bp.route('/estoque', methods=['GET'])
@require_api_key
def get_estoque():
    try:
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 20))
    except ValueError:
        abort(400, description="Parâmetros de paginação inválidos")
        
    pagination = Product.query.filter_by(tenant_id=g.tenant_id).paginate(page=page, per_page=limit, error_out=False)
    produtos = []
    
    for p in pagination.items:
        produtos.append({
            "_id": str(p.id),
            "tenant_id": str(p.tenant_id),
            "nome": p.name,
            "sku": p.sku,
            "quantidade": p.quantity,
            "preco_custo": p.cost_price,
            "preco_venda": p.selling_price
        })
        
    return jsonify({
        "data": produtos,
        "page": page,
        "limit": limit,
        "total": pagination.total
    }), 200

@painel_bp.route('/produtos', methods=['POST'])
@require_api_key
def criar_produto():
    data = request.get_json()
    
    required_fields = ['nome', 'sku', 'quantidade', 'preco_custo', 'preco_venda']
    for field in required_fields:
        if field not in data:
            abort(400, description=f"Campo obrigatório faltando: {field}")
            
    if Product.query.filter_by(tenant_id=g.tenant_id, sku=data['sku']).first():
        abort(400, description="Já existe um produto com este SKU neste tenant")
        
    produto = Product(
        tenant_id=g.tenant_id,
        name=data['nome'],
        sku=data['sku'],
        quantity=data['quantidade'],
        cost_price=data['preco_custo'],
        selling_price=data['preco_venda']
    )
    
    db.session.add(produto)
    db.session.commit()
    
    return jsonify({
        "_id": str(produto.id),
        "tenant_id": str(produto.tenant_id),
        "nome": produto.name,
        "sku": produto.sku,
        "quantidade": produto.quantity,
        "preco_custo": produto.cost_price,
        "preco_venda": produto.selling_price
    }), 201

@painel_bp.route('/dashboard/metrics', methods=['GET'])
@require_api_key
def get_metricas():
    # Fetch all products
    produtos = Product.query.filter_by(tenant_id=g.tenant_id).all()
    
    faturamento_potencial = sum(p.quantity * p.selling_price for p in produtos)
    capital_imobilizado = sum(p.quantity * p.cost_price for p in produtos)
    lucro_potencial = sum(p.quantity * (p.selling_price - p.cost_price) for p in produtos)
    skus_baixo_estoque = sum(1 for p in produtos if p.quantity < 5)
    
    ultimas_movimentacoes = Transaction.query.filter_by(tenant_id=g.tenant_id).order_by(Transaction.timestamp.desc()).limit(10).all()
    recent_transactions = []
    
    for mov in ultimas_movimentacoes:
        recent_transactions.append({
            "id": str(mov.id),
            "product": str(mov.produto_id),
            "type": mov.tipo,
            "value": mov.quantidade,
            "date": mov.timestamp.isoformat() if mov.timestamp else ""
        })

    # Calcular Tendência de Receita Realizada (últimos 7 dias)
    today = datetime.datetime.now().date()
    labels = []
    revenue_data = []
    
    for i in range(6, -1, -1):
        day = today - datetime.timedelta(days=i)
        day_str = day.strftime('%Y-%m-%d')
        # Formata o rótulo da data (ex: 'May 24')
        label_str = day.strftime('%b %d')
        labels.append(label_str)
        
        # Filtra os recebimentos (RECEIPT) criados ou agendados nesta data
        day_receipts = BankTransaction.query.filter(
            db.and_(
                BankTransaction.tenant_id == g.tenant_id,
                BankTransaction.type == 'RECEIPT',
                BankTransaction.date.like(f"{day_str}%")
            )
        ).all()
        
        day_total = sum(r.amount for r in day_receipts)
        revenue_data.append(day_total)
        
    revenue_trends = {
        "labels": labels,
        "data": revenue_data
    }
    
    # Calcular Distribuição de Despesas (EXPENSE) Realizada
    expenses = BankTransaction.query.filter(
        db.and_(
            BankTransaction.tenant_id == g.tenant_id,
            BankTransaction.type == 'EXPENSE'
        )
    ).all()
    
    categories = {
        "Taxas & Impostos": 0.0,
        "Software/SaaS": 0.0,
        "Marketing": 0.0,
        "Infraestrutura/Aluguel": 0.0,
        "Operacional": 0.0
    }
    
    has_expenses = False
    for exp in expenses:
        name_lower = (exp.name or "").lower()
        has_expenses = True
        
        if any(k in name_lower for k in ["asaas", "gateway", "fee", "taxa", "custódia"]):
            categories["Taxas & Impostos"] += exp.amount
        elif any(k in name_lower for k in ["xero", "software", "cloud", "mensal", "sistema"]):
            categories["Software/SaaS"] += exp.amount
        elif any(k in name_lower for k in ["marketing", "ads", "facebook", "google", "anúncio"]):
            categories["Marketing"] += exp.amount
        elif any(k in name_lower for k in ["rent", "aluguel", "facilities", "energia", "luz", "água"]):
            categories["Infraestrutura/Aluguel"] += exp.amount
        else:
            categories["Operacional"] += exp.amount
            
    if has_expenses:
        # Retorna apenas as categorias que de fato possuem lançamentos para o gráfico
        exp_labels = [cat for cat, val in categories.items() if val > 0]
        exp_data = [val for cat, val in categories.items() if val > 0]
    else:
        # Se não houver despesas, exibe "Sem Lançamentos" no gráfico
        exp_labels = ["Sem Lançamentos"]
        exp_data = [0.0]
        
    expense_breakdown = {
        "labels": exp_labels,
        "data": exp_data
    }
            
    return jsonify({
        "total_revenue": faturamento_potencial,
        "net_profit": lucro_potencial,
        "holding_costs": capital_imobilizado,
        "critical_alerts": skus_baixo_estoque,
        "recent_transactions": recent_transactions,
        "revenue_trends": revenue_trends,
        "expense_breakdown": expense_breakdown
    }), 200

@painel_bp.route('/tenant/settings', methods=['GET'])
@require_api_key
def get_settings():
    tenant = Tenant.query.get(g.tenant_id)
    return jsonify({
        "language": g.lang,
        "currency_code": g.currency,
        "timezone": g.timezone,
        "whatsapp_phone": tenant.whatsapp_phone if tenant else "",
        "status_assinatura": tenant.status_assinatura if tenant else "pending"
    }), 200

@painel_bp.route('/tenant/settings', methods=['PATCH'])
@require_api_key
def update_settings():
    data = request.get_json(silent=True) or {}
    tenant = Tenant.query.get(g.tenant_id)
    if not tenant:
        abort(404, description="Tenant não encontrado")
    
    updated = False
    if data and 'language' in data:
        tenant.language = data['language']
        updated = True
    if 'currency_code' in data:
        tenant.currency_code = data['currency_code']
        updated = True
    if 'timezone' in data:
        tenant.timezone = data['timezone']
        updated = True
    if 'whatsapp_phone' in data:
        tenant.whatsapp_phone = data['whatsapp_phone']
        updated = True
        
    if updated:
        db.session.commit()
        
    return jsonify({"message": "Settings updated", "settings": data}), 200
'''
    os.makedirs(os.path.dirname(painel_path), exist_ok=True)
    with open(painel_path, 'w', encoding='utf-8') as f:
        f.write(painel_code)
    print("[SUCCESS] app/blueprints/painel_api.py atualizado!")

    # 3. Escrever app/blueprints/mercadopago_api.py
    mp_api_path = 'app/blueprints/mercadopago_api.py'
    mp_api_code = '''import logging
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
'''
    os.makedirs(os.path.dirname(mp_api_path), exist_ok=True)
    with open(mp_api_path, 'w', encoding='utf-8') as f:
        f.write(mp_api_code)
    print("[SUCCESS] app/blueprints/mercadopago_api.py atualizado!")

    # 4. Escrever app/services/mercadopago_service.py
    mp_service_path = 'app/services/mercadopago_service.py'
    mp_service_code = '''import os
import logging
import mercadopago
from app.database import db
from app.models import Tenant

logger = logging.getLogger(__name__)

class MercadoPagoService:
    @staticmethod
    def get_client():
        # Obtém a credencial oficial de produção/sandbox do ambiente
        token = os.environ.get("MERCADOPAGO_ACCESS_TOKEN")
        if not token:
            # Token de homologação sandbox como fallback didático
            token = "TEST-4890616110826978-052414-b153093cfd082fa2f939e6a0d0e14db8-27030099125"
        return mercadopago.SDK(token)

    @staticmethod
    def create_checkout_preference(tenant_id, plan_name="TextStock Pro", amount=99.00):
        try:
            sdk = MercadoPagoService.get_client()
            
            # URL pública do Cloud Run na nuvem
            frontend_url = os.environ.get('FRONTEND_URL', 'https://textstock-app-27030099125.us-central1.run.app')
            
            preference_data = {
                "items": [
                    {
                        "title": plan_name,
                        "quantity": 1,
                        "unit_price": float(amount),
                        "currency_id": "BRL"
                    }
                ],
                "back_urls": {
                    "success": f"{frontend_url}/app?mp_payment=success",
                    "failure": f"{frontend_url}/app?mp_payment=failure",
                    "pending": f"{frontend_url}/app?mp_payment=pending"
                },
                "auto_return": "approved",
                # Passa o tenant_id de forma invisível nos metadados da transação
                "metadata": {
                    "tenant_id": int(tenant_id)
                },
                "payment_methods": {
                    "excluded_payment_types": [
                        {"id": "ticket"} # Remove boleto para focar em liquidação instantânea (Pix/Cartão)
                    ],
                    "installments": 12
                },
                # Rota pública de IPN onde o Mercado Pago avisa nosso servidor que o Pix foi pago
                "notification_url": f"{frontend_url}/api/v1/mercadopago/webhook"
            }
            
            preference_response = sdk.preference().create(preference_data)
            preference = preference_response["response"]
            
            return preference["init_point"]
        except Exception as e:
            logger.error(f"Erro ao criar preferência de pagamento do Mercado Pago: {e}")
            raise e

    @staticmethod
    def handle_webhook_event(notification_id, topic):
        """Processa as notificações instantâneas enviadas pela API do Mercado Pago."""
        try:
            sdk = MercadoPagoService.get_client()
            
            if topic == "payment":
                payment_info = sdk.payment().get(notification_id)
                payment = payment_info["response"]
                
                status = payment.get("status")
                metadata = payment.get("metadata", {})
                tenant_id = metadata.get("tenant_id")
                
                logger.info(f"Webhook Mercado Pago: Pagamento ID {notification_id}, Status {status}, Tenant {tenant_id}")
                
                if tenant_id and status == "approved":
                    tenant = Tenant.query.get(int(tenant_id))
                    if tenant:
                        tenant.status_assinatura = "ativo"
                        db.session.commit()
                        logger.info(f"Sucesso: Tenant {tenant_id} ativado via Pix/Cartão Mercado Pago!")
                        return True
            return False
        except Exception as e:
            logger.error(f"Erro no processamento do webhook do Mercado Pago: {e}")
            raise e
'''
    os.makedirs(os.path.dirname(mp_service_path), exist_ok=True)
    with open(mp_service_path, 'w', encoding='utf-8') as f:
        f.write(mp_service_code)
    print("[SUCCESS] app/services/mercadopago_service.py atualizado!")

    print("\n[SUCCESS] Todos os arquivos do backend foram atualizados com absoluto sucesso!")

if __name__ == "__main__":
    update_backend_files()
