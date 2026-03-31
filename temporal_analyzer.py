"""
Layer 5: Temporal Analysis
Analyze timing of claims - old news, breaking news, future predictions, etc.
"""

import re
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)


class TemporalAnalyzer:
    """
    Analyzes temporal characteristics of news claims
    Detects: old news reshared, breaking news, future predictions
    """
    
    def __init__(self):
        self.current_year = datetime.now().year
        self.current_date = datetime.now()
    
    def analyze_temporal_context(self, text: str) -> Dict:
        """
        Analyze the temporal aspect of a claim
        
        Returns:
            {
                'temporal_type': 'breaking' | 'recent' | 'old' | 'historical' | 'future' | 'unknown',
                'date_specificity': float (0-1),
                'dates_found': [str],
                'risk_score': float,
                'reasoning': str
            }
        """
        text_lower = text.lower()
        
        # Extract dates
        dates = self._extract_and_parse_dates(text)
        
        # Detect temporal keywords
        temporal_type, confidence = self._detect_temporal_type(text_lower, dates)
        
        # Calculate specificity (more dates = more specific)
        date_specificity = min(len(dates) / 3.0, 1.0)
        
        # Risk assessment
        risk_score = self._calculate_temporal_risk(temporal_type, dates, text_lower)
        
        # Reasoning
        reasoning = self._generate_reasoning(temporal_type, dates, risk_score)
        
        return {
            'temporal_type': temporal_type,
            'confidence': confidence,
            'date_specificity': date_specificity,
            'dates_found': dates,
            'risk_score': risk_score,
            'reasoning': reasoning,
            'old_news_probability': self._calculate_old_news_probability(temporal_type, dates),
        }
    
    def _extract_and_parse_dates(self, text: str) -> List[Dict]:
        """
        Extract and parse dates from text
        
        Returns list of parsed dates with context
        """
        dates = []
        
        # Pattern: DD/MM/YYYY or DD-MM-YYYY
        date_pattern = r'(\d{1,2})[-/](\d{1,2})[-/](\d{4})'
        matches = re.finditer(date_pattern, text)
        for match in matches:
            try:
                day, month, year = int(match.group(1)), int(match.group(2)), int(match.group(3))
                date_obj = datetime(year, month, day)
                dates.append({
                    'date': date_obj,
                    'formatted': match.group(0),
                    'age_days': (datetime.now() - date_obj).days,
                    'type': 'specific'
                })
            except ValueError:
                continue
        
        # Pattern: Month Year (January 2024, Jan 2024)
        month_year_pattern = r'(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{4})'
        matches = re.finditer(month_year_pattern, text, re.IGNORECASE)
        for match in matches:
            try:
                month_str = match.group(1)
                year = int(match.group(2))
                month_map = {
                    'january': 1, 'jan': 1, 'february': 2, 'feb': 2,
                    'march': 3, 'mar': 3, 'april': 4, 'apr': 4,
                    'may': 5, 'june': 6, 'jun': 6, 'july': 7, 'jul': 7,
                    'august': 8, 'aug': 8, 'september': 9, 'sep': 9,
                    'october': 10, 'oct': 10, 'november': 11, 'nov': 11,
                    'december': 12, 'dec': 12
                }
                month = month_map.get(month_str.lower(), 1)
                date_obj = datetime(year, month, 1)
                dates.append({
                    'date': date_obj,
                    'formatted': match.group(0),
                    'age_days': (datetime.now() - date_obj).days,
                    'type': 'month_year'
                })
            except (ValueError, KeyError):
                continue
        
        # Pattern: Year only (2024, 2023)
        year_pattern = r'\b(19\d{2}|20\d{2})\b'
        matches = re.finditer(year_pattern, text)
        for match in matches:
            try:
                year = int(match.group(1))
                date_obj = datetime(year, 1, 1)
                dates.append({
                    'date': date_obj,
                    'formatted': match.group(0),
                    'age_days': (datetime.now() - date_obj).days,
                    'type': 'year_only'
                })
            except ValueError:
                continue
        
        # Remove duplicates
        seen = set()
        unique_dates = []
        for d in dates:
            key = d['formatted']
            if key not in seen:
                seen.add(key)
                unique_dates.append(d)
        
        return unique_dates
    
    def _detect_temporal_type(self, text: str, dates: List[Dict]) -> Tuple[str, float]:
        """
        Detect the temporal classification of the claim
        """
        # Breaking/Recent news keywords
        breaking_keywords = ['breaking', 'latest', 'just now', 'today', 'yesterday', 
                            'urgent', 'just in', 'alert', 'live updates']
        
        # Old/Historical keywords
        old_keywords = ['back in', 'years ago', 'decade ago', 'previously', 
                       'historically', 'in the past', 'long ago', 'a few years back']
        
        # Future keywords
        future_keywords = ['will happen', 'expected', 'upcoming', 'tomorrow',
                          'next week', 'coming soon', 'predictions', 'forecast']
        
        # Count keyword matches
        breaking_count = sum(1 for kw in breaking_keywords if kw in text)
        old_count = sum(1 for kw in old_keywords if kw in text)
        future_count = sum(1 for kw in future_keywords if kw in text)
        
        # Analyze dates
        temporal_type = 'unknown'
        confidence = 0.5
        
        if dates:
            # Get most recent date
            most_recent = max(dates, key=lambda x: x['date'])
            age_days = most_recent['age_days']
            
            if age_days < 0:  # Future date
                temporal_type = 'future'
                confidence = 0.9
            elif age_days < 1:  # Today/Yesterday
                temporal_type = 'breaking'
                confidence = 0.95
            elif age_days < 7:  # Last week
                temporal_type = 'recent'
                confidence = 0.9
            elif age_days < 30:  # Last month
                temporal_type = 'recent'
                confidence = 0.85
            elif age_days < 365:  # Last year
                temporal_type = 'old'
                confidence = 0.8
            else:  # Older
                temporal_type = 'historical'
                confidence = 0.85
        else:
            # Use keyword analysis
            if breaking_count > old_count and breaking_count > future_count:
                temporal_type = 'breaking'
                confidence = 0.6
            elif old_count > breaking_count and old_count > future_count:
                temporal_type = 'old'
                confidence = 0.6
            elif future_count > breaking_count and future_count > old_count:
                temporal_type = 'future'
                confidence = 0.6
            else:
                temporal_type = 'unknown'
                confidence = 0.3
        
        return temporal_type, confidence
    
    def _calculate_temporal_risk(self, temporal_type: str, dates: List[Dict], text: str) -> float:
        """
        Calculate risk score based on temporal characteristics
        Risk = likelihood of being old news reshared
        """
        risk = 0.5  # Baseline
        
        if temporal_type == 'breaking':
            # Breaking news can spread quickly (TRUE or FALSE)
            # But breaking news from unknown sources = risky
            risk = 0.5
        elif temporal_type == 'recent':
            risk = 0.4  # Recent claims are generally safer
        elif temporal_type == 'old':
            risk = 0.7  # Old news being reshared is risky
        elif temporal_type == 'historical':
            risk = 0.8  # Historical events shouldn't be presented as breaking
        elif temporal_type == 'future':
            risk = 0.9  # Predictions are often fake
        
        # Reduce risk if source provides specific dates
        if dates and len(dates) > 1:
            risk -= 0.1
        
        # Increase risk for vague temporal references
        if re.search(r'\b(allegedly|reportedly|supposedly|claims|unconfirmed)\b', text, re.I):
            risk += 0.1
        
        return min(max(risk, 0.0), 1.0)
    
    def _calculate_old_news_probability(self, temporal_type: str, dates: List[Dict]) -> float:
        """
        Probability that this is old news being reshared
        """
        if temporal_type == 'old' or temporal_type == 'historical':
            return 0.8
        elif temporal_type == 'breaking' and not dates:
            # Claims "breaking" with no dates = suspicious
            return 0.6
        elif temporal_type == 'future':
            return 0.0
        else:
            return 0.2
    
    def _generate_reasoning(self, temporal_type: str, dates: List[Dict], risk_score: float) -> str:
        """Generate human-readable explanation"""
        if not dates:
            if temporal_type == 'breaking':
                return "Claim uses 'breaking news' language but lacks specific dates - may be reshared content"
            elif temporal_type == 'old':
                return "Claim references older events - verify if being presented as recent"
            elif temporal_type == 'future':
                return "Contains predictions or future-oriented claims - require verification"
            else:
                return "No specific dates found - temporal context unclear"
        else:
            date_str = dates[-1]['formatted']
            age = dates[-1]['age_days']
            
            if age < 1:
                return f"Recent claim from {date_str} - high-priority verification needed"
            elif age < 30:
                return f"Recent event from {date_str} - verify for accuracy"
            elif age < 365:
                return f"Event from {date_str} ({age} days ago) - check if being reshared as new"
            else:
                return f"Historical event from {date_str} - unusual to present as breaking news"


# Singleton
_analyzer = None

def get_temporal_analyzer() -> TemporalAnalyzer:
    """Get singleton instance"""
    global _analyzer
    if _analyzer is None:
        _analyzer = TemporalAnalyzer()
    return _analyzer


def analyze_temporal(text: str) -> Dict:
    """Convenience function"""
    return get_temporal_analyzer().analyze_temporal_context(text)
