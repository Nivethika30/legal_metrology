import "../styles/Compliance.css";

function ComplianceSummary({ compliance = {} }) {
    const results = compliance.results || [];
    const passed = results.filter((item) => item.status === "pass" || item.compliant === true).length;
    const failed = results.filter((item) => item.status === "fail" || item.compliant === false).length;
    const review = results.filter((item) => item.status === "not_checked").length;
    const status = compliance.status || (failed ? "Non-compliant" : "Compliant");
    const total = results.length || 1;
    const score = Math.round((passed / total) * 100);
    return (
        <section className={`summary-card ${failed ? "has-failures" : ""}`}>
            <span className="eyebrow">Compliance assessment</span>
            <div className="summary-topline"><div><h2>{status}</h2><p>{compliance.message || "The declarations below were evaluated against applicable rules."}</p></div><div className="compliance-score"><b>{score}%</b><span>compliant</span></div></div>
            <div className="summary-counts"><span><b>{passed}</b> passed</span><span><b>{failed}</b> require attention</span><span><b>{review}</b> review</span></div>
        </section>
    );
}

export default ComplianceSummary;
