"""Junta todas as etapas da pipeline em um único objeto.

    quadro BGR -> pré-processamento -> pose (MediaPipe) -> suavização
               -> ADM (goniometria) + tentativas -> desenho em camadas -> resultado

Usado pela interface (app.py) e pelo script de avaliação (scripts/evaluate.py),
para a avaliação medir exatamente o que o usuário vê.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

import numpy as np

from src.metrics.performance import PerformanceMeter
from src.models.movements import MOVEMENTS, SIDES, RomTracker, measure, side_name
from src.models.pose_estimator import PoseEstimator
from src.preprocessing.pipeline import PreprocessConfig, preprocess
from src.visualization import draw
from src.visualization.smoothing import LandmarkSmoother


@dataclass
class AnalyzerConfig:
    movement: str = "Flexão de joelho"
    side: str = "Automático"                 # "Automático" | "Esquerdo" | "Direito"
    start_threshold: float = 20.0            # ADM a partir da qual começa uma tentativa
    min_detection_conf: float = 0.5
    min_visibility: float = 0.5
    smoothing_alpha: float = 0.5
    model_variant: str = "lite"
    preprocess: PreprocessConfig = field(default_factory=PreprocessConfig)
    comparison_view: bool = False
    trail_length: int = 30


@dataclass
class FrameResult:
    image: np.ndarray
    detected: bool
    rom: float | None            # amplitude atual (graus)
    side: str | None             # lado medido
    peak: float | None           # pico, quando uma tentativa termina neste quadro


class Analyzer:
    def __init__(self, cfg: AnalyzerConfig, video: bool = True):
        if cfg.movement not in MOVEMENTS:
            raise ValueError(f"Movimento desconhecido: {cfg.movement}")
        if cfg.side not in SIDES:
            raise ValueError(f"Lado desconhecido: {cfg.side}")
        self.cfg = cfg
        self.spec = MOVEMENTS[cfg.movement]
        self.estimator = PoseEstimator(cfg.model_variant, video=video,
                                       min_detection_conf=cfg.min_detection_conf,
                                       min_tracking_conf=cfg.min_detection_conf)
        self.tracker = RomTracker(start_threshold=cfg.start_threshold)
        self.smoother = LandmarkSmoother(cfg.smoothing_alpha)
        self.meter = PerformanceMeter()
        self.history: list[dict] = []
        self.frames_detected = 0
        self.trail: deque[tuple[float, float]] = deque(maxlen=max(cfg.trail_length, 1))
        self._joint: tuple[int, int, int] | None = None
        self.sides_seen: dict[str, int] = {}

    def process(self, frame: np.ndarray, timestamp_ms: int = 0) -> FrameResult:
        cfg, spec = self.cfg, self.spec
        with self.meter.stage("preprocessamento"):
            prep = preprocess(frame, cfg.preprocess, keep_steps=cfg.comparison_view)

        with self.meter.stage("inferencia"):
            raw = self.estimator.detect(prep.rgb, timestamp_ms)

        with self.meter.stage("interpretacao"):
            landmarks = self.smoother.update(raw)
            rom, joint, side = None, None, None
            if landmarks is not None:
                h, w = prep.bgr.shape[:2]
                measured = measure(landmarks, spec, aspect=w / h,
                                   min_visibility=cfg.min_visibility, prefer=self._joint,
                                   force_side=SIDES[cfg.side])
                if measured is not None:
                    rom, joint = measured
                    side = side_name(spec, joint)
                    self.sides_seen[side] = self.sides_seen.get(side, 0) + 1
                    if joint != self._joint:
                        self.trail.clear()
                    self._joint = joint
            peak = self.tracker.update(rom, timestamp_ms)
            if joint is not None and cfg.trail_length > 0:
                self.trail.append(tuple(landmarks[joint[spec.track], :2]))
            elif landmarks is None:
                self.trail.clear()

        with self.meter.stage("desenho"):
            out = prep.bgr.copy()
            if landmarks is not None:
                draw.draw_skeleton(out, landmarks, cfg.min_visibility, highlight=joint)
                draw.draw_trajectory(out, list(self.trail))
                if joint is not None and rom is not None:
                    draw.draw_goniometer(out, landmarks, joint, spec.mode, rom,
                                         spec.reference, self.tracker.session_max)
                else:
                    draw.draw_message(out, "Articulação pouco visível: ajuste a posição da câmera")
            else:
                draw.draw_message(out, "Nenhuma pessoa detectada")
            tag = spec.name + (f" · {side.lower()}" if side else "")
            draw.draw_tag(out, tag)
            if cfg.comparison_view:
                out = draw.compose_comparison(prep.steps["original"],
                                              prep.steps["processada"], out)
        self.meter.end_frame()

        detected = raw is not None
        self.frames_detected += detected
        self.history.append({"quadro": len(self.history), "tempo_s": round(timestamp_ms / 1000, 3),
                             "detectado": detected, "lado": side,
                             "amplitude": None if rom is None else round(rom, 1)})
        return FrameResult(out, detected, rom, side, peak)

    @property
    def detection_rate(self) -> float:
        return self.frames_detected / len(self.history) if self.history else 0.0

    @property
    def main_side(self) -> str | None:
        """Lado medido na maior parte dos quadros."""
        return max(self.sides_seen, key=self.sides_seen.get) if self.sides_seen else None

    def close(self) -> None:
        self.estimator.close()
