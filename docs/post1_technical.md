---
title: "From Three Engines to One ALCO Pack: Pipeline and Rate/Volume Math"
description: "How a Python pipeline turns the outputs of an FTP engine, an IRRBB engine and an LCR/NSFR engine into a KPI table with cited limits, an exact rate/volume attribution of net interest income, and a one-file HTML pack."
pubDate: 2026-12-16
author: "Fajaranz"
tags: ["alm", "treasury", "alco", "python", "net-interest-income", "attribution"]
image:
  url: "/api/images/alco-pack-rate-volume.png"
  alt: "Waterfall of Bank Mandiri bank-only net interest income, nine months 2025 to nine months 2026, split into volume, rate and cross-term effects"
---

An Asset and Liability Committee (ALCO) pack has one job: put the bank's rate, liquidity and funding positions in front of the people who can change them, with limits, owners and costs attached. This post describes the fourth project in a four-repository portfolio, [`alm-alco-dashboard-pack`](https://github.com/alfajr666/alm-alco-dashboard-pack). It does not model anything new about the balance sheet. It consumes the outputs of three engines built earlier, adds one piece of analysis that the engines cannot supply (a rate/volume decomposition of realised net interest income), and renders a pack and a memo.

The interesting parts are the contract between the engines and the pack, the decomposition arithmetic, and the discipline that keeps a pack from quietly misleading its readers.

## The pipeline

The data flow is short.

1. Three upstream `summary.json` files are vendored, byte for byte, into `data/raw/upstream/`. The repository has no imports from its siblings. A test compares each vendored file with the sibling's output when the sibling is present, and the pipeline records each file's SHA-256 digest in `outputs/summary.json`.
2. A small raw file holds Bank Mandiri's published nine-month interest income, interest expense, net interest income (NII), net interest margin (NIM) and loan-to-deposit ratio (LDR), in the units the bank printed (IDR million). A loader converts it to IDR billion and validates it with a pydantic model, including the check that income minus expense equals NII.
3. `attribution.py` decomposes the change in NII and builds the NIM bridge.
4. `kpis.py` reads the upstream values, applies the published limits and assigns a red or green status, or marks the row as information where no limit is published.
5. `pack.py` fills two Jinja2 templates, one for HTML and one for Markdown, from a single context dictionary. Plotly figures are embedded in the HTML.
6. `scripts/run_pipeline.py` writes `outputs/alco_pack.html`, `outputs/alco_memo.md` and `outputs/summary.json`.

Two rules are enforced by tests rather than by good intentions. First, every number a reader sees must come from data. The templates contain no numeric literals in their text: a test strips the template syntax, tags and styles and fails if a digit remains. Second, every KPI that comes from an upstream engine must equal the vendored value exactly, with no rounding before display. The test resolves each KPI's source path in the vendored JSON and compares floating-point values for equality.

## Three engines, three banks

The upstream engines are not calibrated to one bank. The funds transfer pricing (FTP) engine uses market data as of 30 November 2026 with Mandiri- and BCA-scale proxies, and its term liquidity premium is the PHEI AAA corporate spread over government bonds on the same date. The interest rate risk in the banking book (IRRBB) engine is calibrated to Bank Central Asia's published June 2026 IRRBB table, on a September 2026 balance sheet. The liquidity engine rebuilds the Liquidity Coverage Ratio (LCR) and Net Stable Funding Ratio (NSFR) from Bank Mandiri's bank-only templates at 30 September 2026.

A pack that placed an LCR of one bank beside an economic value of equity of another, under a single bank's name, would be false. So each KPI row carries its calibration bank and as-of date, and the HTML banner states that the fictional bank is a composite whose metrics come from three separately calibrated engines. The same fields appear in `summary.json`, so a downstream consumer cannot miss them.

## KPIs and limits

The KPI table covers the loan-to-deposit ratio, LCR, NSFR, the worst change in economic value of equity (EVE) as a share of Tier 1 capital, the worst twelve-month change in NII as a share of NII, and the FTP margin by business line for the case loan from the first project. A second block holds stress and what-if readings, and a third the realised margin.

Limits are of two kinds, and the pack never mixes them.

| Limit | Value | Basis |
|---|---|---|
| LCR minimum | 100% | POJK 42/POJK.03/2015 Pasal 2(4), as amended by POJK 19/2024 |
| NSFR minimum | 100% | POJK 50/POJK.03/2017 Pasal 2(4), as amended by POJK 20/2024 |
| EVE outlier test | worst loss above 15% of Tier 1 | SEOJK 12/SEOJK.03/2018 Bagian IV.2 |
| RIM (macroprudential intermediation ratio) | 84% to 94% | PADG No. 23 Tahun 2025 Pasal 7 |
| LDR, dNII/NII, FTP margin | none | no regulatory limit, and no Indonesian bank publishes an internal one |

