import { useEffect, useRef, useState } from "react";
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
      setError("Something went wrong. Are the backend and Ollama running?");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <div className="sidebar">
        <button className="new" onClick={newChat}>+ New chat</button>
        {conversations.map((c) => (
          <div
            key={c.id}
            className={`convo ${c.id === activeId ? "active" : ""}`}
            onClick={() => openConversation(c.id)}
          >
            <span>{c.title}</span>
            <button onClick={(e) => { e.stopPropagation(); deleteChat(c.id); }}>✕</button>
          </div>
        ))}
        <Documents />
        <Memories />
      </div>
      <div className="main">
        <div className="messages">
          {messages.map((m, i) => (
            <div key={i} className={`msg ${m.role}`}>
              {m.content}
              {m.sources && m.sources.length > 0 && (
                <div className="sources">
                  Sources:{" "}
                  {m.sources.map((s, j) => `[${j + 1}] ${s.name}, p.${s.page}`).join(" · ")}
                </div>
              )}
            </div>
          ))}
          {loading && <div className="status">LocalMind is thinking...</div>}
          <div ref={bottomRef} />
        </div>
        {error && <div className="error">{error}</div>}
        <div className="inputbar">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && send()}
            placeholder="Type a message..."
          />
          <button onClick={send} disabled={loading}>Send</button>
        </div>
      </div>
    </div>
  );
}