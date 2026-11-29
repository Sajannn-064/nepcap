import { Check, CircleAlert, Download, FileText, Film, Image as ImageIcon, Plus, Save, Subtitles } from "lucide-react";
import { Tabs } from "radix-ui";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, fileUrl } from "../api.js";
import { useSaver } from "../hooks/useSaver.js";
import CaptionRow from "./CaptionRow.jsx";
import StylePanel from "./StylePanel.jsx";
import { Banner, Button, LinkMenu, Spinner, Toggle } from "./ui.jsx";
import VideoWithCaptions from "./VideoWithCaptions.jsx";

let nextId = 1;                                   // client-side ids, so rows keep their identity while editing
const round2 = (x) => Math.round(x * 100) / 100;
// times from the server can have many decimals (they are estimated): show 2, but never make a caption empty
const withIds = (captions) => captions.map((c) => {
  const start = round2(c.start);
  const end = round2(c.end);
  return { ...c, start, end: end > start ? end : c.end, _id: nextId++ };
});
const toApi = (project) => ({ captions: project.captions.map(({ _id, ...c }) => c), style: project.style });
const noTimes = (words) => words.map((w) => ({ ...w, start: null, end: null }));
const wordsFromText = (text, speaker) =>
  text.split(/\s+/).filter(Boolean).map((t) => ({ text: t, speaker, start: null, end: null }));

const AUTOSAVE_KEY = "nepcap.autosave";

