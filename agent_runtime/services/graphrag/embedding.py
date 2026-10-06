import abc
import hashlib
import math
import os
from typing import List, Optional


class BaseEmbeddingProvider(abc.ABC):
    """
    Abstract Base Class for GraphRAG embedding providers.
    All implementations must return unit-normalized L2 vectors of fixed dimensionality.
    """

    @property
    @abc.abstractmethod
    def dimensions(self) -> int:
        """Returns the number of dimensions of the embedding vector."""
        pass

    @abc.abstractmethod
    def embed_text(self, text: str) -> List[float]:
        """Embeds a single text string into a normalized vector."""
        pass

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Embeds a batch of text strings into normalized vectors."""
        return [self.embed_text(t) for t in texts]


class MockEmbeddingProvider(BaseEmbeddingProvider):
    """
    Deterministic Mock Embedding Provider.
    Generates unit-normalized (L2 norm = 1.0) 768-dimensional vectors from text SHA-256 hashes.
    Guaranteed: Deterministic, Zero NaN, Zero Inf, Unit L2 Norm.
    """

    def __init__(self, dimensions: int = 768):
        self._dimensions = dimensions

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def _token_to_vector(self, token: str) -> List[float]:
        token_hash = hashlib.sha256(token.encode('utf-8')).digest()
        raw_values: List[float] = []
        current_hash = token_hash
        while len(raw_values) < self._dimensions:
            for i in range(0, len(current_hash), 4):
                if len(raw_values) >= self._dimensions:
                    break
                int_val = int.from_bytes(current_hash[i:i+4], byteorder='big', signed=True)
                raw_values.append(float(int_val) / 2147483648.0)
            current_hash = hashlib.sha256(current_hash).digest()
        return raw_values

    def embed_text(self, text: str) -> List[float]:
        if text is None:
            text = ""

        import re
        words = [w for w in re.findall(r'\w+', text.lower()) if len(w) > 1]

        if not words:
            raw_values = self._token_to_vector(text)
        else:
            accum = [0.0] * self._dimensions
            for w in words:
                v = self._token_to_vector(w)
                for i in range(self._dimensions):
                    accum[i] += v[i]
            # Blend overall text sequence representation
            full_v = self._token_to_vector(text)
            for i in range(self._dimensions):
                accum[i] += full_v[i] * 0.3
            raw_values = accum

        # Compute L2 norm
        sum_sq = sum(x * x for x in raw_values)
        norm = math.sqrt(sum_sq)

        # Fallback safeguard against degenerate zero or infinite norm
        if norm <= 1e-12 or math.isnan(norm) or math.isinf(norm):
            normalized = [0.0] * self._dimensions
            normalized[0] = 1.0
            return normalized

        normalized = [float(x / norm) for x in raw_values]
        return normalized


class GeminiEmbeddingProvider(BaseEmbeddingProvider):
    """
    Google Gemini Embedding Provider (text-embedding-004).
    Uses google-genai or google.generativeai if available and configured.
    Falls back gracefully to MockEmbeddingProvider when API keys are absent.
    """

    def __init__(self, model_name: str = 'text-embedding-004', dimensions: int = 768):
        self.model_name = model_name
        self._dimensions = dimensions
        self.api_key = os.environ.get('GEMINI_API_KEY') or os.environ.get('GOOGLE_API_KEY')
        self._mock_fallback = MockEmbeddingProvider(dimensions=dimensions)

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def embed_text(self, text: str) -> List[float]:
        if not self.api_key:
            return self._mock_fallback.embed_text(text)

        try:
            # Attempt to call google-genai or google.generativeai
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            result = genai.embed_content(
                model=f"models/{self.model_name}",
                content=text,
                task_type="retrieval_document"
            )
            embedding = result.get('embedding')
            if embedding and len(embedding) == self._dimensions:
                # Normalize L2
                norm = math.sqrt(sum(x * x for x in embedding))
                if norm > 0:
                    return [x / norm for x in embedding]
            return self._mock_fallback.embed_text(text)
        except Exception:
            # Fallback gracefully
            return self._mock_fallback.embed_text(text)


def get_embedding_provider(name: str = 'mock') -> BaseEmbeddingProvider:
    """
    Factory function to retrieve embedding provider by name.
    Supported: 'mock', 'gemini'
    """
    normalized = (name or 'mock').strip().lower()
    if normalized in ('gemini', 'google'):
        return GeminiEmbeddingProvider()
    return MockEmbeddingProvider()
