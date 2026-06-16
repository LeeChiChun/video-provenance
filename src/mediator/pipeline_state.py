import time
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class PipelineState:
    """Accumulates timing data and intermediate artifacts within one pipeline run."""

    timings: dict[str, float] = field(default_factory=dict)
    artifacts: dict[str, object] = field(default_factory=dict)
    _checkpoints: dict[str, float] = field(default_factory=dict, repr=False)

    def start(self, label: str) -> None:
        self._checkpoints[label] = time.perf_counter()

    def stop(self, label: str) -> float:
        elapsed = time.perf_counter() - self._checkpoints.pop(label, time.perf_counter())
        self.timings[label] = elapsed
        print(f"  [timing] {label}: {elapsed:.3f}s")
        return elapsed

    def set(self, key: str, value: object) -> None:
        self.artifacts[key] = value

    def get(self, key: str) -> object:
        return self.artifacts.get(key)
