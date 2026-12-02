"""Métricas de desempenho: tempo por etapa e quadros por segundo (FPS)."""
from __future__ import annotations

import time
from collections import defaultdict, deque
from contextlib import contextmanager


class PerformanceMeter:
    def __init__(self, window: int = 30):
        self._frame_times: deque[float] = deque(maxlen=window)  # janela móvel p/ FPS
        self._stage_totals: dict[str, float] = defaultdict(float)
        self._last_frame_ms: dict[str, float] = {}
        self.frames = 0

    @contextmanager
    def stage(self, name: str):
        """Mede o tempo de um bloco:  with meter.stage('inferencia'): ..."""
        start = time.perf_counter()
        yield
        elapsed = (time.perf_counter() - start) * 1000
        self._stage_totals[name] += elapsed
        self._last_frame_ms[name] = elapsed

    def end_frame(self) -> None:
        self.frames += 1
        self._frame_times.append(sum(self._last_frame_ms.values()))
        self._last_frame_ms = {}

    @property
    def fps(self) -> float:
        """FPS de processamento (só a pipeline, sem contar a exibição na tela)."""
        if not self._frame_times:
            return 0.0
        mean_ms = sum(self._frame_times) / len(self._frame_times)
        return 1000.0 / mean_ms if mean_ms > 0 else 0.0

    def summary(self) -> dict[str, float]:
        """Tempo médio (ms) de cada etapa e total."""
        if self.frames == 0:
            return {}
        out = {f"{k}_ms": v / self.frames for k, v in self._stage_totals.items()}
        out["total_ms"] = sum(out.values())
        out["fps_medio"] = 1000.0 / out["total_ms"] if out["total_ms"] > 0 else 0.0
        return out
