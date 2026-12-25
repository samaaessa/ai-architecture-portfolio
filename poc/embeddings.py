"""Embedding and Reranker Service."""
import hashlib
import json
import os
import pathlib
import sqlite3

from sklearn.feature_extraction.text import HashingVectorizer, TfidfVectorizer

from gateway import gemini, load_env

SIZE = 256
CACHE = pathlib.Path(__file__).with_name("cache.db")


def cached(kind, text, make):
    """Keep slow results (Docling chunks, document vectors) between runs."""
    key = hashlib.sha256(f"{kind}|{text}".encode()).hexdigest()
    with sqlite3.connect(CACHE, timeout=20) as db:
        db.execute("CREATE TABLE IF NOT EXISTS cache(key TEXT PRIMARY KEY, value TEXT)")
        row = db.execute("SELECT value FROM cache WHERE key=?", (key,)).fetchone()
    if row:
        return json.loads(row[0])
    value = make()
    with sqlite3.connect(CACHE, timeout=20) as db:
        db.execute("INSERT OR REPLACE INTO cache VALUES(?,?)", (key, json.dumps(value)))
    return value


def model_name():
    load_env()
    name = os.getenv("EMBED_MODEL", "gemini-embedding-2")
    return name if os.getenv("GEMINI_API_KEY") else "local-hash"


def embed(texts, model):
    """Turn texts into vectors. An index and its questions must use the same model."""
    if model == "local-hash":  # no key needed; used by the offline tests
        return HashingVectorizer(n_features=SIZE, analyzer="char_wb", ngram_range=(3, 5), alternate_sign=False).transform(texts).toarray().tolist()
    return [list(d.embedding) for d in gemini().embeddings.create(model=model, input=texts, dimensions=SIZE).data]


def keyword_scores(question, chunks):
    vectors = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
    matrix = vectors.fit_transform(f"{c['title']} {c['title']} {c['text']}" for c in chunks)
    return (matrix @ vectors.transform([question]).T).toarray().ravel().tolist()


def rerank(question, chunks, everything, top=3):
    """Combine meaning (vector score) with exact words (keyword score)."""
    words = dict(zip([c["id"] for c in everything], keyword_scores(question, everything)))
    for c in chunks:
        c["score"] = c["score"] + words[c["id"]]
    return sorted(chunks, key=lambda c: -c["score"])[:top]
