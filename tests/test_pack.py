import html
import json
import re
from pathlib import Path

from alm_alco import params

TEMPLATES = Path(params.ROOT / "src" / "alm_alco" / "templates")


def test_html_is_self_contained(result):
    h = result["_html"]
    assert h.count("plotly.js v") == 1  # Plotly embedded exactly once
    start = h.index("<script>")
    end = h.index("</script>", start) + len("</script>")
    rest = h[:start] + h[end:]  # markup outside the embedded library
    assert len(h[start:end]) > 1_000_000
    assert not re.search(r"<script[^>]*\bsrc=", rest)
    assert not re.search(r"""(?:src|href)=["']https?:""", rest)
    assert not re.search(r"<link\b|<img\b|@import|url\(", rest)
    assert "<!DOCTYPE html>" in h


def test_banner_names_composite_bank(result):
    h = result["_html"]
    assert "composite fictional bank" in h and "three separately calibrated engines" in h
    assert "composite fictional bank" in result["_memo"]


def test_every_kpi_displayed_in_html_and_memo(result):
    for k in result["kpis"]:
        assert html.escape(k["display"]) in result["_html"], k["id"]
        assert k["display"] in result["_memo"], k["id"]
        assert html.escape(k["calibration_bank"]) in result["_html"]


def test_limits_cited_in_pack(result):
    h = result["_html"]
    for token in ("POJK 42/POJK.03/2015", "POJK 50/POJK.03/2017", "SEOJK 12/SEOJK.03/2018"):
        assert token in h
    assert "PADG No. 23 Tahun 2025" in h
    assert "illustrative internal limit" not in h


def test_templates_contain_no_typed_numbers():
    for t in TEMPLATES.glob("*.j2"):
        s = t.read_text()
        s = re.sub(r"\{\{.*?\}\}|\{%.*?%\}", "", s, flags=re.S)
        s = s.replace("Tier 1", "Tier one")
        s = re.sub(r"<style>.*?</style>", "", s, flags=re.S)
        s = re.sub(r"<[^>]+>", "", s)
        assert not re.search(r"\d", s), (t.name, re.findall(r".{20}\d.{10}", s)[:3])


def test_decisions_in_html(result):
    for d in result["decisions"]:
        assert html.escape(d["title"]) in result["_html"]
        for row in d["cost"] + d["kpi_impact"]:
            assert html.escape(row["display"]) in result["_html"]


def test_attribution_table_in_html_sums(result):
    att = result["attribution"]["decomposition"]
    n = att["net"]
    assert abs(n["volume"] + n["rate"] + n["cross"] + n["mix"] - att["nii"]["change"]) < 1e-9
    assert f"{att['nii']['change']:,.1f}" in result["_html"]


def test_waterfall_figure_closes():
    from alm_alco import attribution, data, plots

    inp = data.build_attribution_inputs(data.load_mandiri_raw())
    att = attribution.decompose_nii(inp)
    fig = plots.fig_nii_waterfall(att)
    y = list(fig.data[0].y)
    assert abs(y[0] + sum(y[1:-1]) - y[-1]) < 1e-6


def test_summary_contract(result):
    for k in ("project", "as_of", "generated_at", "units", "data_gaps", "kpis", "attribution"):
        assert k in result
    assert result["project"] == "alm-alco-dashboard-pack" and result["as_of"] == "2026-11-30"
    assert set(result["upstream"]) == {"ftp", "irrbb", "liq"}
    assert all(len(u["sha256"]) == 64 for u in result["upstream"].values())
    assert set(result["attribution"]["net_effects_by_convention"]) == {
        "separate",
        "to_rate",
        "to_volume",
        "midpoint",
    }


def test_committed_outputs_match_regeneration(result):
    on_disk = json.loads((params.OUTPUTS / "summary.json").read_text())
    assert on_disk["kpis"] == result["kpis"]
    assert on_disk["attribution"] == result["attribution"]
    assert on_disk["decisions"] == result["decisions"]
    assert (params.OUTPUTS / "alco_pack.html").exists() and (
        params.OUTPUTS / "alco_memo.md"
    ).exists()


def test_data_gaps_listed_in_pack(result):
    assert "GAP-P4-01" in result["_html"] and "GAP-P4-01" in result["_memo"]
