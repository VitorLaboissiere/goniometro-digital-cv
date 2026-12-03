import math

import numpy as np
import pytest

from src.models.movements import (MOVEMENTS, RomTracker, joint_angle, measure, pick_side,
                                  to_rom)


def lm_with(points: dict[int, tuple[float, float]], vis: float = 0.95) -> np.ndarray:
    lm = np.zeros((33, 3), dtype=np.float32)
    for i, (x, y) in points.items():
        lm[i] = [x, y, vis]
    return lm


def test_angulo_reto_e_raso():
    assert joint_angle([1, 0], [0, 0], [0, 1]) == pytest.approx(90)
    assert joint_angle([-1, 0], [0, 0], [1, 0]) == pytest.approx(180)


def test_angulo_indefinido():
    assert math.isnan(joint_angle([0, 0], [0, 0], [1, 1]))


def test_conversao_suplementar_e_direta():
    joelho = MOVEMENTS["Flexão de joelho"]
    ombro = MOVEMENTS["Abdução de ombro"]
    assert to_rom(joelho, 180) == 0       # perna esticada = 0° de flexão
    assert to_rom(joelho, 90) == 90
    assert to_rom(ombro, 20) == 20        # braço quase junto ao corpo


def test_flexao_de_joelho_90_graus():
    # quadril, joelho e tornozelo direitos formando um L
    lm = lm_with({24: (0.3, 0.4), 26: (0.55, 0.4), 28: (0.55, 0.75)})
    rom, side = measure(lm, MOVEMENTS["Flexão de joelho"], aspect=1.0)
    assert rom == pytest.approx(90, abs=0.5)
    assert side == MOVEMENTS["Flexão de joelho"].right


def test_abducao_de_ombro_90_graus():
    lm = lm_with({24: (0.5, 0.75), 12: (0.5, 0.35), 14: (0.8, 0.35)})
    rom, _ = measure(lm, MOVEMENTS["Abdução de ombro"], aspect=1.0)
    assert rom == pytest.approx(90, abs=0.5)


def test_correcao_de_proporcao():
    # Em imagem 2:1, (0.75, 0.5) normalizado fica a 90° real do vértice
    lm = lm_with({24: (0.5, 0.0), 26: (0.5, 0.5), 28: (0.75, 0.5)})
    rom, _ = measure(lm, MOVEMENTS["Flexão de joelho"], aspect=2.0)
    assert rom == pytest.approx(90, abs=0.5)


def test_lado_forcado():
    spec = MOVEMENTS["Flexão de joelho"]
    lm = lm_with({23: (0.3, 0.4), 25: (0.3, 0.6), 27: (0.3, 0.8),      # esquerdo esticado
                  24: (0.6, 0.4), 26: (0.8, 0.4), 28: (0.8, 0.7)})     # direito a 90°
    assert measure(lm, spec, 1.0, force_side="left")[0] == pytest.approx(0, abs=0.5)
    assert measure(lm, spec, 1.0, force_side="right")[0] == pytest.approx(90, abs=0.5)


def test_lado_forcado_pouco_visivel():
    lm = lm_with({24: (0.6, 0.4), 26: (0.8, 0.4), 28: (0.8, 0.7)})
    assert measure(lm, MOVEMENTS["Flexão de joelho"], 1.0, force_side="left") is None


def test_lado_preferido_com_margem():
    spec = MOVEMENTS["Flexão de joelho"]
    lm = np.zeros((33, 3), dtype=np.float32)
    lm[[23, 25, 27], 2] = 0.80
    lm[[24, 26, 28], 2] = 0.85
    assert pick_side(lm, spec, 0.5, prefer=spec.left)[0] == spec.left
    lm[[24, 26, 28], 2] = 0.99
    assert pick_side(lm, spec, 0.5, prefer=spec.left)[0] == spec.right


def run(tracker, values, step_ms=100):
    return [tracker.update(v, i * step_ms) for i, v in enumerate(values)]


def test_tentativas_e_picos():
    t = RomTracker(start_threshold=20)
    run(t, [0, 10, 40, 80, 95, 70, 30, 5, 0, 30, 110, 60, 8])
    assert t.peaks == [95, 110]
    assert t.session_max == 110 and t.best_peak() == 110


def test_histerese_nao_fecha_tentativa_com_tremor():
    t = RomTracker(start_threshold=20)
    run(t, [0, 30, 15, 12, 18, 60, 5])   # 15 e 12 ainda acima do fim (10)
    assert t.peaks == [60]


def test_movimento_pequeno_nao_abre_tentativa():
    t = RomTracker(start_threshold=20)
    run(t, [0, 10, 15, 5])
    assert t.attempts == 0 and t.session_max == 15


def test_duracao_e_quadros_sem_medida():
    t = RomTracker(start_threshold=20)
    for ms, v in [(0, 0), (500, 40), (1000, None), (1500, 90), (2500, 5)]:
        t.update(v, ms)
    assert t.durations == [pytest.approx(2.0)]


def test_referencias_de_marques():
    refs = {name: spec.reference for name, spec in MOVEMENTS.items()}
    assert refs == {"Flexão de joelho": 140, "Flexão de cotovelo": 145,
                    "Flexão de quadril": 125, "Flexão de ombro": 180,
                    "Abdução de ombro": 180}
