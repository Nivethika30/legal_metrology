import "../styles/Compliance.css";

function ComplianceTable({ results = [] }) {
    if (!results.length) return null;
    return (
        <section className="compliance-table-card" aria-labelledby="compliance-table-heading">
            <div className="section-heading"><div><span className="eyebrow">Category rules</span><h2 id="compliance-table-heading">Compliance verification</h2></div><p>Only rules relevant to the identified product category are evaluated.</p></div>
            <div className="table-scroll"><table className="compliance-table"><thead><tr><th>Rule</th><th>Expected</th><th>Extracted</th><th>Status</th><th>Remarks</th></tr></thead><tbody>{results.map((rule, index) => <tr key={rule.rule_id || index}><td><strong>{rule.rule_name || rule.rule_id}</strong></td><td>{rule.expected || "Required declaration"}</td><td>{rule.extracted || "Not found"}</td><td><span className={`table-status ${rule.status}`}>{rule.status.replaceAll("_", " ")}</span></td><td>{rule.message}</td></tr>)}</tbody></table></div>
        </section>
    );
}

export default ComplianceTable;
