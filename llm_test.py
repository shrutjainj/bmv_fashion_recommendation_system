import json
import ollama

response = ollama.chat(
    model = "qwen2.5:3b",
    messages = [
        {
            "role" : "user",
            "content": (
                'Extract preferences from: '
                '"I need a college outfit under ₹2000 '
                'with a relaxed fit." '
                'Return JSON with keys: occasion, budget, preferred_fit.'
            ),
        }
    ],
    format="json",
)

content = response.message.content

if content is None:
    raise ValueError("LLM returned an empty response.")

data = json.loads(content)

print(json.dumps(data, indent=2, ensure_ascii=False))

print("Ocassion: ", data.get("occasion"))
print("Budget: ", data.get("budget"))
print("Prefered fit: ", data.get("preferred_fit"))