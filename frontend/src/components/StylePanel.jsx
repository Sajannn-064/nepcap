import { AlignVerticalJustifyCenter, AlignVerticalJustifyEnd, AlignVerticalJustifyStart, Check } from "lucide-react";
import { rgba } from "../color.js";
import { Segmented, SliderField, Toggle } from "./ui.jsx";

const SPEAKERS = [["H", "Host"], ["G", "Guest"], ["V", "Voice-over"]];
const POSITION_ICONS = { top: AlignVerticalJustifyStart, middle: AlignVerticalJustifyCenter, bottom: AlignVerticalJustifyEnd };
const ALIGN = { top: "flex-start", middle: "center", bottom: "flex-end" };

// A tiny picture of a template: its colour, weight, background box and vertical position.
function TemplateTile({ name, template, selected, onSelect }) {
  const sample = {
    color: template.colors.G,
    fontWeight: template.bold ? 700 : 400,
    background: template.box ? rgba(template.box_color, template.box_opacity) : "transparent",
    WebkitTextStroke: template.box ? "0" : "3px #000",
    paintOrder: "stroke fill",
    padding: template.box ? "1px 6px" : 0,
  };
  return (
    <button type="button" className={`tile${selected ? " on" : ""}`} onClick={onSelect} aria-pressed={selected}>
      <span className="tile-sample" style={{ alignItems: ALIGN[template.position] }}><span style={sample}>Caption</span></span>
      <span className="tile-name">{name}{selected && <Check size={13} aria-hidden="true" />}</span>
    </button>
  );
}

// Controls for how the captions look. `style` is the same object the server stores (style.json).
export default function StylePanel({ style, templates, positions, animations, onChange }) {
  const set = (key, value) => onChange({ ...style, [key]: value });

  return (
    <div className="style-panel">
      <section>
        <h3>Template</h3>
        <div className="tiles">
          {Object.entries(templates).map(([name, t]) => (
            <TemplateTile key={name} name={name} template={t} selected={style.name === name} onSelect={() => onChange({ ...t })} />
          ))}
        </div>
      </section>

      <section>
        <h3>Speaker colours</h3>
        <div className="colors">
          {SPEAKERS.map(([code, label]) => (
            <label key={code} className="color-pick">
              <input type="color" value={style.colors[code]}
                     onChange={(e) => set("colors", { ...style.colors, [code]: e.target.value.toUpperCase() })} />
              <i style={{ background: style.colors[code] }} aria-hidden="true" />
              <span>{label}</span>
              <code>{style.colors[code]}</code>
            </label>
          ))}
        </div>
      </section>

      <section>
        <h3>Position</h3>
        <Segmented label="Position" value={style.position} onValueChange={(v) => set("position", v)}
                   options={positions.map((p) => ({ value: p, label: p[0].toUpperCase() + p.slice(1), icon: POSITION_ICONS[p] }))} />
        <SliderField label="Distance from the edge" unit="%" value={style.margin_percent} min={0} max={40} step={1}
                     disabled={style.position === "middle"} onChange={(v) => set("margin_percent", v)} />
      </section>

      <section>
        <h3>Text</h3>
        <SliderField label="Size" unit="% of height" value={style.size_percent} min={2} max={10} step={0.1} onChange={(v) => set("size_percent", Math.round(v * 10) / 10)} />
        <label className="field">
          <span className="label">Font</span>
          <input className="input" type="text" value={style.font ?? ""} placeholder="Default for the language"
                 onChange={(e) => set("font", e.target.value.trim() === "" ? null : e.target.value)} />
        </label>
        <Toggle checked={style.bold} onCheckedChange={(v) => set("bold", v)}>Bold</Toggle>
      </section>

      <section>
        <h3>Background</h3>
        <Toggle checked={style.box} onCheckedChange={(v) => set("box", v)}>Box behind the text</Toggle>
        {style.box ? (
          <>
            <SliderField label="Box opacity" value={style.box_opacity} min={0} max={1} step={0.05} onChange={(v) => set("box_opacity", Math.round(v * 100) / 100)} />
            <label className="color-pick">
              <input type="color" value={style.box_color} onChange={(e) => set("box_color", e.target.value.toUpperCase())} />
              <i style={{ background: style.box_color }} aria-hidden="true" />
              <span>Box colour</span>
              <code>{style.box_color}</code>
            </label>
          </>
        ) : (
          <SliderField label="Outline thickness" value={style.outline} min={0} max={8} step={0.5} onChange={(v) => set("outline", v)} />
        )}
      </section>

      <section>
        <h3>Animation</h3>
        <Segmented label="Animation" value={style.animation} onValueChange={(v) => set("animation", v)}
                   options={animations.map((a) => ({ value: a, label: a[0].toUpperCase() + a.slice(1) }))} />
        <p className="hint">The overlay on the video is a quick guide and does not show animations. “Preview exact frame” shows the real result.</p>
      </section>
    </div>
  );
}