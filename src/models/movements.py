"""Etapa 4 da pipeline: interpretação da pose como goniometria.

Transforma os pontos do corpo em amplitude de movimento (ADM), em graus,
seguindo a convenção da goniometria clínica: 0° = posição anatômica.

1. Ângulo interno da articulação (vértice B entre os segmentos BA e BC).
2. Conversão para ADM:
   - "suplementar": ADM = 180° - ângulo interno.
     Ex.: joelho esticado -> ângulo interno ~180° -> ADM ~0° de flexão.
   - "direto": ADM = ângulo interno.
     Ex.: ombro com o braço junto ao corpo -> ~0°; braço para cima -> ~180°.
3. Acompanhamento das tentativas: cada vez que o paciente sai do repouso,
   chega a um pico e volta, registramos o pico (a maior ADM daquela tentativa).

Valores de referência: MARQUES, A. P. Manual de goniometria. 2. ed.
Barueri: Manole, 2003. São médias populacionais; NÃO definem o que é
normal para um paciente específico.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

# Índices dos pontos do MediaPipe Pose
L_SHOULDER, R_SHOULDER = 11, 12
L_ELBOW, R_ELBOW = 13, 14
L_WRIST, R_WRIST = 15, 16
L_HIP, R_HIP = 23, 24
L_KNEE, R_KNEE = 25, 26
L_ANKLE, R_ANKLE = 27, 28


@dataclass(frozen=True)
class MovementSpec:
    name: str
    left: tuple[int, int, int]    # (A, vértice B, C) do lado esquerdo
    right: tuple[int, int, int]
    mode: str                     # "suplementar" ou "direto"
    reference: float              # ADM de referência (graus), Marques (2003)
    camera: str                   # orientação para posicionar a câmera
    track: int = 2                # ponto da trinca que desenha a trajetória


MOVEMENTS: dict[str, MovementSpec] = {
    "Flexão de joelho": MovementSpec(
        "Flexão de joelho", (L_HIP, L_KNEE, L_ANKLE), (R_HIP, R_KNEE, R_ANKLE),
        "suplementar", 140,
        "Paciente de lado para a câmera (sentado ou deitado), perna inteira visível."),
    "Flexão de cotovelo": MovementSpec(
        "Flexão de cotovelo", (L_SHOULDER, L_ELBOW, L_WRIST), (R_SHOULDER, R_ELBOW, R_WRIST),
        "suplementar", 145,
        "Paciente de lado para a câmera, braço inteiro visível."),
    "Flexão de quadril": MovementSpec(
        "Flexão de quadril", (L_SHOULDER, L_HIP, L_KNEE), (R_SHOULDER, R_HIP, R_KNEE),
        "suplementar", 125,
        "Paciente deitado de costas, de lado para a câmera, joelho fletido."),
    "Flexão de ombro": MovementSpec(
        "Flexão de ombro", (L_HIP, L_SHOULDER, L_ELBOW), (R_HIP, R_SHOULDER, R_ELBOW),
        "direto", 180,
        "Paciente de lado para a câmera, elevando o braço à frente."),
    "Abdução de ombro": MovementSpec(
        "Abdução de ombro", (L_HIP, L_SHOULDER, L_ELBOW), (R_HIP, R_SHOULDER, R_ELBOW),
        "direto", 180,
        "Paciente de frente para a câmera, elevando o braço pela lateral."),
}

SIDES = {"Automático": None, "Esquerdo": "left", "Direito": "right"}


def joint_angle(a, b, c) -> float:
    """Ângulo ABC em graus (0 a 180), com vértice em B.

    cos(θ) = (BA · BC) / (|BA| |BC|)
    """
    ba = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    bc = np.asarray(c, dtype=float) - np.asarray(b, dtype=float)
    norm = np.linalg.norm(ba) * np.linalg.norm(bc)
    if norm < 1e-9:
        return float("nan")
    cos_theta = np.clip(np.dot(ba, bc) / norm, -1.0, 1.0)
    return float(np.degrees(np.arccos(cos_theta)))


def to_rom(spec: MovementSpec, inner_angle: float) -> float:
    """Converte o ângulo interno em amplitude de movimento (ADM)."""
    return 180.0 - inner_angle if spec.mode == "suplementar" else inner_angle


def side_name(spec: MovementSpec, joint: tuple[int, int, int]) -> str:
    return "Esquerdo" if joint == spec.left else "Direito"


def pick_side(landmarks: np.ndarray, spec: MovementSpec, min_visibility: float,
              prefer: tuple[int, int, int] | None = None, margin: float = 0.1
              ) -> tuple[tuple[int, int, int], float] | None:
    """Escolhe o lado mais visível; só troca de lado com margem clara."""
    scores = {side: float(np.mean(landmarks[list(side), 2])) for side in (spec.left, spec.right)}
    side = max(scores, key=scores.get)
    if prefer in scores and scores[prefer] >= scores[side] - margin:
        side = prefer
    if scores[side] < min_visibility:
        return None
    return side, scores[side]


def measure(landmarks: np.ndarray, spec: MovementSpec, aspect: float,
            min_visibility: float = 0.5, prefer: tuple[int, int, int] | None = None,
            force_side: str | None = None) -> tuple[float, tuple[int, int, int]] | None:
    """Mede a ADM do movimento. Retorna (ADM em graus, trinca usada) ou None.

    `aspect` = largura / altura. x e y vêm normalizados por medidas diferentes;
    multiplicar x pela proporção devolve a geometria real da imagem.
    `force_side` = "left" ou "right" mede sempre o lado escolhido.
    """
    if force_side in ("left", "right"):
        side = spec.left if force_side == "left" else spec.right
        if float(np.mean(landmarks[list(side), 2])) < min_visibility:
            return None
    else:
        chosen = pick_side(landmarks, spec, min_visibility, prefer)
        if chosen is None:
            return None
        side = chosen[0]
    pts = landmarks[list(side), :2].astype(float).copy()
    pts[:, 0] *= aspect
    inner = joint_angle(pts[0], pts[1], pts[2])
    if np.isnan(inner):
        return None
    return to_rom(spec, inner), side


@dataclass
class RomTracker:
    """Acompanha a ADM ao longo do tempo e separa as tentativas.

    Uma tentativa começa quando a ADM passa do limiar de início e termina
    quando volta abaixo do limiar de fim (histerese: o limiar de fim é
    metade do de início, para o tremor não abrir e fechar tentativas).
    """
    start_threshold: float = 20.0
    session_max: float = 0.0
    peaks: list[float] = field(default_factory=list)      # pico de cada tentativa
    durations: list[float] = field(default_factory=list)  # duração (s) de cada tentativa
    moving: bool = False
    _peak: float = 0.0
    _start_ms: float | None = None

    @property
    def end_threshold(self) -> float:
        return self.start_threshold / 2

    @property
    def attempts(self) -> int:
        return len(self.peaks)

    def update(self, rom: float | None, timestamp_ms: float | None = None) -> float | None:
        """Atualiza com a ADM do quadro. Retorna o pico quando uma tentativa termina."""
        if rom is None or np.isnan(rom):
            return None
        rom = max(rom, 0.0)
        self.session_max = max(self.session_max, rom)
        if not self.moving and rom > self.start_threshold:
            self.moving, self._peak, self._start_ms = True, rom, timestamp_ms
        elif self.moving:
            self._peak = max(self._peak, rom)
            if rom < self.end_threshold:
                self.moving = False
                self.peaks.append(self._peak)
                if self._start_ms is not None and timestamp_ms is not None:
                    self.durations.append((timestamp_ms - self._start_ms) / 1000)
                return self._peak
        return None

    def best_peak(self) -> float:
        """Maior pico entre as tentativas concluídas (ou o máximo da sessão)."""
        return max(self.peaks) if self.peaks else self.session_max
