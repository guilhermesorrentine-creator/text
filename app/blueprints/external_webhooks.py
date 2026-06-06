import logging
from flask import Blueprint, request, jsonify, abort
from app.database import db
from app.models import Tenant, BankTransaction, Product, Transaction
from app.services.financial_adapter import FinancialAdapterFactory
from app.services.estoque_service import EstoqueService, InsufficientStockError

logger = logging.getLogger(__name__)

webhooks_bp = Blueprint('external_webhooks', __name__)

@webhooks_bp.route('/asaas/<int:tenant_id>', methods=['POST'])
def asaas_webhook(tenant_id):
    """Recebe e processa confirmações de pagamento do Asaas de forma isolada por tenant."""
    payload = request.get_json()
    if not payload:
        abort(400, description="Payload vazio")

    tenant = Tenant.query.get(tenant_id)
    if not tenant:
        abort(404, description="Tenant não encontrado")

    try:
        adapter = FinancialAdapterFactory.get_adapter('ASAAS')
        result = adapter.handle_webhook(str(tenant_id), payload)

        if result.get("status") == "success" and result.get("action") == "CONFIRM_STOCK_SALE":
            # 1. Registra a transação financeira na base unificada
            existing = BankTransaction.query.filter_by(
                provider='asaas', external_transaction_id=result["external_id"]
            ).first()

            if not existing:
                new_tx = BankTransaction(
                    tenant_id=tenant_id,
                    provider='asaas',
                    external_transaction_id=result["external_id"],
                    amount=result["amount"],
                    net=result["net"],
                    fee=result["fee"],
                    currency=result["currency"],
                    name=result["name"],
                    date=result["date"],
                    status="CONFIRMED",
                    type=result["type"]
                )
                db.session.add(new_tx)
                
                # 2. Executa a baixa de estoque correspondente se houver referência à transação física
                # Exemplo: O externalReference do Asaas guarda 'venda_<produto_id>_<quantidade>'
                ref = payload.get("payment", {}).get("externalReference", "")
                if ref and ref.startswith("venda_"):
                    try:
                        parts = ref.split("_")
                        produto_id = int(parts[1])
                        quantidade = int(parts[2])
                        
                        # Realiza o débito definitivo no estoque do produto
                        EstoqueService.saida_estoque(
                            tenant_id=tenant_id,
                            produto_id=produto_id,
                            quantidade=quantidade,
                            origem="WHATSAPP_ASAAS_WEBHOOK"
                        )
                        logger.info(f"Baixa automática de estoque realizada pelo webhook do Asaas: Produto ID {produto_id}, Qtd {quantidade}")
                    except (ValueError, IndexError) as ex:
                        logger.warning(f"Formato de externalReference inválido para baixa de estoque: {ref}. Detalhes: {ex}")
                    except InsufficientStockError:
                        logger.error(f"Falha ao dar baixa de estoque via webhook (Estoque Insuficiente): Ref {ref}")

                db.session.commit()
                return jsonify({"status": "success", "message": "Pagamento processado e estoque conciliado!"}), 200

        return jsonify({"status": "ignored"}), 200
    except Exception as e:
        logger.error(f"Erro no processamento do webhook do Asaas para tenant {tenant_id}: {e}")
        return jsonify({"error": str(e)}), 500


