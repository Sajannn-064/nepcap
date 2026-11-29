import { ChevronLeft, Circle, Check, Trash2, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api.js";
import Editor from "../components/Editor.jsx";
import { Banner, Button, ConfirmDialog, Spinner, StatusBadge } from "../components/ui.jsx";

const STEPS = [
  ["vad", "Find where people speak"],
  ["draft", "Write a rough draft"],
  ["correct", "Correct the text and tag speakers with Gemini"],
  ["captions", "Build short captions"],
];

function Progress({ job }) {
  const current = STEPS.findIndex(([key]) => key === job.stage);
  return (
    <ol className="steps">
      {STEPS.map(([key, label], i) => {
        let icon = <Circle size={16} aria-hidden="true" />;
        let state = "todo";
        if (job.state === "ready" || i < current) { icon = <Check size={16} aria-hidden="true" />; state = "done"; }
        else if (i === current) {
          state = job.state === "error" ? "failed" : "active";
          icon = job.state === "error" ? <X size={16} aria-hidden="true" /> : <Spinner />;
        }
        return <li key={key} className={`step ${state}`}><span className="step-icon">{icon}</span>{label}</li>;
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
    await api.deleteJob(id);
    navigate("/");
  };

  if (error) return <div className="page narrow"><Banner tone="error">{error}</Banner><Link to="/">Back to your videos</Link></div>;
  if (!job) return <div className="page narrow"><p className="hint">Loading</p></div>;

  const editable = job.files.captions && (job.state === "ready" || job.state === "rendering");

  return (
    <div className={`page ${editable ? "wide" : "narrow"}`}>
      <Link to="/" className="back"><ChevronLeft size={14} aria-hidden="true" />Videos</Link>
      <div className="page-head">
        <h1>{job.name}</h1>
        <StatusBadge state={job.state} />
        <span className="spacer" />
        {!working && (
          <ConfirmDialog
            trigger={<Button variant="ghost" icon={Trash2}>Delete</Button>}
            title="Delete this video?"
            description="The video, the captions and every file made for it are removed from this computer. This cannot be undone."
            confirmLabel="Delete video"
            onConfirm={remove}
          />
        )}
      </div>

      {job.warnings.map((w) => <Banner key={w} tone="warn">{w}</Banner>)}

      {(job.state === "queued" || job.state === "running") && (
        <div className="panel">
          <Progress job={job} />
          <p className="hint">{job.message}</p>
          <p className="hint">The speech model is slow on a CPU. You can leave this page and come back.</p>
        </div>
      )}

      {job.state === "error" && (
        <div className="panel">
          <Progress job={job} />
          <Banner tone="error">{job.error}</Banner>
        </div>
      )}

      {editable && <Editor job={job} onRender={render} />}
    </div>
  );
}