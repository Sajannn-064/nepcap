import { ChevronRight, FileJson, FileText, FileVideo, Upload, Video } from "lucide-react";
import { Collapsible } from "radix-ui";
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { Banner, Button, Field, SelectField, Segmented, StatusBadge } from "../components/ui.jsx";

function timeAgo(seconds) {
  const diff = Math.round(seconds - Date.now() / 1000);          // negative = in the past
  const units = [["day", 86400], ["hour", 3600], ["minute", 60]];
  const fmt = new Intl.RelativeTimeFormat("en", { numeric: "auto" });
  for (const [unit, size] of units) {
    if (Math.abs(diff) >= size) return fmt.format(Math.round(diff / size), unit);
  }
  return "just now";
}

const formatSize = (bytes) => (bytes > 1e6 ? `${(bytes / 1e6).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1e3))} KB`);

// A clickable, drop-able area for one file.
function Dropzone({ file, onFile }) {
  const input = useRef(null);
  const [over, setOver] = useState(false);
  const pick = (f) => f && onFile(f);
  return (
    <div
      className={`dropzone${over ? " over" : ""}${file ? " filled" : ""}`}
      onDragOver={(e) => { e.preventDefault(); setOver(true); }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); pick(e.dataTransfer.files[0]); }}
    >
      <input ref={input} type="file" hidden accept="video/*,audio/*,.mkv,.m4a" onChange={(e) => pick(e.target.files[0])} />
      {file ? (
        <>
          <FileVideo size={22} aria-hidden="true" />
          <div className="dz-text"><strong>{file.name}</strong><span>{formatSize(file.size)}</span></div>
          <Button size="sm" onClick={() => input.current.click()}>Change</Button>
        </>
      ) : (
        <button type="button" className="dz-empty" onClick={() => input.current.click()}>
          <Upload size={22} aria-hidden="true" />
          <strong>Choose a video, or drop it here</strong>
          <span>Short podcast clips work best (MP4, MOV, MKV, WebM, or audio)</span>
        </button>
      )}
    </div>
  );
}

function OptionalFile({ icon: Icon, label, hint, file, onFile, accept }) {
  const input = useRef(null);
  return (
    <div className="optional-file">
      <Icon size={16} aria-hidden="true" />
      <div className="dz-text"><strong>{label}</strong><span>{file ? file.name : hint}</span></div>
      <input ref={input} type="file" hidden accept={accept} onChange={(e) => onFile(e.target.files[0] ?? null)} />
      <Button size="sm" onClick={() => input.current.click()}>{file ? "Change" : "Choose file"}</Button>
    </div>
  );
}

function UploadForm() {
  const navigate = useNavigate();
  const [languages, setLanguages] = useState([]);
  const [file, setFile] = useState(null);
  const [lang, setLang] = useState("ne");
  const [device, setDevice] = useState("cpu");
  const [draft, setDraft] = useState(null);
  const [tags, setTags] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => { api.languages().then(setLanguages).catch((e) => setError(e.message)); }, []);

  const submit = async (e) => {
    e.preventDefault();
    const data = new FormData();
    data.append("file", file);
    data.append("lang", lang);
    data.append("device", device);
    if (draft) data.append("draft", draft);
    if (tags) data.append("tags", tags);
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
    <form className="panel upload" onSubmit={submit}>
      <Dropzone file={file} onFile={setFile} />
      <div className="form-grid">
        <Field label="Language">
          <SelectField label="Language" value={lang} onValueChange={setLang}
                       options={languages.map((l) => ({ value: l.code, label: l.label }))} />
        </Field>
        <Field label="Speech model runs on">
          <Segmented label="Device" value={device} onValueChange={setDevice}
                     options={[{ value: "cpu", label: "CPU" }, { value: "cuda", label: "NVIDIA GPU" }]} />
        </Field>
      </div>

      <Collapsible.Root className="advanced">
        <Collapsible.Trigger className="advanced-trigger">
          <ChevronRight size={14} aria-hidden="true" /> Use my own draft and Gemini text
        </Collapsible.Trigger>
        <Collapsible.Content>
          <p className="hint">
            For computers that cannot run the speech model. Make <code>draft.json</code> in Colab and save Gemini’s
            answer from AI Studio as a text file. Missing line numbers are added for you.
          </p>
          <OptionalFile icon={FileJson} label="draft.json" hint="Rough text from the speech model" file={draft} onFile={setDraft} accept=".json,application/json" />
          <OptionalFile icon={FileText} label="Gemini’s tagged lines" hint="A .txt file with one line per speech piece" file={tags} onFile={setTags} accept=".txt,text/plain" />
        </Collapsible.Content>
      </Collapsible.Root>

      {error && <Banner tone="error">{error}</Banner>}
      <div className="form-actions">
        <Button variant="primary" type="submit" icon={Upload} loading={busy} disabled={!file}>
          {busy ? "Uploading" : "Upload and start"}
        </Button>
      </div>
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
    <div className="page narrow">
      <h1>Add captions to a video</h1>
      <p className="lead">Upload a clip. NepCap finds the speech, writes and corrects the text, and builds short coloured captions you can edit.</p>
      <UploadForm />

      <h2>Your videos</h2>
      {error && <Banner tone="error">{error}</Banner>}
      {jobs && jobs.length === 0 && (
        <div className="empty">
          <Video size={20} aria-hidden="true" />
          <p>No videos yet. Upload one above and it will show up here.</p>
        </div>
      )}
      <ul className="job-list">
        {(jobs ?? []).map((j) => (
          <li key={j.id}>
            <Link to={`/jobs/${j.id}`} className="job-row">
              <span className="job-name">{j.name}</span>
              <StatusBadge state={j.state} />
              <span className="job-time">{timeAgo(j.created)}</span>
              <ChevronRight size={16} aria-hidden="true" />
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}