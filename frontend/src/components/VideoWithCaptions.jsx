import { useEffect, useRef, useState } from "react";
import { fileUrl } from "../api.js";
import { useElementHeight } from "../hooks/useElementHeight.js";

const PUNCTUATION = /[,?!।.…]+/g;

function rgba(hex, opacity) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${opacity})`;
}

/**
 * The video with an approximate caption overlay drawn by the browser (live, no FFmpeg needed).
 * The real burned-in look comes from FFmpeg ("Preview frame" / Render); this is a quick guide.
 * It owns the current-time state so the rest of the editor does not re-render 60 times a second.
 */
export default function VideoWithCaptions({ jobId, videoRef, captions, style, onActiveChange }) {
  const wrapRef = useRef(null);
  const height = useElementHeight(wrapRef);
  const [now, setNow] = useState(0);

  useEffect(() => {
    const video = videoRef.current;
    if (!video) return undefined;
    let frame = 0;
    const tick = () => {
      setNow(video.currentTime);
      frame = requestAnimationFrame(tick);
    };
    const start = () => { cancelAnimationFrame(frame); tick(); };
    const stop = () => { cancelAnimationFrame(frame); setNow(video.currentTime); };
    video.addEventListener("play", start);
    for (const name of ["pause", "ended", "seeked", "loadedmetadata"]) video.addEventListener(name, stop);
    return () => {
      cancelAnimationFrame(frame);
      video.removeEventListener("play", start);
      for (const name of ["pause", "ended", "seeked", "loadedmetadata"]) video.removeEventListener(name, stop);
    };
  }, [videoRef]);

  const activeId = captions.find((c) => now >= c.start && now < c.end)?._id ?? null;
  useEffect(() => { onActiveChange(activeId); }, [activeId, onActiveChange]);
  const active = captions.find((c) => c._id === activeId);

  const scale = height / 960;                    // outline / padding are defined for a 960-pixel-high video
  const position =
    style.position === "top" ? { top: `${style.margin_percent}%` }
    : style.position === "bottom" ? { bottom: `${style.margin_percent}%` }
    : { top: "50%", transform: "translateY(-50%)" };
  const look = style.box
    ? { background: rgba(style.box_color, style.box_opacity), padding: `${style.box_padding * scale / 2}px ${style.box_padding * scale}px` }
    : {
        WebkitTextStroke: `${style.outline * scale * 2}px ${style.outline_color}`,
        paintOrder: "stroke fill",
        textShadow: style.shadow ? `${style.shadow * scale}px ${style.shadow * scale}px 0 rgba(0,0,0,.6)` : "none",
      };

  return (
    <div className="video-wrap" ref={wrapRef}>
      <video ref={videoRef} src={fileUrl(jobId, "video")} controls preload="metadata" />
      {active && (
        <div className="overlay" style={{ left: `${style.side_margin_percent}%`, right: `${style.side_margin_percent}%`, ...position }}>
          <span
            style={{
              fontSize: (height * style.size_percent) / 100,
              fontWeight: style.bold ? 700 : 400,
              fontStyle: style.italic ? "italic" : "normal",
              fontFamily: `${style.font ? `"${style.font}", ` : ""}"Noto Sans Devanagari", sans-serif`,
              lineHeight: 1.2,
              ...look,
            }}
          >
            {active.words.map((w, i) => {
              const text = w.text.replace(PUNCTUATION, "");
              return text ? <span key={i} style={{ color: style.colors[w.speaker] }}>{text} </span> : null;
            })}
          </span>
        </div>
      )}
    </div>
  );
}