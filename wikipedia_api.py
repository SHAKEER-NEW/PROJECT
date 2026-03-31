"""
Wikipedia API Integration Module
Searches Wikipedia for relevant articles to verify claims
"""

import requests
import logging
from typing import Dict, List, Tuple
import re
from .semantic_matching import compute_semantic_similarity

logger = logging.getLogger(__name__)

def get_wikipedia_url(lang="en"):
    """Get Wikipedia API URL for a specific language"""
    return f"https://{lang}.wikipedia.org/w/api.php"

# User-Agent header required by Wikipedia API
HEADERS = {
    "User-Agent": "REALIFY AI Fake News Detector (https://github.com/)"
}

STOPWORDS = {
    "the", "is", "are", "was", "were", "will", "has", "have", "had",
    "a", "an", "and", "or", "to", "of", "in", "on", "for", "with", "by",
    "as", "at", "it", "its", "this", "that", "about", "officially",
}


def _compact_query(text: str, max_terms: int = 8) -> str:
    """
    Convert long claim text into a shorter Wikipedia-friendly query.
    This improves hit-rate for entity pages (teams, people, companies).
    """
    cleaned = re.sub(r"[^\w\s]", " ", text.lower())
    parts = [p for p in cleaned.split() if len(p) > 2 and p not in STOPWORDS]

    # For political claims, prioritize party names and politician names
    political_keywords = ['party', 'political', 'politician', 'government', 'minister', 'election', 'kazhagam', 'dmk', 'admk', 'bjp', 'congress']
    political_parts = [p for p in parts if any(kw in p for kw in political_keywords)]

    # If we have political keywords, prioritize them along with names
    if political_parts:
        name_parts = [p for p in parts if len(p) >= 4 and p not in political_keywords]  # Likely names
        combined = political_parts + name_parts
        return " ".join(combined[:max_terms]).strip()

    # Prefer keeping key entity tokens early in the sentence.
    return " ".join(parts[:max_terms]).strip()


