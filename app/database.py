# pyrefly: ignore [missing-import]
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def init_db(app):
    db.init_app(app)
    with app.app_context():
        db.create_all()
        # Garantir que a coluna tenant_type exista de forma segura e retrocompatível
        try:
            db.session.execute(db.text("ALTER TABLE tenants ADD COLUMN tenant_type VARCHAR(20) DEFAULT 'corporativo'"))
            db.session.commit()
        except Exception:
            db.session.rollback()

def get_db():
    return db
