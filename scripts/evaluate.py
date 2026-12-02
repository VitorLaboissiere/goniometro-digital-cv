"""Avaliação automática: compara o app com a medição feita à mão.

Lê data_samples/ground_truth.csv com as colunas:
    arquivo, movimento, lado, amplitude_real
- arquivo: foto (.jpg/.png) ou vídeo (.mp4...) em data_samples/
- lado: Esquerdo, Direito ou Automático
- amplitude_real: ADM medida com goniômetro/transferidor (graus).
  Para vídeo, é a MAIOR amplitude alcançada no vídeo.

Salva em docs/results/:
    metricas_por_arquivo.csv, resumo_metricas.md e uma imagem anotada por arquivo.

Uso:  python scripts/evaluate.py [--modelo lite|full]
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.acquisition.sources import FrameSource, load_image  # noqa: E402
from src.analyzer import Analyzer, AnalyzerConfig  # noqa: E402
from src.config import DATA_SAMPLES_DIR, IMAGE_EXTENSIONS, RESULTS_DIR  # noqa: E402
from src.metrics.quality import AngleResult, aggregate  # noqa: E402


def evaluate_file(path: Path, movement: str, side: str, true_angle: float,
                  variant: str) -> AngleResult:
    is_image = path.suffix.lower() in IMAGE_EXTENSIONS
    cfg = AnalyzerConfig(movement=movement, side=side, model_variant=variant)
    analyzer = Analyzer(cfg, video=not is_image)
    try:
        if is_image:
            result = analyzer.process(load_image(path))
            measured, last = result.rom, result.image
        else:
            source = FrameSource.from_video(path)
            last = None
            for index, frame in source.frames():
                last = analyzer.process(frame, int(index * 1000 / source.info.fps)).image
            measured = analyzer.tracker.session_max if analyzer.tracker.session_max > 0 else None
    finally:
        analyzer.close()
    if last is not None:
        cv2.imencode(".jpg", last)[1].tofile(RESULTS_DIR / f"{path.stem}_resultado.jpg")
    return AngleResult(path.name, movement, side, true_angle, measured,
                       analyzer.detection_rate, analyzer.meter.summary().get("fps_medio", 0))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--modelo", default="lite", choices=["lite", "full"])
    args = parser.parse_args()

    gt_file = DATA_SAMPLES_DIR / "ground_truth.csv"
    if not gt_file.exists():
        sys.exit(f"Arquivo não encontrado: {gt_file}")
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    results: list[AngleResult] = []
    with gt_file.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            path = DATA_SAMPLES_DIR / row["arquivo"]
            try:
                r = evaluate_file(path, row["movimento"], row.get("lado") or "Automático",
                                  float(row["amplitude_real"]), args.modelo)
            except Exception as exc:
                print(f"[pulado] {row['arquivo']}: {exc}")
                continue
            results.append(r)
            medido = "não medido" if r.measured is None else f"{r.measured:6.1f}°"
            erro = "" if r.abs_error is None else f"erro={r.abs_error:.1f}°"
            print(f"{r.file:28s} real={r.true_angle:6.1f}°  app={medido}  {erro}")

    if not results:
        sys.exit("Nenhum arquivo avaliado.")

    with (RESULTS_DIR / "metricas_por_arquivo.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["arquivo", "movimento", "lado", "real", "app", "erro_absoluto",
                    "taxa_deteccao", "fps"])
        for r in results:
            w.writerow([r.file, r.movement, r.side, r.true_angle,
                        "" if r.measured is None else round(r.measured, 1),
                        "" if r.abs_error is None else round(r.abs_error, 1),
                        f"{r.detection_rate:.3f}", f"{r.fps:.1f}"])

    agg = aggregate(results)
    lines = ["# Resumo das métricas", "", f"Modelo: `{args.modelo}`", "",
             "| Métrica | Valor |", "|---|---|",
             f"| Arquivos avaliados | {agg['arquivos']} |",
             f"| Arquivos em que o app mediu | {agg['taxa_medicao']:.0%} |"]
    if "mae" in agg:
        lines += [f"| Erro absoluto médio (MAE) | {agg['mae']:.1f}° |",
                  f"| RMSE | {agg['rmse']:.1f}° |",
                  f"| Medições com erro até 5° | {agg['dentro_5']:.0%} |",
                  f"| Medições com erro até 10° | {agg['dentro_10']:.0%} |",
                  f"| Maior erro | {agg['erro_maximo']:.1f}° |"]
    lines += [f"| Taxa média de detecção | {agg['taxa_deteccao_media']:.0%} |",
              f"| FPS médio de processamento | {agg['fps_medio']:.1f} |"]
    (RESULTS_DIR / "resumo_metricas.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
