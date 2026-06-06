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
        g.lang = tenant.language or "en"
        g.currency = tenant.currency_code or "USD"
        g.timezone = tenant.timezone or "UTC"
        
        return f(*args, **kwargs)
    return decorated_function
