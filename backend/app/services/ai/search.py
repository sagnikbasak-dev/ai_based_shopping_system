import re
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.d3_catalog import Category, Product

STOPWORDS = {
    "a", "an", "the", "for", "with", "and", "or", "in", "on", "of", "to", "me",
    "show", "find", "looking", "want", "need", "suggest", "recommend", "buy",
    "under", "below", "less", "than", "within", "upto", "up", "above", "over",
    "between", "price", "rs", "inr", "rupees", "please", "good", "best", "top",
    "rated", "cheap", "budget", "affordable",
}

CATEGORY_ALIASES: Dict[str, str] = {
    "electronics": "electronics",
    "electronic": "electronics",
    "headphone": "electronics",
    "headphones": "electronics",
    "audio": "electronics",
    "mouse": "electronics",
    "smartwatch": "electronics",
    "watch": "electronics",
    "laptop": "electronics",
    "gadget": "electronics",
    "gadgets": "electronics",
    "fashion": "fashion",
    "clothing": "fashion",
    "kurta": "fashion",
    "saree": "fashion",
    "shoe": "fashion",
    "shoes": "fashion",
    "sneakers": "fashion",
    "backpack": "fashion",
    "bag": "fashion",
    "groceries": "groceries",
    "grocery": "groceries",
    "tea": "groceries",
    "rice": "groceries",
    "honey": "groceries",
    "muesli": "groceries",
    "oats": "groceries",
    "food": "groceries",
    "books": "books-stationery",
    "book": "books-stationery",
    "stationery": "books-stationery",
    "notebook": "books-stationery",
    "journal": "books-stationery",
    "textbook": "books-stationery",
    "novel": "books-stationery",
}

MULTILINGUAL_VOCAB: Dict[str, str] = {
    # Hindi common shopping terms
    "सस्ता": "budget",
    "कम": "under",
    "हेडफोन": "headphones",
    "घड़ी": "smartwatch",
    "माउस": "mouse",
    "कपड़े": "fashion",
    "कुर्ता": "kurta",
    "साड़ी": "saree",
    "जूते": "shoes",
    "बैग": "backpack",
    "चाय": "tea",
    "चावल": "rice",
    "शहद": "honey",
    "किताब": "book",
    "नोटबुक": "notebook",
    # Bengali common shopping terms
    "সস্তা": "budget",
    "কম": "under",
    "হেডফোন": "headphones",
    "ঘড়ি": "smartwatch",
    "মাউস": "mouse",
    "পোশাক": "fashion",
    "কুর্তা": "kurta",
    "শাড়ি": "saree",
    "জুতো": "shoes",
    "ব্যাগ": "backpack",
    "চা": "tea",
    "চাল": "rice",
    "মধু": "honey",
    "বই": "book",
    "খাতা": "notebook",
}


def normalize_multilingual_query(text: str) -> str:
    """Translate common Hindi/Bengali voice/text shopping terms into normalized tokens."""
    normalized = text.strip()
    for src, dst in MULTILINGUAL_VOCAB.items():
        normalized = normalized.replace(src, f" {dst} ")
    return re.sub(r"\s+", " ", normalized).strip()


def parse_natural_language_query(raw_query: str) -> dict:
    """Extract price bounds, category hints, sort hints, and search keywords from NL text."""
    norm = normalize_multilingual_query(raw_query)
    lower = norm.lower().replace(",", "")
    lower = lower.replace("₹", " ")

    min_price: Optional[float] = None
    max_price: Optional[float] = None
    sort_hint: Optional[str] = None

    between_match = re.search(r"between\s+(\d+(?:\.\d+)?)\s+(?:and|to|-)\s+(\d+(?:\.\d+)?)", lower)
    if between_match:
        low_v, high_v = float(between_match.group(1)), float(between_match.group(2))
        min_price, max_price = min(low_v, high_v), max(low_v, high_v)
    else:
        under_match = re.search(r"(?:under|below|less\s+than|within|upto|up\s+to|max)\s+(?:rs\.?\s*)?(\d+(?:\.\d+)?)", lower)
        if under_match:
            max_price = float(under_match.group(1))
        above_match = re.search(r"(?:above|over|more\s+than|min)\s+(?:rs\.?\s*)?(\d+(?:\.\d+)?)", lower)
        if above_match:
            min_price = float(above_match.group(1))

    if any(w in lower for w in ("cheap", "budget", "affordable", "low price")):
        sort_hint = "price_asc"
    elif any(w in lower for w in ("best", "top rated", "highest rated")):
        sort_hint = "rating_desc"

    tokens = re.findall(r"[a-zA-Z0-9\-]+", lower)
    detected_category: Optional[str] = None
    keywords: List[str] = []
    for tok in tokens:
        if tok in CATEGORY_ALIASES and detected_category is None:
            detected_category = CATEGORY_ALIASES[tok]
        if tok not in STOPWORDS and not tok.isdigit():
            if tok not in keywords:
                keywords.append(tok)

    return {
        "raw_query": raw_query,
        "normalized_query": norm,
        "keywords": keywords,
        "detected_category": detected_category,
        "min_price": min_price,
        "max_price": max_price,
        "sort_hint": sort_hint,
    }


