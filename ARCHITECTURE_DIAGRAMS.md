# 🏗️ System Architecture & Weighted Priority Diagrams

## System Architecture Overview

```
┌──────────────────────────────────────────────────────────────────────────┐
│                          REALIFY AI - Fake News Detector                 │
│                          (With Wikipedia Integration)                    │
└──────────────────────────────────────────────────────────────────────────┘

                          ┌─── Frontend LAYERS ───┐
                          │   Streamlit Interface  │
                          │   - Text Input Area    │
                          │   - Analysis Button    │
                          │   - Results Display    │
                          └───────────────────────┘
                                    │
                                    ▼
                          ┌─── APPLICATION LAYER ───┐
                          │     app.py              │
                          │   - Session Management  │
                          │   - Language Detection  │
                          │   - Analysis Pipeline   │
                          │   - Results Formatting  │
                          └─────────────────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
                    ▼                               ▼
        ┌─────────────────────────┐     ┌─────────────────────────┐
        │  TRADITIONAL ANALYSIS   │     │   NEW WIKIPEDIA LAYER   │
        │  (Existing Sources)     │     │   (Added Integration)   │
        │                         │     │                         │
        │  1. Fact Check API      │     │  📖 Wikipedia API       │
        │  2. Groq AI (Llama)     │     │  ├─ Search Module       │
        │  3. ML Model            │     │  ├─ Verify Function     │
        │  4. NewsAPI             │     │  └─ Scoring Method      │
        └─────────────────────────┘     └─────────────────────────┘
                    │                               │
                    └───────────────┬───────────────┘
                                    │
                    ┌───────────────▼───────────────┐
                    │                               │
                    │  SCORING LAYER ⭐ NEW         │
                    │  ─────────────────────────    │
                    │  WeightedScorer Class         │
                    │                               │
                    │  ┌─ Normalization Layer       │
                    │  │  Convert all scores to     │
                    │  │  -1 to +1 range            │
                    │  │                            │
                    │  ├─ Fast Check: -1 to +1      │
                    │  ├─ Wikipedia: -1 to +1       │
                    │  ├─ Groq AI: -1 to +1         │
                    │  ├─ NewsAPI: -1 to +1         │
                    │  └─ ML Model: -1 to +1        │
                    │                               │
                    │  ┌─ Priority Weighting        │
                    │  │  Apply weights:            │
                    │  │  • 30% Fast Check          │
                    │  │  • 25% Wikipedia           │
                    │  │  • 20% Groq                │
                    │  │  • 15% NewsAPI             │
                    │  │  • 10% ML                  │
                    │  │                            │
                    │  ├─ Weighted Combination      │
                    │  │  Final Score = SUM of      │
                    │  │  (score × weight)          │
                    │  │                            │
                    │  └─ Verdict Mapping           │
                    │     -1 to +1 → FAKE to REAL   │
                    │                               │
                    └───────────────┬───────────────┘
                                    │
                    ┌───────────────▼───────────────┐
                    │    RESULTS LAYER              │
                    │   ─────────────────────────   │
                    │                               │
                    │  ✅ Final Verdict             │
                    │  ✅ Confidence Score (80-95%) │
                    │  ✅ Weighted Breakdown Table  │
                    │  ✅ Wikipedia Articles        │
                    │  ✅ Component Explanations    │
                    │  ✅ Visual Displays           │
                    │                               │
                    └───────────────┬───────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Streamlit UI Renders Results │
                    │  - Badges with Colors         │
                    │  - Breakdown Tables           │
                    │  - Wikipedia Results Cards    │
                    │  - Confidence Meters          │
                    └───────────────────────────────┘
```

---

## Data Flow Diagram

