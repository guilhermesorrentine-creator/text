with open('frontend/app.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    l = line.lower()
    if 'stripe' in l or 'checkout' in l or 'mercadopago' in l or 'mp_payment' in l:
        cleaned = line.strip().encode('ascii', errors='ignore').decode('ascii')
        print(f"Line {i+1}: {cleaned[:100]}")
