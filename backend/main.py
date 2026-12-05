import sqlite3
import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import io
import json
import math
from fastapi import UploadFile, File
from pypdf import PdfReader
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen3.5:4b"
DB = "localmind.db"
SYSTEM_PROMPT = "You are LocalMind AI, a helpful assistant. Answer clearly in simple English."
EMBED_URL = "http://localhost:11434/api/embed"
EMBED_MODEL = "nomic-embed-text"
MIN_SCORE = 0.55

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("""CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id))""")
        c.execute("""CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("""CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("""CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL,
            page INTEGER NOT NULL,
            text TEXT NOT NULL,
            embedding TEXT NOT NULL,
            FOREIGN KEY (document_id) REFERENCES documents(id))""")


init_db()


class ChatIn(BaseModel):
    message: str


class MemoryIn(BaseModel):
   text: str


def build_system_prompt():
    with db() as c:
        rows = c.execute("SELECT text FROM memories ORDER BY id").fetchall()
    if not rows:
        return SYSTEM_PROMPT
    facts = "\n".join(f"- {r['text']}" for r in rows)
    return SYSTEM_PROMPT + "\n\nThings you know about the user:\n" + facts


@app.post("/conversations")
def create_conversation():
    with db() as c:
        cur = c.execute("INSERT INTO conversations (title) VALUES ('New chat')")
        return {"id": cur.lastrowid, "title": "New chat"}


@app.get("/conversations")
def list_conversations():
    with db() as c:
        rows = c.execute("SELECT id, title FROM conversations ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]


@app.get("/conversations/{cid}/messages")
def get_messages(cid: int):
    with db() as c:
        rows = c.execute(
            "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id",
            (cid,),
        ).fetchall()
        return [dict(r) for r in rows]


@app.delete("/conversations/{cid}")
def delete_conversation(cid: int):
    with db() as c:
        c.execute("DELETE FROM messages WHERE conversation_id = ?", (cid,))
        c.execute("DELETE FROM conversations WHERE id = ?", (cid,))
    return {"ok": True}
def embed(texts):
    r = requests.post(EMBED_URL, json={"model": EMBED_MODEL, "input": texts}, timeout=300)
    r.raise_for_status()
    return r.json()["embeddings"]


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def split_text(text, size=800, overlap=150):
    text = text.strip()
    chunks = []
    start = 0
    while start < len(text):
        chunks.append(text[start:start + size])
        start += size - overlap
    return chunks


def retrieve(question, k=4):
    with db() as c:
        rows = c.execute(
            "SELECT chunks.page, chunks.text, chunks.embedding, documents.name "
            "FROM chunks JOIN documents ON documents.id = chunks.document_id"
        ).fetchall()
    if not rows:
        return []
    qv = embed(["search_query: " + question])[0]
    scored = [(cosine(qv, json.loads(r["embedding"])), r) for r in rows]
    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        {"name": r["name"], "page": r["page"], "text": r["text"]}
        for s, r in scored[:k]
        if s >= MIN_SCORE
    ]


def build_rag_prompt(base, sources):
    if not sources:
        return base
    ctx = "\n\n".join(
        f"[{i}] ({s['name']}, page {s['page']})\n{s['text']}"
        for i, s in enumerate(sources, 1)
    )
    return (
        base
        + "\n\nUse the document passages below when they are relevant to the question. "
        "Cite them like [1]. If they do not contain the answer, say you could not find "
        "it in the documents.\n\n" + ctx
    )

@app.post("/conversations/{cid}/chat")
def chat(cid: int, body: ChatIn):
    with db() as c:
        if not c.execute("SELECT 1 FROM conversations WHERE id = ?", (cid,)).fetchone():
            raise HTTPException(404, "Conversation not found")
        c.execute(
            "INSERT INTO messages (conversation_id, role, content) VALUES (?, 'user', ?)",
            (cid, body.message),
        )
        c.execute(
            "UPDATE conversations SET title = ? WHERE id = ? AND title = 'New chat'",
            (body.message[:40], cid),
        )
        rows = c.execute(
            "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id",
            (cid,),
        ).fetchall()
    history = [dict(r) for r in rows]

    try:
        sources = retrieve(body.message)
    except requests.RequestException:
        raise HTTPException(502, "Could not embed the question. Is Ollama running?")

    system = build_rag_prompt(build_system_prompt(), sources)
    payload = {
        "model": MODEL,
        "messages": [{"role": "system", "content": system}] + history,
        "stream": False,
        "think": False,
    }
    try:
        r = requests.post(OLLAMA_URL, json=payload, timeout=300)
        r.raise_for_status()
    except requests.RequestException:
        raise HTTPException(502, "Could not reach Ollama. Is it running?")

    reply = r.json()["message"]["content"]
    with db() as c:
        c.execute(
            "INSERT INTO messages (conversation_id, role, content) VALUES (?, 'assistant', ?)",
            (cid, reply),
        )
    return {
        "reply": reply,
        "sources": [{"name": s["name"], "page": s["page"]} for s in sources],
    }
@app.get("/memories")
def list_memories():
    with db() as c:
        rows = c.execute("SELECT id, text FROM memories ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]


@app.post("/memories")
def add_memory(body: MemoryIn):
    text = body.text.strip()
    if not text:
        raise HTTPException(400, "Empty memory")
    with db() as c:
        cur = c.execute("INSERT INTO memories (text) VALUES (?)", (text,))
        return {"id": cur.lastrowid, "text": text}


@app.put("/memories/{mid}")
def edit_memory(mid: int, body: MemoryIn):
    with db() as c:
        c.execute("UPDATE memories SET text = ? WHERE id = ?", (body.text.strip(), mid))
    return {"ok": True}


@app.delete("/memories/{mid}")
def delete_memory(mid: int):
    with db() as c:
        c.execute("DELETE FROM memories WHERE id = ?", (mid,))
    return {"ok": True}
@app.post("/documents")
def upload_document(file: UploadFile = File(...)):
    name = file.filename or "document"
    data = file.file.read()
    pages = []
    if name.lower().endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        for i, p in enumerate(reader.pages, start=1):
            pages.append((i, p.extract_text() or ""))
    elif name.lower().endswith((".txt", ".md")):
        pages.append((1, data.decode("utf-8", errors="ignore")))
    else:
        raise HTTPException(400, "Only PDF, TXT or MD files are supported")

    pieces = []
    for page_no, text in pages:
        for chunk in split_text(text):
            if chunk.strip():
                pieces.append((page_no, chunk))
    if not pieces:
        raise HTTPException(400, "No text found in the file (a scanned PDF?)")

    try:
        vectors = []
        for i in range(0, len(pieces), 32):
            batch = ["search_document: " + p[1] for p in pieces[i:i + 32]]
            vectors.extend(embed(batch))
    except requests.RequestException:
        raise HTTPException(502, "Embedding failed. Is nomic-embed-text pulled?")

    with db() as c:
        did = c.execute("INSERT INTO documents (name) VALUES (?)", (name,)).lastrowid
        c.executemany(
            "INSERT INTO chunks (document_id, page, text, embedding) VALUES (?, ?, ?, ?)",
            [(did, p, t, json.dumps(v)) for (p, t), v in zip(pieces, vectors)],
        )
    return {"id": did, "name": name, "chunks": len(pieces)}


@app.get("/documents")
def list_documents():
    with db() as c:
        rows = c.execute("SELECT id, name FROM documents ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]


@app.delete("/documents/{did}")
def delete_document(did: int):
    with db() as c:
        c.execute("DELETE FROM chunks WHERE document_id = ?", (did,))
        c.execute("DELETE FROM documents WHERE id = ?", (did,))
    return {"ok": True}