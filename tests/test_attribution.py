import pytest

from alm_alco import attribution as a


def test_implied_avg_earning_assets_golden():
    # NII 75 over a year at NIM 4% implies 1,875 of average earning assets
    assert a.implied_avg_earning_assets(75.0, 0.04, 12) == pytest.approx(1875.0)
    # nine months: NII 56.25 for the period annualises to 75
    assert a.implied_avg_earning_assets(56.25, 0.04, 9) == pytest.approx(1875.0)


def test_rate_volume_hand_computed():
    r = a.rate_volume(100.0, 110.0, 8.0, 9.9)
    assert r["volume"] == pytest.approx(0.8)  # 10 * 0.08
    assert r["rate"] == pytest.approx(1.0)  # 100 * 0.01
    assert r["cross"] == pytest.approx(0.1)  # 10 * 0.01
    assert r["total"] == pytest.approx(1.9)


@pytest.mark.parametrize("conv", a.CONVENTIONS)
def test_every_convention_sums_exactly(conv):
    r = a.rate_volume(100.0, 110.0, 8.0, 9.9, conv)
    assert r["total"] == pytest.approx(r["flow_change"], abs=1e-12)


def test_to_rate_convention_moves_cross_into_rate():
    r = a.rate_volume(100.0, 110.0, 8.0, 9.9, "to_rate")
    assert (
        r["cross"] == 0.0 and r["rate"] == pytest.approx(1.1) and r["volume"] == pytest.approx(0.8)
    )


def test_midpoint_convention_splits_cross():
    r = a.rate_volume(100.0, 110.0, 8.0, 9.9, "midpoint")
    assert r["volume"] == pytest.approx(0.85) and r["rate"] == pytest.approx(1.05)


def test_unknown_convention_rejected():
    with pytest.raises(ValueError):
        a.rate_volume(1.0, 1.0, 1.0, 1.0, "bogus")


C0 = {"L": (100.0, 8.0), "S": (50.0, 2.0)}
C1 = {"L": (130.0, 9.1), "S": (40.0, 2.1)}


def test_mix_hand_computed():
    r = a.rate_volume_mix(C0, C1)
    assert r["volume"] == pytest.approx(20 * (10 / 150))  # dV_total * old average rate
    assert r["mix"] == pytest.approx(2.0 - 20 * (10 / 150))
    assert r["rate"] == pytest.approx(-0.375)
    assert r["cross"] == pytest.approx(-0.425)
    assert r["total"] == pytest.approx(1.2)


@pytest.mark.parametrize("conv", a.CONVENTIONS)
def test_mix_decomposition_sums_exactly(conv):
    r = a.rate_volume_mix(C0, C1, conv)
    assert r["total"] == pytest.approx(r["flow_change"], abs=1e-12)


def test_single_class_mix_is_zero_and_matches_rate_volume():
    one = a.rate_volume_mix({"x": (100.0, 8.0)}, {"x": (110.0, 9.9)})
    ref = a.rate_volume(100.0, 110.0, 8.0, 9.9)
    assert one["mix"] == pytest.approx(0.0)
    assert one["volume"] == pytest.approx(ref["volume"]) and one["rate"] == pytest.approx(
        ref["rate"]
    )


def test_class_sets_must_match():
    with pytest.raises(ValueError):
        a.rate_volume_mix({"a": (1.0, 1.0)}, {"b": (1.0, 1.0)})


@pytest.mark.parametrize("conv", a.CONVENTIONS)
def test_mandiri_attribution_sums_exactly_to_reported_nii_change(inputs, conv):
    d = a.decompose_nii(inputs, conv)
    n = d["net"]
    assert n["volume"] + n["rate"] + n["cross"] + n["mix"] == pytest.approx(
        d["nii"]["change"], abs=1e-9
    )
    assert abs(n["residual"]) < 1e-9


def test_reported_nii_change_matches_printed_statements(inputs):
    # hand subtraction of the printed IDR mn figures: 61,199,751 - 57,627,515 = 3,572,236
    assert (
        inputs.p1.net_interest_income_idr_bn - inputs.p0.net_interest_income_idr_bn
        == pytest.approx(3572.236)
    )


def test_legs_sum_to_net(att):
    for k in ("volume", "rate", "cross"):
        assert att["assets_leg"][k] + att["liabilities_leg"][k] == pytest.approx(att["net"][k])


def test_funding_volume_effect_is_a_drag_when_balances_grow(att):
    assert att["liabilities_leg"]["volume"] < 0 < att["assets_leg"]["volume"]


def test_nim_bridge_exact(att):
    b = a.nim_bridge(att)
    assert b["steps"][0]["bps"] == pytest.approx(459.0)
    assert b["steps"][-1]["bps"] == pytest.approx(421.0)
    assert b["nim_change_bps"] == pytest.approx(-38.0)
    assert abs(b["residual_bps"]) < 1e-9
    assert b["steps"][1]["bps"] + b["steps"][2]["bps"] == pytest.approx(-38.0)


def test_implied_yields_reproduce_disclosed_nim(att, inputs):
    y, c = att["asset_yield_dec"], att["funding_cost_on_ea_dec"]
    assert y["p1"] - c["p1"] == pytest.approx(inputs.p1.nim_dec)
    assert y["p0"] - c["p0"] == pytest.approx(inputs.p0.nim_dec)
