# alm-alco-dashboard-pack

Project 4 of the ALM and treasury portfolio. Turns the outputs of three upstream engines (FTP, IRRBB, LCR/NSFR) into a KPI table with cited limits and RAG status, an exact rate/volume attribution of realised net interest income (Bank Mandiri, bank-only, 9M25 to 9M26), a NIM bridge, a one-file HTML ALCO pack and a Markdown memo. Data cutoff 2026-11-30.

![Python](https://img.shields.io/badge/python-3.12%20%7C%203.13-blue)
[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/alfajr666/alm-alco-dashboard-pack/blob/main/notebooks/alco_pack_generator.ipynb)

Requires Python 3.12 or newer (the pinned numpy 2.5.3 and scipy 1.18.1 need it).

**Read this first.** The three upstream engines are calibrated to different banks (FTP: no single bank; IRRBB: BCA; liquidity: Mandiri bank-only). The pack shows the calibration bank and as-of date on every KPI and does not present them as one bank's figures. "Bank Nusantara Sejahtera" is a composite fictional bank. Every limit is a published one (POJK, SEOJK, PADG) and is cited; indicators with no published limit are shown as monitored, without a status colour. See `docs/DATA_GAPS.md`.

## Layout

| path | content |
|---|---|
| `src/alm_alco/` | `attribution.py` rate/volume/mix and NIM bridge; `kpis.py` KPI table and RAG; `decisions.py`; `pack.py` + `templates/` HTML and memo; `plots.py`; `pipeline.py`; `data.py`; `schemas.py`; `params.py` |
| `data/raw/upstream/` | the three upstream `summary.json` files, vendored unchanged |
| `data/raw/` | sourced Mandiri and BCA figures; `SOURCES.md` |
| `data/processed/` | regulatory limits, decision wording, attribution inputs |
| `notebooks/alco_pack_generator.ipynb` | executed walkthrough |
| `outputs/` | `alco_pack.html`, `alco_memo.md`, `summary.json`, `figures/` |
| `docs/` | `METHODOLOGY.md`, `DATA_GAPS.md`, `DECISIONS.md`, `post1_technical.md`, `post2_executive.md` |

## Run

```
pip install -r requirements.txt && pip install -e .
python scripts/run_pipeline.py
pytest -q
flake8 src tests scripts && black --check src tests scripts
jupyter nbconvert --to notebook --execute --inplace notebooks/alco_pack_generator.ipynb
```

The HTML pack is one self-contained file with Plotly embedded (opens offline); every chart number is also in a table.

## Licence

MIT, Gilang Fajar Wijayanto.
