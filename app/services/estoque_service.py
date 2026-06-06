from datetime import datetime, timezone
from app.database import db
from app.models import Product, Transaction

class InsufficientStockError(Exception):
    pass

class EstoqueService:
    @staticmethod
    def entrada_estoque(tenant_id, produto_id, quantidade, origem="DASHBOARD"):
        produto = Product.query.filter_by(id=produto_id, tenant_id=tenant_id).first()
        
        if not produto:
            raise ValueError("Product not found")
            
        produto.quantity += quantidade
        
        movimentacao = Transaction(
            tenant_id=tenant_id,
            produto_id=produto_id,
            tipo="IN",
            quantidade=quantidade,
            timestamp=datetime.now(timezone.utc)
        )
        db.session.add(movimentacao)
        db.session.commit()
        
        return {"name": produto.name, "quantity": produto.quantity}

    @staticmethod
    def saida_estoque(tenant_id, produto_id, quantidade, origem="DASHBOARD"):
        produto = Product.query.filter_by(id=produto_id, tenant_id=tenant_id).first()
        
        if not produto:
            raise ValueError("Product not found")
            
        if produto.quantity < quantidade:
            raise InsufficientStockError("Insufficient Stock")
            
        produto.quantity -= quantidade
            
        movimentacao = Transaction(
            tenant_id=tenant_id,
            produto_id=produto_id,
            tipo="OUT",
            quantidade=quantidade,
            timestamp=datetime.now(timezone.utc)
        )
        db.session.add(movimentacao)
        db.session.commit()
        
        return {"name": produto.name, "quantity": produto.quantity}
