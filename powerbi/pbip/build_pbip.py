"""Write the CardCause semantic model (TMDL) and report pages (PBIR) into the PBIP project.

Encodes powerbi/BUILD_GUIDE.md steps 2-9 as files, so the report can be rebuilt without
clicking. Measures are parsed from powerbi/measures.dax (single source). Run, then open
cardcause.pbip in Power BI Desktop, refresh, and save as powerbi/cardcause.pbix.
"""

from __future__ import annotations

import json
import re
import shutil
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
POWERBI = HERE.parent
# Fixed, not derived from HERE: the model stores this path, so running the script on another
# machine must not write that machine's home folder into the repo.
EXPORTS_WIN = r"C:\card-cause\powerbi\exports"
SM = HERE / "cardcause.SemanticModel" / "definition"
RP = HERE / "cardcause.Report"
RD = RP / "definition"

NS = uuid.UUID("6f1c2a52-7d0e-4c1b-9a51-1a0c0de5ca11")


def tag(*parts: str) -> str:
    """Stable lineage tag so reruns don't churn the files."""
    return str(uuid.uuid5(NS, "/".join(parts)))


def q(name: str) -> str:
    return (
        name
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name)
        else "'" + name.replace("'", "''") + "'"
    )


# --------------------------------------------------------------------------- semantic model
# (name, dataType, extra properties)
TABLES: dict[str, list[tuple[str, str, dict]]] = {
    "dim_date": [
        ("date_key", "int64", {"hidden": True}),
        ("date", "dateTime", {"key": True, "format": "yyyy-mm-dd", "date": True}),
        ("year", "int64", {}),
        ("month_num", "int64", {"hidden": True}),
        ("month_name", "string", {"sortBy": "month_num"}),
        ("year_month", "string", {}),
        ("month_start", "dateTime", {"format": "mmm yyyy", "date": True}),
        ("is_full_month", "boolean", {"hidden": True}),
        ("is_spike_month", "boolean", {}),
    ],
    "dim_stream": [
        ("stream_key", "int64", {"hidden": True}),
        ("stream", "string", {}),
        ("stream_label", "string", {"sortBy": "stream_key"}),
    ],
    "dim_company": [
        ("company_key", "int64", {"hidden": True}),
        ("company_group", "string", {}),
        ("company_short", "string", {"sortBy": "company_key"}),
        ("peer_group", "string", {}),
        ("volume_rank", "int64", {}),
        ("companies_in_group", "int64", {"sum": True}),
    ],
    "dim_root_cause": [
        ("root_cause_key", "string", {"hidden": True}),
        ("root_cause", "string", {"sortBy": "sort_order"}),
        ("short_label", "string", {"sortBy": "sort_order"}),
        ("definition", "string", {}),
        ("sort_order", "int64", {"hidden": True}),
        ("colour", "string", {}),
    ],
    "fact_complaint": [
        ("complaint_id", "int64", {}),
        ("date_key", "int64", {"hidden": True}),
        ("company_key", "int64", {"hidden": True}),
        ("stream_key", "int64", {"hidden": True}),
        ("root_cause_key", "string", {"hidden": True}),
        ("company_name", "string", {}),
        ("issue", "string", {}),
        ("sub_issue", "string", {}),
        ("company_response", "string", {}),
        ("timely_response", "boolean", {}),
        ("is_monetary_relief", "boolean", {}),
        ("sample_weight", "double", {"hidden": True, "sum": True}),
        ("evidence_span", "string", {}),
        ("evidence_found", "boolean", {}),
    ],
}

RELATIONSHIPS = [
    ("fact_complaint", "date_key", "dim_date", "date_key"),
    ("fact_complaint", "stream_key", "dim_stream", "stream_key"),
    ("fact_complaint", "company_key", "dim_company", "company_key"),
    ("fact_complaint", "root_cause_key", "dim_root_cause", "root_cause_key"),
]

