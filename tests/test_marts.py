"""Day 4 marts on a small synthetic database (no real data, no LLM).

Checks the PLAN §9 Day 4 tests: weighted marts reconcile to the staging totals, shares sum
to 100% per month, and the spike decomposition contributions sum to the total change.
"""

from __future__ import annotations

import random
from datetime import date

import duckdb
import pytest

from rca.marts import build

PARAMS = {
    "label_prompt_version": "v2",
    "label_model": "m",
    "label_run_id": "main",
    "top_n": 2,
    "spike_min_pct": 0.30,
    "bureau_companies": ["E"],  # D-33: E is a credit bureau (separate stream)
}
MONTHS = [date(2025, m, 1) for m in (1, 2, 3, 4)]
# complaints per (month, company): month 3 is the spike (+ driven by company A)
VOLUME = {
    "A": [100, 100, 220, 110],
    "B": [60, 60, 70, 60],
    "C": [20, 20, 20, 20],
    "D": [10, 10, 10, 10],
    "E": [30, 200, 30, 30],  # bureau: a bigger jump in month 2 that the issuer spike ignores
}
RCS = ["RC-01", "RC-02", "RC-03"]


def make_db(params=PARAMS, unlabelled_cell=None) -> duckdb.DuckDBPyConnection:
    rnd = random.Random(42)
    con = duckdb.connect(":memory:")
    con.execute("CREATE SCHEMA stg; CREATE SCHEMA core;")
    con.execute(
        "CREATE TABLE stg.complaints (complaint_id BIGINT, month DATE, company TEXT, "
        "issue TEXT, sub_issue TEXT, state TEXT, submitted_via TEXT, company_response TEXT, "
        "timely_response BOOLEAN, has_narrative BOOLEAN, is_full_month BOOLEAN)"
    )
    con.execute(
        "CREATE TABLE core.labels (complaint_id BIGINT, prompt_version TEXT, model TEXT, "
        "run_id TEXT, status TEXT, root_cause TEXT, secondary_root_cause TEXT, "
        "confidence TEXT, evidence_span TEXT, evidence_found BOOLEAN)"
    )
    stg, labels, cid = [], [], 0
    for mi, month in enumerate(MONTHS):
        for comp, vols in VOLUME.items():
            for k in range(vols[mi]):
                cid += 1
                narrative = k % 2 == 0
                spike_a = comp == "A" and mi == 2 and k >= 100
                resp = "Closed with monetary relief" if k % 4 == 0 else "Closed with explanation"
                stg.append((cid, month, comp, f"Issue {k % 3}", None, "CA", "Web", resp,
                            k % 10 != 0, narrative, True))  # fmt: skip
                if not narrative or (comp, mi) == unlabelled_cell or rnd.random() < 0.3:
                    continue
                rc = "RC-01" if spike_a else rnd.choice(RCS)
                labels.append((cid, "v2", "m", "main", "ok", rc, "NONE", "high", "q", True))
    # rows the marts must ignore: other run, other model, failed status
    labels += [(1, "v2", "m", "dev-b40", "ok", "RC-03", "NONE", "high", "q", True),
               (2, "v2", "other", "main", "ok", "RC-03", "NONE", "high", "q", True),
               (3, "v2", "m", "main", "api_error", None, None, None, None, None)]  # fmt: skip
    # a narrative outside the full months: never in the frame
    stg.append((cid + 1, date(2025, 5, 1), "A", "Issue 0", None, "CA", "Web", None, True,
                True, False))  # fmt: skip
    con.executemany("INSERT INTO stg.complaints VALUES (?,?,?,?,?,?,?,?,?,?,?)", stg)
    labels = [r for r in labels if r[0] not in {1, 2, 3} or r[3] != "main" or r[2] != "m"]
    con.executemany("INSERT INTO core.labels VALUES (?,?,?,?,?,?,?,?,?,?)", labels)
    con.execute(
        "CREATE TABLE core.labelling_frame AS SELECT complaint_id, month FROM stg.complaints "
        "WHERE has_narrative AND is_full_month"
    )
    build(con, params)
    return con


