import re

KNOWN_DATES = {
    "modi_pm_india": {
        "keywords": ["modi", "prime minister", "india"],
        "correct": ["may 2014", "26 may 2014"],
    },
    "stalin_cm": {
        "keywords": ["stalin", "tamil nadu"],
        "correct": ["2021"],
    }
}

def extract_dates(text):
    return re.findall(r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|\d{4})\b", text.lower())


def check_date_mismatch(text):
    t = text.lower()
    dates = extract_dates(t)

    for fact in KNOWN_DATES.values():
        if all(k in t for k in fact["keywords"]):
            if dates:
                for d in dates:
                    if not any(correct in t for correct in fact["correct"]):
                        return -2   # ❌ wrong date
            return +1           # ✅ correct or no date

    return 0