def search_products(
    db: Session,
    *,
    raw_query: str,
    category_slug: Optional[str] = None,
    min_price_override: Optional[float] = None,
    max_price_override: Optional[float] = None,
    extra_tags: Optional[List[str]] = None,
    limit: int = 20,
) -> Tuple[dict, List[Tuple[Product, float, List[str]]]]:
    """Score and rank active products using NL intent, tags, specs, and ratings."""
    intent = parse_natural_language_query(raw_query)
    eff_min = min_price_override if min_price_override is not None else intent["min_price"]
    eff_max = max_price_override if max_price_override is not None else intent["max_price"]
    eff_cat = category_slug.lower() if category_slug else intent["detected_category"]

    query_terms = list(intent["keywords"])
    if extra_tags:
        for t in extra_tags:
            tl = t.strip().lower()
            if tl and tl not in query_terms:
                query_terms.append(tl)

    products = db.query(Product).filter(Product.is_active.is_(True)).all()
    categories_by_id = {c.id: c for c in db.query(Category).all()}

    scored: List[Tuple[Product, float, List[str]]] = []
    for prod in products:
        if eff_min is not None and prod.price < eff_min:
            continue
        if eff_max is not None and prod.price > eff_max:
            continue

        cat = categories_by_id.get(prod.category_id)
        cat_slug = cat.slug if cat else ""
        if category_slug and cat_slug != category_slug.lower():
            continue

        title_l = prod.title.lower()
        brand_l = prod.brand.lower()
        desc_l = f"{prod.short_description} {prod.description}".lower()
        tags_l = [str(t).lower() for t in (prod.tags_json or [])]
        specs_l = " ".join(f"{k} {v}".lower() for k, v in (prod.specifications_json or {}).items())

        score = 0.0
        reasons: List[str] = []

        if eff_cat and cat_slug == eff_cat:
            score += 2.0
            reasons.append(f"Category match: {cat.name}")

        matched_terms = []
        for term in query_terms:
            if term in title_l:
                score += 3.5
                matched_terms.append(term)
            elif term in brand_l:
                score += 3.0
                matched_terms.append(term)
            elif any(term in tg for tg in tags_l):
                score += 2.5
                matched_terms.append(term)
            elif term in desc_l or term in specs_l:
                score += 1.5
                matched_terms.append(term)

        if matched_terms:
            reasons.append(f"Matched: {', '.join(dict.fromkeys(matched_terms))}")

        # If keywords existed but none matched and category didn't match, skip irrelevant items
        if query_terms and not matched_terms and not (eff_cat and cat_slug == eff_cat):
            continue

        # Quality and availability boost
        score += prod.avg_rating * 0.4
        if prod.stock_quantity > 0:
            score += 0.5
        if eff_max is not None:
            reasons.append(f"Within budget (<= ₹{eff_max:,.0f})")

        scored.append((prod, round(score, 3), reasons or ["Relevant catalogue match"]))

    if intent["sort_hint"] == "price_asc":
        scored.sort(key=lambda x: (x[0].price, -x[1]))
    elif intent["sort_hint"] == "rating_desc":
        scored.sort(key=lambda x: (-x[0].avg_rating, -x[1]))
    else:
        scored.sort(key=lambda x: (-x[1], -x[0].avg_rating))

    return intent, scored[:limit]


def extract_image_visual_labels(filename: str, hint_tags: Optional[str] = None) -> List[str]:
    """Extract clean visual tag cues from uploaded filename and optional user hints."""
    labels: List[str] = []
    if hint_tags:
        for part in re.split(r"[,\s]+", hint_tags):
            cleaned = part.strip().lower()
            if cleaned and cleaned not in STOPWORDS and cleaned not in labels:
                labels.append(cleaned)

    stem = re.sub(r"\.[a-zA-Z0-9]+$", "", filename or "")
    for token in re.findall(r"[a-zA-Z0-9]+", stem.lower()):
        if token not in STOPWORDS and len(token) >= 3 and not token.isdigit():
            if token not in labels:
                labels.append(token)

    return labels or ["electronics", "fashion"]
