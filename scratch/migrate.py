import os
import sys
from sqlalchemy import text
from app import create_app
from app.database import db

def run_migration():
    print("Iniciando Migração do Banco de Dados...")
    app = create_app()
    
    with app.app_context():
        try:
            print("1. Criando tabelas inexistentes via db.create_all()...")
            db.create_all()
            print("Tabelas base verificadas/criadas.")

            print("\n2. Adicionando colunas ausentes na tabela 'tenants'...")
            
            # Adiciona whatsapp_phone se não existir
            db.session.execute(text("ALTER TABLE tenants ADD COLUMN IF NOT EXISTS whatsapp_phone VARCHAR(50)"))
            print("Coluna 'whatsapp_phone' verificada/adicionada.")
            
            # Adiciona whatsapp_token se não existir
            db.session.execute(text("ALTER TABLE tenants ADD COLUMN IF NOT EXISTS whatsapp_token VARCHAR(255)"))
            print("Coluna 'whatsapp_token' verificada/adicionada.")
            
            db.session.commit()
            print("\n==================================================")
            print(" SUCESSO: Migração concluída com êxito!")
            print("==================================================")
            
        except Exception as e:
            db.session.rollback()
            print("\n==================================================")
            print(" ERRO NA MIGRAÇÃO:")
            print(e)
            print("==================================================")
            sys.exit(1)

if __name__ == "__main__":
    run_migration()
