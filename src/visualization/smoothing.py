"""Suavização temporal dos pontos com média móvel exponencial (EMA).

    p_suavizado(t) = alfa * p_medido(t) + (1 - alfa) * p_suavizado(t - 1)

- alfa próximo de 1: segue o modelo de perto (responde rápido, mas treme).
- alfa próximo de 0: muito estável, mas com atraso no movimento.

Quando a pessoa sai de cena, o histórico é zerado para não "arrastar" o
esqueleto da posição antiga até a nova.
"""
from __future__ import annotations

import numpy as np


class LandmarkSmoother:
    def __init__(self, alpha: float = 0.5):
        if not 0 < alpha <= 1:
            raise ValueError("alfa deve estar em (0, 1].")
        self.alpha = alpha
        self._state: np.ndarray | None = None

    def update(self, landmarks: np.ndarray | None) -> np.ndarray | None:
        if landmarks is None:
            self._state = None
            return None
        if self._state is None or self._state.shape != landmarks.shape:
            self._state = landmarks.astype(np.float32).copy()
        else:
            self._state = self.alpha * landmarks + (1 - self.alpha) * self._state
        return self._state.copy()

    def reset(self) -> None:
        self._state = None
