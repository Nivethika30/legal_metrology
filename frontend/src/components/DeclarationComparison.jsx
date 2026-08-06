import "../styles/Compliance.css";

function DeclarationComparison({ comparison = [] }) {
    const declarations = comparison.filter((item) => item.final_value || item.description_value || item.image_value);

    if (!declarations.length) return null;

    return (
        <section className="declaration-card" aria-labelledby="declarations-heading">
            <div className="section-heading">
                <div>
                    <span className="eyebrow">Evidence comparison</span>
                    <h2 id="declarations-heading">Declarations found</h2>
                </div>
                <p>Listing information is compared with text extracted from the product package image.</p>
            </div>
            <div className="declaration-list">
                {declarations.map((item) => (
                    <article className="declaration-row" key={item.field_name}>
                        <div><h3>{item.field_name}</h3><span className={`evidence-status ${item.status.toLowerCase()}`}>{item.status}</span></div>
                        <dl>
                            <div><dt>Listing</dt><dd>{item.description_value || "Not found"}</dd></div>
                            <div><dt>Package image</dt><dd>{item.image_value || "Not found"}</dd></div>
                            <div><dt>Selected value</dt><dd>{item.final_value || "Needs review"}</dd></div>
                        </dl>
                    </article>
                ))}
            </div>
        </section>
    );
}

export default DeclarationComparison;
