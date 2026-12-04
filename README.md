# LocalMind AI

A local-first AI chat assistant that runs entirely on my laptop. No paid APIs, no per-message cost, and no data leaves the machine.

I did not train a model. I built an application around a pretrained open-weight model (Qwen3.5 4B, run by Ollama).

## Features
- Chat with a local model, with multiple saved conversations
- Memory: facts you save are added to every chat and can be edited or deleted
- RAG: upload PDF, TXT or MD files and ask questions, with sources (file and page) shown under each answer

## Architecture
React (port 5173) -> FastAPI (port 8000) -> Ollama (port 11434)
FastAPI stores chats, memories and document chunks in SQLite.
Two Ollama models are used: `qwen3.5:4b` for chat and `nomic-embed-text` for embeddings.

## Tech stack
Python, FastAPI, SQLite, React (Vite), Ollama

## Setup (Windows)
1. Install Python, Node.js (LTS) and Ollama
2. Pull the models:
   `ollama pull qwen3.5:4b` and `ollama pull nomic-embed-text`
3. Backend:
   `cd backend`, create and activate a venv, then
   `python -m pip install fastapi uvicorn requests pypdf python-multipart`
   `python -m uvicorn main:app --reload`
4. Frontend (second terminal):
   `cd frontend`, `npm install`, `npm run dev`
5. Open http://localhost:5173

## Limitations
- A 4B model is weaker than large cloud models and gets harder questions wrong
- Context window is 4096 tokens, and long chats push out the oldest messages
- RAG uses only the top 4 chunks, so it cannot summarize a large document
- If retrieval misses, the model may answer from its own knowledge and sound sure, so trust an answer from a file only when a Sources line appears
- Uploaded file text goes straight into the prompt, so untrusted files are a prompt-injection risk
- Single user, local only, no login

## Evaluation
Results to be added.