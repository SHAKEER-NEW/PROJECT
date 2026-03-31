"""
utils/fact_check.py
────────────────────────────────────────────────────────────────
Multi-source Fact-Check module for REALIFY AI
Uses only:
  1. Local Knowledge Base     (instant, highest priority)
  2. Google Fact Check API    (authoritative external fact-checkers)
  3. Source Credibility Map   (publisher trust scoring)
  4. Linguistic Heuristic     (fallback — sensational vs credible language)

ENV VARIABLE needed (optional — degrades gracefully if absent):
  GOOGLE_FACTCHECK_API_KEY
  Get it free at: https://developers.google.com/fact-check/tools/api/get-started

Returns unified dict:
  {
    "verdict":    "REAL" | "FAKE" | "MIXED" | "LIKELY REAL" | "UNCERTAIN",
    "fc_score":   int,      # -3 … +3  (replaces old ai_score)
    "claims":     list,     # individual claim results from Google
    "sources":    list,     # publisher names that reviewed the claim
    "summary":    str,      # human-readable one-liner
    "source_cred":int,      # aggregate publisher credibility -2 … +2
  }
────────────────────────────────────────────────────────────────
"""

import os
import requests
from typing import Any

# ── optional: load .env automatically ──
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


# ═══════════════════════════════════════════════════════════════
#  SECTION 1 — LOCAL KNOWLEDGE BASE
#  Format: tuple-of-keywords → True (fact) / False (known lie)
#  All keywords must appear (case-insensitive) in the text.
# ═══════════════════════════════════════════════════════════════

LOCAL_FACTS: dict[tuple, bool] = {

    # ── Tamil Nadu Politics ──────────────────────────────────
    ("mk stalin", "chief minister"):                        True,
    ("mk stalin", "cm", "tamil"):                           True,
    ("stalin", "chief minister", "tamil"):                  True,
    ("m.k. stalin", "tamil"):                               True,
    ("m.k.stalin", "tamil"):                                True,
    ("edappadi", "aiadmk"):                                 True,
    ("edappadi palaniswami", "opposition"):                 True,
    ("dmk", "ruling", "tamil"):                             True,
    ("dmk", "won", "2021"):                                 True,

    # ── Central India Politics ───────────────────────────────
    ("narendra modi", "prime minister"):                    True,
    ("modi", "prime minister", "india"):                    True,
    ("narendra modi", "pm", "india"):                       True,
    ("amit shah", "home minister"):                         True,
    ("amit shah", "home minister", "india"):                True,
    ("rahul gandhi", "congress"):                           True,
    ("rahul gandhi", "leader of opposition"):               True,
    ("yogi adityanath", "chief minister", "uttar"):         True,
    ("yogi", "cm", "uttar pradesh"):                        True,
    ("mamata banerjee", "chief minister", "west bengal"):   True,
    ("mamata", "cm", "west bengal"):                        True,
    ("arvind kejriwal", "delhi"):                           True,
    ("kejriwal", "aam aadmi party"):                        True,
    ("siddaramaiah", "chief minister", "karnataka"):        True,
    ("pinarayi vijayan", "chief minister", "kerala"):       True,
    ("hemant soren", "chief minister", "jharkhand"):        True,

    # ── Indian President / Vice President ────────────────────
    ("droupadi murmu", "president", "india"):               True,
    ("jagdeep dhankhar", "vice president", "india"):        True,

    # ── World Leaders ────────────────────────────────────────
    ("joe biden", "president", "united states"):            True,
    ("donald trump", "president", "united states"):         True,
    ("rishi sunak", "prime minister", "uk"):                True,
    ("emmanuel macron", "president", "france"):             True,
    ("xi jinping", "president", "china"):                   True,
    ("vladimir putin", "president", "russia"):              True,

    # ── Science & Health Facts ───────────────────────────────
    ("covid", "vaccine", "safe"):                           True,
    ("covid-19", "caused by", "virus"):                     True,
    ("earth", "round"):                                     True,
    ("earth", "orbits", "sun"):                             True,
    ("climate change", "real"):                             True,
    ("climate change", "human"):                            True,
    ("moon landing", "1969"):                               True,
    ("apollo 11", "moon"):                                  True,
    ("water", "h2o"):                                       True,

    # ── Known FALSE Claims / Misinformation ─────────────────
    ("5g", "causes", "covid"):                              False,
    ("5g", "spreads", "coronavirus"):                       False,
    ("vaccine", "microchip"):                               False,
    ("vaccine", "contains", "microchip"):                   False,
    ("bill gates", "microchip", "vaccine"):                 False,
    ("earth", "flat"):                                      False,
    ("flat earth",):                                        False,
    ("bleach", "cure", "covid"):                            False,
    ("drinking bleach", "cure"):                            False,
    ("ivermectin", "cure", "covid"):                        False,
    ("moon landing", "fake"):                               False,
    ("moon landing", "hoax"):                               False,
    ("vaccines", "cause", "autism"):                        False,
    ("climate change", "hoax"):                             False,
    ("climate change", "fake"):                             False,
    ("covid", "bioweapon", "china"):                        False,
    ("george soros", "controls"):                           False,
}


