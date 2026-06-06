import os
import datetime
import logging
from abc import ABC, abstractmethod
# pyrefly: ignore [missing-import]
from cryptography.fernet import Fernet
from app.database import db
from app.models import Tenant, BankTransaction, ExternalIntegration

logger = logging.getLogger(__name__)

# --- AUXILIARES DE CRIPTOGRAFIA ---
CRYPTO_KEY = os.environ.get('ENCRYPTION_KEY')
if not CRYPTO_KEY:
    CRYPTO_KEY = Fernet.generate_key()

def decrypt_credentials(encrypted_data: str) -> str:
    key = CRYPTO_KEY.encode('utf-8') if isinstance(CRYPTO_KEY, str) else CRYPTO_KEY
    return Fernet(key).decrypt(encrypted_data.encode('utf-8')).decode('utf-8')

def encrypt_credentials(raw_data: str) -> str:
    key = CRYPTO_KEY.encode('utf-8') if isinstance(CRYPTO_KEY, str) else CRYPTO_KEY
    return Fernet(key).encrypt(raw_data.encode('utf-8')).decode('utf-8')


# --- INTERFACE BASE (CONTRATO) PARA ADAPTADORES DE ERP E FATURAMENTO ---
class FinancialAdapter(ABC):

    @abstractmethod
    def push_transaction(self, tenant_id: str, transaction_data: dict) -> dict:
        """Envia movimentação financeira local para a plataforma externa."""
        pass

    @abstractmethod
    def pull_transactions(self, tenant_id: str, start_date: datetime.date) -> list:
        """Busca transações externas para conciliar no TextStock."""
        pass

    @abstractmethod
    def handle_webhook(self, tenant_id: str, payload: dict) -> dict:
        """Traduz payloads de webhook da plataforma em um formato de transação genérico."""
        pass


