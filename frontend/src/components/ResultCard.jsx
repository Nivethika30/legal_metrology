import "../styles/ResultCard.css";

function ResultCard({ result }) {

    if (!result) return null;

    return (
        <div className="result-card">

            <h3>Database Response</h3>

            <p>
                <strong>{result.message}</strong>
            </p>

            <p>
                <strong>ID :</strong> {result.id}
            </p>

            <p>
                <strong>URL :</strong> {result.url}
            </p>

        </div>
    );
}

export default ResultCard;