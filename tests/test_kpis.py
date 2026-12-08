import pytest

from alm_alco import data, kpis

from conftest import load_vendored


def test_every_upstream_kpi_equals_vendored_value(kpi_rows):
    names = {
        "ftp": "alm-yield-curve-ftp_summary.json",
        "irrbb": "alm-irrbb-repricing-engine_summary.json",
        "liq": "alm-basel3-liquidity-engine_summary.json",
    }
    checked = 0
    for k in kpi_rows:
        ref = k["source_ref"]
        if not ref or k["derived_formula"]:
            continue
        key, path = ref.split(":", 1)
        node = load_vendored(names[key])
        for part in path.split("/"):
            node = node[int(part)] if isinstance(node, list) else node[part]
        assert k["value"] == node, k["id"]  # exact float equality, no rounding
        checked += 1
    assert checked >= 9


def test_vendored_files_are_unchanged_copies_of_sibling_outputs():
    from alm_alco import params

    for key, repo in params.UPSTREAM_REPOS.items():
        sib = params.ROOT.parent / repo / "outputs" / "summary.json"
        if not sib.exists():
            pytest.skip("sibling repo not present")
        assert sib.read_bytes() == (params.UPSTREAM_DIR / params.UPSTREAM_FILES[key]).read_bytes()


def test_derived_nii_kpi_formula(kpi_rows, summaries):
    k = next(x for x in kpi_rows if x["id"] == "nii_worst")
    base = data.load_bca_nii_base()["projected_income_idr_mn"] / 1000.0
    assert k["value"] == summaries["irrbb"]["delta_nii_worst"]["loss_idr_bn"] / base
    assert k["value"] == pytest.approx(0.0238, abs=5e-5)


def test_rag_min_boundaries():
    assert kpis.rag_min(0.99, 1.0, 1.1) == kpis.RED
    assert kpis.rag_min(1.0, 1.0, 1.1) == kpis.AMBER  # at the minimum is not a breach
    assert kpis.rag_min(1.1, 1.0, 1.1) == kpis.GREEN
    assert kpis.rag_min(1.05, 1.0, None) == kpis.GREEN


def test_rag_max_boundaries():
    assert kpis.rag_max(0.16, 0.15, 0.10) == kpis.RED
    assert kpis.rag_max(0.15, 0.15, 0.10) == kpis.AMBER
    assert kpis.rag_max(0.10, 0.15, 0.10) == kpis.GREEN


def test_expected_status_per_kpi(kpi_rows):
    st = {k["id"]: k["status"] for k in kpi_rows}
    assert st["lcr"] == st["nsfr"] == st["eve_worst"] == st["rim"] == kpis.GREEN
    assert st["ldr"] == st["nii_worst"] == st["ftp_corp_margin"] == kpis.INFO
    assert st["stress_lcr_post"] == kpis.RED  # below the 100% minimum
    assert st["stress_residual"] == kpis.RED
    assert st["case_eve_before"] == kpis.RED and st["case_eve_after"] == kpis.GREEN
    assert kpis.AMBER not in st.values()  # no invented early-warning bands


def test_story_numbers_match_upstream_posts(kpi_rows):
    d = {k["id"]: k["display"] for k in kpi_rows}
    assert d["lcr"] == "125.77%" and d["nsfr"] == "108.82%"
    assert d["stress_lcr_post"] == "91.43%" and d["stress_lcr_pre"] == "83.94%"
    assert d["stress_residual"] == "IDR 35,759.2 bn"
    assert d["case_eve_before"] == "17.15%" and d["case_nim_before"] == "-40.0 bp"


def test_regulatory_limits_cited(limits):
    reg = limits
    assert reg["lcr_min"].value_dec == 1.0 and "POJK 42" in reg["lcr_min"].citation
    assert reg["nsfr_min"].value_dec == 1.0 and "POJK 50" in reg["nsfr_min"].citation
    assert reg["eve_outlier_pct_tier1"].value_dec == 0.15
    assert "SEOJK 12" in reg["eve_outlier_pct_tier1"].citation
    assert (reg["rim_lower"].value_dec, reg["rim_upper"].value_dec) == (0.84, 0.94)
    assert "PADG No. 23 Tahun 2025" in reg["rim_lower"].citation


def test_limit_labelling(kpi_rows, limits):
    for k in kpi_rows:
        if k["limit_type"] == kpis.REG:
            assert any(r.citation in k["limit_text"] for r in limits.values()), k["id"]
        else:
            assert k["status"] == kpis.INFO


def test_calibration_bank_and_asof_on_every_kpi(kpi_rows):
    for k in kpi_rows:
        assert k["calibration_bank"] and k["as_of"], k["id"]
    banks = {k["calibration_bank"] for k in kpi_rows}
    assert any("BCA" in b for b in banks) and any("Mandiri" in b for b in banks)


def test_ldr_matches_printed_ratio(kpi_rows):
    assert next(k for k in kpi_rows if k["id"] == "ldr")["value"] == pytest.approx(0.9120)


def test_fmt_value_units():
    assert kpis.fmt_value(0.12345, "pct") == "12.35%"
    assert kpis.fmt_value(-40.006, "bps") == "-40.0 bp"
    assert kpis.fmt_value(1823.18, "idr_bn") == "IDR 1,823.2 bn"
    with pytest.raises(ValueError):
        kpis.fmt_value(1, "x")
