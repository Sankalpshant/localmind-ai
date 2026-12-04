import requests

URL = "http://localhost:11434/api/chat"

request_1 = [
    {"role": "user", "content": "A bat and a ball cost 110 rupees in total. The bat costs 100 rupees more than the ball. How much does the ball cost?"},
]
request_2 = [
    {"role": "user", "content": "what is my name?"},
]
request_3 = [
    {"role": "user", "content": "my name is sankalp"},
    {"role": "assistant", "content": "Nice to meet you, Sankalp."},
    {"role": "user", "content": "what is my name?"},
]

def ask(messages):
    payload = {
        "model": "qwen3.5:4b",
        "messages": messages,
        "stream": False,
        "think": True,
    }
    response = requests.post(URL, json=payload)
    return response.json()
data = ask(request_1)
print(data["message"]["content"])
print(data["eval_count"], data["eval_duration"] / 1e9)
print(data["done_reason"])
print(len(data["message"]["thinking"]))