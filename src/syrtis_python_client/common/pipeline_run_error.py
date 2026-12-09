from __future__ import annotations

from syrtis_python_client.common.pipeline_run import PipelineRun


class PipelineRunError(RuntimeError):
    """A run of a pipeline that gave nothing to read: ended in error, or not
    settled in the time it was waited for. The run as it last stood, with it."""

    def __init__(self, message: str, run: PipelineRun) -> None:
        super().__init__(message)
        self.run = run
