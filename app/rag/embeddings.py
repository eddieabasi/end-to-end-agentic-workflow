"""Deterministic mock embeddings. Swap for Vertex embeddings in production."""

from __future__ import annotations

import hashlib
import math
import re

_TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


def embed(text: str, dim: int = 32) -> list[float]:
    vector = [0.0] * dim
    for token in tokenize(text):
        digest = int(hashlib.sha256(token.encode("utf-8")).hexdigest(), 16)
        vector[digest % dim] += 1.0
        vector[(digest // dim) % dim] += 0.5
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def cosine(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right, strict=True))
