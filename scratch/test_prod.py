import urllib.request
import urllib.error
import json
import random

url_base = 'https://textstock-app-27030099125.us-central1.run.app/api/v1'

def make_request(path, method='GET', data=None, headers=None):
    if headers is None:
        headers = {}
    headers['Content-Type'] = 'application/json'
    
    url = f"{url_base}{path}"
    payload = json.dumps(data).encode('utf-8') if data else None
    
    req = urllib.request.Request(url, method=method, data=payload, headers=headers)
    try:
        with urllib.request.urlopen(req) as res:
            return res.status, json.loads(res.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8')
        try:
            return e.code, json.loads(body)
        except:
            return e.code, body
    except Exception as e:
        return 0, str(e)

# Let's try to signup
random_suffix = random.randint(1000, 9999)
signup_data = {
    "name": f"Admin User {random_suffix}",
    "email": f"admin_{random_suffix}@test.com",
    "password": "Password123!",
    "nome_empresa": f"Test Business {random_suffix}"
}

print("1. Signing up...")
status, signup_res = make_request('/auth/signup', 'POST', signup_data)
print(f"Signup Status: {status}")

if status == 201:
    api_key = signup_res['api_key']
    headers = {'X-API-Key': api_key}
    
    print("\n2. Fetching settings...")
    status_set, settings_res = make_request('/tenant/settings', 'GET', headers=headers)
    print(f"Settings Status: {status_set}")
    
    print("\n3. Fetching metrics...")
    status_met, metrics_res = make_request('/dashboard/metrics', 'GET', headers=headers)
    print(f"Metrics Status: {status_met}")
    
    print("\n4. Fetching /integracoes...")
    status_int, int_res = make_request('/integracoes', 'GET', headers=headers)
    print(f"/integracoes Status: {status_int}")
    print(f"/integracoes Response: {int_res}")
    
    print("\n5. Fetching /integracoes/bancos...")
    status_bc, bc_res = make_request('/integracoes/bancos', 'GET', headers=headers)
    print(f"/integracoes/bancos Status: {status_bc}")
    print(f"/integracoes/bancos Response: {bc_res}")
else:
    print("Could not complete test because signup failed.")