# --- ADAPTADOR CONCRETO: ASAAS (MERCADO BRASIL) ---
class AsaasAdapter(FinancialAdapter):
    def __init__(self):
        self.base_url = "https://sandbox.asaas.com/api/v3"  # Sandbox por padrão
        self.api_key = os.environ.get('ASAAS_API_KEY', 'dummy_asaas_key')

    def _get_headers(self, tenant_id: str) -> dict:
        # Busca chave personalizada do tenant se houver, senão usa padrão do .env
        integration = ExternalIntegration.query.filter_by(
            tenant_id=int(tenant_id), platform='ASAAS', is_active=True
        ).first()
        
        token = self.api_key
        if integration:
            token = decrypt_credentials(integration.encrypted_credentials)
            self.base_url = "https://api.asaas.com/v3"  # Produção se configurado pelo tenant

        return {
            "access_token": token,
            "Content-Type": "application/json"
        }

    def push_transaction(self, tenant_id: str, transaction_data: dict) -> dict:
        """Cria uma cobrança Pix/Boleto no Asaas para o cliente final."""
        import requests
        headers = self._get_headers(tenant_id)
        
        # Payload de cobrança padrão Asaas
        payload = {
            "customer": transaction_data.get("customer_id", "cus_000000000001"), # Cliente fictício do sandbox
            "billingType": transaction_data.get("billing_type", "PIX"),
            "value": transaction_data.get("value", 10.0),
            "dueDate": (datetime.date.today() + datetime.timedelta(days=1)).isoformat(),
            "description": f"Venda de {transaction_data.get('product_name')} - TextStock",
            "externalReference": transaction_data.get("transaction_id")
        }

        # Em caso de chaves mockadas, simula retorno com sucesso imediato
        if headers["access_token"] == 'dummy_asaas_key':
            return {
                "success": True,
                "billing_id": f"pay_asaas_mock_{datetime.datetime.now().timestamp()}",
                "payment_url": "https://sandbox.asaas.com/c/mock_payment_url",
                "invoice_status": "PENDING"
            }

        try:
            # Verifica se o cliente existe ou cadastra, omitido por brevidade
            response = requests.post(f"{self.base_url}/payments", json=payload, headers=headers, timeout=10)
            response.raise_for_status()
            res_data = response.json()
            return {
                "success": True,
                "billing_id": res_data.get("id"),
                "payment_url": res_data.get("invoiceUrl"),
                "invoice_status": res_data.get("status")
            }
        except Exception as e:
            logger.error(f"Asaas push payment error for tenant {tenant_id}: {e}")
            raise e

    def pull_transactions(self, tenant_id: str, start_date: datetime.date) -> list:
        """Consulta cobranças liquidadas recentemente para fins de conciliação."""
        import requests
        headers = self._get_headers(tenant_id)
        if headers["access_token"] == 'dummy_asaas_key':
            return []

        try:
            params = {"status": "RECEIVED", "dateCreated[ge]": start_date.isoformat()}
            response = requests.get(f"{self.base_url}/payments", headers=headers, params=params, timeout=10)
            response.raise_for_status()
            payments = response.json().get("data", [])

            normalized = []
            for pay in payments:
                normalized.append({
                    "external_id": pay["id"],
                    "amount": pay["value"],
                    "net": pay.get("netValue", pay["value"]),
                    "fee": pay.get("value", 0.0) - pay.get("netValue", pay["value"]),
                    "currency": "BRL",
                    "name": f"Recebimento Asaas - Ref: {pay.get('externalReference')}",
                    "date": pay.get("paymentDate", pay.get("clientPaymentDate", "")),
                    "status": "CONFIRMED",
                    "type": "RECEIPT"
                })
            return normalized
        except Exception as e:
            logger.error(f"Asaas pull transactions error: {e}")
            raise e

    def handle_webhook(self, tenant_id: str, payload: dict) -> dict:
        """Trata o webhook disparado pelo Asaas confirmando o recebimento do pagamento."""
        event = payload.get("event")
        payment = payload.get("payment", {})

        if event in ["PAYMENT_RECEIVED", "PAYMENT_CONFIRMED"]:
            return {
                "status": "success",
                "event_type": event,
                "external_id": payment.get("id"),
                "amount": float(payment.get("value", 0.0)),
                "net": float(payment.get("netValue", 0.0)),
                "fee": float(payment.get("value", 0.0)) - float(payment.get("netValue", 0.0)),
                "currency": "BRL",
                "name": f"Pix Recebido Asaas - Ref: {payment.get('externalReference')}",
                "date": payment.get("paymentDate") or datetime.date.today().isoformat(),
                "type": "RECEIPT",
                "action": "CONFIRM_STOCK_SALE"
            }
        return {"status": "ignored", "event_type": event}