FORMATS = {
    "#,0": [
        "Complaints",
        "Complaints (Full Months)",
        "Issuer Complaints",
        "Bureau Complaints",
        "Labelled Narratives",
        "Complaints PM",
        "Complaints PY",
        "MoM Change",
        "Untimely Complaints",
        "Spike Marker",
    ],
    "0.0%": [
        "MoM %",
        "YoY %",
        "MoM % (Latest Month)",
        "YoY % (Last 12 Months)",
        "Root Cause Share %",
        "Peer Share %",
        "Top 3 Share %",
        "Timely Response %",
        "Monetary Relief %",
    ],
    "#,0.00": ["Share Index vs Peers"],
}
FORMAT_OF = {m: f for f, ms in FORMATS.items() for m in ms}


def column_tmdl(table: str, name: str, dtype: str, p: dict) -> str:
    lines = [f"\tcolumn {q(name)}", f"\t\tdataType: {dtype}"]
    if p.get("hidden"):
        lines.append("\t\tisHidden")
    if p.get("key"):
        lines.append("\t\tisKey")
    if "format" in p:
        lines.append(f"\t\tformatString: {p['format']}")
    elif dtype == "int64":
        lines.append("\t\tformatString: 0")
    elif dtype == "boolean":
        lines.append('\t\tformatString: """TRUE"";""TRUE"";""FALSE"""')
    summarize = "sum" if p.get("sum") else "none"
    lines.append(f"\t\tlineageTag: {tag(table, name)}")
    lines.append(f"\t\tsummarizeBy: {summarize}")
    lines.append(f"\t\tsourceColumn: {name}")
    if "sortBy" in p:
        lines.append(f"\t\tsortByColumn: {q(p['sortBy'])}")
    if p.get("date"):
        lines.append("")
        lines.append("\t\tannotation UnderlyingDateTimeDataType = Date")
    lines.append("")
    lines.append("\t\tannotation SummarizationSetBy = User")
    return "\n".join(lines) + "\n"


def table_tmdl(table: str, cols: list[tuple[str, str, dict]]) -> str:
    path = rf"{EXPORTS_WIN}\{table}.parquet"
    out = [f"table {table}", f"\tlineageTag: {tag(table)}"]
    if table == "dim_date":
        out.append("\tdataCategory: Time")
    out.append("")
    for c in cols:
        out.append(column_tmdl(table, *c))
    out += [
        f"\tpartition {table} = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\t\tlet",
        f'\t\t\t\t    Source = Parquet.Document(File.Contents("{path}"))',
        "\t\t\t\tin",
        "\t\t\t\t    Source",
        "",
        "\tannotation PBI_ResultType = Table",
        "",
    ]
    return "\n".join(out)


def parse_measures(dax: str) -> list[tuple[str, list[str], str]]:
    """Return (name, description lines, expression) for each MEASURE in measures.dax."""
    body = dax.split("DEFINE", 1)[1].split("\n// A quick look", 1)[0]
    measures: list[tuple[str, list[str], str]] = []
    pending_doc: list[str] = []
    cur: tuple[str, list[str], list[str]] | None = None
    for raw in body.splitlines():
        m = re.match(r"^    MEASURE _Measures\[(.+?)\] =\s*(.*)$", raw)
        if m:
            if cur:
                measures.append((cur[0], cur[1], "\n".join(cur[2]).rstrip()))
            first = [m.group(2)] if m.group(2).strip() else []
            cur = (m.group(1), pending_doc, first)
            pending_doc = []
            continue
        if re.match(r"^    //", raw):  # comment at DEFINE level documents the next measure
            text = raw.strip()[2:].strip()
            if not text.startswith("----"):
                pending_doc.append(text)
            continue
        if cur and raw.strip():
            cur[2].append(raw[8:] if raw.startswith("        ") else raw.strip())
    if cur:
        measures.append((cur[0], cur[1], "\n".join(cur[2]).rstrip()))
    return measures


