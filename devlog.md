# LocalMind AI devlog

A running record of what I built, what broke, how I fixed it, and what I learned.

---

## Day 1: first local model (2026-10-18)

### Setup
- Python 3.14.3, Ollama 0.40.6
- Laptop: Windows, i5-13450HX, 16 GB RAM, 6 GB GPU
- Model: `qwen3.5:2b`

```powershell
ollama pull qwen3.5:2b
ollama list
ollama run qwen3.5:2b --verbose --think=false
ollama ps
```

`ollama ps` showed 2.4 GB, **100% GPU**, context 4096. The whole model fits in GPU memory, so replies are fast.

### Measurements (thinking off, terminal)
| Test | Result | Eval rate |
|---|---|---|
| Coding (palindrome function) | Code correct, two example comments wrong | 70.60 tokens/s |
| Reasoning (bat and ball, 110 rupees) | Correct: 5 rupees | 53.06 tokens/s |
| Factual (first Prime Minister of India) | Correct | not recorded |

### Mistakes the model made
- **Palindrome examples:** the function was correct, but two predictions of its own output were wrong. `No 'x' in Nixon` was commented `False` (it is `True`), and `A man, plan, canal` was commented `True` (it is `False`).
- **Thinking mode:** for a one-line greeting it wrote a long, looping thought trace and guessed its own version number.

### Lessons
1. A model is a file of weights, Ollama is the runtime (inference), my app sits on top. I am **not** training a model.
2. Thinking mode costs time and context tokens. `--think=false` turns it off.
3. Models can write correct code and still be wrong about what it outputs. Verify against real output.
4. The context window (4096) is the text the model sees at once. In a chat the whole conversation is re-sent every turn.
5. A model that fits in GPU memory runs fast. A split like "40% CPU / 60% GPU" means it is too big.

---

## Day 2: talking to Ollama from Python (2026-10-18)

### What I built
- Project folder `localmind-ai`, virtual environment, `requests` package
- `test_ollama.py`: POSTs to `http://localhost:11434/api/chat` with `model`, `messages`, `stream`, `think`, prints the answer and tokens per second
- Added a `system` message, then `input()`

### Bugs and fixes
| Problem | Cause | Fix |
|---|---|---|
| Browser showed `405 method not allowed` at the chat URL | Browsers send GET, the endpoint only accepts POST | Not a bug. It proved the endpoint exists. |
| VS Code ran the script with the global Python | Run button ignored my venv | Run from PowerShell with the venv active, check `sys.executable` |
| `can't open file 'test.ollama.py'` | Dot instead of underscore | Correct name is `test_ollama.py` |

### Lessons
1. HTTP: client sends a request, server sends a response. Ollama's API is **stateless**, so every request must contain the full conversation.
2. Roles: `system` (instructions), `user` (me), `assistant` (the model).
3. A virtual environment isolates a project's packages. Always confirm which Python is running.
4. A system prompt controls style much better than strict rules or correctness, especially on a 2B model.
5. One run proves nothing. Benchmarks need repeated runs and longer answers.

### Model comparison: 2B vs 4B
- `qwen3.5:4b` also showed 100% GPU. Its Gandhi answer seemed more reliable than the 2B's, but that is one question, one run.
- A small model is not broken. Size limits how many facts it stores, so give it facts (RAG) instead of relying on its memory.

---

## The model has no memory (2026-10-21)

`memory_test.py` sends three separate requests:
1. `my name is sankalp` alone
2. `what is my name?` alone: the model did not know
3. user, assistant, user in one list: the model knew

Only the `messages` list differed. Chat apps "remember" because the app keeps the list and re-sends it every turn. The model and Ollama keep nothing.

---

## Thinking on vs off (2026-11-05)

`think_test.py` prints `eval_count` (tokens generated) and `eval_duration / 1e9` (seconds).

| Prompt | think off | think on |
|---|---|---|
| "my name is sankalp" | 20 tokens, 0.35 s | 310 tokens, 6.09 s |
| Bat and ball | 332 tokens, 6.1 s (I believe this was the off run) | 1186 tokens, 22.2 s, answer correct (5 rupees) |

- One thinking-on bat and ball run produced about 4050 tokens and the answer was cut off at "The ball costs **". That is close to the 4096 context limit, so my guess is it ran out of room. I did not check `done_reason`, so this is unconfirmed.
- Speed stayed around 51 tokens/s every time. Thinking is slower only because the model **writes more tokens**. The thought trace in `message["thinking"]` counts in `eval_count`.
- Same prompt and same setting gave 1186 and 4050 tokens, because the model samples randomly. One run proves nothing.
- **Solved the 340.88 tokens/s mystery:** `test_ollama.py` had `seconds = 0.627791` typed by hand, so the speed was fake. Real timing comes from `eval_duration`.

---

## Laptop reset and reinstall (2026-11-05)

The reset deleted Python, Ollama and the models, but not my project files.

