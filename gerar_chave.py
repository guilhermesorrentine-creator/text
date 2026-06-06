import secrets
from app import create_app
from app.database import db
from app.models import Tenant

def create_tenant():
    app = create_app()
    with app.app_context():
        db.create_all()
        # Criar uma nova API Key aleatória segura
        nova_api_key = "tk_" + secrets.token_hex(16)
        
        novo_lojista = Tenant(
            nome_empresa="Minha Loja",
            api_key=nova_api_key,
            status_assinatura="ativo",
            language="pt",
            currency_code="BRL"
        )
        
        db.session.add(novo_lojista)
        db.session.commit()
        
        print("\n" + "="*50)
        print(" NOVO LOJISTA CRIADO COM SUCESSO!")
        print("="*50)
        print(f"-> Copie esta API Key: {nova_api_key}")
        print("="*50)

if __name__ == "__main__":
    create_tenant()
