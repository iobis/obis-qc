import time
from contextlib import contextmanager, nullcontext
from typing import Dict, Iterator, List, Optional


class Timings:
    """Accumulates wall-clock time per named stage, e.g. across QC batches.

    Stages are kept in the order they were first seen. Stage times are not nested,
    so they can be summed into a total.
    """

    def __init__(self) -> None:
        self.seconds: Dict[str, float] = {}

    @contextmanager
    def measure(self, stage: str) -> Iterator[None]:
        start = time.perf_counter()
        try:
            yield
        finally:
            self.add(stage, time.perf_counter() - start)

    def add(self, stage: str, seconds: float) -> None:
        self.seconds[stage] = self.seconds.get(stage, 0.0) + seconds

    def merge(self, other: "Timings") -> None:
        for stage, seconds in other.seconds.items():
            self.add(stage, seconds)

    @property
    def total(self) -> float:
        return sum(self.seconds.values())

    def summary_lines(self, total: Optional[float] = None) -> List[str]:
        """One line per stage, slowest first, with seconds and share of total."""
        total = self.total if total is None else total
        width = max((len(stage) for stage in self.seconds), default=0)
        lines = []
        for stage, seconds in sorted(self.seconds.items(), key=lambda item: -item[1]):
            share = seconds / total * 100 if total > 0 else 0.0
            lines.append(f"{stage:<{width}}  {seconds:8.2f}s  {share:5.1f}%")
        return lines


def measure(timings: Optional[Timings], stage: str):
    """Time a block into timings, or do nothing if timings is None."""
    if timings is None:
        return nullcontext()
    return timings.measure(stage)
