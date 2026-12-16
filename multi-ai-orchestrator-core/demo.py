"""Offline demo with simulated providers: no API keys, no network."""

import os
import tempfile

from orchestrator import LeaseHeld, Orchestrator, Store, Task


def rate_limited(_prompt: str) -> str:
    raise TimeoutError("simulated HTTP 429")


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        store = Store(os.path.join(folder, "demo.db"))
        engine = Orchestrator(store)
        engine.register("primary", rate_limited)
        engine.register("secondary", lambda prompt: f"[simulated] plan for: {prompt}")

        print("1) Fallback")
        task = Task("ARCH-001", "routes.json", "edge routing table", ["primary", "secondary"])
        print("  ", engine.run(task)["agent"], "answered after the primary failed")

        print("2) Exclusive lease")
        token = store.acquire("state.json", "agent-a")
        try:
            store.acquire("state.json", "agent-b")
        except LeaseHeld as blocked:
            print("   blocked:", blocked)
        store.release("state.json", token)

        print("3) Audit")
        for row in store.report():
            print("   resource=%s agent=%s attempts=%d successes=%d" % row)
        print("   hash chain intact:", store.verify_chain())


if __name__ == "__main__":
    main()
