import os
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

GOOGLE_API_KEY = os.getenv('GOOGLE_SEARCH_API_KEY', '')
GOOGLE_CX = os.getenv('GOOGLE_SEARCH_CX', '')


def search_google(query: str, num_results: int = 5) -> List[Dict]:
    """Search Google via Custom Search JSON API (if configured)."""
    if not GOOGLE_API_KEY or not GOOGLE_CX:
        logger.warning('Google Search API key/CX missing, returning empty result list')
        return []

    try:
        import requests
    except ImportError:
        logger.error('requests not installed, required for Google Search integration')
        return []

    endpoint = 'https://www.googleapis.com/customsearch/v1'
    params = {
        'key': GOOGLE_API_KEY,
        'cx': GOOGLE_CX,
        'q': query,
        'num': min(max(1, num_results), 10),
    }

    try:
        r = requests.get(endpoint, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        items = data.get('items', [])
        results = [
            {
                'title': item.get('title', ''),
                'link': item.get('link', ''),
                'snippet': item.get('snippet', ''),
                'source': item.get('displayLink', ''),
            }
            for item in items
        ]
        return results
    except Exception as e:
        logger.exception('Google search query failed: %s', e)
        return []


def summarize_google_results(results: List[Dict]) -> Dict:
    """Simple summary of google results for scoring."""
    if not results:
        return {'result_count': 0, 'avg_snippet_length': 0.0, 'unique_sources': 0}

    snippet_lengths = [len(r.get('snippet', '')) for r in results]
    sources = {r.get('source', '').lower() for r in results if r.get('source')}

    return {
        'result_count': len(results),
        'avg_snippet_length': sum(snippet_lengths) / len(snippet_lengths) if snippet_lengths else 0.0,
        'unique_sources': len(sources),
    }
