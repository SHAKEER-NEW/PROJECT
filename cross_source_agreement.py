"""
Layer 2: Cross-Source Agreement Analysis
Checks how many independent sources confirm the same claim
Very powerful for real-world fake news detection
"""

from typing import Dict, List, Tuple
from difflib import SequenceMatcher
import logging
from utils.semantic_matching import compute_semantic_similarity

logger = logging.getLogger(__name__)


class CrossSourceAgreement:
    """
    Analyzes whether multiple independent sources
    report the same claim/event
    """
    
    def __init__(self):
        self.minimum_agreement_threshold = 3  # At least 3 independent sources
    
    def analyze_agreement(self, claim: str, articles: List[Dict]) -> Dict:
        """
        Analyze cross-source agreement
        
        Args:
            claim: The claim being verified
            articles: List of articles from NewsAPI/Wikipedia
                Each article should have: {'title': str, 'url': str, 'source': str, ...}
        
        Returns:
            {
                'agreement_score': float (0-1),
                'confirming_sources': int,
                'source_diversity': float,
                'confidence': float,
                'verdict': 'high_agreement' | 'moderate_agreement' | 'low_agreement' | 'no_data',
                'details': str
            }
        """
        
        if not articles:
            return {
                'agreement_score': 0.0,
                'confirming_sources': 0,
                'source_diversity': 0.0,
                'confidence': 0.0,
                'verdict': 'no_data',
                'details': 'No articles available for cross-verification'
            }
        
        # Normalize claim
        claim_lower = claim.lower()
        claim_words = set(w for w in claim_lower.split() if len(w) > 3)
        
        # Group articles by source domain
        sources_dict = {}
        confirmed_sources = []
        
        for article in articles[:20]:  # Limit to top 20 for performance
            source = article.get('source', 'unknown')
            source_domain = self._extract_domain(source)
            title = article.get('title', '').lower()
            
            # Calculate similarity
            similarity = self._calculate_semantic_similarity(claim_lower, title)
            
            # Check word overlap
            title_words = set(w for w in title.split() if len(w) > 3)
            word_overlap = len(claim_words & title_words) / max(len(claim_words), 1)
            
            # Combined score (70% semantic, 30% word overlap)
            combined_score = (similarity * 0.7) + (word_overlap * 0.3)
            
            if source_domain not in sources_dict:
                sources_dict[source_domain] = []
            
            sources_dict[source_domain].append({
                'title': title,
                'url': article.get('url', ''),
                'similarity': similarity,
                'word_overlap': word_overlap,
                'combined_score': combined_score,
                'matches': combined_score > 0.5
            })
            
            # Track confirmation if similarity is high
            if combined_score > 0.55:
                confirmed_sources.append({
                    'source': source_domain,
                    'similarity': similarity,
                    'title': article.get('title', '')
                })
        
        # Calculate metrics
        unique_sources = len(sources_dict)
        confirming_count = len(confirmed_sources)
        
        # Agreement score (0-1)
        # At least 3 sources = high agreement
        if confirming_count >= self.minimum_agreement_threshold:
            agreement_score = min(confirming_count / (self.minimum_agreement_threshold * 2), 1.0)
            verdict = 'high_agreement'
        elif confirming_count >= 2:
            agreement_score = 0.6 + (confirming_count / 10)
            verdict = 'moderate_agreement'
        elif confirming_count == 1:
            agreement_score = 0.4
            verdict = 'low_agreement'
        else:
            agreement_score = 0.1
            verdict = 'no_agreement'
        
        # Source diversity (how spread across different outlets)
        # More diverse = stronger agreement
        source_diversity = min(unique_sources / 5.0, 1.0)
        
        # Adjust agreement based on source quality
        high_tier_sources = sum(
            1 for source in confirmed_sources
            if self._is_tier1_source(source['source'])
        )
        if high_tier_sources > 0:
            agreement_score = min(agreement_score + (high_tier_sources * 0.1), 1.0)
        
        # Confidence in the agreement analysis
        confidence = min(
            (confirming_count / 5.0) * (source_diversity * 0.5 + 0.5),
            1.0
        )
        
        details = self._generate_details(
            confirming_count, unique_sources, high_tier_sources, verdict
        )
        
        return {
            'agreement_score': agreement_score,
            'confirming_sources': confirming_count,
            'unique_sources': unique_sources,
            'high_tier_sources': high_tier_sources,
            'source_diversity': source_diversity,
            'confidence': confidence,
            'verdict': verdict,
            'details': details,
            'confirmed_articles': confirmed_sources[:5]  # Top 5 confirmation
        }
    
    def _calculate_semantic_similarity(self, text1: str, text2: str) -> float:
        """Calculate semantic similarity with external semantic matcher."""
        try:
            return compute_semantic_similarity(text1, text2)
        except Exception as e:
            logger.warning('semantic matcher error: %s; falling back', e)
            # fallback: old SequenceMatcher approach
            words1 = set(text1.split())
            words2 = set(text2.split())
            if not words1 or not words2:
                return 0.0
            intersection = len(words1 & words2)
            union = len(words1 | words2)
            jaccard_similarity = intersection / union if union > 0 else 0
            sequence_similarity = SequenceMatcher(None, text1, text2).ratio()
            return (jaccard_similarity * 0.6) + (sequence_similarity * 0.4)
    
    def _extract_domain(self, source: str) -> str:
        """Extract domain from source/URL"""
        if 'thehindu' in source.lower():
            return 'thehindu.com'
        elif 'bbc' in source.lower():
            return 'bbc.com'
        elif 'reuters' in source.lower():
            return 'reuters.com'
        elif 'apnews' in source.lower():
            return 'apnews.com'
        elif 'times' in source.lower() and 'times of india' in source.lower():
            return 'indiatoday.com'
        else:
            return source.lower()[:30]  # Simplified
    
    def _is_tier1_source(self, source: str) -> bool:
        """Check if source is tier-1 (trusted)"""
        tier1_keywords = [
            'thehindu', 'bbc', 'reuters', 'apnews', 'times of india',
            'india today', 'hdfc', 'economic times', 'business standard'
        ]
        return any(kw in source.lower() for kw in tier1_keywords)
    
    def _generate_details(self, confirming_count: int, unique_sources: int, 
                        high_tier: int, verdict: str) -> str:
        """Generate detailed explanation"""
        if verdict == 'high_agreement':
            return f"✓ {confirming_count} independent sources confirm this claim across {unique_sources} outlets ({high_tier} tier-1)"
        elif verdict == 'moderate_agreement':
            return f"~ {confirming_count} sources partially confirm ({high_tier} tier-1 sources)"
        elif verdict == 'low_agreement':
            return f"⚠ Only {confirming_count} source found - requires more verification"
        else:
            return f"✗ No independent sources report this claim ({unique_sources} total sources checked)"
    
    def detect_contradictions(self, claim: str, articles: List[Dict]) -> Dict:
        """
        Detect if sources contradict the claim
        Returns conflicting information
        """
        contradictions = []
        
        for article in articles[:10]:
            title = article.get('title', '')
            content = article.get('description', '')
            full_text = f"{title} {content}".lower()
            
            # Look for contradiction keywords
            contradiction_patterns = [
                ('not ', ' is '),
                ('denies ', ' claims '),
                ('rejects ', ' says '),
                ('false ', ' claim '),
                ('debunks ', ' theory '),
            ]
            
            # Simple check - can be upgraded to more sophisticated NLU
            if self._contains_contradiction_pattern(full_text):
                contradictions.append({
                    'source': article.get('source', ''),
                    'title': title,
                    'potential_contradiction': True
                })
        
        return {
            'contradictions_found': len(contradictions),
            'contradiction_details': contradictions[:3]
        }
    
    def _contains_contradiction_pattern(self, text: str) -> bool:
        """Check for contradiction indicators in text"""
        contradiction_words = ['not', 'denies', 'rejects', 'false', 'debunks', 'contradicts', 'dismissed', 'discredited']
        return any(word in text for word in contradiction_words)


# Singleton
_agreement_analyzer = None

def get_agreement_analyzer() -> CrossSourceAgreement:
    """Get singleton instance"""
    global _agreement_analyzer
    if _agreement_analyzer is None:
        _agreement_analyzer = CrossSourceAgreement()
    return _agreement_analyzer


def analyze_agreement(claim: str, articles: List[Dict]) -> Dict:
    """Convenience function"""
    return get_agreement_analyzer().analyze_agreement(claim, articles)