def measures_tmdl() -> str:
    dax = (POWERBI / "measures.dax").read_text(encoding="utf-8")
    out = ["table _Measures", f"\tlineageTag: {tag('_Measures')}", ""]
    measures = parse_measures(dax)
    for name, doc, expr in measures:
        for d in doc:
            out.append(f"\t/// {d}")
        lines = expr.splitlines()
        if len(lines) == 1:
            out.append(f"\tmeasure {q(name)} = {lines[0]}")
        else:
            out.append(f"\tmeasure {q(name)} =")
            out += ["\t\t\t" + ln for ln in lines]
        if name in FORMAT_OF:
            out.append(f"\t\tformatString: {FORMAT_OF[name]}")
        out.append(f"\t\tlineageTag: {tag('_Measures', name)}")
        out.append("")
    out += [
        "\tpartition _Measures = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\t\tlet",
        "\t\t\t\t    Source = #table(type table [Column1 = text], {}),",
        '\t\t\t\t    #"Removed Columns" = Table.RemoveColumns(Source, {"Column1"})',
        "\t\t\t\tin",
        '\t\t\t\t    #"Removed Columns"',
        "",
        "\tannotation PBI_ResultType = Table",
        "",
    ]
    missing = set(FORMAT_OF) - {m[0] for m in measures}
    assert not missing, f"format set for unknown measures: {missing}"
    print(f"{len(measures)} measures")
    return "\n".join(out)


def write_model() -> None:
    tdir = SM / "tables"
    if tdir.exists():
        shutil.rmtree(tdir)
    tdir.mkdir(parents=True)
    for t, cols in TABLES.items():
        (tdir / f"{t}.tmdl").write_text(table_tmdl(t, cols), encoding="utf-8")
    (tdir / "_Measures.tmdl").write_text(measures_tmdl(), encoding="utf-8")
    rel = []
    for ft, fc, tt, tc in RELATIONSHIPS:
        rel += [
            f"relationship {tag('rel', ft, fc)}",
            f"\tfromColumn: {ft}.{fc}",
            f"\ttoColumn: {tt}.{tc}",
            "",
        ]
    (SM / "relationships.tmdl").write_text("\n".join(rel), encoding="utf-8")
    order = list(TABLES) + ["_Measures"]
    model = (SM / "model.tmdl").read_text(encoding="utf-8")
    model = re.sub(r"\nannotation PBI_QueryOrder = .*\n", "\n", model)
    model = re.sub(r"\nref table .*", "", model).rstrip() + "\n"
    model = model.replace(
        "annotation __PBI_TimeIntelligenceEnabled = 0",
        "annotation PBI_QueryOrder = "
        + json.dumps(order, separators=(",", ":"))
        + "\n\nannotation __PBI_TimeIntelligenceEnabled = 0",
    )
    model += "\n" + "\n".join(f"ref table {q(t)}" for t in order) + "\n"
    (SM / "model.tmdl").write_text(model, encoding="utf-8")
    cache = SM.parent / ".pbi" / "cache.abf"
    if cache.exists():
        cache.unlink()


# --------------------------------------------------------------------------- report helpers
VC_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.2.0/schema.json"


def lit(v: str) -> dict:
    return {"expr": {"Literal": {"Value": v}}}


