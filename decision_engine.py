"""
Multi-Layer Decision Engine
Final verdict using decision rules + confidence scoring
Outputs: REAL / FAKE + confidence
"""

from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class MLDecisionEngine:
    """
    Advanced decision engine using multiple layers:
    1. Source Credibility (Layer 1)
    2. Cross-Source Agreement (Layer 2)
    3. Fact-Check Sources (Layer 4)
    4. Entity Verification (Layer 6)
    5. Temporal Analysis (Layer 5)
    
    Uses decision rules instead of simple weighted averaging
    """
    
    # Decision Rule Thresholds
    FACT_CHECK_TRUE_THRESHOLD = 0.7   # If fact-check >> this, consider REAL
    FACT_CHECK_FALSE_THRESHOLD = 0.3  # If fact-check << this, consider FAKE
    
    AGREEMENT_HIGH_THRESHOLD = 0.7    # 3+ independent confirmations
    AGREEMENT_LOW_THRESHOLD = 0.2     # 0 confirmations
    
    SOURCE_CREDIBILITY_HIGH = 0.8     # Tier 1/Fact-check sources
    SOURCE_CREDIBILITY_LOW = 0.4      # Tier 4/Unknown sources
    
    CONFIDENCE_THRESHOLD = 0.4        # Below = FAKE (Unsupported)
    
    def __init__(self):
        self.decision_log = []
    
    def make_decision(self, claim: str, analysis_data: Dict) -> Dict:
        """
        Make final decision using multi-layer analysis
        
        Args:
            claim: The claim being analyzed
            analysis_data: Dict containing results from all layers:
                - fact_check_result: (verified, confidence, sources)
                - source_credibility: (avg_credibility, tier1_count, factcheck_count)
                - entity_analysis: (verified_claims, entity_coherence_score)
                - temporal_analysis: (temporal_type, risk_score, old_news_probability)
                - agreement_score: (0-1)
                - ml_prediction: (REAL/FAKE, probability)
                - wikipedia_data: (relevance_score, articles)
        
        Returns:
            {
                'verdict': 'REAL' | 'FAKE',
                'confidence': float (0-1),
                'final_score': float (-1 to 1),
                'reasoning': str,
                'evidence': {
                    'supporting': [str],
                    'contradicting': [str],
                    'neutral': [str]
                },
                'recommendation': str
            }
        """
        
        # FIX 3: Speculative keyword detection (VERY IMPORTANT)
        speculative_words = ["may", "could", "might", "expected", "likely", "possibly", "probably", "perhaps"]
        if any(word in claim.lower() for word in speculative_words):
            logger.debug("Claim contains speculative language - marking as FAKE")
            return {
                'verdict': 'FAKE',
                'confidence': 0.70,
                'final_score': 0.0,
                'reasoning': 'Claim uses speculative language (may, could, might, likely, etc.) - cannot be verified as definitive fact and is treated as FAKE.',
                'evidence': {'supporting': [], 'contradicting': [], 'neutral': []},
                'recommendation': 'This is a prediction or opinion, not a verified fact. Check confirmed sources.',
                'decision_sources': {'fact_check': None, 'source_agreement': None, 'entity_verification': None, 'temporal_analysis': None},
                'decision_signals': {'valid_sources': 0, 'reason': 'speculative_language'}
            }
        
        # Claim type routing (updated with TREND/EVENT/GENERAL)
        claim_type = self.classify_claim(claim)
        if claim_type == 'TREND':
            logger.debug("Claim type TREND - routing to knowledge based verification")
            return self._knowledge_model_decision(claim, analysis_data)
        elif claim_type == 'EVENT':
            logger.debug("Claim type EVENT - routing to API based verification")
            return self._api_based_decision(claim, analysis_data)

        # Initialize evidence collection
        supporting = []
        contradicting = []
        neutral = []
        
        # Extract analysis components
        fact_check = analysis_data.get('fact_check_result', {})
        source_cred = analysis_data.get('source_credibility', {})
        entity_analysis = analysis_data.get('entity_analysis', {})
        temporal = analysis_data.get('temporal_analysis', {})
        agreement_score = analysis_data.get('agreement_score', 0.5)
        ml_pred = analysis_data.get('ml_prediction', {})
        wikipedia = analysis_data.get('wikipedia_data', {})

        source_score = source_cred.get('avg_credibility', 0.0)
        semantic_score = analysis_data.get('semantic_match_score', 0.0)

        # Initialize verdict trackers early
        verdict_1 = None
        verdict_2 = None
        verdict_3 = None
        verdict_4 = None

        # ─────────────────────────────────────────────────────────────
        # PRIORITY-BASED DECISION ENGINE (user requested)
        # ─────────────────────────────────────────────────────────────
        fact_check_verified = fact_check.get('verified', False)
        fact_check_confidence = fact_check.get('confidence', 0.0)
        factcheck_sources = source_cred.get('factcheck_count', 0)

        # 1) Strong fact-check overrides
        if fact_check_verified and fact_check_confidence >= 0.6:
            logger.debug("Fact-check says REAL -> short-circuit REAL")
            return {
                'verdict': 'REAL',
                'confidence': max(0.70, min(fact_check_confidence, 0.95)),
                'final_score': 0.85,
                'reasoning': 'Fact-check verified claim',
                'evidence': {'supporting': ['Fact-check source verified'], 'contradicting': [], 'neutral': []},
                'recommendation': 'Claim is very likely true',
                'decision_sources': {'fact_check': 'REAL', 'source_agreement': None, 'entity_verification': None, 'temporal_analysis': None},
                'decision_signals': {'source_score': source_score, 'agreement_score': agreement_score, 'semantic_score': semantic_score, 'fact_check_confidence': fact_check_confidence},
            }

        if not fact_check_verified and fact_check_confidence >= 0.6:
            logger.debug("Fact-check says FAKE -> short-circuit FAKE")
            return {
                'verdict': 'FAKE',
                'confidence': max(0.70, min(fact_check_confidence, 0.95)),
                'final_score': -0.85,
                'reasoning': 'Fact-check contradicts claim',
                'evidence': {'supporting': [], 'contradicting': ['Fact-check source debunked'], 'neutral': []},
                'recommendation': 'Claim appears false',
                'decision_sources': {'fact_check': 'FAKE', 'source_agreement': None, 'entity_verification': None, 'temporal_analysis': None},
                'decision_signals': {'source_score': source_score, 'agreement_score': agreement_score, 'semantic_score': semantic_score, 'fact_check_confidence': fact_check_confidence},
            }

        # 2) High agreement + high source credibility
        if agreement_score >= 0.7 and source_score >= 0.65:
            logger.debug("High agreement + high source score -> REAL")
            return {
                'verdict': 'REAL',
                'confidence': 0.75,
                'final_score': 0.65,
                'reasoning': 'Strong cross-source agreement and high credibility',
                'evidence': {'supporting': ['Agreement and source credibility'], 'contradicting': [], 'neutral': []},
                'recommendation': 'Claim is likely true',
                'decision_sources': {'fact_check': None, 'source_agreement': 'REAL', 'entity_verification': None, 'temporal_analysis': None},
                'decision_signals': {'source_score': source_score, 'agreement_score': agreement_score, 'semantic_score': semantic_score},
            }

        # 3) Low agreement + low source credibility
        if agreement_score <= 0.3 and source_score <= 0.35:
            logger.debug("Low agreement + low source score -> FAKE")
            return {
                'verdict': 'FAKE',
                'confidence': 0.75,
                'final_score': -0.65,
                'reasoning': 'Poor agreement among low-credibility sources',
                'evidence': {'supporting': [], 'contradicting': ['Low agreement and source credibility'], 'neutral': []},
                'recommendation': 'Claim is likely false',
                'decision_sources': {'fact_check': None, 'source_agreement': 'FAKE', 'entity_verification': None, 'temporal_analysis': None},
                'decision_signals': {'source_score': source_score, 'agreement_score': agreement_score, 'semantic_score': semantic_score},
            }

        # 4) Semantic guidance
        if semantic_score >= 0.65:
            return {
                'verdict': 'REAL',
                'confidence': 0.70,
                'final_score': 0.4,
                'reasoning': 'Semantic similarity indicates likely true claim',
                'evidence': {'supporting': ['Semantic matches reliable content'], 'contradicting': [], 'neutral': []},
                'recommendation': 'Likely true; verify against authoritative sources',
                'decision_sources': {'fact_check': None, 'source_agreement': None, 'entity_verification': None, 'temporal_analysis': None},
                'decision_signals': {'source_score': source_score, 'agreement_score': agreement_score, 'semantic_score': semantic_score},
            }

        if semantic_score <= 0.35:
            return {
                'verdict': 'FAKE',
                'confidence': 0.70,
                'final_score': -0.4,
                'reasoning': 'Semantic mismatch indicates likely false claim',
                'evidence': {'supporting': [], 'contradicting': ['Semantic mismatch'], 'neutral': []},
                'recommendation': 'Likely false on semantic basis; further verification suggested',
                'decision_sources': {'fact_check': None, 'source_agreement': None, 'entity_verification': None, 'temporal_analysis': None},
                'decision_signals': {'source_score': source_score, 'agreement_score': agreement_score, 'semantic_score': semantic_score},
            }

        # Continue with standard weighted signal path if no early decision applies
        
        if factcheck_sources > 0:
            if fact_check_verified and fact_check_confidence > self.FACT_CHECK_TRUE_THRESHOLD:
                verdict_1 = 'REAL'
                supporting.append(f"✓ Verified by fact-check sources (confidence: {fact_check_confidence:.0%})")
            elif fact_check_verified == False and fact_check_confidence > self.FACT_CHECK_FALSE_THRESHOLD:
                verdict_1 = 'FAKE'
                contradicting.append(f"✗ Debunked by fact-check sources (confidence: {fact_check_confidence:.0%})")
            else:
                verdict_1 = None
                neutral.append(f"~ Fact-check sources inconclusive")
        else:
            verdict_1 = None
        
        # ─────────────────────────────────────────────────────────────
        # DECISION RULE 2: Source-Cross-Agreement Match
        # ─────────────────────────────────────────────────────────────
        
        source_credibility = source_cred.get('avg_credibility', 0.5)
        tier1_count = source_cred.get('tier1_count', 0)
        
        verdict_2 = None
        
        if agreement_score >= self.AGREEMENT_HIGH_THRESHOLD and source_credibility >= self.SOURCE_CREDIBILITY_HIGH:
            verdict_2 = 'REAL'
            supporting.append(f"✓ {tier1_count}+ tier-1 sources agree (agreement: {agreement_score:.0%})")
        elif agreement_score <= self.AGREEMENT_LOW_THRESHOLD and source_credibility <= self.SOURCE_CREDIBILITY_LOW:
            verdict_2 = 'FAKE'
            contradicting.append(f"✗ No trusted sources confirm claim (agreement: {agreement_score:.0%})")
        else:
            neutral.append(f"~ Moderate agreement/credibility (agreement: {agreement_score:.0%}, credibility: {source_credibility:.0%})")
        
        # ─────────────────────────────────────────────────────────────
        # DECISION RULE 3: Entity Verification
        # ─────────────────────────────────────────────────────────────
        
        verified_claims = entity_analysis.get('coherence', {}).get('verified_claims', [])
        entity_coherence = entity_analysis.get('coherence', {}).get('entity_coherence_score', 0)
        
        verdict_3 = None
        if verified_claims and entity_coherence > 0.7:
            verdict_3 = 'REAL'
            supporting.append(f"✓ Contains {len(verified_claims)} verified entity combinations")
        elif entity_coherence < 0.2:
            verdict_3 = 'FAKE'
            contradicting.append(f"✗ Poor entity coherence (entities don't form known patterns)")
        else:
            neutral.append(f"~ Entities partially verifiable")
        
        # ─────────────────────────────────────────────────────────────
        # DECISION RULE 4: Temporal Analysis
        # ─────────────────────────────────────────────────────────────
        
        temporal_type = temporal.get('temporal_type', 'unknown')
        temporal_risk = temporal.get('risk_score', 0.5)
        old_news_prob = temporal.get('old_news_probability', 0.2)
        
        verdict_4 = None
        if temporal_type == 'future' and temporal_risk > 0.8:
            verdict_4 = 'FAKE'
            contradicting.append(f"✗ Makes future predictions (risky temporal pattern)")
        elif temporal_type == 'old' and old_news_prob > 0.7:
            # Could be FAKE if presented as breaking, but need context
            neutral.append(f"⚠ Old news being recirculated")
        elif temporal_type == 'breaking' and not verified_claims:
            neutral.append(f"⚠ Breaking news - requires immediate verification")
        
        # ─────────────────────────────────────────────────────────────
        # FINAL DECISION LOGIC
        # ─────────────────────────────────────────────────────────────
        
        verdicts = [v for v in [verdict_1, verdict_2, verdict_3, verdict_4] if v is not None]

        # If fact-check sources exist and have a verdict, use it
        if verdict_1 is not None:
            final_verdict = verdict_1
            confidence = min(fact_check_confidence, 0.95)

        # If multiple signals agree
        elif len(set(verdicts)) == 1 and verdicts:
            final_verdict = verdicts[0]
            confidence = 0.75

        # If mixed signals
        elif 'REAL' in verdicts and 'FAKE' in verdicts:
            final_verdict = 'FAKE'
            confidence = 0.70

        # If only one strong signal
        elif verdicts:
            final_verdict = verdicts[0]
            confidence = 0.65

        # No signals - default FAKE
        else:
            final_verdict = 'FAKE'
            confidence = 0.70

        # ─────────────────────────────────────────────────────────────
        # DYNAMIC SIGNAL WEIGHT NORMALIZATION (Fix 1, Fix 4)
        # ─────────────────────────────────────────────────────────────

        signal_definitions = []

        def add_signal(name, verdict, is_available, score_value):
            weight_by_source = {
                'fact_check': 0.30,
                'source_agreement': 0.20,
                'entity': 0.15,
                'temporal': 0.10,
                'ml': 0.15,
                'semantic': 0.10,
            }
            if not is_available:
                return
            signal_definitions.append({
                'name': name,
                'verdict': verdict,
                'score': score_value,
                'weight': weight_by_source.get(name, 0.0)
            })

        semantic_score = analysis_data.get('semantic_match_score', 0.0)

        add_signal('fact_check', verdict_1, factcheck_sources > 0, 1.0 if verdict_1 == 'REAL' else -1.0 if verdict_1 == 'FAKE' else 0.0)
        add_signal('source_agreement', verdict_2, agreement_score is not None, 1.0 if verdict_2 == 'REAL' else -1.0 if verdict_2 == 'FAKE' else 0.0)
        add_signal('entity', verdict_3, entity_coherence is not None, 1.0 if verdict_3 == 'REAL' else -1.0 if verdict_3 == 'FAKE' else 0.0)
        add_signal('temporal', verdict_4, temporal_type != 'unknown', 1.0 if verdict_4 == 'REAL' else -1.0 if verdict_4 == 'FAKE' else 0.0)
        add_signal('ml', ml_pred.get('prediction'), ml_pred.get('prediction') is not None, 1.0 if ml_pred.get('prediction') == 'REAL' else -1.0 if ml_pred.get('prediction') == 'FAKE' else 0.0)
        add_signal('semantic', 'REAL' if semantic_score > 0.65 else ('FAKE' if semantic_score < 0.35 else None), semantic_score > 0.0, (semantic_score - 0.5)*2)

        active_signals = [s for s in signal_definitions if s['weight'] > 0]
        total_weight = sum(s['weight'] for s in active_signals)
        weighted_score = 0.0
        if total_weight > 0:
            weighted_score = sum(s['score'] * s['weight'] for s in active_signals) / total_weight

        valid_sources = len(active_signals)

        # ─────────────────────────────────────────────────────────────
        # ZERO-SCORE RULE: If all scores = 0, result is FAKE
        # ─────────────────────────────────────────────────────────────
        all_scores_zero = all(s['score'] == 0.0 for s in active_signals) if active_signals else False
        if all_scores_zero and valid_sources > 0:
            logger.debug("All signal scores are zero - classifying as FAKE")
            return {
                'verdict': 'FAKE',
                'confidence': 0.70,
                'final_score': -1.0,
                'reasoning': 'No signals support the veracity of this claim - all sources neutral or inconclusive',
                'evidence': {'supporting': [], 'contradicting': contradicting, 'neutral': neutral},
                'recommendation': 'This claim is not supported by any credible source. Treat as unreliable.',
                'decision_sources': {'fact_check': verdict_1, 'source_agreement': verdict_2, 'entity_verification': verdict_3, 'temporal_analysis': verdict_4},
                'decision_signals': {'valid_sources': valid_sources, 'all_scores_zero': True}
            }

        # ─────────────────────────────────────────────────────────────
        # FIX 1: Zero-Signal Protection
        # ─────────────────────────────────────────────────────────────
        if valid_sources == 0:
            logger.debug("No active signals available - returning FAKE (Unsupported)")
            return {
                'verdict': 'FAKE',
                'confidence': 0.70,
                'final_score': 0.0,
                'reasoning': 'No credible sources available to verify this claim. Lacks empirical support.',
                'evidence': {'supporting': [], 'contradicting': [], 'neutral': []},
                'recommendation': 'Unable to verify without reliable source data. Treat as unreliable.',
                'decision_sources': {'fact_check': None, 'source_agreement': None, 'entity_verification': None, 'temporal_analysis': None},
                'decision_signals': {'valid_sources': 0}
            }

        # ─────────────────────────────────────────────────────────────
        # FIX 4: Minimum signal rule
        # ─────────────────────────────────────────────────────────────
        # FIX 2: Confidence-based classification
        # ─────────────────────────────────────────────────────────────
        if valid_sources < 2:
            logger.debug("Insufficient signals (%d < 2) - returning FAKE (Unsupported)", valid_sources)
            return {
                'verdict': 'FAKE',
                'confidence': 0.70,
                'final_score': 0.0,
                'reasoning': f'Only {valid_sources} source available, need at least 2 independent sources for confirmation. Currently unsupported.',
                'evidence': {'supporting': supporting, 'contradicting': contradicting, 'neutral': neutral},
                'recommendation': 'Seek additional sources before drawing conclusions. Current data is insufficient for a REAL verdict.',
                'decision_sources': {'fact_check': None, 'source_agreement': None, 'entity_verification': None, 'temporal_analysis': None},
                'decision_signals': {'valid_sources': valid_sources}
            }
        
        # Apply confidence-based classification (Fix 2)
        if weighted_score >= 0.6:
            final_verdict = 'REAL'
            confidence = 0.85
        elif weighted_score <= -0.6:
            final_verdict = 'FAKE'
            confidence = 0.85
        elif weighted_score >= 0.3:
            final_verdict = 'REAL'
            confidence = 0.75
        elif weighted_score <= -0.3:
            final_verdict = 'FAKE'
            confidence = 0.75
        else:
            final_verdict = 'FAKE'
            confidence = 0.70

        # keep weighted scoring object for diagnostics
        decision_signals = {
            'active_signals': active_signals,
            'total_weight': total_weight,
            'weighted_score': weighted_score,
            'valid_sources': valid_sources
        }
        
        # ─────────────────────────────────────────────────────────────
        # CONFIDENCE CHECK
        # ─────────────────────────────────────────────────────────────
        
        if confidence < self.CONFIDENCE_THRESHOLD:
            final_verdict = 'FAKE'
        
        # SAVE pre-confusion decision for logging
        pre_confidence = confidence
        pre_verdict = final_verdict

        # Fallback safe mode removed: reliance on fact-check/news signals only.

        # Enforce >70% confidence when final verdict is REAL/FAKE
        if final_verdict in ('REAL', 'FAKE'):
            confidence = max(confidence, 0.70)
        
        # ─────────────────────────────────────────────────────────────
        # GENERATE FINAL SCORE (-1 to 1)
        # ─────────────────────────────────────────────────────────────
        
        if final_verdict == 'REAL':
            final_score = weighted_score
        elif final_verdict == 'FAKE':
            final_score = -weighted_score
        else:
            final_score = 0.0
        
        # ─────────────────────────────────────────────────────────────
        # REASONING & RECOMMENDATION
        # ─────────────────────────────────────────────────────────────
        
        reasoning = self._generate_reasoning(
            final_verdict,
            confidence,
            supporting,
            contradicting,
            temporal_type,
            ml_pred=ml_pred
        )
        
        recommendation = self._generate_recommendation(
            final_verdict,
            confidence,
            supporting,
            contradicting
        )
        
        return {
            'verdict': final_verdict,
            'confidence': confidence,
            'final_score': final_score,
            'reasoning': reasoning,
            'evidence': {
                'supporting': supporting,
                'contradicting': contradicting,
                'neutral': neutral
            },
            'recommendation': recommendation,
            'decision_sources': {
                'fact_check': None,
                'source_agreement': None,
                'entity_verification': None,
                'temporal_analysis': None,
            },
            'decision_signals': decision_signals
        }
    
    def _generate_reasoning(self, verdict: str, confidence: float, 
                           supporting: List[str], contradicting: List[str], 
                           temporal_type: str, ml_pred: Dict = None) -> str:
        """Generate human-readable reasoning including ML insights"""
        if verdict == 'REAL':
            reason = f"Multiple reliable sources confirm this claim (confidence: {confidence:.0%})"
        elif verdict == 'FAKE' and confidence < 0.75:
            reason = f"Insufficient reliable sources to verify claim (confidence: {confidence:.0%})"
        else:
            reason = f"Verification failed. Treating as FAKE for safety (confidence: {confidence:.0%})"
        
        if supporting:
            reason += f". Supporting evidence: {supporting[0]}"
        if contradicting:
            reason += f". Contradicting evidence: {contradicting[0]}"
        
        # Add ML insight as a secondary supporting/contextual note
        if ml_pred and ml_pred.get('prediction'):
            ml_label = ml_pred.get('prediction')
            ml_conf = ml_pred.get('confidence', 0)
            reason += f". Supplemental AI analysis indicates a {ml_label} pattern (AI confidence: {ml_conf:.0%})."
            
        return reason
    
    def _generate_recommendation(self, verdict: str, confidence: float,
                                supporting: List[str], contradicting: List[str]) -> str:
        """Generate action recommendation"""
        if verdict == 'REAL' and confidence > 0.8:
            return "✅ Likely accurate - safe to share with source attribution"
        elif verdict == 'REAL' and confidence > 0.6:
            return "⚠️ Likely accurate - verify before sharing"
        elif verdict == 'FAKE' and confidence > 0.8:
            return "❌ Proven false - do not share"
        elif verdict == 'FAKE' and confidence > 0.6:
            return "❌ Likely false - do not share without verification"
        else:
            return "❓ Insufficient data - seek additional sources before sharing"

    def classify_claim(self, claim: str) -> str:
        """Classify claim type as TREND, EVENT, or GENERAL."""
        text = (claim or '').strip().lower()
        if not text:
            return 'GENERAL'

        if any(c.isdigit() for c in text) or any(kw in text for kw in ['trend', 'forecast', 'will', 'might', 'could', 'expect', 'likely', 'increasing', 'decreasing']):
            return 'TREND'

        event_keywords = ['yesterday', 'today', 'tomorrow', 'happened', 'occurred', 'announced', 'launched', 'incident', 'conference', 'election', 'crime', 'attack']
        if any(kw in text for kw in event_keywords):
            return 'EVENT'

        return 'GENERAL'

    def _detect_claim_type(self, claim: str) -> str:
        """Backwards-compatible alias for older code."""
        classification = self.classify_claim(claim)
        if classification == 'TREND':
            return 'trend'
        if classification == 'EVENT':
            return 'event'
        return 'general'

    def _ensure_min_confidence(self, verdict: str, confidence: float, min_conf: float = 0.70) -> float:
        """Enforce minimum confidence for REAL/FAKE outputs."""
        if verdict in ('REAL', 'FAKE'):
            return max(confidence, min_conf)
        return confidence

    def _knowledge_model_decision(self, claim: str, analysis_data: Dict) -> Dict:
        """Fallback route for trend/opinion claims to knowledge-oriented logic."""
        # Trends and opinions are inherently difficult to label REAL/FAKE without external sources
        # We default to FAKE for safety, using ML only as a supporting insight
        ml_pred = analysis_data.get('ml_prediction', {})
        ml_label = ml_pred.get('prediction', 'FAKE')
        ml_conf = ml_pred.get('confidence', 0.7)

        return {
            'verdict': 'FAKE',
            'confidence': 0.70,
            'final_score': 0.0,
            'reasoning': f"Informational/Trend claim detected. Supplemental AI analysis suggests a {ml_label} pattern, but no definitive factual source confirmed it.",
            'evidence': {
                'supporting': [],
                'contradicting': [],
                'neutral': [f"AI pattern analysis: {ml_label} ({ml_conf:.0%})"]
            },
            'recommendation': "This claim matches a pattern but lacks primary source verification. Check authoritative specialized outlets.",
            'decision_sources': {
                'fact_check': None,
                'source_agreement': None,
                'entity_verification': None,
                'temporal_analysis': None,
            },
            'ml_insight': {'prediction': ml_label, 'confidence': ml_conf}
        }

    def _api_based_decision(self, claim: str, analysis_data: Dict) -> Dict:
        """API-based decision route for event claims."""
        fact_check = analysis_data.get('fact_check_result', {})
        agreement_score = analysis_data.get('agreement_score', 0.5)
        ml_pred = analysis_data.get('ml_prediction', {})

        # Prioritize fact-check + cross-source agreement for events.
        if fact_check.get('verified') and fact_check.get('confidence', 0) > 0.65:
            return {'verdict': 'REAL', 'confidence': min(fact_check.get('confidence', 0.7), 0.95), 'final_score': 0.75, 'reasoning': 'Event claims backed by fact-check data.', 'evidence': {'supporting': ['Fact-check verified'], 'contradicting': [], 'neutral': []}, 'recommendation': 'Event appears accurate.', 'decision_sources': {'fact_check': 'REAL','source_agreement': None,'entity_verification': None,'temporal_analysis': None}, 'decision_signals': {'valid_sources': 1}}

        if agreement_score > 0.7:
            return {'verdict': 'REAL', 'confidence': 0.70, 'final_score': 0.70, 'reasoning': 'Strong cross-source event agreement.', 'evidence': {'supporting': ['High cross-source agreement'], 'contradicting': [], 'neutral': []}, 'recommendation': 'Likely true event.', 'decision_sources': {'fact_check': None,'source_agreement': 'REAL','entity_verification': None,'temporal_analysis': None}, 'decision_signals': {'valid_sources': 1}}

        # ML is only used for insight, not for overriding the event verdict to REAL/FAKE
        ml_label = ml_pred.get('prediction', 'FAKE')
        ml_conf = ml_pred.get('confidence', 0.7)
        
        return {
            'verdict': 'FAKE',
            'confidence': 0.70,
            'final_score': 0.0,
            'reasoning': f'Insufficient evidence for direct event verification. AI analysis suggests a {ml_label} pattern.',
            'evidence': {'supporting': [], 'contradicting': [], 'neutral': [f"AI insight: {ml_label}"]}, 
            'recommendation': 'Check official sources and multiple feeds.',
            'decision_sources': {'fact_check': None,'source_agreement': None,'entity_verification': None,'temporal_analysis': None}, 
            'decision_signals': {'valid_sources': 0},
            'ml_insight': {'prediction': ml_label, 'confidence': ml_conf}
        }

    def calculate_score(self, newsapi_count: int, wikipedia_count: int, fact_check: Optional[bool]) -> float:
        """Calculate combined normalized score in the 0-1 range (ML removed)."""
        score = 0.0

        # News sources (cap increased to 0.6)
        score += min(newsapi_count * 0.2, 0.6)

        # Wikipedia
        if wikipedia_count > 0:
            score += 0.2

        # Fact-check
        if fact_check == True:
            score += 0.4
        elif fact_check == False:
            score -= 0.4

        return max(0, min(score, 1))  # clamp between 0 and 1

    def final_decision_advanced(self, fact_check: Optional[bool], newsapi_count: int, wikipedia_count: int, final_score: float, ml_score: float) -> str:
        """Advanced safe final decision function with ML safety."""
        no_sources = (newsapi_count == 0 and wikipedia_count == 0)

        # 🔴 1. Fact-check priority
        if fact_check == True:
            return "REAL"
        
        elif fact_check == False:
            return "FAKE"

        # 🔴 2. No sources → FAKE (ML cannot override)
        if no_sources:
            if ml_score >= 0.8:
                return "FAKE"   # still FAKE (safe side)
            return "FAKE"

        # 🟡 3. Score-based decision
        if final_score >= 0.5:
            return "REAL"
        
        else:
            return "FAKE"

    def final_decision(self, fact_check: Optional[bool], newsapi_count: int, wikipedia_count: int, final_score: float, ml_score: float) -> str:
        """Updated priority-based decision (ML ignored)"""
        no_sources = (newsapi_count == 0 and wikipedia_count == 0)

        # 1. Fact-check priority
        if fact_check == True:
            return "REAL"
        
        elif fact_check == False:
            return "FAKE"

        # 2. No sources → FAKE (ML ignored)
        if no_sources:
            return "FAKE"

        # 3. Source-based scoring decision only
        if final_score >= 0.5:
            return "REAL"
        else:
            return "FAKE"


# Singleton
_decision_engine = None

def get_decision_engine() -> MLDecisionEngine:
    """Get singleton instance"""
    global _decision_engine
    if _decision_engine is None:
        _decision_engine = MLDecisionEngine()
    return _decision_engine


def make_decision(claim: str, analysis_data: Dict) -> Dict:
    """Convenience function"""
    return get_decision_engine().make_decision(claim, analysis_data)
