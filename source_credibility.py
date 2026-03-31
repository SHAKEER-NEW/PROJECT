"""
Layer 1: Source Credibility Analysis
Evaluates the trustworthiness of news sources
"""

from typing import Dict, List, Tuple
from urllib.parse import urlparse


class SourceCredibility:
    """
    Maintains a database of trusted/verified sources
    and ranks source credibility for claims
    """
    
    # Tier 1: Highly Trusted Official Sources
    TIER1_SOURCES = {
        # Indian News
        'thehindu.com', 'bbc.com', 'bbc.co.uk', 'reuters.com', 'apnews.com',
        'dowjones.com', 'wsj.com', 'ft.com',
        'pib.gov.in',  # Press Information Bureau (India official)
        'indiatoday.com', 'timestime.timesgroup.com',
        'hindustantimes.com', 'theprint.in',
        'deccanchronicle.com', 'expressindia.com',
        'newindianexpress.com', 'businesstoday.com',
    }
    
    # Tier 2: Verified Media Organizations
    TIER2_SOURCES = {
        'firstpost.com', 'scroll.in', 'thequint.com',
        'ndtv.com', 'cnbctv18.com', 'moneycontrol.com',
        'wired.com', 'techcrunch.com', 'theverge.com',
        'britannica.com', 'wikipedia.org',
    }
    
    # Tier 3: Questionable/Unverified
    TIER3_SOURCES = {
        'facebook.com', 'twitter.com', 'whatsapp.com',
        'telegram.org', 'youtube.com',  # User-generated
    }
    
    # Tier 4: Known Problematic Sources (requires extra scrutiny)
    TIER4_SOURCES = {
        'conspiracy.news', 'unverifiedclaims.com', 'alltruth.news'
    }
    
    # Fact-checking Organizations (HIGH PRIORITY)
    FACTCHECK_SOURCES = {
        'snopes.com', 'factcheck.org', 'politifact.com',
        'fullfact.org', 'altnews.in',  # Important for India
        'boomlive.in', 'factly.in',     # India fact-checkers
        'theprint.in', 'wireindia.com',
    }
    
    def __init__(self):
        self.source_cache = {}
    
    def get_domain(self, url: str) -> str:
        """Extract domain from URL"""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            # Remove 'www.' prefix
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain
        except Exception:
            return ""
    
    def evaluate_source(self, url: str) -> Dict[str, any]:
        """
        Evaluate source credibility
        
        Returns:
            {
                'domain': str,
                'tier': int (1-4),
                'is_factcheck': bool,
                'credibility_score': float (0-1),
                'reason': str
            }
        """
        domain = self.get_domain(url)
        
        if not domain:
            return {
                'domain': domain,
                'tier': 4,
                'is_factcheck': False,
                'credibility_score': 0.1,
                'reason': 'Invalid URL'
            }
        
        # Check cache
        if domain in self.source_cache:
            return self.source_cache[domain]
        
        # Evaluate tier
        if domain in self.TIER1_SOURCES:
            tier, score, reason = 1, 0.95, "Tier 1: Official/Major Media"
            is_factcheck = False
        elif domain in self.FACTCHECK_SOURCES:
            tier, score, reason = 1, 0.98, "Fact-checking Organization (Highest Priority)"
            is_factcheck = True
        elif domain in self.TIER2_SOURCES:
            tier, score, reason = 2, 0.75, "Tier 2: Verified Media"
            is_factcheck = False
        elif domain in self.TIER3_SOURCES:
            tier, score, reason = 3, 0.4, "Tier 3: User-generated/Unverified"
            is_factcheck = False
        elif domain in self.TIER4_SOURCES:
            tier, score, reason = 4, 0.1, "Tier 4: Problematic/Conspiracy"
            is_factcheck = False
        else:
            # Unknown source - neutrally evaluate
            tier, score, reason = 3, 0.5, "Tier 3: Unknown/Neutral"
            is_factcheck = False
        
        result = {
            'domain': domain,
            'tier': tier,
            'is_factcheck': is_factcheck,
            'credibility_score': score,
            'reason': reason
        }
        
        self.source_cache[domain] = result
        return result
    
    def evaluate_sources(self, urls: List[str]) -> Dict:
        """
        Evaluate multiple sources
        Returns aggregated credibility analysis
        """
        evaluations = [self.evaluate_source(url) for url in urls if url]
        
        if not evaluations:
            return {
                'avg_credibility': 0.0,
                'factcheck_found': False,
                'tier1_count': 0,
                'tier2_count': 0,
                'summary': 'No sources found'
            }
        
        factcheck_sources = [e for e in evaluations if e['is_factcheck']]
        tier1_sources = [e for e in evaluations if e['tier'] == 1]
        tier2_sources = [e for e in evaluations if e['tier'] == 2]
        
        avg_credibility = sum(e['credibility_score'] for e in evaluations) / len(evaluations)
        
        return {
            'avg_credibility': avg_credibility,
            'factcheck_found': len(factcheck_sources) > 0,
            'factcheck_count': len(factcheck_sources),
            'tier1_count': len(tier1_sources),
            'tier2_count': len(tier2_sources),
            'total_sources': len(evaluations),
            'summary': f"Credibility: {avg_credibility:.1%} | Fact-check sources: {len(factcheck_sources)} | Tier 1: {len(tier1_sources)}"
        }


# Singleton instance
_source_credibility = None

def get_source_credibility() -> SourceCredibility:
    """Get singleton instance"""
    global _source_credibility
    if _source_credibility is None:
        _source_credibility = SourceCredibility()
    return _source_credibility


def evaluate_source(url: str) -> Dict:
    """Convenience function"""
    return get_source_credibility().evaluate_source(url)


def evaluate_sources(urls: List[str]) -> Dict:
    """Convenience function"""
    return get_source_credibility().evaluate_sources(urls)
