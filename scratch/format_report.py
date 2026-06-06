import json
import os

path_in = r"C:\Users\anama\.gemini\antigravity\brain\9ee08b45-004b-44b9-bf5f-7ecd6529566d\relatorio_marketing_completo.md"
path_out = r"d:\planilhas-app\estoque\estoquezap-backend\scratch\relatorio_formatado.md"

with open(path_in, "r", encoding="utf-8") as f:
    content = f.read().strip()

# If it's a JSON string, let's load it
if content.startswith('"') and content.endswith('"'):
    try:
        decoded = json.loads(content)
    except Exception:
        # fallback if it's not strictly valid json format but has quotes
        decoded = content[1:-1].replace('\\"', '"').replace('\\n', '\n').replace('\\t', '\t')
else:
    # Try loading as JSON anyway, or decode manually
    try:
        decoded = json.loads('"' + content + '"')
    except Exception:
        decoded = content.replace('\\n', '\n').replace('\\t', '\t')

os.makedirs(os.path.dirname(path_out), exist_ok=True)
with open(path_out, "w", encoding="utf-8") as f:
    f.write(decoded)

print("Decoded and formatted successfully!")
