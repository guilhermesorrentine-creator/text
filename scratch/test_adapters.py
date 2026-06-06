import sys
import os

# Define PYTHONPATH de forma dinâmica
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

try:
    from app import create_app
    from app.services.bank_sync_service import BankConnectorFactory, encrypt_token, decrypt_token
    from app.services.financial_adapter import FinancialAdapterFactory, encrypt_credentials, decrypt_credentials
    
    print("Iniciando testes de integridade dos componentes modulares...")
    
    # 1. Testar criptografia de tokens de bancos
    print("\n[TESTE 1] Validando Criptografia de Conexões Bancárias...")
    token_original = "access-sandbox-12345-67890"
    token_criptografado = encrypt_token(token_original)
    token_decodificado = decrypt_token(token_criptografado)
    
    assert token_original == token_decodificado, "Erro: Decodificação de token não coincide com o original!"
    print("-> SUCESSO: Criptografia/Decriptografia de Tokens Bancários funcionando perfeitamente.")

    # 2. Testar criptografia de credenciais de ERPs
    print("\n[TESTE 2] Validando Criptografia de Credenciais de ERPs...")
    creds_originais = '{"access_token": "abcde12345", "refresh_token": "xyz987"}'
    creds_criptografadas = encrypt_credentials(creds_originais)
    creds_decodificadas = decrypt_credentials(creds_criptografadas)
    
    assert creds_originais == creds_decodificadas, "Erro: Decodificação de credenciais não coincide com o original!"
    print("-> SUCESSO: Criptografia/Decriptografia de Credenciais de ERPs funcionando perfeitamente.")

    # 3. Testar a Fábrica de Conectores Bancários
    print("\n[TESTE 3] Validando Fábrica de Conectores Bancários...")
    plaid_adapter = BankConnectorFactory.get_adapter('plaid')
    pluggy_adapter = BankConnectorFactory.get_adapter('pluggy')
    
    print(f"-> Instância Plaid: {type(plaid_adapter)}")
    print(f"-> Instância Pluggy: {type(pluggy_adapter)}")
    assert plaid_adapter is not None, "Erro ao instanciar PlaidAdapter"
    assert pluggy_adapter is not None, "Erro ao instanciar PluggyAdapter"
    print("-> SUCESSO: Fábrica de Conectores Bancários retornando instâncias válidas.")

    # 4. Testar a Fábrica de Adaptadores Financeiros (ERPs)
    print("\n[TESTE 4] Validando Fábrica de Adaptadores Financeiros...")
    asaas_adapter = FinancialAdapterFactory.get_adapter('ASAAS')
    xero_adapter = FinancialAdapterFactory.get_adapter('XERO')
    
    print(f"-> Instância Asaas: {type(asaas_adapter)}")
    print(f"-> Instância Xero: {type(xero_adapter)}")
    assert asaas_adapter is not None, "Erro ao instanciar AsaasAdapter"
    assert xero_adapter is not None, "Erro ao instanciar XeroAdapter"
    print("-> SUCESSO: Fábrica de Adaptadores Financeiros retornando instâncias válidas.")

    print("\n" + "="*50)
    print(" TODOS OS TESTES UNITÁRIOS DE INTEGRAÇÃO PASSARAM!")
    print("="*50)
    sys.exit(0)

except Exception as e:
    print("\n" + "="*50)
    print(" FALHA NOS TESTES UNITÁRIOS!")
    print("="*50)
    print(f"Erro: {e}")
    sys.exit(1)
