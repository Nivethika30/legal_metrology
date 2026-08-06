import { Link, useLocation } from "react-router-dom";
import { useEffect, useState } from "react";
import api from "../services/api";
import "../styles/AppShell.css";

const Icon = ({ name }) => <span className="nav-icon" aria-hidden="true">{name}</span>;

export default function AppShell({ children }) {
  const [rulesOpen, setRulesOpen] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [categories, setCategories] = useState([]);
  const location = useLocation();
  useEffect(() => { api.get("/categories").then(({ data }) => setCategories(data || [])).catch(() => setCategories([])); }, []);
  const close = () => setMobileOpen(false);
  return <div className="app-shell">
    <header className="topbar">
      <button className="menu-button" onClick={() => setMobileOpen(!mobileOpen)} aria-label="Toggle navigation">☰</button>
      <Link to="/" className="brand" onClick={close}><span className="brand-mark">LM</span><span>Legal Metrology <b>Checker</b></span></Link>
      <div className="topbar-status"><span className="status-dot" />System operational</div>
    </header>
    <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
      <p className="sidebar-label">Workspace</p>
      <nav>
        <Link onClick={close} className={location.pathname === "/" ? "side-link active" : "side-link"} to="/"><Icon name="⌂" />Dashboard</Link>
        <Link onClick={close} className={location.pathname === "/compliance" ? "side-link active" : "side-link"} to="/compliance"><Icon name="✓" />Compliance verification</Link>
        <Link onClick={close} className={location.pathname.startsWith("/result") || location.pathname.startsWith("/verification") ? "side-link active" : "side-link"} to="/result"><Icon name="▧" />Results</Link>
        <button className={`side-link rules-toggle ${location.pathname === "/rules" ? "active" : ""}`} onClick={() => setRulesOpen(!rulesOpen)}><Icon name="▤" />Rules <span className="chevron">{rulesOpen ? "⌄" : "›"}</span></button>
        {rulesOpen && <div className="rule-nav">{categories.map(category => <Link onClick={close} key={category.id} to={`/rules?category=${encodeURIComponent(category.slug)}`}>{category.name}</Link>)}</div>}
        <Link onClick={close} className={location.pathname === "/about" ? "side-link active" : "side-link"} to="/about"><Icon name="i" />About</Link>
      </nav>
      <div className="sidebar-note"><span>Need assistance?</span><p>Review a product URL to get a complete compliance report.</p></div>
    </aside>
    <main className="shell-content">{children}</main>
  </div>;
}
