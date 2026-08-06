import "../styles/Compliance.css";

function Recommendations({ recommendations = [] }) {
    if (!recommendations.length) return null;
    return <section className="recommendations-card"><span className="eyebrow">Next steps</span><h2>Recommendations</h2><ul>{recommendations.map((item) => <li key={item}>{item}</li>)}</ul></section>;
}

export default Recommendations;
