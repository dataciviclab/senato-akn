"""Scheda Atto — Vista completa di un singolo atto legislativo."""

import re

import streamlit as st
from lab_connectors.formatters import fmt_num
from sources import dedup_atti, load_mart, ordina_atti_per_emendamenti

# ── Selezione atto ─────────────────────────────────────────────────
df_mart = load_mart("senato_corpus", "mart_per_atto")
# un atto pubblico = (legislatura, fase): l'upstream replica lo stesso atto
# in più directory Atto, quindi atto_num non è univoco per atto.
df_mart = dedup_atti(df_mart)
has_fase = {"fase", "legislatura"}.issubset(df_mart.columns)

# ordina per intensità emendativa: il default non deve essere un atto senza
# emendamenti (prima si apriva sull'atto_num più alto, spesso a 0).
try:
    df_em = load_mart("senato_emendamenti", "mart_emendamenti_per_fase")
    df_mart = ordina_atti_per_emendamenti(df_mart, df_em)
except Exception:
    df_mart = df_mart.sort_values("atto_num", ascending=False)

atti = df_mart.dropna(subset=["atto_num"]).copy()
atti["atto_num"] = atti["atto_num"].astype(int)

# Mappa atto → (fase, legislatura). La chiave dell'atto è `fase` (S.NNN):
# `atto_num` è l'id interno/directory, che non coincide con la numerazione
# pubblica. Fallback su atto_num per gli snapshot senza la colonna `fase`.
fase_by_atto: dict[int, tuple[str, str]] = {}
if has_fase:
    for _, row in atti.iterrows():
        fase_by_atto[int(row["atto_num"])] = (str(row["fase"]), str(row["legislatura"]))


def _label(atto: int) -> str:
    fase = fase_by_atto.get(atto)
    # il numero S.NNN si ripete tra legislature: serve la legislatura
    return f"{fase[0]} ({fase[1]})" if fase else f"S.{atto}"


atto_num = int(st.selectbox("Seleziona atto", atti["atto_num"].tolist(), format_func=_label))

# ── Dati: corpus per atto_num, emendamenti per fase (chiave dell'atto) ──
df_documenti = load_mart("senato_corpus", "mart_documenti")
atto_corpus = df_documenti[df_documenti["atto_num"] == atto_num].head(1)

df_interventi = load_mart("senato_dibattito", "mart_interventi")
atto_dib = df_interventi[df_interventi["atto_num"] == atto_num]

fase_leg = fase_by_atto.get(atto_num)
if fase_leg and re.fullmatch(r"S\.\d+", fase_leg[0]) and re.fullmatch(r"Leg\d+", fase_leg[1]):
    df_emend = load_mart("senato_emendamenti", "mart_emendamenti_per_fase")
    atto_emend = df_emend[
        (df_emend["fase"] == fase_leg[0]) & (df_emend["legislatura"] == fase_leg[1])
    ].copy()
else:
    # snapshot senza `fase`: comportamento precedente (può essere incompleto
    # dopo la dedup delle copie upstream)
    df_emend = load_mart("senato_emendamenti", "mart_emendamenti_per_atto")
    atto_emend = df_emend[df_emend["atto_num"] == atto_num].copy()
if "testo_totale" in atto_emend.columns:
    atto_emend["testo_emend"] = atto_emend["testo_totale"]

# ── Estrai dati ────────────────────────────────────────────────────
if not atto_corpus.empty:
    r = atto_corpus.iloc[0]
    doc_title = str(r.get("doc_title", "")) or f"Atto {_label(atto_num)}"
    famiglia = str(r.get("famiglia", "")) or "—"
    work_date = str(r.get("work_date", ""))[:10] or "—"
    text_len = int(r["text_len"]) if r.get("text_len") else 0
    articles_count = int(r["articles_count"]) if r.get("articles_count") else 0
else:
    doc_title, famiglia, work_date, text_len, articles_count = f"Atto {_label(atto_num)}", "—", "—", 0, 0

n_interventi = len(atto_dib)
n_oratori = int(atto_dib["senatore_id"].nunique()) if n_interventi > 0 else 0
testo_dib = int(atto_dib["text_len"].sum()) if n_interventi > 0 else 0

n_emend = int(atto_emend["n_emend"].sum()) if not atto_emend.empty else 0
n_aula = int(atto_emend["n_aula"].sum()) if not atto_emend.empty else 0
n_commissione = int(atto_emend["n_commissione"].sum()) if not atto_emend.empty else 0
testo_emend = int(atto_emend["testo_emend"].sum()) if not atto_emend.empty else 0

# ── Header ─────────────────────────────────────────────────────────
st.title(_label(atto_num))
st.subheader(doc_title)
st.caption(f"**{famiglia}** · {work_date} · {articles_count} articoli")
st.markdown("---")

# ── KPI ─────────────────────────────────────────────────────────────
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Testo", f"{text_len:,} car." if text_len else "—")
k2.metric("Emendamenti", fmt_num(n_emend))
k3.metric("Interventi", fmt_num(n_interventi))
k4.metric("Oratori", fmt_num(n_oratori))
k5.metric("Emend aula/commiss.", f"{n_aula}/{n_commissione}")

st.markdown("---")

# ── Emendamenti ────────────────────────────────────────────────────
if n_emend > 0:
    st.subheader("Emendamenti")
    c1, c2, c3 = st.columns(3)
    c1.metric("Aula", fmt_num(n_aula))
    c2.metric("Commissione", fmt_num(n_commissione))
    if text_len > 0:
        c3.metric("Rapporto emend/testo", f"{testo_emend/text_len:.2f}x")

st.markdown("---")

# ── Dibattito ──────────────────────────────────────────────────────
if n_interventi > 0:
    st.subheader("Dibattito — Chi parla")

    top = (atto_dib.groupby("nome_oratore")
           .agg(n=("text_len", "count"), testo=("text_len", "sum"))
           .nlargest(10, "n"))

    import altair as alt
    chart = alt.Chart(top.reset_index()).mark_bar().encode(
        x=alt.X("n:Q", title="Interventi"),
        y=alt.Y("nome_oratore:N", title="", sort="-x"),
        tooltip=["nome_oratore", "n"],
    ).properties(height=max(200, len(top) * 25))
    st.altair_chart(chart, use_container_width=True)

    st.subheader("Dettaglio interventi")
    st.dataframe(
        atto_dib[["data_seduta", "nome_oratore", "tipologia", "text_len"]].rename(columns={
            "data_seduta": "Data", "nome_oratore": "Oratore",
            "tipologia": "Tipo", "text_len": "Car.",
        }),
        width="stretch", hide_index=True
    )
else:
    st.info("Nessun intervento di dibattito per questo atto.")

st.caption("Dati: Senato della Repubblica · Akoma Ntoso Bulk Data · CC BY 4.0")