```
USER ENTERS CLAIM
       │
       ▼
"The Earth is flat"
       │
       ├─────────────────────────────────────────┐
       │                                         │
       ▼                                         ▼
   [Hash Check]                          [Language Detection]
   Cached?                               Detect Language
   ├─ YES → Reuse Results                │
   └─ NO  → Continue                     ▼
                                    Is Non-English?
                                    ├─ YES → Boost AI
                                    └─ NO  → Continue
       │
       ├─────────────────────────────────────────────────┐
       │                                                 │
       ▼                                                 ▼
   [PARALLEL API CALLS]                              [Analyze Claims]
   ─────────────────────                             ───────────────
   1. Fact Check API                                 Local knowledge
      └─ Check if debunked                          base verification
      
   2. Groq AI (Llama-3.1)
      └─ Return verdict
      
   3. ML Model
      └─ Binary prediction
      
   4. NewsAPI
      └─ Find articles
      
   5. Wikipedia ⭐
      └─ Verify claim
       │
       └─────────────┬───────────────────┬──────────┬──────────┬───────┘
                     │                   │          │          │
                     ▼                   ▼          ▼          ▼       ▼
               [Score Results]    [Normalize]  [Weight]  [Combine]  [Verdict]
               ───────────────    ──────────   ────────  ─────────   ───────
               Each source        Convert to   Apply     Sum all     Map to
               returns raw        -1 to +1     30%,25%,  weighted    verdict
               scores             range        20%,15%,  components  level
                                              10%
                                  ├─ FC: 0.8   ├─ 0.24   ├─ Final:
                                  ├─ Wiki: 0.9 ├─ 0.225  │ +0.865
                                  ├─ Groq: 1.0 ├─ 0.2    │
                                  ├─ News: 0.7 ├─ 0.105  ├─ Verdict:
                                  └─ ML: 0.85  └─ 0.085  │ "REAL"
                                                         │
                                                         └─ Conf:
                                                            86.5%→95%
                                                            (capped)
                     │
                     └──────────────────────┬──────────────────┘
                                            │
                                            ▼
                                   [Session Update]
                                   ───────────────
                                   Store in state:
                                   - Verdict
                                   - Confidence
                                   - Components
                                   - Articles
                                   - Wikipedia results
                     │
                     └──────────────────────┬──────────────────┘
                                            │
                                            ▼
                                       [UI Render]
                                       ──────────
                                       Display:
                                       - Verdict badge
                                       - Confidence %
                                       - Breakdown table
                                       - Wikipedia cards
                                       - Explanations
```

---

## Weighted Score Calculation

```
WEIGHTED SCORE FORMULA:

Score_final = (Score_FC × 0.30) + (Score_Wiki × 0.25) + (Score_Groq × 0.20) + (Score_News × 0.15) + (Score_ML × 0.10)


EXAMPLE: "Earth orbits Sun"
───────────────────────────────────────────────────────────────────

┌─────────────┬────────┬────────┬────────────┐
│   Source    │ Verdict│ Score  │ Weight     │
├─────────────┼────────┼────────┼────────────┤
│ Fast Check  │VERIFIED│ +1.00  │ ×0.30 =+0.30│
│ Wikipedia   │SUPPORT │ +0.95  │ ×0.25 =+0.24│
│ Groq AI     │ REAL   │ +1.00  │ ×0.20 =+0.20│
│ NewsAPI     │ Match  │ +0.85  │ ×0.15 =+0.13│
│ ML Model    │ REAL   │ +1.00  │ ×0.10 =+0.10│
└─────────────┴────────┴────────┴────────────┘

FINAL SCORE = 0.30 + 0.24 + 0.20 + 0.13 + 0.10 = +0.97

VERDICT MAP:
  +0.97 falls in [0.6, 1.0] range
  ──────────────────────────────
  Therefore: VERDICT = "REAL"

CONFIDENCE:
  |+0.97| × 100 = 97% → Capped to 95%
  ──────────────────────────────────
  Therefore: CONFIDENCE = 95%
```

---

## Decision Tree

```
                   START ANALYSIS
                        │
                        ▼
              Generate MD5 Hash of Text
                        │
                ┌───────┴───────┐
                │               │
            Hash Match?     New Text
                │               │
               YES              NO
                │               │
         Reuse Results    Continue Analysis
         from Session         │
                │              ▼
                │        Normalize All Scores
                │        (All -1 to +1)
                │              │
                │              ▼
                │        Apply Weights
                │        • 30% Fast Check
                │        • 25% Wikipedia
                │        • 20% Groq
                │        • 15% NewsAPI
                │        • 10% ML
                │              │
                │              ▼
                │        Calculate Final Score
                │        (Weighted Sum)
                │              │
                │              ▼
                │        Map Score to Verdict
                │        ┌──────────────────┐
                │        │ ≥0.60  → REAL    │
                │        │ ≥0.20  → LIK REAL│
                │        │ >-0.20 → UNCERT. │
                │        │ ≥-0.60 → LIK FAKE│
                │        │ <-0.60 → FAKE    │
                │        └──────────────────┘
                │              │
                │              ▼
                │        Calculate Confidence
                │        = |Score| × 100
                │        Capped [80, 95]%
                │              │
                └──────────┬───┘
                           │
                           ▼
                    Store in Session State
                           │
                           ▼
                    Render Results Page
```

