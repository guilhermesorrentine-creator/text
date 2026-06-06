import json
import logging
from flask import Blueprint, request, jsonify, g, abort
from app.database import db
from app.models import Tenant, ExternalIntegration, TenantBankConnection, BankTransaction
from app.blueprints.auth_middleware import require_api_key
from app.services.financial_adapter import encrypt_credentials, decrypt_credentials
from app.services.bank_sync_service import BankSyncService

logger = logging.getLogger(__name__)

integracoes_bp = Blueprint('integracoes', __name__)
integracoes_bp.strict_slashes = False


@integracoes_bp.route('/', methods=['GET'])
@require_api_key
def get_integracoes():
    """Retorna todas as integrações de ERP configuradas pelo inquilino."""
    integracoes = ExternalIntegration.query.filter_by(tenant_id=g.tenant_id).all()
    res = []
    for ing in integracoes:
        res.append({
            "id": ing.id,
            "platform": ing.platform,
            "is_active": ing.is_active,
            "sync_mode": ing.sync_mode,
            "last_sync": ing.last_sync.isoformat() if ing.last_sync else None
        })
    return jsonify(res), 200

@integracoes_bp.route('/config', methods=['POST'])
@require_api_key
def configurar_integracao():
    """Salva de forma segura as credenciais de um ERP (Asaas, Xero)."""
    data = request.get_json()
    platform = data.get("platform")
    credentials = data.get("credentials")  # String ou JSON contendo token ou chaves
    sync_mode = data.get("sync_mode", "BIDIRECTIONAL")

    if not platform or not credentials:
        abort(400, description="Os campos platform e credentials são obrigatórios")

    platform_name = platform.upper()
    if platform_name not in ['ASAAS', 'XERO', 'MERCADOPAGO', 'STRIPE']:
        abort(400, description="Plataforma não suportada. Use 'ASAAS', 'XERO', 'MERCADOPAGO' ou 'STRIPE'.")

    raw_credentials = json.dumps(credentials) if isinstance(credentials, dict) else str(credentials)
    encrypted = encrypt_credentials(raw_credentials)

    integration = ExternalIntegration.query.filter_by(
        tenant_id=g.tenant_id, platform=platform_name
    ).first()

    if not integration:
        integration = ExternalIntegration(
            tenant_id=g.tenant_id,
            platform=platform_name,
            encrypted_credentials=encrypted,
            is_active=True,
            sync_mode=sync_mode
        )
        db.session.add(integration)
    else:
        integration.encrypted_credentials = encrypted
        integration.is_active = True
        integration.sync_mode = sync_mode

    db.session.commit()
    return jsonify({
        "message": f"Integração com {platform_name} configurada com sucesso!",
        "platform": platform_name,
        "is_active": True
    }), 200

@integracoes_bp.route('/bancos', methods=['GET'])
@require_api_key
def get_bancos_conectados():
    """Lista as contas bancárias integradas via Open Finance (Pluggy/Plaid) do tenant."""
    conns = TenantBankConnection.query.filter_by(tenant_id=g.tenant_id).all()
    res = []
    for c in conns:
        res.append({
            "id": c.id,
            "provider": c.provider_name,
            "status": c.status,
            "connection_id": c.external_connection_id,
            "created_at": c.created_at.isoformat()
        })
    return jsonify(res), 200

@integracoes_bp.route('/bancos/conectar', methods=['POST'])
@require_api_key
def conectar_banco():
    """Realiza a troca de tokens do Plaid ou cadastro de conexões da Pluggy."""
    data = request.get_json()
    provider = data.get("provider")  # 'plaid' ou 'pluggy'
    public_token = data.get("public_token")  # Plaid public_token ou Pluggy connectionId

    if not provider or not public_token:
        abort(400, description="Os campos provider e public_token são obrigatórios")

    try:
        BankSyncService.exchange_public_token(
            tenant_id=str(g.tenant_id),
            public_token=public_token,
            provider_name=provider.lower()
        )
        # Tenta sincronizar transações imediatamente após conectar
        BankSyncService.sync_transactions(str(g.tenant_id))
        return jsonify({"status": "success", "message": f"Banco ({provider}) conectado com sucesso!"}), 200
    except Exception as e:
        logger.error(f"Erro ao conectar banco {provider} para tenant {g.tenant_id}: {e}")
        return jsonify({"error": str(e)}), 500

