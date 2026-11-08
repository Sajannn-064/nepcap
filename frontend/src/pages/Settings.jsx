import { useEffect, useState } from "react";
import { api } from "../api.js";

export default function Settings() {
  const [info, setInfo] = useState(null);
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const show = (s) => { setInfo(s); setModel(s.model); };
  useEffect(() => { api.getSettings().then(show).catch((e) => setError(e.message)); }, []);

  const run = async (action, done) => {
    setError(""); setMessage("");
    try { show(await action()); setApiKey(""); setMessage(done); }
    catch (err) { setError(err.message); }
  };

  if (!info) return error ? <p className="banner error">{error}</p> : <p>Loading…</p>;

  return (
    <form className="card" onSubmit={(e) => { e.preventDefault(); run(() => api.saveSettings({ api_key: apiKey, model }), "Saved."); }}>
      <h2>Gemini</h2>
      <p className="hint">
        Gemini listens to the audio and corrects the draft text. The key is stored on this computer only
        (in <code>backend/data/keys.json</code>) and is never sent back to the browser in full.
        Get a free key in Google AI Studio.
      </p>
      <p>
        Current key: {info.has_key ? <code>{info.masked}</code> : "none"}
        {info.has_key && <small> (from {info.source === "saved" ? "this page" : "the GEMINI_API_KEY environment variable"})</small>}
      </p>
      <label className="field">
        <span>New API key (leave empty to keep the current one)</span>
        <input type="password" value={apiKey} autoComplete="off" onChange={(e) => setApiKey(e.target.value)} />
      </label>
      <label className="field">
        <span>Model name (names change: check the list in AI Studio)</span>
        <input type="text" value={model} onChange={(e) => setModel(e.target.value)} />
      </label>
      {error && <p className="banner error">{error}</p>}
      {message && <p className="banner ok">{message}</p>}
      <div className="row">
        <button type="submit" className="primary">Save</button>
        {info.source === "saved" && (
          <button type="button" onClick={() => run(api.deleteKey, "Key removed.")}>Remove saved key</button>
        )}
      </div>
    </form>
  );
}