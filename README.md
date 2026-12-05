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
`backend/eval.py` runs 10 questions, 3 times each (30 runs), against a small invented document (`eval_doc.txt`). Questions: 6 about the document, 1 whose answer is not in the document, 3 general-knowledge questions that need no file. Scoring is keyword matching, so it is crude.

| Similarity cutoff (MIN_SCORE) | Doc questions | Missing-answer question | General questions | Total |
|---|---|---|---|---|
| 0.40 | 18/18 | 3/3 | 0/9 | 21/30 (70%) |
| 0.55 | 15/18 | 3/3 | 9/9 | 27/30 (90%) |

**What I found:** at 0.40, every question got document chunks attached, and the RAG prompt told the model to say it could not find the answer if the passages did not contain it. So it refused to answer "What is the capital of France?". Printing the real similarity scores showed related questions at 0.81 and 0.62 but unrelated ones at 0.51 and 0.50, so a 0.40 cutoff let everything in.

Raising the cutoff to 0.55 fixed the general questions but broke "What time does support close?" (0/3), because the correct chunk scored below the cutoff. This is a retrieval failure, not a model failure. Related and unrelated scores are only about 0.11 apart, so one cutoff cannot separate them cleanly.

**Limits of this evaluation:** only 10 questions, only one "missing" question (a weak hallucination test), keyword scoring, and a single invented document.

**Next:** fix the support-hours miss (smaller chunks or a reworded RAG prompt, one change at a time), add more "missing" questions, and compare 4B against 9B.