@integracoes_bp.route('/bancos/transacoes', methods=['GET'])
@require_api_key
def get_bancos_transacoes():
    """Lista as transações bancárias sincronizadas do tenant."""
    txs = BankTransaction.query.filter_by(tenant_id=g.tenant_id).order_by(BankTransaction.date.desc(), BankTransaction.id.desc()).all()
    res = []
    for t in txs:
        res.append({
            "id": t.id,
            "provider": t.provider,
            "external_id": t.external_transaction_id,
            "amount": t.amount,
            "net": t.net or (t.amount - (t.fee or 0.0)),
            "fee": t.fee or 0.0,
            "currency": t.currency,
            "name": t.name,
            "date": t.date,
            "status": t.status,
            "type": t.type
        })
    return jsonify(res), 200

@integracoes_bp.route('/bancos/sincronizar', methods=['POST'])
@require_api_key
def sincronizar_bancos():
    """Força uma sincronização de transações Open Finance para o tenant."""
    try:
        success = BankSyncService.sync_transactions(str(g.tenant_id))
        return jsonify({"status": "success", "message": "Sincronização concluída!", "synced": success}), 200
    except Exception as e:
        logger.error(f"Erro ao sincronizar bancos para tenant {g.tenant_id}: {e}")
        return jsonify({"error": str(e)}), 500

@integracoes_bp.route('/bancos/sandbox-conectar', methods=['POST'])
@require_api_key
def conectar_banco_sandbox():
    """Conecta uma conta bancária fictícia de simulação (Pluggy/Plaid Mock) e injeta transações fictícias."""
    try:
        # 1. Cria a conexão na tabela TenantBankConnection
        # Verifica se já existe para evitar duplicidade
        conn = TenantBankConnection.query.filter_by(
            tenant_id=int(g.tenant_id),
            provider_name='pluggy',
            external_connection_id='conn_pluggy_sandbox_demo'
        ).first()
        
        if not conn:
            conn = TenantBankConnection(
                tenant_id=int(g.tenant_id),
                provider_name='pluggy',
                encrypted_access_token=BankSyncService.encrypt_token('dummy_access_token_sandbox'),
                external_connection_id='conn_pluggy_sandbox_demo',
                status='ACTIVE'
            )
            db.session.add(conn)
            db.session.commit()
            
        # 2. Injeta 6 transações de simulação ricas se não existirem
        import datetime
        from app.models import BankTransaction
        
        mock_txs = [
            {"id": "tx_sand_1", "amount": 150.00, "name": "Venda Pix - Camisa Reserva", "type": "RECEIPT", "days_ago": 0},
            {"id": "tx_sand_2", "amount": 80.00, "name": "Venda Pix - Caneca TextStock", "type": "RECEIPT", "days_ago": 1},
            {"id": "tx_sand_3", "amount": 12.50, "name": "Taxa de Gateway Asaas", "type": "EXPENSE", "days_ago": 1},
            {"id": "tx_sand_4", "amount": 450.00, "name": "Transferência Recebida Stripe Connect", "type": "RECEIPT", "days_ago": 3},
            {"id": "tx_sand_5", "amount": 120.00, "name": "Assinatura Mensal Xero Cloud", "type": "EXPENSE", "days_ago": 5},
            {"id": "tx_sand_6", "amount": 55.00, "name": "Taxa de Custódia Open Finance Celcoin", "type": "EXPENSE", "days_ago": 10}
        ]
        
        count_added = 0
        for tx in mock_txs:
            existing = BankTransaction.query.filter(
                db.and_(
                    BankTransaction.provider == 'pluggy',
                    BankTransaction.external_transaction_id == tx['id']
                )
            ).first()
            
            if not existing:
                tx_date = (datetime.datetime.now() - datetime.timedelta(days=tx['days_ago'])).strftime('%Y-%m-%d')
                new_txn = BankTransaction(
                    tenant_id=g.tenant_id,
                    provider='pluggy',
                    external_transaction_id=tx['id'],
                    amount=tx['amount'],
                    net=tx['amount'] * 0.98 if tx['type'] == 'RECEIPT' else tx['amount'],
                    fee=tx['amount'] * 0.02 if tx['type'] == 'RECEIPT' else 0.0,
                    currency='BRL',
                    name=tx['name'],
                    date=tx_date,
                    status="CONFIRMED",
                    type=tx['type']
                )
                db.session.add(new_txn)
                count_added += 1
                
        if count_added > 0:
            db.session.commit()
            
        return jsonify({
            "status": "success",
            "message": "Conta de simulação Sandbox conectada com sucesso!",
            "connection_id": "conn_pluggy_sandbox_demo",
            "added_transactions": count_added
        }), 200
    except Exception as e:
        db.session.rollback()
        logger.error(f"Erro ao conectar banco sandbox para tenant {g.tenant_id}: {e}")
        return jsonify({"error": str(e)}), 500

