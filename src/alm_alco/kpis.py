"""KPI table with limits and RAG status. Values are read from the vendored upstream summaries
(byte-for-byte: no rounding before display) or derived by a stated formula."""

from __future__ import annotations

from . import params
from .data import get_path

RED, AMBER, GREEN, INFO = "RED", "AMBER", "GREEN", "INFO"
REG, ILL = "regulatory", "illustrative internal limit"


def rag_min(value: float, red_below: float, amber_below: float | None) -> str:
    """Higher is better. Red below the minimum; amber below the early-warning level."""
    if value < red_below:
        return RED
    if amber_below is not None and value < amber_below:
        return AMBER
    return GREEN


def rag_max(value: float, red_above: float, amber_above: float | None) -> str:
    """Lower is better. Red above the maximum; amber above the early-warning level."""
    if value > red_above:
        return RED
    if amber_above is not None and value > amber_above:
        return AMBER
    return GREEN


def fmt_value(value: float, unit: str) -> str:
    if unit == "pct":
        return f"{value * 100:.2f}%"
    if unit == "bps":
        return f"{value:.1f} bp"
    if unit == "idr_bn":
        return f"IDR {value:,.1f} bn"
    raise ValueError(unit)


def _kpi(**kw) -> dict:
    kw.setdefault("limit_text", "No limit set (information only)")
    kw.setdefault("limit_type", None)
    kw.setdefault("derived_formula", None)
    kw["display"] = fmt_value(kw["value"], kw["unit"])
    return kw


