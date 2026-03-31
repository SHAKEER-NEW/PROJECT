import json
import requests
from typing import Dict, List, Optional, Tuple


class FactCheckAPI:
    """
    Google Fact Check Tools API integration for news verification.
    Uses the Google Fact Check Tools API to verify claims against known fact checks.
    """

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://factchecktools.googleapis.com/v1alpha1/claims:search"

    def search_fact_checks(self, query: str, language_code: str = "en") -> Dict:
        """
        Search for fact checks related to the given query.

        Args:
            query (str): The claim or text to fact check
            language_code (str): Language code (default: 'en')

        Returns:
            dict: Fact check results with claims, ratings, and sources
        """
        try:
            params = {
                'query': query,
                'key': self.api_key,
                'languageCode': language_code
            }

            response = requests.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()
            return self._process_fact_check_results(data)

        except requests.exceptions.RequestException as e:
            print(f"Fact Check API Error: {e}")
            return {"error": str(e), "verified": False, "confidence": 0, "claims": []}
        except Exception as e:
            print(f"Fact Check Processing Error: {e}")
            return {"error": str(e), "verified": False, "confidence": 0, "claims": []}

    def _process_fact_check_results(self, data: Dict) -> Dict:
        """
        Process the raw API response into a structured format.

        Args:
            data (dict): Raw API response

        Returns:
            dict: Processed fact check results
        """
        claims = data.get('claims', [])
        processed_claims = []

        if not claims:
            return {
                # No matching fact-checks found does NOT mean the claim is verified.
                # Treat it as "unverified/unknown" so downstream scoring stays neutral.
                "verified": False,
                "confidence": 0,
                "claims": [],
                "message": "No fact checks found for this query - claim is unverified but not contradicted"
            }

        # Process each claim
        for claim in claims:
            claim_info = {
                "text": claim.get("text", ""),
                "claimant": claim.get("claimant", ""),
                "claim_date": claim.get("claimDate", ""),
                "claim_review": []
            }

            # Process claim reviews
            claim_reviews = claim.get("claimReview", [])
            if isinstance(claim_reviews, list):
                for review in claim_reviews:
                    review_info = {
                        "publisher": review.get("publisher", {}).get("name", ""),
                        "url": review.get("url", ""),
                        "title": review.get("title", ""),
                        "review_date": review.get("reviewDate", ""),
                        "textual_rating": review.get("textualRating", ""),
                        "language_code": review.get("languageCode", "")
                    }
                    claim_info["claim_review"].append(review_info)

            processed_claims.append(claim_info)

        # Determine overall verification status
        verification_result = self._determine_verification_status(processed_claims)

        return {
            "verified": verification_result["verified"],
            "confidence": verification_result["confidence"],
            "claims": processed_claims,
            "total_claims": len(processed_claims)
        }

    def _determine_verification_status(self, claims: List[Dict]) -> Dict:
        """
        Determine overall verification status based on claim reviews.

        Args:
            claims (list): List of processed claims

        Returns:
            dict: Verification status and confidence
        """
        if not claims:
            return {"verified": False, "confidence": 0}

        # Rating mapping for confidence calculation
        rating_weights = {
            "true": 1.0,
            "mostly true": 0.8,
            "half true": 0.5,
            "mostly false": -0.8,
            "false": -1.0,
            "pants on fire": -1.0,
            "correct": 1.0,
            "incorrect": -1.0,
            "misleading": -0.5,
            "unproven": 0.0,
            "scam": -1.0
        }

        total_score = 0
        total_reviews = 0

        for claim in claims:
            for review in claim.get("claim_review", []):
                rating = review.get("textual_rating", "").lower()
                weight = rating_weights.get(rating, 0.0)
                total_score += weight
                total_reviews += 1

        if total_reviews == 0:
            return {"verified": False, "confidence": 0}

        # Calculate average confidence
        avg_score = total_score / total_reviews
        confidence = abs(avg_score) * 100  # Convert to percentage

        # Determine if verified (more true than false claims)
        verified = avg_score > 0.1  # Slightly positive bias for verification

        return {
            "verified": verified,
            "confidence": min(int(confidence), 95)  # Cap at 95%
        }

    def get_fact_check_score(self, text: str) -> Tuple[bool, int, List[Dict]]:
        """
        Get fact check verification score for the given text.

        Returns:
            tuple: (is_verified, confidence_score, claims_list)
        """
        results = self.search_fact_checks(text)

        if results.get("error"):
            return False, 0, []

        verified = results.get("verified", False)
        confidence = results.get("confidence", 0)
        claims = results.get("claims", [])

        return verified, confidence, claims


# Global instance (will be initialized with API key)
fact_check_api = None

def init_fact_check_api(api_key: str):
    """Initialize the global fact check API instance."""
    global fact_check_api
    fact_check_api = FactCheckAPI(api_key)

def check_facts(text: str) -> Tuple[bool, int, List[Dict]]:
    """
    Check facts using the initialized API.

    Returns:
        tuple: (is_verified, confidence_score, claims_list)
    """
    if fact_check_api is None:
        return False, 0, []

    return fact_check_api.get_fact_check_score(text)