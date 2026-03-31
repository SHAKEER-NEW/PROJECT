from flask import Flask, render_template, request, session, redirect, url_for, jsonify
import os
import pickle
import uuid
from difflib import SequenceMatcher
from langdetect import detect, LangDetectException
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

from utils.groqai_chat import ask_ai, get_ai_verdict
from utils.news_check import check_real_news
from utils.emotion import detect_emotion
from utils.explain import explain_news
from utils.highlight import highlight_text
from utils.fact_check_api import init_fact_check_api, check_facts
from utils.fact_rules import check_date_mismatch
from utils.wikipedia_api import verify_claim_with_wikipedia
from utils.weighted_scorer import WeightedScorer
from translations import get_text, get_all_languages, get_lang_name

from utils.source_credibility import evaluate_sources
from utils.cross_source_agreement import analyze_agreement
from utils.entity_extractor import verify_entities
from utils.temporal_analyzer import analyze_temporal
from utils.decision_engine import make_decision, MLDecisionEngine
from utils.google_search import search_google, summarize_google_results
from utils.semantic_matching import compute_semantic_score

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'replace-this-with-a-secret-key')

# ──────────────────────────────────────────────
# HELPER: JINJA2 TRANSLATIONS
# ──────────────────────────────────────────────
@app.context_processor
def utility_processor():
    def _(key):
        lang = session.get('lang', 'en')
        return get_text(key, lang)
    return dict(_=_, active_lang=session.get('lang', 'en'), get_lang_name=get_lang_name)

@app.route('/set_language/<lang_code>')
def set_language(lang_code):
    if lang_code in get_all_languages():
        session['lang'] = lang_code
    return redirect(request.referrer or url_for('intro'))

# FACT CHECK API INIT
FACT_CHECK_API_KEY = os.getenv('GOOGLE_FACTCHECK_API_KEY', '')
init_fact_check_api(FACT_CHECK_API_KEY)

# In-memory results cache
results_cache = {}

# Lazy ML model loader
model = None
vectorizer = None
_model_loaded = False

def get_ml_models():
    global model, vectorizer, _model_loaded
    if _model_loaded:
        return model, vectorizer

    load_paths = [
        ("model/fake_model.pkl", "model/vectorizer.pkl"),
        ("model.pkl", "vectorizer.pkl")
    ]
    for model_path, vec_path in load_paths:
        try:
            if os.path.exists(model_path) and os.path.exists(vec_path):
                with open(model_path, "rb") as mf, open(vec_path, "rb") as vf:
                    model = pickle.load(mf)
                    vectorizer = pickle.load(vf)
                break
        except Exception as e:
            print(f"ML model load failed for {model_path}: {e}")
            model = None
            vectorizer = None

    if model is None or vectorizer is None:
        print("ML model not available; using neutral ML fallback")

    _model_loaded = True
    return model, vectorizer

FAKE_PATTERNS = [
    'breaking', 'urgent', 'alert',
    '100%', 'guaranteed', 'miracle',
    'secret', 'shocking', 'exposed',
    "doctors hate", "they don't want you to know",
    'cure', 'instantly', 'no side effects',
]

def detect_language(text):
    try:
        return detect(text)
    except LangDetectException:
        return 'en'

def rule_engine(text):
    text_lower = text.lower()
    return sum(1 for p in FAKE_PATTERNS if p in text_lower)

def similarity_check(text, articles):
    if not articles:
        return 0
    text_lower = text.lower()
    best = 0
    for a in articles:
        title = a.get('title', '').lower()
        if title:
            sim = SequenceMatcher(None, text_lower, title).ratio()
            best = max(best, sim)
    return best

def get_system_stats():
    stats = {"last_update": "Never", "total_samples": 0, "is_active": False}
    model_path = "model/fake_model.pkl"
    if os.path.exists(model_path):
        mtime = os.path.getmtime(model_path)
        stats["last_update"] = datetime.fromtimestamp(mtime).strftime("%b %d, %H:%M")
        stats["is_active"] = True
    try:
        if os.path.exists("Fake.csv") and os.path.exists("True.csv"):
            with open("Fake.csv", "rb") as f: fake_count = sum(1 for _ in f) - 1
            with open("True.csv", "rb") as f: true_count = sum(1 for _ in f) - 1
            stats["total_samples"] = fake_count + true_count
    except Exception:
        pass
    return stats

def safe_float(val):
    try:
        return float(val)
    except (TypeError, ValueError):
        return 0.0

