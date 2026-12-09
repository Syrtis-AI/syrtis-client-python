## Sending contents to a pipeline

A pipeline is reached by its lineage — the same from one version to the next; a run computes its last published version. `client.pipelines()` gives a `PipelineClient`:

```python
pipelines = client.pipelines()

# Contents sent, what the step `turns` made of them read back: run, waited for, read.
results = pipelines.process(
    "01a25b90-4677-7724-a2a1-b52c737c1d1d",
    [{
        "type": "content/json",            # the content type of the value
        "key": "debate-42",                # what ties the result back to it
        "port": "debates.content/json",    # the input port: <first step>.<type>
        "data": {"title": "…", "segments": []},
    }],
    "turns",
    scope="named:speech",                  # the shared state when none
)

for artifact in results:
    artifact.key    # "debate-42"
    artifact.type   # the content type the step made
    artifact.value  # its value
```

- `process()` keeps the artifacts whose key is one of the keys sent. A step that keys its elements otherwise — a `json_map` keyed by a field — is read with `fetch_artifacts()`.
- A run ended in error, or not settled within `timeout` seconds (1800 by default), raises a `PipelineRunError`, the run with it (`error.run`).
- An element the pipeline failed on comes back as an artifact of type `process/error`.
- `refresh=True` computes everything again, what is unchanged too.

## The steps one by one

```python
run = pipelines.run(lineage, elements, scope="named:speech")
run = pipelines.wait_run(run.id, timeout=600)
run.is_complete(), run.is_error(), run.report

after = None
while True:
    page = pipelines.fetch_artifacts(lineage, "turns", scope="named:speech", after=after, length=1000)
    ...  # page.items
    after = page.next
    if after is None:
        break
```

A run of more than half an hour may be cut by the broker carrying it: send contents in batches a run gets through well within that.
