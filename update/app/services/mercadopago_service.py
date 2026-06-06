import os
import logging
import mercadopago
from app.database import db
from app.models import Tenant

logger = logging.getLogger(__name__)

class MercadoPagoService:
    @staticmethod
    def get_client():
        # Obtém a credencial oficial de produção/sandbox do ambiente
        token = os.environ.get("MERCADOPAGO_ACCESS_TOKEN")
        if not token:
            # Token de homologação sandbox como fallback didático
            token = "TEST-4890616110826978-052414-b153093cfd082fa2f939e6a0d0e14db8-27030099125"
        return mercadopago.SDK(token)

    @staticmethod
    def create_checkout_preference(tenant_id, plan_name="TextStock Pro", amount=99.00):
        try:
            sdk = MercadoPagoService.get_client()
            
            # URL pública do Cloud Run na nuvem
            frontend_url = os.environ.get('FRONTEND_URL', 'https://textstock-app-27030099125.us-central1.run.app')
            
            preference_data = {
                "items": [
                    {
                        "title": plan_name,
                        "quantity": 1,
                        "unit_price": float(amount),
                        "currency_id": "BRL"
                    }
                ],
                "back_urls": {
                    "success": f"{frontend_url}/app?mp_payment=success",
                    "failure": f"{frontend_url}/app?mp_payment=failure",
                    "pending": f"{frontend_url}/app?mp_payment=pending"
                },
                "auto_return": "approved",
                # Passa o tenant_id de forma invisível nos metadados da transação
                "metadata": {
                    "tenant_id": int(tenant_id)
                },
                "payment_methods": {
                    "excluded_payment_types": [
                        {"id": "ticket"} # Remove boleto para focar em liquidação instantânea (Pix/Cartão)
                    ],
                    "installments": 12
                },
                # Rota pública de IPN onde o Mercado Pago avisa nosso servidor que o Pix foi pago
                "notification_url": f"{frontend_url}/api/v1/mercadopago/webhook"
            }
            
            preference_response = sdk.preference().create(preference_data)
            preference = preference_response["response"]
            
            return preference["init_point"]
        except Exception as e:
            logger.error(f"Erro ao criar preferência de pagamento do Mercado Pago: {e}")
            raise e

    @staticmethod
    def handle_webhook_event(notification_id, topic):
        """Processa as notificações instantâneas enviadas pela API do Mercado Pago."""
        try:
            sdk = MercadoPagoService.get_client()
            
            if topic == "payment":
                payment_info = sdk.payment().get(notification_id)
                payment = payment_info["response"]
                
                status = payment.get("status")
                metadata = payment.get("metadata", {})
                tenant_id = metadata.get("tenant_id")
                
                logger.info(f"Webhook Mercado Pago: Pagamento ID {notification_id}, Status {status}, Tenant {tenant_id}")
                
                if tenant_id and status == "approved":
                    tenant = Tenant.query.get(int(tenant_id))
                    if tenant:
                        tenant.status_assinatura = "ativo"
                        db.session.commit()
                        logger.info(f"Sucesso: Tenant {tenant_id} ativado via Pix/Cartão Mercado Pago!")
                        return True
            return False
        except Exception as e:
            logger.error(f"Erro no processamento do webhook do Mercado Pago: {e}")
            raise e
