import sys
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.research_limiter import (  # noqa: E402
    ResearchCapacityBusy,
    ResearchRateLimitExceeded,
    ResearchSubmissionLimiter,
)


class TestResearchSubmissionLimiter(unittest.TestCase):
    def test_rate_limit_retry_after_and_identity_isolation(self):
        now = [100.0]
        limiter = ResearchSubmissionLimiter(
            submissions_per_minute=2,
            window_seconds=60,
            clock=lambda: now[0],
        )

        first = limiter.acquire("user:alice")
        first.release()
        second = limiter.acquire("user:alice")
        second.release()
        other_identity = limiter.acquire("ip:192.0.2.5")
        other_identity.release()

        with self.assertRaises(ResearchRateLimitExceeded) as raised:
            limiter.acquire("user:alice")
        self.assertEqual(raised.exception.retry_after, 60)

        now[0] += 60
        expired = limiter.acquire("user:alice")
        expired.release()

    def test_capacity_is_global_and_slot_release_is_idempotent(self):
        limiter = ResearchSubmissionLimiter()
        slot = limiter.acquire("user:alice")

        with self.assertRaises(ResearchCapacityBusy):
            limiter.acquire("ip:192.0.2.5")

        slot.release()
        slot.release()
        replacement = limiter.acquire("ip:192.0.2.5")
        replacement.release()

    def test_capacity_is_thread_safe(self):
        limiter = ResearchSubmissionLimiter(submissions_per_minute=10)
        start = threading.Barrier(8)
        release = threading.Event()

        def attempt(identity):
            start.wait()
            try:
                slot = limiter.acquire(identity)
            except ResearchCapacityBusy:
                return False
            release.wait(timeout=2)
            slot.release()
            return True

        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = [
                executor.submit(attempt, f"user:{index}")
                for index in range(8)
            ]
            results = [future.result(timeout=3) for future in futures]

        self.assertEqual(sum(results), 1)

    def test_context_manager_releases_after_execution_failure(self):
        limiter = ResearchSubmissionLimiter()

        with self.assertRaises(RuntimeError):
            with limiter.acquire("user:alice"):
                raise RuntimeError("offline test failure")

        slot = limiter.acquire("user:alice")
        slot.release()


if __name__ == "__main__":
    unittest.main()
