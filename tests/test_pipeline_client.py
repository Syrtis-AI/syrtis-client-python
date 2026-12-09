from __future__ import annotations

from typing import Any

import pytest

from syrtis_python_client.common import pipeline_client as pipeline_client_module

from syrtis_python_client.common.pipeline_client import PipelineClient
from syrtis_python_client.common.pipeline_run_error import PipelineRunError


class _Api:
    """Answers as the pipelines api does: a run asked, then asked after —
    settled the second time —, the step's artifacts on two pages."""

    def __init__(self, status: str = "complete") -> None:
        self.status = status
        self.asked: list[tuple[str, str, Any, Any]] = []
        self.polls = 0

    def request_json(self, method: str, path: str, *, params: Any = None, payload: Any = None) -> Any:
        self.asked.append((method, path, params, payload))
        if path.endswith("/run"):
            return {"type": "success", "data": {"id": "run-1", "status": "pending", "settled": False}}
        if path.startswith("pipeline/run/"):
            self.polls += 1
            settled = self.polls > 1
            return {"type": "success", "data": {"id": "run-1", "status": self.status if settled else "processing", "settled": settled, "error": "boom" if self.status == "error" else None}}
        if (params or {}).get("after") is None:
            return {"type": "success", "data": {"items": [{"id": "a1", "key": "debate-1", "type": "content/object", "value": {"turns": []}, "readable": True}, {"id": "a2", "key": "other", "type": "content/object", "value": {}, "readable": True}], "next": "a2"}}
        return {"type": "success", "data": {"items": [{"id": "a3", "key": "debate-2", "type": "process/error", "value": {"message": "x"}, "readable": True}], "next": None}}


@pytest.fixture(autouse=True)
def _no_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    # A run asked again without waiting the second between two asks.
    monkeypatch.setattr(pipeline_client_module.time, "sleep", lambda seconds: None)


def test_contents_sent_are_read_back_by_their_keys_every_page_read() -> None:
    api = _Api()
    elements = [
        {"type": "content/json", "key": "debate-1", "port": "debates.content/json", "data": {"title": "A"}, "metadata": {"left": "out"}},
        {"type": "content/json", "key": "debate-2", "port": "debates.content/json", "data": {"title": "B"}},
    ]

    results = PipelineClient(api).process("lineage-1", elements, "turns", scope="named:speech", interval=0)

    # Those of the keys sent, every page read; another's left out.
    assert [(artifact.key, artifact.type) for artifact in results] == [("debate-1", "content/object"), ("debate-2", "process/error")]
    # Sent as the api takes them: type, data, key, port — nothing else; in the state said.
    run_payload = api.asked[0][3]
    assert run_payload == {"elements": [{"type": "content/json", "data": {"title": "A"}, "key": "debate-1", "port": "debates.content/json"}, {"type": "content/json", "data": {"title": "B"}, "key": "debate-2", "port": "debates.content/json"}], "scope": "named:speech"}
    assert api.asked[0][1] == "pipeline/lineage-1/run"


def test_a_run_ended_in_error_is_raised_with_it() -> None:
    with pytest.raises(PipelineRunError) as raised:
        PipelineClient(_Api(status="error")).process("lineage-1", [{"type": "content/json", "key": "k"}], "turns", interval=0)

    assert raised.value.run.is_error()
    assert raised.value.run.error == "boom"
