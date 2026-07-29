from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict


class LoginRateLimiter:
    """Limitador en memoria por dirección remota para el endpoint de acceso."""

    def __init__(self, attempts: int = 12, window_seconds: int = 900):
        self.attempts = max(3, int(attempts))
        self.window_seconds = max(60, int(window_seconds))
        self._failures: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, key: str, now: float) -> Deque[float]:
        queue = self._failures[key]
        threshold = now - self.window_seconds
        while queue and queue[0] < threshold:
            queue.popleft()
        if not queue:
            self._failures.pop(key, None)
            queue = self._failures[key]
        return queue

    def is_blocked(self, key: str) -> bool:
        normalized = str(key or "unknown").strip() or "unknown"
        now = time.monotonic()
        with self._lock:
            return len(self._prune(normalized, now)) >= self.attempts

    def register_failure(self, key: str) -> int:
        normalized = str(key or "unknown").strip() or "unknown"
        now = time.monotonic()
        with self._lock:
            queue = self._prune(normalized, now)
            queue.append(now)
            return len(queue)

    def register_success(self, key: str) -> None:
        normalized = str(key or "unknown").strip() or "unknown"
        with self._lock:
            self._failures.pop(normalized, None)
