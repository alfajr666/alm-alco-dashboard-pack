# Decisions and deviations

| id | decision | reason |
|---|---|---|
| DEC-01 | **Python 3.12 or newer** (architect amendment): `requires-python >=3.12`, black target py312, CI matrix 3.12 and 3.13, README badge to match. The Colab setup cell installs only missing packages and never reinstalls numpy, pandas or scipy. | numpy 2.5.3 and scipy 1.18.1 require 3.12. |
| DEC-02 | jinja2 3.1.6 added (permitted for P4). | HTML pack and memo templating. |
| DEC-03 | Rate/volume at total earning-asset level with average earning assets implied from NII and NIM, instead of class-level attribution. | Class-level data not retrievable (GAP-P4-01/02). |
| DEC-04 | Cross-term convention: reported on its own line by default (volume at old rate, rate on old balance, cross = dV x dr). Three allocation conventions are available and all sum to the same total. | Makes the convention visible rather than burying it in one effect. |
| DEC-05 | The "mix/residual" line is zero at total level; the residual is the floating-point error (below 1e-9 IDR bn, tested). | Mix needs class balances. |
| DEC-06 | Liability leg measured per unit of average earning assets (funding cost on earning assets), not per unit of interest-bearing liabilities. | Interest-bearing liabilities are not disclosed on an average basis. |
| DEC-07 | Basis for realised margin is Mandiri bank-only: NIM 4.21% (9M26) and 4.59% (9M25) from the Individual publication. The FTP repo's SOURCES row S11 cites 4.43% for 9M26 from a press article; that is a different basis and is not used. | Primary source, same basis as the P&L lines used. |
| DEC-08 | dNII/NII uses BCA's disclosed projected income (2026-06-30) as the denominator against the IRRBB engine's worst model loss (book 2026-09-30, calibrated to the June table). The two dates differ and the KPI row shows both through the calibration label. | The denominator is the one BCA itself uses for its NII ratio. |
| DEC-09 | RAG: red is below the regulatory minimum (LCR, NSFR) or above the regulatory outlier line (EVE 15% of Tier 1). A value exactly at a minimum is amber or green, not red. All amber bands and the LDR, dNII and FTP-margin limits are "illustrative internal limit". | Brief item 4. |
| DEC-10 | Stress-scenario KPIs (combined-stress LCR, residual shortfall) are coloured against the regulatory minimum but labelled as stress readings, not breach tests. POJK 42/2015 Pasal 3 and BCBS LCR20.5 on use of HQLA in stress are discussed in the P3 post. | The pack should not hide a sub-100% stress reading. |
| DEC-11 | The decisions table is YAML with references into the upstream summaries ("irrbb:case_40bps/irs_choice/..."); titles and labels contain no figures (tested). Owners are fictional roles. Costs the upstream engines do not price (TD Valas funding premium, forgone lending) are shown as "not priced by the upstream engine". | No hand-typed numbers. |
| DEC-12 | The upstream posts' second-order figures (for example the IRS tenor grid) are not reproduced in the pack; only figures present in the vendored summaries are used. | Traceability. |
| DEC-13 | Plotly.js is embedded inline once in `alco_pack.html` (architect review: the pack is emailed and opened offline). Per-figure HTML files in `outputs/figures/` still use the CDN. | Brief item 5. |
| DEC-14 | The notebook uses the `notebook_connected` Plotly renderer so saved figures are small. | Size. |
| DEC-15 | Categorical colour: blue for the primary series, orange for the comparison or adverse bar, grey for totals; status colours (red, amber, green) appear only as labelled RAG badges. Light mode only. The dataviz palette validator was not run on this restricted two-colour use. | Scope. |
| DEC-16 | Pydantic schemas live in `src/alm_alco/schemas.py`, not in `data/schemas/` (which holds a pointer README). | Importable from the package; same choice as the sibling repos' package layout. |
