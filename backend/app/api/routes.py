from datetime import datetime, timedelta, timezone

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException

from sqlalchemy.orm import Session

from app.schemas.product import ProductURL
from app.schemas.product import ImageText
from app.extractor.image_spec_extractor import ImageSpecExtractor
from app.services.product_service import process_product
from app.models.product import Product
from rule_engine.loader.rule_loader import RuleLoader
from app.database.dependencies import get_db

router = APIRouter()


@router.post("/extract-specs-from-image")
def extract_specs_from_image(data: ImageText):
    """Parse OCR text from a product image into technical specifications."""
    return {
        "image_type": "spec_poster" if ImageSpecExtractor.is_spec_poster(data.text) else "other",
        "specifications": ImageSpecExtractor.extract(data.text),
    }


# These are product families, deliberately kept separate from the atomic
# declaration keys stored in rules.json (for example, "mrp" or "net_quantity").
CATEGORY_CATALOG = [
    (1, "Cosmetics", "sparkles", {"scope_exclusion", "manufacturer_details", "country_of_origin", "generic_name", "net_quantity", "mfg_date", "best_before", "mrp", "consumer_care", "veg_nonveg_dot", "formatting", "language"}),
    (2, "Food & Beverages", "utensils", {"scope_exclusion", "manufacturer_details", "country_of_origin", "generic_name", "net_quantity", "best_before", "mrp", "consumer_care", "gm_declaration", "ecommerce_display", "formatting", "language"}),
    (3, "Household Products", "home", {"scope_exclusion", "manufacturer_details", "country_of_origin", "generic_name", "net_quantity", "mfg_date", "mrp", "consumer_care", "formatting", "language"}),
    (4, "Electronics", "cpu", {"scope_exclusion", "manufacturer_details", "country_of_origin", "generic_name", "net_quantity", "mfg_date", "mrp", "dimensions", "consumer_care", "formatting", "language"}),
    (5, "Personal Care", "heart", {"scope_exclusion", "manufacturer_details", "country_of_origin", "generic_name", "net_quantity", "mfg_date", "best_before", "mrp", "consumer_care", "veg_nonveg_dot", "formatting", "language"}),
    (6, "Clothing & Textiles", "shirt", {"scope_exclusion", "manufacturer_details", "country_of_origin", "generic_name", "net_quantity", "mfg_date", "mrp", "dimensions", "consumer_care", "formatting", "language"}),
    (7, "Toys", "toy", {"scope_exclusion", "manufacturer_details", "country_of_origin", "generic_name", "net_quantity", "mfg_date", "mrp", "consumer_care", "formatting", "language"}),
    (8, "Electrical Appliances", "plug", {"scope_exclusion", "manufacturer_details", "country_of_origin", "generic_name", "net_quantity", "mfg_date", "mrp", "dimensions", "consumer_care", "formatting", "language"}),
    (9, "Baby Products", "baby", {"scope_exclusion", "manufacturer_details", "country_of_origin", "generic_name", "net_quantity", "mfg_date", "best_before", "mrp", "consumer_care", "formatting", "language"}),
    (10, "Packaged Commodities", "package", {"scope_exclusion", "manufacturer_details", "country_of_origin", "generic_name", "net_quantity", "mfg_date", "best_before", "mrp", "dimensions", "consumer_care", "ecommerce_display", "formatting", "language"}),
    (11, "FMCG", "cart", {"scope_exclusion", "manufacturer_details", "country_of_origin", "generic_name", "net_quantity", "mfg_date", "best_before", "mrp", "consumer_care", "formatting", "language"}),
    (12, "Stationery", "pen", {"scope_exclusion", "manufacturer_details", "country_of_origin", "generic_name", "net_quantity", "mfg_date", "mrp", "dimensions", "consumer_care", "formatting", "language"}),
    (13, "Others", "more", {"scope_exclusion", "manufacturer_details", "country_of_origin", "generic_name", "net_quantity", "mfg_date", "mrp", "consumer_care", "formatting", "language"}),
]


def _category_slug(name: str) -> str:
    return name.lower().replace("&", "and").replace(" ", "-")


def _rule_title(rule: dict) -> str:
    field_name = rule.get("field_name") or rule.get("category") or "Legal metrology requirement"
    return field_name.replace("_", " ").replace("qr", "QR").title()


def _rules_for_category(slug: str) -> list[dict]:
    entry = next((item for item in CATEGORY_CATALOG if _category_slug(item[1]) == slug), None)
    if not entry:
        return []
    applicable_categories = entry[3]
    return [rule for rule in RuleLoader().load_rules() if rule.get("category") in applicable_categories]