def search_wikipedia(query: str, max_results: int = 5, lang: str = "en") -> List[Dict]:
    """
    Search Wikipedia for articles matching the query in a specific language
    
    Args:
        query: Search query string
        max_results: Maximum number of results to return
        lang: Language code (e.g., 'en', 'ta', 'hi')
    
    Returns:
        List of Wikipedia search results with titles and snippets
    """
    try:
        url = get_wikipedia_url(lang)
        params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srwhat": "text",
            "srlimit": max_results,
            "format": "json"
        }
        
        response = requests.get(url, params=params, headers=HEADERS, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        results = []
        
        if "query" in data and "search" in data["query"]:
            for item in data["query"]["search"]:
                results.append({
                    "title": item.get("title", ""),
                    "snippet": item.get("snippet", ""),
                    "pageid": item.get("pageid", "")
                })
        
        return results
    
    except requests.RequestException as e:
        logger.error(f"Wikipedia search error: {str(e)}")
        return []
    except Exception as e:
        logger.error(f"Unexpected Wikipedia error: {str(e)}")
        return []


def get_wikipedia_summary(page_id: int, lang: str = "en") -> str:
    """
    Get a summary of a Wikipedia page in a specific language
    
    Args:
        page_id: Wikipedia page ID
        lang: Language code
    
    Returns:
        Page extract/summary text
    """
    try:
        url = get_wikipedia_url(lang)
        params = {
            "action": "query",
            "pageids": page_id,
            "prop": "extracts",
            "explaintext": True,
            "exintro": True,
            "format": "json"
        }
        
        response = requests.get(url, params=params, headers=HEADERS, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        if "query" in data and "pages" in data["query"]:
            pages = data["query"]["pages"]
            for page_id, page_data in pages.items():
                return page_data.get("extract", "")
        
        return ""
    
    except requests.RequestException as e:
        logger.error(f"Wikipedia summary error: {str(e)}")
        return ""
    except Exception as e:
        logger.error(f"Unexpected error getting summary: {str(e)}")
        return ""


def get_wikipedia_extract(page_id: int, max_chars: int = 6000, lang: str = "en") -> str:
    """
    Get a larger plaintext extract of a Wikipedia page in a specific language
    """
    try:
        url = get_wikipedia_url(lang)
        params = {
            "action": "query",
            "pageids": page_id,
            "prop": "extracts",
            "explaintext": True,
            "exintro": False,
            "exsectionformat": "plain",
            "format": "json",
        }

        response = requests.get(url, params=params, headers=HEADERS, timeout=10)
        response.raise_for_status()

        data = response.json()
        pages = (data.get("query") or {}).get("pages") or {}
        for _pid, page_data in pages.items():
            extract = page_data.get("extract") or ""
            extract = re.sub(r"\s+", " ", extract).strip()
            return extract[:max_chars]
        return ""
    except Exception as e:
        logger.error(f"Wikipedia extract error: {str(e)}")
        return ""


def _tokenize_for_evidence(text: str) -> List[str]:
    cleaned = re.sub(r"[^\w\s]", " ", (text or "").lower())
    parts = [p for p in cleaned.split() if len(p) > 2 and p not in STOPWORDS]
    # Keep order but remove duplicates
    seen = set()
    out: List[str] = []
    for p in parts:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


def _is_transaction_claim(text: str) -> bool:
    t = (text or "").lower()
    keywords = (
        "sold", "sale", "acquired", "acquisition", "bought", "buyout",
        "stake", "ownership", "valued", "valuation", "billion", "crore", "usd", "$",
    )
    return any(k in t for k in keywords)


def _extract_amount_tokens(text: str) -> List[str]:
    t = (text or "").lower()
    tokens: List[str] = []
    # capture things like "1.78", "1 billion", "16660", "crore", "usd"
    for m in re.findall(r"\b\d+(?:[.,]\d+)?\b", t):
        tokens.append(m.replace(",", ""))
    if "crore" in t:
        tokens.append("crore")
    if "billion" in t:
        tokens.append("billion")
    if "usd" in t or "$" in t:
        tokens.append("usd")
    return tokens[:6]


def _claim_supported_by_extract(claim: str, extract: str) -> bool:
    """
    Decide if Wikipedia page text contains evidence for the specific claim.
    For transaction claims, require some transaction language + buyer/amount clues.
    For other claims, require sufficient keyword overlap.
    """
    claim_tokens = _tokenize_for_evidence(claim)
    if not claim_tokens:
        return False

    ext = (extract or "").lower()
    if not ext:
        return False

    if _is_transaction_claim(claim):
        tx_words = ("sold", "sale", "acquired", "acquisition", "stake", "ownership", "valued")
        if not any(w in ext for w in tx_words):
            return False

        amount_tokens = _extract_amount_tokens(claim)
        amount_hits = sum(1 for tok in amount_tokens if tok and tok in ext)

        # buyer/consortium keywords (use longer tokens to avoid noise)
        org_tokens = [t for t in claim_tokens if len(t) >= 5]
        org_hits = sum(1 for tok in org_tokens[:12] if tok in ext)

        # Require at least some specific detail beyond just "RCB exists"
        return (amount_hits >= 1 and org_hits >= 1) or (org_hits >= 3)

    # Non-transaction: use Strong Semantic Matching
    sem_score = compute_semantic_similarity(claim, ext)
    if sem_score >= 0.45:
        return True

    # Fallback to keyword overlap for safety
    overlap = sum(1 for tok in claim_tokens[:20] if tok in ext)
    return overlap >= 5


def verify_claim_with_wikipedia(claim: str, lang: str = "en") -> Dict:
    """
    Verify a claim by searching Wikipedia and analyzing relevance in a specific language
    
    Args:
        claim: The claim to verify
        lang: Language code
    
    Returns:
        Dictionary with verification results
    """
    try:
        # Search using a compacted query
        query = _compact_query(claim) if len(claim) > 50 else claim
        if not query:
            query = claim[:120]
        results = search_wikipedia(query, max_results=5, lang=lang)
        
        if not results:
            return {
                "found": False,
                "articles": [],
                "relevance_score": 0.0,
                "summary": f"No {lang.upper()} Wikipedia articles found for this claim",
                "verdict": "UNKNOWN"
            }
        
        # Get summaries for top results
        articles_with_summaries = []
        for result in results[:3]:  # Enrich top 3
            pageid = result.get("pageid", 0)
            summary = get_wikipedia_summary(pageid, lang=lang)
            extract = get_wikipedia_extract(pageid, lang=lang)
            articles_with_summaries.append({
                "title": result["title"],
                "snippet": result.get("snippet", ""),
                "summary": summary[:500] if summary else "",
                "extract": extract,
            })
        
        # Calculate relevance score based on snippet match
        relevance_score = calculate_relevance(claim, results)

        # Stronger check: require the page text to contain evidence for the claim.
        supported_any = any(_claim_supported_by_extract(claim, a.get("extract", "")) for a in articles_with_summaries)

        if not supported_any:
            return {
                "found": False,
                "articles": [
                    {k: v for k, v in a.items() if k != "extract"} for a in articles_with_summaries
                ],
                "relevance_score": relevance_score,
                "summary": "Wikipedia pages were found, but no page text supported the specific claim details",
                "verdict": "NOT_FOUND",
            }
        
        return {
            "found": True,
            "articles": [{k: v for k, v in a.items() if k != "extract"} for a in articles_with_summaries],
            "relevance_score": relevance_score,
            "summary": f"Found {len(articles_with_summaries)} relevant Wikipedia articles",
            # When we reach here, we already found extract evidence for the specific claim.
            "verdict": "SUPPORTED",
        }
    
    except Exception as e:
        logger.error(f"Error verifying claim with Wikipedia: {str(e)}")
        return {
            "found": False,
            "articles": [],
            "relevance_score": 0.0,
            "summary": f"Error: {str(e)}",
            "verdict": "UNKNOWN"
        }


def calculate_relevance(query: str, results: List[Dict]) -> float:
    """
    Calculate how relevant the Wikipedia results are to the query
    Uses more flexible matching than strict word overlap
    
    Args:
        query: Original query
        results: Search results
    
    Returns:
        Relevance score between 0 and 1
    """
    if not results:
        return 0.0
    
    # Strip HTML tags from query and results
    import re
    def strip_html(text):
        return re.sub(r'<[^>]+>', '', text)
    
    query_lower = strip_html(query.lower())
    query_terms = set(word for word in query_lower.split() if len(word) > 2)  # Ignore short words
    best_match = 0.0
    
    for result in results:
        title = result.get("title", "").lower()
        snippet = strip_html(result.get("snippet", "").lower())
        
        # 1. Semantic Similarity (Strong Match)
        title_sem = compute_semantic_similarity(query_lower, title)
        snippet_sem = compute_semantic_similarity(query_lower, snippet)
        
        # Weighted semantic match
        sem_match = (title_sem * 0.7) + (snippet_sem * 0.3)
        
        # 2. Term Overlap (Keyword Match)
        title_terms = set(word for word in title.split() if len(word) > 2)
        snippet_terms = set(word for word in snippet.split() if len(word) > 2)
        
        overlap_match = 0.0
        if query_terms:
            title_overlap = len(query_terms & title_terms) / len(query_terms)
            snippet_overlap = len(query_terms & snippet_terms) / len(query_terms)
            overlap_match = (title_overlap * 0.7) + (snippet_overlap * 0.3)
        
        # Combine (Strong preference for semantic)
        match_score = (sem_match * 0.8) + (overlap_match * 0.2)
        best_match = max(best_match, match_score)
        
        if best_match >= 0.9:
            break
            
    return min(best_match, 1.0)


def determine_verdict_from_wikipedia(claim: str, articles: List[Dict], relevance_score: float = 0.0) -> str:
    """
    Determine verdict based on Wikipedia articles found
    
    Args:
        claim: Original claim
        articles: List of Wikipedia articles
    
    Returns:
        Verdict: 'SUPPORTED' if articles found, 'NOT_FOUND' otherwise
    """
    if not articles:
        return "NOT_FOUND"
    
    # Legacy helper retained for compatibility; prefer the evidence-based verdict in
    # `verify_claim_with_wikipedia()` which checks page extracts.
    return "SUPPORTED" if articles else "NOT_FOUND"


def extract_wikipedia_facts(text: str) -> Dict:
    """
    Extract key entities and facts from text that could be verified on Wikipedia
    
    Args:
        text: Input text to extract from
    
    Returns:
        Dictionary with extracted entities
    """
    # Simple extraction of potential Wikipedia entities
    # In production, you might use NER library
    
    entities = {
        "people": [],
        "places": [],
        "organizations": [],
        "events": []
    }
    
    # This is a placeholder - real implementation would use NLP
    # For now, we return empty structure to be populated by actual NER
    
    return entities
