"""End-to-end: vendored upstream + sourced Mandiri figures -> pack, memo, summary.json."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import attribution, data, decisions, kpis, pack, params

DATA_GAPS = [
    "GAP-P4-01: Mandiri interest income by earning-asset class (loans/securities/placements) and "
    "interest expense by funding class (CASA/time deposits/borrowings) are not in the Q3 2026 "
    "publication read; the rate/volume split is at total earning-asset level and the mix effect "
    "is not identifiable.",
    "GAP-P4-02: Mandiri average (or 2025-09-30) balances by class were not retrievable; average "
    "earning assets are implied from disclosed NII and NIM (NIM printed to two decimals).",
    "GAP-P4-03: The 2026-09-30 balance-sheet column order in the retrieved Mandiri PDF text was "
    "ambiguous, so no balance-sheet line is used in this pack; LDR, NIM, interest income and "
    "expense are used because they were cross-checked.",
    "GAP-P4-04: The three upstream engines are calibrated to different banks (FTP: no single bank, "
    "IRRBB: BCA, liquidity: Mandiri); no like-for-like single-bank KPI set exists.",
    "GAP-P4-05: dNII is expressed against BCA's disclosed projected income (2026-06-30); the P2 "
    "summary does not carry that denominator, so it is read from P2's vendored raw BCA table.",
]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(convention: str = "separate", outputs: Path = params.OUTPUTS, write: bool = True) -> dict:
    summaries = data.load_upstream()
    raw = data.load_mandiri_raw()
    inputs = data.build_attribution_inputs(raw)
    if write:
        (params.PROCESSED / "attribution_inputs.json").write_text(
            json.dumps(inputs.model_dump(), indent=2) + "\n"
        )
    reg, ill = data.load_limits()
    bca_base = data.load_bca_nii_base()
    att = attribution.decompose_nii(inputs, convention)
    bridge = attribution.nim_bridge(att)
    kp = kpis.build_kpis(summaries, inputs, reg, ill, bca_base)
    realised = kpis.realised_kpis(att, bridge, inputs)
    dec = decisions.resolve_decisions(data.load_decisions(), summaries)
    gaps = DATA_GAPS + [
        f"upstream {k}: {g}" for k in ("ftp", "irrbb", "liq") for g in summaries[k]["data_gaps"]
    ]
    generated_at = pack.now_iso()
    ctx = pack.build_context(
        summaries, att, bridge, kp, realised, dec, reg, ill, inputs, gaps, generated_at
    )
    figs = pack.build_figures(summaries, att, bridge, reg)
    html = pack.render_html(ctx, figs)
    memo = pack.render_memo(ctx)
    all_conv = {
        c: {k: v for k, v in attribution.decompose_nii(inputs, c)["net"].items()}
        for c in attribution.CONVENTIONS
    }
    summary = {
        "project": "alm-alco-dashboard-pack",
        "as_of": params.AS_OF,
        "generated_at": generated_at,
        "units": {"idr": "IDR bn", "usd": "USD mn", "rates": "decimal"},
        "data_gaps": gaps,
        "banner": params.BANNER,
        "upstream": {
            k: {
                "repo": params.UPSTREAM_REPOS[k],
                "file": f"data/raw/upstream/{params.UPSTREAM_FILES[k]}",
                "sha256": _sha(params.UPSTREAM_DIR / params.UPSTREAM_FILES[k]),
                "generated_at": summaries[k]["generated_at"],
                "calibration_bank": params.CALIBRATION[k]["bank"],
                "as_of_position": params.CALIBRATION[k]["as_of"],
            }
            for k in ("ftp", "irrbb", "liq")
        },
        "kpis": kp + realised,
        "kpi_counts": ctx["counts"],
        "attribution": {
            "bank": inputs.bank,
            "basis": inputs.basis,
            "period": {
                "p0": inputs.p0.as_of,
                "p1": inputs.p1.as_of,
                "months": inputs.months_in_period,
            },
            "method": "average earning assets implied from NII and NIM; rate/volume at total level",
            "decomposition": att,
            "nim_bridge": bridge,
            "net_effects_by_convention": all_conv,
        },
        "decisions": dec,
        "limits": {
            "regulatory": {k: v.model_dump() for k, v in reg.items()},
            "illustrative_internal_limit": ill,
        },
    }
    if write:
        outputs.mkdir(parents=True, exist_ok=True)
        (outputs / "alco_pack.html").write_text(html)
        (outputs / "alco_memo.md").write_text(memo)
        (outputs / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        figdir = outputs / "figures"
        figdir.mkdir(exist_ok=True)
        for name, fig in figs.items():
            fig.write_html(str(figdir / f"{name}.html"), include_plotlyjs="cdn")
    summary["_html"], summary["_memo"], summary["_ctx"] = html, memo, ctx
    return summary