@router.get("/categories")
def categories():
    """Return user-facing product categories with dynamically calculated rule counts."""
    all_rules = RuleLoader().load_rules()
    return [
        {"id": category_id, "name": name, "icon": icon, "slug": _category_slug(name), "ruleCount": sum(rule.get("category") in declaration_categories for rule in all_rules)}
        for category_id, name, icon, declaration_categories in CATEGORY_CATALOG
    ]


@router.get("/categories/{category}/rules")
def category_rules(category: str):
    if not any(_category_slug(item[1]) == category for item in CATEGORY_CATALOG):
        raise HTTPException(status_code=404, detail="Product category not found")
    return [{
        "ruleNumber": rule.get("rule_id", "Rule"),
        "title": _rule_title(rule),
        "mandatory": rule.get("is_mandatory"),
        "section": rule.get("section_number", "—"),
        "description": rule.get("citation_text") or rule.get("notes") or "No description is available.",
        "source": "Legal Metrology (Packaged Commodities) Rules, 2011",
        "lastUpdated": rule.get("effective_from"),
    } for rule in _rules_for_category(category)]


@router.post("/upload-url")
def upload_url(
    data: ProductURL,
    db: Session = Depends(get_db)
):

    try:
        return process_product(data.url, db, data.checked_at)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


def _checked_at(item: Product):
    """Use the report refresh time, while retaining compatibility with old data."""
    value = (item.report_data or {}).get("checked_at")
    if value:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            pass
    created_at = item.created_at
    if created_at:
        # Legacy database rows were stored as India-local naive datetimes.
        # Use the fixed IST offset so this does not require the optional tzdata
        # package on Windows deployments.
        ist = timezone(timedelta(hours=5, minutes=30))
        return created_at if created_at.tzinfo else created_at.replace(tzinfo=ist)
    return datetime.min.replace(tzinfo=timezone.utc)


@router.get("/verifications")
def verification_history(db: Session = Depends(get_db)):
    """Return every product once, represented by its latest completed check."""
    latest_by_url = {}
    for item in db.query(Product).all():
        key = item.product_url.strip().lower()
        current = latest_by_url.get(key)
        if current is None or _checked_at(item) > _checked_at(current):
            latest_by_url[key] = item
    latest = sorted(latest_by_url.values(), key=_checked_at, reverse=True)
    # The dashboard needs a small summary only. Full report payloads contain OCR
    # evidence and image metadata, and serialising them here can make the whole
    # history endpoint fail before any row is displayed.
    history = []
    for item in latest:
        report = (item.report_data or {}).get("compliance_report") or {}
        history.append({
            "id": item.id,
            "created_at": item.created_at.isoformat() if item.created_at else None,
            "checked_at": _checked_at(item).isoformat(),
            "product": {"title": (item.extracted_data or {}).get("title", "")},
            "report": {"compliance_report": {
                "status": report.get("status"),
                "overall_score": report.get("overall_score"),
                "category": report.get("category"),
            }},
        })
    return history


@router.get("/verifications/stats")
def verification_stats(db: Session = Depends(get_db)):
    records = db.query(Product).all()
    latest_by_url = {}
    for item in records:
        key = item.product_url.strip().lower()
        current = latest_by_url.get(key)
        if current is None or _checked_at(item) > _checked_at(current):
            latest_by_url[key] = item
    reports = [item.report_data or {} for item in latest_by_url.values()]
    total = len(reports)
    compliant = sum(1 for report in reports if (report.get("compliance_report") or {}).get("status") == "Compliant")
    failed_fields = {}
    for report in reports:
        for row in (report.get("comparison") or []):
            if row.get("status") == "FAIL":
                failed_fields[row.get("field_name", "Unknown")] = failed_fields.get(row.get("field_name", "Unknown"), 0) + 1
    return {"total_verifications": total, "compliant_percent": round(compliant * 100 / total) if total else 0, "non_compliant_percent": round((total - compliant) * 100 / total) if total else 0, "most_common_missing_field": max(failed_fields, key=failed_fields.get) if failed_fields else None}


@router.get("/verifications/{verification_id}")
def verification_detail(verification_id: int, db: Session = Depends(get_db)):
    record = db.get(Product, verification_id)
    if not record:
        raise HTTPException(status_code=404, detail="Verification not found")
    return record.report_data or {"id": record.id, "product": record.extracted_data or {}}


@router.get("/rules")
def rules(category: str | None = None):
    values = RuleLoader().load_rules()
    if category:
        values = [rule for rule in values if str(rule.get("category", "")).lower() == category.lower()]
    categories = sorted({rule.get("category") for rule in RuleLoader().load_rules() if rule.get("category")})
    return {"rules": values, "categories": categories}
