import { useEffect, useRef, useState } from "react";
import "@fontsource-variable/dm-sans";
import "@fontsource-variable/source-serif-4";
import "./App.css";
import Memories from "./Memories";
import Documents from "./Documents";

const API = "http://localhost:8000";

export default function App() {
  const [conversations, setConversations] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const bottomRef = useRef(null);

  async function loadConversations() {
    const res = await fetch(`${API}/conversations`);
    setConversations(await res.json());
  }

  useEffect(() => {
    loadConversations().catch(() => setError("Cannot reach the backend. Is it running?"));
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function openConversation(id) {
    setActiveId(id);
    setError("");
    const res = await fetch(`${API}/conversations/${id}/messages`);
    setMessages(await res.json());
  }

  function newChat() {
    setActiveId(null);
    setMessages([]);
    setError("");
  }

  async function deleteChat(id) {
    await fetch(`${API}/conversations/${id}`, { method: "DELETE" });
    if (id === activeId) newChat();
    loadConversations();
  }

  async function send() {
    const text = input.trim();
    if (!text || loading) return;
    setError("");
    setInput("");
    try {
      let id = activeId;
      if (id === null) {
        const res = await fetch(`${API}/conversations`, { method: "POST" });
        id = (await res.json()).id;
        setActiveId(id);
      }
      setMessages((m) => [...m, { role: "user", content: text }]);
      setLoading(true);
      const res = await fetch(`${API}/conversations/${id}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      if (!res.ok) throw new Error("bad response");
      const data = await res.json();
      setMessages((m) => [
        ...m,
        { role: "assistant", content: data.reply, sources: data.sources },
      ]);
      loadConversations();
    } catch {
      setError("Something went wrong. Check that the backend and Ollama are running.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <div className="sidebar">
        <div className="brand">
          <div className="brand-name">LocalMind</div>
          <div className="brand-sub">Runs on this laptop</div>
        </div>
        <button className="new" onClick={newChat}>New chat</button>
        <div className="convos">
          {conversations.map((c) => (
            <div
              key={c.id}
              className={`convo ${c.id === activeId ? "active" : ""}`}
              onClick={() => openConversation(c.id)}
            >
              <span>{c.title}</span>
              <button
                aria-label="Delete chat"
                onClick={(e) => { e.stopPropagation(); deleteChat(c.id); }}
              >
                ✕
              </button>
            </div>
          ))}
        </div>
        <Documents />
        <Memories />
      </div>

      <div className="main">
        <div className="topbar">qwen3.5:4b on this laptop</div>
        <div className="messages">
          <div className="thread">
            {messages.length === 0 && !loading && (
              <div className="empty">
                <h1>What can I help with?</h1>
                <p>Ask anything, or upload a file and ask about it. Chats, memories and files stay on this laptop.</p>
              </div>
            )}
            {messages.map((m, i) => (
              <div key={i} className={`msg ${m.role}`}>
                <div className="msg-body">{m.content}</div>
                {m.sources && m.sources.length > 0 && (
                  <div className="sources">
                    <span>Sources</span>
                    {m.sources.map((s, j) => (
                      <span key={j} className="chip">[{j + 1}] {s.name}, page {s.page}</span>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {loading && (
              <div className="msg assistant">
                <div className="typing" aria-label="LocalMind is thinking">
                  <span /><span /><span />
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>
        </div>
        {error && <div className="banner">{error}</div>}
        <div className="composer-wrap">
          <div className="composer">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && send()}
              placeholder="Message LocalMind"
            />
            <button onClick={send} disabled={loading}>Send</button>
          </div>
        </div>
      </div>
    </div>
  );
}