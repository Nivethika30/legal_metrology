import "../styles/Compliance.css";

const labels = {
    title: "Product name", brand: "Brand", category: "Category", mrp: "MRP",
    net_quantity: "Net quantity", manufacturer: "Manufacturer", importer: "Importer",
    country_of_origin: "Country of origin", customer_care: "Customer care",
};

function ProductCard({ product = {} }) {
    const values = Object.entries(product).filter(([, value]) => value !== null && value !== undefined && value !== "");
    return (
        <section className="data-card">
            <h2>Extracted product details</h2>
            <dl className="details-grid">
                {values.map(([key, value]) => (
                    <div key={key}><dt>{labels[key] || key.replaceAll("_", " ")}</dt><dd>{String(value)}</dd></div>
                ))}
            </dl>
        </section>
    );
}

export default ProductCard;
