"""Etapa 3 da pipeline: estimativa de pose com MediaPipe Pose Landmarker.

O modelo devolve 33 pontos do corpo. Cada ponto tem:
- x, y: posição NORMALIZADA (0 a 1) em relação à largura/altura da imagem;
- z: profundidade relativa ao quadril (não usamos);
- visibility: confiança (0 a 1) de que o ponto está visível.

Este módulo só converte a saída do MediaPipe para um array NumPy (33 x 3)
com colunas [x, y, visibility]. A interpretação fica em `exercises.py`.
"""
from __future__ import annotations

import urllib.request
from pathlib import Path

import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

from src.config import POSE_MODELS, model_path


class ModelError(Exception):
    """Erro ao carregar ou baixar o modelo."""


def ensure_model(variant: str = "lite") -> Path:
    """Garante que o arquivo do modelo existe; baixa da fonte oficial se faltar."""
    if variant not in POSE_MODELS:
        raise ModelError(f"Variante de modelo desconhecida: {variant}")
    path = model_path(variant)
    if path.exists() and path.stat().st_size > 1_000_000:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        urllib.request.urlretrieve(POSE_MODELS[variant], path)
    except Exception as exc:  # sem internet, URL fora do ar etc.
        path.unlink(missing_ok=True)
        raise ModelError(
            "Não foi possível baixar o modelo de pose. Verifique a internet ou "
            f"baixe manualmente de {POSE_MODELS[variant]} e salve em {path}."
        ) from exc
    return path


class PoseEstimator:
    """Envolve o PoseLandmarker. Use `video=True` para vídeo/webcam e
    `video=False` para imagens soltas."""

    def __init__(self, variant: str = "lite", video: bool = True,
                 min_detection_conf: float = 0.5, min_tracking_conf: float = 0.5):
        path = ensure_model(variant)
        options = vision.PoseLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(path)),
            running_mode=vision.RunningMode.VIDEO if video else vision.RunningMode.IMAGE,
            num_poses=1,
            min_pose_detection_confidence=min_detection_conf,
            min_pose_presence_confidence=min_detection_conf,
            min_tracking_confidence=min_tracking_conf,
        )
        try:
            self._landmarker = vision.PoseLandmarker.create_from_options(options)
        except Exception as exc:
            raise ModelError(f"Falha ao carregar o modelo de pose: {exc}") from exc
        self.video = video
        self._last_ts = -1

    def detect(self, rgb: np.ndarray, timestamp_ms: int = 0) -> np.ndarray | None:
        """Retorna array (33, 3) [x, y, visibility] ou None se ninguém for detectado."""
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        if self.video:
            # O modo VIDEO exige timestamps estritamente crescentes.
            timestamp_ms = max(int(timestamp_ms), self._last_ts + 1)
            self._last_ts = timestamp_ms
            result = self._landmarker.detect_for_video(image, timestamp_ms)
        else:
            result = self._landmarker.detect(image)
        if not result.pose_landmarks:
            return None
        return np.array([[lm.x, lm.y, lm.visibility] for lm in result.pose_landmarks[0]],
                        dtype=np.float32)

    def close(self) -> None:
        self._landmarker.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
