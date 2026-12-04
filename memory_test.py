import requests

URL = "http://localhost:11434/api/chat"

request_1 = [
    {"role": "user", "content": "my name is sankalp"},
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
        "think": False,
    }
    response = requests.post(URL, json=payload)
    return response.json()["message"]["content"]

print("1:", ask(request_1))
print("2:", ask(request_2))
print("3:", ask(request_3))