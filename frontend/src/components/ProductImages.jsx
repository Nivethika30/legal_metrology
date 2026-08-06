import { useState } from "react";
import "../styles/ProductImages.css";

function ProductImages({ images = [] }) {
    const [selectedImage, setSelectedImage] = useState(null);
    const productImages = [...new Set(images.filter((image) => typeof image === "string" && image.trim()))];

    if (!productImages.length) return null;

    return (
        <section className="product-images data-card" aria-labelledby="product-images-heading">
            <div className="product-images-heading">
                <div><span className="eyebrow">Product gallery</span><h2 id="product-images-heading">Package images analysed by OCR</h2><p>Select an image to inspect it at full size.</p></div>
                <span>{productImages.length} image{productImages.length === 1 ? "" : "s"}</span>
            </div>
            <div className="product-image-grid">
                {productImages.map((image, index) => (
                    <button key={image} type="button" className="product-image-button" onClick={() => setSelectedImage(image)}>
                        <img src={image} alt={`Product package view ${index + 1}`} loading="lazy" onError={(event) => { event.currentTarget.parentElement.hidden = true; }} />
                    </button>
                ))}
            </div>
            {selectedImage && <div className="image-modal" role="dialog" aria-modal="true" aria-label="Expanded product image" onClick={() => setSelectedImage(null)}>
                <button className="image-modal-close" type="button" aria-label="Close image" onClick={() => setSelectedImage(null)}>×</button>
                <img src={selectedImage} alt="Expanded product package" onClick={(event) => event.stopPropagation()} />
            </div>}
        </section>
    );
}

export default ProductImages;
