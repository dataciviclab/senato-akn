"""Contratto del clean `senato_dibattito`: una riga per intervento canonico.

Il raw ha un documento per riga con `speakers` (array di struct) e un
`text_preview` a livello **documento** (l'incipit del resoconto). Il clean
unnesta gli interventi e deduplica le copie dello stesso resoconto archiviate
sotto più directory `Atto` sull'identità
`(legislatura, document_id, senatore_id, ordine_intervento)`.

Il test esegue la SQL reale del dataset su un DuckDB in memoria, con una
tabella `raw_input` minima e il macro `normalize_string` (fornito dal
toolkit in produzione). L'anteprima a livello documento è volutamente
diversa dal testo dello speech: un passthrough del raw farebbe fallire
l'asserzione.
"""

from __future__ import annotations

from pathlib import Path

import duckdb

CLEAN_SQL = (
    Path(__file__).resolve().parents[1]
    / "datasets"
    / "senato-dibattito"
    / "sql"
    / "clean.sql"
).read_text(encoding="utf-8")

_DOC_PREVIEW = "INCIPIT DEL RESOCONTO"

_SCHEMA = """
    CREATE TABLE raw_input (
        tipologia VARCHAR,
        work_date VARCHAR,
        document_id VARCHAR,
        path VARCHAR,
        legislatura VARCHAR,
        text_preview VARCHAR,
        speakers STRUCT(
            senatore_id VARCHAR,
            persona_id VARCHAR,
            nome VARCHAR,
            ruolo VARCHAR,
            "text" VARCHAR
        )[]
    )
"""


def _speaker(senatore_id: str, testo: str, nome: str = "ROSSI") -> dict:
    return {
        "senatore_id": senatore_id,
        "persona_id": f"#p{senatore_id}",
        "nome": nome,
        "ruolo": "Senatore",
        "text": testo,
    }


def _run(
    speakers: list[dict], docs: list[tuple[str, str]] | None = None
) -> tuple[list[str], list[tuple]]:
    docs = docs or [("doc123.akn", "Atto00055177/resaula/doc123.akn.xml")]
    con = duckdb.connect(":memory:")
    try:
        con.execute("CREATE MACRO normalize_string(x) AS x")
        con.execute(_SCHEMA)
        for document_id, path in docs:
            con.execute(
                "INSERT INTO raw_input VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    "resaula",
                    "2024-05-15",
                    document_id,
                    path,
                    "Leg19",
                    _DOC_PREVIEW,
                    speakers,
                ],
            )
        cursor = con.execute(CLEAN_SQL)
        columns = [description[0] for description in cursor.description]
        return columns, cursor.fetchall()
    finally:
        con.close()


def test_una_riga_per_intervento_con_la_preview_dello_speech() -> None:
    lungo = "z" * 400
    corto = "Risposta del Ministro."

    columns, rows = _run([_speaker("32619", lungo), _speaker("12345", corto)])

    assert len(rows) == 2, "due speech devono produrre due righe"
    per_senatore = {row[columns.index("senatore_id")]: row for row in rows}

    intervento = per_senatore[32619]
    preview = intervento[columns.index("text_preview")]
    assert preview == lungo[:240], "la preview deve venire dallo speech, non dal resoconto"
    assert preview != _DOC_PREVIEW, "passthrough del `text_preview` di documento"
    assert len(preview) == 240
    # il testo integrale dell'intervento resta intero
    assert intervento[columns.index("text_intervento")] == lungo

    assert per_senatore[12345][columns.index("text_preview")] == corto


def test_dedup_copie_sotto_piu_directory_atto() -> None:
    columns, rows = _run(
        [_speaker("32619", "intervento unico")],
        docs=[
            ("doc123.akn", "Atto00059000/resaula/doc123.akn.xml"),
            ("doc123.akn", "Atto00055177/resaula/doc123.akn.xml"),
            ("doc123.akn", "Atto00057500/resaula/doc123.akn.xml"),
        ],
    )
    assert len(rows) == 1, "le copie dello stesso resoconto devono collassare"
    row = rows[0]
    assert row[columns.index("path")] == "Atto00055177/resaula/doc123.akn.xml"
    assert row[columns.index("n_copie")] == 3
    assert row[columns.index("n_atti_dir")] == 3


def test_documenti_diversi_stesso_giorno_restano_distinti() -> None:
    columns, rows = _run(
        [_speaker("32619", "intervento")],
        docs=[
            ("doc1.akn", "Atto00000001/resaula/doc1.akn.xml"),
            ("doc2.akn", "Atto00000001/resaula/doc2.akn.xml"),
        ],
    )
    assert len(rows) == 2
    assert {row[columns.index("document_id")] for row in rows} == {"doc1.akn", "doc2.akn"}
