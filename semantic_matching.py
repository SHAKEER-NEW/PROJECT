import os
import pickle
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
import logging
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)

# Load project vectorizer
VECTORIZER_PATHS = ["model/vectorizer.pkl", "vectorizer.pkl"]
vectorizer = None

for path in VECTORIZER_PATHS:
    if os.path.exists(path):
        try:
            with open(path, "rb") as f:
                vectorizer = pickle.load(f)
            logger.info(f"Loaded vectorizer from {path} for semantic matching")
            break
        except Exception as e:
            logger.error(f"Failed to load vectorizer for semantic matching: {e}")
            continue

def compute_vector_similarity(text1: str, text2: str) -> float:
    """Compute cosine similarity using the ML vectorizer."""
    if not vectorizer:
        return 0.0
    try:
        vec1 = vectorizer.transform([text1])
        vec2 = vectorizer.transform([text2])
        # Returns [1, 1] array, so take index [0, 0]
        return float(cosine_similarity(vec1, vec2)[0][0])
    except Exception as e:
        logger.debug(f"Vector similarity error: {e}")
        return 0.0


def compute_semantic_similarity(text1: str, text2: str) -> float:
    """Compute semantic similarity using hybrid Vector + String methods."""
    if not text1 or not text2:
        return 0.0

    t1 = text1.strip().lower()
    t2 = text2.strip().lower()

    # 1. Vector similarity (Strong Semantic Match)
    v_sim = compute_vector_similarity(t1, t2) if vectorizer else 0.0

    # 2. String ratio from SequenceMatcher (Character Match)
    ratio = SequenceMatcher(None, t1, t2).ratio()

    # 3. Token-based overlap (Keyword Match)
    words1 = set(t1.split())
    words2 = set(t2.split())
    overlap = len(words1 & words2) / len(words1 | words2) if words1 and words2 else 0.0

    # Strong Hybrid Score (Prioritize Vector)
    if vectorizer and v_sim > 0:
        score = (v_sim * 0.7) + (ratio * 0.15) + (overlap * 0.15)
    else:
        score = (ratio * 0.6) + (overlap * 0.4)

    return min(max(score, 0.0), 1.0)


def compute_semantic_score(claim: str, candidates: List[str]) -> float:
    """Return mean similarity to candidate texts."""
    if not candidates:
        return 0.0

    scores = [compute_semantic_similarity(claim, c) for c in candidates if c]
    if not scores:
        return 0.0
    return sum(scores) / len(scores)
