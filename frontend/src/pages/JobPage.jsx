import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api.js";
import Editor from "../components/Editor.jsx";

const STEPS = [
  ["vad", "Find where people speak"],
  ["draft", "Write a rough draft"],
  ["correct", "Correct the text and tag speakers (Gemini)"],
  ["captions", "Build short captions"],
];

function Progress({ job }) {
  const current = STEPS.findIndex(([key]) => key === job.stage);
  return (
    <ol className="steps">
      {STEPS.map(([key, label], i) => {
        let mark = "○";
        if (job.state === "ready" || i < current) mark = "✓";
        else if (i === current) mark = job.state === "error" ? "✗" : "…";
        return <li key={key} className={i === current ? "current" : ""}><span>{mark}</span> {label}</li>;
      })}
    </ol>
  );
}

export default function JobPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [job, setJob] = useState(null);
  const [error, setError] = useState("");
  const working = job && ["queued", "running", "rendering"].includes(job.state);

  useEffect(() => {
    let alive = true;
    api.getJob(id).then((j) => alive && setJob(j)).catch((e) => alive && setError(e.message));
    return () => { alive = false; };
  }, [id]);

  // poll while the server is busy with this job
  useEffect(() => {
    if (!working) return undefined;
    const timer = setInterval(() => api.getJob(id).then(setJob).catch(() => {}), 1500);
    return () => clearInterval(timer);
  }, [id, working]);

  const render = async () => setJob(await api.renderJob(id));

  const remove = async () => {
    if (!window.confirm("Delete this video and all its files?")) return;
    await api.deleteJob(id);
    navigate("/");
  };

  if (error) return <p className="banner error">{error} <Link to="/">Back</Link></p>;
  if (!job) return <p>Loading…</p>;

  const editable = job.files.captions && (job.state === "ready" || job.state === "rendering");

  return (
    <>
      <p><Link to="/">← All videos</Link></p>
      <h2>{job.name}</h2>

      {job.warnings.map((w) => <p key={w} className="banner warn">⚠ {w}</p>)}

      {(job.state === "queued" || job.state === "running") && (
        <div className="card">
          <Progress job={job} />
          <p className="hint">{job.message}</p>
          <p className="hint">The speech model is slow on a CPU. You can leave this page and come back.</p>
        </div>
      )}

      {job.state === "error" && (
        <div className="card">
          <Progress job={job} />
          <p className="banner error">{job.error}</p>
        </div>
      )}

      {editable && <Editor job={job} onRender={render} />}

      {!working && <p><button type="button" onClick={remove}>Delete this video</button></p>}
    </>
  );
}