---

## Component Score Contribution Chart

```
Example: "COVID-19 vaccine causes autism"

Component Contribution to Final Score:

     🗠 Fast Check API      -0.30  ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁●●●
                                    (30% weight, -1.0 score)
     
     🗠 Wikipedia          -0.22  ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁●●●
                                    (25% weight, -0.88 score)
     
     🗠 Groq AI            -0.20  ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁●●●
                                    (20% weight, -1.0 score)
     
     🗠 NewsAPI            -0.11  ▁▁▁▁▁▁▁▁▁▁▁●●●
                                    (15% weight, -0.75 score)
     
     🗠 ML Model           -0.10  ▁▁▁▁▁▁▁▁▁●●●
                                    (10% weight, -1.0 score)
     
     ─────────────────────────────────────────────────────
     
     FINAL SCORE: -0.93 ════════════════ (FAKE)

Confidence: 93% (capped at 95%)
```

---

## Priority Weight Distribution

```
VISUAL REPRESENTATION:

Traditional "Equal Weight" Model:
│ FC │ Wiki │ Groq │ News │ ML │
│20% │ 20% │ 20% │ 20% │20% │

NEW INTELLIGENT WEIGHTED MODEL:
│   Fast Check   │    Wikipedia    │Groq │News│ ML│
│       30%       │       25%        │20% │15% │10%│

Importance Distribution Chart:

Fast Check API  ████████████████████████████ (30%)
Wikipedia       █████████████████████████    (25%)
Groq AI         ████████████████████          (20%)
NewsAPI         ███████████████               (15%)
ML Model        ██████████                    (10%)
                │─────────────────────────────│
                0%              50%          100%
```

---

## Error Handling Flow

```
                   API CALL MADE
                        │
                ┌───────┴───────┐
                │               │
            Success         Error
                │               │
                ▼               ▼
            Return           Catch Exception
            Result           ├─ RequestException
                │              │  (Network issue)
                │              │
                │              ├─ Timeout
                │              │  (API too slow)
                │              │
                │              └─ Generic Exception
                │                 (Unexpected)
                │                       │
                │                       ▼
                │                Log Error Message
                │                       │
                │                       ▼
                │                Return Neutral Score
                │                (Score = 0.0)
                │                       │
                └───────────┬───────────┘
                            │
                            ▼
                    Weighted Scorer
                    Combines Available
                    Scores (Other 4 still
                    contribute normally)
                            │
                            ▼
                    System Still Works!
                    Graceful Degradation
```

---

## Verdict Classification Matrix

```
SCORE RANGE          VERDICT           CONFIDENCE   USE CASE
───────────────────────────────────────────────────────────────
+0.60 to +1.00      REAL              85-95%       Verified facts
+0.20 to +0.60      LIKELY REAL       82-90%       Probable facts
-0.20 to +0.20      UNCERTAIN         80-85%       Inconclusive
-0.60 to -0.20      LIKELY FAKE       82-90%       Probable fakes
-1.00 to -0.60      FAKE              85-95%       Debunked claims


VISUAL REPRESENTATION:

     -1.0          -0.6  -0.2   0.0  +0.2  +0.6          +1.0
      │             │      │     │    │      │             │
      ●─────────────●──────●─────┼────●──────●─────────────●
      │             │      │     │    │      │             │
      FAKE          LIKELY │UNCERT│LIKELY   REAL
                    FAKE   │AINTY │ REAL
                           │      │
                      -0.2 to +0.2
                      (Neutral Zone)

CONFIDENCE LEVELS (All values scaled to 80-95%):
     
Score   │ Confidence
--------|────────────
±1.0    │ 95%
±0.9    │ 94%
±0.8    │ 93%
±0.7    │ 92%
±0.6    │ 91%
±0.5    │ 90%
±0.4    │ 88%
±0.3    │ 86%
±0.2    │ 83%
±0.1    │ 81%
0.0     │ 80%
```

---

## Source Reliability Model