@pytest.fixture(scope="module")
def con():
    return make_db()


def one(con, sql):
    return con.execute(sql).fetchone()


def test_labels_final_reads_main_frozen_ok_only(con):
    runs = one(con, "SELECT count(*) FROM core.labels_final WHERE complaint_id IN (1, 2, 3)")
    assert runs == (0,)
    n_main = one(con, "SELECT count(*) FROM core.labels WHERE run_id='main' AND model='m' "
                      "AND status='ok'")  # fmt: skip
    assert one(con, "SELECT count(*) FROM core.labels_final") == n_main


def test_company_group_top_n(con):
    rows = dict(con.execute("SELECT company, company_group FROM mart.company_group").fetchall())
    assert rows == {"A": "A", "B": "B", "C": "All other", "D": "All other",
                    "E": "Credit bureaus"}  # fmt: skip
    streams = dict(con.execute("SELECT company, stream FROM mart.company_group").fetchall())
    assert streams["E"] == "bureau" and streams["A"] == "issuer"


def test_weights_reconcile_to_staging(con):
    # each (month, group) cell: weights add up to all complaints in the cell
    bad = one(
        con,
        """
        SELECT count(*) FROM mart.weight_cells w
        JOIN (SELECT month, company_group, sum(sample_weight) s
              FROM core.labels_weighted GROUP BY ALL) l USING (month, company_group)
        WHERE abs(l.s - w.complaints) > 1e-9""",
    )
    assert bad == (0,)
    stg = one(con, "SELECT count(*) FROM stg.complaints WHERE is_full_month")[0]
    assert one(con, "SELECT sum(est_complaints) FROM mart.monthly_root_cause")[0] == (
        pytest.approx(stg)
    )


def test_monthly_shares_sum_to_one(con):
    sums = con.execute(
        "SELECT month, stream, sum(share) FROM mart.monthly_root_cause GROUP BY ALL"
    ).fetchall()
    assert len(sums) == 8 and all(s == pytest.approx(1.0) for _, _, s in sums)


def test_company_mart_reconciles_and_index(con):
    bad = one(
        con,
        """
        SELECT count(*) FROM (
            SELECT month, company_group, sum(est_complaints) s, any_value(company_complaints) c
            FROM mart.company_root_cause GROUP BY ALL) WHERE abs(s - c) > 1e-9""",
    )
    assert bad == (0,)
    peer = con.execute(
        "SELECT month, stream, sum(peer_share) FROM (SELECT DISTINCT month, stream, "
        "root_cause, peer_share FROM mart.company_root_cause) GROUP BY ALL"
    ).fetchall()
    assert len(peer) == 8 and all(s == pytest.approx(1.0) for _, _, s in peer)


def test_outcomes_and_issue_marts(con):
    tot = one(con, "SELECT sum(est_complaints) FROM mart.outcomes_root_cause")[0]
    assert tot == pytest.approx(sum(sum(v) for v in VOLUME.values()))
    lo, hi = one(con, "SELECT min(timely_pct), max(timely_pct) FROM mart.outcomes_root_cause")
    assert 0 <= lo <= hi <= 1
    sums = con.execute(
        "SELECT stream, issue, sum(share_of_issue) FROM mart.issue_vs_root_cause GROUP BY ALL"
    ).fetchall()
    assert all(s == pytest.approx(1.0) for _, _, s in sums)


