import "../styles/ResultCard.css";

function ResultCard({ result }) {

    if (!result) return null;

    return (
        <div className="result-card">

            <h2>Submission details</h2>

            <p className="success-message">{result.message || "Your product URL was submitted successfully."}</p>

            {result.id && <p><strong>Reference ID</strong><span>{result.id}</span></p>}

            {result.url && <p><strong>Product URL</strong><a href={result.url} target="_blank" rel="noreferrer">{result.url}</a></p>}

        </div>
    );
}

export default ResultCard;