# --- ADAPTADOR CONCRETO: XERO (MERCADO GLOBAL) ---
class XeroAdapter(FinancialAdapter):
    def __init__(self):
        self.base_url = "https://api.xero.com/api.xro/2.0"
        self.client_id = os.environ.get('XERO_CLIENT_ID', 'dummy_xero_id')
        self.client_secret = os.environ.get('XERO_SECRET', 'dummy_xero_secret')

    def _get_access_token(self, tenant_id: str) -> str:
        # Recupera as credenciais criptografadas de OAuth do banco de dados
        integration = ExternalIntegration.query.filter_by(
            tenant_id=int(tenant_id), platform='XERO', is_active=True
        ).first()

        if not integration or self.client_id == 'dummy_xero_id':
            return "dummy_xero_access_token"

        import json
        import requests
        creds = json.loads(decrypt_credentials(integration.encrypted_credentials))
        
        # Verifica se o access_token está expirado (Xero expira em 30 min)
        expires_at = creds.get("expires_at", 0)
        now = datetime.datetime.now().timestamp()
        
        if now >= expires_at - 60:  # Margem de segurança de 60s
            # Renovação automática usando refresh_token
            try:
                payload = {
                    "grant_type": "refresh_token",
                    "refresh_token": creds.get("refresh_token")
                }
                auth_res = requests.post(
                    "https://identity.xero.com/connect/token",
                    data=payload,
                    auth=(self.client_id, self.client_secret),
                    timeout=10
                )
                auth_res.raise_for_status()
                token_data = auth_res.json()
                
                # Atualiza credenciais no banco
                creds["access_token"] = token_data["access_token"]
                creds["refresh_token"] = token_data.get("refresh_token", creds["refresh_token"])
                creds["expires_at"] = now + token_data["expires_in"]
                
                integration.encrypted_credentials = encrypt_credentials(json.dumps(creds))
                db.session.commit()
                
                logger.info(f"Token do Xero renovado automaticamente para o tenant {tenant_id}")
            except Exception as e:
                logger.error(f"Erro ao renovar token OAuth do Xero para tenant {tenant_id}: {e}")
                raise e
                
        return creds.get("access_token")

    def push_transaction(self, tenant_id: str, transaction_data: dict) -> dict:
        """Cria rascunho de Fatura (Draft Invoice) no Xero."""
        access_token = self._get_access_token(tenant_id)
        if access_token == "dummy_xero_access_token":
            return {
                "success": True,
                "invoice_id": f"xero_inv_mock_{datetime.datetime.now().timestamp()}",
                "status": "DRAFT"
            }

        import requests
        # Recupera tenant_id do Xero obtido no OAuth handshake
        integration = ExternalIntegration.query.filter_by(
            tenant_id=int(tenant_id), platform='XERO', is_active=True
        ).first()
        import json
        creds = json.loads(decrypt_credentials(integration.encrypted_credentials))
        xero_tenant_id = creds.get("xero_tenant_id")

        headers = {
            "Authorization": f"Bearer {access_token}",
            "xero-tenant-id": xero_tenant_id,
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

        # Estrutura padrão de Invoice do Xero
        payload = {
            "Invoices": [{
                "Type": "ACCREC",  # Contas a receber (venda)
                "Contact": {"Name": transaction_data.get("customer_name", "Cliente Geral")},
                "LineItems": [{
                    "Description": f"Venda de {transaction_data.get('product_name')}",
                    "Quantity": transaction_data.get("quantity", 1),
                    "UnitAmount": transaction_data.get("unit_price", 10.0),
                    "AccountCode": "200"  # Código contábil de receitas
                }],
                "Status": "DRAFT",
                "Reference": transaction_data.get("transaction_id")
            }]
        }

        try:
            response = requests.post(f"{self.base_url}/Invoices", json=payload, headers=headers, timeout=10)
            response.raise_for_status()
            invoice = response.json().get("Invoices", [{}])[0]
            return {
                "success": True,
                "invoice_id": invoice.get("InvoiceID"),
                "status": invoice.get("Status")
            }
        except Exception as e:
            logger.error(f"Xero Invoice creation error: {e}")
            raise e

    def pull_transactions(self, tenant_id: str, start_date: datetime.date) -> list:
        """Importa faturas pagas e reconciliadas recentemente do Xero."""
        access_token = self._get_access_token(tenant_id)
        if access_token == "dummy_xero_access_token":
            return []

        import requests
        integration = ExternalIntegration.query.filter_by(
            tenant_id=int(tenant_id), platform='XERO', is_active=True
        ).first()
        import json
        creds = json.loads(decrypt_credentials(integration.encrypted_credentials))
        xero_tenant_id = creds.get("xero_tenant_id")

        headers = {
            "Authorization": f"Bearer {access_token}",
            "xero-tenant-id": xero_tenant_id,
            "Accept": "application/json"
        }
        
        # Filtra por faturas pagas (PAID) criadas a partir do start_date
        params = {
            "Statuses": "PAID",
            "where": f"Date >= DateTime({start_date.year},{start_date.month},{start_date.day})"
        }

        try:
            response = requests.get(f"{self.base_url}/Invoices", headers=headers, params=params, timeout=10)
            response.raise_for_status()
            invoices = response.json().get("Invoices", [])

            normalized = []
            for inv in invoices:
                normalized.append({
                    "external_id": inv["InvoiceID"],
                    "amount": inv["Total"],
                    "net": inv["Total"],
                    "fee": 0.0,
                    "currency": inv.get("CurrencyCode", "USD"),
                    "name": f"Xero Invoice Sincronizada - Ref: {inv.get('Reference')}",
                    "date": inv.get("FullyPaidOnDate", inv.get("Date", "")),
                    "status": "RECONCILED",
                    "type": "RECEIPT"
                })
            return normalized
        except Exception as e:
            logger.error(f"Xero pull transactions error: {e}")
            raise e

    def handle_webhook(self, tenant_id: str, payload: dict) -> dict:
        """Processamento de webhook de contabilidade da Xero."""
        # A Xero envia webhooks de alteração de estado dos recursos (Invoices)
        events = payload.get("events", [])
        for evt in events:
            if evt.get("eventCategory") == "INVOICE" and evt.get("eventType") == "UPDATE":
                return {
                    "status": "success",
                    "event_type": "INVOICE_UPDATE",
                    "external_id": evt.get("resourceId"),
                    "action": "TRIGGER_CONCILIATION_PULL"
                }
        return {"status": "ignored"}


# --- ADAPTADOR CONCRETO: MERCADO PAGO ---
class MercadoPagoAdapter(FinancialAdapter):
    def __init__(self):
        self.access_token = os.environ.get('MP_ACCESS_TOKEN', 'dummy_mp_token')
        self.base_url = "https://api.mercadopago.com/v1"

    def push_transaction(self, tenant_id: str, transaction_data: dict) -> dict:
        return {
            "success": True,
            "billing_id": f"pay_mp_mock_{datetime.datetime.now().timestamp()}",
            "payment_url": "https://sandbox.mercadopago.com/mock",
            "invoice_status": "pending"
        }

    def pull_transactions(self, tenant_id: str, start_date: datetime.date) -> list:
        return []

    def handle_webhook(self, tenant_id: str, payload: dict) -> dict:
        action = payload.get("action")
        if action == "payment.created" or action == "payment.updated":
            data = payload.get("data", {})
            return {
                "status": "success",
                "event_type": action,
                "external_id": data.get("id"),
                "amount": float(data.get("transaction_amount", 0.0)),
                "net": float(data.get("net_received_amount", 0.0)),
                "fee": float(data.get("fee_details", [{}])[0].get("amount", 0.0)),
                "currency": data.get("currency_id", "BRL"),
                "name": f"MercadoPago Ref: {data.get('external_reference')}",
                "date": data.get("date_approved", datetime.date.today().isoformat()),
                "type": "RECEIPT",
                "action": "CONFIRM_STOCK_SALE"
            }
        return {"status": "ignored"}


# --- ADAPTADOR CONCRETO: STRIPE ---
class StripeAdapter(FinancialAdapter):
    def __init__(self):
        self.api_key = os.environ.get('STRIPE_API_KEY', 'dummy_stripe_key')

    def push_transaction(self, tenant_id: str, transaction_data: dict) -> dict:
        return {
            "success": True,
            "billing_id": f"pay_stripe_mock_{datetime.datetime.now().timestamp()}",
            "payment_url": "https://sandbox.stripe.com/mock",
            "invoice_status": "open"
        }

    def pull_transactions(self, tenant_id: str, start_date: datetime.date) -> list:
        return []

    def handle_webhook(self, tenant_id: str, payload: dict) -> dict:
        event_type = payload.get("type")
        if event_type == "payment_intent.succeeded":
            obj = payload.get("data", {}).get("object", {})
            return {
                "status": "success",
                "event_type": event_type,
                "external_id": obj.get("id"),
                "amount": float(obj.get("amount", 0)) / 100.0,
                "net": float(obj.get("amount_received", 0)) / 100.0,
                "fee": 0.0,
                "currency": obj.get("currency", "brl").upper(),
                "name": f"Stripe Ref: {obj.get('description', 'Pagamento')}",
                "date": datetime.date.today().isoformat(),
                "type": "RECEIPT",
                "action": "CONFIRM_STOCK_SALE"
            }
        return {"status": "ignored"}


# --- FACTORY DE ADAPTADORES DE ERP/FATURAMENTO ---
class FinancialAdapterFactory:
    @staticmethod
    def get_adapter(platform_name: str) -> FinancialAdapter:
        platform = platform_name.upper()
        if platform == 'ASAAS':
            return AsaasAdapter()
        elif platform == 'XERO':
            return XeroAdapter()
        elif platform == 'MERCADOPAGO':
            return MercadoPagoAdapter()
        elif platform == 'STRIPE':
            return StripeAdapter()
        else:
            raise ValueError(f"Plataforma financeira não suportada: {platform_name}")
