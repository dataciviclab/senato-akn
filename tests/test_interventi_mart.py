"""Contratto di `mart_interventi`: una riga per intervento, senza testo pieno.

Il clean deduplica già le copie del resoconto sotto più directory `Atto` e
dichiara `n_copie`/`n_atti_dir`; il mart espone gli stessi metadati più
l'anteprima ≤240 char, senza `text_intervento` (~7 MB invece dei ~61 MB del clean).
"""

from __future__ import annotations

from pathlib import Path

import duckdb

MART_SQL = (
    Path(__file__).resolve().parents[1]
    / "datasets"
    / "senato-dibattito"
    / "sql"
    / "mart_interventi.sql"
).read_text(encoding="utf-8")

_COLUMNS = [
    "tipologia",
    "data_seduta",
    "document_id",
    "path",
    "legislatura",
    "atto_num",
    "senatore_id",
    "persona_id",
    "nome_oratore",
    "ruolo",
    "ordine_intervento",
    "text_len",
    "text_preview",
    "text_intervento",
    "n_copie",
    "n_atti_dir",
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
        "tipologia": "resaula",
        "data_seduta": "2024-05-15",
        "document_id": "doc1",
        "path": "Atto1/resaula/doc1.akn.xml",
        "legislatura": "Leg19",
        "atto_num": "1",
        "senatore_id": "32619",
        "persona_id": "#p32619",
        "nome_oratore": "ROSSI",
        "ruolo": "Senatore",
        "ordine_intervento": "1",
        "text_len": "100",
        "text_preview": "anteprima",
        "text_intervento": "testo completo molto lungo",
        "n_copie": "1",
        "n_atti_dir": "1",
    }
    base.update(kw)
    return base


def test_una_riga_per_intervento_senza_testo_integrale() -> None:
    columns, rows = _run(
        [
            _row(document_id="doc2", ordine_intervento="2", text_preview="secondo"),
            _row(document_id="doc1", ordine_intervento="1", text_preview="primo"),
        ]
    )

    assert len(rows) == 2
    assert "text_intervento" not in columns
    assert "text_preview" in columns
    assert "n_copie" in columns and "n_atti_dir" in columns
    by_order = {row[columns.index("ordine_intervento")]: row for row in rows}
    assert by_order["1"][columns.index("text_preview")] == "primo"
    assert by_order["2"][columns.index("text_preview")] == "secondo"
    assert by_order["1"][columns.index("senatore_id")] == "32619"


def test_mart_preserva_conteggio_copie_dal_clean() -> None:
    columns, rows = _run([_row(n_copie="4", n_atti_dir="2")])
    row = rows[0]
    assert row[columns.index("n_copie")] == "4"
    assert row[columns.index("n_atti_dir")] == "2"
