"""I/O: load vendored upstream summaries, raw Mandiri figures, limits, decisions."""

import json
from pathlib import Path

import yaml

from . import params
from .schemas import AttributionInputs, Limit, UpstreamHeader


def load_upstream(upstream_dir: Path = params.UPSTREAM_DIR) -> dict[str, dict]:
    out = {}
    for key, fname in params.UPSTREAM_FILES.items():
        d = json.loads((upstream_dir / fname).read_text())
        UpstreamHeader(
            **{k: d[k] for k in ("project", "as_of", "generated_at", "units", "data_gaps")}
        )
        if d["project"] != params.UPSTREAM_REPOS[key]:
            raise ValueError(f"{fname}: unexpected project {d['project']}")
        out[key] = d
    return out


def load_mandiri_raw(path: Path | None = None) -> dict:
    return json.loads((path or params.RAW / "mandiri_9m_bank_only_2026q3.json").read_text())


def build_attribution_inputs(raw: dict) -> AttributionInputs:
    """Raw (IDR mn, percent) to processed (IDR bn, decimal)."""

    def conv(p):
        return {
            "as_of": p["as_of"],
            "interest_income_idr_bn": p["interest_income_idr_mn"] / params.IDR_MN_PER_BN,
            "interest_expense_idr_bn": p["interest_expense_idr_mn"] / params.IDR_MN_PER_BN,
            "net_interest_income_idr_bn": p["net_interest_income_idr_mn"] / params.IDR_MN_PER_BN,
            "nim_dec": p["nim_pct"] / 100.0,
            "ldr_dec": p["ldr_pct"] / 100.0,
        }

    return AttributionInputs(
        bank=raw["bank"],
        basis=raw["basis"],
        months_in_period=raw["months_in_period"],
        p0=conv(raw["periods"]["9M2025"]),
        p1=conv(raw["periods"]["9M2026"]),
    )


def load_attribution_inputs(path: Path | None = None) -> AttributionInputs:
    p = path or params.PROCESSED / "attribution_inputs.json"
    return AttributionInputs(**json.loads(p.read_text()))


def load_limits(processed: Path = params.PROCESSED) -> dict[str, Limit]:
    """Regulatory limits only; every one carries its citation."""
    reg = yaml.safe_load((processed / "regulatory_limits.yaml").read_text())
    return {k: Limit(**v) for k, v in reg.items()}


def load_rim(path: Path | None = None) -> dict:
    return json.loads((path or params.RAW / "mandiri_rim_2026q3_bank_only.json").read_text())


def load_decisions(processed: Path = params.PROCESSED) -> list[dict]:
    return yaml.safe_load((processed / "decisions_illustrative.yaml").read_text())


def load_bca_nii_base(path: Path | None = None) -> dict:
    return json.loads((path or params.RAW / "bca_irrbb_nii_base_2026h1.json").read_text())


def get_path(summaries: dict[str, dict], ref: str):
    """Resolve '<key>:<a/b/0/c>' against the vendored upstream summaries."""
    key, path = ref.split(":", 1)
    node = summaries[key]
    for part in path.split("/"):
        node = node[int(part)] if isinstance(node, list) else node[part]
    return node
