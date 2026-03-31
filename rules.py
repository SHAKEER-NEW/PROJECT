def rule_engine(text):
    flags = 0

    if any(w in text.lower() for w in ["cure", "miracle", "100%", "instantly"]):
        flags += 2

    if "breaking" in text.lower():
        flags += 1

    if len(text.split()) < 6:
        flags += 1

    return flags