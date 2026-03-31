import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# 🔐 API key from environment variables
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY', ''))


def ask_ai(question, news, label, emotions):

    prompt = f"""
You are an AI assistant for fake news detection.

News: {news}

Prediction: {label}

Emotions: {emotions}

User Question: {question}

Answer clearly in simple words.
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        return response.choices[0].message.content

    except Exception as e:
        return f"⚠️ Error: {e}"