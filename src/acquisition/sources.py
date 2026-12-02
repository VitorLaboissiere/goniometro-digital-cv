"""Etapa 1 da pipeline: aquisição e validação da entrada.

Fontes suportadas: imagem, arquivo de vídeo e webcam.
Todos os erros previsíveis viram exceções com mensagem clara em português,
que a interface captura e mostra ao usuário sem encerrar a aplicação.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

import cv2
import numpy as np

from src.config import IMAGE_EXTENSIONS, VIDEO_EXTENSIONS


class InputError(Exception):
    """Erro de entrada que deve ser mostrado ao usuário."""


@dataclass
class VideoInfo:
    fps: float
    width: int
    height: int
    frame_count: int  # pode ser 0 em webcam


def load_image(data: bytes | str | Path) -> np.ndarray:
    """Carrega uma imagem a partir de bytes (upload) ou caminho. Retorna BGR."""
    if isinstance(data, (str, Path)):
        path = Path(data)
        if not path.exists():
            raise InputError(f"Arquivo não encontrado: {path.name}")
        if path.suffix.lower() not in IMAGE_EXTENSIONS:
            raise InputError(f"Formato de imagem não suportado: {path.suffix}")
        data = path.read_bytes()
    if not data:
        raise InputError("O arquivo enviado está vazio.")
    buffer = np.frombuffer(data, dtype=np.uint8)
    image = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if image is None:
        raise InputError("Não foi possível ler a imagem: o arquivo está corrompido "
                         "ou não é uma imagem válida.")
    return image


class FrameSource:
    """Iterador de quadros para vídeo ou webcam com validação na abertura."""

    def __init__(self, capture: cv2.VideoCapture, is_camera: bool):
        self.capture = capture
        self.is_camera = is_camera
        fps = capture.get(cv2.CAP_PROP_FPS)
        self.info = VideoInfo(
            # Webcams às vezes reportam 0 FPS; usamos 30 como padrão.
            fps=fps if fps and fps > 1 else 30.0,
            width=int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)),
            height=int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            frame_count=int(capture.get(cv2.CAP_PROP_FRAME_COUNT)) if not is_camera else 0,
        )

    @classmethod
    def from_video(cls, path: str | Path) -> "FrameSource":
        path = Path(path)
        if not path.exists():
            raise InputError(f"Vídeo não encontrado: {path.name}")
        if path.suffix.lower() not in VIDEO_EXTENSIONS:
            raise InputError(f"Formato de vídeo não suportado: {path.suffix}. "
                             f"Use: {', '.join(sorted(VIDEO_EXTENSIONS))}")
        capture = cv2.VideoCapture(str(path))
        if not capture.isOpened():
            raise InputError("Não foi possível abrir o vídeo (arquivo corrompido "
                             "ou codec não suportado).")
        ok, _ = capture.read()
        if not ok:
            capture.release()
            raise InputError("O vídeo não contém quadros legíveis.")
        capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
        return cls(capture, is_camera=False)

    @classmethod
    def from_camera(cls, index: int = 0) -> "FrameSource":
        capture = cv2.VideoCapture(index)
        if not capture.isOpened():
            raise InputError(f"Nenhuma câmera encontrada no índice {index}. "
                             "Verifique se a webcam está conectada e não está em "
                             "uso por outro programa.")
        ok, _ = capture.read()
        if not ok:
            capture.release()
            raise InputError("A câmera foi aberta, mas não enviou imagens. "
                             "Verifique as permissões de acesso à câmera.")
        return cls(capture, is_camera=True)

    def frames(self) -> Iterator[tuple[int, np.ndarray]]:
        """Gera (índice, quadro BGR). Encerra no fim do vídeo ou se a câmera cair."""
        index = 0
        try:
            while True:
                ok, frame = self.capture.read()
                if not ok or frame is None:
                    break
                yield index, frame
                index += 1
        finally:
            self.release()

    def release(self) -> None:
        if self.capture is not None:
            self.capture.release()
