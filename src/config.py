"""Configurações globais e caminhos do projeto.

Todos os caminhos são relativos à raiz do repositório (requisito do trabalho),
calculados a partir da localização deste arquivo.
"""
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
MODELS_DIR = ASSETS_DIR / "models"
FONTS_DIR = ASSETS_DIR / "fonts"
SESSIONS_DIR = ROOT_DIR / "data"            # fichas dos pacientes (fica fora do Git)
SESSIONS_FILE = SESSIONS_DIR / "sessoes.csv"
DATA_SAMPLES_DIR = ROOT_DIR / "data_samples"
RESULTS_DIR = ROOT_DIR / "docs" / "results"

# Modelos oficiais do MediaPipe Pose Landmarker (licença Apache 2.0).
# Fonte: https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker
POSE_MODELS = {
    "lite": "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
            "pose_landmarker_lite/float16/latest/pose_landmarker_lite.task",
    "full": "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
            "pose_landmarker_full/float16/latest/pose_landmarker_full.task",
}

VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def model_path(variant: str = "lite") -> Path:
    return MODELS_DIR / f"pose_landmarker_{variant}.task"