```
Fast Check API (30%)              Wikipedia (25%)
┌──────────────────┐            ┌──────────────────┐
│ Most Reliable    │            │ Knowledge Base   │
├──────────────────┤            ├──────────────────┤
│ • Official       │            │ • Crowd-sourced  │
│ • Verified       │            │ • Well-referenced│
│ • Authoritative  │            │ • Quality varies │
│ • Source-backed  │            │ • Broad coverage │
│                  │            │ • Free + Open    │
└──────────────────┘            └──────────────────┘
        |                               |
        |   30%                         |    25%
        └──────┬─────────────────────────┘
               │
        ┌──────┴──────┐
        │             │
        ▼             ▼
    Groq AI (20%)  NewsAPI (15%)
    ┌──────────────────┐    ┌──────────────────┐
    │ AI Reasoning     │    │ Current News     │
    ├──────────────────┤    ├──────────────────┤
    │ • Intelligent    │    │ • Real-time      │
    │ • Contextual     │    │ • Professional   │
    │ • Can analyze    │    │ • Credibility    │
    │ • Pattern match  │    │ • Recent         │
    └──────────────────┘    └──────────────────┘
            |                      |
            |   20%                |  15%
            └──────────┬───────────┘
                       │
                       ▼
            ML Model (10%)
            ┌──────────────────┐
            │ Pattern Detection│
            ├──────────────────┤
            │ • Trained data   │
            │ • Fast analysis  │
            │ • Binary output  │
            │ • Consistent     │
            └──────────────────┘
                   │ 10%
                   │
                   ▼
        COMBINED WEIGHTED SCORE
        (All 5 sources together)
```

---

## Performance Timeline

```
REQUEST STARTS
     │
     ├─→ [100ms]  Language Detection (parallel)
     │
     ├─→ [200ms]  Hash Check + Session Lookup (parallel)
     │
     ├─→ [1000ms] Fact Check API + Wikipedia (parallel)
     │
     ├─→ [1500ms] Groq AI + NewsAPI (parallel)
     │
     ├─→ [100ms]  ML Model (fast)
     │
     ├─→ [50ms]   Weighted Scoring Calculation
     │
     ├─→ [100ms]  Session State Save
     │
     └─→ [100ms]  UI Rendering

TOTAL: ~6-8 seconds average
(Depends on API response times)

BREAKDOWN:
┌─────────────────────────────┐
│ Wikipedia API:    ~1000ms    │ 15%
│ Fact Check API:   ~1500ms    │ 22%
│ Groq AI:         ~2000ms    │ 30%
│ NewsAPI:         ~1200ms    │ 18%
│ ML Model:        ~100ms     │ 1%
│ Other (calc/UI): ~400ms     │ 6%
├─────────────────────────────┤
│ TOTAL ESTIMATED: ~6200ms    │
└─────────────────────────────┘
```

---

## Integration Points

```
APPLICATION LAYER (app.py)
│
├─ Language Detection ────────────────────┐
│                                         │
├─ Fact Check API ─────────────────┐     │
│                                  │     │
├─ GROQ AI ───────────────────┐    │     │
│                               │    │     │
├─ NewsAPI ──────────────────┐ │    │     │
│                            │ │    │     │
├─ ML Model ──────────┐      │ │    │     │
│                      │      │ │    │     │
├─ Wikipedia API ──┐  │      │ │    │     │
│  (NEW)            │  │      │ │    │     │
│                   │  │      │ │    │     │
└─────────────┬─────┴──┴──────┴─┴────┴─────┘
              │
              ▼
      WEIGHTED SCORER (NEW)
      ───────────────────────
      Normalize & Combine All Sources
              │
              ▼
      Session State Storage
              │
              ▼
      Results Rendering
```

---

## Dependency Graph

```
app.py
├── streamlit
├── plotly
├── langdetect
├── pickle
├── hashlib
│
├── utils.groqai_chat
│   └── groq
│
├── utils.news_check
│   └── requests
│
├── utils.fact_check_api
│   └── google-api-python-client
│
├── utils.emotion
│
├── utils.explain
│
├── utils.highlight
│
├── utils.fact_rules
│
├── utils.wikipedia_api (NEW)
│   └── requests
│
├── utils.weighted_scorer (NEW)
│   └── [no new external deps]
│
└── translations

NEW REQUIREMENTS:
- requests (>=2.28.0)  ← For Wikipedia API
- pandas (>=1.5.0)     ← For UI tables
```

---

This comprehensive architecture documentation provides complete visibility into:
- System structure and layers
- Data flow and processing
- Scoring calculations
- Error handling
- Performance metrics
- Integration points
- Dependency relationships

Use these diagrams for understanding, troubleshooting, and future enhancements!

