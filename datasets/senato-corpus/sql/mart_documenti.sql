-- mart_documenti.sql — metadati dei documenti del corpus (senza testo integrale)
--
-- Stesso grano del clean (una riga per documento, PK `path`), ma senza le
-- colonne pesanti (`text_integrale`, `proponenti`, `sezioni`, `speakers`):
-- i consumer che costruiscono nodi/archi (legal-graph) leggono ~0,7 MB invece
-- dei ~33 MB del clean, e non dipendono dal testo che non usano.
--
-- I mart analitici restano `mart_per_atto` / `mart_per_legislatura` /
-- `mart_famiglie`; questo è il contratto leggero a grano documento.

SELECT
    path,
    atto_num,
    fase,
    legislatura,
    tipologia,
    doc_type,
    document_id,
    doc_title,
    short_title,
    famiglia,
    work_date,
    expression_date,
    manifestation_date,
    articles_count,
    paragraphs_count,
    text_len,
    FRBRsubtype,
    FRBRnumber,
    FRBRname,
    work_uri,
    expression_uri,
    manifestation_uri,
    atto_dir,
    doc_number_raw
FROM clean_input
ORDER BY path
