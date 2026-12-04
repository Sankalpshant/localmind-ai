import { useEffect, useState } from "react";

const API = "http://localhost:8000";
const JSON_HEADERS = { "Content-Type": "application/json" };

export default function Memories() {
  const [memories, setMemories] = useState([]);
  const [text, setText] = useState("");

  async function load() {
    const res = await fetch(`${API}/memories`);
    setMemories(await res.json());
  }

  useEffect(() => {
    load().catch(() => {});
  }, []);

  async function add() {
    if (!text.trim()) return;
    await fetch(`${API}/memories`, {
      method: "POST",
      headers: JSON_HEADERS,
      body: JSON.stringify({ text }),
    });
    setText("");
    load();
  }

  async function edit(m) {
    const updated = window.prompt("Edit memory:", m.text);
    if (updated === null || !updated.trim()) return;
    await fetch(`${API}/memories/${m.id}`, {
      method: "PUT",
      headers: JSON_HEADERS,
      body: JSON.stringify({ text: updated }),
    });
    load();
  }

  async function remove(id) {
    await fetch(`${API}/memories/${id}`, { method: "DELETE" });
    load();
  }

  return (
    <div className="memories">
      <div className="memories-title">Memories</div>
      <div className="memory-add">
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && add()}
          placeholder="Add a fact..."
        />
        <button onClick={add}>Add</button>
      </div>
      {memories.map((m) => (
        <div key={m.id} className="memory">
          <span>{m.text}</span>
          <span>
            <button onClick={() => edit(m)}>✎</button>
            <button onClick={() => remove(m.id)}>✕</button>
          </span>
        </div>
      ))}
    </div>
  );
}