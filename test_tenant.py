from app import create_app
from app.database import get_db
import secrets

def get_or_create_tenant():
    app = create_app()
    with app.app_context():
        db = get_db()
        tenant = db.tenants.find_one({"nome_empresa": "Loja Teste"})
        if not tenant:
            api_key = "tk_" + secrets.token_hex(16)
            db.tenants.insert_one({
                "nome_empresa": "Loja Teste",
                "api_key": api_key,
                "status_assinatura": "ativo",
                "language": "pt",
                "currency_code": "BRL"
            })
            print(f"Created new tenant. API Key: {api_key}")
        else:
            print(f"Found existing tenant. API Key: {tenant.get('api_key')}")

if __name__ == '__main__':
    get_or_create_tenant()
