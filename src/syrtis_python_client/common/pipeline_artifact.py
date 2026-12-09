from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PipelineArtifact:
    """What a step of a pipeline keeps, one element: its key — the one it was
    brought under, kept by what is made of it —, its content type, its
    value. A file heavier than a value, or one out of reach, is not
    readable: no value then."""

    id: str
    key: str
    type: str
    value: Any
    readable: bool
    metadata: dict[str, Any] | None

    @classmethod
    def from_payload(cls, item: dict[str, Any]) -> PipelineArtifact:
        return cls(
            id=str(item.get("id") or ""),
            key=str(item.get("key") or ""),
            type=str(item.get("type") or ""),
            value=item.get("value"),
            readable=bool(item.get("readable")),
            metadata=item.get("metadata") if isinstance(item.get("metadata"), dict) else None,
        )
