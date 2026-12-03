"""Mapeamento de coordenadas entre os três espaços do sistema.

1. Espaço do MODELO: x, y normalizados entre 0 e 1.
2. Espaço da IMAGEM PROCESSADA: pixels da imagem redimensionada (w x h).
3. Espaço da IMAGEM ORIGINAL: pixels do quadro antes do recorte (ROI) e do
   redimensionamento.

    pixel_processado = normalizado * (w, h)                       (escala)
    pixel_original   = pixel_processado / escala + deslocamento   (escala + translação)

A interface (Streamlit) exibe a imagem processada ajustada à largura da
coluna, mantendo a proporção; o navegador aplica essa última escala
uniforme, então os desenhos continuam alinhados.
"""
from __future__ import annotations

import numpy as np


def normalized_to_pixels(landmarks: np.ndarray, width: int, height: int) -> np.ndarray:
    """(N, >=2) normalizado -> (N, 2) inteiros em pixels da imagem processada."""
    pts = landmarks[:, :2] * np.array([width, height], dtype=np.float32)
    return np.round(pts).astype(np.int32)


def processed_to_original(points_px: np.ndarray, scale: float,
                          offset: tuple[int, int] = (0, 0)) -> np.ndarray:
    """Pixels da imagem processada -> pixels da imagem original.

    Desfaz o redimensionamento (divide pela escala) e o recorte da ROI
    (soma o deslocamento do canto do recorte).
    """
    if scale <= 0:
        raise ValueError("A escala deve ser positiva.")
    return np.round(points_px / scale + np.asarray(offset)).astype(np.int32)
