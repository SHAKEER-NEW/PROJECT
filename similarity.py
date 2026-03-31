from sentence_transformers import SentenceTransformer, util

model = SentenceTransformer('all-MiniLM-L6-v2')

def similarity_check(text, articles):
    if not articles:
        return 0

    text_emb = model.encode(text, convert_to_tensor=True)

    scores = []
    for a in articles[:3]:
        art_emb = model.encode(a["title"], convert_to_tensor=True)
        sim = util.cos_sim(text_emb, art_emb).item()
        scores.append(sim)

    return max(scores)