@webhooks_bp.route('/xero/<int:tenant_id>', methods=['POST'])
def xero_webhook(tenant_id):
    """Recebe webhooks de alteração de faturamento/conciliação do Xero."""
    payload = request.get_json()
    if not payload:
        abort(400, description="Payload vazio")

    tenant = Tenant.query.get(tenant_id)
    if not tenant:
        abort(404, description="Tenant não encontrado")

    try:
        adapter = FinancialAdapterFactory.get_adapter('XERO')
        result = adapter.handle_webhook(str(tenant_id), payload)

        if result.get("status") == "success" and result.get("action") == "TRIGGER_CONCILIATION_PULL":
            # Xero notifica alteração em lote, então disparamos uma busca ativa de transações PAID
            # para atualizar as transações locais
            # Chamamos o pull do adaptador ativamente
            import datetime
            today = datetime.date.today() - datetime.timedelta(days=2)
            txs = adapter.pull_transactions(str(tenant_id), today)
            
            for txn in txs:
                existing = BankTransaction.query.filter_by(
                    provider='xero', external_transaction_id=txn['external_id']
                ).first()

                if not existing:
                    new_txn = BankTransaction(
                        tenant_id=tenant_id,
                        provider='xero',
                        external_transaction_id=txn['external_id'],
                        amount=txn['amount'],
                        net=txn['net'],
                        fee=txn['fee'],
                        currency=txn['currency'],
                        name=txn['name'],
                        date=txn['date'],
                        status="RECONCILED",
                        type=txn['type']
                    )
                    db.session.add(new_txn)
            db.session.commit()
            return jsonify({"status": "success", "message": "Transações contábeis do Xero atualizadas!"}), 200

        return jsonify({"status": "ignored"}), 200
    except Exception as e:
        logger.error(f"Erro no webhook do Xero para tenant {tenant_id}: {e}")
        return {"status": "ignored"}

@webhooks_bp.route('/bank-sync/<platform>/<int:tenant_id>', methods=['POST'])
def bank_sync_webhook(platform, tenant_id):
    """Recebe e processa confirmações de pagamento do Asaas, Stripe e MercadoPago."""
    payload = request.get_json()
    if not payload:
        abort(400, description="Payload vazio")

    tenant = Tenant.query.get(tenant_id)
    if not tenant:
        abort(404, description="Tenant não encontrado")

    try:
        adapter = FinancialAdapterFactory.get_adapter(platform)
        result = adapter.handle_webhook(str(tenant_id), payload)

        if result.get("status") == "success" and result.get("action") == "CONFIRM_STOCK_SALE":
            # 1. Registra a transação financeira na base unificada
            existing = BankTransaction.query.filter_by(
                provider=platform.lower(), external_transaction_id=result["external_id"]
            ).first()

            if not existing:
                new_tx = BankTransaction(
                    tenant_id=tenant_id,
                    provider=platform.lower(),
                    external_transaction_id=result["external_id"],
                    amount=result["amount"],
                    net=result["net"],
                    fee=result["fee"],
                    currency=result["currency"],
                    name=result["name"],
                    date=result["date"],
                    status="CONFIRMED",
                    type=result["type"]
                )
                db.session.add(new_tx)
                
                # 2. Executa a baixa de estoque correspondente se houver referência à transação física
                ref = result.get("name", "")
                if "venda_" in ref:
                    try:
                        # Extrai id e qtd do texto venda_ID_QTD
                        import re
                        match = re.search(r'venda_(\d+)_(\d+)', ref)
                        if match:
                            produto_id = int(match.group(1))
                            quantidade = int(match.group(2))
                            
                            EstoqueService.saida_estoque(
                                tenant_id=tenant_id,
                                produto_id=produto_id,
                                quantidade=quantidade,
                                origem=f"WHATSAPP_{platform.upper()}_WEBHOOK"
                            )
                            logger.info(f"Baixa automática de estoque realizada pelo webhook {platform}: Produto ID {produto_id}, Qtd {quantidade}")
                    except InsufficientStockError:
                        logger.error(f"Falha ao dar baixa de estoque via webhook (Estoque Insuficiente): Ref {ref}")

                db.session.commit()
                return jsonify({"status": "success", "message": "Pagamento processado e estoque conciliado!"}), 200

        return jsonify({"status": "ignored"}), 200
    except Exception as e:
        logger.error(f"Erro no processamento do webhook do {platform} para tenant {tenant_id}: {e}")
        return jsonify({"error": str(e)}), 500
