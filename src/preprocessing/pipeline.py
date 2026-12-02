"""Etapa 2 da pipeline: pré-processamento.

Operações (cada uma com sua justificativa no README):
0. Recorte da região de interesse (ROI) -> ignora o que está fora da área do exercício.
1. Redimensionamento mantendo a proporção  -> reduz custo e padroniza a entrada.
2. Espelhamento horizontal (webcam)        -> a pessoa se vê como num espelho.
3. Equalização de brilho com CLAHE         -> melhora a detecção em pouca luz.
4. Suavização Gaussiana (opcional)         -> reduz ruído de câmeras ruins.
5. Conversão BGR -> RGB                    -> o OpenCV lê em BGR, o MediaPipe espera RGB.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np


@dataclass
class PreprocessConfig:
    max_side: int = 640          # maior lado da imagem processada, em pixels
    mirror: bool = False
    use_clahe: bool = True
    clahe_clip: float = 2.0      # limite de contraste do CLAHE
    blur_kernel: int = 0         # 0 desliga; deve ser ímpar (3, 5, 7...)
    # Região de interesse em frações da imagem: (x0, y0, x1, y1). (0,0,1,1) = imagem toda.
    roi: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0)


@dataclass
class PreprocessResult:
    bgr: np.ndarray              # imagem preparada, usada para desenhar o resultado
    rgb: np.ndarray              # mesma imagem em RGB, enviada ao modelo
    scale: float                 # fator original (recortada) -> processada
    offset: tuple[int, int] = (0, 0)  # canto superior esquerdo do recorte na original
    steps: dict[str, np.ndarray] = field(default_factory=dict)  # para a visão comparativa


def resize_keep_aspect(image: np.ndarray, max_side: int) -> tuple[np.ndarray, float]:
    """Reduz a imagem para que o maior lado tenha `max_side` pixels.

    O mesmo fator é aplicado à largura e à altura, então a proporção é mantida
    (a pessoa não fica "esticada", o que distorceria os ângulos medidos).
    Imagens menores que `max_side` não são ampliadas.
    """
    h, w = image.shape[:2]
    scale = min(1.0, max_side / max(h, w))
    if scale == 1.0:
        return image, 1.0
    new_size = (round(w * scale), round(h * scale))
    # INTER_AREA é o método recomendado para reduzir imagens (menos serrilhado).
    return cv2.resize(image, new_size, interpolation=cv2.INTER_AREA), scale


def roi_to_pixels(roi: tuple[float, float, float, float], width: int, height: int
                  ) -> tuple[int, int, int, int]:
    """Converte a ROI de frações (0 a 1) para pixels, validando os limites."""
    x0, y0, x1, y1 = (min(max(v, 0.0), 1.0) for v in roi)
    if x1 - x0 < 0.1 or y1 - y0 < 0.1:
        raise ValueError("A região de interesse é pequena demais (mínimo 10% da imagem).")
    return round(x0 * width), round(y0 * height), round(x1 * width), round(y1 * height)


def crop_roi(image: np.ndarray, roi) -> tuple[np.ndarray, tuple[int, int]]:
    """Recorta a região de interesse. Retorna o recorte e o deslocamento (x, y)."""
    h, w = image.shape[:2]
    x0, y0, x1, y1 = roi_to_pixels(roi, w, h)
    return image[y0:y1, x0:x1], (x0, y0)


def apply_clahe(image: np.ndarray, clip_limit: float = 2.0) -> np.ndarray:
    """Equalização adaptativa de histograma aplicada só na luminância.

    Convertendo para LAB e mexendo apenas no canal L, o brilho e o contraste
    melhoram sem alterar as cores.
    """
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l_channel, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(8, 8))
    lab = cv2.merge((clahe.apply(l_channel), a, b))
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def preprocess(frame: np.ndarray, cfg: PreprocessConfig, keep_steps: bool = False
               ) -> PreprocessResult:
    if frame is None or frame.size == 0:
        raise ValueError("Quadro vazio recebido no pré-processamento.")
    if frame.ndim == 2:  # imagem em tons de cinza -> 3 canais
        frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)

    steps: dict[str, np.ndarray] = {}
    full_roi = tuple(cfg.roi) == (0.0, 0.0, 1.0, 1.0)
    if keep_steps:
        # Original inteira, com a ROI marcada, para a visão comparativa.
        preview, _ = resize_keep_aspect(frame, cfg.max_side)
        preview = preview.copy()
        if not full_roi:
            ph, pw = preview.shape[:2]
            x0, y0, x1, y1 = roi_to_pixels(cfg.roi, pw, ph)
            cv2.rectangle(preview, (x0, y0), (x1, y1), (0, 255, 255), 2)
        steps["original"] = preview

    offset = (0, 0)
    if not full_roi:
        frame, offset = crop_roi(frame, cfg.roi)
    image, scale = resize_keep_aspect(frame, cfg.max_side)

    if cfg.mirror:
        image = cv2.flip(image, 1)
    if cfg.use_clahe:
        image = apply_clahe(image, cfg.clahe_clip)
    if cfg.blur_kernel and cfg.blur_kernel >= 3:
        k = cfg.blur_kernel if cfg.blur_kernel % 2 == 1 else cfg.blur_kernel + 1
        image = cv2.GaussianBlur(image, (k, k), 0)
    if keep_steps:
        steps["processada"] = image.copy()

    rgb = np.ascontiguousarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
    return PreprocessResult(bgr=image, rgb=rgb, scale=scale, offset=offset, steps=steps)
