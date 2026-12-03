"""Etapa 5 da pipeline: representação gráfica dos resultados.

O resultado é montado em camadas sobre a imagem processada:
  camada 0: imagem
  camada 1: esqueleto discreto (linhas finas semitransparentes)
  camada 2: trajetória do ponto em movimento (rastro que some aos poucos)
  camada 3: goniômetro virtual na articulação:
            - linha de 0° (posição anatômica) tracejada
            - setor claro  = amplitude de referência (Marques, 2003)
            - setor forte  = amplitude atual
            - marcador     = maior amplitude alcançada na sessão
  camada 4: etiqueta com o nome do movimento e avisos
Transparência por mistura alfa:  saída = alfa*camada + (1-alfa)*fundo.
Os textos usam a fonte Inter (assets/fonts), para ter acentos e um
desenho mais suave que a fonte padrão do OpenCV.
"""
from __future__ import annotations

from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from src.config import FONTS_DIR
from src.visualization.coords import normalized_to_pixels

BODY_CONNECTIONS = [
    (11, 12), (11, 13), (13, 15), (12, 14), (14, 16),
    (11, 23), (12, 24), (23, 24),
    (23, 25), (25, 27), (24, 26), (26, 28),
]
BODY_POINTS = sorted({i for pair in BODY_CONNECTIONS for i in pair})

# Paleta suave (BGR). Equivalentes em hex no README.
CREAM = (234, 241, 244)      # #F4F1EA
INK = (58, 50, 36)           # #24323A
TEAL = (143, 157, 42)        # #2A9D8F  amplitude atual
TEAL_LIGHT = (220, 218, 168)  # #A8DADC  faixa de referência
CORAL = (81, 111, 231)       # #E76F51  maior amplitude da sessão
SAND = (106, 196, 233)       # #E9C46A  trajetória
WHITE = (250, 250, 250)


@lru_cache(maxsize=8)
def _font(size: int, bold: bool) -> ImageFont.ImageFont:
    name = "Inter-SemiBold.otf" if bold else "Inter-Regular.otf"
    try:
        return ImageFont.truetype(str(FONTS_DIR / name), size)
    except OSError:  # fonte ausente: usa a padrão (sem alguns acentos)
        return ImageFont.load_default(size=size)


def put_text(image: np.ndarray, text: str, org: tuple[int, int], size: int = 18,
             color=INK, bold: bool = False) -> None:
    """Escreve texto com a fonte Inter. `org` é o canto superior esquerdo.

    O OpenCV não desenha acentos; por isso só o pedaço da imagem onde vai o
    texto é convertido para PIL, desenhado e devolvido.
    """
    font = _font(size, bold)
    x, y = org
    left, top, right, bottom = font.getbbox(text)
    w, h = right + 2, bottom + 4
    H, W = image.shape[:2]
    x1, y1, x2, y2 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x2 <= x1 or y2 <= y1:
        return
    roi = image[y1:y2, x1:x2]
    pil = Image.fromarray(cv2.cvtColor(roi, cv2.COLOR_BGR2RGB))
    ImageDraw.Draw(pil).text((x - x1, y - y1), text, font=font, fill=tuple(reversed(color)))
    image[y1:y2, x1:x2] = cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2BGR)


def text_size(text: str, size: int = 18, bold: bool = False) -> tuple[int, int]:
    left, top, right, bottom = _font(size, bold).getbbox(text)
    return right, bottom


def overlay_rect(image: np.ndarray, top_left, bottom_right, color, alpha: float) -> None:
    """Retângulo semitransparente (mistura alfa) direto em `image`."""
    x1, y1 = max(top_left[0], 0), max(top_left[1], 0)
    x2, y2 = min(bottom_right[0], image.shape[1]), min(bottom_right[1], image.shape[0])
    if x2 <= x1 or y2 <= y1:
        return
    roi = image[y1:y2, x1:x2]
    cv2.addWeighted(np.full_like(roi, color), alpha, roi, 1 - alpha, 0, dst=roi)


