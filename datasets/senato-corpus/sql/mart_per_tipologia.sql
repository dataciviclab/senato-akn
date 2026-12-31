-- Volume per tipologia e legislatura: quanto pesa ogni tipo di atto
-- per numero di documenti, testo e articoli (per singolo documento).
SELECT
    legislatura,
    tipologia,
    COUNT(*) AS n_documenti,
    SUM(text_len) AS testo_totale,
    ROUND(AVG(text_len)) AS testo_medio,
    SUM(articles_count) AS articoli_totali,
    ROUND(AVG(articles_count), 1) AS articoli_medi
FROM clean_input
WHERE legislatura IS NOT NULL AND tipologia IS NOT NULL
GROUP BY legislatura, tipologia
ORDER BY legislatura, testo_totale DESC, tipologia
