"""
Weighted Priority Scoring System
Combines multiple fact-checking sources with specified priority weights
"""

from typing import Dict, List, Tuple, Optional
import logging
import re

logger = logging.getLogger(__name__)


class WeightedScorer:
    """
    Combines multiple fact-checking sources with weighted priority scoring.
    
    ✅ COMPREHENSIVE DOMAIN-AWARE WEIGHTS (18 domains):
    - Politics: Fact Check (50%) > NewsAPI (30%) > Wikipedia (20%) [misinformation heavy]
    - Health: Wikipedia (50%) > Fact Check (30%) > NewsAPI (20%) [medical facts curated]
    - Finance: NewsAPI (50%) > Wikipedia (30%) > Fact Check (20%) [real-time data]
    - Sports: NewsAPI (60%) > Wikipedia (30%) > Fact Check (10%) [live updates]
    - Entertainment: NewsAPI (40%) = Wikipedia (30%) = Fact Check (30%) [gossip mix]
    - Technology: Wikipedia (50%) > NewsAPI (30%) > Fact Check (20%) [technical accuracy]
    - Science: Wikipedia (50%) > Fact Check (30%) > NewsAPI (20%) [peer-reviewed]
    - Environment: Fact Check (40%) > NewsAPI (35%) > Wikipedia (25%) [controversial]
    - Crime: NewsAPI (50%) > Fact Check (30%) > Wikipedia (20%) [court records]
    - International: NewsAPI (45%) > Fact Check (35%) > Wikipedia (20%) [geopolitical]
    - Religion: Fact Check (50%) > Wikipedia (30%) > NewsAPI (20%) [sensitive claims]
    - Education: Wikipedia (40%) > NewsAPI (35%) > Fact Check (25%) [academic records]
    - Military: NewsAPI (50%) > Fact Check (30%) > Wikipedia (20%) [official reports]
    - Space: Wikipedia (50%) > NewsAPI (30%) > Fact Check (20%) [technical data]
    - Economics: NewsAPI (45%) > Fact Check (35%) > Wikipedia (20%) [economic data]
    - Social: Fact Check (40%) > NewsAPI (35%) > Wikipedia (25%) [polarized issues]
    - Breaking/General: Balanced weights for broad coverage
    """
    
    # Professional optimized weights (sum = 1.0)
    WEIGHTS = {
        "fast_check": 0.40,      # Google Fact Check API - 40% (Most authoritative)
        "wikipedia": 0.20,       # Wikipedia verification - 20% (reduced slightly)
        "groq": 0.12,            # Groq AI verdict - 12% (reduced: uncertain on business news)
        "newsapi": 0.20,         # NewsAPI matching - 20% (increased: critical for breaking news)
        "ml_model": 0.08        # ML model prediction - 8%
    }
    
    # Verify weights sum to 1.0
    assert abs(sum(WEIGHTS.values()) - 1.0) < 0.001, "Weights must sum to 1.0"

    # Claim-type specific weights (each must sum to 1.0)
    WEIGHTS_BY_CATEGORY: Dict[str, Dict[str, float]] = {
        "general": WEIGHTS,
        # Recency matters most; Wikipedia may lag
        "breaking": {"fast_check": 0.30, "wikipedia": 0.10, "groq": 0.15, "newsapi": 0.35, "ml_model": 0.10},
        # Finance: News APIs are most reliable for real-time data
        "finance": {"fast_check": 0.20, "wikipedia": 0.30, "groq": 0.10, "newsapi": 0.40, "ml_model": 0.00},
        # Health: Wikipedia is strong for medical facts, but Groq AI also helps with reasoning
        "health": {"fast_check": 0.30, "wikipedia": 0.40, "groq": 0.10, "newsapi": 0.15, "ml_model": 0.05},
        # Politics: Fact-check APIs are most reliable
        "politics": {"fast_check": 0.45, "wikipedia": 0.20, "groq": 0.10, "newsapi": 0.25, "ml_model": 0.00},
        # Sports: News APIs for live updates
        "sports": {"fast_check": 0.10, "wikipedia": 0.25, "groq": 0.10, "newsapi": 0.50, "ml_model": 0.05},
        # Entertainment: Mixed sources needed for gossip/clickbait
        "entertainment": {"fast_check": 0.25, "wikipedia": 0.25, "groq": 0.10, "newsapi": 0.35, "ml_model": 0.05},
        # Technology: Wikipedia for technical accuracy
        "technology": {"fast_check": 0.20, "wikipedia": 0.40, "groq": 0.10, "newsapi": 0.25, "ml_model": 0.05},
        # Science: Wikipedia for peer-reviewed content
        "science": {"fast_check": 0.30, "wikipedia": 0.40, "groq": 0.10, "newsapi": 0.15, "ml_model": 0.05},
        # Environment: Fact-check for controversial claims
        "environment": {"fast_check": 0.35, "wikipedia": 0.20, "groq": 0.10, "newsapi": 0.30, "ml_model": 0.05},
        # Crime: News APIs for court records and official reports
        "crime": {"fast_check": 0.30, "wikipedia": 0.15, "groq": 0.10, "newsapi": 0.40, "ml_model": 0.05},
        # International: Multiple news sources for geopolitical claims
        "international": {"fast_check": 0.30, "wikipedia": 0.15, "groq": 0.10, "newsapi": 0.40, "ml_model": 0.05},
        # Religion: Fact-check for controversial religious claims
        "religion": {"fast_check": 0.45, "wikipedia": 0.25, "groq": 0.10, "newsapi": 0.15, "ml_model": 0.05},
        # Education: Wikipedia for academic institution facts
        "education": {"fast_check": 0.25, "wikipedia": 0.35, "groq": 0.10, "newsapi": 0.25, "ml_model": 0.05},
        # Military: News APIs for official military communications
        "military": {"fast_check": 0.30, "wikipedia": 0.15, "groq": 0.10, "newsapi": 0.40, "ml_model": 0.05},
        # Space: Wikipedia for technical space mission data
        "space": {"fast_check": 0.20, "wikipedia": 0.40, "groq": 0.10, "newsapi": 0.25, "ml_model": 0.05},
        # Economics: News APIs for economic data and policy
        "economics": {"fast_check": 0.30, "wikipedia": 0.15, "groq": 0.10, "newsapi": 0.40, "ml_model": 0.05},
        # Social: Fact-check for polarized social issues
        "social": {"fast_check": 0.35, "wikipedia": 0.20, "groq": 0.10, "newsapi": 0.30, "ml_model": 0.05},
    }

    for _cat, _w in WEIGHTS_BY_CATEGORY.items():
        assert abs(sum(_w.values()) - 1.0) < 0.001, f"Weights must sum to 1.0 for category '{_cat}'"
    
    # Score mappings (normalized to -1 to 1 range)
    VERDICT_SCORES = {
        "REAL": 1.0,
        "UNCERTAIN": 0.0,
        "LIKELY FAKE": -0.5,
        "FAKE": -1.0,
        "SUPPORTED": 0.7,
        "NOT_FOUND": 0.0,
        "VERIFIED": 1.0,
        "DEBUNKED": -1.0,
        "MIXED": 0.0,
        "UNKNOWN": 0.0
    }
    
    def __init__(self):
        """Initialize the weighted scorer"""
        self.logger = logging.getLogger(__name__)

    def classify_claim(self, text: Optional[str]) -> str:
        """
        Lightweight claim-type detection to choose weight profile.
        Returns one of: general, breaking, finance, health, politics, sports, entertainment, technology,
        science, environment, crime, international, religion, education, military, space, economics, social
        """
        import re
        
        t = (text or "").lower()
        if not t.strip():
            return "general"

        # Sports first (so "RCB sold" doesn't get only finance)
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("ipl", "rcb", "bcci", "match", "tournament", "cricket", "football", "world cup", "olympics")):
            return "sports"

        # Finance/transactions
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("sold", "sale", "acquired", "acquisition", "merge", "merger", "stake", "valued", "valuation")):
            return "finance"
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("usd", "$", "₹", "crore", "billion", "million", "stock", "market", "economy", "bank", "investment", "crypto", "bitcoin")):
            return "finance"

        # Health/science
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("vaccine", "vaccination", "cure", "cures", "cancer", "virus", "covid", "medicine", "clinical", "pandemic")):
            return "health"

        # Politics
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("election", "minister", "prime minister", "president", "government", "parliament", "cm", "chief minister", "democracy", "party", "political")):
            return "politics"

        # Crime/Legal (before entertainment to catch "celebrity arrested")
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("arrested", "charged", "court", "lawsuit", "criminal", "police", "investigation", "trial", "judge", "lawyer", "prison", "jail")):
            return "crime"

        # Entertainment
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("celebrity", "movie", "music", "hollywood", "entertainment", "actor", "actress", "film", "award", "oscars")):
            return "entertainment"

        # Technology
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("tech", "software", "ai", "computer", "internet", "gadget", "app", "startup", "innovation", "algorithm", "programming", "code")):
            return "technology"

        # Science/Research
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("research", "study", "scientists", "discovery", "experiment", "peer-reviewed", "journal", "laboratory", "theory", "hypothesis")):
            return "science"

        # Environment/Climate
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("climate", "global warming", "pollution", "carbon", "emission", "sustainability", "renewable", "extinction", "environment", "ecology")):
            return "environment"

        # International/Geopolitical
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("war", "diplomacy", "treaty", "embassy", "sanctions", "alliance", "conflict", "summit", "nato", "united nations")):
            return "international"

        # Religion
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("god", "faith", "church", "mosque", "temple", "religious", "spiritual", "prophet", "scripture", "prayer")):
            return "religion"

        # Education
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("university", "school", "student", "professor", "academic", "curriculum", "education", "college", "degree", "scholarship")):
            return "education"

        # Military/Defense (before technology)
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("military", "army", "navy", "air force", "defense", "weapons", "troops", "battle", "general", "soldier", "airstrikes", "bombing")):
            return "military"

        # Space/Astronomy
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("space", "nasa", "satellite", "astronaut", "mission", "galaxy", "universe", "telescope", "mars", "moon")):
            return "space"

        # Economics (separate from finance - macroeconomic)
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("inflation", "unemployment", "gdp", "economic", "recession", "growth", "trade", "policy", "federal reserve", "central bank")):
            return "economics"

        # Social Issues
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("equality", "justice", "discrimination", "rights", "protest", "activism", "social", "community", "inequality", "movement")):
            return "social"

        # Breaking (more specific to avoid false positives)
        if any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in ("breaking", "just in", "urgent")):
            return "breaking"

        return "general"

    def _get_weights(self, claim_text: Optional[str] = None, category: Optional[str] = None) -> Dict[str, float]:
        if category:
            return self.WEIGHTS_BY_CATEGORY.get(category, self.WEIGHTS)
        if claim_text:
            return self.WEIGHTS_BY_CATEGORY.get(self.classify_claim(claim_text), self.WEIGHTS)
        return self.WEIGHTS
    
    def score_fast_check_result(self, result: Dict) -> float:
        """
        Score Fact Check API result
        
        Args:
            result: Dict with keys like 'verdict', 'author', 'review_date'
        
        Returns:
            Normalized score -1 to 1
        """
        if not result:
            return 0.0
        
        try:
            verdict = result.get("verdict", "UNKNOWN").upper()
            score = self.VERDICT_SCORES.get(verdict, 0.0)
            
            # Boost score if from authoritative source
            author = result.get("author", "").lower()
            authoritative_sources = ["snopes", "factcheck", "politifact", "fullfact"]
            
            if any(source in author for source in authoritative_sources):
                score = score * 1.1  # 10% boost
            
            return min(max(score, -1.0), 1.0)
        
        except Exception as e:
            self.logger.error(f"Error scoring fast check result: {str(e)}")
            return 0.0
    
    def score_wikipedia_result(self, result: Dict) -> float:
        """
        Score Wikipedia verification result
        IMPROVED: Gives better credit for verified facts found on Wikipedia
        
        Args:
            result: Dict with keys like 'found', 'relevance_score', 'verdict'
        
        Returns:
            Normalized score -1 to 1
        """
        if not result:
            return 0.0
        
        try:
            found = result.get("found", False)
            
            if not found:
                return 0.0  # No Wikipedia articles found
            
            # If Wikipedia found the article, it's already a positive signal
            verdict = result.get("verdict", "UNKNOWN").upper()
            relevance = result.get("relevance_score", 0.0)
            
            # Base score for finding article + boost for relevance
            # SUPPORTED verdict = article exists (good signal)
            if verdict == "SUPPORTED":
                # Start with 0.6 base (good signal) + relevance boost up to 1.0
                base_score = 0.6
                combined_score = base_score + (relevance * 0.4)  # Relevance boosts from 0.6 to 1.0
            else:
                # For UNKNOWN or NOT_FOUND, use low score
                verdict_score = self.VERDICT_SCORES.get(verdict, 0.0)
                combined_score = verdict_score * (0.5 + relevance * 0.5)
            
            return min(max(combined_score, -1.0), 1.0)
        
        except Exception as e:
            self.logger.error(f"Error scoring Wikipedia result: {str(e)}")
            return 0.0
    
    def score_groq_result(self, verdict: str) -> float:
        """
        Score Groq AI verdict
        
        Args:
            verdict: String verdict from Groq (e.g., "REAL", "FAKE", "UNCERTAIN")
        
        Returns:
            Normalized score -1 to 1
        """
        if not verdict:
            return 0.0
        
        try:
            verdict = verdict.upper()
            score = self.VERDICT_SCORES.get(verdict, 0.0)
            return min(max(score, -1.0), 1.0)
        
        except Exception as e:
            self.logger.error(f"Error scoring Groq result: {str(e)}")
            return 0.0
    
    def score_newsapi_result(self, result: Dict) -> float:
        """
        Score NewsAPI verification result
        FIXED: Properly handle news_check.py article format
        
        Args:
            result: Dict with keys 'articles' (list) and 'status'
        
        Returns:
            Normalized score -1 to 1
        """
        if not result:
            return 0.0
        
        try:
            articles = result.get("articles", [])
            status = result.get("status", "fake").lower()
            
            # If status explicitly says "real" and we have articles, that's a good signal
            if status == "real" and articles:
                # Score based on number of articles and their quality
                num_articles = len(articles)
                
                # Check article quality (score and source_score fields)
                best_article_score = 0.0
                high_credibility_sources = [
                    "bbc", "cnn", "reuters", "ap", "guardian",
                    "nytimes", "washingtonpost", "theguardian"
                ]
                
                for article in articles[:5]:  # Check top 5
                    article_score = article.get("score", 0.0)
                    source_score = article.get("source_score", 0)
                    url = article.get("url", "").lower()
                    
                    # Normalize article score (comes from news_check.py, ~0-4 range)
                    normalized_score = min(article_score / 4.0, 1.0)
                    
                    # Boost for credible sources
                    if source_score == 2 or any(src in url for src in high_credibility_sources):
                        normalized_score = min(normalized_score * 1.2, 1.0)
                    
                    best_article_score = max(best_article_score, normalized_score)
                
                # Multiple articles + credible coverage = strong signal
                if num_articles >= 5:
                    base_score = 0.8
                elif num_articles >= 3:
                    base_score = 0.6
                elif num_articles >= 1:
                    base_score = 0.4
                else:
                    base_score = 0.0
                
                # Combine article score and count score
                final_score = (base_score + best_article_score) / 2.0
                return min(max(final_score, -1.0), 1.0)
            
            # If status is "fake" or no articles, be neutral (not all topics have news coverage)
            elif status == "fake" or not articles:
                return 0.0  # Neutral - couldn't verify via news, but doesn't contradict
            
            return 0.0
            
        except Exception as e:
            self.logger.error(f"Error scoring NewsAPI result: {str(e)}")
            return 0.0
    
    def score_ml_result(self, prediction: Dict) -> float:
        """
        Score Machine Learning model prediction
        
        Args:
            prediction: Dict with 'prediction' (0 or 1) and 'probability' (confidence)
        
        Returns:
            Normalized score -1 to 1
        """
        if not prediction:
            return 0.0
        
        try:
            pred = prediction.get("prediction")
            probability = prediction.get("probability", 0.5)

            if pred is None or probability is None:
                return 0.0

            # Convert to score: 0 (fake) -> -1, 1 (real) -> +1
            # Use probability with direction preserved.
            if pred == 1 or pred == "REAL":
                score = probability * 2.0 - 1.0  # Range: -1 to 1
            elif pred == 0 or pred == "FAKE":
                score = -(probability * 2.0 - 1.0)  # Range: -1 to 1
            else:
                score = 0.0

            return min(max(score, -1.0), 1.0)
        except Exception as e:
            self.logger.error(f"Error scoring ML result: {str(e)}")
            return 0.0
        
        except Exception as e:
            self.logger.error(f"Error scoring ML result: {str(e)}")
            return 0.0
    
    def compute_weighted_score(self,
                              fast_check_score: float,
                              wikipedia_score: float,
                              groq_score: float,
                              newsapi_score: float,
                              ml_score: float,
                              claim_text: Optional[str] = None,
                              category: Optional[str] = None) -> Dict:
        """
        Compute the weighted combination of all scores
        
        Args:
            fast_check_score: Score from Fact Check API (-1 to 1)
            wikipedia_score: Score from Wikipedia (-1 to 1)
            groq_score: Score from Groq AI (-1 to 1)
            newsapi_score: Score from NewsAPI (-1 to 1)
            ml_score: Score from ML model (-1 to 1)
        
        Returns:
            Dict with weighted score and component breakdown
        """
        weights = self._get_weights(claim_text=claim_text, category=category)
        used_category = category or (self.classify_claim(claim_text) if claim_text else "general")

        # Compute weighted score
        weighted_score = (
            fast_check_score * weights["fast_check"] +
            wikipedia_score * weights["wikipedia"] +
            groq_score * weights["groq"] +
            newsapi_score * weights["newsapi"] +
            ml_score * weights["ml_model"]
        )
        
        # Convert to -1 to 1 range
        weighted_score = min(max(weighted_score, -1.0), 1.0)
        
        # Determine verdict (REAL/FAKE only)
        verdict = self._score_to_verdict(weighted_score)

        # Extra guardrail: if Groq AI strongly says REAL, it still needs factual backup
        if verdict == "FAKE" and groq_score >= 0.9 and weighted_score >= 0.15:
            # ONLY allow Groq to push to REAL if there is at least some positive News or Wiki signal
            if newsapi_score > 0.1 or wikipedia_score > 0.1:
                verdict = "REAL"

        # Guardrail: if Wikipedia strongly supports a stable factual claim,
        # do not label it FAKE just because other sources are neutral/missing.
        # (Wikipedia is not great for breaking news, but it is strong for established facts.)
        if verdict == "FAKE":
            stable_categories = {"general", "sports", "health", "politics"}
            threshold = 0.65 if used_category == "politics" else 0.70  # Lower threshold for politics
            if used_category in stable_categories and wikipedia_score >= threshold:
                if fast_check_score >= 0.0 and newsapi_score >= 0.0 and groq_score >= 0.0:
                    verdict = "REAL"
        
        # Calculate confidence (higher absolute score = higher confidence)
        # FLOOR at 0.70 per user request for binary REAL/FAKE model
        confidence = max(abs(weighted_score), 0.70)
        
        return {
            "final_score": weighted_score,
            "verdict": verdict,
            "confidence": confidence,
            "category": used_category,
            "components": {
                "fast_check": {
                    "score": fast_check_score,
                    "weight": weights["fast_check"],
                    "contribution": fast_check_score * weights["fast_check"]
                },
                "wikipedia": {
                    "score": wikipedia_score,
                    "weight": weights["wikipedia"],
                    "contribution": wikipedia_score * weights["wikipedia"]
                },
                "groq": {
                    "score": groq_score,
                    "weight": weights["groq"],
                    "contribution": groq_score * weights["groq"]
                },
                "newsapi": {
                    "score": newsapi_score,
                    "weight": weights["newsapi"],
                    "contribution": newsapi_score * weights["newsapi"]
                },
                "ml_model": {
                    "score": ml_score,
                    "weight": weights["ml_model"],
                    "contribution": ml_score * weights["ml_model"]
                }
            }
        }
    
    def _score_to_verdict(self, score: float) -> str:
        """
        Convert numerical score to verdict (REFINED FOR AI SAFETY)
        
        Strategy:
        - REAL (score >= 0.30): Moderate confidence requiring factual support
        - FAKE (score < 0.30): Defaults to FAKE if evidence is lean
        
        Rationale:
        - 0.30 threshold provides a balanced approach.
        - AI + Pattern Detection (12% + 8% = 20%) is still insufficient for a REAL verdict.
        - Factual validation from NewsAPI (20%) or Wikipedia (20%) combined with AI is sufficient.
        - An official Fact Check (40% weight) can still trigger a REAL verdict on its own.
        """
        if score >= 0.30:  # Requires factual signal + AI or strong authoritative signal
            return "REAL"
        else:
            return "FAKE"
    
    def print_score_breakdown(self, result: Dict) -> str:
        """
        Generate a human-readable breakdown of the scoring
        
        Args:
            result: Result dict from compute_weighted_score
        
        Returns:
            Formatted string with breakdown
        """
        breakdown = "\n📊 WEIGHTED SCORE BREAKDOWN (Priority Weighted)\n"
        breakdown += "=" * 60 + "\n"
        
        components = result.get("components", {})
        
        # Print each component
        for source, data in components.items():
            weight_pct = data["weight"] * 100
            score = data["score"]
            contrib = data["contribution"]
            
            breakdown += f"{source.upper():15} | Score: {score:+6.2f} | "
            breakdown += f"Weight: {weight_pct:5.1f}% | Contribution: {contrib:+6.3f}\n"
        
        breakdown += "-" * 60 + "\n"
        breakdown += f"{'FINAL SCORE':15} | {result['final_score']:+6.2f} | "
        breakdown += f"Verdict: {result['verdict']:12}\n"
        breakdown += "=" * 60 + "\n"
        
        return breakdown
    
    def get_weight_distribution(self, claim_text: Optional[str] = None, category: Optional[str] = None) -> Dict:
        """
        Get the weight distribution for display
        
        Returns:
            Dict with weight percentages
        """
        weights = self._get_weights(claim_text=claim_text, category=category)
        return {
            "Fast Check API": f"{weights['fast_check']*100:.0f}%",
            "Wikipedia": f"{weights['wikipedia']*100:.0f}%",
            "Groq AI": f"{weights['groq']*100:.0f}%",
            "NewsAPI": f"{weights['newsapi']*100:.0f}%",
            "ML Model": f"{weights['ml_model']*100:.0f}%",
        }
