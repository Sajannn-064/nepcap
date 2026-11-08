import { NavLink, Route, Routes } from "react-router-dom";
import Home from "./pages/Home.jsx";
import JobPage from "./pages/JobPage.jsx";
import Settings from "./pages/Settings.jsx";

export default function App() {
  return (
    <>
      <header className="topbar">
        <span className="brand">NepCap</span>
        <nav>
          <NavLink to="/" end>Jobs</NavLink>
          <NavLink to="/settings">Settings</NavLink>
        </nav>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/jobs/:id" element={<JobPage />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="*" element={<p>Page not found.</p>} />
        </Routes>
      </main>
    </>
  );
}