"""Plotly figures for the pack. Figures are built from data only."""

from __future__ import annotations

import plotly.graph_objects as go

BLUE, ORANGE, GREY, INK, GRID = "#257de0", "#f47230", "#9c9c9c", "#191919", "#e6e6e6"


def _layout(fig: go.Figure, title: str, height: int = 360, yaxis: str = "") -> go.Figure:
    fig.update_layout(
        title={"text": title, "font": {"size": 15, "color": INK}, "x": 0.0},
        height=height,
        margin={"l": 60, "r": 20, "t": 50, "b": 50},
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"color": INK, "size": 12},
        yaxis={"title": yaxis, "gridcolor": GRID, "zeroline": True, "zerolinecolor": GREY},
        xaxis={"showgrid": False},
        showlegend=False,
    )
    return fig


def _waterfall(labels, values, kinds, fmt, title, yaxis) -> go.Figure:
    measure = ["absolute" if k == "total" else "relative" for k in kinds]
    fig = go.Figure(
        go.Waterfall(
            x=labels,
            y=values,
            measure=measure,
            text=[fmt(v) for v in values],
            textposition="outside",
            connector={"line": {"color": GREY, "width": 1}},
            increasing={"marker": {"color": BLUE}},
            decreasing={"marker": {"color": ORANGE}},
            totals={"marker": {"color": GREY}},
        )
    )
    return _layout(fig, title, 380, yaxis)


def fig_nii_waterfall(att: dict) -> go.Figure:
    n, a, lb = att["net"], att["assets_leg"], att["liabilities_leg"]
    labels = [
        "NII 9M25",
        "Asset volume",
        "Funding volume",
        "Asset yield",
        "Funding cost",
        "Volume x rate",
        "NII 9M26",
    ]
    values = [
        att["nii"]["p0"],
        a["volume"],
        lb["volume"],
        a["rate"],
        lb["rate"],
        n["cross"],
        att["nii"]["p1"],
    ]
    kinds = ["total", "d", "d", "d", "d", "d", "total"]
    return _waterfall(
        labels,
        values,
        kinds,
        lambda v: f"{v:,.0f}",
        "Mandiri bank-only NII, 9M25 to 9M26 (IDR bn)",
        "IDR bn",
    )


def fig_nim_bridge(bridge: dict) -> go.Figure:
    s = bridge["steps"]
    return _waterfall(
        [x["label"] for x in s],
        [x["bps"] for x in s],
        [x["kind"] for x in s],
        lambda v: f"{v:,.1f}",
        "Mandiri bank-only NIM bridge (bp)",
        "bp",
    )


def _bar(x, y, fmt, title, yaxis, limit=None, limit_label="", color=BLUE, colors=None, height=340):
    fig = go.Figure(
        go.Bar(
            x=x,
            y=y,
            text=[fmt(v) for v in y],
            textposition="outside",
            marker={"color": colors or color},
            cliponaxis=False,
        )
    )
    if limit is not None:
        fig.add_hline(
            y=limit,
            line={"color": INK, "dash": "dash", "width": 1.5},
            annotation_text=limit_label,
            annotation_position="top left",
        )
    return _layout(fig, title, height, yaxis)


def fig_eve_scenarios(irrbb: dict, outlier: float) -> go.Figure:
    cl = irrbb["delta_eve"]["combined_loss"]
    names = list(cl)
    vals = [cl[k]["pct_of_tier1"] * 100 for k in names]
    return _bar(
        names,
        vals,
        lambda v: f"{v:.2f}%",
        "dEVE loss by scenario, % of Tier 1 (BCA-calibrated engine)",
        "% of Tier 1",
        outlier * 100,
        f"Outlier threshold {outlier:.0%} (SEOJK 12/2018)",
    )


def fig_case_eve(irrbb: dict, outlier: float) -> go.Figure:
    c = irrbb["case_study"]
    keys = [
        ("before", "Before"),
        ("after_irs", f"After {c['irs_choice']['tenor_years']:.0f}Y swap"),
        ("after_conversion", "After conversion"),
        ("after_both", "After both"),
    ]
    vals = [c[k]["worst_loss_pct_tier1"] * 100 for k, _ in keys]
    return _bar(
        [n for _, n in keys],
        vals,
        lambda v: f"{v:.2f}%",
        f"Case bank worst dEVE, % of Tier 1 ({c['hike_bp']:+.0f} bp hike case)",
        "% of Tier 1",
        outlier * 100,
        f"Outlier threshold {outlier:.0%}",
        color=BLUE,
        colors=[ORANGE] + [BLUE] * 3,
    )


def fig_stress_lcr(liq: dict, lcr_min: float) -> go.Figure:
    sc = liq["stress_scenarios"]
    names = [s["name"].split(".")[0] for s in sc]
    full = [s["name"] for s in sc]
    fig = _bar(
        names,
        [s["lcr"] * 100 for s in sc],
        lambda v: f"{v:.2f}%",
        "LCR by scenario (Mandiri bank-only calibration)",
        "LCR, %",
        lcr_min * 100,
        f"Regulatory minimum {lcr_min:.0%}",
    )
    fig.update_traces(hovertext=full, hoverinfo="text+y")
    return fig


def fig_cfp_walk(liq: dict, lcr_min: float) -> go.Figure:
    c = liq["cfp_actions"]["D. Combined (B and C)"]
    labels = ["Before"] + [a["action"] for a in c["actions"]]
    short = ["Before", "Term repo", "Stop renewals", "TD Valas"]
    vals = [c["pre_action_lcr"] * 100] + [a["cumulative_lcr"] * 100 for a in c["actions"]]
    fig = _bar(
        short,
        vals,
        lambda v: f"{v:.2f}%",
        "Combined stress: cumulative LCR after each action",
        "LCR, %",
        lcr_min * 100,
        f"Regulatory minimum {lcr_min:.0%}",
        colors=[ORANGE] + [BLUE] * 3,
    )
    fig.update_traces(hovertext=labels, hoverinfo="text+y")
    fig.update_yaxes(range=[min(vals) - 5, lcr_min * 100 + 3])
    return fig


def fig_ftp(ftp: dict) -> go.Figure:
    m = ftp["case_study"]["origination_margin_bn"]
    fig = go.Figure()
    fig.add_bar(
        name="Pooled FTP",
        x=["Corporate Banking", "Treasury"],
        y=[m["pooled_corp_banking"], m["pooled_treasury"]],
        marker={"color": ORANGE},
        text=[f"{m['pooled_corp_banking']:,.1f}", f"{m['pooled_treasury']:,.1f}"],
        textposition="outside",
    )
    fig.add_bar(
        name="Matched-maturity FTP",
        x=["Corporate Banking", "Treasury"],
        y=[m["matched_corp_banking"], m["matched_treasury"]],
        marker={"color": BLUE},
        text=[f"{m['matched_corp_banking']:,.1f}", f"{m['matched_treasury']:,.1f}"],
        textposition="outside",
    )
    cs = ftp["case_study"]
    _layout(
        fig,
        f"Year-1 origination margin on the IDR {cs['principal_idr_bn']:,.0f} bn "
        f"{cs['maturity_years']:.0f}Y loan (IDR bn)",
        340,
        "IDR bn",
    )
    fig.update_layout(showlegend=True, barmode="group", legend={"orientation": "h", "y": -0.15})
    return fig
