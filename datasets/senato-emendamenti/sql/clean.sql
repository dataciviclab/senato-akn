-- clean.sql — senato_emendamenti
--
-- Emendamenti del Senato (Leg14–Leg19).
--
-- Identità di un emendamento: (legislatura, fase, document_id).
--   * `fase` = S.NNN dal work_uri `Emend/S/<N>`: è l'atto, ed è la chiave del
--     bridge verso `senato_ddl`.
--   * `atto_num` = directory `AttoNNNNN` dove vive il file: NON è l'id
--     dell'atto. L'upstream replica lo stesso documento sotto più directory
--     (fino a 57 copie identiche): senza dedup i conteggi sono gonfiati
--     (~+24% righe, fino a 57x su singoli atti).
--
-- Il dedup tiene una riga per documento; `n_copie` e `n_atti_dir` espongono la
-- replica invece di nasconderla. `n_atti_fase` è il numero di directory Atto
-- della fase (1 = l'atto è attribuibile senza ambiguità).
--
-- Sopravvive la riga con `atto_num` più basso (a parità, `path`): è
-- deterministico ma arbitrario. Chi usa ancora `atto_num` deve saperlo:
-- per l'attribuzione all'atto usare `fase` (+ `n_atti_fase` per il fallback).
--
-- Memoria: dedup e aggregazioni lavorano solo su chiavi/colonne leggere; il
-- join finale su raw_input recupera text_integrale/text_preview e le altre
-- colonne della riga vincente. Così la window non ordina/materializza il testo
-- grande e il clean resta sotto il limite DuckDB di default anche su ~1M righe.

WITH base AS (
    SELECT
        path AS source_path,
        normalize_string(path)                                  AS path,
        normalize_string(legislatura)                           AS legislatura,
        'S.' || regexp_extract(work_uri, 'Emend/S/(\d+)', 1)   AS fase,
        normalize_string(document_id)                           AS document_id,
        normalize_string(FRBRnumber)                            AS emend_id,
        TRY_CAST(regexp_extract(atto_dir, 'Atto(\d+)', 1) AS BIGINT) AS atto_num
    FROM raw_input
    WHERE work_uri LIKE '%/Emend/S/%'
      AND FRBRnumber IS NOT NULL
      AND FRBRnumber != ''
      AND regexp_extract(work_uri, 'Emend/S/(\d+)', 1) IS NOT NULL
      AND regexp_extract(work_uri, 'Emend/S/(\d+)', 1) != ''
),

ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY legislatura, fase, document_id
            ORDER BY atto_num, path
        ) AS rn
    FROM base
),

copie AS (
    SELECT
        legislatura,
        fase,
        document_id,
        COUNT(*)                                AS n_copie,
        COUNT(DISTINCT atto_num)                AS n_atti_dir
    FROM base
    GROUP BY 1, 2, 3
),

-- Numero di directory Atto in cui l'upstream archivia la fase: serve ai
-- consumer per decidere il fallback su `atto_num` (1 = non ambiguo).
fasi AS (
    SELECT
        legislatura,
        fase,
        COUNT(DISTINCT atto_num)                AS n_atti_fase
    FROM base
    GROUP BY 1, 2
),

vincitori AS (
    SELECT
        r.source_path,
        r.legislatura,
        r.fase,
        r.atto_num,
        r.emend_id,
        r.document_id,
        c.n_copie,
        c.n_atti_dir,
        f.n_atti_fase
    FROM ranked r
    JOIN copie c USING (legislatura, fase, document_id)
    JOIN fasi f USING (legislatura, fase)
    WHERE r.rn = 1
)

SELECT
    v.fase,
    v.atto_num,
    v.emend_id,
    normalize_string(src.tipologia)             AS tipologia,
    v.document_id,
    normalize_string(src.path)                  AS path,
    v.legislatura,
    TRY_CAST(src.work_date AS DATE)             AS work_date,
    TRY_CAST(src.text_len AS BIGINT)            AS text_len,
    LEFT(src.text_preview, 240)                 AS text_preview,
    normalize_string(src.FRBRsubtype)           AS FRBRsubtype,
    normalize_string(src.FRBRnumber)            AS FRBRnumber,
    normalize_string(src.FRBRname)              AS FRBRname,
    normalize_string(src.active_ref)            AS active_ref,
    normalize_string(src.active_ref_href)       AS active_ref_href,
    normalize_string(src.work_uri)              AS work_uri,
    normalize_string(src.doc_title)             AS doc_title,
    src.text_integrale,
    v.n_copie,
    v.n_atti_dir,
    v.n_atti_fase
FROM vincitori v
JOIN raw_input src ON src.path = v.source_path