def build_kpis(summaries: dict, att_inputs, reg: dict, ill: dict, bca_base: dict) -> list[dict]:
    cal = params.CALIBRATION
    kp: list[dict] = []

    def up(key, path):
        return get_path(summaries, f"{key}:{path}")

    def add(**kw):
        kp.append(_kpi(**kw))

    # ---- base position
    ldr = att_inputs.p1.ldr_dec
    add(
        id="ldr",
        group="Base position",
        label="Loan-to-deposit ratio (LDR)",
        unit="pct",
        value=ldr,
        status=rag_max(ldr, ill["ldr_max_red_dec"], ill["ldr_max_amber_dec"]),
        limit_text=(
            f"Max {ill['ldr_max_red_dec']:.0%} red, above {ill['ldr_max_amber_dec']:.0%} amber "
            "(illustrative internal limit; no regulatory LDR minimum or maximum is applied here)"
        ),
        limit_type=ILL,
        calibration_bank=cal["mandiri"]["bank"],
        as_of=att_inputs.p1.as_of,
        source="data/raw/mandiri_9m_bank_only_2026q3.json (SOURCES M3)",
        source_ref=None,
        derived_formula="ldr_pct / 100",
    )
    lcr = up("liq", "lcr/lcr")
    add(
        id="lcr",
        group="Base position",
        label="Liquidity Coverage Ratio (LCR)",
        unit="pct",
        value=lcr,
        status=rag_min(lcr, reg["lcr_min"].value_dec, ill["lcr_amber_below_dec"]),
        limit_text=(
            f"Min {reg['lcr_min'].value_dec:.0%} ({reg['lcr_min'].citation}); amber below "
            f"{ill['lcr_amber_below_dec']:.0%} (illustrative internal limit)"
        ),
        limit_type=REG,
        calibration_bank=cal["liq"]["bank"],
        as_of=cal["liq"]["as_of"],
        source="alm-basel3-liquidity-engine_summary.json",
        source_ref="liq:lcr/lcr",
    )
    nsfr = up("liq", "nsfr/nsfr")
    add(
        id="nsfr",
        group="Base position",
        label="Net Stable Funding Ratio (NSFR)",
        unit="pct",
        value=nsfr,
        status=rag_min(nsfr, reg["nsfr_min"].value_dec, ill["nsfr_amber_below_dec"]),
        limit_text=(
            f"Min {reg['nsfr_min'].value_dec:.0%} ({reg['nsfr_min'].citation}); amber below "
            f"{ill['nsfr_amber_below_dec']:.0%} (illustrative internal limit)"
        ),
        limit_type=REG,
        calibration_bank=cal["liq"]["bank"],
        as_of=cal["liq"]["as_of"],
        source="alm-basel3-liquidity-engine_summary.json",
        source_ref="liq:nsfr/nsfr",
    )
    eve = up("irrbb", "delta_eve_worst/pct_of_tier1")
    add(
        id="eve_worst",
        group="Base position",
        label="Worst dEVE / Tier 1 (six scenarios, loss-positive)",
        unit="pct",
        value=eve,
        status=rag_max(
            eve, reg["eve_outlier_pct_tier1"].value_dec, ill["eve_amber_above_pct_tier1_dec"]
        ),
        limit_text=(
            f"Outlier above {reg['eve_outlier_pct_tier1'].value_dec:.0%} of Tier 1 "
            f"({reg['eve_outlier_pct_tier1'].citation}); amber above "
            f"{ill['eve_amber_above_pct_tier1_dec']:.0%} (illustrative internal limit)"
        ),
        limit_type=REG,
        calibration_bank=cal["irrbb"]["bank"],
        as_of=cal["irrbb"]["as_of"],
        source="alm-irrbb-repricing-engine_summary.json",
        source_ref="irrbb:delta_eve_worst/pct_of_tier1",
    )
    nii_loss = up("irrbb", "delta_nii_worst/loss_idr_bn")
    base_bn = bca_base["projected_income_idr_mn"] / params.IDR_MN_PER_BN
    nii_ratio = nii_loss / base_bn
    add(
        id="nii_worst",
        group="Base position",
        label="Worst 12m dNII / projected NII (parallel shocks, loss-positive)",
        unit="pct",
        value=nii_ratio,
        status=rag_max(
            nii_ratio,
            ill["nii_loss_red_above_pct_nii_dec"],
            ill["nii_loss_amber_above_pct_nii_dec"],
        ),
        limit_text=(
            f"Red above {ill['nii_loss_red_above_pct_nii_dec']:.1%}, amber above "
            f"{ill['nii_loss_amber_above_pct_nii_dec']:.1%} of NII (illustrative internal limit; "
            "no regulatory dNII limit exists under SEOJK 12/2018)"
        ),
        limit_type=ILL,
        calibration_bank=cal["irrbb"]["bank"],
        as_of=cal["irrbb"]["as_of"],
        source="alm-irrbb-repricing-engine_summary.json + data/raw/bca_irrbb_nii_base_2026h1.json",
        source_ref="irrbb:delta_nii_worst/loss_idr_bn",
        derived_formula="delta_nii_worst.loss_idr_bn / (BCA projected income 2026-06-30, IDR bn)",
    )
    m = up("ftp", "highlights/case_matched_margin_bps")
    add(
        id="ftp_corp_margin",
        group="Base position",
        label="FTP margin, Corporate Banking, case loan (matched)",
        unit="bps",
        value=m,
        status=rag_min(m, ill["ftp_margin_red_below_bps"], ill["ftp_margin_amber_below_bps"]),
        limit_text=(
            f"Hurdle {ill['ftp_margin_red_below_bps']:.0f} bp red below, "
            f"{ill['ftp_margin_amber_below_bps']:.0f} bp amber below (illustrative internal limit)"
        ),
        limit_type=ILL,
        calibration_bank=cal["ftp"]["bank"],
        as_of=cal["ftp"]["as_of"],
        source="alm-yield-curve-ftp_summary.json",
        source_ref="ftp:highlights/case_matched_margin_bps",
    )
    add(
        id="ftp_treasury_carry",
        group="Base position",
        label="FTP carry, Treasury, same loan (matched)",
        unit="bps",
        value=up("ftp", "highlights/case_treasury_carry_bps_matched"),
        status=INFO,
        calibration_bank=cal["ftp"]["bank"],
        as_of=cal["ftp"]["as_of"],
        source="alm-yield-curve-ftp_summary.json",
        source_ref="ftp:highlights/case_treasury_carry_bps_matched",
    )
    # ---- stress / what-if
    lcr_min = reg["lcr_min"]
    for kid, label, path in (
        ("stress_lcr_pre", "Combined stress LCR (B and C), before actions", "pre_action_lcr"),
        (
            "stress_lcr_post",
            "Combined stress LCR (B and C), after three actions",
            "post_action_lcr",
        ),
    ):
        p = f"cfp_actions/D. Combined (B and C)/{path}"
        v = up("liq", p)
        add(
            id=kid,
            group="Stress and what-if",
            label=label,
            unit="pct",
            value=v,
            status=rag_min(v, lcr_min.value_dec, ill["lcr_amber_below_dec"]),
            limit_text=(
                f"Min {lcr_min.value_dec:.0%} ({lcr_min.citation}); "
                "stress reading, not a breach test"
            ),
            limit_type=REG,
            calibration_bank=cal["liq"]["bank"],
            as_of=cal["liq"]["as_of"],
            source="alm-basel3-liquidity-engine_summary.json",
            source_ref=f"liq:{p}",
        )
    resid = up(
        "liq", "cfp_actions/D. Combined (B and C)/post_action_hqla_shortfall_to_100pct_idr_bn"
    )
    add(
        id="stress_residual",
        group="Stress and what-if",
        label="Residual HQLA shortfall to the LCR minimum after actions",
        unit="idr_bn",
        value=resid,
        status=RED if resid > 0 else GREEN,
        limit_text=f"Zero shortfall vs {lcr_min.citation}",
        limit_type=REG,
        calibration_bank=cal["liq"]["bank"],
        as_of=cal["liq"]["as_of"],
        source="alm-basel3-liquidity-engine_summary.json",
        source_ref=(
            "liq:cfp_actions/D. Combined (B and C)/post_action_hqla_shortfall_to_100pct_idr_bn"
        ),
    )
    for kid, label, stage in (
        (
            "case_eve_before",
            "Case bank worst dEVE / Tier 1 in hike scenario, before actions",
            "before",
        ),
        (
            "case_eve_after",
            "Case bank worst dEVE / Tier 1, after swap and conversion",
            "after_both",
        ),
    ):
        p = f"case_40bps/{stage}/worst_loss_pct_tier1"
        v = up("irrbb", p)
        add(
            id=kid,
            group="Stress and what-if",
            label=label,
            unit="pct",
            value=v,
            status=rag_max(
                v, reg["eve_outlier_pct_tier1"].value_dec, ill["eve_amber_above_pct_tier1_dec"]
            ),
            limit_text=(
                f"Outlier above {reg['eve_outlier_pct_tier1'].value_dec:.0%} of Tier 1 "
                f"({reg['eve_outlier_pct_tier1'].citation})"
            ),
            limit_type=REG,
            calibration_bank=cal["case"]["bank"],
            as_of=cal["case"]["as_of"],
            source="alm-irrbb-repricing-engine_summary.json",
            source_ref=f"irrbb:{p}",
        )
    for kid, label, stage in (
        ("case_nim_before", "Case bank NIM change in the hike scenario, before actions", "before"),
        (
            "case_nim_after",
            "Case bank NIM change in the hike scenario, after swap and conversion",
            "after_both",
        ),
    ):
        p = f"case_40bps/{stage}/nim_change_bps"
        add(
            id=kid,
            group="Stress and what-if",
            label=label,
            unit="bps",
            value=up("irrbb", p),
            status=INFO,
            calibration_bank=cal["case"]["bank"],
            as_of=cal["case"]["as_of"],
            source="alm-irrbb-repricing-engine_summary.json",
            source_ref=f"irrbb:{p}",
        )
    return kp


def realised_kpis(att: dict, bridge: dict, att_inputs) -> list[dict]:
    """Realised Mandiri bank-only margin KPIs (information only)."""
    cal = params.CALIBRATION["mandiri"]
    return [
        _kpi(
            id="nim_9m26",
            group="Realised margin",
            label="NIM 9M26",
            unit="pct",
            value=att_inputs.p1.nim_dec,
            status=INFO,
            calibration_bank=cal["bank"],
            as_of=att_inputs.p1.as_of,
            source="data/raw/mandiri_9m_bank_only_2026q3.json (SOURCES M2)",
            source_ref=None,
            derived_formula="nim_pct / 100",
        ),
        _kpi(
            id="nim_change",
            group="Realised margin",
            label="NIM change 9M25 to 9M26",
            unit="bps",
            value=bridge["nim_change_bps"],
            status=INFO,
            calibration_bank=cal["bank"],
            as_of=att_inputs.p1.as_of,
            source="attribution.nim_bridge",
            source_ref=None,
            derived_formula="(NIM 9M26 - NIM 9M25) in bp",
        ),
    ]
