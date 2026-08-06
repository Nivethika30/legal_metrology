import "../styles/Loading.css";

function Loading() {
    return (
        <div className="loading-container">

            <div className="loader"></div>

            <h2>Checking Compliance...</h2>

            <p>
                Please wait while we analyze the product.
            </p>

        </div>
    );
}

export default Loading;