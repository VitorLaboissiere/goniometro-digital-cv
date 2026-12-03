"""Baixa os modelos do MediaPipe Pose Landmarker para assets/models/.

Uso:  python scripts/download_model.py
(A aplicação também baixa automaticamente na primeira execução.)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.models.pose_estimator import ModelError, ensure_model  # noqa: E402

for variant in ("lite", "full"):
    try:
        print(f"{variant}: {ensure_model(variant)}")
    except ModelError as exc:
        print(f"{variant}: ERRO - {exc}")
