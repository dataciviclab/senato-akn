# Note tecniche — senato_emendamenti

## Fonte

- Emendamenti del Senato (Leg14-Leg19), Aula `emend` e Commissione `emendc`,
  dal corpus Akoma Ntoso. Derivato
  `data/derived/leg_unified_emend_emendc_v0.parquet` letto come `local_file`.
- L'upstream replica lo stesso file in più directory `Atto`: il clean
  deduplica sulla chiave canonica e dichiara `n_copie` / `n_atti_dir`.

## Struttura

- Clean: 758.852 righe, 21 colonne (partizione 2026; copertura 2001-2026).
  Per legislatura: Leg14 85.613, Leg15 33.444, Leg16 116.248, Leg17 250.220,
  Leg18 150.495, Leg19 122.832.
  Per tipologia: `emend` 383.296, `emendc` 375.556.
- Mart: `mart_emendamenti` (558.585), `mart_emendamenti_per_atto` (2.228),
  `mart_emendamenti_per_fase` (2.037).

## Grano e chiave

- Clean: una riga per documento emendamento, chiave
  `[legislatura, fase, document_id]` (0 duplicati); `path` non basta perché
  l'upstream replica lo stesso file sotto più directory `Atto` (in questo
  snapshot `n_copie`/`n_atti_dir` fino a 57 copie sullo stesso documento).
- `fase` (S.NNN) è l'atto a cui si riferisce l'emendamento ed è la chiave del
  bridge verso `senato_ddl`.
- Mart: `mart_emendamenti` è il grano riga
  `[legislatura, fase, emend_id]` per i consumer che costruiscono archi
  emendamento → atto (legal-graph); `mart_emendamenti_per_atto` `[atto_num]`;
  `mart_emendamenti_per_fase` `[legislatura, fase]`.

## Qualità

- `doc_title` è NULL su tutte le 758.852 righe nello snapshot locale; le altre
  colonne non hanno null.
- `n_copie` e `n_atti_dir` misurano le copie deduplicate (min 1, max 57);
  `text_preview` è l'anteprima del testo dell'emendamento.
- `mart_emendamenti` (558.585 righe) è più piccolo del clean perché tiene una
  riga per `(legislatura, fase, emend_id)`: a parità di emendamento vince il
  `document_id` minore (poi `path`), scelta deterministica del produttore.

## Cautele

- Per gli archi verso l'atto usare `mart_emendamenti` (grano riga con
  `emend_id`), non rileggere il clean documento-level.
- `fase` è la chiave canonica dell'atto, non la directory `Atto` del path.
- `work_date` e `text_preview` sono presi dal documento rappresentante; per il
  testo completo resta il clean.
