def highlight_text(text):
    fear_words = ["fear", "panic", "lose", "danger"]
    urgency_words = ["urgent", "immediately", "tomorrow"]
    exaggeration_words = ["breaking", "shocking", "confirmed"]

    words = text.split()
    highlighted = []

    for word in words:
        w = word.lower().strip(".,!?")

        if w in fear_words:
            highlighted.append(f"<span style='color:red; font-weight:bold'>{word}</span>")
        elif w in urgency_words:
            highlighted.append(f"<span style='color:orange; font-weight:bold'>{word}</span>")
        elif w in exaggeration_words:
            highlighted.append(f"<span style='color:purple; font-weight:bold'>{word}</span>")
        else:
            highlighted.append(word)

    return " ".join(highlighted)