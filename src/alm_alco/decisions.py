"""Resolve the decisions-requested table: every figure is looked up in the upstream summaries."""

from __future__ import annotations

from .data import get_path


def fmt_decision(value: float | None, fmt: str) -> str:
    if fmt == "not_priced":
        return "not priced by the upstream engine"
    sign = "-" if value < 0 else ""
    a = abs(value)
    if fmt == "idr_bn":
        return f"{sign}IDR {a:,.0f} bn"
    if fmt == "idr_bn_pa":
        return f"IDR {a:,.0f} bn per year"
    if fmt == "bps":
        return f"{sign}{a:.1f} bp"
    if fmt == "pct":
        return f"{sign}{a * 100:.2f}%"
    if fmt == "pp":
        return f"{'+' if value >= 0 else '-'}{a:.2f} pp"
    raise ValueError(fmt)


def resolve_decisions(spec: list[dict], summaries: dict) -> list[dict]:
    out = []
    for d in spec:
        item = {k: d[k] for k in ("id", "title", "owner", "area")}
        for block in ("cost", "kpi_impact"):
            rows = []
            for r in d[block]:
                val = get_path(summaries, r["ref"]) if r["ref"] else None
                rows.append(
                    {
                        "label": r["label"],
                        "ref": r["ref"],
                        "value": val,
                        "display": fmt_decision(val, r["fmt"]),
                    }
                )
            item[block] = rows
        out.append(item)
    return out