def test_spike_month_and_decomposition_sums(con):
    month, delta, rule = one(
        con, "SELECT month, mom_delta, spike_rule FROM mart.spike_months WHERE is_spike"
    )
    assert month == date(2025, 3, 1) and delta == 130 and rule.startswith("total")
    total = one(con, "SELECT delta FROM mart.spike_decomposition WHERE level = 'total'")[0]
    for level in ("root_cause", "root_cause_company"):
        s = one(con, f"SELECT sum(delta) FROM mart.spike_decomposition WHERE level = '{level}'")
        assert s[0] == pytest.approx(total)
    top = one(con, "SELECT root_cause, company_group FROM mart.spike_decomposition "
                   "WHERE level = 'root_cause_company' AND rank_in_level = 1")  # fmt: skip
    assert top == ("RC-01", "A")
    bureau = one(con, "SELECT count(*) FROM mart.spike_decomposition "
                      "WHERE company_group = 'Credit bureaus'")  # fmt: skip
    assert bureau == (0,)  # D-33: the issuer decomposition leaves the bureau stream out


def test_spike_fallback_when_no_month_clears_floor():
    c = make_db(PARAMS | {"spike_min_pct": 5.0})
    rule = one(c, "SELECT spike_rule FROM mart.spike_months WHERE is_spike")[0]
    assert rule.startswith("fallback")
    assert one(c, "SELECT count(*) FROM mart.spike_months WHERE is_spike") == (1,)


def test_cell_without_labels_is_reported_unallocated():
    c = make_db(unlabelled_cell=("B", 1))  # company B, Feb 2025: nothing labelled
    w = one(c, "SELECT weight, complaints FROM mart.weight_cells "
               "WHERE company_group = 'B' AND month = DATE '2025-02-01'")  # fmt: skip
    assert w == (None, 60)
    un = one(c, "SELECT DISTINCT month_unallocated FROM mart.monthly_root_cause "
                "WHERE month = DATE '2025-02-01' AND stream = 'issuer'")  # fmt: skip
    assert un == (60,)
    s = one(c, "SELECT sum(share) FROM mart.monthly_root_cause "
               "WHERE month = DATE '2025-02-01' AND stream = 'issuer'")  # fmt: skip
    assert s[0] == pytest.approx(1.0)


def test_driver_rule_single_cell_and_seventy_percent():
    import pandas as pd

    from rca.spike_rca import driver_cells

    one_cell = pd.DataFrame({"delta": [60, 30, 10], "share_of_total_delta": [0.6, 0.3, 0.1]})
    d, rule = driver_cells(one_cell)
    assert len(d) == 1 and rule.startswith("single")
    spread = pd.DataFrame(
        {"delta": [40, 25, 20, 15], "share_of_total_delta": [0.4, 0.25, 0.2, 0.15]}
    )
    d, rule = driver_cells(spread)
    assert list(d.delta) == [40, 25, 20] and rule.startswith("top")  # 40+25 < 70 <= 85


def test_near_duplicate_share():
    from rca.spike_rca import near_duplicate_share

    assert near_duplicate_share(["Same text here.", "same TEXT here!", "different"]) == 2 / 3
    assert near_duplicate_share([]) == 0.0


def test_jaccard_near_duplicate_and_template_markers():
    from rca.spike_rca import jaccard_near_duplicate_share, template_marker_share

    base = "please remove this inaccurate account from my report it is not mine at all "
    texts = [
        "Dear XXXX, " + base + "thank you",
        "To whom it may concern, " + base + "thank you",
        "My card was charged twice for one purchase at a store and the bank refused a refund",
    ]
    assert jaccard_near_duplicate_share(texts) == pytest.approx(2 / 3)
    assert jaccard_near_duplicate_share([]) == 0.0
    assert template_marker_share(["under 15 U.S.C. 1681i you must", "late fee"]) == 0.5
    assert template_marker_share([]) == 0.0


def test_no_bureau_list_means_every_company_is_an_issuer():
    c = make_db(PARAMS | {"bureau_companies": []})
    assert one(c, "SELECT count(DISTINCT stream) FROM mart.company_group") == (1,)
    # with E counted as an issuer its month-2 jump (+170 overall) becomes the spike
    assert one(c, "SELECT month FROM mart.spike_months WHERE is_spike") == (date(2025, 2, 1),)
