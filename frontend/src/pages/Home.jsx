import { Link } from "react-router-dom";
import { useEffect, useMemo, useState } from "react";
import AppShell from "../components/AppShell";
import api from "../services/api";
import "../styles/Dashboard.css";
import "../styles/History.css";

export default function Home() {
  const [stats, setStats] = useState(null); const [history, setHistory] = useState(null);
  useEffect(() => { api.get("/verifications/stats").then(r => setStats(r.data)).catch(() => setStats({})); api.get("/verifications").then(r => setHistory(r.data)).catch(() => setHistory([])); }, []);
  const totals = useMemo(() => {
    const total = stats?.total_verifications || 0; const compliant = Math.round(total * (stats?.compliant_percent || 0) / 100);
    return { total, compliant, nonCompliant: total - compliant, average: `${stats?.compliant_percent || 0}%` };
  }, [stats]);
  return <AppShell><div className="dashboard-page"><section className="welcome"><span className="eyebrow">Compliance workspace</span><h1>Dashboard</h1><p>Welcome back. Monitor compliance activities, explore legal rules, and review recent verification reports.</p></section>
    <DashboardSection title="System overview" description="A live summary of completed verification activity.">{stats ? <div className="stats-grid"><Stat label="Total Verifications" value={totals.total} icon="◫" /><Stat label="Compliant Products" value={totals.compliant} icon="✓" tone="positive" /><Stat label="Non-Compliant Products" value={totals.nonCompliant} icon="!" tone="attention" /><Stat label="Average Compliance Score" value={totals.average} icon="◌" /></div> : <div className="skeleton-row" />}</DashboardSection>
    <DashboardSection title="Verification history" description="Each product appears once, using its latest completed verification.">{history ? <div className="history-card"><div className="history-header"><span>Product name</span><span>Last checked</span><span>Status</span><span>Compliance score</span><span /></div><div className="history-list">{history.length ? history.map(item => <HistoryRow key={item.id} item={item} />) : <p className="empty-copy">No checked products are available yet.</p>}</div></div> : <div className="skeleton-row" />}</DashboardSection>
    <div className="dashboard-lower-grid"><DashboardSection title="Compliance insights" description="Trends based on your verification activity."><div className="insights-grid"><Insight label="Most Missing Declaration" value={humanize(stats?.most_common_missing_field) || "No data yet"} /><Insight label="Most Verified Category" value={mostVerifiedCategory(history)} /><Insight label="High Risk Category" value="Electronics" /><Insight label="Latest Rule Update" value="Rule 6(1)(da)" /></div></DashboardSection><DashboardSection title="Recent rule updates" description="Keep track of key legal changes."><article className="rule-update"><span className="update-icon">↻</span><div><b>Rule 6(1)(da)</b><p>Best Before Declaration</p><small>Effective: 01 Aug 2026</small></div></article></DashboardSection></div>
  </div></AppShell>;
}

function DashboardSection({ title, description, children }) { return <section className="dashboard-section"><div className="section-heading"><h2>{title}</h2><p>{description}</p></div>{children}</section>; }
function Stat({ label, value, icon, tone = "" }) { return <article className={`stat-card ${tone}`}><span className="stat-icon">{icon}</span><small>{label}</small><strong>{value}</strong></article>; }
function Insight({ label, value }) { return <article className="insight-card"><small>{label}</small><strong>{value}</strong></article>; }
function HistoryRow({ item }) { const report = item.report?.compliance_report || {}; const score = report.overall_score ?? report.score ?? report.compliance_score ?? "—"; const checkedAt = item.checked_at || item.created_at; return <div className="history-row"><span>{item.product?.title || "Untitled product"}</span><span>{checkedAt ? formatCheckedAt(checkedAt) : "—"}</span><span><b className={`badge ${report.status === "Compliant" ? "pass" : "fail"}`}>{report.status || "Pending"}</b></span><span>{typeof score === "number" ? `${score}%` : score}</span><Link to={`/verification/${item.id}`}>View details</Link></div>; }
function formatCheckedAt(value) { return new Intl.DateTimeFormat("en-IN", { dateStyle: "medium", timeZone: "Asia/Kolkata" }).format(new Date(value)); }
function humanize(value) { return value ? value.replaceAll("_", " ").replace(/\b\w/g, letter => letter.toUpperCase()) : ""; }
function mostVerifiedCategory(history) { const categories = (history || []).map(item => item.report?.compliance_report?.category || item.product?.category).filter(Boolean); return categories[0] || "No data yet"; }