def make_json_safe(obj):
    if isinstance(obj, dict):
        return {k: make_json_safe(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [make_json_safe(i) for i in obj]
    elif isinstance(obj, bool):
        return obj
    elif hasattr(obj, 'item'):
        return obj.item()
    elif isinstance(obj, (float, int)):
        return obj
    elif obj is None:
        return obj
    else:
        try:
            return float(obj)
        except (TypeError, ValueError):
            return str(obj)

def _empty_result():
    """Safe defaults so results.html never crashes on undefined variables."""
    return {
        'label':                 'UNCERTAIN',
        'confidence':            0,
        'conf':                  0,
        'ml_score':              0,
        'rule_score':            0,
        'sim_score':             0,
        'fast_check_normalized': 0,
        'final_score':           0,
        'ai_verdict':            'UNAVAILABLE',
        'reasoning':             '',
        'recommendation':        '',
        'evidence':              {},
        'detected_lang':         'en',
        'news_status':           'unknown',
        'articles':              [],
        'wikipedia_articles':    [],
        'wikipedia_relevance':   0,
        'emotions':              {},
        'weighted_result':       {'final_score': 0, 'components': {}, 'category': 'general'},
        'chart_data':            {'labels': [], 'weights': [], 'scores': []},
        'total_count':           session.get('total_count', 0),
        'real_count':            session.get('real_count',  0),
        'fake_count':            session.get('fake_count',  0),
        'chat_answer':           None,
        'errors':                [],
    }

def analyze_news(text):
    """
    Core analysis pipeline. Returns a dict with ALL keys
    that results.html expects.
    """
    errors = []

    detected_lang = detect_language(text)
    claim_type    = MLDecisionEngine().classify_claim(text)

    # ── Fact Check API ──
    fact_verified, fact_confidence, fact_claims = check_facts(text)
    best_fact_match = 0.0
    for c in fact_claims or []:
        claim_text = (c.get('text', '') or '').lower()
        if claim_text:
            best_fact_match = max(best_fact_match,
                                  SequenceMatcher(None, text.lower(), claim_text).ratio())

    effective_fact_verified   = fact_verified
    effective_fact_confidence = fact_confidence
    if (fact_confidence or 0) > 50 and best_fact_match < 0.55:
        effective_fact_verified   = False
        effective_fact_confidence = 0

    # ── Groq AI ──
    ai_verdict = 'UNCERTAIN'
    try:
        ai_verdict = get_ai_verdict(text, detected_lang)
    except Exception as e:
        ai_verdict = 'UNAVAILABLE'
        errors.append(f'GROQ AI error: {e}')

    # ── ML Model ──
    clf, vec = get_ml_models()
    if clf is not None and vec is not None:
        try:
            text_vec   = vec.transform([text])
            prediction = clf.predict(text_vec)[0]
            ml_score   = 1 if prediction == 1 else -1
        except Exception as e:
            print(f"ML model inference error: {e}")
            prediction = None
            ml_score   = 0
    else:
        prediction = None
        ml_score   = 0

    # ── News / Wikipedia / Google ──
    if claim_type == 'TREND':
        status              = 'trend'
        articles            = []
        wikipedia_result    = {'articles': [], 'relevance_score': 0}
        wikipedia_articles  = []
        wikipedia_relevance = 0
        google_results      = []
        google_summary      = {'result_count': 0, 'avg_snippet_length': 0.0, 'unique_sources': 0}
        semantic_match_score = 0.0
    else:
        status, articles, verified_score = check_real_news(text)
        wikipedia_result    = verify_claim_with_wikipedia(text)
        wikipedia_articles  = wikipedia_result.get('articles', [])
        wikipedia_relevance = wikipedia_result.get('relevance_score', 0)
        google_results      = search_google(text, num_results=7)
        google_summary      = summarize_google_results(google_results)
        snippets            = [item.get('snippet', '') for item in google_results]
        wiki_texts          = [w.get('snippet', '') for w in wikipedia_articles if w.get('snippet')]
        semantic_match_score = compute_semantic_score(text, snippets + wiki_texts)

    emotions   = detect_emotion(text)
    rule_score = rule_engine(text)
    sim_score  = similarity_check(text, articles)

    # ── Multi-layer analysis ──
    article_urls = [a.get('url', '') for a in (articles or [])]
    wiki_urls    = [a.get('url', '') for a in (wikipedia_articles or [])]
    all_urls     = article_urls + wiki_urls
    source_cred_result = evaluate_sources(all_urls) if all_urls else {}

    all_articles     = (articles or []) + (wikipedia_articles or [])
    agreement_result = analyze_agreement(text, all_articles)
    agreement_score  = agreement_result.get('agreement_score', 0.5)
    if semantic_match_score > 0:
        agreement_score = max(agreement_score, semantic_match_score * 0.9)

    temporal_result = analyze_temporal(text)
    entity_result   = verify_entities(text)

    ml_prediction = {
        'prediction': 'REAL' if prediction == 1 else 'FAKE',
        'confidence': 0.7 if prediction is not None else 0.5
    }

    # ── Weighted scoring ──
    scorer = WeightedScorer()
    fast_check_normalized = scorer.score_fast_check_result({
        'verdict': 'VERIFIED' if effective_fact_verified
                   else ('DEBUNKED' if effective_fact_confidence > 50 else 'UNKNOWN')
    })
    wikipedia_normalized = scorer.score_wikipedia_result(wikipedia_result)
    groq_normalized      = scorer.score_groq_result(ai_verdict)
    newsapi_normalized   = scorer.score_newsapi_result({'articles': articles, 'status': status})
    ml_normalized        = scorer.score_ml_result(ml_prediction)

    weighted_result = scorer.compute_weighted_score(
        fast_check_score=fast_check_normalized,
        wikipedia_score=wikipedia_normalized,
        groq_score=groq_normalized,
        newsapi_score=newsapi_normalized,
        ml_score=ml_normalized,
        claim_text=text,
        category=claim_type
    )

    # ── Final decision ──
    analysis_data = {
        'fact_check_result':  {
            'verified':   effective_fact_verified,
            'confidence': effective_fact_confidence,
            'sources':    fact_claims or []
        },
        'source_credibility':  source_cred_result,
        'entity_analysis':     entity_result,
        'temporal_analysis':   temporal_result,
        'agreement_score':     agreement_score,
        'ml_prediction':       ml_prediction,
        'wikipedia_data':      {
            'relevance_score': wikipedia_relevance,
            'articles':        wikipedia_articles or []
        },
        'google_search':       google_summary,
        'semantic_match_score': semantic_match_score,
    }

    decision_result = make_decision(text, analysis_data)

    label          = decision_result.get('verdict',        'FAKE')
    final_conf     = int(decision_result.get('confidence', 0) * 100)
    final_score    = decision_result.get('final_score',    0)
    reasoning      = decision_result.get('reasoning',      '')
    evidence       = decision_result.get('evidence',       {})
    recommendation = decision_result.get('recommendation', '')

    # ── Chart data ──
    def _w(key):
        return safe_float(weighted_result.get('components', {}).get(key, {}).get('weight', 0)) * 100
    def _s(key):
        return safe_float(weighted_result.get('components', {}).get(key, {}).get('score', 0))

    chart_data = {
        'labels':  ['Fact Check', 'Wikipedia', 'Groq AI', 'NewsAPI', 'ML Model'],
        'weights': [_w('fast_check'), _w('wikipedia'), _w('groq'), _w('newsapi'), _w('ml_model')],
        'scores':  [_s('fast_check'), _s('wikipedia'), _s('groq'), _s('newsapi'), _s('ml_model')],
    }

    return {
        # Verdict
        'label':      label,
        'confidence': final_conf,
        'conf':       final_conf,       # results.html chatbot uses {{ conf }}

        # Scores
        'ml_score':              ml_score,  # results.html verdict pills use {{ ml_score }}
        'rule_score':            rule_score,
        'sim_score':             safe_float(sim_score),
        'fast_check_normalized': safe_float(fast_check_normalized),
        'final_score':           final_score,

        # AI / reasoning
        'ai_verdict':     ai_verdict,
        'reasoning':      reasoning,
        'recommendation': recommendation,
        'evidence':       make_json_safe(evidence),

        # Language
        'detected_lang': detected_lang,

        # News data
        'news_status':         status,
        'articles':            make_json_safe((articles or [])[:5]),
        'wikipedia_articles':  make_json_safe((wikipedia_articles or [])[:3]),
        'wikipedia_relevance': safe_float(wikipedia_relevance),

        # Emotions / chart
        'emotions':        emotions,
        'weighted_result': make_json_safe(weighted_result),
        'chart_data':      chart_data,

        # Errors
        'errors': errors,
    }


# ──────────────────────────────────────────────
# PAGE 1 – Introduction
# ──────────────────────────────────────────────
@app.route('/', methods=['GET'])
def intro():
    stats = {
        'total_count': session.get('total_count', 0),
        'real_count':  session.get('real_count',  0),
        'fake_count':  session.get('fake_count',  0),
    }
    return render_template('intro.html', **stats, system_stats=get_system_stats())


# ──────────────────────────────────────────────
# PAGE 2 – Analyze Form
# ──────────────────────────────────────────────
@app.route('/analyze', methods=['GET', 'POST'])
def analyze():
    if request.method == 'GET':
        return render_template('analyze.html', errors=[], system_stats=get_system_stats())

    text     = request.form.get('text', '').strip()
    question = request.form.get('question', '').strip()

    if not text:
        return render_template('analyze.html',
                               errors=['Please enter text to analyze.'],
                               system_stats=get_system_stats())

    # Store inputs in session and redirect to results
    session['pending_text']     = text[:5000]
    session['pending_question'] = question
    return redirect(url_for('results'))


# ──────────────────────────────────────────────
# PAGE 3 – Results
# ──────────────────────────────────────────────
@app.route('/results', methods=['GET', 'POST'])
def results():
    try:
        # ── Determine input source ──
        if request.method == 'POST':
            # Legacy direct POST (matches the code visible in your screenshot)
            user_input = request.form.get('news_text', '').strip()
            question   = request.form.get('question', '').strip()
        else:
            # GET after redirect from /analyze
            user_input = session.pop('pending_text', '').strip()
            question   = session.pop('pending_question', '')

            # If nothing pending, try to restore from cache
            if not user_input:
                result_key = session.get('result_key')
                if result_key and result_key in results_cache:
                    data = results_cache[result_key]
                    return render_template('results.html', **data)
                return redirect(url_for('analyze'))

        if not user_input:
            return render_template('results.html',
                                   errors=["No input provided"],
                                   **_empty_result())

        # ── Run the full pipeline ──
        result = analyze_news(user_input)
        label  = result.get('label', 'FAKE')

        # ── Update session stats ──
        session['total_count'] = session.get('total_count', 0) + 1
        session['real_count']  = session.get('real_count',  0) + (1 if label == 'REAL' else 0)
        session['fake_count']  = session.get('fake_count',  0) + (1 if label != 'REAL' else 0)

        # ── Optional follow-up question ──
        chat_answer = None
        if question:
            try:
                context = (f"Verdict: {label} ({result.get('confidence', 0)}%) "
                           f"| Reasoning: {result.get('reasoning', '')}")
                chat_answer = ask_ai(question, user_input, label,
                                     result.get('emotions', {}), context)
            except Exception:
                chat_answer = 'AI chat temporarily unavailable.'

        # ── Cache result for chatbot AJAX ──
        result_key = str(uuid.uuid4())
        results_cache[result_key] = result
        if len(results_cache) > 100:
            del results_cache[next(iter(results_cache))]

        session['result_key']    = result_key
        session['chat_text']     = user_input[:3000]
        session['chat_label']    = label
        session['chat_emotions'] = result.get('emotions', {})

        # ── Render ──
        data = {
            **result,
            'total_count': session['total_count'],
            'real_count':  session['real_count'],
            'fake_count':  session['fake_count'],
            'chat_answer': chat_answer,
        }

        return render_template('results.html', **data)

    except Exception as e:
        print("ERROR:", str(e))
        return render_template('results.html',
                               errors=[str(e)],
                               **_empty_result())


# ──────────────────────────────────────────────
# AJAX – Chatbot
# ──────────────────────────────────────────────
@app.route('/chat', methods=['POST'])
def chat():
    payload  = request.get_json(silent=True) or {}
    question = payload.get('question', '').strip()
    if not question:
        return jsonify({'answer': 'Please ask a question.'})

    text     = session.get('chat_text', '')
    label    = session.get('chat_label', 'UNCERTAIN')
    emotions = session.get('chat_emotions', {})

    try:
        answer = ask_ai(question, text, label, emotions, f"News verdict: {label}")
        return jsonify({'answer': answer})
    except Exception as e:
        return jsonify({'answer': f'AI chat temporarily unavailable: {str(e)}'})


if __name__ == '__main__':
    app.run(debug=True, use_reloader=False, host='0.0.0.0', port=5000)