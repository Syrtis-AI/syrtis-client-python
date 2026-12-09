from __future__ import annotations

import time
from typing import Any
from urllib import parse

from syrtis_python_client.common.pipeline_artifact import PipelineArtifact
from syrtis_python_client.common.pipeline_artifacts_page import PipelineArtifactsPage
from syrtis_python_client.common.pipeline_run import PipelineRun
from syrtis_python_client.common.pipeline_run_error import PipelineRunError


class PipelineClient:
    """Contents sent to a pipeline, what it makes of them read back
    (pipeline/ in the 2026 api): a run asked of a pipeline — named by its
    lineage, its last published version —, brought elements, in its shared
    state or one named (`named:<name>`); followed until it settles; what a
    step keeps read, page by page.

    An element is sent as `{type, data, key, port}`: its content type, its
    value, the key that ties what is made of it back to it, and the input
    port of the pipeline's first column it goes to (`<step>.<type>`).

        results = client.pipelines().process(lineage, elements, "turns", scope="named:speech")
    """

    WAIT_TIMEOUT_SECONDS = 1800
    WAIT_INTERVAL_SECONDS = 5
    ARTIFACTS_PAGE_MAX = 1000

    def __init__(self, client: Any) -> None:
        self.client = client

    def run(
        self,
        lineage: str,
        elements: list[dict[str, Any]] | None = None,
        *,
        scope: str | None = None,
        refresh: bool = False,
    ) -> PipelineRun:
        """A run asked, the elements brought: given back as it starts."""
        payload: dict[str, Any] = {"elements": [self._element(element) for element in elements or []]}
        if scope is not None:
            payload["scope"] = scope
        if refresh:
            payload["refresh"] = True

        return PipelineRun.from_payload(
            self._request("POST", f"{parse.quote(lineage, safe='')}/run", payload=payload)
        )

    def fetch_run(self, run_id: str) -> PipelineRun:
        """A run as it now stands."""
        return PipelineRun.from_payload(self._request("GET", f"run/{parse.quote(run_id, safe='')}"))

    def wait_run(
        self,
        run_id: str,
        *,
        timeout: int = WAIT_TIMEOUT_SECONDS,
        interval: int = WAIT_INTERVAL_SECONDS,
    ) -> PipelineRun:
        """A run waited for until it settles, asked again every `interval`
        seconds; not settled in `timeout` seconds, a PipelineRunError."""
        until = time.monotonic() + timeout

        while True:
            run = self.fetch_run(run_id)
            if run.settled:
                return run
            if time.monotonic() >= until:
                raise PipelineRunError(f"The run {run_id} did not settle in {timeout} seconds.", run)
            time.sleep(max(1, interval))

    def fetch_artifacts(
        self,
        lineage: str,
        step: str,
        *,
        scope: str | None = None,
        after: str | None = None,
        length: int | None = None,
    ) -> PipelineArtifactsPage:
        """A page of what a step keeps: after the cursor a page gave back, `length` at most."""
        params = {name: value for name, value in {"scope": scope, "after": after, "length": length}.items() if value is not None}
        payload = self._request(
            "GET",
            f"{parse.quote(lineage, safe='')}/steps/{parse.quote(step, safe='')}/artifacts",
            params=params,
        )
        items = payload.get("items") if isinstance(payload.get("items"), list) else []

        return PipelineArtifactsPage(
            items=[PipelineArtifact.from_payload(item) for item in items],
            next=str(payload["next"]) if payload.get("next") else None,
        )

    def process(
        self,
        lineage: str,
        elements: list[dict[str, Any]],
        step: str,
        *,
        scope: str | None = None,
        refresh: bool = False,
        timeout: int = WAIT_TIMEOUT_SECONDS,
        interval: int = WAIT_INTERVAL_SECONDS,
    ) -> list[PipelineArtifact]:
        """Contents sent, what the pipeline made of them read back: a run
        asked, waited for, then what the step keeps of the keys sent — every
        page of it. Elements sent without keys: all the step keeps. A run
        ended in error, or not settled in time, a PipelineRunError."""
        started = self.run(lineage, elements, scope=scope, refresh=refresh)
        run = self.wait_run(started.id, timeout=timeout, interval=interval)
        if run.is_error():
            raise PipelineRunError(f"The run {run.id} failed: {run.error or 'no error said'}", run)

        keys = {str(element["key"]) for element in elements if element.get("key") is not None}
        found: list[PipelineArtifact] = []
        after: str | None = None
        while True:
            page = self.fetch_artifacts(lineage, step, scope=scope, after=after, length=self.ARTIFACTS_PAGE_MAX)
            found.extend(artifact for artifact in page.items if not keys or artifact.key in keys)
            after = page.next
            if after is None:
                return found

    @staticmethod
    def _element(element: dict[str, Any]) -> dict[str, Any]:
        """An element as the api takes it: its type, its value, its key and its port — nothing else."""
        sent: dict[str, Any] = {"type": element["type"]}
        if element.get("data") is not None:
            sent["data"] = element["data"]
        if element.get("key") is not None:
            sent["key"] = str(element["key"])
        if element.get("port") is not None:
            sent["port"] = str(element["port"])

        return sent

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """The envelope's data; an error envelope raised as such."""
        envelope = self.client.request_json(method, f"pipeline/{path}", params=params, payload=payload)
        if not isinstance(envelope, dict):
            raise ValueError("Invalid API response: expected an envelope object.")
        if envelope.get("type") == "error":
            raise ValueError(str(envelope.get("message") or "ERR_UNDEFINED"))

        data = envelope.get("data")

        return data if isinstance(data, dict) else {}