export default function Editor({ job, onRender }) {
  const [project, setProject] = useState(null);          // { captions: [...with _id], style }
  const [rev, setRev] = useState(0);                     // +1 on every edit (see useSaver)
  const [meta, setMeta] = useState(null);                // style templates etc.
  const [loadError, setLoadError] = useState("");
  const [tab, setTab] = useState("captions");
  const [activeId, setActiveId] = useState(null);
  const [autoSave, setAutoSave] = useState(() => localStorage.getItem(AUTOSAVE_KEY) !== "off");
  const [preview, setPreview] = useState({ url: "", busy: false, error: "" });
  const videoRef = useRef(null);
  const jobId = job.id;

  useEffect(() => {
    Promise.all([api.getProject(jobId), api.styles()])
      .then(([p, styles]) => {
        setProject({ captions: withIds(p.captions), style: p.style });
        setMeta(styles);
      })
      .catch((err) => setLoadError(err.message));
  }, [jobId]);

  const save = useCallback((p) => {
    const bad = p.captions.findIndex((c) => c.end <= c.start);
    if (bad >= 0) return Promise.reject(new Error(`Caption ${bad + 1} ends before it starts.`));
    return api.saveProject(jobId, toApi(p));
  }, [jobId]);

  const { status, error: saveError, saveNow } = useSaver({ project, rev, enabled: autoSave, save });

  const edit = useCallback((change) => {                 // every change to captions or style goes through here
    setProject(change);
    setRev((r) => r + 1);
  }, []);

  const patchCaption = useCallback((id, patch) => edit((p) => ({
    ...p,
    captions: p.captions.map((c) => {
      if (c._id !== id) return c;
      const { speaker, ...rest } = patch;
      let next = { ...c, ...rest };
      if ("start" in rest || "end" in rest) next.words = noTimes(next.words);        // word times would be stale
      if (speaker) next.words = next.words.map((w) => ({ ...w, speaker }));
      return next;
    }),
  })), [edit]);

  const setText = useCallback((id, text) => edit((p) => ({
    ...p,
    captions: p.captions.map((c) => (c._id === id ? { ...c, words: wordsFromText(text, c.words[0]?.speaker ?? "G") } : c)),
  })), [edit]);

  const remove = useCallback((id) => edit((p) => ({ ...p, captions: p.captions.filter((c) => c._id !== id) })), [edit]);

  const split = useCallback((id) => edit((p) => {
    const i = p.captions.findIndex((c) => c._id === id);
    const c = p.captions[i];
    if (!c || c.words.length < 2) return p;
    const cut = Math.ceil(c.words.length / 2);
    const first = noTimes(c.words.slice(0, cut));
    const second = noTimes(c.words.slice(cut));
    const letters = (ws) => ws.reduce((n, w) => n + w.text.length + 1, 0);
    const middle = c.start + ((c.end - c.start) * letters(first)) / (letters(first) + letters(second));
    const parts = [
      { start: c.start, end: middle, words: first, _id: nextId++ },
      { start: middle, end: c.end, words: second, _id: nextId++ },
    ];
    return { ...p, captions: [...p.captions.slice(0, i), ...parts, ...p.captions.slice(i + 1)] };
  }), [edit]);

  const addAtCurrentTime = () => {
    const start = Math.round((videoRef.current?.currentTime ?? 0) * 100) / 100;
    edit((p) => ({
      ...p,
      captions: [...p.captions, { start, end: start + 2, words: [], _id: nextId++ }].sort((a, b) => a.start - b.start),
    }));
  };

  const seek = useCallback((time) => {
    const video = videoRef.current;
    if (!video) return;
    video.currentTime = time;
    video.play();
  }, []);

  const toggleAutoSave = (on) => {
    setAutoSave(on);
    localStorage.setItem(AUTOSAVE_KEY, on ? "on" : "off");
  };

  const handleRender = async () => {
    if (await saveNow()) await onRender();
  };

  const makePreview = async () => {
    setPreview((s) => ({ ...s, busy: true, error: "" }));
    try {
      const blob = await api.preview(jobId, {
        at: videoRef.current?.currentTime ?? 0,
        style: project.style,
        captions: toApi(project).captions,
      });
      setPreview((s) => {
        if (s.url) URL.revokeObjectURL(s.url);
        return { url: URL.createObjectURL(blob), busy: false, error: "" };
      });
    } catch (err) {
      setPreview((s) => ({ ...s, busy: false, error: err.message }));
    }
  };

  if (loadError) return <Banner tone="error">Could not load the captions: {loadError}</Banner>;
  if (!project || !meta) return <p className="hint">Loading the editor</p>;

  const rendering = job.state === "rendering";
  const hasDownloads = job.files.output || job.files.srt || job.files.ass;
  const downloads = [
    job.files.output && { label: "Video with captions (.mp4)", icon: Film, href: fileUrl(jobId, "output", true) },
    job.files.srt && { label: "Captions (.srt)", icon: FileText, href: fileUrl(jobId, "srt", true) },
    job.files.ass && { label: "Styled captions (.ass)", icon: Subtitles, href: fileUrl(jobId, "ass", true) },
  ].filter(Boolean);
  const unsaved = status === "unsaved" || status === "error";

  return (
    <div className="editor">
      <div className="toolbar">
        <Toggle checked={autoSave} onCheckedChange={toggleAutoSave} title="Save automatically when you stop typing">Auto-save</Toggle>
        <span className={`save-status ${status}`} role="status" aria-live="polite">
          {status === "saving" && <><Spinner size={13} />Saving</>}
          {status === "saved" && <><Check size={13} aria-hidden="true" />All changes saved</>}
          {status === "unsaved" && <><i className="dot" aria-hidden="true" />Unsaved changes</>}
          {status === "error" && <><CircleAlert size={13} aria-hidden="true" />Not saved: {saveError}</>}
        </span>
        <span className="spacer" />
        {!autoSave && <Button icon={Save} onClick={saveNow} disabled={!unsaved}>Save</Button>}
        {hasDownloads && !rendering && (
          <LinkMenu title="From the last render" items={downloads}
                    trigger={<Button icon={Download}>Download</Button>} />
        )}
        <Button variant="primary" icon={Film} loading={rendering} onClick={handleRender} disabled={status === "saving"}>
          {rendering ? "Rendering" : "Render video"}
        </Button>
      </div>

      {job.render_error && (
        <Banner tone="error">
          The video could not be rendered: {job.render_error}. The .srt and .ass files are still available from Download.
        </Banner>
      )}

      <div className="columns">
        <section className="left">
          <VideoWithCaptions jobId={jobId} videoRef={videoRef} captions={project.captions}
                             style={project.style} onActiveChange={setActiveId} />
          <Button icon={ImageIcon} onClick={makePreview} loading={preview.busy}>Preview exact frame</Button>
          {preview.error && <p className="field-error">{preview.error}</p>}
          {preview.url && <img className="preview-img" src={preview.url} alt="The current frame with captions burned in" />}
        </section>

        <section className="right">
          <Tabs.Root value={tab} onValueChange={setTab}>
            <Tabs.List className="tabs" aria-label="Editor sections">
              <Tabs.Trigger className="tab" value="captions">Captions <span className="count">{project.captions.length}</span></Tabs.Trigger>
              <Tabs.Trigger className="tab" value="style">Style</Tabs.Trigger>
            </Tabs.List>
            <Tabs.Content value="captions" className="tab-panel">
              <div className="caption-list">
                {project.captions.map((c, i) => (
                  <CaptionRow key={c._id} caption={c} index={i} active={c._id === activeId} colors={project.style.colors}
                              onPatch={patchCaption} onText={setText} onDelete={remove} onSplit={split} onSeek={seek} />
                ))}
                <Button icon={Plus} onClick={addAtCurrentTime}>Add a caption at the current time</Button>
              </div>
            </Tabs.Content>
            <Tabs.Content value="style" className="tab-panel">
              <StylePanel style={project.style} templates={meta.templates} positions={meta.positions}
                          animations={meta.animations} onChange={(style) => edit((p) => ({ ...p, style }))} />
            </Tabs.Content>
          </Tabs.Root>
        </section>
      </div>
    </div>
  );
}