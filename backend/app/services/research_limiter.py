import math
import os
import threading
import time
from collections import deque


class ResearchRateLimitExceeded(Exception):
    def __init__(self, retry_after: int):
        self.retry_after = retry_after
        super().__init__("Research submission rate limit exceeded.")


class ResearchCapacityBusy(Exception):
    pass


class ResearchSlot:
    def __init__(self, limiter):
        self._limiter = limiter
        self._released = False

    def release(self) -> None:
        self._limiter._release(self)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.release()


class ResearchSubmissionLimiter:
    def __init__(
        self,
        submissions_per_minute: int = 2,
        window_seconds: int = 60,
        clock=time.monotonic,
    ):
        if submissions_per_minute < 1:
            raise ValueError("submissions_per_minute must be at least one.")
        if window_seconds < 1:
            raise ValueError("window_seconds must be at least one.")

        self.submissions_per_minute = submissions_per_minute
        self.window_seconds = window_seconds
        self._clock = clock
        self._lock = threading.Lock()
        self._submissions = {}
        self._active = 0

    def acquire(self, identity: str) -> ResearchSlot:
        now = self._clock()

        with self._lock:
            self._remove_expired_submissions(now)

            if self._active >= 1:
                raise ResearchCapacityBusy()

            submissions = self._submissions.setdefault(identity, deque())
            if len(submissions) >= self.submissions_per_minute:
                retry_after = max(
                    1,
                    math.ceil(self.window_seconds - (now - submissions[0])),
                )
                raise ResearchRateLimitExceeded(retry_after)

            submissions.append(now)
            self._active += 1
            return ResearchSlot(self)

    def _remove_expired_submissions(self, now: float) -> None:
        expired_identities = []
        for identity, submissions in self._submissions.items():
            while (
                submissions
                and now - submissions[0] >= self.window_seconds
            ):
                submissions.popleft()
            if not submissions:
                expired_identities.append(identity)

        for identity in expired_identities:
            del self._submissions[identity]

    def _release(self, slot: ResearchSlot) -> None:
        with self._lock:
            if slot._limiter is not self:
                raise ValueError("Research slot belongs to a different limiter.")
            if slot._released:
                return

            slot._released = True
            self._active -= 1


def _configured_submissions_per_minute() -> int:
    raw_value = os.getenv("RESEARCH_SUBMISSIONS_PER_MINUTE", "2")
    try:
        value = int(raw_value)
    except ValueError as exc:
        raise RuntimeError(
            "RESEARCH_SUBMISSIONS_PER_MINUTE must be a positive integer."
        ) from exc

    if value < 1:
        raise RuntimeError(
            "RESEARCH_SUBMISSIONS_PER_MINUTE must be a positive integer."
        )
    return value


research_limiter = ResearchSubmissionLimiter(
    submissions_per_minute=_configured_submissions_per_minute()
)
