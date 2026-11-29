import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { HashRouter } from "react-router-dom";
import "@fontsource-variable/inter";                      // UI text
import "@fontsource-variable/noto-sans-devanagari";       // Nepali text, so it looks right on any computer
import App from "./App.jsx";
import "./styles.css";

// HashRouter keeps the route after a "#" (e.g. /#/jobs/abc), so a refresh works
// even when the built page is served as plain files by FastAPI.
createRoot(document.getElementById("root")).render(
  <StrictMode>
    <HashRouter>
      <App />
    </HashRouter>
  </StrictMode>
);