The regulatory rows were read through a summarising web tool and carry the caveat recorded in the upstream repositories' source tables. No regulator or bank publishes an early-warning (amber) band, or a limit for the loan-to-deposit ratio, the NII loss or the FTP margin, so the pack does not invent one. Those three rows are now labelled "No published limit (monitored)" and carry no colour. The status logic is two one-line functions, one for ratios where higher is better and one where lower is better:

```python
def rag_min(value, red_below):
    return RED if value < red_below else GREEN
```

A value exactly at a regulatory minimum is not a breach, and a test pins that boundary. The same function colours the combined-stress LCR after the contingency actions: 91.43% is below the minimum, so it is red. The pack says that this is a stress reading and not a breach test.

One KPI is derived, not copied. The worst twelve-month change in NII is expressed against the projected income that BCA discloses as the denominator of its own NII ratio. That figure is not in the IRRBB engine's summary, so it is recorded in a separate raw file with its provenance, and the KPI is the engine's worst NII loss divided by it. The result is 2.38%, against the 2.51% BCA reports for its own book.

## The rate/volume math

Net interest income falls or rises for two reasons: the balance sheet got bigger or smaller (volume), or the rates earned and paid moved (rate). Write a flow $F$ as an average balance $V$ times a period rate $r$, so $F = V\,r$. Between a base period 0 and a comparison period 1,

$$\Delta F = F_1 - F_0 = V_1 r_1 - V_0 r_0 = \underbrace{\Delta V\, r_0}_{\text{volume}} + \underbrace{V_0\,\Delta r}_{\text{rate}} + \underbrace{\Delta V\,\Delta r}_{\text{cross}}.$$

The identity is exact. The cross term is the part of the change that needs both the balance and the rate to have moved, and it belongs to neither effect. Every attribution therefore has a convention for it. This code supports four: report it separately (the default, and the one shown in the pack), add it to the rate effect (which measures the rate effect on the new balance), add it to the volume effect, or split it equally. Each convention sums to the same total, and a test checks all four.

A hand-computed example pins the arithmetic. Take $V_0 = 100$, $F_0 = 8$, $V_1 = 110$, $F_1 = 9.9$. Then $r_0 = 0.08$, $r_1 = 0.09$, volume is $10 \times 0.08 = 0.8$, rate is $100 \times 0.01 = 1.0$, the cross term is $10 \times 0.01 = 0.1$, and the three sum to $1.9 = F_1 - F_0$.

For several asset classes the same identity extends with a mix effect. With class balances $V_i$, shares $s_i$ and rates $r_i$:

$$\text{volume} = \Delta V\,\bar r_0, \qquad \text{mix} = \sum_i \Delta V_i\, r_{0,i} - \text{volume}, \qquad \text{rate} = \sum_i V_{0,i}\,\Delta r_i, \qquad \text{cross} = \sum_i \Delta V_i\,\Delta r_i,$$

where $\bar r_0$ is the old portfolio-average rate. Mix is the effect of a changed composition at old rates. The function is implemented and tested, including a two-class example and the reduction to the single-class case. It is not used for the headline result, for a reason given below.

NII is interest income minus interest expense, so the attribution runs on each leg and the net effect is the asset-leg effect minus the funding-leg effect. The NIM bridge is simpler. NIM is asset yield minus funding cost, both measured on average earning assets, so the change in NIM is the change in yield minus the change in cost, with no residual.

## The data, and what it could not give

The decomposition needs two periods of income, expense and balances. The preferred source was Bank Mandiri's own financial statements or investor presentation, with average balances split into loans, securities and placements on the asset side and current and savings accounts, time deposits and borrowings on the liability side.

What was retrievable is narrower. Mandiri's Q3 2026 publication, read in its bank-only (Individual) columns, gives interest income of IDR 97,270.0 bn for the nine months to September 2026 against IDR 90,836.4 bn a year earlier, interest expense of IDR 36,070.3 bn against IDR 33,208.9 bn, and NII of IDR 61,199.8 bn against IDR 57,627.5 bn. The ratio table gives NIM of 4.21% against 4.59% and an LDR of 91.20% against 92.55%. The publication does not split interest income or expense by class, and the balance-sheet column order in the extracted text was ambiguous, so no balance-sheet line is used.

Without balances, average earning assets are implied from two disclosed numbers. NIM annualises NII over average earning assets, so for a nine-month period $T = 9/12$:

$$\bar V = \frac{\text{NII}}{\text{NIM}\cdot T}.$$

