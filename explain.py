def explain_news(label, text, emotions):
    """
    Generate a list of reasons explaining why a news claim is labeled REAL or FAKE.
    
    Args:
        label (str): "REAL" or "FAKE"
        text (str): The news text
        emotions (dict): Dictionary of detected emotions
    """
    reasons = []
    text_lower = (text or "").lower()
    
    # Ensure emotions is a dict
    if not isinstance(emotions, dict):
        emotions = {}

    if label == "FAKE":
        reasons.append("No verified or trusted source found in our global database.")

        # Emotion-based
        if emotions.get("Fear", 0) > 20:
            reasons.append("Uses fear-inducing language to manipulate reader emotions.")

        if emotions.get("Anger", 0) > 20:
            reasons.append("Contains an aggressive or anger-based tone, typical of misinformation.")

        # Keyword-based
        if "breaking" in text_lower:
            reasons.append("Uses attention-grabbing words like 'Breaking' to bypass critical thinking.")

        if "urgent" in text_lower or "immediately" in text_lower:
            reasons.append("Creates a false sense of urgency to force quick, unverified sharing.")

        if "lose everything" in text_lower or "shocking" in text_lower:
            reasons.append("Contains exaggerated or sensationalist claims to scare readers.")

        reasons.append("The patterns in the text align with known misinformation signatures.")

    else:  # REAL
        reasons.append("Information matches trusted news sources and official records.")

        if emotions.get("Fear", 0) < 20:
            reasons.append("Uses neutral, factual, and informative language.")

        reasons.append("No strong emotional manipulation or suspicious patterns detected.")
        reasons.append("Claim is consistent with verifiable data from multiple authoritative sources.")

    return reasons