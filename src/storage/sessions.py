"""Ficha do paciente: salva e lê as sessões de medição.

As sessões ficam em data/sessoes.csv, só no computador local (a pasta data/
está no .gitignore). O paciente é identificado por um CÓDIGO escolhido pelo
profissional, nunca pelo nome, para reduzir a exposição de dados de saúde.
"""
from __future__ import annotations

import csv
import re
from datetime import datetime
from pathlib import Path

import pandas as pd

from src.config import SESSIONS_FILE

COLUMNS = ["data", "paciente", "movimento", "lado", "amplitude_max",
           "referencia", "percentual_referencia", "tentativas", "observacao"]
CODE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{2,20}$")


def validate_code(code: str) -> str:
    code = (code or "").strip()
    if not CODE_PATTERN.fullmatch(code):
        raise ValueError("Use um código de 2 a 20 caracteres (letras, números, - ou _), "
                         "por exemplo P001. Não use o nome do paciente.")
    return code.upper()


def save_session(record: dict, path: Path = SESSIONS_FILE) -> None:
    """Acrescenta uma linha na ficha. Cria o arquivo e o cabeçalho se preciso."""
    row = {col: record.get(col, "") for col in COLUMNS}
    row["paciente"] = validate_code(row["paciente"])
    row["data"] = row["data"] or datetime.now().strftime("%Y-%m-%d %H:%M")
    path.parent.mkdir(parents=True, exist_ok=True)
    new_file = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if new_file:
            writer.writeheader()
        writer.writerow(row)


def load_sessions(path: Path = SESSIONS_FILE) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=COLUMNS)
    try:
        df = pd.read_csv(path, encoding="utf-8", dtype={"paciente": str})
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise ValueError(f"Não foi possível ler a ficha ({path.name}): {exc}") from exc
    missing = set(COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"A ficha está sem as colunas: {', '.join(sorted(missing))}")
    df["data"] = pd.to_datetime(df["data"], errors="coerce")
    return df.dropna(subset=["data"]).sort_values("data")


def side_comparison(df: pd.DataFrame, patient: str) -> pd.DataFrame:
    """Última medição de cada lado por movimento, e a diferença entre eles."""
    sub = df[df["paciente"] == patient]
    if sub.empty:
        return pd.DataFrame()
    last = sub.sort_values("data").groupby(["movimento", "lado"]).tail(1)
    table = last.pivot(index="movimento", columns="lado", values="amplitude_max")
    if {"Esquerdo", "Direito"} <= set(table.columns):
        table["diferença (°)"] = (table["Direito"] - table["Esquerdo"]).abs()
    return table.round(1)