def _local_kb_check(text: str) -> dict[str, Any]:
    """Fast keyword-based fact check against the local KB."""
    t = text.lower()
    for keywords, verdict in LOCAL_FACTS.items():
        if all(k in t for k in keywords):
            label = "REAL" if verdict else "FAKE"
            return {
                "verdict":    label,
                "fc_score":   3 if verdict else -3,
                "claims":     [],
                "sources":    ["Local Knowledge Base"],
                "summary": (
                    f"{'✅ Verified fact' if verdict else '❌ Known false claim'} "
                    f"matched in local KB: [{', '.join(keywords)}]"
                ),
                "source_cred": 2,
            }
    return {}


# ═══════════════════════════════════════════════════════════════
#  SECTION 2 — GOOGLE FACT CHECK TOOLS API
# ═══════════════════════════════════════════════════════════════

GOOGLE_FC_URL = "https://factchecktools.googleapis.com/v1alpha1/claims:search"

_TRUE_WORDS  = (
    "true", "correct", "accurate", "real", "verified",
    "mostly true", "confirmed", "supported",
)
_FALSE_WORDS = (
    "false", "fake", "incorrect", "wrong", "lie", "hoax",
    "debunked", "fabricated", "misleading", "pants on fire",
    "mostly false", "no evidence", "inaccurate", "baseless",
)
_MIXED_WORDS = (
    "mixed", "half", "partly", "disputed", "unverified",
    "needs context", "unproven", "misrepresents", "exaggerates",
)


def _normalise_rating(rating: str) -> str:
    r = rating.lower()
    if any(w in r for w in _FALSE_WORDS):
        return "FALSE"
    if any(w in r for w in _TRUE_WORDS):
        return "TRUE"
    if any(w in r for w in _MIXED_WORDS):
        return "MIXED"
    return "UNCERTAIN"


