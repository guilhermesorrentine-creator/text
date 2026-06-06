import os
import datetime
import logging
from abc import ABC, abstractmethod
# pyrefly: ignore [missing-import]
from cryptography.fernet import Fernet
# pyrefly: ignore [missing-import]
import plaid
# pyrefly: ignore [missing-import]
from plaid.api import plaid_api
# pyrefly: ignore [missing-import]
from plaid.model.item_public_token_exchange_request import ItemPublicTokenExchangeRequest
# pyrefly: ignore [missing-import]
from plaid.model.transactions_get_request import TransactionsGetRequest
# pyrefly: ignore [missing-import]
from plaid.model.link_token_create_request import LinkTokenCreateRequest
# pyrefly: ignore [missing-import]
from plaid.model.link_token_create_request_user import LinkTokenCreateRequestUser
# pyrefly: ignore [missing-import]
from plaid.model.products import Products
# pyrefly: ignore [missing-import]
from plaid.model.country_code import CountryCode

from app.database import db
from app.models import Tenant, BankTransaction, TenantBankConnection

logger = logging.getLogger(__name__)

# --- CONFIGURAÇÃO DE SEGURANÇA E CRIPTOGRAFIA ---
CRYPTO_KEY = os.environ.get('ENCRYPTION_KEY')
if not CRYPTO_KEY:
    CRYPTO_KEY = Fernet.generate_key()

cipher_suite = Fernet(CRYPTO_KEY)

def encrypt_token(token: str) -> str:
    key = CRYPTO_KEY.encode('utf-8') if isinstance(CRYPTO_KEY, str) else CRYPTO_KEY
    return Fernet(key).encrypt(token.encode('utf-8')).decode('utf-8')

def decrypt_token(encrypted_token: str) -> str:
    key = CRYPTO_KEY.encode('utf-8') if isinstance(CRYPTO_KEY, str) else CRYPTO_KEY
    return Fernet(key).decrypt(encrypted_token.encode('utf-8')).decode('utf-8')


# --- INTERFACE ABSTRATA PARA CONECTORES BANCÁRIOS ---
class BankConnectorAdapter(ABC):

    @abstractmethod
    def create_link_token(self, tenant_id: str) -> str:
        """Inicializa a sessão do widget de autenticação no frontend."""
        pass

    @abstractmethod
    def exchange_public_token(self, tenant_id: str, public_token: str) -> dict:
        """Troca o token público do frontend pelas chaves permanentes de acesso."""
        pass

    @abstractmethod
    def fetch_transactions(self, access_token: str, start_date: datetime.date, end_date: datetime.date) -> list:
        """Busca as transações financeiras brutas e as normaliza."""
        pass


# --- ADAPTADOR CONCRETO: PLAID (MERCADO GLOBAL) ---
class PlaidAdapter(BankConnectorAdapter):
    def __init__(self):
        self.client_id = os.environ.get('PLAID_CLIENT_ID')
        self.secret = os.environ.get('PLAID_SECRET')
        self.env = os.environ.get('PLAID_ENV', 'sandbox')

        if self.env == 'production':
            host = plaid.Environment.Production
        elif self.env == 'development':
            host = plaid.Environment.Development
        else:
            host = plaid.Environment.Sandbox

        configuration = plaid.Configuration(
            host=host,
            api_key={
                'clientId': self.client_id,
                'secret': self.secret,
            }
        )
        self.api_client = plaid.ApiClient(configuration)
        self.client = plaid_api.PlaidApi(self.api_client)

    def create_link_token(self, tenant_id: str) -> str:
        request = LinkTokenCreateRequest(
            products=[Products('transactions')],
            client_name="TextStock",
            country_codes=[CountryCode('US'), CountryCode('GB'), CountryCode('ES'), CountryCode('BR')],
            language='en',
            user=LinkTokenCreateRequestUser(client_user_id=str(tenant_id))
        )
        try:
            response = self.client.link_token_create(request)
            return response['link_token']
        except plaid.ApiException as e:
            logger.error(f"Plaid Link Token Error: {e}")
            raise e

    def exchange_public_token(self, tenant_id: str, public_token: str) -> dict:
        request = ItemPublicTokenExchangeRequest(public_token=public_token)
        try:
            response = self.client.item_public_token_exchange(request)
            return {
                "access_token": response['access_token'],
                "connection_id": response['item_id']
            }
        except plaid.ApiException as e:
            logger.error(f"Plaid Exchange Error: {e}")
            raise e

    def fetch_transactions(self, access_token: str, start_date: datetime.date, end_date: datetime.date) -> list:
        try:
            request = TransactionsGetRequest(
                access_token=access_token,
                start_date=start_date,
                end_date=end_date,
            )
            response = self.client.transactions_get(request)
            transactions = response['transactions']

            normalized = []
            for txn in transactions:
                # Plaid retorna quantia positiva para despesas e negativa para recebimentos
                normalized.append({
                    "external_id": txn['transaction_id'],
                    "amount": txn['amount'],
                    "currency": txn.get('iso_currency_code') or txn.get('unofficial_currency_code') or 'USD',
                    "name": txn['name'],
                    "date": txn['date'].isoformat() if hasattr(txn['date'], 'isoformat') else str(txn['date']),
                    "type": "EXPENSE" if txn['amount'] > 0 else "RECEIPT"
                })
            return normalized
        except plaid.ApiException as e:
            logger.error(f"Plaid Fetch Transactions Error: {e}")
            raise e


