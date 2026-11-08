import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Saving logic for the editor.
 *
 * `rev` is a counter the editor bumps on every edit. We remember the last rev that reached
 * the server (savedRev); if rev differs, there are unsaved changes.
 *  - enabled = true  -> wait 800 ms after the last edit, then save by itself (auto-save)
 *  - enabled = false -> only save when saveNow() is called (the Save button)
 *
 * status: "saved" | "unsaved" | "saving" | "error"
 */
export function useSaver({ project, rev, enabled, save }) {
  const [status, setStatus] = useState("saved");
  const [error, setError] = useState("");
  const savedRev = useRef(rev);
  const inflight = useRef(null);            // the save request that is running right now, if any
  const latest = useRef({ project, rev });
  latest.current = { project, rev };        // always points at the newest edit

  // any edit makes the status "unsaved" (unless a save is in progress)
  useEffect(() => {
    if (rev !== savedRev.current) setStatus((s) => (s === "saving" ? s : "unsaved"));
  }, [rev]);

  // returns true when everything is saved, false if the save failed
  const saveNow = useCallback(async () => {
    for (;;) {
      if (inflight.current) {
        await inflight.current;             // wait for the running save, then check again
        continue;
      }
      const { project: p, rev: r } = latest.current;
      if (r === savedRev.current) {
        setStatus("saved");
        return true;
      }
      setStatus("saving");
      setError("");
      const request = save(p).then(
        () => { savedRev.current = r; return null; },
        (err) => err
      );
      inflight.current = request;
      const err = await request;
      inflight.current = null;
      if (err) {
        setError(err.message);
        setStatus("error");
        return false;
      }
    }
  }, [save]);

  // auto-save: debounce 800 ms after the last edit
  useEffect(() => {
    if (!enabled || rev === savedRev.current) return undefined;
    const timer = setTimeout(saveNow, 800);
    return () => clearTimeout(timer);
  }, [enabled, rev, saveNow]);

  // warn before closing the tab with unsaved changes
  useEffect(() => {
    if (status === "saved") return undefined;
    const warn = (e) => e.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [status]);

  return { status, error, saveNow };
}