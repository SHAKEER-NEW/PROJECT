"""
Named Entity Extraction & Verification
Layer 6: Extract and verify key entities (persons, places, events)
"""

import re
from typing import Dict, List, Tuple, Set
import logging

logger = logging.getLogger(__name__)


class EntityExtractor:
    """
    Extract named entities (persons, places, events, organizations)
    from text and verify their authenticity
    """
    
    # Known Indian Politicians
    KNOWN_POLITICIANS = {
        ('stalin', 'tamil nadu', 'chief minister'),
        ('mk stalin', 'tamil nadu'),
        ('modi', 'prime minister', 'india'),
        ('narendra modi', 'india'),
        ('yogi', 'uttar pradesh', 'chief minister'),
        ('adityanath', 'uttar pradesh'),
        ('mamata', 'west bengal'),
        ('kejriwal', 'delhi'),
        ('ashok gehlot', 'rajasthan'),
        ('manohar lal', 'haryana'),
    }
    
    # Known Indian Places
    KNOWN_PLACES = {
        'tamil nadu', 'maharashtra', 'delhi', 'karnataka',
        'uttar pradesh', 'west bengal', 'rajasthan', 'haryana',
        'kerala', 'telangana', 'andhra pradesh', 'bihar',
        'chennai', 'mumbai', 'delhi', 'bangalore', 'hyderabad',
        'kolkata', 'pune', 'ahmedabad', 'jaipur',
        'india', 'new delhi', 'tiruvarur', 'cuddalore',
    }
    
    # Known Organizations
    KNOWN_ORGANIZATIONS = {
        'dmk', 'admk', 'bjp', 'congress', 'aiadmk',
        'tvk', 'ncm',  # Tamil parties
        'upa', 'nda',  # Alliances
        'lok sabha', 'rajya sabha', 'parliament',
    }
    
    def __init__(self):
        self.entity_cache = {}
    
    def extract_entities(self, text: str) -> Dict[str, List]:
        """
        Extract named entities from text
        
        Returns:
            {
                'persons': [{'name': str, 'verified': bool, 'matches': int}],
                'places': [{'name': str, 'verified': bool}],
                'organizations': [{'name': str, 'verified': bool}],
                'dates': [str],
                'numbers': [str]
            }
        """
        text_lower = text.lower()
        
        # Extract persons (capital letters pattern)
        persons = self._extract_persons(text_lower)
        
        # Extract places
        places = self._extract_places(text_lower)
        
        # Extract organizations
        organizations = self._extract_organizations(text_lower)
        
        # Extract dates (DD/MM/YYYY or Month Year patterns)
        dates = self._extract_dates(text)
        
        # Extract numbers (percentages, measurements)
        numbers = self._extract_numbers(text)
        
        return {
            'persons': persons,
            'places': places,
            'organizations': organizations,
            'dates': dates,
            'numbers': numbers,
            'total_entities': len(persons) + len(places) + len(organizations)
        }
    
    def _extract_persons(self, text: str) -> List[Dict]:
        """Extract person names"""
        persons = []
        
        # Check against known politicians
        for name_tuple in self.KNOWN_POLITICIANS:
            # Try full name
            full_name = ' '.join(name_tuple[:1])
            if full_name in text:
                persons.append({
                    'name': full_name,
                    'verified': True,
                    'matches': text.count(full_name),
                    'type': 'known_politician'
                })
        
        # Pattern for capitalized names (Xyz Abc)
        name_pattern = r'\b([A-Z][a-z]+\s+[A-Z][a-z]+)\b'
        matches = re.findall(name_pattern, text)
        
        for name in set(matches):
            if name not in [p['name'] for p in persons]:
                # Check if it's a known entity
                is_verified = name.lower() in ' '.join(self.KNOWN_POLITICIANS)
                persons.append({
                    'name': name,
                    'verified': is_verified,
                    'matches': text.count(name),
                    'type': 'potential_person'
                })
        
        return persons
    
    def _extract_places(self, text: str) -> List[Dict]:
        """Extract place names"""
        places = []
        
        for place in self.KNOWN_PLACES:
            if place in text:
                places.append({
                    'name': place.title(),
                    'verified': True,
                    'matches': text.count(place)
                })
        
        return places
    
    def _extract_organizations(self, text: str) -> List[Dict]:
        """Extract organization names"""
        organizations = []
        
        for org in self.KNOWN_ORGANIZATIONS:
            if org in text:
                organizations.append({
                    'name': org.upper(),
                    'verified': True,
                    'matches': text.count(org)
                })
        
        return organizations
    
    def _extract_dates(self, text: str) -> List[str]:
        """Extract date patterns"""
        dates = []
        
        # DD/MM/YYYY or DD-MM-YYYY
        date_pattern = r'\d{1,2}[-/]\d{1,2}[-/]\d{4}'
        dates.extend(re.findall(date_pattern, text))
        
        # Month Year pattern (Jan 2024, January 2024)
        month_pattern = r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}'
        dates.extend(re.findall(month_pattern, text, re.IGNORECASE))
        
        return list(set(dates))
    
    def _extract_numbers(self, text: str) -> List[str]:
        """Extract significant numbers"""
        numbers = []
        
        # Percentages
        percentages = re.findall(r'(\d+(?:\.\d+)?)\s*%', text)
        numbers.extend([f"{p}%" for p in percentages])
        
        # Large numbers (1000+)
        large_nums = re.findall(r'(?<!\d)\d{4,}(?!\d)', text)
        numbers.extend(large_nums)
        
        return list(set(numbers))
    
    def verify_entity_coherence(self, entities: Dict) -> Dict:
        """
        Check if extracted entities form coherent claims
        E.g., Political figure + Place + Position should verify together
        """
        persons = entities.get('persons', [])
        places = entities.get('places', [])
        organizations = entities.get('organizations', [])
        dates = entities.get('dates', [])
        
        # Check for known combinations
        verified_claims = []
        
        for person in persons:
            for org in organizations:
                for place in places:
                    # Check if this person-org-place combo is known
                    combo_str = f"{person['name'].lower()} {org.lower()} {place.lower()}"
                    is_verified = any(
                        all(entity in combo_str for entity in combo)
                        for combo in self.KNOWN_POLITICIANS
                    )
                    if is_verified:
                        verified_claims.append({
                            'claim': f"{person['name']} in {org.upper()} ({place})",
                            'verified': True,
                            'confidence': 0.95
                        })
        
        return {
            'verified_claims': verified_claims,
            'entity_coherence_score': len(verified_claims) / max(len(persons) * len(organizations), 1),
            'dates_found': len(dates),
            'specific_details': len(persons) + len(places) + len(organizations) > 0
        }


# Singleton
_extractor = None

def get_extractor() -> EntityExtractor:
    """Get singleton instance"""
    global _extractor
    if _extractor is None:
        _extractor = EntityExtractor()
    return _extractor


def extract_entities(text: str) -> Dict:
    """Convenience function"""
    return get_extractor().extract_entities(text)


def verify_entities(text: str) -> Dict:
    """Extract and verify entities"""
    entities = extract_entities(text)
    coherence = get_extractor().verify_entity_coherence(entities)
    return {**entities, 'coherence': coherence}
