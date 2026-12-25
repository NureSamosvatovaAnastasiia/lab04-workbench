import hashlib
import math

from google import genai
from google.genai import types


class GeminiEmbedder:
    def __init__(self, model: str = "gemini-embedding-001", dim: int = 768) -> None:
        self.model, self.dim, self.calls = model, dim, 0
        self.name = f"{model}:{dim}"
        self._client = None

    def _embed(self, texts: list[str], task: str) -> list[list[float]]:
        self._client = self._client or genai.Client()
        v2 = self.model == "gemini-embedding-2"  
        if v2:
            prefix = "title: none | text: " if task == "RETRIEVAL_DOCUMENT" else "task: search result | query: "
            texts = [prefix + t for t in texts]
        config = types.EmbedContentConfig(
            task_type=None if v2 else task, output_dimensionality=self.dim)
        result: list[list[float]] = []
        for i in range(0, len(texts), 50):
            batch = [types.Content(parts=[types.Part(text=t)]) for t in texts[i:i + 50]]
            response = self._client.models.embed_content(
                model=self.model, contents=batch, config=config)
            self.calls += 1
            result += [e.values for e in response.embeddings]
        return result

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._embed(texts, "RETRIEVAL_DOCUMENT")

    def embed_query(self, text: str) -> list[float]:
        return self._embed([text], "RETRIEVAL_QUERY")[0]


class HashEmbedder:

    def __init__(self, dim: int = 256) -> None:
        self.dim, self.calls, self.name = dim, 0, f"hash:{dim}"

    def _vector(self, text: str) -> list[float]:
        vector = [0.0] * self.dim
        text = f" {text.lower()} "
        for i in range(len(text) - 2):
            digest = hashlib.md5(text[i:i + 3].encode()).digest()
            vector[int.from_bytes(digest[:4], "big") % self.dim] += 1.0
        norm = math.sqrt(sum(v * v for v in vector)) or 1.0
        return [v / norm for v in vector]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        return [self._vector(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        self.calls += 1
        return self._vector(text)
