# pyrefly: ignore [missing-import]
from flask import Blueprint, request, jsonify, abort
from app.models import Tenant
from app.services.whatsapp_service import WhatsAppService

whatsapp_bp = Blueprint('whatsapp', __name__)

@whatsapp_bp.route('/', methods=['POST'])
def webhook():
    data = request.get_json()
    if not data or 'from' not in data or 'text' not in data or 'token' not in data:
        abort(400, description="Payload inválido")
        
    token = data.get('token')
    texto = data.get('text')
    remetente = data.get('from')
    
    tenant = None
    if token:
        tenant = Tenant.query.filter_by(whatsapp_token=token).first()
        
    if not tenant and remetente:
        # Limpa caracteres extras e tenta buscar pelo número de telefone registrado
        clean_phone = "".join(filter(str.isdigit, str(remetente)))
        if clean_phone:
            tenant = Tenant.query.filter(Tenant.whatsapp_phone.like(f"%{clean_phone}%")).first()
            
    if not tenant:
        abort(401, description="Tenant não encontrado para o token ou telefone informado")
        
    if tenant.status_assinatura != "ativo":
        abort(401, description="Assinatura inativa ou inadimplente")
        
    resposta_texto = WhatsAppService.processar_mensagem(tenant, texto, remetente)
    
    return jsonify({
        "status": "success",
        "reply": resposta_texto
    }), 200
