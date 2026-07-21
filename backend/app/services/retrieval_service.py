"""
TF-IDF retrieval layer used by:
  - the Spec & Quality Compliance Agent (matching a procurement item's free-text
    description to the right spec clause)
  - the Project Knowledge & RFI Intelligence Agent (retrieving relevant
    documents + prior resolved RFIs for a new question)

A dedicated small vector index per corpus is cheap to rebuild on every
request at this project's data scale (thousands, not millions, of docs)
so we skip a persistent vector DB and rebuild in-memory from SQLite,
keeping the deployment footprint tiny (fits Render's free tier).
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class TfidfIndex:
    def __init__(self, ids, texts):
        self.ids = ids
        self.texts = texts
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=5000)
        self.matrix = self.vectorizer.fit_transform(texts) if texts else None

    def search(self, query: str, top_k: int = 5):
        if not self.texts or self.matrix is None:
            return []
        query_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self.matrix).flatten()
        ranked = sorted(zip(self.ids, scores, self.texts), key=lambda x: x[1], reverse=True)
        return [
            {"id": i, "score": round(float(s), 4), "text": t}
            for i, s, t in ranked[:top_k]
            if s > 0
        ]


def build_index(rows, id_field, text_fields):
    """rows: list of dict-like SQLAlchemy row mappings."""
    ids, texts = [], []
    for r in rows:
        ids.append(getattr(r, id_field))
        combined = " ".join(str(getattr(r, f) or "") for f in text_fields)
        texts.append(combined)
    return TfidfIndex(ids, texts)