This gives IDR 1,674,002 bn for the first period and IDR 1,938,234 bn for the second. NIM is printed to two decimals, so these carry rounding uncertainty of about a tenth of a percent. The yields follow: interest income per unit of average earning assets is 7.24% in the first period and 6.69% in the second, and interest expense per unit is 2.65% and 2.48%. The yields reproduce the printed NIMs by construction, which is the honest limit of the method: the bridge below is exact arithmetic on implied inputs, not independent confirmation of the balance growth.

Because class-level data are absent, the decomposition runs at total level, the mix line is shown as zero and labelled not identifiable, and the gap is recorded in `docs/DATA_GAPS.md`.

## Result

The reported change in NII between the two periods is IDR 3,572.2 bn. With the cross term reported separately:

| IDR bn | Assets (interest income) | Funding (interest expense) | Net NII |
|---|---|---|---|
| Volume | +14,338.1 | -5,241.9 | +9,096.2 |
| Rate | -6,826.9 | +2,056.0 | -4,770.9 |
| Cross term | -1,077.6 | +324.5 | -753.1 |
| Total | +6,433.6 | -2,861.4 | +3,572.2 |

Balance growth added IDR 9,096.2 bn of NII at the old margin. Falling yields took back IDR 4,770.9 bn, and the interaction of the two took a further IDR 753.1 bn. The decomposition sums to the reported change within floating-point precision, and a test asserts it for all four conventions.

The convention matters for the split but never for the total. If the cross term is added to the rate effect, the rate effect is -5,524.0; if it is added to the volume effect, volume is 8,343.1; if it is split equally, volume is 8,719.7 and rate is -5,147.4. A reader comparing two attributions should check the convention before the numbers.

The NIM bridge runs from 459.0 bp to 421.0 bp. Asset yield contributed -54.4 bp and funding cost +16.4 bp, a net change of -38.0 bp. Yields on assets fell faster than the cost of funding. That is a description of what happened to this bank's reported margin, not an explanation: without class-level data the pack cannot say whether the cause was loan repricing, the securities mix or deposit pricing.

## The pack

The HTML pack is one file. Styles are inline, Plotly.js is embedded once in the head, and tables carry every number that appears on a chart. A test asserts that the rendered file has no external script, stylesheet, image or import and that Plotly appears exactly once, so the pack opens offline.

The sections are a one-page summary, the KPI dashboard, the NIM bridge and attribution, IRRBB, liquidity, FTP, decisions requested, and provenance. Each decision has an owner (a fictional role), a cost and a KPI impact. The figures are resolved at run time from paths into the upstream summaries, in the form `irrbb:case_40bps/irs_choice/carry_cost_idr_bn_per_year`. A decision whose cost the upstream engine does not price, such as the funding premium on a time-deposit drive, says "not priced by the upstream engine" instead of carrying a guess.

## Tests

The suite has 57 tests. They cover hand-computed golden examples for the rate/volume identity and the implied-balance formula, exact summation for every convention, the multi-class mix decomposition, the NIM bridge end points, RAG boundary cases, exact equality of every KPI with the vendored upstream value, citation and labelling of every limit, calibration-bank and date fields on every KPI, the absence of typed numbers in the templates, self-containment of the HTML, and agreement between the committed outputs and a fresh regeneration. The notebook `alco_pack_generator.ipynb` executes top to bottom with no errors and can be run in [Colab](https://colab.research.google.com/github/alfajr666/alm-alco-dashboard-pack/blob/main/notebooks/alco_pack_generator.ipynb).

## Limitations

- The attribution is at total earning-asset level, with average balances implied from NII and NIM. It cannot separate loan, securities or deposit effects, and the mix effect is not identifiable.
- The implied balances inherit the rounding of the printed NIM, and the bridge reproduces the printed NIMs by construction.
- The ratio-table column mapping in the retrieved text is positional. The 2026 and 2025 columns were checked against other ratios in the same table that press reports quote, but the source was read through a summarising tool, not downloaded.
- A press-reported 9M26 NIM of 4.43% appears in the FTP repository's source table. It is on a different basis and is not used here.
- The upstream engines are calibrated to different banks and dates. The pack labels this and does not resolve it.
- The daily outflow profile, run-off multipliers and action sizes in the liquidity engine, the case-bank hedge sizes, and the owners are design assumptions. Stress shock sizes are sourced. Every limit in the pack is a published one.

## Data

Row-level sources are in `data/raw/SOURCES.md`: Mandiri's Q3 2026 publication (primary), the regulatory texts through the upstream repositories' rows, BCA's IRRBB table (primary, through the IRRBB repository), and the three vendored engine outputs with their generation timestamps. What could not be retrieved is in `docs/DATA_GAPS.md`.
