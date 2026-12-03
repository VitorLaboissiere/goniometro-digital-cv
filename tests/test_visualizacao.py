"""Testes de coordenadas, suavização e desenho."""
import numpy as np

from src.visualization.coords import normalized_to_pixels, processed_to_original
from src.visualization.draw import (compose_comparison, draw_goniometer, draw_trajectory,
                                    goniometer_geometry, overlay_rect, put_text)
from src.visualization.smoothing import LandmarkSmoother


def test_mapeamento_de_coordenadas_ida_e_volta():
    lm = np.array([[0.5, 0.25, 1.0], [1.0, 1.0, 1.0]], dtype=np.float32)
    px = normalized_to_pixels(lm, 640, 360)
    assert px.tolist() == [[320, 90], [640, 360]]
    assert processed_to_original(px, 1 / 3).tolist() == [[960, 270], [1920, 1080]]


def test_suavizacao_ema():
    s = LandmarkSmoother(alpha=0.5)
    a = np.zeros((2, 3), dtype=np.float32)
    b = np.ones((2, 3), dtype=np.float32)
    s.update(a)
    assert np.allclose(s.update(b), 0.5)
    assert s.update(None) is None
    assert np.allclose(s.update(b), 1.0)  # histórico foi zerado


def test_overlay_transparente():
    img = np.zeros((10, 10, 3), dtype=np.uint8)
    overlay_rect(img, (0, 0), (10, 10), (200, 200, 200), alpha=0.5)
    assert img[5, 5].tolist() == [100, 100, 100]


def test_comparacao_lado_a_lado():
    a = np.zeros((100, 150, 3), dtype=np.uint8)
    out = compose_comparison(a, a, a)
    assert out.shape == (100, 150 * 3 + 8, 3)


def test_mapeamento_com_roi():
    # ponto (10, 20) na imagem processada, escala 0.5, recorte começando em (100, 50)
    assert processed_to_original(np.array([[10, 20]]), 0.5, (100, 50)).tolist() == [[120, 90]]


def test_trajetoria_desenha_sem_erro():
    img = np.zeros((100, 100, 3), dtype=np.uint8)
    draw_trajectory(img, [(0.1, 0.1), (0.5, 0.5), (0.9, 0.2)])
    assert img.any()
    vazio = np.zeros((100, 100, 3), dtype=np.uint8)
    draw_trajectory(vazio, [(0.5, 0.5)])  # um ponto só: nada a desenhar
    assert not vazio.any()


def test_texto_com_acento_desenha():
    img = np.zeros((40, 200, 3), dtype=np.uint8)
    put_text(img, "Abdução 90°", (5, 5), size=18, color=(255, 255, 255))
    assert img.any()


def test_geometria_do_goniometro():
    lm = np.zeros((33, 3), dtype=np.float32)
    lm[[24, 26, 28]] = [[0.3, 0.4, 1], [0.6, 0.4, 1], [0.6, 0.8, 1]]
    center, zero, start, sign, radius = goniometer_geometry(lm, (24, 26, 28), "suplementar", 100, 100)
    assert tuple(center) == (60, 40)
    assert start == 0          # 0° = prolongamento da coxa, para a direita
    assert sign == 1           # a perna desce: arco no sentido horário da imagem
    img = np.zeros((100, 100, 3), dtype=np.uint8)
    draw_goniometer(img, lm, (24, 26, 28), "suplementar", 90, 140, 95)
    assert img.any()
