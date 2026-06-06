import os
import psycopg2

def check_db():
    db_url = "postgresql://postgres:gsvbrcb1@34.59.48.231:5432/textstock"
    print("Conectando ao banco de dados PostgreSQL...")
    try:
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()
        print("Buscando inquilinos na tabela 'tenants'...")
        cur.execute("SELECT id, nome_empresa, api_key, status_assinatura FROM tenants LIMIT 5;")
        rows = cur.fetchall()
        for r in rows:
            print(f"ID: {r[0]} | Empresa: {r[1]} | API Key: {r[2]} | Assinatura: {r[3]}")
        cur.close()
        conn.close()
    except Exception as e:
        print("Erro ao conectar ao banco:", e)

if __name__ == "__main__":
    check_db()
