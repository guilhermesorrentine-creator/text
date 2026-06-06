import datetime
from app.database import db

class Tenant(db.Model):
    __tablename__ = 'tenants'
    
    id = db.Column(db.Integer, primary_key=True)
    nome_empresa = db.Column(db.String(100), nullable=False)
    api_key = db.Column(db.String(100), unique=True, nullable=False)
    status_assinatura = db.Column(db.String(50), default='ativo')
    language = db.Column(db.String(10), default='pt')
    currency_code = db.Column(db.String(10), default='BRL')
    timezone = db.Column(db.String(50), default='America/Sao_Paulo')
    stripe_account_id = db.Column(db.String(100), nullable=True)
    stripe_customer_id = db.Column(db.String(100), nullable=True)
    plaid_access_token = db.Column(db.String(255), nullable=True)
    plaid_item_id = db.Column(db.String(255), nullable=True)
    whatsapp_token = db.Column(db.String(255), nullable=True)
    whatsapp_phone = db.Column(db.String(50), nullable=True)
    tenant_type = db.Column(db.String(20), default='corporativo') # 'corporativo' ou 'pessoal'
    
    # FK Lógica para sincronização com o banco do Next.js (Prisma 'User' table)
    cobrapi_user_id = db.Column(db.String(100), nullable=True, unique=True)

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('tenants.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(50), default='admin')
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    tenant = db.relationship('Tenant', backref=db.backref('users', lazy=True))

    def set_password(self, password):
        from werkzeug.security import generate_password_hash
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        from werkzeug.security import check_password_hash
        return check_password_hash(self.password_hash, password)

class Product(db.Model):
    __tablename__ = 'produtos'
    
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('tenants.id'), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    sku = db.Column(db.String(50), nullable=False)
    quantity = db.Column(db.Integer, default=0)
    cost_price = db.Column(db.Float, default=0.0)
    selling_price = db.Column(db.Float, default=0.0)
    
    tenant = db.relationship('Tenant', backref=db.backref('produtos', lazy=True))

class Transaction(db.Model):
    __tablename__ = 'movimentacoes'
    
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('tenants.id'), nullable=False)
    produto_id = db.Column(db.Integer, db.ForeignKey('produtos.id'), nullable=False)
    tipo = db.Column(db.String(10), nullable=False) # 'IN' or 'OUT'
    quantidade = db.Column(db.Integer, nullable=False)
    valor_unitario = db.Column(db.Float, nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    tenant = db.relationship('Tenant', backref=db.backref('movimentacoes', lazy=True))
    produto = db.relationship('Product', backref=db.backref('movimentacoes', lazy=True))

class BankTransaction(db.Model):
    __tablename__ = 'bank_transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('tenants.id'), nullable=False)
    
    # Provedor que originou a transação (ex: 'plaid', 'pluggy', 'inter', 'stripe', 'asaas', 'xero')
    provider = db.Column(db.String(50), nullable=True)
    
    # ID unificado da transação no provedor externo
    external_transaction_id = db.Column(db.String(255), unique=True, nullable=True)
    
    plaid_transaction_id = db.Column(db.String(100), unique=True, nullable=True)
    stripe_payment_intent_id = db.Column(db.String(100), unique=True, nullable=True)
    stripe_balance_tx_id = db.Column(db.String(100), unique=True, nullable=True)
    stripe_transaction_id = db.Column(db.String(100), nullable=True)
    amount = db.Column(db.Float, nullable=False)
    net = db.Column(db.Float, nullable=True)
    fee = db.Column(db.Float, nullable=True)
    currency = db.Column(db.String(10), nullable=False)
    name = db.Column(db.String(255), nullable=True)
    date = db.Column(db.String(50), nullable=True)
    status = db.Column(db.String(50), default='CONFIRMED')
    type = db.Column(db.String(50), nullable=False) # 'RECEIPT' or 'EXPENSE'
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    tenant = db.relationship('Tenant', backref=db.backref('bank_transactions', lazy=True))

class TenantBankConnection(db.Model):
    __tablename__ = 'tenant_bank_connections'
    
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('tenants.id'), nullable=False)
    provider_name = db.Column(db.String(50), nullable=False)  # 'plaid', 'pluggy', 'inter'
    encrypted_access_token = db.Column(db.Text, nullable=False)
    external_connection_id = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(50), default='ACTIVE')  # 'ACTIVE', 'ERROR', 'REVOKED'
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    
    tenant = db.relationship('Tenant', backref=db.backref('bank_connections', lazy=True))

class ExternalIntegration(db.Model):
    __tablename__ = 'external_integrations'
    
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('tenants.id'), nullable=False)
    platform = db.Column(db.String(50), nullable=False)  # 'ASAAS', 'XERO'
    encrypted_credentials = db.Column(db.Text, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    sync_mode = db.Column(db.String(50), default='BIDIRECTIONAL')  # 'BIDIRECTIONAL', 'OUTBOUND_ONLY'
    last_sync = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    
    tenant = db.relationship('Tenant', backref=db.backref('external_integrations', lazy=True))
