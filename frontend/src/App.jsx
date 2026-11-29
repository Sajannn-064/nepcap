import { Captions } from "lucide-react";
import { NavLink, Route, Routes } from "react-router-dom";
import { Tooltip } from "radix-ui";
import Home from "./pages/Home.jsx";
import JobPage from "./pages/JobPage.jsx";
import Settings from "./pages/Settings.jsx";

export default function App() {
  return (
    <Tooltip.Provider delayDuration={250}>
      <header className="topbar">
        <div className="topbar-inner">
          <NavLink to="/" className="brand" aria-label="NepCap home">
            <span className="brand-mark"><Captions size={16} aria-hidden="true" /></span>
            NepCap
          </NavLink>
          <nav aria-label="Main">
            <NavLink to="/" end>Videos</NavLink>
            <NavLink to="/settings">Settings</NavLink>
          </nav>
        </div>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/jobs/:id" element={<JobPage />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="*" element={<div className="page narrow"><p>Page not found.</p></div>} />
        </Routes>
      </main>
    </Tooltip.Provider>
  );
}