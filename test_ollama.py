import requests

url = "http://localhost:11434/api/chat"
question = input("You: ")
payload = {
    "model": "qwen3.5:4b",
    "messages": [
       {"role": "system", "content": "You are LocalMind AI, a helpful assistant. Answer clearly in simple English."},
        {"role": "user", "content": question}
    ],
    "stream": False,
    "think": False,
}

response = requests.post(url, json=payload)
data = response.json()

print(data["message"]["content"])
tokens = data["eval_count"]
seconds =0.627791
print(f"{tokens/seconds:.2f} tokens per second")