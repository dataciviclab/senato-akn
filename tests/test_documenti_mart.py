"""Contratto di `mart_documenti`: metadati per documento, senza testo integrale.

Il mart ha lo stesso grano del clean (una riga per `path`) e serve ai consumer
che costruiscono nodi/archi: non deve trascinarsi dietro `text_integrale` né
le strutture pesanti del documento.
"""

from __future__ import annotations

from pathlib import Path

import duckdb

MART_SQL = (
    Path(__file__).resolve().parents[1]
    / "datasets"
    / "senato-corpus"
    / "sql"
    / "mart_documenti.sql"
).read_text(encoding="utf-8")

_COLUMNS = [
    "path",
    "atto_num",
    "fase",
    "legislatura",
    "tipologia",
    "doc_type",
    "document_id",
    "doc_title",
    "short_title",
    "famiglia",
    "work_date",
    "expression_date",
    "manifestation_date",
    "articles_count",
    "paragraphs_count",
    "text_len",
    "FRBRsubtype",
    "FRBRnumber",
    "FRBRname",
    "work_uri",
    "expression_uri",
    "manifestation_uri",
    "atto_dir",
    "doc_number_raw",
    "text_integrale",
]


def _run(rows: list[dict]) -> tuple[list[str], list[tuple]]:
    con = duckdb.connect(":memory:")
    try:
        con.execute(
            "CREATE TABLE clean_input ("
            + ", ".join(f"{c} VARCHAR" for c in _COLUMNS)
            + ")"
        )
        for row in rows:
            con.execute(
                f"INSERT INTO clean_input VALUES ({', '.join('?' for _ in _COLUMNS)})",
                [row.get(c) for c in _COLUMNS],
            )
        cursor = con.execute(MART_SQL)
        return [d[0] for d in cursor.description], cursor.fetchall()
    finally:
        con.close()


def _row(**kw) -> dict:
    base = {
        "path": "p1",
        "atto_num": "100",
        "fase": "S.1",
        "legislatura": "Leg19",
        "tipologia": "ddlpres",
        "doc_type": "DDL",
        "document_id": "doc1",
        "doc_title": "Titolo",
        "short_title": "Titolo breve",
        "famiglia": "norme_generali",
        "work_date": "2026-01-01",
        "expression_date": "2026-01-01",
        "manifestation_date": "2026-01-01",
        "articles_count": "3",
        "paragraphs_count": "10",
        "text_len": "1000",
        "FRBRsubtype": "ddlpres",
        "FRBRnumber": "1",
        "FRBRname": "Atto100",
        "work_uri": "urn:work:100",
        "expression_uri": "urn:exp:100",
        "manifestation_uri": "urn:man:100",
        "atto_dir": "Atto100",
        "doc_number_raw": "1",
        "text_integrale": "testo completo molto lungo",
    }
    base.update(kw)
    return base


def test_una_riga_per_documento_senza_testo_integrale() -> None:
    columns, rows = _run(
        [
            _row(path="p2", atto_num="101"),
            _row(path="p1", atto_num="100"),
        ]
    )

    # PK del clean: path; l'ordinamento rende stabile l'output
    assert len(rows) == 2
    paths = [row[columns.index("path")] for row in rows]
    assert paths == ["p1", "p2"]
    assert "text_integrale" not in columns
    assert rows[0][columns.index("doc_title")] == "Titolo"
    assert rows[0][columns.index("famiglia")] == "norme_generali"


def test_metadati_preservati() -> None:
    columns, rows = _run([_row(work_date="2025-05-05", FRBRnumber="7")])
    row = rows[0]
    assert row[columns.index("atto_num")] == "100"
    assert row[columns.index("work_date")] == "2025-05-05"
    assert row[columns.index("FRBRnumber")] == "7"
    assert row[columns.index("text_len")] == "1000"
