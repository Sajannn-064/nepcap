import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";

const STATE_LABEL = {
  queued: "waiting", running: "working", ready: "ready to edit", rendering: "rendering", error: "failed",
};

function UploadForm() {
  const navigate = useNavigate();
  const [languages, setLanguages] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => { api.languages().then(setLanguages).catch((e) => setError(e.message)); }, []);

  const submit = async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const data = new FormData(form);
    // an empty optional file input would be sent as an empty part: leave those out
    for (const name of ["draft", "tags"]) {
      if (!data.get(name)?.name) data.delete(name);
    }
    setBusy(true);
    setError("");
    try {
      const job = await api.createJob(data);
      navigate(`/jobs/${job.id}`);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <form className="card" onSubmit={submit}>
      <h2>New video</h2>
      <label className="field">
        <span>Video or audio file</span>
        <input type="file" name="file" required accept="video/*,audio/*,.mkv,.m4a" />
      </label>
      <div className="row">
        <label className="field">
          <span>Language</span>
          <select name="lang" defaultValue="ne">
            {languages.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
          </select>
        </label>
        <label className="field">
          <span>Run the speech model on</span>
          <select name="device" defaultValue="cpu">
            <option value="cpu">CPU (slow, works everywhere)</option>
            <option value="cuda">NVIDIA GPU (fast)</option>
          </select>
        </label>
      </div>
      <details>
        <summary>Advanced: bring your own draft or Gemini text</summary>
        <p className="hint">
          Use these when the speech model cannot run on this computer. Make <code>draft.json</code> in Colab and paste
          Gemini’s answer from AI Studio into a text file. Line numbers are added automatically if they are missing.
        </p>
        <label className="field"><span>draft.json</span><input type="file" name="draft" accept=".json,application/json" /></label>
        <label className="field"><span>Gemini’s tagged lines (.txt)</span><input type="file" name="tags" accept=".txt,text/plain" /></label>
      </details>
      {error && <p className="banner error">{error}</p>}
      <button type="submit" className="primary" disabled={busy}>{busy ? "Uploading…" : "Upload and start"}</button>
    </form>
  );
}

export default function Home() {
  const [jobs, setJobs] = useState(null);
  const [error, setError] = useState("");
  const working = jobs?.some((j) => ["queued", "running", "rendering"].includes(j.state));

  useEffect(() => { api.listJobs().then(setJobs).catch((e) => setError(e.message)); }, []);
  useEffect(() => {
    if (!working) return undefined;
    const timer = setInterval(() => api.listJobs().then(setJobs).catch(() => {}), 3000);
    return () => clearInterval(timer);
  }, [working]);

  return (
    <>
      <UploadForm />
      <h2>Your videos</h2>
      {error && <p className="banner error">{error}</p>}
      {jobs && jobs.length === 0 && <p className="hint">Nothing here yet. Upload a video above.</p>}
      <ul className="job-list">
        {(jobs ?? []).map((j) => (
          <li key={j.id}>
            <Link to={`/jobs/${j.id}`}>{j.name}</Link>
            <span className={`badge ${j.state}`}>{STATE_LABEL[j.state]}</span>
            <small>{new Date(j.created * 1000).toLocaleString()}</small>
          </li>
        ))}
      </ul>
    </>
  );
}