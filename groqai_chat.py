import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(
    api_key=os.getenv('GROQ_API_KEY', ''),
    timeout=5.0,
    max_retries=0
)


# ─────────────────────────────────────────────────────────────
# 🔍 VERDICT FUNCTION  — called BEFORE label is known
#    Returns: "REAL", "FAKE", or "UNCERTAIN"
# ─────────────────────────────────────────────────────────────
def get_ai_verdict(news_text: str, lang: str = "en") -> str:
    """
    Ask GROQ to independently judge if the news is real or fake.
    Does NOT receive any pre-computed label so it can't be biased.
    """
    try:
        lang_name = {"ta": "Tamil", "hi": "Hindi", "en": "English"}.get(lang, "English")
        
        system_prompt = f"""You are an expert fact-checker specialized in {lang_name} news.

Rules:
- Verify full factual correctness based on regional context and global truth.
- Check dates, positions, and events specifically mentioned in the {lang_name} text.
- If ANY part is incorrect → FAKE.
- If partially correct → UNCERTAIN.
- If highly likely true → REAL.

Respond ONLY with one word: REAL / FAKE / UNCERTAIN.
"""

        prompt = f"News claim to evaluate:\n\"{news_text[:600]}\""

        import concurrent.futures

        def _do_api_call():
            return client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": prompt},
                ],
                temperature=0.1,      # low temperature = more deterministic
                max_tokens=10,        # only need one word
            )

        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(_do_api_call)
            # Hard 3.5 second timeout to absolutely prevent deadlocks
            response = future.result(timeout=3.5)

        verdict = response.choices[0].message.content.strip().upper()

        # Sanitise response — model might return extra words
        if "REAL" in verdict:
            return "REAL"
        elif "FAKE" in verdict:
            return "FAKE"
        else:
            return "UNCERTAIN"

    except Exception as e:
        print(f"[GROQ verdict error] {e}")
        return "UNCERTAIN"


# ─────────────────────────────────────────────────────────────
# 💬 CHAT / EXPLANATION FUNCTION — called AFTER label is known
#    Used by the chatbot and explanation panel.
# ─────────────────────────────────────────────────────────────
def ask_ai(question: str, news: str, label: str, emotions: dict, analysis_context: str = None) -> str:
    """
    Answer a user question about the news article.
    `label` here is the FINAL computed label (REAL / FAKE / LIKELY REAL),
    so the explanation should align with it.
    """
    try:
        emotions_str = (
            "\n".join(f"  - {k}: {v}%" for k, v in emotions.items())
            if emotions else "  Not detected"
        )

        context = f"""=== NEWS ARTICLE ===
{news[:600]}

=== SYSTEM VERDICT ===
Final Label : {label}

=== EMOTION ANALYSIS ===
{emotions_str}
"""
        if analysis_context:
            context += f"\n=== SCORE BREAKDOWN ===\n{analysis_context}"

        system_prompt = f"""You are REALIFY AI, an expert fact-checker and news analyst.

The system has already determined this article is: **{label}**

Your job is to EXPLAIN this verdict clearly and helpfully.

Guidelines:
- If the label is REAL or LIKELY REAL, explain WHY it appears credible.
  • Mention verifiable facts, known political figures, or reliable patterns.
  • Do NOT call it fake.
- If the label is FAKE, explain specific red flags found.
  • Mention sensational language, lack of sources, emotional manipulation, etc.
- Always be specific — reference actual words or claims from the article.
- Keep your answer concise (under 200 words).
- Never contradict the system verdict."""

        prompt = f"""{context}

USER QUESTION: {question}

Please answer with:
1. Direct answer to the question
2. Specific evidence from the article
3. Why the verdict is {label}
4. Confidence assessment"""

        import concurrent.futures

        def _do_chat_call():
            return client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": prompt},
                ],
                temperature=0.3,
                max_tokens=350,
            )

        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(_do_chat_call)
            response = future.result(timeout=6.0)

        return response.choices[0].message.content.strip()

    except Exception as e:
        return f"⚠️ AI assistant unavailable: {str(e)}"