def _google_factcheck(text: str) -> dict[str, Any]:
    """
    Query Google Fact Check Tools API.
    Returns unified result dict or {} on failure / missing API key.
    """
    api_key = os.getenv("GOOGLE_FACTCHECK_API_KEY", "").strip()
    if not api_key:
        return {}

    query = text[:200].strip()

    try:
        resp = requests.get(
            GOOGLE_FC_URL,
            params={"key": api_key, "query": query, "languageCode": "en"},
            timeout=7,
        )
        if resp.status_code != 200:
            print(f"[FactCheck] Google API HTTP {resp.status_code}: {resp.text[:200]}")
            return {}

        data       = resp.json()
        claims_raw = data.get("claims", [])
        if not claims_raw:
            return {}

        true_count  = 0
        false_count = 0
        mixed_count = 0
        claims_out  = []
        sources     = []

        for claim in claims_raw[:6]:
            for review in claim.get("claimReview", []):
                raw_rating = review.get("textualRating", "")
                category   = _normalise_rating(raw_rating)
                pub_name   = review.get("publisher", {}).get("name", "Unknown")
                url        = review.get("url", "")

                sources.append(pub_name)

                if category == "TRUE":
                    true_count += 1
                elif category == "FALSE":
                    false_count += 1
                else:
                    mixed_count += 1

                claims_out.append({
                    "claim_text": claim.get("text", ""),
                    "rating":     raw_rating,
                    "category":   category,
                    "publisher":  pub_name,
                    "url":        url,
                })

        total       = true_count + false_count + mixed_count or 1
        false_ratio = false_count / total
        true_ratio  = true_count  / total
        mixed_ratio = mixed_count / total

        # ── Determine verdict ──
        if false_ratio >= 0.6:
            verdict  = "FAKE"
            fc_score = -3
        elif false_ratio >= 0.4:
            verdict  = "MIXED"
            fc_score = -1
        elif true_ratio >= 0.6:
            verdict  = "REAL"
            fc_score = 3
        elif true_ratio >= 0.4:
            verdict  = "LIKELY REAL"
            fc_score = 2
        elif mixed_ratio >= 0.5:
            verdict  = "MIXED"
            fc_score = 0
        else:
            verdict  = "UNCERTAIN"
            fc_score = 1 if true_count >= false_count else -1

        unique_sources = list(set(sources))
        summary = (
            f"Google Fact Check → {true_count} verified true, "
            f"{false_count} debunked, {mixed_count} mixed "
            f"across {len(claims_out)} claim(s) "
            f"from: {', '.join(unique_sources[:3])}."
        )

        return {
            "verdict":  verdict,
            "fc_score": fc_score,
            "claims":   claims_out,
            "sources":  unique_sources,
            "summary":  summary,
        }

    except requests.exceptions.Timeout:
        print("[FactCheck] Google API timed out.")
        return {}
    except Exception as e:
        print(f"[FactCheck] Google API error: {e}")
        return {}


# ═══════════════════════════════════════════════════════════════
#  SECTION 3 — SOURCE CREDIBILITY MAP
# ═══════════════════════════════════════════════════════════════
# +2 = highly trusted fact-checkers / established outlets
# +1 = generally reliable
#  0 = neutral / unknown
# -1 = questionable reliability
# -2 = known misinformation sources

SOURCE_CREDIBILITY: dict[str, int] = {
    # ── International trusted ──────────────
    "reuters":           2,
    "associated press":  2,
    "ap news":           2,
    "bbc":               2,
    "bbc news":          2,
    "the guardian":      2,
    "new york times":    2,
    "washington post":   2,
    "snopes":            2,
    "factcheck.org":     2,
    "politifact":        2,
    "full fact":         2,
    "afp":               2,
    "afp fact check":    2,
    "lead stories":      2,

    # ── Indian trusted ─────────────────────
    "the hindu":         2,
    "hindustan times":   2,
    "ndtv":              2,
    "pti":               2,
    "alt news":          2,
    "altnews":           2,
    "boom live":         2,
    "boomlive":          2,
    "factly":            2,
    "vishvas news":      2,
    "india today":       1,
    "the wire":          1,
    "scroll":            1,
    "the print":         1,
    "quint":             1,

    # ── Neutral / mixed ────────────────────
    "times of india":    1,
    "zee news":          0,
    "republic":          0,
    "republic world":    0,
    "india tv":          0,
    "aaj tak":           0,

    # ── Questionable ───────────────────────
    "postcard news":    -1,
    "opindia":          -1,
    "sudarshan news":   -1,
}


def _source_credibility_score(sources: list[str]) -> int:
    """Return averaged credibility score from a list of publisher names, clamped to [-2, +2]."""
    total   = 0
    matched = 0
    for src in sources:
        src_lower = src.lower()
        for key, val in SOURCE_CREDIBILITY.items():
            if key in src_lower:
                total   += val
                matched += 1
                break
    if matched == 0:
        return 0
    avg = total / matched
    return int(max(min(round(avg), 2), -2))


# ═══════════════════════════════════════════════════════════════
#  SECTION 4 — LINGUISTIC HEURISTIC  (fallback only)
# ═══════════════════════════════════════════════════════════════