def draw_tag(image: np.ndarray, text: str, org=(12, 12), size: int = 16,
             fg=INK, bg=CREAM, alpha: float = 0.85) -> None:
    """Etiqueta pequena com fundo claro semitransparente."""
    tw, th = text_size(text, size, bold=True)
    pad = 8
    overlay_rect(image, org, (org[0] + tw + 2 * pad, org[1] + th + 2 * pad), bg, alpha)
    put_text(image, text, (org[0] + pad, org[1] + pad - 2), size, fg, bold=True)


def draw_message(image: np.ndarray, text: str) -> None:
    """Aviso discreto na parte de baixo da imagem."""
    h = image.shape[0]
    draw_tag(image, text, org=(12, h - 44), size=15, fg=WHITE, bg=INK, alpha=0.7)


def draw_skeleton(image: np.ndarray, landmarks: np.ndarray, min_visibility: float,
                  highlight: tuple[int, int, int] | None = None) -> None:
    """Esqueleto discreto: linhas finas brancas a 60% de opacidade."""
    h, w = image.shape[:2]
    pts = normalized_to_pixels(landmarks, w, h)
    vis = landmarks[:, 2]
    layer = image.copy()
    hl = set()
    if highlight:
        a, b, c = highlight
        hl = {(a, b), (b, a), (b, c), (c, b)}
    for i, j in BODY_CONNECTIONS:
        if vis[i] < min_visibility or vis[j] < min_visibility:
            continue
        color, width = (TEAL, 4) if (i, j) in hl else (WHITE, 2)
        cv2.line(layer, tuple(pts[i]), tuple(pts[j]), color, width, cv2.LINE_AA)
    for i in BODY_POINTS:
        if vis[i] >= min_visibility:
            cv2.circle(layer, tuple(pts[i]), 4, WHITE, -1, cv2.LINE_AA)
    cv2.addWeighted(layer, 0.6, image, 0.4, 0, dst=image)


def draw_trajectory(image: np.ndarray, trail: list[tuple[float, float]], color=SAND) -> None:
    """Rastro do ponto em movimento: mais fino e transparente quanto mais antigo."""
    if len(trail) < 2:
        return
    h, w = image.shape[:2]
    pts = normalized_to_pixels(np.asarray(trail, dtype=np.float32), w, h)
    layer = image.copy()
    n = len(pts)
    for i in range(1, n):
        thickness = max(1, int(1 + 3 * i / n))
        cv2.line(layer, tuple(pts[i - 1]), tuple(pts[i]), color, thickness, cv2.LINE_AA)
    cv2.addWeighted(layer, 0.7, image, 0.3, 0, dst=image)
    cv2.circle(image, tuple(pts[-1]), 5, color, -1, cv2.LINE_AA)


def _dashed_line(image, p1, p2, color, thickness=1, dash=8):
    p1, p2 = np.asarray(p1, float), np.asarray(p2, float)
    length = np.linalg.norm(p2 - p1)
    if length < 1:
        return
    direction = (p2 - p1) / length
    for s in np.arange(0, length, dash * 2):
        a = p1 + direction * s
        b = p1 + direction * min(s + dash, length)
        cv2.line(image, tuple(a.astype(int)), tuple(b.astype(int)), color, thickness, cv2.LINE_AA)


