import os
import pickle

MODEL_PATHS = [
    "model/fake_model.pkl",
    "model.pkl"
]
VECTORIZER_PATHS = [
    "model/vectorizer.pkl",
    "vectorizer.pkl"
]

model = None
vectorizer = None

for path in MODEL_PATHS:
    if os.path.exists(path):
        try:
            model = pickle.load(open(path, "rb"))
            break
        except Exception:
            continue

for path in VECTORIZER_PATHS:
    if os.path.exists(path):
        try:
            vectorizer = pickle.load(open(path, "rb"))
            break
        except Exception:
            continue


def predict_news(text):
    if model is None or vectorizer is None:
        raise RuntimeError("ML model or vectorizer is not available")

    vec = vectorizer.transform([text])
    prediction = model.predict(vec)[0]
    confidence = model.predict_proba(vec)[0].max()

    return prediction, round(confidence * 100, 2)