import json

transcript_path = r"C:\Users\anama\.gemini\antigravity\brain\94277844-c283-4002-82b3-44031fb46f48\.system_generated\logs\transcript.jsonl"

with open(transcript_path, "r", encoding="utf-8") as f:
    lines = f.readlines()

print("Number of lines in transcript:", len(lines))
for idx, line in enumerate(lines):
    try:
        data = json.loads(line)
        content = data.get("content", "")
        source = data.get("source", "")
        step_type = data.get("type", "")
        print(f"Index {idx}: source={source}, type={step_type}, content_len={len(content)}")
    except Exception as e:
        print(f"Index {idx}: failed to parse json:", e)
