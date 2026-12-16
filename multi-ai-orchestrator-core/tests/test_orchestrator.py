import os
import sqlite3
import tempfile
import time
import unittest
from concurrent.futures import ProcessPoolExecutor

from orchestrator import (AllProvidersFailed, LeaseHeld, LeaseLost,
                          Orchestrator, Store, Task)


def try_acquire(path):
    try:
        Store(path).acquire("shared", "worker")
        return True
    except LeaseHeld:
        return False


def boom(_prompt):
    raise RuntimeError("down")


class OrchestratorTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "t.db")
        self.store = Store(self.path)
        self.engine = Orchestrator(self.store)
        self.engine.register("bad", boom)
        self.engine.register("good", str.upper)

    def test_only_one_process_wins_the_lease(self):
        with ProcessPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sum(pool.map(try_acquire, [self.path] * 8)), 1)

    def test_fallback_is_recorded(self):
        result = self.engine.run(Task("1", "r", "hi", ["bad", "good"]))
        self.assertEqual((result["agent"], result["output"]), ("good", "HI"))
        self.assertEqual(self.store.report(), [("r", "bad", 1, 0), ("r", "good", 1, 1)])

    def test_all_failures_raise_and_release(self):
        with self.assertRaises(AllProvidersFailed):
            self.engine.run(Task("1", "r", "hi", ["bad"]))
        self.store.acquire("r", "next")

    def test_expired_lease_discards_output(self):
        engine = Orchestrator(self.store, ttl=0.05)
        engine.register("slow", lambda p: time.sleep(0.1) or p)
        with self.assertRaises(LeaseLost):
            engine.run(Task("1", "r", "hi", ["slow"]))

    def test_tampering_breaks_the_chain(self):
        self.engine.run(Task("1", "r", "hi", ["bad", "good"]))
        self.assertTrue(self.store.verify_chain())
        db = sqlite3.connect(self.path)
        with db:
            db.execute("UPDATE events SET status = 'SUCCESS' WHERE seq = 1")
        db.close()
        self.assertFalse(self.store.verify_chain())


if __name__ == "__main__":
    unittest.main()
