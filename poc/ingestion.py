"""Ingestion Pipeline: new policy -> chunks -> vectors -> candidate version -> evals -> Policy Owner approval -> live."""
import io
import pathlib

import identity
from embeddings import cached, embed, model_name
from eval_pipeline import check_candidate

POLICIES = pathlib.Path(__file__).with_name("policies")


def docling_chunks(name, text):
    """Split by document structure with Docling's Hybrid Chunker, at most 400 tokens a chunk."""
    from docling.chunking import HybridChunker
    from docling.datamodel.base_models import DocumentStream
    from docling.document_converter import DocumentConverter
    from docling_core.transforms.chunker.tokenizer.base import BaseTokenizer

    class WordTokenizer(BaseTokenizer):  # an estimate, so the demo doesn't download a tokenizer
        def count_tokens(self, text):
            return int(len(text.split()) * 1.5)

        def get_max_tokens(self):
            return 400

        def get_tokenizer(self):
            return self.count_tokens

    document = DocumentConverter().convert(DocumentStream(name=name, stream=io.BytesIO(text.encode()))).document
    return [{"title": c.meta.headings[-1] if c.meta.headings else "", "text": c.text} for c in HybridChunker(tokenizer=WordTokenizer()).chunk(document)]


class Ingestion:
    def __init__(self, store, database):
        self.store, self.database = store, database
        self.files = {p.name: p.read_text(encoding="utf-8") for p in sorted(POLICIES.glob("*.md"))}
        self.texts = {}  # version -> files, for rollback

    def create_candidate(self, changed=None):
        """Build a new version that customers can't see yet, and test it."""
        files, model, chunks = {**self.files, **(changed or {})}, model_name(), []
        for name, text in files.items():
            country, language = pathlib.Path(name).stem.split("_")
            for c in cached("docling", name + text, lambda: docling_chunks(name, text)):
                chunks.append({"id": len(chunks), "country": country.upper(), "language": language, **c})
        texts = [f"{c['title']}\n{c['text']}" for c in chunks]
        vectors = cached(f"vectors {model}", "\0".join(texts), lambda: embed(texts, model))
        version = self.store.run("INSERT INTO documents(status, chunks, embedding_model) VALUES('candidate',?,?)", len(chunks), model)
        self.database.add_version(version, chunks, vectors, model)
        self.texts[version] = files
        report = check_candidate(self.database, version)
        self.store.run("UPDATE documents SET eval_result=? WHERE version=?", "passed" if report["passed"] else "failed", version)
        return version, report

    def publish(self, token, version):
        """Policy Owner only. The old version is kept, so publishing it again is the rollback."""
        owner = identity.verify(token, "policy_owner")
        if self.store.rows("SELECT eval_result FROM documents WHERE version=?", version)[0]["eval_result"] != "passed":
            raise PermissionError("This version failed its evals")
        self.store.run("UPDATE documents SET status='retired' WHERE status='live'")
        self.store.run("UPDATE documents SET status='live', approved_by=? WHERE version=?", owner["id"], version)
        self.database.live, self.files = version, self.texts[version]
