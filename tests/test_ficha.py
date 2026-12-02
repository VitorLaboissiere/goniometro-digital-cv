"""Ficha do paciente e métricas de qualidade."""
import pytest

from src.metrics.quality import AngleResult, aggregate
from src.storage.sessions import load_sessions, save_session, side_comparison, validate_code


def test_codigo_do_paciente():
    assert validate_code(" p001 ") == "P001"
    for invalid in ["", "a", "Maria da Silva", "x" * 30, "P/01"]:
        with pytest.raises(ValueError):
            validate_code(invalid)


def test_salvar_e_ler_sessoes(tmp_path):
    f = tmp_path / "sessoes.csv"
    save_session({"data": "2026-11-20 10:00", "paciente": "p001", "movimento": "Flexão de joelho",
                  "lado": "Direito", "amplitude_max": 95}, f)
    save_session({"data": "2026-11-27 10:00", "paciente": "P001", "movimento": "Flexão de joelho",
                  "lado": "Direito", "amplitude_max": 110}, f)
    save_session({"data": "2026-11-27 10:10", "paciente": "P001", "movimento": "Flexão de joelho",
                  "lado": "Esquerdo", "amplitude_max": 132}, f)
    df = load_sessions(f)
    assert len(df) == 3 and set(df["paciente"]) == {"P001"}
    table = side_comparison(df, "P001")
    assert table.loc["Flexão de joelho", "Direito"] == 110       # usa a última medição
    assert table.loc["Flexão de joelho", "diferença (°)"] == 22


def test_ficha_inexistente_vem_vazia(tmp_path):
    assert load_sessions(tmp_path / "nada.csv").empty


def test_ficha_corrompida(tmp_path):
    f = tmp_path / "sessoes.csv"
    f.write_text("coluna_errada\n1\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_sessions(f)


def test_metricas_de_angulo():
    results = [AngleResult("a.jpg", "m", "Direito", 90, 93, 1.0, 30),
               AngleResult("b.jpg", "m", "Direito", 120, 108, 1.0, 30),
               AngleResult("c.jpg", "m", "Direito", 60, None, 0.0, 30)]
    agg = aggregate(results)
    assert agg["mae"] == pytest.approx(7.5)
    assert agg["dentro_5"] == 0.5 and agg["dentro_10"] == 0.5
    assert agg["taxa_medicao"] == pytest.approx(2 / 3)
