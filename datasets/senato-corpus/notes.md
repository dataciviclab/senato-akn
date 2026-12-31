# Note tecniche — senato_corpus

## Fonte

- Corpus Akoma Ntoso del Senato (ddlpres, ddlmess, ddlcomm), derivato
  `data/derived/leg_unified_corpus_v0.parquet` letto come `local_file`; nessuna
  richiesta di rete nel run toolkit.
- Un documento per riga, con metadati, famiglia tematica, peso testuale e
  conteggio articoli. Emendamenti e dibattito sono dataset separati
  (`senato_emendamenti`, `senato_dibattito`).

## Struttura

- Clean: 9.890 righe, 28 colonne (partizione 2026; copertura 2010-2026).
  Per legislatura: Leg16 14, Leg17 4.001, Leg18 3.284, Leg19 2.591.
  Per tipologia: `ddlpres` 7.659, `ddlmess` 1.332, `ddlcomm` 899.
- Mart: `mart_per_atto` (7.676), `mart_per_legislatura` (4), `mart_famiglie`
  (10), `mart_documenti` (9.890).
- Mart aggiunti (2026-12-31): `mart_per_tipologia` (legislatura × tipologia:
  n_documenti, testo_totale/medio, articoli totali/medi),
  `mart_attivita_mensile` (mese YYYY-MM × legislatura × tipologia:
  n_documenti, testo_totale/medio), `mart_famiglie_legislatura` (legislatura ×
  tipologia × famiglia esplosa: n_documenti, testo_totale, quote non esclusive,
  rapporto; replica il perimetro del finding principale).

## Grano e chiave

- Clean: una riga per documento XML del corpus, chiave `[path]` (0 duplicati,
  0 null); `document_id` può ripetersi tra tipologie.
- `atto_num` collega a `senato_ddl` (`/ddl/N`); `fase` (S.NNN) è l'atto a cui si
  riferisce il documento.
- Mart: `mart_per_atto` `[atto_num]`; `mart_per_legislatura` `[legislatura]`;
  `mart_famiglie` `[famiglia]`; `mart_documenti` `[path]`.

## Qualità

- Null nel clean: `doc_title` 4, `short_title` 9.890, `famiglia` 6.261,
  `FRBRname` 14, `doc_number_raw` 5.610; le altre colonne 0.
- `famiglia` è multi-valore: nel mart è esplosa e le percentuali non sono
  esclusive (un documento può avere più famiglie).
- `mart_documenti` è il contratto leggero a grano documento: 24 colonne di
  metadati, senza `text_integrale`, `proponenti`, `sezioni` e `speakers`
  (~0,7 MB invece dei ~33 MB del clean); i mart analitici restano
  `mart_per_atto` / `mart_per_legislatura` / `mart_famiglie`.

## Cautele

- La copertura non è uniforme: Leg16 ha 14 `ddlpres` e 9 `ddlcomm`, Leg14-Leg15
  non hanno corpus (solo emendamenti).
- `text_len` e `articles_count` sono misure del documento; per analisi sul testo
  usare `dataset` `testi`/`clean` dedicati, non questo mart leggero.
- `mart_documenti` non contiene il testo integrale per scelta di contratto:
  i consumer che costruiscono nodi/archi leggono solo i metadati.