@integracoes_bp.route('/bancos/sandbox-simular', methods=['POST'])
@require_api_key
def simular_transacao_sandbox():
    """Simula uma venda real ou Pix recebido via Asaas/Webhook, decrementando o estoque e atualizando o financeiro."""
    try:
        import datetime
        import random
        from app.models import Product, Transaction, BankTransaction
        
        # 1. Escolhe um produto aleatório do inquilino para simular a venda
        produtos = Product.query.filter_by(tenant_id=g.tenant_id).all()
        if not produtos:
            return jsonify({"error": "Nenhum produto cadastrado para simulação. Por favor, crie um produto no Estoque primeiro."}), 400
            
        prod = random.choice(produtos)
        
        # Simula venda de 1 ou 2 unidades
        qtd_venda = random.choice([1, 2])
        if prod.quantity < qtd_venda:
            prod.quantity += 10 # Abastece estoque automaticamente para não travar teste didático
            db.session.commit()
            
        prod.quantity -= qtd_venda
        
        # 2. Cria transação de estoque OUT (saída)
        valor_total = prod.selling_price * qtd_venda
        tx_estoque = Transaction(
            tenant_id=g.tenant_id,
            produto_id=prod.id,
            tipo="OUT",
            quantidade=qtd_venda,
            valor_unitario=prod.selling_price
        )
        db.session.add(tx_estoque)
        
        # 3. Cria transação bancária correspondente (RECEIPT)
        tx_id = f"tx_sim_{random.randint(100000, 999999)}"
        fee = valor_total * 0.0199 # Taxa Asaas de 1.99%
        net = valor_total - fee
        
        new_txn = BankTransaction(
            tenant_id=g.tenant_id,
            provider='asaas',
            external_transaction_id=tx_id,
            amount=valor_total,
            net=net,
            fee=fee,
            currency='BRL',
            name=f"Pix Recebido - Venda de {prod.name} (Simulação)",
            date=datetime.datetime.now().strftime('%Y-%m-%d'),
            status="CONFIRMED",
            type="RECEIPT"
        )
        db.session.add(new_txn)
        db.session.commit()
        
        return jsonify({
            "status": "success",
            "message": f"Transação simulada com sucesso! Venda de {qtd_venda} un. de '{prod.name}' computada.",
            "product_name": prod.name,
            "quantity_sold": qtd_venda,
            "total_value": valor_total,
            "net_value": net,
            "fee_value": fee,
            "transaction_id": tx_id
        }), 200
    except Exception as e:
        db.session.rollback()
        logger.error(f"Erro ao simular transação sandbox para tenant {g.tenant_id}: {e}")
        return jsonify({"error": str(e)}), 500