def goniometer_geometry(landmarks: np.ndarray, joint: tuple[int, int, int], mode: str,
                        width: int, height: int):
    """Calcula, em pixels, o vértice, a direção de 0° e o sentido de rotação.

    - modo "suplementar": 0° é o prolongamento do segmento proximal (A -> B
      continuado além de B). Ex.: joelho esticado = perna na linha da coxa.
    - modo "direto": 0° é a direção B -> A (braço junto ao tronco).
    O sentido (+1 ou -1) vem do produto vetorial entre a linha de 0° e o
    segmento distal B -> C, para o arco abrir para o lado certo.
    """
    pts = normalized_to_pixels(landmarks, width, height).astype(float)
    a, b, c = (pts[i] for i in joint)
    zero = (b - a) if mode == "suplementar" else (a - b)
    distal = c - b
    start = float(np.degrees(np.arctan2(zero[1], zero[0])))
    cross = zero[0] * distal[1] - zero[1] * distal[0]
    sign = 1.0 if cross >= 0 else -1.0
    radius = int(max(28, 0.45 * min(np.linalg.norm(a - b), np.linalg.norm(c - b))))
    return b.astype(int), zero, start, sign, radius


def draw_goniometer(image: np.ndarray, landmarks: np.ndarray, joint: tuple[int, int, int],
                    mode: str, rom: float, reference: float, best: float) -> None:
    """Goniômetro virtual desenhado na articulação (ver docstring do módulo)."""
    h, w = image.shape[:2]
    center, zero, start, sign, radius = goniometer_geometry(landmarks, joint, mode, w, h)
    c = tuple(int(v) for v in center)

    layer = image.copy()
    # faixa de referência (setor claro)
    cv2.ellipse(layer, c, (radius, radius), 0, start, start + sign * reference,
                TEAL_LIGHT, -1, cv2.LINE_AA)
    cv2.addWeighted(layer, 0.35, image, 0.65, 0, dst=image)
    layer = image.copy()
    # amplitude atual (setor forte)
    cv2.ellipse(layer, c, (radius, radius), 0, start, start + sign * max(rom, 0),
                TEAL, -1, cv2.LINE_AA)
    cv2.addWeighted(layer, 0.55, image, 0.45, 0, dst=image)
    cv2.ellipse(image, c, (radius, radius), 0, start, start + sign * reference,
                TEAL_LIGHT, 1, cv2.LINE_AA)

    # linha de 0° tracejada
    unit = zero / (np.linalg.norm(zero) + 1e-9)
    _dashed_line(image, center, center + unit * radius * 1.25, WHITE, 1)

    # marcador da maior amplitude da sessão
    if best > 0:
        ang = np.radians(start + sign * best)
        tip = center + np.array([np.cos(ang), np.sin(ang)]) * radius * 1.12
        base = center + np.array([np.cos(ang), np.sin(ang)]) * radius * 0.85
        cv2.line(image, tuple(base.astype(int)), tuple(tip.astype(int)), CORAL, 3, cv2.LINE_AA)

    # valor atual perto da articulação
    label = f"{rom:.0f}°"
    mid = np.radians(start + sign * max(rom, 0) / 2)
    pos = center + np.array([np.cos(mid), np.sin(mid)]) * (radius + 14)
    tw, th = text_size(label, 20, bold=True)
    x = int(np.clip(pos[0] - tw / 2, 4, w - tw - 4))
    y = int(np.clip(pos[1] - th / 2, 4, h - th - 4))
    draw_tag(image, label, (x - 6, y - 6), size=20, fg=INK, bg=CREAM, alpha=0.85)


def compose_comparison(original: np.ndarray, processed: np.ndarray,
                       result: np.ndarray) -> np.ndarray:
    """Original | pré-processada | resultado lado a lado, com rótulos discretos."""
    h = result.shape[0]
    panels = []
    for img, label in ((original, "Original"), (processed, "Pré-processada"),
                       (result, "Resultado")):
        if img.shape[0] != h:
            scale = h / img.shape[0]
            img = cv2.resize(img, (round(img.shape[1] * scale), h))
        img = img.copy()
        draw_tag(img, label, org=(10, h - 40), size=14)
        panels.append(img)
    sep = np.full((h, 4, 3), CREAM, dtype=np.uint8)
    return np.hstack([panels[0], sep, panels[1], sep, panels[2]])
