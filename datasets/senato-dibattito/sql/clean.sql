-- clean.sql — senato_dibattito
--
-- Dibattito parlamentare (Leg17–Leg19), dal corpus Akoma Ntoso (resaula Aula +
-- sommcomm Commissione), parser an:debate. Una riga = UN INTERVENTO (speech),
-- con l'oratore.
--
-- Il raw ha un documento per riga con `speakers` (STRUCT array): si
-- unnesta → un intervento per riga. L'ordine dello speech (WITH ORDINALITY)
-- è la chiave di riga (insieme a path + senatore_id).
--
-- Dedup copie directory Atto: l'upstream archivia lo stesso resoconto sotto
-- più directory `Atto` (fino a decine di copie identiche della stessa frase).
-- L'identità dell'intervento è `(legislatura, document_id, senatore_id,
-- ordine_intervento)`: si tiene il `path` minore come rappresentante e si
-- espongono `n_copie` / `n_atti_dir` (come per gli emendamenti). Senza questo
-- dedup il clean aveva ~3× righe; nello snapshot locale corrente: 122.517
-- interventi canonici (fino a 31 copie dello stesso intervento).
--
-- Bridge osr:Persona: senatore_id è il numero dell'URI osr:Persona/N
-- (risolto dal parser dal blocco references) — la STESSA chiave di
-- senato_anagrafica e senato_interventi (open-politica). DI GIROLAMO =
-- osr:Persona/32619 = senatore 32619. Il nome completo (showAs) arriva
-- dalle references anche in sommcomm dove an:from è vuoto.
--
-- Drop di colonne raw (tecniche/FRBR non necessarie a livello intervento):
-- atto_dir, file_name, raw_url, work_uri, expression_uri, manifestation_uri,
-- work_date (→ data_seduta), expression_date, manifestation_date, doc_title,
-- short_title, articles_count, doc_type,
-- speakers (unnestato), legislatura (Leg17-Leg19), famiglie per doc.
--
-- `text_preview` NON è un passthrough del raw: quello è a livello documento
-- (incipit del resoconto), mentre la riga qui è l'intervento. L'anteprima è
-- derivata dal testo dello speech (`s.unnest."text"`), come `text_len`.
--
-- Esclusi gli speech segnaposto dell'upstream (by="#p" as="", senza oratore):
-- 5.883 in resaula, interventi non attribuibili → fuori dal perimetro.

WITH raw_interventi AS (
    SELECT
        normalize_string(tipologia)               AS tipologia,
        TRY_CAST(work_date AS DATE)               AS data_seduta,
        normalize_string(document_id)             AS document_id,
        normalize_string(path)                    AS path,
        normalize_string(legislatura)             AS legislatura,
        TRY_CAST(
            CASE WHEN NULLIF(regexp_extract(path, 'Atto(\d+)', 1), '') IS NOT NULL
                 THEN regexp_extract(path, 'Atto(\d+)', 1)
            END AS BIGINT
        )                                         AS atto_num,
        TRY_CAST(s.unnest.senatore_id AS BIGINT)  AS senatore_id,
        normalize_string(s.unnest.persona_id)     AS persona_id,
        normalize_string(s.unnest.nome)           AS nome_oratore,
        normalize_string(s.unnest.ruolo)          AS ruolo,
        s.ordinality                              AS ordine_intervento,
        TRY_CAST(length(s.unnest."text") AS BIGINT) AS text_len,
        -- anteprima ≤240 char dell'intervento: i consumer che non leggono il
        -- testo pieno (liste, evidenza degli edge) leggono solo questa colonna
        LEFT(s.unnest."text", 240)                AS text_preview,
        s.unnest."text"                           AS text_intervento
    FROM raw_input
    CROSS JOIN UNNEST(speakers) WITH ORDINALITY AS s
    WHERE length(s.unnest."text") > 0
      AND s.unnest.senatore_id IS NOT NULL
      AND s.unnest.senatore_id NOT IN ('', '0')
),

dedup AS (
    SELECT
        *,
        COUNT(*) OVER (
            PARTITION BY legislatura, document_id, senatore_id, ordine_intervento
        ) AS n_copie,
        COUNT(DISTINCT atto_num) OVER (
            PARTITION BY legislatura, document_id, senatore_id, ordine_intervento
        ) AS n_atti_dir,
        ROW_NUMBER() OVER (
            PARTITION BY legislatura, document_id, senatore_id, ordine_intervento
            ORDER BY path
        ) AS _rn
    FROM raw_interventi
)

SELECT
    tipologia,
    data_seduta,
    document_id,
    path,
    legislatura,
    atto_num,
    senatore_id,
    persona_id,
    nome_oratore,
    ruolo,
    ordine_intervento,
    text_len,
    text_preview,
    text_intervento,
    n_copie,
    n_atti_dir
FROM dedup
WHERE _rn = 1
