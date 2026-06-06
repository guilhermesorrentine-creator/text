import secrets
from flask import Blueprint, request, jsonify, abort
from app.database import db
from app.models import Tenant, User

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/signup', methods=['POST'])
def signup():
    """Realiza o cadastro de uma nova empresa (Tenant) e do usuário administrador."""
    data = request.get_json() or {}
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    nome_empresa = data.get('nome_empresa')
    tenant_type = data.get('tenant_type', 'corporativo')

    if not name or not email or not password or not nome_empresa:
        abort(400, description="Todos os campos (name, email, password, nome_empresa) são obrigatórios")

    if tenant_type not in ['corporativo', 'pessoal']:
        tenant_type = 'corporativo'

    # Verifica se o e-mail já existe
    existing_user = User.query.filter_by(email=email).first()
    if existing_user:
        return jsonify({"error": "Um usuário com este e-mail já está cadastrado."}), 400

    try:
        # 1. Cria o Tenant (Empresa) com chaves automatizadas
        api_key = "tk_" + secrets.token_hex(16)
        whatsapp_token = "wa_" + secrets.token_hex(16)
        
        tenant = Tenant(
            nome_empresa=nome_empresa,
            api_key=api_key,
            status_assinatura="ativo",  # Período de teste inicial ativo
            language="pt",
            currency_code="BRL",
            whatsapp_token=whatsapp_token,
            tenant_type=tenant_type
        )
        db.session.add(tenant)
        db.session.flush()  # Obtém o ID do tenant antes de commitar

        # 2. Cria o Usuário Administrador vinculado ao Tenant
        user = User(
            tenant_id=tenant.id,
            name=name,
            email=email.lower().strip(),
            role="admin"
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Cadastro realizado com sucesso!",
            "api_key": api_key,
            "whatsapp_token": whatsapp_token,
            "tenant_type": tenant_type,
            "user": {
                "name": user.name,
                "email": user.email,
                "nome_empresa": tenant.nome_empresa
            }
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Erro interno ao cadastrar: {str(e)}"}), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    """Autentica o usuário pelo e-mail/senha e retorna a API Key do lojista."""
    data = request.get_json() or {}
    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        abort(400, description="E-mail e senha são obrigatórios")

    user = User.query.filter_by(email=email.lower().strip()).first()
    
    if not user or not user.check_password(password):
        return jsonify({"error": "E-mail ou senha incorretos."}), 401

    tenant = Tenant.query.get(user.tenant_id)
    if not tenant:
        return jsonify({"error": "Conta empresarial não encontrada."}), 404

    return jsonify({
        "status": "success",
        "message": "Autenticação bem-sucedida!",
        "api_key": tenant.api_key,
        "whatsapp_token": tenant.whatsapp_token,
        "tenant_type": tenant.tenant_type or 'corporativo',
        "user": {
            "name": user.name,
            "email": user.email,
            "nome_empresa": tenant.nome_empresa
        }
    }), 200