# --- ADAPTADOR CONCRETO: PLUGGY (MERCADO NACIONAL BRASIL) ---
class PluggyAdapter(BankConnectorAdapter):
    def __init__(self):
        self.client_id = os.environ.get('PLUGGY_CLIENT_ID', 'dummy_client_id')
        self.client_secret = os.environ.get('PLUGGY_SECRET', 'dummy_secret')
        self.base_url = "https://api.pluggy.ai"

    def _get_api_key(self) -> str:
        # Mock de conexão em ambiente de desenvolvimento caso credenciais não estejam configuradas
        if self.client_id == 'dummy_client_id':
            return "dummy_api_key"
        import requests
        try:
            payload = {"clientId": self.client_id, "clientSecret": self.client_secret}
            response = requests.post(f"{self.base_url}/auth", json=payload, timeout=10)
            response.raise_for_status()
            return response.json().get("apiKey")
        except Exception as e:
            logger.error(f"Pluggy Authentication Error: {e}")
            return "dummy_api_key"

    def create_link_token(self, tenant_id: str) -> str:
        if self.client_id == 'dummy_client_id':
            return "dummy_pluggy_connect_token"
        import requests
        api_key = self._get_api_key()
        headers = {"X-API-KEY": api_key}
        try:
            response = requests.post(f"{self.base_url}/connect_token", headers=headers, timeout=10)
            response.raise_for_status()
            return response.json().get("accessToken")
        except Exception as e:
            logger.error(f"Pluggy Connect Token Error: {e}")
            raise e

    def exchange_public_token(self, tenant_id: str, public_token: str) -> dict:
        # A Pluggy não necessita de troca de token; o connection_id é enviado direto do frontend widget
        return {
            "access_token": public_token,
            "connection_id": public_token
        }

    def fetch_transactions(self, access_token: str, start_date: datetime.date, end_date: datetime.date) -> list:
        if access_token.startswith("dummy_") or "mock" in access_token:
            # Mock de transações para fins de sandbox e validação interna
            return [
                {
                    "external_id": "tx_pluggy_mock_1",
                    "amount": 250.00,
                    "currency": "BRL",
                    "name": "Supermercado Pão de Açúcar",
                    "date": datetime.date.today().isoformat(),
                    "type": "EXPENSE"
                },
                {
                    "external_id": "tx_pluggy_mock_2",
                    "amount": -1200.00,
                    "currency": "BRL",
                    "name": "Pix Recebido - Carlos Souza",
                    "date": datetime.date.today().isoformat(),
                    "type": "RECEIPT"
                }
            ]
            
        import requests
        api_key = self._get_api_key()
        headers = {"X-API-KEY": api_key}
        params = {
            "connectionId": access_token,
            "from": start_date.isoformat(),
            "to": end_date.isoformat()
        }
        try:
            response = requests.get(f"{self.base_url}/transactions", headers=headers, params=params, timeout=10)
            response.raise_for_status()
            results = response.json().get("results", [])

            normalized = []
            for txn in results:
                amount = float(txn['amount'])
                # Pluggy envia débito como negativo e crédito como positivo.
                # Para manter a paridade com o banco Plaid do TextStock,Expense deve ser positivo no banco.
                normalized.append({
                    "external_id": txn['id'],
                    "amount": abs(amount) if amount < 0 else -amount,
                    "currency": txn.get('currencyCode', 'BRL'),
                    "name": txn['description'],
                    "date": txn['date'][:10],
                    "type": "EXPENSE" if amount < 0 else "RECEIPT"
                })
            return normalized
        except Exception as e:
            logger.error(f"Pluggy Fetch Transactions Error: {e}")
            raise e


