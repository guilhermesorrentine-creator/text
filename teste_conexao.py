import sys
from sqlalchemy import text
from app import create_app
from app.database import db

def testar_conexao():
    print("Iniciando aplicativo Flask para teste de conexão...")
    app = create_app()
    
    with app.app_context():
        try:
            print("Tentando realizar comunicação com o banco de dados via SQLAlchemy...")
            
            # Query nativa super simples (funciona em qualquer banco relacional)
            resultado = db.session.execute(text("SELECT 1")).scalar()
            
            # Query do ORM na tabela que acabamos de criar
            from app.models import Tenant
            total_lojistas = Tenant.query.count()
            
            print("\n" + "="*50)
            print(" SUCESSO: O Backend e o Banco estão 100% Integrados!")
            print("="*50)
            print(f"-> A resposta do banco de dados para SELECT 1 foi: {resultado}")
            print(f"-> Existem {total_lojistas} Lojista(s) registrado(s) na tabela 'tenant'.")
            print("==================================================")
            
        except Exception as e:
            print("\n" + "="*50)
            print(" ERRO DE CONEXÃO: Falha ao integrar com o banco!")
            print("="*50)
            print("Detalhes Técnicos do Erro:")
            print(e)
            print("==================================================")
            sys.exit(1)

if __name__ == "__main__":
    testar_conexao()
