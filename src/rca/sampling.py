"""Gold sample and reading pack (D-08).

Both are simple random samples of credit-card complaints with a narrative in the trend
window (stg.complaints, has_narrative AND is_full_month), drawn with Python's
`random.Random(seed)` from the ID list sorted ascending, so the draw is reproducible:
1. gold: `gold_size` IDs; a second shuffle splits them into `gold_dev` dev + rest test;
2. reading pack: `reading_pack_size` IDs from the rows NOT in the gold sample.
The reading pack is used to draft the taxonomy, so it must never overlap the gold set.

Usage:  python -m rca.sampling gold          -> labels/gold_candidates.csv
        python -m rca.sampling reading-pack  -> docs/reading_pack.md
"""

from __future__ import annotations

import argparse
import logging
import random
from dataclasses import dataclass

import duckdb
import pandas as pd

from rca.config import ROOT, load_settings, project_path

log = logging.getLogger(__name__)

CONTEXT_COLUMNS = [
    "complaint_id",
    "date_received",
    "product",
    "sub_product",
    "issue",
    "sub_issue",
    "company",
    "narrative",
]


@dataclass(frozen=True)
class Draw:
    dev: list[int]
    test: list[int]
    reading_pack: list[int]

    @property
    def gold(self) -> list[int]:
        return self.dev + self.test


def draw(ids: list[int], seed: int, gold_size: int, gold_dev: int, reading_pack_size: int) -> Draw:
    """Deterministic gold (dev/test) and reading-pack draw from a list of complaint IDs."""
    if gold_dev > gold_size:
        raise ValueError("gold_dev cannot exceed gold_size")
    pool = sorted(set(ids))
    if len(pool) < gold_size + reading_pack_size:
        raise ValueError("not enough IDs for the requested samples")
    rng = random.Random(seed)
    gold = rng.sample(pool, gold_size)
    split = gold[:]
    rng.shuffle(split)
    taken = set(gold)
    rest = [i for i in pool if i not in taken]
    pack = rng.sample(rest, reading_pack_size)
    return Draw(dev=sorted(split[:gold_dev]), test=sorted(split[gold_dev:]), reading_pack=pack)


def _eligible_ids(con: duckdb.DuckDBPyConnection) -> list[int]:
    rows = con.execute(
        "SELECT complaint_id FROM stg.complaints WHERE has_narrative AND is_full_month"
    ).fetchall()
    return [r[0] for r in rows]


def _context(con: duckdb.DuckDBPyConnection, ids: list[int]) -> pd.DataFrame:
    df = con.execute(
        f"SELECT {', '.join(CONTEXT_COLUMNS)} FROM stg.complaints "
        "WHERE list_contains(?, complaint_id)",
        [ids],
    ).df()
    order = {cid: n for n, cid in enumerate(ids)}
    return df.sort_values("complaint_id", key=lambda s: s.map(order)).reset_index(drop=True)


def current_draw(con: duckdb.DuckDBPyConnection) -> Draw:
    s = load_settings()
    sm = s["sampling"]
    return draw(
        _eligible_ids(con),
        seed=s["project"]["seed"],
        gold_size=sm["gold_size"],
        gold_dev=sm["gold_dev"],
        reading_pack_size=sm["reading_pack_size"],
    )


def write_gold_candidates() -> None:
    """labels/gold_candidates.csv: the 200 gold rows with their split and context."""
    with duckdb.connect(str(project_path("db")), read_only=True) as con:
        d = current_draw(con)
        df = _context(con, d.gold)
    df.insert(1, "split", ["dev" if i in set(d.dev) else "test" for i in df.complaint_id])
    out = ROOT / "labels" / "gold_candidates.csv"
    out.parent.mkdir(exist_ok=True)
    df.to_csv(out, index=False)
    log.info("wrote %s (%d rows: %d dev, %d test)", out, len(df), len(d.dev), len(d.test))


def write_reading_pack() -> None:
    """docs/reading_pack.md: 100 narratives for drafting the taxonomy, with a notes line."""
    with duckdb.connect(str(project_path("db")), read_only=True) as con:
        d = current_draw(con)
        df = _context(con, d.reading_pack)
    lines = [
        "# Reading pack — 100 random credit-card narratives (D-08, seed 42)",
        "",
        "Drawn from Jul 2024 – Jun 2026 narratives, disjoint from the gold set. For each one,",
        "write a rough note on **why the problem happened** (the failure on the company's side,",
        "not the form category the consumer picked). Leave a note empty if you can't tell.",
        "",
    ]
    for n, r in enumerate(df.itertuples(index=False), start=1):
        lines += [
            f"## {n}. Complaint {r.complaint_id}",
            "",
            f"*{r.date_received:%Y-%m-%d} · {r.company} · {r.sub_product}*  ",
            f"*Issue:* {r.issue}" + (f" — {r.sub_issue}" if r.sub_issue else ""),
            "",
            f"> {r.narrative}",
            "",
            "**Why it happened (Minhaj):** ",
            "",
        ]
    out = ROOT / "docs" / "reading_pack.md"
    if out.exists() and "**Why it happened (Minhaj):** \n" not in out.read_text(encoding="utf-8"):
        # Notes have been written into the pack; regenerating would erase them.
        raise FileExistsError(f"{out} already has notes; move it aside to regenerate")
    out.write_text("\n".join(lines), encoding="utf-8")
    log.info("wrote %s (%d narratives)", out, len(df))


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="gold sample / reading pack")
    parser.add_argument("what", choices=["gold", "reading-pack"])
    args = parser.parse_args()
    (write_gold_candidates if args.what == "gold" else write_reading_pack)()


if __name__ == "__main__":
    main()
