# Note tecniche — senato_dibattito

## Fonte

- Resoconti del dibattito parlamentare del Senato: Aula `resaula` e Commissione
  `sommcomm`, dal corpus Akoma Ntoso. Derivato
  `data/derived/leg_unified_resaula_sommcomm_v0.parquet` letto come
  `local_file`; nessuna richiesta di rete nel run toolkit.
- Parser `an:debate`: `debateBody → debateSection → speech (by=#pNNNN) → from`,
  testo dagli `<an:p>`; il nome dell'oratore è risolto dal blocco `references`
  (`an:TLCPerson showAs`). Una riga = un intervento (speech) con oratore.

## Struttura

- Clean: 122.517 righe, 16 colonne (partizione 2026; copertura 2015-2026).
  Per legislatura: Leg17 38, Leg18 57.815, Leg19 64.664.
  Per tipologia: `sommcomm` 73.257, `resaula` 49.260; 1.016 atti distinti.
- Mart: `mart_interventi_per_persona` (590), `mart_dibattito_per_seduta`
  (1.116), `mart_dib_per_atto` (1.016), `mart_interventi` (122.517).

## Grano e chiave

- Clean: una riga = un intervento canonico, chiave
  `[legislatura, document_id, senatore_id, ordine_intervento]` (0 duplicati,
  0 null sulla chiave). Il clean deduplica le copie dello stesso resoconto
  archiviate sotto più directory `Atto` e espone `n_copie` / `n_atti_dir`
  (fino a 31 copie nello snapshot).
- `senatore_id` = numero dell'URI `osr:Persona/N`: è la stessa chiave di
  `senato_anagrafica` e `senato_interventi` (open-politica); `persona_id`
  (`#pNNNNN`) è la forma del reference AKN.
- Mart: `mart_interventi_per_persona` `[senatore_id]`;
  `mart_dibattito_per_seduta` `[data_seduta]`; `mart_dib_per_atto`
  `[atto_num]`; `mart_interventi` ha lo stesso grano del clean
  `[legislatura, document_id, senatore_id, ordine_intervento]`.

## Qualità

- Null nel clean: `nome_oratore` 9, `ruolo` 83; le altre colonne 0.
- Lo speech segnaposto dell'upstream (`by="#p"`, senza oratore) è escluso nel
  clean; gli interventi con `senatore_id = 0` (`by="#p0"`, ref non risolto)
  sono esclusi perché l'id 0 non esiste in `senato_anagrafica`.
- `text_preview` è l'anteprima ≤240 caratteri dello speech (non del
  resoconto); `text_len` è la lunghezza del testo dell'intervento.

## Mart leggero e cautele

- `mart_interventi` è il contratto leggero a grano intervento per i consumer
  che non leggono il testo integrale (LG): 15 colonne, senza `text_intervento`,
  con anteprima e `n_copie`/`n_atti_dir`; il testo completo resta nel clean.
- `mart_dibattito_per_seduta` e `mart_dib_per_atto` sono aggregati analitici;
  `mart_interventi_per_persona` aggrega per `senatore_id`.
- Il nome dell'oratore arriva da due fonti (`showAs` vs `from` in maiuscolo):
  per bridge e join usare sempre `senatore_id`, non il nome.
- La copertura reale è Leg18-Leg19 (in Leg17 l'upstream ha solo 3 resoconti
  d'Aula, 1 seduta pubblicata; Leg14-Leg16 non hanno dibattito).
