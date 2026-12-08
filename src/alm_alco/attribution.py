"""Rate/volume/mix attribution of the change in net interest income, and the NIM bridge.

Conventions
-----------
Flow = V * r, where V is the average balance and r the period rate (flow / V).
Between periods 0 and 1 the flow change splits exactly into

    volume = dV * r0          (balance change at the old rate)
    rate   = V0 * dr          (rate change on the old balance)
    cross  = dV * dr          (joint term)

Cross-term convention (parameter ``convention``):
  "separate"  (default, shown in the pack): cross is reported on its own line;
  "to_rate"   : cross is added to the rate effect (rate effect measured on the new balance);
  "to_volume" : cross is added to the volume effect;
  "midpoint"  : cross is split equally between volume and rate.
Every convention sums exactly to the flow change.
"""

from __future__ import annotations

CONVENTIONS = ("separate", "to_rate", "to_volume", "midpoint")


def implied_avg_earning_assets(nii_idr_bn: float, nim_dec: float, months: int) -> float:
    """Average earning assets (IDR bn) implied by NII and the disclosed NIM: NIM annualises NII
    over average earning assets, so V = NII / (NIM * months/12)."""
    return nii_idr_bn / (nim_dec * months / 12.0)


def _apply_convention(volume: float, rate: float, cross: float, convention: str) -> dict:
    if convention not in CONVENTIONS:
        raise ValueError(f"unknown convention {convention}")
    if convention == "to_rate":
        rate, cross = rate + cross, 0.0
    elif convention == "to_volume":
        volume, cross = volume + cross, 0.0
    elif convention == "midpoint":
        volume, rate, cross = volume + cross / 2, rate + cross / 2, 0.0
    return {"volume": volume, "rate": rate, "cross": cross, "total": volume + rate + cross}


def rate_volume(v0: float, v1: float, flow0: float, flow1: float, convention="separate") -> dict:
    """Single-class rate/volume split of flow1 - flow0."""
    r0, r1 = flow0 / v0, flow1 / v1
    dv, dr = v1 - v0, r1 - r0
    out = _apply_convention(dv * r0, v0 * dr, dv * dr, convention)
    out["flow_change"] = flow1 - flow0
    out["r0"], out["r1"] = r0, r1
    return out


def rate_volume_mix(classes0: dict, classes1: dict, convention="separate") -> dict:
    """Multi-class split into volume, mix, rate and cross. Each class maps to (balance, flow).

    volume = dV_total * r0_bar ; mix = sum(dV_i * r0_i) - volume ; rate = sum(V0_i * dr_i) ;
    cross = sum(dV_i * dr_i). Mix is the effect of a changed balance composition at old rates.
    """
    names = list(classes0)
    if set(names) != set(classes1):
        raise ValueError("class sets differ between periods")
    v0_tot = sum(classes0[n][0] for n in names)
    v1_tot = sum(classes1[n][0] for n in names)
    r0_bar = sum(classes0[n][1] for n in names) / v0_tot
    volume = (v1_tot - v0_tot) * r0_bar
    vol_plus_mix = rate = cross = 0.0
    for n in names:
        (v0, f0), (v1, f1) = classes0[n], classes1[n]
        r0, r1 = f0 / v0, f1 / v1
        vol_plus_mix += (v1 - v0) * r0
        rate += v0 * (r1 - r0)
        cross += (v1 - v0) * (r1 - r0)
    mix = vol_plus_mix - volume
    adj = _apply_convention(volume, rate, cross, convention)
    out = {"volume": adj["volume"], "mix": mix, "rate": adj["rate"], "cross": adj["cross"]}
    out["total"] = adj["total"] + mix
    out["flow_change"] = sum(classes1[n][1] - classes0[n][1] for n in names)
    return out


def decompose_nii(inp, convention: str = "separate") -> dict:
    """NII change between two periods split into volume, rate and cross (and a mix line that is
    zero because no class-level balances are available), for the asset and liability legs."""
    months = inp.months_in_period
    t = months / 12.0
    v0 = implied_avg_earning_assets(inp.p0.net_interest_income_idr_bn, inp.p0.nim_dec, months)
    v1 = implied_avg_earning_assets(inp.p1.net_interest_income_idr_bn, inp.p1.nim_dec, months)
    assets = rate_volume(
        v0, v1, inp.p0.interest_income_idr_bn, inp.p1.interest_income_idr_bn, convention
    )
    liab = rate_volume(
        v0, v1, inp.p0.interest_expense_idr_bn, inp.p1.interest_expense_idr_bn, convention
    )
    net = {k: assets[k] - liab[k] for k in ("volume", "rate", "cross", "total")}
    net["mix"] = 0.0
    nii_change = inp.p1.net_interest_income_idr_bn - inp.p0.net_interest_income_idr_bn
    net["nii_change"] = nii_change
    net["residual"] = nii_change - (net["volume"] + net["rate"] + net["cross"] + net["mix"])
    return {
        "convention": convention,
        "avg_earning_assets_idr_bn": {"p0": v0, "p1": v1},
        "asset_yield_dec": {"p0": assets["r0"] / t, "p1": assets["r1"] / t},
        "funding_cost_on_ea_dec": {"p0": liab["r0"] / t, "p1": liab["r1"] / t},
        "assets_leg": {k: assets[k] for k in ("volume", "rate", "cross", "total")},
        "liabilities_leg": {k: -liab[k] for k in ("volume", "rate", "cross", "total")},
        "net": net,
        "nii": {
            "p0": inp.p0.net_interest_income_idr_bn,
            "p1": inp.p1.net_interest_income_idr_bn,
            "change": nii_change,
        },
    }


def nim_bridge(att: dict) -> dict:
    """NIM walk in bp: NIM0 -> change in asset yield -> change in funding cost -> NIM1.
    NIM = asset yield - funding cost, both on average earning assets, so the walk is exact."""
    y, c = att["asset_yield_dec"], att["funding_cost_on_ea_dec"]
    nim0, nim1 = y["p0"] - c["p0"], y["p1"] - c["p1"]
    steps = [
        {"label": "NIM 9M25", "bps": nim0 * 1e4, "kind": "total"},
        {"label": "Asset yield", "bps": (y["p1"] - y["p0"]) * 1e4, "kind": "delta"},
        {"label": "Funding cost", "bps": -(c["p1"] - c["p0"]) * 1e4, "kind": "delta"},
        {"label": "NIM 9M26", "bps": nim1 * 1e4, "kind": "total"},
    ]
    return {
        "steps": steps,
        "nim_change_bps": (nim1 - nim0) * 1e4,
        "residual_bps": (nim1 - nim0) * 1e4 - steps[1]["bps"] - steps[2]["bps"],
    }
