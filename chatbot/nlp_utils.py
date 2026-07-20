"""
Rule-based NLP extraction and match-scoring for the rental chatbot.

Works fully offline (no external API needed) using regex + keyword
matching, so grammar mistakes and casual phrasing ("i need 2bhk pune
under 15k near metro plz") still get parsed correctly.

To upgrade later: swap `extract_filters()` internals for a call to
OpenAI / Amazon Bedrock and keep the same return shape - nothing else
in the app needs to change.
"""
import re

PROPERTY_TYPES = {
    "pg": "PG",
    "room": "Room",
    "flat": "Flat",
    "apartment": "Flat",
    "house": "House",
    "villa": "House",
    "bhk": "Flat",
}

AMENITY_KEYWORDS = ["metro", "hospital", "college", "school", "gym", "lift",
                     "wifi", "park", "market", "mall", "station", "security",
                     "garden", "cctv", "power backup", "swimming pool"]

BUY_WORDS = ["buy", "purchase", "sale", "own"]
RENT_WORDS = ["rent", "lease", "pg"]
PARKING_WORDS = ["parking", "car parking", "parking space"]

NUMBER_WORD_UNITS = {"k": 1_000, "thousand": 1_000, "lakh": 100_000, "lakhs": 100_000, "l": 100_000}


def _extract_budget(text):
    """Finds a budget figure like '15000', '15k', '20 lakh', '70 lakhs'."""
    text = text.lower()
    number_pattern = r'(\d+(?:\.\d+)?)\s*(k|thousand|lakh|lakhs|l)?(?!\s*-?\s*bhk)(?!\s*bedroom)'

    # search near budget trigger words first for better precision
    for trigger in ["under", "below", "less than", "within", "budget of", "budget", "around", "upto", "up to"]:
        idx = text.find(trigger)
        if idx != -1:
            snippet = text[idx: idx + 30]
            m = re.search(number_pattern, snippet)
            if m:
                return _to_number(m)

    # fallback: first standalone number that isn't immediately followed by
    # 'bhk'/'bedroom' (those are handled by _extract_bedrooms instead)
    for m in re.finditer(number_pattern, text):
        return _to_number(m)
    return None


def _to_number(m):
    value = float(m.group(1))
    unit = m.group(2)
    if unit and unit in NUMBER_WORD_UNITS:
        value *= NUMBER_WORD_UNITS[unit]
    return int(value)


def _extract_bedrooms(text):
    text = text.lower()
    m = re.search(r'(\d+)\s*-?\s*bhk', text)
    if m:
        return int(m.group(1))
    m = re.search(r'(\d+)\s*bedroom', text)
    if m:
        return int(m.group(1))
    return None


def _extract_city(text, known_cities):
    text_low = text.lower()
    for city in known_cities:
        if city.lower() in text_low:
            return city
    return None


def _extract_property_type(text):
    text_low = text.lower()
    for kw, ptype in PROPERTY_TYPES.items():
        if re.search(r'\b' + re.escape(kw) + r'\b', text_low):
            return ptype
    return None


def _extract_purpose(text):
    """
    Only returns 'Buy' or 'Rent' if the user actually said so. Returning
    a default here was the main accuracy bug: it silently filtered out
    every 'Buy' listing (and every listing generally) whenever the user
    didn't mention rent/buy at all, and inflated the match score with a
    criterion nobody asked for.
    """
    text_low = text.lower()
    if any(re.search(r'\b' + re.escape(w) + r'\b', text_low) for w in BUY_WORDS):
        return "Buy"
    if any(re.search(r'\b' + re.escape(w) + r'\b', text_low) for w in RENT_WORDS):
        return "Rent"
    return None


def _extract_furnished(text):
    text_low = text.lower()
    if "semi" in text_low and "furnish" in text_low:
        return "Semi"
    if "unfurnished" in text_low or "not furnished" in text_low:
        return "Unfurnished"
    if "furnish" in text_low:
        return "Furnished"
    return None


def _extract_amenities(text):
    text_low = text.lower()
    found = []
    for a in AMENITY_KEYWORDS:
        if " " in a:  # multi-word phrase like "power backup" - substring is safe
            if a in text_low:
                found.append(a)
        elif re.search(r'\b' + re.escape(a) + r'\b', text_low):
            found.append(a)
    return found


