-- mart_interventi.sql — una riga per intervento, senza testo integrale
--
-- Il clean deduplica già le copie del resoconto sotto più directory `Atto`
-- sull'identità `(legislatura, document_id, senatore_id, ordine_intervento)`
-- e dichiara `n_copie`/`n_atti_dir`. Il mart espone gli stessi metadati più
-- l'anteprima ≤240 char, senza `text_intervento`: i consumer che costruiscono
-- nodi/archi (legal-graph) leggono pochi MB invece dei ~92 MB del clean; il
-- testo completo resta nel clean `senato_dibattito`.
--
-- I mart analitici restano `mart_interventi_per_persona`,
-- `mart_dibattito_per_seduta`, `mart_dib_per_atto`.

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
    n_copie,
    n_atti_dir
FROM clean_input
ORDER BY data_seduta, senatore_id, ordine_intervento, document_id
