import re
from app.models import Product
from app.services.estoque_service import EstoqueService, InsufficientStockError

# Em memória (útil para testes locais e um único contêiner).
_SESSIONS = {}

class WhatsAppService:
    @staticmethod
    def processar_mensagem(tenant, texto_mensagem, remetente):
        texto = texto_mensagem.strip()
        tenant_id = str(tenant.id)
        session_key = f"{tenant_id}_{remetente}"
        
        session = _SESSIONS.get(session_key)

        # Se o usuário quiser cancelar a qualquer momento
        if texto.lower() in ["cancelar", "sair", "voltar"]:
            _SESSIONS.pop(session_key, None)
            return "Operação cancelada. Digite *Menu* para ver as opções novamente."

        # Roteamento baseado no tipo de conta (Pessoal vs. Corporativo)
        if hasattr(tenant, 'tenant_type') and tenant.tenant_type == 'pessoal':
            return WhatsAppService.processar_mensagem_pessoal(tenant, texto, session_key, session)

        # Se já existe uma sessão em andamento, continuamos o fluxo
        if session:
            state = session.get("state")

            # MÁQUINA DE ESTADO: MENU PRINCIPAL
            if state == "ESCOLHER_ACAO":
                if texto == "1": # Vender
                    return WhatsAppService._iniciar_fluxo_produtos(session_key, tenant_id, "VENDA", "vender")
                elif texto == "2": # Adicionar
                    return WhatsAppService._iniciar_fluxo_produtos(session_key, tenant_id, "ENTRADA", "adicionar")
                elif texto == "3": # Consultar
                    return WhatsAppService._iniciar_fluxo_produtos(session_key, tenant_id, "CONSULTA", "consultar")
                else:
                    return "Opção inválida. Digite 1, 2 ou 3. (Ou 'cancelar' para sair)."

            # MÁQUINA DE ESTADO: ESCOLHER PRODUTO DA LISTA
            elif state == "ESCOLHER_PRODUTO":
                if not texto.isdigit():
                    return "Por favor, digite apenas o *número* do produto na lista."
                
                idx = int(texto) - 1
                produtos = session.get("produtos_lista", [])
                
                if 0 <= idx < len(produtos):
                    produto = produtos[idx]
                    acao = session.get("acao_pendente") # VENDA, ENTRADA, CONSULTA
                    
                    if acao == "CONSULTA":
                        _SESSIONS.pop(session_key, None)
                        return f"📦 *{produto['nome']}*\nSKU: {produto['sku']}\nEstoque atual: *{produto['qtd']}* unidades.\n\n_Digite 'menu' para voltar._"
                        
                    session["state"] = "ESCOLHER_QTD"
                    session["produto_id"] = produto['id']
                    session["produto_nome"] = produto['nome']
                    
                    if acao == "VENDA":
                        return f"Quantas unidades de *{produto['nome']}* você deseja vender? (Estoque atual: {produto['qtd']})"
                    elif acao == "ENTRADA":
                        return f"Quantas unidades deseja adicionar ao produto *{produto['nome']}*?"
                else:
                    return "Número inválido. Digite um número da lista ou 'cancelar'."

            # MÁQUINA DE ESTADO: DIGITAR QUANTIDADE
            elif state == "ESCOLHER_QTD":
                if not texto.isdigit():
                    return "Por favor, digite apenas números."
                    
                qtd = int(texto)
                acao = session.get("acao_pendente")
                produto_id = session.get("produto_id")
                produto_nome = session.get("produto_nome")
                
                try:
                    if acao == "VENDA":
                        updated = EstoqueService.saida_estoque(tenant.id, produto_id, qtd, origem="WHATSAPP")
                        _SESSIONS.pop(session_key, None)
                        return f"✅ Venda registrada!\nForam debitadas {qtd} unidades de *{produto_nome}*.\nNovo saldo: *{updated['quantity']}* unidades."
                        
                    elif acao == "ENTRADA":
                        updated = EstoqueService.entrada_estoque(tenant.id, produto_id, qtd, origem="WHATSAPP")
                        _SESSIONS.pop(session_key, None)
                        return f"✅ Estoque atualizado!\nForam adicionadas {qtd} unidades de *{produto_nome}*.\nNovo saldo: *{updated['quantity']}* unidades."
                        
                except InsufficientStockError:
                    _SESSIONS.pop(session_key, None)
                    return f"❌ Estoque insuficiente para registrar essa venda. Operação cancelada.\n\n_Digite 'menu' para começar de novo._"
                except Exception as e:
                    _SESSIONS.pop(session_key, None)
                    return f"❌ Ocorreu um erro: {str(e)}"

        # MENU INICIAL PADRÃO
        _SESSIONS[session_key] = {"state": "ESCOLHER_ACAO"}
        return "👋 Olá! O que você deseja fazer no EstoqueZap?\n\n1️⃣ Registrar Venda (Saída)\n2️⃣ Adicionar Estoque (Entrada)\n3️⃣ Consultar Saldo\n\n_Digite apenas o número correspondente._"

    @staticmethod
    def _iniciar_fluxo_produtos(session_key, tenant_id, acao, verbo_pt):
        produtos = Product.query.filter_by(tenant_id=tenant_id).order_by(Product.name).all()
        if not produtos:
            _SESSIONS.pop(session_key, None)
            return "❌ Você ainda não tem nenhum produto cadastrado no painel."
            
        lista_str = f"Qual produto você deseja {verbo_pt}?\n\n"
        lista_dados = []
        for i, p in enumerate(produtos):
            lista_str += f"{i+1}. {p.name} ({p.quantity} em estoque)\n"
            lista_dados.append({"id": p.id, "nome": p.name, "qtd": p.quantity, "sku": p.sku})
            
        lista_str += "\n_Digite apenas o número correspondente ou 'cancelar'._"
        
        _SESSIONS[session_key] = {
            "state": "ESCOLHER_PRODUTO",
            "acao_pendente": acao,
            "produtos_lista": lista_dados
        }
        return lista_str

    @staticmethod
    def processar_mensagem_pessoal(tenant, texto, session_key, session):
        from app.models import BankTransaction
        from app.database import db
        import datetime

        # Se já existe uma sessão em andamento para finanças pessoais
        if session:
            state = session.get("state")
            
            # Escolher opção do menu
            if state == "ESCOLHER_ACAO_PESSOAL":
                if texto == "1": # Registrar Despesa (Saída)
                    session["state"] = "DIGITAR_VALOR_DESPESA"
                    return "💸 *Registrar Despesa*\n\nQual o valor desta despesa? (Digite apenas números, ex: *49.90*)"
                elif texto == "2": # Registrar Receita (Entrada)
                    session["state"] = "DIGITAR_VALOR_RECEITA"
                    return "💰 *Registrar Receita*\n\nQual o valor desta receita? (Digite apenas números, ex: *1200.00*)"
                elif texto == "3": # Consultar Saldo
                    _SESSIONS.pop(session_key, None)
                    # Calcular saldo
                    receipts = BankTransaction.query.filter_by(tenant_id=tenant.id, type='RECEIPT').all()
                    expenses = BankTransaction.query.filter_by(tenant_id=tenant.id, type='EXPENSE').all()
                    total_inc = sum(r.amount for r in receipts)
                    total_exp = sum(e.amount for e in expenses)
                    net_balance = total_inc - total_exp
                    
                    currency_symbol = "R$" if tenant.currency_code == 'BRL' else "$"
                    return (
                        f"📊 *Balanço de Finanças Pessoais*\n\n"
                        f"🟢 Receitas Totais: *{currency_symbol} {total_inc:.2f}*\n"
                        f"🔴 Despesas Totais: *{currency_symbol} {total_exp:.2f}*\n"
                        f"⚖️ Saldo Líquido: *{currency_symbol} {net_balance:.2f}*\n\n"
                        f"_Digite 'menu' para voltar ao início._"
                    )
                else:
                    return "Opção inválida. Digite 1, 2 ou 3. (Ou 'cancelar' para sair)."

            # Digitar valor da despesa
            elif state == "DIGITAR_VALOR_DESPESA":
                limpo = texto.replace("R$", "").replace("$", "").replace(" ", "").replace(",", ".").strip()
                try:
                    valor = float(limpo)
                    if valor <= 0:
                        return "Por favor, digite um valor maior que zero."
                    session["valor_transacao"] = valor
                    session["state"] = "DIGITAR_CATEGORIA_DESPESA"
                    return "Qual a categoria ou descrição dessa despesa? (Ex: *Alimentação*, *Uber*, *Luz*)"
                except ValueError:
                    return "Valor inválido. Por favor, digite apenas números (ex: *25.50*)."

            # Digitar valor da receita
            elif state == "DIGITAR_VALOR_RECEITA":
                limpo = texto.replace("R$", "").replace("$", "").replace(" ", "").replace(",", ".").strip()
                try:
                    valor = float(limpo)
                    if valor <= 0:
                        return "Por favor, digite um valor maior que zero."
                    session["valor_transacao"] = valor
                    session["state"] = "DIGITAR_CATEGORIA_RECEITA"
                    return "Qual a categoria ou descrição dessa receita? (Ex: *Salário*, *Freela*, *Pix*)"
                except ValueError:
                    return "Valor inválido. Por favor, digite apenas números (ex: *150.00*)."

            # Digitar categoria/descrição da despesa
            elif state == "DIGITAR_CATEGORIA_DESPESA":
                valor = session.get("valor_transacao")
                _SESSIONS.pop(session_key, None)
                
                try:
                    transacao = BankTransaction(
                        tenant_id=tenant.id,
                        provider='local',
                        amount=valor,
                        net=valor,
                        fee=0.0,
                        currency=tenant.currency_code or 'BRL',
                        name=texto,
                        date=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                        status='CONFIRMED',
                        type='EXPENSE'
                    )
                    db.session.add(transacao)
                    db.session.commit()
                    
                    currency_symbol = "R$" if tenant.currency_code == 'BRL' else "$"
                    return f"✅ *Despesa Registrada!*\n\nDespesa de *{currency_symbol} {valor:.2f}* na categoria *'{texto}'* salva com sucesso."
                except Exception as e:
                    db.session.rollback()
                    return f"❌ Erro ao salvar despesa: {str(e)}"

            # Digitar categoria/descrição da receita
            elif state == "DIGITAR_CATEGORIA_RECEITA":
                valor = session.get("valor_transacao")
                _SESSIONS.pop(session_key, None)
                
                try:
                    transacao = BankTransaction(
                        tenant_id=tenant.id,
                        provider='local',
                        amount=valor,
                        net=valor,
                        fee=0.0,
                        currency=tenant.currency_code or 'BRL',
                        name=texto,
                        date=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                        status='CONFIRMED',
                        type='RECEIPT'
                    )
                    db.session.add(transacao)
                    db.session.commit()
                    
                    currency_symbol = "R$" if tenant.currency_code == 'BRL' else "$"
                    return f"✅ *Receita Registrada!*\n\nReceita de *{currency_symbol} {valor:.2f}* na categoria *'{texto}'* salva com sucesso."
                except Exception as e:
                    db.session.rollback()
                    return f"❌ Erro ao salvar receita: {str(e)}"

        # MENU INICIAL PADRÃO PESSOAL
        _SESSIONS[session_key] = {"state": "ESCOLHER_ACAO_PESSOAL"}
        return "👋 Olá! O que você deseja fazer nas suas *Finanças Pessoais*?\n\n1️⃣ Registrar Despesa (Saída)\n2️⃣ Registrar Receita (Entrada)\n3️⃣ Consultar Saldo\n\n_Digite apenas o número correspondente._"

    @staticmethod
    def gerar_relatorio_panorama(tenant):
        from app.models import BankTransaction
        import datetime
        
        # Obter o mês atual e anterior
        now = datetime.datetime.now()
        current_month_str = now.strftime('%Y-%m')
        
        receipts = BankTransaction.query.filter(
            BankTransaction.tenant_id == tenant.id,
            BankTransaction.type == 'RECEIPT',
            BankTransaction.date.like(f"{current_month_str}%")
        ).all()
        
        expenses = BankTransaction.query.filter(
            BankTransaction.tenant_id == tenant.id,
            BankTransaction.type == 'EXPENSE',
            BankTransaction.date.like(f"{current_month_str}%")
        ).all()
        
        total_inc = sum(r.amount for r in receipts)
        total_exp = sum(e.amount for e in expenses)
        net_balance = total_inc - total_exp
        
        currency_symbol = "R$" if tenant.currency_code == 'BRL' else "$"
        
        # Categorias de despesas
        categories = {
            "Alimentação": 0.0,
            "Transporte": 0.0,
            "Moradia": 0.0,
            "Lazer": 0.0,
            "Outros": 0.0
        }
        for exp in expenses:
            name_lower = (exp.name or "").lower()
            if any(k in name_lower for k in ["comer", "almoço", "jantar", "restaurante", "ifood", "mercado", "alimentação"]):
                categories["Alimentação"] += exp.amount
            elif any(k in name_lower for k in ["uber", "combustível", "gasolina", "metrô", "ônibus", "transporte"]):
                categories["Transporte"] += exp.amount
            elif any(k in name_lower for k in ["aluguel", "luz", "água", "internet", "moradia", "condomínio"]):
                categories["Moradia"] += exp.amount
            elif any(k in name_lower for k in ["lazer", "cinema", "show", "bar", "viagem", "festa"]):
                categories["Lazer"] += exp.amount
            else:
                categories["Outros"] += exp.amount

        # Ordenar categorias de despesas
        sorted_cats = sorted(categories.items(), key=lambda x: x[1], reverse=True)
        top_expenses_str = ""
        for cat, val in sorted_cats:
            if val > 0:
                percent = (val / total_exp * 100) if total_exp > 0 else 0
                top_expenses_str += f"• *{cat}*: {currency_symbol} {val:.2f} ({percent:.1f}%)\n"
                
        if not top_expenses_str:
            top_expenses_str = "_Nenhuma despesa registrada este mês._\n"

        # Mensagem motivacional baseada no saldo
        if net_balance > 0:
            motivation = (
                f"🎉 *Parabéns!* Suas receitas superaram suas despesas em *{currency_symbol} {net_balance:.2f}* neste mês. "
                "Você economizou e está construindo seu patrimônio! Continue assim! 🚀"
            )
        elif net_balance < 0:
            motivation = (
                f"⚠️ *Atenção:* Suas despesas superaram suas receitas em *{currency_symbol} {abs(net_balance):.2f}* este mês. "
                "Que tal revisar a categoria onde mais gastou para economizar no próximo mês? Você consegue! 💪"
            )
        else:
            motivation = "⚖️ Suas receitas e despesas empataram este mês. Excelente para testar seu controle! Que tal tentar guardar R$ 50 no próximo mês? 🎯"

        # Retornar o relatório
        mes_nome = now.strftime('%B')
        meses_pt = {
            "January": "Janeiro", "February": "Fevereiro", "March": "Março", "April": "Abril",
            "May": "Maio", "June": "Junho", "July": "Julho", "August": "Agosto",
            "September": "Setembro", "October": "Outubro", "November": "Novembro", "December": "Dezembro"
        }
        mes_nome_pt = meses_pt.get(mes_nome, mes_nome)

        report = (
            f"📈 *PANORAMA FINANCEIRO MENSAL - {mes_nome_pt.upper()}*\n\n"
            f"Olá! Aqui está o resumo consolidado das suas finanças pessoais:\n\n"
            f"🟢 Receitas Recebidas: *{currency_symbol} {total_inc:.2f}*\n"
            f"🔴 Despesas Realizadas: *{currency_symbol} {total_exp:.2f}*\n"
            f"⚖️ Economia Líquida: *{currency_symbol} {net_balance:.2f}*\n\n"
            f"📊 *Distribuição de Despesas:*\n"
            f"{top_expenses_str}\n"
            f"{motivation}\n\n"
            f"_Relatório automático gerado pelo TextStock Pessoal._"
        )
        return report
