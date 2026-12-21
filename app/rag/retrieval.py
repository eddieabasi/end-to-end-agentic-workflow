"""Retrieve brand documents for the requesting advertiser."""

from __future__ import annotations

from app.data.seed import brand_docs
from app.rag.embeddings import cosine, embed
from app.security.sanitize import sanitize_text


def retrieve_brand_context(advertiser: str, objective: str, limit: int = 2) -> list[dict[str, str]]:
    query = embed(f"{sanitize_text(advertiser)} {sanitize_text(objective)}")
    advertiser_key = sanitize_text(advertiser).lower()
    scored: list[tuple[float, dict[str, str]]] = []
    for doc in brand_docs():
        if doc["advertiser"] != advertiser_key:
            continue
        score = cosine(query, embed(f"{doc['title']} {doc['text']}"))
        scored.append((score, doc))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [
        {"doc_id": doc["doc_id"], "title": doc["title"], "text": doc["text"], "score": f"{score:.4f}"}
        for score, doc in scored[:limit]
    ]
