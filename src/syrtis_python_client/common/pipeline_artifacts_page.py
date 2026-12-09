from __future__ import annotations

from dataclasses import dataclass

from syrtis_python_client.common.pipeline_artifact import PipelineArtifact


@dataclass(frozen=True)
class PipelineArtifactsPage:
    """A page of what a step keeps: its artifacts, in the order they were
    written, and the cursor of the next page — none at the end."""

    items: list[PipelineArtifact]
    next: str | None
