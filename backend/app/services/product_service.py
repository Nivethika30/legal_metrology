from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.compliance.compliance_checker import ComplianceChecker
from app.services.category_service import CategoryService
from app.extractor.entity_extractor import EntityExtractor
from app.extractor.fusion_engine import FusionEngine
from app.extractor.image_entity_extractor import ImageEntityExtractor
from app.models.product import Product
from app.ocr.ocr_pipeline import OCRPipeline
from app.scraper.universal_scraper import UniversalScraper


def _report_checked_at(product: Product) -> str:
    """Return an ISO-sortable timestamp for a saved verification."""
    return str((product.report_data or {}).get("checked_at") or product.created_at or "")


def process_product(url: str, db: Session, checked_at: str | None = None):
    """Scrape a supported listing, extract declarations, and assess rules."""
    submitted_url = str(url or "").strip()
    try:
        product = UniversalScraper().scrape(url)
    except Exception as error:
        raise ValueError(f"Unable to load the product listing: {error}") from error
    if not product.get("success"):
        raise ValueError(product.get("message", "Unable to extract the product listing."))

    entities = EntityExtractor.extract(product)
    pipeline = OCRPipeline()
    image_urls = product.get("images") or ([product["image"]] if product.get("image") else [])
    image_records = pipeline.downloader.download_image_records(image_urls)
    try:
        ocr = pipeline.process(image_records)
    except Exception as error:
        import logging
        logging.getLogger(__name__).exception("Package-image OCR pipeline failed: %s", error)
        ocr = []
    image_entities = ImageEntityExtractor.extract(ocr)
    for item in ocr:
        if item.get("ocr_status") != "SUCCESS":
            continue
        for field, value in (item.get("extracted_fields") or {}).items():
            if value and not image_entities.get(field):
                image_entities[field] = value
    successful_ocr = [item for item in ocr if item.get("ocr_status") == "SUCCESS"]
    ocr_status = "SUCCESS" if successful_ocr else "FAILED"
    ocr_reason = "" if successful_ocr else (next((item.get("reason") for item in ocr if item.get("reason")), "No usable package-label image was available for OCR."))
    merged_information = FusionEngine.fuse(entities, ocr)
    final_declarations = FusionEngine.final_values(merged_information)
    product["ocr_text"] = "\n".join(item.get("text", "") for item in ocr if item.get("text"))
    classification = CategoryService().classify(product)
    # A declaration from either source is sufficient for rule validation. OCR is
    # retained as separate evidence and compared when both sources have a value.
    has_declaration_evidence = any(FusionEngine.final_values(merged_information).values())
    compliance = ComplianceChecker().check(product, entities, merged_information, classification, has_declaration_evidence)

    extracted_product = {
        "title": product.get("title", ""),
        "brand": product.get("brand", ""),
        "price": product.get("price", ""),
        "description": product.get("description", ""),
        "manufacturer": final_declarations.get("manufacturer", ""),
        "packer": final_declarations.get("packer", ""),
        "importer": final_declarations.get("importer", ""),
        "net_quantity": final_declarations.get("net_quantity", ""),
        "mrp": final_declarations.get("mrp", ""),
        "country_of_origin": final_declarations.get("country_of_origin", ""),
        "generic_name": final_declarations.get("generic_name", ""),
        "dimensions": final_declarations.get("dimensions", ""),
        "manufacturing_date": final_declarations.get("manufacturing_date", ""),
        "best_before": final_declarations.get("best_before", ""),
        "license_number": final_declarations.get("license_number", ""),
        "certificate": final_declarations.get("certificate", ""),
        "customer_care": " | ".join(
            value for value in (final_declarations.get("phone", ""), final_declarations.get("email", "")) if value
        ),
    }

    canonical_url = product.get("url", submitted_url)
    # Keep one current report per product URL. Re-checking a product replaces
    # its prior result instead of creating duplicate dashboard rows.
    matching_records = db.query(Product).filter(Product.product_url == canonical_url).all()
    record = max(matching_records, key=_report_checked_at, default=None)
    if record is None:
        record = Product(product_url=canonical_url)
        db.add(record)
    else:
        for duplicate in matching_records:
            if duplicate.id != record.id:
                db.delete(duplicate)
    record.submitted_url = submitted_url
    record.extracted_data = extracted_product
    db.flush()

    try:
        verified_at = datetime.fromisoformat((checked_at or "").replace("Z", "+00:00"))
        if verified_at.tzinfo is None:
            raise ValueError
        checked_at = verified_at.astimezone(timezone.utc).isoformat()
    except ValueError:
        checked_at = datetime.now(timezone.utc).isoformat()

    response = {
        "success": True,
        "message": "Product details extracted and checked against Legal Metrology rules.",
        "id": record.id,
        "url": record.product_url,
        "verified_url": record.submitted_url or submitted_url,
        "checked_at": checked_at,
        "product": extracted_product,
        "images": [record["url"] for record in image_records],
        "image_details": image_records,
        "ocr": ocr,
        "ocr_results": ocr,
        "ocr_status": ocr_status,
        "reason": ocr_reason,
        "description_information": entities,
        "ocr_information": image_entities,
        "classification": classification,
        "merged_information": merged_information,
        "fused_fields": merged_information,
        "comparison": compliance["comparison"],
        "compliance_report": compliance,
        "compliance": compliance,
    }
    record.report_data = response
    db.commit()
    return response
