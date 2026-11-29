import { KeyRound } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "../api.js";
import { Banner, Button, Field } from "../components/ui.jsx";

export default function Settings() {
  const [info, setInfo] = useState(null);
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const show = (s) => { setInfo(s); setModel(s.model); };
  useEffect(() => { api.getSettings().then(show).catch((e) => setError(e.message)); }, []);

  const run = async (action, done) => {
    setError(""); setMessage(""); setBusy(true);
    try { show(await action()); setApiKey(""); setMessage(done); }
    catch (err) { setError(err.message); }
    setBusy(false);
  };

  if (!info) return <div className="page narrow">{error ? <Banner tone="error">{error}</Banner> : <p className="hint">Loading</p>}</div>;

  return (
    <div className="page narrow">
      <h1>Settings</h1>
      <p className="lead">Gemini listens to the audio and corrects the draft text. Get a free key in Google AI Studio.</p>

      <form className="panel" onSubmit={(e) => { e.preventDefault(); run(() => api.saveSettings({ api_key: apiKey, model }), "Settings saved."); }}>
        <div className="key-state">
          <KeyRound size={16} aria-hidden="true" />
          {info.has_key ? (
            <span>Key in use: <code>{info.masked}</code> <span className="hint">from {info.source === "saved" ? "this page" : "the GEMINI_API_KEY variable"}</span></span>
          ) : (
            <span>No key yet. Without one, Gemini is skipped and the draft text is used.</span>
          )}
        </div>
        <Field as="label" label="API key" hint="Stored on this computer only, in backend/data/keys.json. Leave empty to keep the current key.">
          <input className="input" type="password" value={apiKey} autoComplete="off" onChange={(e) => setApiKey(e.target.value)} />
        </Field>
        <Field as="label" label="Model name" hint="Model names change. Check the list in AI Studio if Gemini stops working.">
          <input className="input" type="text" value={model} onChange={(e) => setModel(e.target.value)} />
        </Field>
        {error && <Banner tone="error">{error}</Banner>}
        {message && <Banner tone="ok">{message}</Banner>}
        <div className="form-actions">
          {info.source === "saved" && <Button onClick={() => run(api.deleteKey, "Key removed.")} disabled={busy}>Remove saved key</Button>}
          <Button variant="primary" type="submit" loading={busy}>Save settings</Button>
        </div>
      </form>
    </div>
  );
}