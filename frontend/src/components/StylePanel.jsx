const SPEAKERS = [["H", "Host"], ["G", "Guest"], ["V", "Voice-over"]];

function Slider({ label, value, min, max, step, onChange, disabled }) {
  return (
    <label className="field">
      <span>{label}: <b>{value}</b></span>
      <input type="range" min={min} max={max} step={step} value={value} disabled={disabled}
             onChange={(e) => onChange(parseFloat(e.target.value))} />
    </label>
  );
}

// Controls for how the captions look. `style` is the same object the server stores (style.json).
export default function StylePanel({ style, templates, positions, animations, onChange }) {
  const set = (key, value) => onChange({ ...style, [key]: value });

  return (
    <div className="style-panel">
      <h3>Template</h3>
      <div className="chips">
        {Object.keys(templates).map((name) => (
          <button key={name} type="button" className={style.name === name ? "chip on" : "chip"}
                  onClick={() => onChange({ ...templates[name] })}>
            {name}
          </button>
        ))}
      </div>

      <h3>Colours</h3>
      <div className="colors">
        {SPEAKERS.map(([code, label]) => (
          <label key={code} className="field inline">
            <span>{label}</span>
            <input type="color" value={style.colors[code]}
                   onChange={(e) => set("colors", { ...style.colors, [code]: e.target.value.toUpperCase() })} />
          </label>
        ))}
      </div>

      <h3>Position</h3>
      <div className="chips">
        {positions.map((p) => (
          <button key={p} type="button" className={style.position === p ? "chip on" : "chip"} onClick={() => set("position", p)}>{p}</button>
        ))}
      </div>
      <Slider label="Distance from edge (%)" value={style.margin_percent} min={0} max={40} step={1}
              disabled={style.position === "middle"} onChange={(v) => set("margin_percent", v)} />

      <h3>Text</h3>
      <Slider label="Size (% of video height)" value={style.size_percent} min={2} max={10} step={0.1} onChange={(v) => set("size_percent", v)} />
      <label className="field">
        <span>Font (empty = default for the language)</span>
        <input type="text" value={style.font ?? ""} placeholder="Noto Sans Devanagari"
               onChange={(e) => set("font", e.target.value.trim() === "" ? null : e.target.value)} />
      </label>
      <label className="check"><input type="checkbox" checked={style.bold} onChange={(e) => set("bold", e.target.checked)} /> Bold</label>

      <h3>Background</h3>
      <label className="check"><input type="checkbox" checked={style.box} onChange={(e) => set("box", e.target.checked)} /> Box behind the text</label>
      {style.box ? (
        <>
          <Slider label="Box opacity" value={style.box_opacity} min={0} max={1} step={0.05} onChange={(v) => set("box_opacity", v)} />
          <label className="field inline"><span>Box colour</span>
            <input type="color" value={style.box_color} onChange={(e) => set("box_color", e.target.value.toUpperCase())} />
          </label>
        </>
      ) : (
        <Slider label="Outline thickness" value={style.outline} min={0} max={8} step={0.5} onChange={(v) => set("outline", v)} />
      )}

      <h3>Animation</h3>
      <div className="chips">
        {animations.map((a) => (
          <button key={a} type="button" className={style.animation === a ? "chip on" : "chip"} onClick={() => set("animation", a)}>{a}</button>
        ))}
      </div>
      <p className="hint">The live overlay on the video is a quick guide and does not show animations.
        Use “Preview frame” to see the exact FFmpeg result.</p>
    </div>
  );
}