# --- ADAPTADOR CONCRETO: BELVO (MERCADO LATAM) ---
class BelvoAdapter(BankConnectorAdapter):
    def __init__(self):
        self.secret_id = os.environ.get('BELVO_SECRET_ID', 'dummy_id')
        self.secret_password = os.environ.get('BELVO_SECRET_PASSWORD', 'dummy_password')
        self.base_url = "https://sandbox.belvo.com/api"

    def create_link_token(self, tenant_id: str) -> str:
        if self.secret_id == 'dummy_id':
            return "dummy_belvo_link_token"
        import requests
        try:
            payload = {"scopes": "read_institutions,write_links,read_accounts,read_transactions"}
            response = requests.post(
                f"{self.base_url}/tokens/",
                json=payload,
                auth=(self.secret_id, self.secret_password),
                timeout=10
            )
            response.raise_for_status()
            return response.json().get("access")
        except Exception as e:
            logger.error(f"Belvo Connect Token Error: {e}")
            raise e

    def exchange_public_token(self, tenant_id: str, public_token: str) -> dict:
        return {
            "access_token": public_token,
            "connection_id": public_token
        }

    def fetch_transactions(self, access_token: str, start_date: datetime.date, end_date: datetime.date) -> list:
        if access_token.startswith("dummy_") or "mock" in access_token:
            return [
                {
                    "external_id": "tx_belvo_mock_1",
                    "amount": 150.00,
                    "currency": "BRL",
                    "name": "Posto Shell - Gasolina",
                    "date": datetime.date.today().isoformat(),
                    "type": "EXPENSE"
                },
                {
                    "external_id": "tx_belvo_mock_2",
                    "amount": 2500.00,
                    "currency": "BRL",
                    "name": "Salário - Empresa XYZ",
                    "date": datetime.date.today().isoformat(),
                    "type": "RECEIPT"
                }
            ]
        # Belvo implementation for fetching transactions would go here
        return []

# --- ADAPTADOR FACTORY ---
class BankConnectorFactory:
    @staticmethod
    def get_adapter(provider_name: str) -> BankConnectorAdapter:
        if provider_name == 'plaid':
            return PlaidAdapter()
        elif provider_name == 'pluggy':
            return PluggyAdapter()
        elif provider_name == 'belvo':
            return BelvoAdapter()
        else:
            raise ValueError(f"Provedor bancário não suportado: {provider_name}")

