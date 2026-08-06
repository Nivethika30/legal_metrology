import "../styles/Compliance.css";

function OcrEvidence({ ocr = [] }) {
    const records = ocr.filter((record) => record?.text?.trim());
    if (!records.length) return null;

    return (
        <section className="ocr-card" aria-labelledby="ocr-heading">
            <div className="section-heading">
                <div><span className="eyebrow">Package analysis</span><h2 id="ocr-heading">Text extracted from package image</h2></div>
                <p>This OCR text is included in the automated rule validation.</p>
            </div>
            {records.map((record, index) => <pre key={`${record.image}-${index}`}>{record.text}</pre>)}
        </section>
    );
}

export default OcrEvidence;
