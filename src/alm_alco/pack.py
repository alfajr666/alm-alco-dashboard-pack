"""Render the self-contained HTML ALCO pack and the Markdown memo from data only."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import plotly.offline as po
from jinja2 import Environment, FileSystemLoader, StrictUndefined

from . import __version__, params, plots
from .data import get_path
from .decisions import fmt_decision
from .kpis import AMBER, GREEN, INFO, RED, fmt_value

TEMPLATE_DIR = Path(__file__).parent / "templates"
CONVENTION_TEXT = {
    "separate": "the volume x rate cross term is reported on its own line (volume at the old rate, "
    "rate on the old balance).",
    "to_rate": "the cross term is added to the rate effect "
    "(rate effect measured on the new balance).",
    "to_volume": "the cross term is added to the volume effect.",
    "midpoint": "the cross term is split equally between volume and rate.",
}


def _signed(v: float, nd: int = 0) -> str:
    return f"{v:+,.{nd}f}"


def plotly_cdn() -> str:
    return f"https://cdn.plot.ly/plotly-{po.get_plotlyjs_version()}.min.js"


def build_figures(summaries: dict, att: dict, bridge: dict, reg: dict) -> dict:
    out = {
        "nii": plots.fig_nii_waterfall(att),
        "nim": plots.fig_nim_bridge(bridge),
        "eve": plots.fig_eve_scenarios(summaries["irrbb"], reg["eve_outlier_pct_tier1"].value_dec),
        "case_eve": plots.fig_case_eve(summaries["irrbb"], reg["eve_outlier_pct_tier1"].value_dec),
        "liq": plots.fig_stress_lcr(summaries["liq"], reg["lcr_min"].value_dec),
        "cfp": plots.fig_cfp_walk(summaries["liq"], reg["lcr_min"].value_dec),
        "ftp": plots.fig_ftp(summaries["ftp"]),
    }
    return out


def fig_html(fig) -> str:
    return fig.to_html(full_html=False, include_plotlyjs=False, config={"displaylogo": False})


def build_context(
    summaries, att, bridge, kpis, realised, decisions, reg, att_inputs, data_gaps, generated_at
) -> dict:
    all_k = kpis + realised
    limited = [k for k in kpis if k["status"] != INFO]
    counts = {s: sum(k["status"] == s for k in limited) for s in (RED, AMBER, GREEN)}
    counts["total"] = len(limited)
    attention = [k for k in limited if k["status"] in (RED, AMBER)]
    base_bad = [
        k["label"] for k in kpis if k["group"] == "Base position" and k["status"] in (RED, AMBER)
    ]
    groups = []
    for g in dict.fromkeys(k["group"] for k in all_k):
        groups.append((g, [k for k in all_k if k["group"] == g]))
    n = att["net"]
    a, lg = att["assets_leg"], att["liabilities_leg"]
    rows = [
        ("Volume", a["volume"], lg["volume"], n["volume"]),
        ("Rate", a["rate"], lg["rate"], n["rate"]),
        ("Volume x rate cross term", a["cross"], lg["cross"], n["cross"]),
        ("Mix (not identifiable)", 0.0, 0.0, n["mix"]),
        ("Total change", a["total"], lg["total"], n["total"]),
    ]
    att_rows = [
        {
            "label": r[0],
            "assets": _signed(r[1], 1),
            "liabilities": _signed(r[2], 1),
            "net": _signed(r[3], 1),
        }
        for r in rows
    ]
    bridge_rows = [
        {
            "label": s["label"],
            "bps": f"{s['bps']:.1f}" if s["kind"] == "total" else _signed(s["bps"], 1),
        }
        for s in bridge["steps"]
    ]
    irrbb, liq, ftp = summaries["irrbb"], summaries["liq"], summaries["ftp"]
    K = {k["id"]: k for k in all_k}
    case = irrbb["case_40bps"]
    cs = ftp["case_study"]
    ewc = irrbb["delta_eve_worst"]
    package = get_path(summaries, "irrbb:case_40bps/hedge_cost_total_idr_bn_per_year")
    ctx = {
        "banner": params.BANNER,
        "as_of": params.AS_OF,
        "generated_at": generated_at,
        "version": __version__,
        "plotly_cdn": plotly_cdn(),
        "mandiri_bank": f"{att_inputs.bank}, {att_inputs.basis.replace('_', '-')}",
        "counts": counts,
        "attention": attention,
        "base_flags": "; ".join(base_bad) or "none",
        "kpi_groups": groups,
        "decisions": decisions,
        "nim": {
            "p0": f"{att_inputs.p0.nim_dec * 100:.2f}%",
            "p1": f"{att_inputs.p1.nim_dec * 100:.2f}%",
            "change": f"{bridge['nim_change_bps']:+.1f} bp",
        },
        "att": {
            "nii_change": f"IDR {att['nii']['change']:,.1f} bn",
            "volume": _signed(n["volume"], 1),
            "rate": _signed(n["rate"], 1),
            "cross": _signed(n["cross"], 1),
            "convention_text": CONVENTION_TEXT[att["convention"]],
        },
        "att_asof": {"p0": att_inputs.p0.as_of, "p1": att_inputs.p1.as_of},
        "att_rows": att_rows,
        "bridge_rows": bridge_rows,
        "package_cost": fmt_decision(package, "idr_bn_pa"),
        "irrbb_bank": params.CALIBRATION["irrbb"]["bank"],
        "eve_worst": {
            "pct": K["eve_worst"]["display"],
            "scenario": ewc["scenario"].replace("_", " "),
            "threshold": f"{ewc['outlier_threshold_pct_of_tier1']:.0%}",
        },
        "nii_worst": {
            "loss": f"IDR {get_path(summaries, 'irrbb:delta_nii_worst/loss_idr_bn'):,.0f} bn",
            "pct": K["nii_worst"]["display"],
        },
        "case": {
            "scale": f"{case['parameters']['scale_vs_disclosure']:.0%}",
            "hike": f"{case['hike_bp']:+.0f} bp",
            "nii_before": f"IDR {abs(case['before']['nii_hike_idr_bn']):,.0f} bn",
            "nim_before": K["case_nim_before"]["display"],
            "nim_after": K["case_nim_after"]["display"],
            "eve_before": K["case_eve_before"]["display"],
            "eve_after": K["case_eve_after"]["display"],
            "eve_status_before": K["case_eve_before"]["status"],
            "irs_tenor": f"{case['irs_choice']['tenor_years']:.0f}-year",
        },
        "liq_bank": params.CALIBRATION["liq"]["bank"],
        "liq_asof": params.CALIBRATION["liq"]["as_of"],
        "lcr": K["lcr"]["display"],
        "nsfr": K["nsfr"]["display"],
        "lcr_reg": reg["lcr_min"].citation.split(" Pasal")[0],
        "nsfr_reg": reg["nsfr_min"].citation.split(" Pasal")[0],
        "lcr_min": f"{reg['lcr_min'].value_dec:.0%}",
        "nsfr_min": f"{reg['nsfr_min'].value_dec:.0%}",
        "stress": {
            "pre": K["stress_lcr_pre"]["display"],
            "post": K["stress_lcr_post"]["display"],
            "resid": K["stress_residual"]["display"],
        },
        "scenarios": [
            {
                "name": s["name"],
                "lcr": f"{s['lcr'] * 100:.2f}%",
                "nsfr": f"{s['nsfr'] * 100:.2f}%",
                "days": f"{s['survival_days']:.1f}",
            }
            for s in liq["stress_scenarios"]
        ],
        "ftp": {
            "principal": f"{cs['principal_idr_bn']:,.0f}",
            "tenor": f"{cs['maturity_years']:.0f}",
            "customer_rate": f"{cs['customer_rate_dec'] * 100:.2f}%",
            "pooled_bps": fmt_value(ftp["highlights"]["case_pooled_margin_bps"], "bps"),
            "matched_bps": K["ftp_corp_margin"]["display"],
            "treasury_bps": K["ftp_treasury_carry"]["display"],
        },
        "upstream": [
            {
                "repo": params.UPSTREAM_REPOS[k],
                "bank": params.CALIBRATION[k]["bank"],
                "as_of": summaries[k]["as_of"],
                "generated_at": summaries[k]["generated_at"],
            }
            for k in ("ftp", "irrbb", "liq")
        ],
        "limits": [
            {"name": "LCR minimum", "type": "regulatory", "citation": reg["lcr_min"].citation},
            {"name": "NSFR minimum", "type": "regulatory", "citation": reg["nsfr_min"].citation},
            {
                "name": "dEVE outlier threshold",
                "type": "regulatory",
                "citation": reg["eve_outlier_pct_tier1"].citation,
            },
            {
                "name": "RIM target band",
                "type": "regulatory",
                "citation": reg["rim_lower"].citation,
            },
            {
                "name": "LDR, dNII/NII, FTP margin",
                "type": "no published limit",
                "citation": (
                    "monitored only; no regulatory limit and no bank discloses an internal one"
                ),
            },
        ],
        "data_gaps": data_gaps,
    }
    return ctx


def _env() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        undefined=StrictUndefined,
        autoescape=lambda name: bool(name) and name.endswith(".html.j2"),
    )


def render_html(ctx: dict, figs: dict) -> str:
    from markupsafe import Markup

    c = dict(ctx)
    c["figs"] = {k: Markup(fig_html(v)) for k, v in figs.items()}
    c["plotly_js"] = Markup(po.get_plotlyjs().replace("</script", "<\\/script"))
    return _env().get_template("alco_pack.html.j2").render(**c)


def render_memo(ctx: dict) -> str:
    return _env().get_template("alco_memo.md.j2").render(**ctx)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