def s(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def col(entity: str, prop: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def meas(prop: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": prop}}


def ref(field: dict) -> str:
    k = "Column" if "Column" in field else "Measure"
    return f"{field[k]['Expression']['SourceRef']['Entity']}.{field[k]['Property']}"


def proj(field: dict, display: str | None = None) -> dict:
    k = "Column" if "Column" in field else "Measure"
    p = {"field": field, "queryRef": ref(field), "nativeQueryRef": field[k]["Property"]}
    if display:
        p["displayName"] = display
    return p


def color(hex_: str) -> dict:
    return {"solid": {"color": lit(s(hex_))}}


ALL = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}


def series(field: dict) -> dict:
    return {"metadata": ref(field)}


def title(text: str | None = None, measure: str | None = None) -> dict:
    props = {"show": lit("true")}
    if measure:
        props["text"] = {"expr": meas(measure)}
    elif text:
        props["text"] = lit(s(text))
    # The Fluent2 base theme turns on an auto subtitle ("X by Y"); the guide has none.
    return {"title": [{"properties": props}], "subTitle": [{"properties": {"show": lit("false")}}]}


def gradient2(input_measure: str, lo: str, hi: str) -> dict:
    return {
        "solid": {
            "color": {
                "expr": {
                    "FillRule": {
                        "Input": meas(input_measure),
                        "FillRule": {
                            "linearGradient2": {
                                "min": {"color": {"Literal": {"Value": s(lo)}}},
                                "max": {"color": {"Literal": {"Value": s(hi)}}},
                                "nullColoringStrategy": {
                                    "strategy": {"Literal": {"Value": "'asZero'"}}
                                },
                            }
                        },
                    }
                }
            }
        }
    }


def gradient3(input_measure: str) -> dict:
    def pt(c: str, v: str) -> dict:
        return {"color": {"Literal": {"Value": s(c)}}, "value": {"Literal": {"Value": v}}}

    return {
        "solid": {
            "color": {
                "expr": {
                    "FillRule": {
                        "Input": meas(input_measure),
                        "FillRule": {
                            "linearGradient3": {
                                "min": pt("#84B9F3", "0D"),
                                "mid": pt("#EFEFEF", "1D"),
                                "max": pt("#F5A3A3", "2D"),
                                "nullColoringStrategy": {
                                    "strategy": {"Literal": {"Value": "'asZero'"}}
                                },
                            }
                        },
                    }
                }
            }
        }
    }


def basic_filter(entity: str, prop: str, values: list[str], negate: bool = False) -> dict:
    cond = {
        "In": {
            "Expressions": [
                {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": prop}}
            ],
            "Values": [[{"Literal": {"Value": v}}] for v in values],
        }
    }
    if negate:
        cond = {"Not": {"Expression": cond}}
    return {
        "Version": 2,
        "From": [{"Name": "t", "Entity": entity, "Type": 0}],
        "Where": [{"Condition": cond}],
    }


def cat_filter(name: str, entity: str, prop: str, values: list[str], negate: bool = False) -> dict:
    return {
        "name": name,
        "field": col(entity, prop),
        "type": "Categorical",
        "filter": basic_filter(entity, prop, values, negate),
    }


class Page:
    def __init__(self, pid: str, display: str, w: int, h: int, **extra) -> None:
        self.pid, self.display, self.w, self.h, self.extra = pid, display, w, h, extra
        self.visuals: list[dict] = []

    def add(
        self,
        name: str,
        vtype: str,
        xywh: tuple[int, int, int, int],
        query: dict | None = None,
        objects: dict | None = None,
        vco: dict | None = None,
        **extra,
    ) -> None:
        i = len(self.visuals)
        x, y, w, h = xywh
        visual: dict = {"visualType": vtype}
        if query:
            visual["query"] = query
        if objects:
            visual["objects"] = objects
        if vco:
            visual["visualContainerObjects"] = vco
        visual["drillFilterOtherVisuals"] = True
        for k in ("syncGroup",):
            if k in extra:
                visual[k] = extra.pop(k)
        v = {
            "$schema": VC_SCHEMA,
            "name": name,
            "position": {
                "x": x,
                "y": y,
                "z": i * 1000,
                "height": h,
                "width": w,
                "tabOrder": i * 1000,
            },
            "visual": visual,
        }
        v.update(extra)
        self.visuals.append(v)

    def write(self) -> None:
        d = RD / "pages" / self.pid
        d.mkdir(parents=True)
        page = {
            "$schema": PAGE_SCHEMA,
            "name": self.pid,
            "displayName": self.display,
            "displayOption": self.extra.pop("displayOption", "FitToPage"),
            "height": self.h,
            "width": self.w,
        }
        page.update(self.extra)
        (d / "page.json").write_text(json.dumps(page, indent=2), encoding="utf-8")
        for v in self.visuals:
            vd = d / "visuals" / v["name"]
            vd.mkdir(parents=True)
            (vd / "visual.json").write_text(json.dumps(v, indent=2), encoding="utf-8")


def qs(**roles: list[dict]) -> dict:
    return {"queryState": {r: {"projections": p} for r, p in roles.items()}}


# --------------------------------------------------------------------------- reusable visuals
STREAM = col("dim_stream", "stream_label")
MONTH = col("dim_date", "month_start")
SHORT = col("dim_root_cause", "short_label")
RCS = meas("Root Cause Share %")


def stream_slicer(p: Page, name: str, xywh) -> None:
    p.add(
        name,
        "slicer",
        xywh,
        qs(Values=[proj(STREAM)]),
        objects={
            "data": [{"properties": {"mode": lit("'Basic'")}}],
            "general": [
                {
                    "properties": {
                        "orientation": lit("1D"),
                        "filter": {
                            "filter": basic_filter("dim_stream", "stream_label", ["'Card issuers'"])
                        },
                    }
                }
            ],
            "selection": [
                {"properties": {"singleSelect": lit("true"), "strictSingleSelect": lit("true")}}
            ],
            "header": [{"properties": {"show": lit("true")}}],
        },
        syncGroup={"groupName": "stream_label", "fieldChanges": True, "filterChanges": True},
    )


def month_slicer(p: Page, name: str, xywh) -> None:
    p.add(
        name,
        "slicer",
        xywh,
        qs(Values=[proj(MONTH)]),
        objects={
            "data": [{"properties": {"mode": lit("'Between'")}}],
        },
        syncGroup={"groupName": "month_start", "fieldChanges": True, "filterChanges": True},
    )


def textbox(p: Page, name: str, xywh, text: str, size: int = 9) -> None:
    p.add(
        name,
        "textbox",
        xywh,
        objects={
            "general": [
                {
                    "properties": {
                        "paragraphs": [
                            {
                                "textRuns": [
                                    {
                                        "value": text,
                                        "textStyle": {"fontSize": f"{size}pt", "color": "#666666"},
                                    }
                                ]
                            }
                        ]
                    }
                }
            ]
        },
    )


def matrix_objects(gradient: dict, measure_field: dict, size: int | None = None) -> dict:
    o = {
        "subTotals": [
            {"properties": {"rowSubtotals": lit("false"), "columnSubtotals": lit("false")}}
        ],
        "values": [
            {
                "properties": {"backColor": gradient},
                "selector": {**ALL, "metadata": ref(measure_field)},
            }
        ],
    }
    if size:
        fs = {"fontSize": lit(f"{size}D")}
        o["values"].insert(0, {"properties": dict(fs)})
        o["columnHeaders"] = [{"properties": dict(fs)}]
        o["rowHeaders"] = [{"properties": dict(fs)}]
    return o


# --------------------------------------------------------------------------- pages
def build_pages() -> list[Page]:
    p1 = Page("p1_executive_summary", "Executive summary", 1280, 720)
    # Headline is 76 high, not 64: two lines of 16 pt do not fit in 64 (WINDOWS_NOTES).
    p1.add(
        "p1_headline",
        "card",
        (20, 16, 1240, 76),
        qs(Values=[proj(meas("Headline"))]),
        objects={
            "labels": [
                {"properties": {"fontSize": lit("16D"), "preserveWhitespace": lit("false")}}
            ],
            "wordWrap": [{"properties": {"show": lit("true")}}],
            "categoryLabels": [{"properties": {"show": lit("false")}}],
        },
        vco={"padding": [{"properties": {"top": lit("4D"), "bottom": lit("4D")}}]},
    )
    stream_slicer(p1, "p1_slicer_stream", (20, 104, 280, 60))
    month_slicer(p1, "p1_slicer_month", (316, 104, 420, 60))
    p1.add(
        "p1_slicer_peer",
        "slicer",
        (752, 104, 508, 60),
        qs(Values=[proj(col("dim_company", "peer_group"))]),
        objects={
            "data": [{"properties": {"mode": lit("'Basic'")}}],
            "general": [{"properties": {"orientation": lit("1D")}}],
        },
        filterConfig={
            "filters": [
                cat_filter(
                    "f_peer_no_bureau",
                    "dim_company",
                    "peer_group",
                    ["'Credit bureaus'"],
                    negate=True,
                )
            ]
        },
    )
    for i, m in enumerate(
        ["Complaints", "MoM % (Latest Month)", "YoY % (Last 12 Months)", "Timely Response %"]
    ):
        p1.add(
            f"p1_card_{i + 1}",
            "card",
            (20 + i * 314, 176, 298, 92),
            qs(Values=[proj(meas(m))]),
            objects={"labels": [{"properties": {"labelDisplayUnits": lit("1D")}}]},
        )
    iss, bur, spk = meas("Issuer Complaints"), meas("Bureau Complaints"), meas("Spike Marker")
    p1.add(
        "p1_trend",
        "lineChart",
        (20, 280, 730, 378),
        qs(
            Category=[proj(MONTH)],
            Y=[proj(iss, "Card issuers"), proj(bur, "Credit bureaus"), proj(spk, "Spike month")],
        ),
        objects={
            "categoryAxis": [
                {"properties": {"axisType": lit("'Continuous'"), "showAxisTitle": lit("false")}}
            ],
            "valueAxis": [{"properties": {"showAxisTitle": lit("false")}}],
            "legend": [{"properties": {"show": lit("true"), "position": lit("'Top'")}}],
            "dataPoint": [
                {"properties": {"fill": color("#257DE0")}, "selector": series(iss)},
                {"properties": {"fill": color("#A6A6A6")}, "selector": series(bur)},
                {"properties": {"fill": color("#F47230")}, "selector": series(spk)},
            ],
            "markers": [
                {"properties": {"show": lit("true")}},
                {"properties": {"show": lit("false")}, "selector": series(iss)},
                {"properties": {"show": lit("false")}, "selector": series(bur)},
                {
                    "properties": {"show": lit("true"), "markerSize": lit("9D")},
                    "selector": series(spk),
                },
            ],
            "lineStyles": [
                {"properties": {"lineChartType": lit("'linear'")}},
                {
                    "properties": {"showMarker": lit("true"), "markerSize": lit("9D")},
                    "selector": series(spk),
                },
            ],
            "labels": [
                {"properties": {"show": lit("true")}},
                {"properties": {"showSeries": lit("false")}, "selector": series(iss)},
                {"properties": {"showSeries": lit("false")}, "selector": series(bur)},
                {"properties": {"showSeries": lit("true")}, "selector": series(spk)},
            ],
        },
        vco=title(measure="Spike Note"),
    )
    p1.add(
        "p1_mix",
        "clusteredBarChart",
        (766, 280, 494, 378),
        {
            **qs(Category=[proj(SHORT)], Y=[proj(RCS)]),
            "sortDefinition": {
                "sort": [{"field": RCS, "direction": "Descending"}],
                "isDefaultSort": False,
            },
        },
        objects={
            "categoryAxis": [{"properties": {"showAxisTitle": lit("false")}}],
            "valueAxis": [{"properties": {"show": lit("false")}}],
            "labels": [{"properties": {"show": lit("true")}}],
            "dataPoint": [
                {
                    "properties": {
                        "fill": {
                            "solid": {
                                "color": {
                                    "expr": {
                                        "Aggregation": {
                                            "Expression": col("dim_root_cause", "colour"),
                                            "Function": 3,
                                        }
                                    }
                                }
                            }
                        }
                    },
                    "selector": ALL,
                }
            ],
        },
        vco=title(measure="Title Mix"),
    )
    textbox(
        p1,
        "p1_footnote",
        (20, 668, 1240, 40),
        "Volumes are exact counts of CFPB credit-card complaints. Root-cause shares and response "
        "rates are estimates from a labelled sample of narratives. Complaints are unverified, and "
        "some are repeated template letters. The three credit bureaus are shown separately because "
        "they don't issue cards.",
    )

    p2 = Page(
        "p2_root_cause_drilldown", "Root-cause drilldown", 1280, 1080, displayOption="FitToWidth"
    )
    stream_slicer(p2, "p2_slicer_stream", (20, 16, 280, 60))
    month_slicer(p2, "p2_slicer_month", (316, 16, 420, 60))
    p2.add(
        "p2_matrix_month",
        "pivotTable",
        (20, 88, 1240, 270),
        qs(Rows=[proj(SHORT)], Columns=[proj(col("dim_date", "year_month"))], Values=[proj(RCS)]),
        objects=matrix_objects(gradient2("Root Cause Share %", "#F2F7FE", "#519CED"), RCS, size=8),
        vco=title(measure="Title Growth"),
    )
    cmp = meas("Complaints")
    p2.add(
        "p2_small_multiples",
        "lineChart",
        (20, 370, 610, 330),
        qs(Category=[proj(MONTH)], Y=[proj(cmp)], Rows=[proj(SHORT)]),
        objects={
            "lineStyles": [{"properties": {"lineChartType": lit("'linear'")}}],
            "smallMultiplesLayout": [
                {"properties": {"rowCount": lit("2L"), "columnCount": lit("5L")}}
            ],
            "dataPoint": [{"properties": {"fill": color("#257DE0")}, "selector": series(cmp)}],
            "categoryAxis": [{"properties": {"showAxisTitle": lit("false")}}],
            "valueAxis": [{"properties": {"showAxisTitle": lit("false")}}],
        },
        vco=title("Monthly complaints by root cause"),
    )
    unt = meas("Untimely Complaints")
    p2.add(
        "p2_outcomes",
        "tableEx",
        (646, 370, 614, 330),
        {
            **qs(
                Values=[
                    proj(SHORT),
                    proj(cmp),
                    proj(meas("Timely Response %")),
                    proj(unt),
                    proj(meas("Monetary Relief %")),
                    proj(meas("Labelled Narratives")),
                ]
            ),
            "sortDefinition": {
                "sort": [{"field": unt, "direction": "Descending"}],
                "isDefaultSort": False,
            },
        },
        vco=title(measure="Title Outcomes"),
    )
    p2.add(
        "p2_heatmap_issue",
        "pivotTable",
        (20, 712, 1240, 310),
        qs(Rows=[proj(col("fact_complaint", "issue"))], Columns=[proj(SHORT)], Values=[proj(RCS)]),
        objects=matrix_objects(gradient2("Root Cause Share %", "#F2F7FE", "#519CED"), RCS),
        vco=title("What each CFPB issue hides: root-cause share within the issue"),
    )
    textbox(
        p2,
        "p2_note",
        (20, 1032, 1240, 32),
        "Estimates from labelled narratives. Cells with few labelled narratives are noisy.",
    )

    dt_rc, dt_co = col("dim_root_cause", "short_label"), col("dim_company", "company_short")
    p4 = Page(
        "p4_sample_complaints",
        "Sample complaints",
        1280,
        720,
        visibility="HiddenInViewMode",
        pageBinding={
            "name": "dt_sample_complaints",
            "type": "Drillthrough",
            "referenceScope": "Default",
            "parameters": [
                {"name": "dtp_root_cause", "boundFilter": "dt_root_cause", "fieldExpr": dt_rc},
                {"name": "dtp_company", "boundFilter": "dt_company", "fieldExpr": dt_co},
            ],
        },
        filterConfig={
            "filters": [
                {
                    "name": "dt_root_cause",
                    "field": dt_rc,
                    "type": "Categorical",
                    "howCreated": "Drillthrough",
                },
                {
                    "name": "dt_company",
                    "field": dt_co,
                    "type": "Categorical",
                    "howCreated": "Drillthrough",
                },
                cat_filter("f_evidence_found", "fact_complaint", "evidence_found", ["true"]),
            ]
        },
    )
    p4.add(
        "p4_back",
        "actionButton",
        (20, 20, 40, 40),
        objects={
            "icon": [{"properties": {"shapeType": lit("'back'")}, "selector": {"id": "default"}}],
        },
        vco={"visualLink": [{"properties": {"show": lit("true"), "type": lit("'Back'")}}]},
        howCreated="InsertVisualButton",
    )
    p4.add(
        "p4_table",
        "tableEx",
        (20, 88, 1240, 600),
        qs(
            Values=[
                proj(col("fact_complaint", "complaint_id")),
                proj(col("dim_date", "date")),
                proj(col("fact_complaint", "company_name")),
                proj(col("fact_complaint", "issue")),
                proj(col("fact_complaint", "evidence_span")),
            ]
        ),
        objects={
            "values": [{"properties": {"wordWrap": lit("true")}}],
            "columnWidth": [
                {
                    "properties": {"value": lit("560D")},
                    "selector": {"metadata": "fact_complaint.evidence_span"},
                }
            ],
        },
        vco=title("Sample complaints with the quote behind each label"),
    )

    p3 = Page(
        "p3_company_benchmark",
        "Company benchmark",
        1280,
        720,
        filterConfig={
            "filters": [cat_filter("f_issuer_only", "dim_stream", "stream", ["'issuer'"])]
        },
    )
    p3.add(
        "p3_slicer_company",
        "slicer",
        (20, 16, 280, 60),
        qs(Values=[proj(dt_co)]),
        objects={"data": [{"properties": {"mode": lit("'Dropdown'")}}]},
        filterConfig={
            "filters": [
                cat_filter(
                    "f_company_no_bureau",
                    "dim_company",
                    "company_short",
                    ["'Credit bureaus'"],
                    negate=True,
                )
            ]
        },
    )
    month_slicer(p3, "p3_slicer_month", (316, 16, 420, 60))
    p3.add(
        "p3_matrix_benchmark",
        "pivotTable",
        (20, 88, 1240, 330),
        qs(Rows=[proj(dt_co)], Columns=[proj(SHORT)], Values=[proj(RCS)]),
        objects=matrix_objects(gradient3("Share Index vs Peers"), RCS),
        vco=title(measure="Title Benchmark"),
    )
    p3.add(
        "p3_scatter",
        "scatterChart",
        (20, 430, 760, 270),
        qs(Category=[proj(dt_co)], X=[proj(cmp)], Y=[proj(meas("Timely Response %"))]),
        objects={
            "categoryLabels": [{"properties": {"show": lit("true")}}],
            "legend": [{"properties": {"show": lit("false")}}],
            "dataPoint": [{"properties": {"fill": color("#257DE0")}}],
            "markers": [{"properties": {"markerSize": lit("8D")}}],
            "bubbles": [{"properties": {"bubbleSize": lit("8D"), "markerSize": lit("8D")}}],
        },
        vco=title("Complaint volume and timely response by issuer"),
    )
    textbox(
        p3,
        "p3_note",
        (796, 430, 464, 270),
        "How to read this: each cell is the share of a company's complaints with that root cause. "
        "Red means above the share for all issuers together, blue means below. More complaints "
        "doesn't mean worse service: the data has no customer or account counts, so larger issuers "
        'get more complaints. "All other issuers" pools every issuer outside the top ten.',
        size=10,
    )
    return [p1, p2, p3, p4]


def write_report() -> None:
    pages_dir = RD / "pages"
    if pages_dir.exists():
        shutil.rmtree(pages_dir)
    pages_dir.mkdir(parents=True)
    pages = build_pages()
    for p in pages:
        p.write()
    (pages_dir / "pages.json").write_text(
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
                "pageOrder": [p.pid for p in pages],
                "activePageName": pages[0].pid,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # Custom theme (BUILD_GUIDE step 2.3)
    reg = RP / "StaticResources" / "RegisteredResources"
    reg.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(POWERBI / "theme.json", reg / "CardCause.json")
    rj_path = RD / "report.json"
    rj = json.loads(rj_path.read_text(encoding="utf-8"))
    base = rj["themeCollection"]["baseTheme"]
    rj["themeCollection"]["customTheme"] = {
        "name": "CardCause.json",
        "reportVersionAtImport": base["reportVersionAtImport"],
        "type": "RegisteredResources",
    }
    rj["resourcePackages"] = [
        r for r in rj["resourcePackages"] if r["type"] != "RegisteredResources"
    ] + [
        {
            "name": "RegisteredResources",
            "type": "RegisteredResources",
            "items": [{"name": "CardCause.json", "path": "CardCause.json", "type": "CustomTheme"}],
        }
    ]
    rj_path.write_text(json.dumps(rj, indent=2), encoding="utf-8")


if __name__ == "__main__":
    import sys

    if "--report-only" not in sys.argv:
        write_model()
    write_report()
    print("done")