def _extract_parking(text):
    text_low = text.lower()
    if any(w in text_low for w in PARKING_WORDS):
        return True
    return None


def extract_filters(text, known_cities):
    """
    Parses free-text user input into a structured filter dict.
    Only fields the user actually mentioned are included (None/empty
    fields are dropped) - this is what lets the match score reflect
    'how many of the things you asked for' rather than penalising
    fields the user never mentioned.
    """
    filters = {
        "city": _extract_city(text, known_cities),
        "property_type": _extract_property_type(text),
        "purpose": _extract_purpose(text),
        "budget": _extract_budget(text),
        "bedrooms": _extract_bedrooms(text),
        "furnished": _extract_furnished(text),
        "amenities": _extract_amenities(text),
        "parking": _extract_parking(text),
    }
    return {k: v for k, v in filters.items() if v not in (None, [], "")}


def score_property(prop, filters):
    """
    Returns (score_percent, matched_labels, missed_labels) for one
    property against the extracted filters. Only criteria the user
    actually mentioned count towards the denominator, so match % is
    always relative to what was asked - never punished for details
    the user never gave.
    """
    total = 0
    matched = 0
    matched_labels = []
    missed_labels = []

    def check(label, ok):
        nonlocal total, matched
        total += 1
        if ok:
            matched += 1
            matched_labels.append(label)
        else:
            missed_labels.append(label)

    if "city" in filters:
        check("City", prop.city.lower() == filters["city"].lower())
    if "property_type" in filters:
        check("Property type", prop.property_type == filters["property_type"])
    if "purpose" in filters:
        check("Purpose", prop.purpose == filters["purpose"])
    if "budget" in filters:
        check("Budget", prop.price <= filters["budget"])
    if "bedrooms" in filters:
        # "2bhk" means *at least* 2 bedrooms is acceptable, not exactly 2 -
        # a 3BHK still satisfies someone who asked for a 2BHK.
        check("Bedrooms", prop.bedrooms >= filters["bedrooms"])
    if "furnished" in filters:
        check("Furnished", prop.furnished == filters["furnished"])
    if "parking" in filters:
        check("Parking", prop.parking is True)
    if "amenities" in filters:
        prop_amenities = set(prop.amenities_list())
        wanted = set(filters["amenities"])
        for a in wanted:
            check(f"Amenity: {a}", a in prop_amenities)

    score = round((matched / total) * 100) if total else 0
    return score, matched_labels, missed_labels


def rank_properties(queryset, filters, min_results=3):
    """
    Scores every property in queryset against filters, sorts by score
    descending, and returns a list of dicts ready for the template/JSON
    response. If fewer than `min_results` score above 50%, a relaxed
    pass (budget +20%, bedroom +-1) is run to produce suggestions so
    the bot always has something helpful to say instead of "no results".
    """
    results = []
    for prop in queryset:
        score, matched, missed = score_property(prop, filters)
        results.append({
            "property": prop,
            "score": score,
            "matched": matched,
            "missed": missed,
            "is_suggestion": False,
        })
    results.sort(key=lambda r: r["score"], reverse=True)

    strong_matches = [r for r in results if r["score"] >= 50]

    if len(strong_matches) >= min_results or not filters:
        return results[:10]

    # Build relaxed filters for suggestions
    relaxed = dict(filters)
    if "budget" in relaxed:
        relaxed["budget"] = int(relaxed["budget"] * 1.2)
    if "bedrooms" in relaxed:
        del relaxed["bedrooms"]  # widen bedroom constraint

    suggestion_results = []
    seen_ids = {r["property"].id for r in strong_matches}
    for prop in queryset:
        if prop.id in seen_ids:
            continue
        score, matched, missed = score_property(prop, relaxed)
        if score >= 50:
            suggestion_results.append({
                "property": prop,
                "score": score,
                "matched": matched,
                "missed": missed,
                "is_suggestion": True,
            })
    suggestion_results.sort(key=lambda r: r["score"], reverse=True)

    return (strong_matches + suggestion_results)[:10] or results[:5]
