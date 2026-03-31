import anthropic

client = anthropic.Anthropic(
    api_key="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"
)

def ask_ai(question, news, label, emotions):
    prompt = f"""
    News: {news}
    Label: {label}
    Emotions: {emotions}

    Question: {question}

    Explain clearly if the news is real or fake.
    """

    response = client.messages.create(
        model="claude-3-haiku-20240307",
        max_tokens=300,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    return response.content[0].text