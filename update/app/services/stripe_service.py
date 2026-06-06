# pyrefly: ignore [missing-import]
import os
# pyrefly: ignore [missing-import]
import stripe
from app.database import db
from app.models import Tenant, BankTransaction
import datetime
import logging

stripe.api_key = os.environ.get('STRIPE_SECRET_KEY')
logger = logging.getLogger(__name__)

class StripeService:
    @staticmethod
    def create_connect_onboarding_link(tenant_id):
        tenant = Tenant.query.get(int(tenant_id))
        if not tenant:
            raise ValueError("Tenant não encontrado")

        account_id = tenant.stripe_account_id
        
        if not account_id:
            account = stripe.Account.create(
                type="express",
                country="BR",
                email="admin@example.com", # Needs dynamic email later
                capabilities={
                    "card_payments": {"requested": True},
                    "transfers": {"requested": True},
                },
            )
            account_id = account.id
            tenant.stripe_account_id = account_id
            db.session.commit()

        account_link = stripe.AccountLink.create(
            account=account_id,
            refresh_url=os.environ.get('FRONTEND_URL', 'http://localhost:5000') + "/settings",
            return_url=os.environ.get('FRONTEND_URL', 'http://localhost:5000') + "/settings?stripe_connected=true",
            type="account_onboarding",
        )
        return account_link.url

    @staticmethod
    def create_checkout_session(tenant_id, price_id):
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price': price_id,
                'quantity': 1,
            }],
            mode='subscription',
            success_url=os.environ.get('FRONTEND_URL', 'http://localhost:5000') + "/settings?session_id={CHECKOUT_SESSION_ID}",
            cancel_url=os.environ.get('FRONTEND_URL', 'http://localhost:5000') + "/settings",
            client_reference_id=str(tenant_id)
        )
        return session.url

    @staticmethod
    def create_customer_portal_session(tenant_id):
        tenant = Tenant.query.get(int(tenant_id))
        if not tenant:
            raise ValueError("Tenant não encontrado")

        customer_id = tenant.stripe_customer_id

        # Fallback: Se o tenant não tiver customer_id na Stripe, nós criamos um na hora
        if not customer_id:
            customer = stripe.Customer.create(
                email="admin@example.com", # Email temporário ou dinâmico
                metadata={"tenant_id": str(tenant_id)}
            )
            customer_id = customer.id
            tenant.stripe_customer_id = customer_id
            db.session.commit()

        portal_session = stripe.billing_portal.Session.create(
            customer=customer_id,
            return_url=os.environ.get('FRONTEND_URL', 'https://textstock-app-27030099125.us-central1.run.app') + "/app"
        )
        return portal_session.url

    @staticmethod
    def handle_webhook_event(payload, sig_header):
        endpoint_secret = os.environ.get('STRIPE_WEBHOOK_SECRET')
        
        if not endpoint_secret:
            logger.warning("STRIPE_WEBHOOK_SECRET não configurado, ignorando verificação de assinatura.")
            import json
            event = json.loads(payload)
        else:
            try:
                event = stripe.Webhook.construct_event(
                    payload, sig_header, endpoint_secret
                )
            except ValueError as e:
                logger.error("Invalid payload")
                raise e
            except stripe.error.SignatureVerificationError as e:
                logger.error("Invalid signature")
                raise e

        if event['type'] == 'payment_intent.succeeded':
            payment_intent = event['data']['object']
            stripe_account_id = event.get('account')
            
            if stripe_account_id:
                tenant = Tenant.query.filter_by(stripe_account_id=stripe_account_id).first()
                if tenant:
                    new_tx = BankTransaction(
                        tenant_id=tenant.id,
                        stripe_payment_intent_id=payment_intent.get('id'),
                        amount=payment_intent.get('amount') / 100.0,
                        currency=payment_intent.get('currency'),
                        status="CONFIRMED",
                        type="RECEIPT",
                        created_at=datetime.datetime.utcnow()
                    )
                    db.session.add(new_tx)
                    db.session.commit()
                
        elif event['type'] == 'checkout.session.completed':
            session = event['data']['object']
            tenant_id_str = session.get('client_reference_id')
            if tenant_id_str:
                tenant = Tenant.query.get(int(tenant_id_str))
                if tenant:
                    tenant.status_assinatura = "ativo"
                    db.session.commit()

        elif event['type'] == 'invoice.payment_failed':
            invoice = event['data']['object']
            customer_id = invoice.get('customer')
            if customer_id:
                tenant = Tenant.query.filter_by(stripe_customer_id=customer_id).first()
                if tenant:
                    tenant.status_assinatura = "pending"
                    db.session.commit()

        return True

    @staticmethod
    def conciliate_balances():
        tenants = Tenant.query.filter(Tenant.stripe_account_id.isnot(None)).all()
        for tenant in tenants:
            account_id = tenant.stripe_account_id
            try:
                bt_list = stripe.BalanceTransaction.list(
                    stripe_account=account_id,
                    limit=100
                )
                
                for bt in bt_list.data:
                    existing = BankTransaction.query.filter_by(
                        tenant_id=tenant.id,
                        stripe_balance_tx_id=bt.id
                    ).first()
                    
                    if not existing:
                        new_tx = BankTransaction(
                            tenant_id=tenant.id,
                            stripe_balance_tx_id=bt.id,
                            stripe_transaction_id=bt.source,
                            amount=bt.amount / 100.0,
                            net=bt.net / 100.0,
                            fee=bt.fee / 100.0,
                            currency=bt.currency,
                            status="RECONCILED",
                            type=bt.type,
                            created_at=datetime.datetime.utcnow()
                        )
                        db.session.add(new_tx)
                db.session.commit()
            except Exception as e:
                logger.error(f"Atenção: Falha na conciliação do tenant {tenant.id}: {e}")
