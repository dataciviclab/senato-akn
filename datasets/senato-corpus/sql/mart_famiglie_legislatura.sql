-- Famiglie legislative per legislatura × tipologia (la domanda del finding
-- principale: es. Leg19/ddlpres). `famiglia` è multi-valore ed è ESPLOSA:
-- una riga per famiglia; percentuali non esclusive (somma può superare 100%).
WITH base AS (
    SELECT legislatura, tipologia, famiglia, text_len
    FROM clean_input
    WHERE legislatura IS NOT NULL AND tipologia IS NOT NULL
),
esploso AS (
    SELECT legislatura, tipologia, trim(f) AS famiglia, text_len
    FROM base, UNNEST(string_split(famiglia, ';')) AS t(f)
    WHERE famiglia IS NOT NULL AND trim(f) <> ''
),
tot AS (
    SELECT legislatura, tipologia, COUNT(*) AS n_documenti, SUM(text_len) AS testo_totale
    FROM base
    GROUP BY legislatura, tipologia
)
SELECT
    e.legislatura,
    e.tipologia,
    e.famiglia,
    COUNT(*) AS n_documenti,
    SUM(e.text_len) AS testo_totale,
    ROUND(100.0 * COUNT(*) / t.n_documenti, 2) AS pct_documenti,
    ROUND(100.0 * SUM(e.text_len) / NULLIF(t.testo_totale, 0), 2) AS pct_testo,
    ROUND(
        (100.0 * SUM(e.text_len) / NULLIF(t.testo_totale, 0))
        / NULLIF(100.0 * COUNT(*) / t.n_documenti, 0),
        2
    ) AS rapporto
FROM esploso e
JOIN tot t USING (legislatura, tipologia)
GROUP BY e.legislatura, e.tipologia, e.famiglia, t.n_documenti, t.testo_totale
ORDER BY e.legislatura, e.tipologia, testo_totale DESC, e.famiglia
