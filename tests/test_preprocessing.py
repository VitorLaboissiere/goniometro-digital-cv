"""Testes do pré-processamento."""
import numpy as np
import pytest

from src.preprocessing.pipeline import PreprocessConfig, preprocess, resize_keep_aspect


def test_resize_mantem_proporcao():
    img = np.zeros((1080, 1920, 3), dtype=np.uint8)
    out, scale = resize_keep_aspect(img, 640)
    assert out.shape[:2] == (360, 640)
    assert scale == pytest.approx(1 / 3)


def test_resize_nao_amplia_imagem_pequena():
    img = np.zeros((100, 200, 3), dtype=np.uint8)
    out, scale = resize_keep_aspect(img, 640)
    assert out.shape == img.shape and scale == 1.0


def test_preprocess_gera_rgb_e_etapas():
    img = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    res = preprocess(img, PreprocessConfig(mirror=True, blur_kernel=4), keep_steps=True)
    assert res.rgb.shape == res.bgr.shape
    assert np.array_equal(res.rgb[..., 0], res.bgr[..., 2])  # canais invertidos
    assert set(res.steps) == {"original", "processada"}


def test_preprocess_aceita_tons_de_cinza():
    gray = np.zeros((100, 100), dtype=np.uint8)
    assert preprocess(gray, PreprocessConfig()).bgr.shape == (100, 100, 3)


def test_preprocess_rejeita_quadro_vazio():
    with pytest.raises(ValueError):
        preprocess(np.zeros((0, 0, 3), dtype=np.uint8), PreprocessConfig())


def test_roi_recorta_e_registra_deslocamento():
    img = np.zeros((400, 800, 3), dtype=np.uint8)
    res = preprocess(img, PreprocessConfig(roi=(0.25, 0.5, 0.75, 1.0)), keep_steps=True)
    assert res.bgr.shape[:2] == (200, 400)
    assert res.offset == (200, 200)
    assert res.steps["original"].shape[:2] == (320, 640)  # original inteira, reduzida


def test_roi_pequena_demais():
    with pytest.raises(ValueError):
        preprocess(np.zeros((100, 100, 3), np.uint8), PreprocessConfig(roi=(0.5, 0.5, 0.55, 0.9)))
