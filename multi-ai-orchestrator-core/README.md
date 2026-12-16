# Multi-AI Orchestrator Core

Coordinates several LLM providers working on shared resources: **exclusive leases**, **ordered fallback** and a **hash-chained audit log** in SQLite. Python standard library only.

```mermaid
sequenceDiagram
  participant O as Orchestrator
  participant S as Store (SQLite)
  participant A as Primary
  participant B as Fallback
  O->>S: acquire(resource)
  O->>A: prompt
  A--xO: error or timeout
  O->>S: record FAILED
  O->>B: prompt
  B-->>O: output
  O->>S: still holding the lease?
  O->>S: record SUCCESS + SHA-256
  O->>S: release
```

## Run it

```bash
python3 demo.py                   # offline demo, simulated providers
python3 -m unittest discover -s tests -t .
docker compose run --rm demo      # same demo in a container
```

## Plugging in a real model

A provider is any `Callable[[str], str]`:

```python
engine.register("my-model", lambda prompt: client.generate(prompt))
```

Vendor adapters are deliberately not included, so the core has no SDK or API-key dependency.

## Design decisions

- **Atomic check-and-set** with `BEGIN IMMEDIATE`, verified by a multi-process test.
- **Tokenised leases with TTL**: only the holder releases, and a result arriving after expiry is discarded.
- **Hash chain**: edited or removed rows are detected by `verify_chain()`.

## Limits

One host, one database file. Multiple hosts need a networked coordinator. The hash chain does not detect a truncated tail unless the last hash is stored elsewhere.
