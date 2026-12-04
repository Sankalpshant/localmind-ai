import { useEffect, useRef, useState } from "react";

const API = "http://localhost:8000";

export default function Documents() {
  const [docs, setDocs] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const fileRef = useRef(null);

  async function load() {
    const res = await fetch(`${API}/documents`);
    setDocs(await res.json());
  }

  useEffect(() => {
    load().catch(() => {});
  }, []);

  async function upload(e) {
    const file = e.target.files[0];
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API}/documents`, { method: "POST", body: form });
      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.detail || "Upload failed");
      }
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
      fileRef.current.value = "";
    }
  }

  async function remove(id) {
    await fetch(`${API}/documents/${id}`, { method: "DELETE" });
    load();
  }

  return (
    <div className="memories">
      <div className="memories-title">Documents</div>
      <input
        ref={fileRef}
        type="file"
        accept=".pdf,.txt,.md"
        onChange={upload}
        disabled={busy}
        className="file-input"
      />
      {busy && <div className="status">Reading and indexing...</div>}
      {error && <div className="error" style={{ padding: 0 }}>{error}</div>}
      {docs.map((d) => (
        <div key={d.id} className="memory">
          <span>{d.name}</span>
          <button onClick={() => remove(d.id)}>✕</button>
        </div>
      ))}
    </div>
  );
}