SENSATIONAL_WORDS = [
    "shocking", "breaking", "urgent", "alert", "exposed", "secret",
    "miracle", "cure", "guaranteed", "100%", "they don't want",
    "doctors hate", "no side effects", "instantly",
    "you won't believe", "share before deleted", "forward this",
    "viral truth", "what they're hiding", "banned video",
]

CREDIBLE_MARKERS = [
    "according to", "study shows", "research indicates", "data suggests",
    "official statement", "government confirms", "who says", "cdc says",
    "published in", "peer reviewed", "scientists say", "experts say",
    "report says", "survey found", "statistics show", "evidence suggests",
]


def _linguistic_score(text: str) -> int:
    t          = text.lower()
    red_flags  = sum(1 for w in SENSATIONAL_WORDS if w in t)
    credible   = sum(1 for w in CREDIBLE_MARKERS  if w in t)
    return max(min(min(credible, 2) - min(red_flags, 2), 2), -2)


def _linguistic_verdict(score: int) -> dict[str, Any]:
    """Wrap a raw linguistic score into the standard result dict."""
    mapping = {
         2: ("REAL",        2,  "Credible language — multiple authoritative references found."),
         1: ("LIKELY REAL", 1,  "Moderate credible language detected."),
         0: ("UNCERTAIN",   0,  "Neutral language — no strong signals either way."),
        -1: ("MIXED",      -1,  "Some sensational language detected — treat with caution."),
        -2: ("FAKE",       -2,  "High sensational / clickbait language — likely misinformation."),
    }
    verdict, fc_score, summary = mapping.get(score, ("UNCERTAIN", 0, "No clear signals."))
    return {
        "verdict":    verdict,
        "fc_score":   fc_score,
        "claims":     [],
        "sources":    ["Linguistic Analysis"],
        "summary":    summary,
        "source_cred": 0,
    }


# ═══════════════════════════════════════════════════════════════
#  SECTION 5 — MAIN PUBLIC FUNCTION
# ═══════════════════════════════════════════════════════════════

def get_factcheck_verdict(text: str) -> dict[str, Any]:
    """
    Master function — runs all checks in priority order.

    Priority:
      1. Local KB          → instant, highest confidence, returns immediately
      2. Google Fact Check → authoritative; if decisive, returns immediately
                             if uncertain, blends with linguistic score
      3. Linguistic        → pure fallback heuristic when no API key / no results

    Return schema:
      {
        "verdict":    str,   # REAL | FAKE | MIXED | LIKELY REAL | UNCERTAIN
        "fc_score":   int,   # -3 … +3
        "claims":     list,
        "sources":    list,
        "summary":    str,
        "source_cred":int,   # publisher credibility -2 … +2
      }
    """

    # ── 1. Local KB ───────────────────────────────────────────
    local = _local_kb_check(text)
    if local:
        return local

    # ── 2. Google Fact Check ──────────────────────────────────
    google = _google_factcheck(text)
    if google:
        cred = _source_credibility_score(google.get("sources", []))
        google["source_cred"] = cred

        # Source credibility nudges the score (±1 max)
        nudge = 1 if cred >= 1 else (-1 if cred <= -1 else 0)
        google["fc_score"] = max(min(google["fc_score"] + nudge, 3), -3)

        # Decisive verdict → return immediately
        if google.get("verdict") not in ("UNCERTAIN", ""):
            return google

        # Uncertain from Google → blend with linguistic
        ling  = _linguistic_score(text)
        combo = google["fc_score"] + ling

        if combo >= 2:
            google["verdict"] = "REAL"
        elif combo == 1:
            google["verdict"] = "LIKELY REAL"
        elif combo == 0:
            google["verdict"] = "UNCERTAIN"
        elif combo == -1:
            google["verdict"] = "MIXED"
        else:
            google["verdict"] = "FAKE"

        google["fc_score"]  = max(min(combo, 3), -3)
        google["summary"]  += f" | Linguistic signal: {ling:+d}"
        return google

    # ── 3. Linguistic fallback ────────────────────────────────
    ling  = _linguistic_score(text)
    return _linguistic_verdict(ling)