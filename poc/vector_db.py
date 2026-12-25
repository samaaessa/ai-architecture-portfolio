"""Vector Database (Qdrant, in memory). Customers only ever search the live version."""
from qdrant_client import QdrantClient, models

from embeddings import SIZE, embed, keyword_scores, rerank


class VectorDatabase:
    def __init__(self):
        self.client = QdrantClient(":memory:")
        self.versions = {}  # version -> {"chunks": [...], "model": "..."}
        self.live = None

    def add_version(self, version, chunks, vectors, model):
        name = f"policies_v{version}"
        self.client.create_collection(name, vectors_config=models.VectorParams(size=SIZE, distance=models.Distance.COSINE))
        self.client.upsert(name, points=[models.PointStruct(id=c["id"], vector=v, payload=c) for c, v in zip(chunks, vectors)])
        self.versions[version] = {"chunks": chunks, "model": model}

    def search(self, question, country, language, version=None, top=3, vector=None):
        version = version or self.live
        index = self.versions[version]
        allowed = models.Filter(must=[models.FieldCondition(key=k, match=models.MatchValue(value=v)) for k, v in (("country", country), ("language", language))])
        try:
            vector = vector or embed([question], index["model"])[0]
        except Exception:  # embeddings are down: search by keywords only
            return self.keyword_search(question, country, language, version, top)
        found = self.client.query_points(f"policies_v{version}", query=vector, query_filter=allowed, limit=6).points
        return rerank(question, [{**p.payload, "score": p.score} for p in found], index["chunks"], top)

    def keyword_search(self, question, country, language, version=None, top=3):
        chunks = self.versions[version or self.live]["chunks"]
        scored = [{**c, "score": s} for c, s in zip(chunks, keyword_scores(question, chunks)) if c["country"] == country and c["language"] == language]
        return sorted(scored, key=lambda c: -c["score"])[:top]
