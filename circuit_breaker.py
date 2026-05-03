import time
import asyncio
from enum import Enum
from typing import Callable, Any

class BreakerState(Enum):
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"

class CircuitBreaker:
    def __init__(
        self,
        failure_threshold: int = 3,
        recovery_timeout: float = 10.0,
        expected_exception: type = Exception,
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception

        self._state = BreakerState.CLOSED
        self._failure_count = 0
        self._last_failure_time: float | None = None

    @property
    def state(self) -> BreakerState:
        if self._state == BreakerState.OPEN:
            # Check if recovery timeout has elapsed -> move to HALF_OPEN
            if time.monotonic() - self._last_failure_time >= self.recovery_timeout:
                self._state = BreakerState.HALF_OPEN
        return self._state

    def _on_success(self):
        self._failure_count = 0
        self._state = BreakerState.CLOSED

    def _on_failure(self):
        self._failure_count += 1
        self._last_failure_time = time.monotonic()
        if self._failure_count >= self.failure_threshold:
            self._state = BreakerState.OPEN

    async def call(self, func: Callable, *args, **kwargs) -> Any:
        if self.state == BreakerState.OPEN:
            raise CircuitOpenError(
                f"Circuit breaker is OPEN. "
                f"Retry after {self.recovery_timeout}s from last failure."
            )
        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except self.expected_exception as e:
            self._on_failure()
            raise e

class CircuitOpenError(Exception):
    """Raised when a call is attempted while the circuit breaker is OPEN."""
    pass