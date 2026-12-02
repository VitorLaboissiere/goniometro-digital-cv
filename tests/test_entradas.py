"""Tratamento de erros previsíveis na entrada."""
import cv2
import numpy as np
import pytest

from src.acquisition.sources import FrameSource, InputError, load_image


def test_imagem_corrompida():
    with pytest.raises(InputError):
        load_image(b"isto nao e uma imagem")


def test_imagem_vazia():
    with pytest.raises(InputError):
        load_image(b"")


def test_imagem_valida():
    ok, buf = cv2.imencode(".png", np.zeros((20, 30, 3), dtype=np.uint8))
    assert load_image(buf.tobytes()).shape == (20, 30, 3)


def test_video_inexistente(tmp_path):
    with pytest.raises(InputError):
        FrameSource.from_video(tmp_path / "nao_existe.mp4")


def test_video_extensao_invalida(tmp_path):
    f = tmp_path / "arquivo.txt"
    f.write_text("oi")
    with pytest.raises(InputError):
        FrameSource.from_video(f)


def test_video_corrompido(tmp_path):
    f = tmp_path / "quebrado.mp4"
    f.write_bytes(b"\x00" * 1000)
    with pytest.raises(InputError):
        FrameSource.from_video(f)


def test_video_valido(tmp_path):
    f = tmp_path / "ok.avi"
    writer = cv2.VideoWriter(str(f), cv2.VideoWriter_fourcc(*"MJPG"), 10, (64, 48))
    for _ in range(5):
        writer.write(np.zeros((48, 64, 3), dtype=np.uint8))
    writer.release()
    source = FrameSource.from_video(f)
    assert len(list(source.frames())) == 5


def test_camera_inexistente():
    with pytest.raises(InputError):
        FrameSource.from_camera(9)
