import { ArrowRight, Play, Scissors, Trash2 } from "lucide-react";
import { memo, useEffect, useRef, useState } from "react";
import { IconButton, SelectField } from "./ui.jsx";

const SPEAKERS = [["H", "Host"], ["G", "Guest"], ["V", "Voice-over"]];

// One editable caption. `text` is local state so you can type spaces freely;
// every change is also sent up as a new list of words.
const CaptionRow = memo(function CaptionRow({ caption, index, active, colors, onPatch, onText, onDelete, onSplit, onSeek }) {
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
    <div ref={ref} className={`caption-row${active ? " active" : ""}${invalid ? " invalid" : ""}`} style={{ "--speaker": colors[speaker] }}>
      <div className="row-head">
        <span className="index">{index + 1}</span>
        <IconButton label="Play from here" icon={Play} onClick={() => onSeek(caption.start)} />
        <input className="input time" type="number" step="0.05" min="0" value={caption.start} onChange={time("start")} aria-label={`Caption ${index + 1} start, seconds`} />
        <ArrowRight size={12} className="muted-icon" aria-hidden="true" />
        <input className="input time" type="number" step="0.05" min="0" value={caption.end} onChange={time("end")} aria-label={`Caption ${index + 1} end, seconds`} />
        <SelectField compact label={`Caption ${index + 1} speaker`} value={speaker}
                     onValueChange={(v) => onPatch(id, { speaker: v })}
                     options={SPEAKERS.map(([code, label]) => ({ value: code, label, swatch: colors[code] }))} />
        <span className="spacer" />
        <IconButton label="Split in two" icon={Scissors} disabled={caption.words.length < 2} onClick={() => onSplit(id)} />
        <IconButton label="Delete caption" icon={Trash2} onClick={() => onDelete(id)} />
      </div>
      <textarea
        className="input caption-text"
        rows={2}
        value={text}
        lang="ne"
        aria-label={`Caption ${index + 1} text`}
        onChange={(e) => { setText(e.target.value); onText(id, e.target.value); }}
      />
      {invalid && <p className="field-error">This caption ends before it starts.</p>}
    </div>
  );
});

export default CaptionRow;