import "../styles/Rules.css";

/** @param {{ rule: { ruleNumber: string, title: string, description: string, mandatory: boolean | null, section: string, source: string, lastUpdated: string } }} props */
export default function RuleCard({ rule }) {
  const mandatory = rule.mandatory === true;
  return <article className="library-rule-card"><div className="library-rule-card-header"><span className="rule-number">{rule.ruleNumber}</span><span className={`requirement-badge ${mandatory ? "mandatory" : "optional"}`}>{mandatory ? "Mandatory" : "Optional"}</span></div><h3>{rule.title}</h3><p>{rule.description}</p><dl className="rule-metadata"><div><dt>Legal section</dt><dd>{rule.section}</dd></div><div><dt>Source document</dt><dd>{rule.source}</dd></div><div><dt>Last updated</dt><dd>{formatDate(rule.lastUpdated)}</dd></div></dl></article>;
}

function formatDate(value) { const date = new Date(`${value}T00:00:00`); return !value || Number.isNaN(date.getTime()) ? "—" : date.toLocaleDateString(undefined, { day: "2-digit", month: "short", year: "numeric" }); }
