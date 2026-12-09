from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PipelineRun:
    """A run of a pipeline as the api gives it (pipeline/{lineage}/run,
    pipeline/run/{id}): its status — asked, pending, processing, complete,
    error —, whether it is settled — nothing more to come of it —, the state
    it computed in, its report step by step, its error when it failed."""

    STATUS_COMPLETE = "complete"
    STATUS_ERROR = "error"

    id: str
    status: str
    settled: bool
    scope: str | None
    report: dict[str, Any] | None
    error: str | None

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> PipelineRun:
        run = payload["entity"] if isinstance(payload.get("entity"), dict) else payload
        error = run.get("error")

        return cls(
            id=str(run.get("id") or ""),
            status=str(run.get("status") or ""),
            settled=bool(run.get("settled")),
            scope=str(run["scope"]) if run.get("scope") is not None else None,
            report=run.get("report") if isinstance(run.get("report"), dict) else None,
            error=str(error) if error else None,
        )

    def is_complete(self) -> bool:
        return self.status == self.STATUS_COMPLETE

    def is_error(self) -> bool:
        return self.status == self.STATUS_ERROR
