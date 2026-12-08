# Methodology

## 1. Inputs and contract

Three vendored upstream `summary.json` files (SOURCES U1-U3), validated on load for project name, `as_of` 2026-11-30 and the common header. KPI values are read by path and never rounded before display (tests compare floats for exact equality). Units: IDR bn; rates as decimals; bp only at presentation. Day counts are inherited from the upstream engines (ACT/365 IDR, ACT/360 USD money market); this repo does no day-count arithmetic.

## 2. Calibration bank and as-of per metric

| metric | engine | calibration bank | as-of |
|---|---|---|---|
| LDR, NIM, interest income/expense | this repo (Mandiri publication) | Mandiri bank-only | 2026-09-30 |
| LCR, NSFR, stress scenarios, CFP actions | alm-basel3-liquidity-engine | Mandiri bank-only | 2026-09-30 |
| dEVE, dNII, case bank | alm-irrbb-repricing-engine | BCA consolidated (IRRBB table 2026-06-30, book and Tier 1 2026-09-30); case bank is a scaled-down fictional version with BRI's fixed-loan share (2026-09-30) and a 225 bp hike (BI 2022-23 cycle) | 2026-09-30 |
| FTP margins | alm-yield-curve-ftp | none; SBN curve 2026-11-30, Mandiri/BCA-scale proxies, term liquidity premium = PHEI AAA spread over IGS | 2026-11-30 |

## 3. Limits

| limit | value | citation |
|---|---|---|
| LCR minimum | 100% | POJK 42/POJK.03/2015 Pasal 2(4), as amended by POJK 19/2024 |
| NSFR minimum | 100% | POJK 50/POJK.03/2017 Pasal 2(4), as amended by POJK 20/2024 |
| dEVE outlier | above 15% of Tier 1 | SEOJK 12/SEOJK.03/2018 Bagian IV.2 |
| RIM band | 84% to 94% | PADG No. 23 Tahun 2025 Pasal 7 |
| LDR, dNII/NII, FTP margin | none | no regulatory limit; no Indonesian bank publishes an internal one |

Only published limits are used. RAG: `rag_min` (higher is better) is red below the minimum, otherwise green; `rag_max` (lower is better) is red above the maximum, otherwise green. A value exactly at a limit is green. The RIM row is green inside the band and red outside it. There is no amber: regulation sets no early-warning band and an invented one would not be data. KPIs without a published limit carry status INFO and are labelled "No published limit (monitored)".

## 4. Rate/volume attribution

Flow $F = V r$ with $r = F/V$ the period rate. Exact identity

$$\Delta F = \Delta V\, r_0 + V_0\,\Delta r + \Delta V\,\Delta r.$$

Conventions for the cross term: `separate` (default), `to_rate` (rate on new balance), `to_volume`, `midpoint`. Multi-class:

$$\text{volume} = \Delta V\,\bar r_0,\quad \text{mix} = \sum_i \Delta V_i r_{0,i} - \text{volume},\quad \text{rate} = \sum_i V_{0,i}\Delta r_i,\quad \text{cross} = \sum_i \Delta V_i \Delta r_i.$$

Average earning assets: $\bar V = \text{NII}/(\text{NIM}\cdot m/12)$, $m = 9$. NII effects: asset-leg effect minus funding-leg effect, both on the same $\bar V$. NIM bridge: $\text{NIM} = y - c$ with $y = \text{interest income}/(\bar V\, m/12)$ and $c = \text{interest expense}/(\bar V\, m/12)$.

## 5. Derived KPI

Worst dNII / NII = `irrbb.delta_nii_worst.loss_idr_bn` / (BCA projected income 2026-06-30, IDR bn), SOURCES B1.

## 6. Pack

Jinja2 with `StrictUndefined` (a missing value fails the build), HTML autoescaped, Plotly.js embedded once inline (no external script). Templates contain no numeric literals in text (tested). Plotly.js version follows the installed plotly package.
