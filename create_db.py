import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

def create_database():
    try:
        # Conecta ao banco de dados padrão do PostgreSQL ("postgres") para criar um novo banco
        conn = psycopg2.connect(
            dbname="postgres",
            user="postgres",
            password="gsvbrcb1",
            host="34.59.48.231",
            port="5432"
        )
        
        # O PostgreSQL exige que o AUTOCOMMIT esteja ativado para executar o CREATE DATABASE
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        print("Conectado à instância. Tentando criar o banco 'textstock'...")
        cursor.execute('CREATE DATABASE textstock')
        print("Sucesso: Banco de dados 'textstock' criado!")
        
    except psycopg2.errors.DuplicateDatabase:
        print("Aviso: O banco de dados 'textstock' já existe na instância.")
    except Exception as e:
        print(f"Erro ao criar o banco de dados: {e}")
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    create_database()
