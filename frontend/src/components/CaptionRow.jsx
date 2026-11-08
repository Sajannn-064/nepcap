import { memo, useEffect, useRef, useState } from "react";

const SPEAKERS = [["H", "Host"], ["G", "Guest"], ["V", "Voice-over"]];

// One editable caption. `text` is local state so you can type spaces freely;
// every change is also sent up as a new list of words.
const CaptionRow = memo(function CaptionRow({ caption, index, active, onPatch, onText, onDelete, onSplit, onSeek }) {
  const ref = useRef(null);
  const [text, setText] = useState(() => caption.words.map((w) => w.text).join(" "));
  const speaker = caption.words[0]?.speaker ?? "G";
  const invalid = caption.end <= caption.start;
  const id = caption._id;

  useEffect(() => {
    if (active) ref.current?.scrollIntoView({ block: "nearest" });
  }, [active]);

  const time = (key) => (e) => {
    const value = parseFloat(e.target.value);
    if (!Number.isNaN(value)) onPatch(id, { [key]: value });
  };

  return (
    <div ref={ref} className={`caption-row${active ? " active" : ""}${invalid ? " invalid" : ""}`}>
      <div className="row-head">
        <span className="num">{index + 1}</span>
        <button type="button" title="Play from here" onClick={() => onSeek(caption.start)}>▶</button>
        <input type="number" step="0.05" min="0" value={caption.start} onChange={time("start")} aria-label="start seconds" />
        <span>→</span>
        <input type="number" step="0.05" min="0" value={caption.end} onChange={time("end")} aria-label="end seconds" />
        <select value={speaker} onChange={(e) => onPatch(id, { speaker: e.target.value })} aria-label="speaker">
          {SPEAKERS.map(([code, label]) => <option key={code} value={code}>{label}</option>)}
        </select>
        <button type="button" title="Split in two" disabled={caption.words.length < 2} onClick={() => onSplit(id)}>✂</button>
        <button type="button" title="Delete" onClick={() => onDelete(id)}>🗑</button>
      </div>
      <textarea
        rows={2}
        value={text}
        onChange={(e) => { setText(e.target.value); onText(id, e.target.value); }}
        lang="ne"
      />
      {invalid && <p className="field-error">This caption ends before it starts.</p>}
    </div>
  );
});

export default CaptionRow;