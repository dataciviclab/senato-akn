-- Attività legislativa per mese (work_date) × legislatura × tipologia.
-- `mese` = YYYY-MM; una riga per combinazione.
SELECT
    strftime(work_date, '%Y-%m') AS mese,
    legislatura,
    tipologia,
    COUNT(*) AS n_documenti,
    SUM(text_len) AS testo_totale,
    ROUND(AVG(text_len)) AS testo_medio
FROM clean_input
WHERE work_date IS NOT NULL
  AND legislatura IS NOT NULL
  AND tipologia IS NOT NULL
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3
