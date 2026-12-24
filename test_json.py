import json

raw_response = """```json
{
    "sections": [
        "Introduction",
        "AI in Healthcare",
        "Conclusion"
    ]
}
```"""

if raw_response.startswith("```"):
    raw_response = raw_response.split("```")[1]
    raw_response = raw_response.removeprefix("json").strip()

plan = json.loads(raw_response)

print(plan["sections"])