import json

import pytest
from pydantic import ValidationError

from alm_alco import data, decisions, params
from alm_alco.schemas import PeriodFinancials


def test_upstream_headers_valid(summaries):
    for key, repo in params.UPSTREAM_REPOS.items():
        assert summaries[key]["project"] == repo and summaries[key]["as_of"] == "2026-11-30"


def test_upstream_wrong_project_rejected(tmp_path):
    for key, fname in params.UPSTREAM_FILES.items():
        (tmp_path / fname).write_text((params.UPSTREAM_DIR / fname).read_text())
    bad = json.loads((tmp_path / params.UPSTREAM_FILES["ftp"]).read_text())
    bad["project"] = "something-else"
    (tmp_path / params.UPSTREAM_FILES["ftp"]).write_text(json.dumps(bad))
    with pytest.raises(ValueError):
        data.load_upstream(tmp_path)


def test_raw_pnl_ties_in_idr_mn():
    raw = data.load_mandiri_raw()
    for p in raw["periods"].values():
        assert (
            p["interest_income_idr_mn"] - p["interest_expense_idr_mn"]
            == p["net_interest_income_idr_mn"]
        )


def test_schema_rejects_nii_that_does_not_tie():
    with pytest.raises(ValidationError):
        PeriodFinancials(
            as_of="2026-09-30",
            interest_income_idr_bn=10.0,
            interest_expense_idr_bn=4.0,
            net_interest_income_idr_bn=7.0,
            nim_dec=0.04,
            ldr_dec=0.9,
        )


def test_processed_inputs_match_raw(inputs):
    on_disk = data.load_attribution_inputs()
    assert on_disk == inputs


def test_decision_refs_resolve_and_match_values(summaries):
    resolved = decisions.resolve_decisions(data.load_decisions(), summaries)
    assert len(resolved) >= 8
    for d in resolved:
        assert d["owner"] and d["cost"] and d["kpi_impact"]
        for row in d["cost"] + d["kpi_impact"]:
            if row["ref"]:
                assert row["value"] == data.get_path(summaries, row["ref"])


def test_decision_costs_equal_upstream_story_numbers(summaries):
    res = {d["id"]: d for d in decisions.resolve_decisions(data.load_decisions(), summaries)}
    assert res["D3"]["cost"][0]["display"] == "IDR 645 bn per year"
    assert res["D4"]["cost"][0]["display"] == "IDR 98 bn per year"
    assert res["D5"]["cost"][0]["display"] == "IDR 743 bn per year"
    assert res["D9"]["cost"][0]["display"] == "IDR 35,759 bn"


def test_decisions_yaml_has_no_typed_figures():
    # figures must come from refs: labels and titles carry no money or percentage literals
    import re

    for d in data.load_decisions():
        text = d["title"] + " ".join(r["label"] for r in d["cost"] + d["kpi_impact"])
        assert not re.search(r"\d[\d,.]*\s?(bn|bp|%)", text), d["id"]


def test_fmt_decision():
    assert decisions.fmt_decision(-1964.2, "idr_bn") == "-IDR 1,964 bn"
    assert decisions.fmt_decision(7.67, "pp") == "+7.67 pp"
    assert decisions.fmt_decision(None, "not_priced").startswith("not priced")
