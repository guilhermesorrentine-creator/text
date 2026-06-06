import json
import os

transcript_path = r"C:\Users\anama\.gemini\antigravity\brain\94277844-c283-4002-82b3-44031fb46f48\.system_generated\logs\transcript.jsonl"
output_path = r"d:\planilhas-app\estoque\estoquezap-backend\scratch\landing_page_copy.md"

with open(transcript_path, "r", encoding="utf-8") as f:
    lines = f.readlines()

message_content = ""
for line in lines:
    try:
        data = json.loads(line)
        for tc in data.get("tool_calls", []):
            if tc.get("name") == "send_message":
                msg = tc["args"].get("Message", "")
                # Clean up if it's double escaped
                if msg.startswith('"') and msg.endswith('"'):
                    try:
                        msg = json.loads(msg)
                    except Exception:
                        msg = msg[1:-1].replace('\\"', '"').replace('\\n', '\n').replace('\\t', '\t')
                message_content = msg
                break
    except Exception as e:
        pass

if message_content:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as out:
        out.write(message_content)
    print("Extracted copy of length:", len(message_content))
else:
    print("Could not extract message content.")
