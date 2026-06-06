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
