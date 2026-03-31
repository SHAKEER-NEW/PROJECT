import requests
import re
import os
from difflib import SequenceMatcher
from urllib.parse import urlparse
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv('NEWSAPI_KEY', '')

STOPWORDS = {
    "the","is","are","was","were","will","this","that","and","or",
    "to","of","in","on","for","with","a","an","it","its","at","by",
    "he","she","they","we","i","you","from","have","has","had","not"
}

TRUSTED_SOURCES = [
    "bbc.co", "bbc.com", "cnn.com", "nytimes.com", "reuters.com",
    "apnews.com", "washingtonpost.com", "theguardian.com"
]


def source_score(url):
    try:
        host = urlparse(url).netloc.lower()
        if not host:
            return 0
        for trusted in TRUSTED_SOURCES:
            if trusted in host:
                return 2
        return 1
    except Exception:
        return 0


def extract_keywords(text):
    """
    Extract keywords for news search, preserving proper nouns and party names.
    Prioritizes named entities and political terms.
    """
    if not text:
        return []

    # Identify proper nouns BEFORE converting to lowercase
    original_words = re.findall(r'\b\w+\b', text)
    proper_nouns = []
    for word in original_words:
        # Check if word was capitalized in original (indicating proper noun)
        if word and word[0].isupper() and len(word) > 2:
            proper_nouns.append(word.lower())
        # Also include political party indicators and abbreviations
        elif any(term in word.lower() for term in ['party', 'kazhagam', 'kongunadu', 'dmk', 'admk', 'bjp', 'congress', 'tvk', 'inc']):
            proper_nouns.append(word.lower())

    # Pre-process rest of text
    cleaned_lower = re.sub(r'[^a-zA-Z0-9\s]', ' ', text.lower())
    words = cleaned_lower.split()

    # Remove stopwords
    filtered_words = [w for w in words if w not in STOPWORDS and len(w) > 2]

    # Combine: proper nouns first
    keywords = proper_nouns + [w for w in filtered_words if w not in proper_nouns]

    # Remove duplicates while preserving order
    seen = set()
    unique_keywords = []
    for word in keywords:
        if word not in seen:
            seen.add(word)
            unique_keywords.append(word)

    # Return up to 8 keywords
    return unique_keywords[:8]


def similarity(a, b):
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def check_real_news(query):
    keywords = extract_keywords(query)
    keyword_str = " ".join(keywords)
    keyword_set = set(keywords)

    url = (
        f"https://newsapi.org/v2/everything"
        f"?q={keyword_str}&pageSize=10&sortBy=relevancy&apiKey={API_KEY}"
    )

    try:
        print(f"[NewsAPI] Querying with keywords: {keywords}")
        response = requests.get(url, timeout=5)
        data = response.json()

        if data.get("status") != "ok":
            print(f"[NewsAPI] Error: {data.get('message')}")
            # fallback to full query if keyword search fails
            fallback_url = f"https://newsapi.org/v2/everything?q=\"{query[:100]}\"&pageSize=5&apiKey={API_KEY}"
            response = requests.get(fallback_url, timeout=5)
            data = response.json()
            if data.get("status") != "ok":
                return "fake", [], 0

        articles = data.get("articles", [])
        print(f"[NewsAPI] Got {len(articles)} articles from API")
        
        if not articles:
            return "fake", [], 0

        results = []
        best_score = 0

        for article in articles:
            title = article.get("title", "") or ""
            desc = article.get("description", "") or ""

            if not title:
                continue

            title_clean = re.sub(r'[^a-zA-Z0-9\s]', '', title.lower())
            desc_clean = re.sub(r'[^a-zA-Z0-9\s]', '', desc.lower())

            title_words = set(title_clean.split()) - STOPWORDS
            desc_words = set(desc_clean.split()) - STOPWORDS

            title_overlap = len(keyword_set & title_words)
            desc_overlap = len(keyword_set & desc_words) * 0.2
            sim_score = similarity(keyword_str, title_clean)

            if title_overlap >= 1 or sim_score > 0.25:
                score = title_overlap + desc_overlap + sim_score
            else:
                score = 0

            src = article.get("url", "") or ""
            s_score = source_score(src)

            results.append({
                "title": title,
                "url": src,
                "score": round(score, 2),
                "source_score": s_score
            })

            if score > best_score:
                best_score = score

        print(f"[NewsAPI] Processing: {len(results)} articles after filtering, best_score={best_score}")

        # Lowered threshold to 1.3 to be more permissive with valid news
        if best_score >= 1.3:
            status = "real"
        else:
            status = "fake"

        max_source_score = max((a.get("source_score", 0) for a in results), default=0)

        if status == "real" and max_source_score == 2:
            verified_score = 2
        elif status == "real" and max_source_score == 1:
            verified_score = 1
        elif results:
            verified_score = 1
        else:
            verified_score = 0

        print(f"[NewsAPI] RETURNING: status={status}, {len(results)} articles, verified_score={verified_score}")
        return status, results, verified_score

    except Exception as e:
        print(f"[NewsAPI] EXCEPTION: {str(e)}")
        import traceback
        traceback.print_exc()
        return "fake", [], 0
