"""Provider fallback chain executed under an exclusive lease."""

import hashlib
from dataclasses import dataclass
from typing import Callable, Dict, Sequence

from .store import Store

Provider = Callable[[str], str]


class AllProvidersFailed(Exception):
    pass


class LeaseLost(Exception):
    """The lease expired while a provider was still working: discard the output."""


@dataclass(frozen=True)
class Task:
    task_id: str
    resource: str
    prompt: str
    providers: Sequence[str]  # in order of preference


class Orchestrator:
    def __init__(self, store: Store, ttl: float = 300):
        self.store = store
        self.ttl = ttl
        self._providers: Dict[str, Provider] = {}

    def register(self, name: str, provider: Provider) -> None:
        self._providers[name] = provider

    def run(self, task: Task) -> dict:
        unknown = [p for p in task.providers if p not in self._providers]
        if unknown:
            raise KeyError(f"unregistered providers: {unknown}")

        token = self.store.acquire(task.resource, task.task_id, self.ttl)
        try:
            for name in task.providers:
                try:
                    output = self._providers[name](task.prompt)
                except Exception as error:  # any provider failure moves to the next one
                    self.store.record(task.task_id, task.resource, name, "FAILED", type(error).__name__)
                    continue
                if not self.store.holds(task.resource, token):
                    self.store.record(task.task_id, task.resource, name, "LEASE_LOST")
                    raise LeaseLost(task.resource)
                digest = hashlib.sha256(output.encode("utf-8")).hexdigest()
                self.store.record(task.task_id, task.resource, name, "SUCCESS", digest)
                return {"task_id": task.task_id, "agent": name, "output": output, "sha256": digest}
            raise AllProvidersFailed(task.task_id)
        finally:
            self.store.release(task.resource, token)
