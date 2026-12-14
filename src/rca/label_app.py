"""Streamlit gold-labelling app (D-11).  Run:  make label-app   (or ROUND=relabel)

Shows one narrative at a time with the same context the model will get (product,
issue, company, date). Minhaj picks a primary root cause (required), an optional
secondary, and notes. Every save is written to CSV immediately (rca.gold_store).

Rules built in (PLAN §2.2): nothing is pre-selected; no model output is ever read or
shown; in the relabel round the primary labels are never shown.
"""

from __future__ import annotations

import os

import streamlit as st

from rca import gold_store as gs

ROUND = os.environ.get("ROUND", "primary")
if ROUND not in gs.OUTPUTS:
    st.error(f"Unknown ROUND={ROUND!r}; use primary or relabel")
    st.stop()
OUT = gs.OUTPUTS[ROUND]

st.set_page_config(page_title=f"CardCause labelling ({ROUND})", layout="wide")

try:
    cats = gs.load_categories()
except FileNotFoundError as e:
    st.error(str(e))
    st.stop()
keys = [c["key"] for c in cats]
names = {c["key"]: c["label"] for c in cats}

queue = gs.load_queue(ROUND)
labels = gs.load_labels(OUT)
done = set(labels.complaint_id)

if "pos" not in st.session_state:
    todo = [i for i, cid in enumerate(queue.complaint_id) if cid not in done]
    st.session_state.pos = todo[0] if todo else 0

with st.sidebar:
    st.header(f"Round: {ROUND}")
    st.progress(len(done & set(queue.complaint_id)) / len(queue))
    st.write(f"{len(done & set(queue.complaint_id))} / {len(queue)} labelled")
    pos = st.number_input("Go to item #", 1, len(queue), st.session_state.pos + 1) - 1
    st.session_state.pos = int(pos)
    with st.expander("Taxonomy definitions"):
        for c in cats:
            st.markdown(f"**{c['label']}** — {c['definition']}")

row = queue.iloc[st.session_state.pos]
cid = int(row.complaint_id)
st.subheader(f"Item {st.session_state.pos + 1} of {len(queue)} · Complaint {cid}")
st.caption(
    f"{row.date_received} · {row.company} · {row.sub_product} · Issue: {row.issue}"
    + (f" — {row.sub_issue}" if isinstance(row.sub_issue, str) else "")
)
st.markdown(f"> {row.narrative}")

# Only in the primary round may the labeller see (and edit) their own earlier label.
prev = labels[labels.complaint_id == cid]
if ROUND == "primary" and len(prev):
    p = prev.iloc[0]
    st.info(f"Already labelled: {names.get(p.root_cause, p.root_cause)}. Saving replaces it.")

with st.form(key=f"form_{cid}", clear_on_submit=True):
    primary = st.radio("Primary root cause (required)", keys, index=None, format_func=names.get)
    secondary = st.selectbox(
        "Secondary root cause (optional)", keys, index=None, format_func=names.get
    )
    notes = st.text_area("Notes (why; edge cases)")
    submitted = st.form_submit_button("Save and next")

if submitted:
    try:
        gs.save_label(OUT, cid, row.split, primary, secondary, notes, ROUND)
    except ValueError as e:
        st.error(str(e))
    else:
        st.session_state.pos = min(st.session_state.pos + 1, len(queue) - 1)
        st.rerun()