Order: Python (tick Add to PATH), Ollama, `ollama pull qwen3.5:4b`, a fresh venv, then Node (the `.msi` installer).

| Problem | Cause | Fix |
|---|---|---|
| `python` or `ollama` not recognized after installing | The terminal window was opened before the install and has the old PATH | Open a **new** terminal |
| Old venv dead | It pointed at the deleted Python | Delete the folder, `python -m venv lmvenv` |
| `Activate.ps1` blocked | PowerShell blocks scripts by default | `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned` |
| `pip.exe` blocked by Application Control | Unsigned launcher file | `python -m pip install ...` (`-m` runs a module) |
| First request 5.9 tokens/s, then 127.7 | Model loading | First request is a warm-up. Never time it. |
| Python is now 3.15, not 3.14.3 | Newer installer | Fine for now. Watch for package problems in RAG. |

---

## Version 2: backend and frontend (2026-12-03)

- `backend/main.py`: FastAPI + SQLite. Tables `conversations` and `messages`. Endpoints to create, list, read and delete chats, and `POST /conversations/{cid}/chat`, which saves my message, loads the history, calls Ollama and saves the reply.
- CORS middleware needed because React (port 5173) and the backend (port 8000) are different origins.
- React frontend (Vite): `App.jsx` with a sidebar of chats, message list, loading and error states.
- Tested in Swagger (`/docs`) first, then in the browser. The model remembered my name inside a chat.

**Mistakes I made while building:** a component file named `Memory.jsx` when the import said `./Memories` (Vite: failed to resolve import), a React import pasted into the Python file, and a block pasted in the wrong place inside `send()`. Lesson: imports must match file names exactly, and backend and frontend are different languages in different folders.

## Version 3: memory (2026-12-03)

- New `memories` table, endpoints to add, edit and delete, and `build_system_prompt()`, which appends all saved facts to the system prompt in every chat.
- Conversation history (one chat's messages, re-sent every turn) is not the same as memory (facts saved across chats) or the context window (how much the model can see at once).
- Limit: every memory goes into every prompt. Fine for a handful of facts, not for hundreds.

## Version 4: RAG (2026-12-03)

- Upload PDF, TXT or MD. Text is split into 800-character chunks with 150 overlap, embedded with `nomic-embed-text`, and stored in SQLite (`documents` and `chunks` tables, embeddings as JSON).
- For each question: embed it, compare to every chunk with cosine similarity, keep the top 4 above `MIN_SCORE`, and add them to the system prompt with file name and page. The UI shows a Sources line.
- Limit: brute-force comparison of every chunk. Fine for small data.

## Git and GitHub (2026-12-04)

- `.gitignore` first (venv, `node_modules`, `*.db`, `.env`), so my private database never goes to GitHub.
- `git init`, `git add .`, `git commit`, `git remote add origin`, `git push -u origin main`.
- Renamed a misnamed `devlo.md` before the first commit.

## Evaluation (2026-12-05)

`backend/eval.py` uploads an invented document (`eval_doc.txt`), asks 10 questions 3 times each and scores the answers by keyword matching.

| | MIN_SCORE 0.40 | MIN_SCORE 0.55 |
|---|---|---|
| doc (6 questions) | 18/18 | 15/18 |
| missing (1 question, not in the file) | 3/3 | 3/3 |
| general (3 questions, no file needed) | 0/9 | 9/9 |
| Total | 21/30 (70%) | 27/30 (90%) |

**The bug:** at 0.40, every general question still got document chunks attached, and the prompt told the model to say it could not find the answer if the passages did not contain it, so it refused to answer "capital of France".

**How I found it:** printed the similarity scores. Real questions scored 0.81 and 0.62, unrelated ones 0.51 and 0.50, so every chunk passed a 0.40 cutoff. I set it to 0.55.

**Side effect:** "What time does support close?" went from 3/3 to 0/3. The model was given the wrong chunk, so the failure was retrieval, not the model. The gap between real and unrelated scores is only about 0.11, so one cutoff cannot separate them cleanly.

**Caveats:** keyword scoring is crude, and one "missing" question is not a real hallucination test. At 0.40 the model refused whenever passages were attached, so that 3/3 was partly an accident.

### Lessons
1. A test set finds bugs that chatting never shows.
2. Measure before choosing a number. Similarity scores are not probabilities.
3. When RAG gives a wrong answer, ask first whether retrieval or the model was at fault.
4. Change one thing at a time so I know what caused what.

---

## Open items
- Fix the support-hours miss: try smaller chunks (about 300 characters) or reword the RAG prompt, one at a time, and rerun `eval.py`
- Add more "missing" questions to measure hallucination properly
- Compare 4B with 9B on the same test set (check `ollama ps` for the CPU/GPU split)
- Check the Gandhi claims from Day 2
- Trim the chat history so long chats do not push out the oldest messages
- Finish the README (Evaluation section and screenshot)
- Learning pass: explain every file without looking