# --- SERVIÇO ORQUESTRADOR PRINCIPAL DE CONCILIAÇÃO BANCÁRIA ---
class BankSyncService:

    @staticmethod
    def encrypt_token(token: str) -> str:
        return encrypt_token(token)

    @staticmethod
    def decrypt_token(encrypted_token: str) -> str:
        return decrypt_token(encrypted_token)

    @staticmethod
    def create_link_token(tenant_id: str, provider_name: str = 'plaid') -> str:
        """Gera a sessão de conexão (Link Token ou Connect Token) para o frontend."""
        adapter = BankConnectorFactory.get_adapter(provider_name)
        return adapter.create_link_token(tenant_id)

    @staticmethod
    def exchange_public_token(tenant_id: str, public_token: str, provider_name: str = 'plaid') -> bool:
        """Realiza a troca e salva as credenciais de forma modular."""
        adapter = BankConnectorFactory.get_adapter(provider_name)
        credentials = adapter.exchange_public_token(tenant_id, public_token)
        encrypted_token = encrypt_token(credentials["access_token"])

        # Cria ou atualiza a conexão dedicada do lojista
        conn = TenantBankConnection.query.filter_by(
            tenant_id=int(tenant_id),
            provider_name=provider_name,
            external_connection_id=credentials["connection_id"]
        ).first()

        if not conn:
            conn = TenantBankConnection(
                tenant_id=int(tenant_id),
                provider_name=provider_name,
                encrypted_access_token=encrypted_token,
                external_connection_id=credentials["connection_id"]
            )
            db.session.add(conn)
        else:
            conn.encrypted_access_token = encrypted_token
            conn.status = "ACTIVE"

        # Mantém retrocompatibilidade atualizando também os campos legados se for Plaid
        if provider_name == 'plaid':
            tenant = Tenant.query.get(int(tenant_id))
            if tenant:
                tenant.plaid_access_token = encrypted_token
                tenant.plaid_item_id = credentials["connection_id"]

        db.session.commit()
        return True

    @staticmethod
    def sync_transactions(tenant_id: str) -> bool:
        """Sincroniza transações bancárias de todas as conexões modulares e legadas do tenant."""
        # 1. Busca conexões ativas na tabela unificada TenantBankConnection
        connections = TenantBankConnection.query.filter_by(tenant_id=int(tenant_id), status="ACTIVE").all()

        # 2. Se nenhuma conexão modular for encontrada, verifica credenciais legadas do Plaid no Tenant (Retrocompatibilidade)
        if not connections:
            tenant = Tenant.query.get(int(tenant_id))
            if tenant and tenant.plaid_access_token:
                # Registra automaticamente a conexão legada na nova tabela de conexões modulares
                legacy_conn = TenantBankConnection(
                    tenant_id=tenant.id,
                    provider_name='plaid',
                    encrypted_access_token=tenant.plaid_access_token,
                    external_connection_id=tenant.plaid_item_id or "legacy_plaid"
                )
                db.session.add(legacy_conn)
                db.session.commit()
                connections = [legacy_conn]

        if not connections:
            logger.warning(f"Nenhuma conta bancária conectada para o tenant {tenant_id}.")
            return False

        start_date = (datetime.datetime.now() - datetime.timedelta(days=30)).date()
        end_date = datetime.datetime.now().date()

        for conn in connections:
            try:
                adapter = BankConnectorFactory.get_adapter(conn.provider_name)
                access_token = decrypt_token(conn.encrypted_access_token)
                
                transactions = adapter.fetch_transactions(access_token, start_date, end_date)

                for txn in transactions:
                    # Checagem dupla de segurança contra duplicidades (usando novo ID único ou ID legado)
                    existing = BankTransaction.query.filter(
                        db.or_(
                            db.and_(
                                BankTransaction.provider == conn.provider_name,
                                BankTransaction.external_transaction_id == txn['external_id']
                            ),
                            BankTransaction.plaid_transaction_id == txn['external_id']
                        )
                    ).first()

                    if not existing:
                        new_txn = BankTransaction(
                            tenant_id=conn.tenant_id,
                            provider=conn.provider_name,
                            external_transaction_id=txn['external_id'],
                            plaid_transaction_id=txn['external_id'] if conn.provider_name == 'plaid' else None,
                            amount=txn['amount'],
                            currency=txn['currency'],
                            name=txn['name'],
                            date=txn['date'],
                            status="CONFIRMED",
                            type=txn['type']
                        )
                        db.session.add(new_txn)
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                logger.error(f"Falha na sincronização bancária da conexão {conn.id} ({conn.provider_name}) do tenant {tenant_id}: {e}")
                
        return True

    @staticmethod
    def handle_webhook(webhook_payload: dict):
        """Webhooks de eventos assíncronos de transações bancárias (Plaid e Pluggy)."""
        webhook_type = webhook_payload.get('webhook_type')
        webhook_code = webhook_payload.get('webhook_code')
        item_id = webhook_payload.get('item_id')

        # Se for do Plaid
        if item_id:
            conn = TenantBankConnection.query.filter_by(provider_name='plaid', external_connection_id=item_id).first()
            if not conn:
                tenant = Tenant.query.filter_by(plaid_item_id=item_id).first()
                if tenant:
                    # Converte no fluxo de webhook caso ainda não mapeado na nova tabela
                    conn = TenantBankConnection(
                        tenant_id=tenant.id,
                        provider_name='plaid',
                        encrypted_access_token=tenant.plaid_access_token,
                        external_connection_id=item_id
                    )
                    db.session.add(conn)
                    db.session.commit()
            
            if conn:
                if webhook_type == 'TRANSACTIONS':
                    if webhook_code in ['DEFAULT_UPDATE', 'INITIAL_UPDATE', 'HISTORICAL_UPDATE']:
                        BankSyncService.sync_transactions(str(conn.tenant_id))
                    elif webhook_code == 'TRANSACTIONS_REMOVED':
                        removed = webhook_payload.get('removed_transactions', [])
                        for tx_id in removed:
                            BankTransaction.query.filter(
                                db.or_(
                                    db.and_(
                                        BankTransaction.provider == 'plaid',
                                        BankTransaction.external_transaction_id == tx_id
                                    ),
                                    BankTransaction.plaid_transaction_id == tx_id
                                )
                            ).delete()
                        db.session.commit()
