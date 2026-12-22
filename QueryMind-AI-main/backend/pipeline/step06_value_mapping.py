"""Step 6: Value Mapping."""
import re
import time
from typing import Dict, Any, Tuple

MONTH_NAMES_TO_NUM = {
    "january": "01", "jan": "01",
    "february": "02", "feb": "02",
    "march": "03", "mar": "03",
    "april": "04", "apr": "04",
    "may": "05",
    "june": "06", "jun": "06",
    "july": "07", "jul": "07",
    "august": "08", "aug": "08",
    "september": "09", "sep": "09", "sept": "09",
    "october": "10", "oct": "10",
    "november": "11", "nov": "11",
    "december": "12", "dec": "12",
}

STATUS_SYNONYMS = {
    "cancelled": "Cancelled", "canceled": "Cancelled", "cancellation": "Cancelled",
    "delivered": "Delivered", "completed": "Delivered", "successful": "Delivered",
    "pending": "Pending", "processing": "Pending", "in progress": "Pending",
    "returned": "Returned", "refunded": "Returned"
}

PAYMENT_SYNONYMS = {
    "upi": "UPI", "gpay": "UPI", "phonepe": "UPI", "paytm": "UPI",
    "card": "Card", "credit card": "Card", "debit card": "Card",
    "cod": "COD", "cash on delivery": "COD", "cash": "COD",
    "netbanking": "NetBanking", "net banking": "NetBanking", "internet banking": "NetBanking"
}

CITY_SYNONYMS = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "delhi": "Delhi", "new delhi": "Delhi",
    "kolkata": "Kolkata", "calcutta": "Kolkata",
    "chennai": "Chennai", "madras": "Chennai",
    "kochi": "Kochi", "cochin": "Kochi",
    "thiruvananthapuram": "Thiruvananthapuram", "trivandrum": "Thiruvananthapuram",
    "mysuru": "Mysuru", "mysore": "Mysuru",
    "pune": "Pune", "hyderabad": "Hyderabad", "ahmedabad": "Ahmedabad",
    "jaipur": "Jaipur", "lucknow": "Lucknow", "chandigarh": "Chandigarh",
    "indore": "Indore", "bhopal": "Bhopal", "patna": "Patna", "surat": "Surat"
}


def process_value_mapping(question: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Map natural language entities, months, and synonyms to exact database column values.

    Handles:
    - Status values (e.g. 'cancelled' -> 'Cancelled')
    - Payment methods (e.g. 'upi' -> 'UPI')
    - City variations (e.g. 'Bangalore' -> 'Bengaluru')
    - Month mapping (e.g. 'January' -> '01')
    - Year inference (defaulting to the most recent year 2026 if month given without year).
    """
    start_time = time.time()
    q_lower = question.lower()
    mappings: Dict[str, Any] = {}
    notes = []

    # Status mapping
    for syn, val in STATUS_SYNONYMS.items():
        if re.search(rf"\b{syn}\b", q_lower):
            mappings[f"status = '{val}'"] = f"orders.status = '{val}'"
            break

    # Payment method mapping
    for syn, val in PAYMENT_SYNONYMS.items():
        if re.search(rf"\b{syn}\b", q_lower):
            mappings[f"payment_method = '{val}'"] = f"orders.payment_method = '{val}'"
            break

    # City mapping
    for syn, val in CITY_SYNONYMS.items():
        if re.search(rf"\b{syn}\b", q_lower):
            mappings[f"city = '{val}'"] = f"customers.city = '{val}'"
            break

    # Month & Year detection
    detected_month = None
    detected_month_name = None
    for mname, mnum in MONTH_NAMES_TO_NUM.items():
        if re.search(rf"\b{mname}\b", q_lower):
            detected_month = mnum
            detected_month_name = mname.capitalize()
            break

    detected_year = None
    year_match = re.search(r"\b(202[0-9])\b", q_lower)
    if year_match:
        detected_year = year_match.group(1)

    if detected_month:
        mappings[f"month('{detected_month_name}')"] = f"month = '{detected_month}'"
        if not detected_year:
            # Most recent year in database is 2026
            detected_year = "2026"
            mappings["inferred_year"] = "2026"
            notes.append(f"Inferred most recent year with data for {detected_month_name}: 2026")
        mappings[f"year"] = detected_year

    duration_ms = round((time.time() - start_time) * 1000, 2)
    summary_parts = [f"{k} -> {v}" for k, v in mappings.items() if k != "inferred_year"]
    if "inferred_year" in mappings:
        summary_parts.append(f"Year inferred: {mappings['inferred_year']}")

    summary = f"Mapped values: {'; '.join(summary_parts) if summary_parts else 'No specific domain values found.'}"

    step_trace = {
        "name": "Step 6: Value Mapping",
        "status": "success",
        "output_summary": summary,
        "duration_ms": duration_ms,
        "details": {
            "mapped_values": mappings,
            "notes": notes,
            "detected_month": detected_month,
            "detected_year": detected_year
        }
    }
    return mappings, step_trace
