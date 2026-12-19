"""Distinct document/query tasks for Gemini; local lexical hash for tests only."""

import hashlib
import math
import os
import re

from google import genai
from google.genai import types


class HashEmbedder:
    model = "hash-lexical-v1"

    def __init__(self, dim=768):
        self.dim = dim
        self.calls = 0

    def _embed(self, text):
        vec = [0.0] * self.dim
        for token in re.findall(r"[\w-]+", text.casefold()):
            index = int.from_bytes(hashlib.sha256(token.encode()).digest()[:8], "big") % self.dim
            vec[index] += 1
        norm = math.sqrt(sum(x * x for x in vec))
        if not norm:
            vec[0] = 1.0
            norm = 1
        return [x / norm for x in vec]

    def documents(self, texts):
        if texts:
            self.calls += 1
        return [self._embed(t) for t in texts]

    def query(self, text):
        self.calls += 1
        return self._embed(text)


class GeminiEmbedder:
    def __init__(self, model="gemini-embedding-001", dim=768):
        key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not key:
            raise RuntimeError("Gemini API key required in local .env")
        self.client = genai.Client(api_key=key, vertexai=False)
        self.model = model
        self.dim = dim
        self.calls = 0

    def _embed(self, texts, task):
        if not texts:
            return []
        self.calls += 1
        response = self.client.models.embed_content(
            model=self.model,
            contents=texts,
            config=types.EmbedContentConfig(task_type=task, output_dimensionality=self.dim),
        )
        result = [list(e.values) for e in response.embeddings]
        if len(result) != len(texts) or any(len(v) != self.dim for v in result):
            raise ValueError("unexpected embedding count or dimension")
        return result

    def documents(self, texts):
        return [
            v
            for i in range(0, len(texts), 50)
            for v in self._embed(texts[i : i + 50], "RETRIEVAL_DOCUMENT")
        ]

    def query(self, text):
        return self._embed([text], "RETRIEVAL_QUERY")[0]
