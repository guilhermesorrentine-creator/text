# pyrefly: ignore [missing-import]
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
    tenant = Tenant.query.get(g.tenant_id)
    
    if tenant and tenant.tenant_type == 'pessoal':
        # --- FLUXO PESSOAL (B2C) ---
        # Receitas do tipo RECEIPT
        receipts = BankTransaction.query.filter_by(tenant_id=g.tenant_id, type='RECEIPT').all()
        total_revenue = sum(r.amount for r in receipts)
        
        # Despesas do tipo EXPENSE
        expenses = BankTransaction.query.filter_by(tenant_id=g.tenant_id, type='EXPENSE').all()
        holding_costs = sum(e.amount for e in expenses)
        
        # Saldo líquido (Economia)
        net_profit = total_revenue - holding_costs
        critical_alerts = 0
        
        # Últimas transações bancárias
        ultimas_transacoes = BankTransaction.query.filter_by(tenant_id=g.tenant_id).order_by(BankTransaction.created_at.desc()).limit(10).all()
        recent_transactions = []
        for t in ultimas_transacoes:
            recent_transactions.append({
                "id": str(t.id),
                "product": t.name or "Lançamento",
                "type": "IN" if t.type == 'RECEIPT' else "OUT",
                "value": int(t.amount) if t.amount.is_integer() else t.amount,
                "date": t.created_at.isoformat() if t.created_at else ""
            })
            
        # Tendência de Receitas (últimos 7 dias)
        today = datetime.datetime.now().date()
        labels = []
        revenue_data = []
        for i in range(6, -1, -1):
            day = today - datetime.timedelta(days=i)
            day_str = day.strftime('%Y-%m-%d')
            labels.append(day.strftime('%b %d'))
            
            day_total = sum(r.amount for r in receipts if r.date and r.date.startswith(day_str))
            revenue_data.append(day_total)
            
        revenue_trends = {
            "labels": labels,
            "data": revenue_data
        }
        
        # Distribuição de Despesas por categoria
        categories = {
            "Alimentação": 0.0,
            "Transporte": 0.0,
            "Moradia": 0.0,
            "Lazer": 0.0,
            "Outros": 0.0
        }
        has_expenses = False
        for exp in expenses:
            name_lower = (exp.name or "").lower()
            has_expenses = True
            
            if any(k in name_lower for k in ["comer", "almoço", "jantar", "restaurante", "ifood", "mercado", "mecado", "supermercado", "alimentação", "padaria", "comida"]):
                categories["Alimentação"] += exp.amount
            elif any(k in name_lower for k in ["uber", "combustível", "gasolina", "metrô", "ônibus", "transporte", "99app", "cabify"]):
                categories["Transporte"] += exp.amount
            elif any(k in name_lower for k in ["aluguel", "luz", "água", "internet", "moradia", "condomínio", "iptu", "gás"]):
                categories["Moradia"] += exp.amount
            elif any(k in name_lower for k in ["lazer", "laser", "cinema", "show", "bar", "viagem", "festa", "balada", "cerveja", "bebida", "ingresso", "shopping"]):
                categories["Lazer"] += exp.amount
            else:
                categories["Outros"] += exp.amount
                
        if has_expenses:
            exp_labels = [cat for cat, val in categories.items() if val > 0]
            exp_data = [val for cat, val in categories.items() if val > 0]
        else:
            exp_labels = ["Sem Lançamentos"]
            exp_data = [0.0]
            
        expense_breakdown = {
            "labels": exp_labels,
            "data": exp_data
        }
        
        return jsonify({
            "total_revenue": total_revenue,
            "net_profit": net_profit,
            "holding_costs": holding_costs,
            "critical_alerts": critical_alerts,
            "recent_transactions": recent_transactions,
            "revenue_trends": revenue_trends,
            "expense_breakdown": expense_breakdown
        }), 200

    # --- FLUXO CORPORATIVO ORIGINAL ---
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
        "status_assinatura": tenant.status_assinatura if tenant else "pending",
        "tenant_type": tenant.tenant_type if tenant else "corporativo"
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

@painel_bp.route('/tenant/settings/relatorio-teste', methods=['GET'])
@require_api_key
def testar_relatorio_mensal():
    tenant = Tenant.query.get(g.tenant_id)
    from app.services.whatsapp_service import WhatsAppService
    report = WhatsAppService.gerar_relatorio_panorama(tenant)
    return jsonify({
        "status": "success",
        "report": report
    }), 200

@painel_bp.route('/tenant/settings/enviar-relatorio', methods=['POST'])
@require_api_key
def enviar_relatorio_whatsapp():
    tenant = Tenant.query.get(g.tenant_id)
    # mock sending the report
    return jsonify({
        "status": "success",
        "message": "Relatório enviado via WhatsApp com sucesso!"
    }), 200
