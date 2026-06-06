import json

transcript_path = r"C:\Users\anama\.gemini\antigravity\brain\94277844-c283-4002-82b3-44031fb46f48\.system_generated\logs\transcript.jsonl"
output_path = r"d:\planilhas-app\estoque\estoquezap-backend\scratch\subagent_report.md"

with open(transcript_path, "r", encoding="utf-8") as f:
    lines = f.readlines()

subagent_outputs = []
for line in lines:
    try:
        data = json.loads(line)
        # We look for PLANNER_RESPONSE type or model responses containing the marketing text
        if data.get("source") == "MODEL" or data.get("type") == "PLANNER_RESPONSE":
            content = data.get("content", "")
            if "Relatório" in content or "Landing Page" in content or "copywriting" in content.lower():
                subagent_outputs.append(content)
    except Exception as e:
        print("Error parsing line:", e)

if subagent_outputs:
    # Get the last (or longest) response which usually contains the final deliverable
    longest_response = max(subagent_outputs, key=len)
    with open(output_path, "w", encoding="utf-8") as out:
        out.write(longest_response)
    print("Found and extracted subagent response of length:", len(longest_response))
else:
    print("No matching subagent response found in transcript.")
