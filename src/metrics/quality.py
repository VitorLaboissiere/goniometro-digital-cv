"""Métricas de qualidade da medição de amplitude.

Referência ("valor real"): o ângulo medido à mão pela equipe com um
goniômetro (ou transferidor) no mesmo momento da foto/vídeo, anotado em
data_samples/ground_truth.csv.

- Erro absoluto        = |medido pelo app - medido à mão|   (graus)
- MAE                  = média dos erros absolutos
- RMSE                 = raiz da média dos erros ao quadrado (pesa mais os erros grandes)
- Dentro de 5° / 10°   = % de medições com erro até 5° / 10°
- Taxa de detecção     = % de arquivos (ou quadros) em que a articulação foi medida
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class AngleResult:
    file: str
    movement: str
    side: str
    true_angle: float
    measured: float | None      # None = o app não conseguiu medir
    detection_rate: float
    fps: float

    @property
    def abs_error(self) -> float | None:
        return None if self.measured is None else abs(self.measured - self.true_angle)


def aggregate(results: list[AngleResult]) -> dict[str, float]:
    if not results:
        return {}
    measured = [r for r in results if r.abs_error is not None]
    errors = [r.abs_error for r in measured]
    out = {
        "arquivos": len(results),
        "medidos": len(measured),
        "taxa_medicao": len(measured) / len(results),
        "taxa_deteccao_media": sum(r.detection_rate for r in results) / len(results),
        "fps_medio": sum(r.fps for r in results) / len(results),
    }
    if errors:
        out.update({
            "mae": sum(errors) / len(errors),
            "rmse": math.sqrt(sum(e * e for e in errors) / len(errors)),
            "dentro_5": sum(e <= 5 for e in errors) / len(errors),
            "dentro_10": sum(e <= 10 for e in errors) / len(errors),
            "erro_maximo": max(errors),
        })
    return out
