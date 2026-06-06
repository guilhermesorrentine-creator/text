from functools import wraps
# pyrefly: ignore [missing-import]
from flask import request, g, abort
from app.models import Tenant

def require_api_key(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        api_key = request.headers.get('X-API-Key')
        tenant_id = request.headers.get('X-Tenant-ID')
        
        if not api_key and not tenant_id:
            abort(401, description="Headers de autenticação ausentes (X-API-Key ou X-Tenant-ID)")
        
        if api_key:
            tenant = Tenant.query.filter_by(api_key=api_key).first()
        else:
            try:
                tenant = Tenant.query.get(int(tenant_id))
            except:
                tenant = None
                
        if not tenant:
            abort(401, description="API Key ou Tenant ID inválido")
            
        g.tenant_id = tenant.id
        g.tenant_type = tenant.tenant_type or 'corporativo'
        g.lang = tenant.language or "en"
        g.currency = tenant.currency_code or "BRL"
        g.timezone = tenant.timezone or "America/Sao_Paulo"
        
        return f(*args, **kwargs)
    return decorated_function

def require_corporativo(f):
    @wraps(f)
    @require_api_key
    def decorated_function(*args, **kwargs):
        if g.tenant_type != 'corporativo':
            abort(403, description="Acesso negado. Esta rota é exclusiva para contas corporativas.")
        return f(*args, **kwargs)
    return decorated_function

def require_pessoal(f):
    @wraps(f)
    @require_api_key
    def decorated_function(*args, **kwargs):
        if g.tenant_type != 'pessoal':
            abort(403, description="Acesso negado. Esta rota é exclusiva para contas pessoais.")
        return f(*args, **kwargs)
    return decorated_function
