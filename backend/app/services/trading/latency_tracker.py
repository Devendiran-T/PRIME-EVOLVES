"""In-memory bounded execution latency & reliability tracker for trade entry profiling."""

from collections import deque
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from threading import Lock


@dataclass(frozen=True)
class ExecutionTrace:
    public_trade_id: str
    symbol: str
    market_type: str
    direction: str
    expiry_mode: str
    validation_ms: float
    provider_ms: float
    db_ms: float
    ack_ms: float
    total_ms: float
    recorded_at: str


class ExecutionLatencyTracker:
    """Thread-safe bounded ring buffer of trade execution stage latencies and counters."""

    def __init__(self, max_traces: int = 200) -> None:
        self._lock = Lock()
        self._traces: deque[ExecutionTrace] = deque(maxlen=max_traces)
        self._counters: dict[str, int] = {
            "duplicate": 0,
            "rejection": 0,
            "timeout": 0,
            "unknown": 0,
        }

    def record_event(self, kind: str) -> None:
        with self._lock:
            self._counters[kind] = self._counters.get(kind, 0) + 1

    def record(
        self,
        *,
        public_trade_id: str,
        symbol: str,
        market_type: str,
        direction: str,
        expiry_mode: str,
        validation_ms: float,
        provider_ms: float,
        db_ms: float,
        ack_ms: float,
        total_ms: float,
    ) -> ExecutionTrace:
        trace = ExecutionTrace(
            public_trade_id=public_trade_id,
            symbol=symbol,
            market_type=market_type,
            direction=direction,
            expiry_mode=expiry_mode,
            validation_ms=round(validation_ms, 3),
            provider_ms=round(provider_ms, 3),
            db_ms=round(db_ms, 3),
            ack_ms=round(ack_ms, 3),
            total_ms=round(total_ms, 3),
            recorded_at=datetime.now(timezone.utc).isoformat(),
        )
        with self._lock:
            self._traces.append(trace)
        return trace

    def summary(self, limit: int = 25) -> dict:
        with self._lock:
            items = list(self._traces)
            counters = dict(self._counters)

        if not items:
            return {
                "sample_count": 0,
                "avg_total_ms": 0.0,
                "p50_total_ms": 0.0,
                "p95_total_ms": 0.0,
                "p99_total_ms": 0.0,
                "avg_validation_ms": 0.0,
                "avg_provider_ms": 0.0,
                "avg_db_ms": 0.0,
                "avg_ack_ms": 0.0,
                "duplicate_count": counters.get("duplicate", 0),
                "rejection_count": counters.get("rejection", 0),
                "timeout_count": counters.get("timeout", 0),
                "unknown_count": counters.get("unknown", 0),
                "recent_traces": [],
            }

        totals = sorted(t.total_ms for t in items)
        n = len(items)
        p50_idx = min(n - 1, int(0.50 * (n - 1)))
        p95_idx = min(n - 1, int(0.95 * (n - 1)))
        p99_idx = min(n - 1, int(0.99 * (n - 1)))

        return {
            "sample_count": n,
            "avg_total_ms": round(sum(t.total_ms for t in items) / n, 3),
            "p50_total_ms": round(totals[p50_idx], 3),
            "p95_total_ms": round(totals[p95_idx], 3),
            "p99_total_ms": round(totals[p99_idx], 3),
            "avg_validation_ms": round(sum(t.validation_ms for t in items) / n, 3),
            "avg_provider_ms": round(sum(t.provider_ms for t in items) / n, 3),
            "avg_db_ms": round(sum(t.db_ms for t in items) / n, 3),
            "avg_ack_ms": round(sum(t.ack_ms for t in items) / n, 3),
            "duplicate_count": counters.get("duplicate", 0),
            "rejection_count": counters.get("rejection", 0),
            "timeout_count": counters.get("timeout", 0),
            "unknown_count": counters.get("unknown", 0),
            "recent_traces": [asdict(t) for t in reversed(items[-limit:])],
        }

    def clear(self) -> None:
        with self._lock:
            self._traces.clear()
            for k in self._counters:
                self._counters[k] = 0


execution_latency_tracker = ExecutionLatencyTracker()
