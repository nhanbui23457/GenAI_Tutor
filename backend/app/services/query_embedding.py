"""Query embedding contract. No remote client or synthetic runtime fallback."""
from dataclasses import dataclass
import math
from typing import Protocol, Sequence

from app.core.errors import APIError


@dataclass(frozen=True)
class EmbeddingProfile:
    model: str
    dimensions: int
    version: str

    def validate(self) -> None:
        if not self.model.strip() or not self.version.strip() or not 1 <= self.dimensions <= 16000:
            raise APIError(503, "embedding_unavailable", "Chưa cấu hình embedding cho truy xuất.")


class QueryEmbedder(Protocol):
    profile: EmbeddingProfile

    def embed_query(self, text: str) -> Sequence[float]: ...


class UnavailableQueryEmbedder:
    """An integration seam until an owner-selected provider is installed/configured."""

    def __init__(self, profile: EmbeddingProfile):
        self.profile = profile

    def embed_query(self, text: str) -> Sequence[float]:
        raise APIError(503, "embedding_unavailable", "Chưa kết nối bộ tạo embedding cho truy xuất.")


def checked_vector(values: Sequence[float], profile: EmbeddingProfile) -> tuple[float, ...]:
    profile.validate()
    try:
        if len(values) != profile.dimensions or any(isinstance(v, (bool, str, bytes)) for v in values):
            raise ValueError("invalid dimensions or values")
        vector = tuple(float(v) for v in values)
        if not all(math.isfinite(v) and abs(v) <= 3.402823466e38 for v in vector) or not any(vector):
            raise ValueError("invalid or zero vector")
        return vector
    except (TypeError, ValueError, OverflowError) as exc:
        raise APIError(503, "embedding_invalid", "Embedding truy vấn không hợp lệ.") from exc
