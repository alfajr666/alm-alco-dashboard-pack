# SOURCES: provenance of every figure (alm-alco-dashboard-pack)

Cutoff: 2026-11-30. Retrieval date for all rows: 2026-12-08. The build shell cannot reach bankmandiri.co.id (HTTP 403 from the proxy), so documents were read with WebFetch, which returns a model-written reading of the page, not a byte copy. Treat every transcribed figure as "read through a summarising tool"; the Mandiri figures below were cross-checked as stated in each row. No figure in the pack is typed from memory: every KPI is either read from a vendored upstream `summary.json` (rows U1-U3) or computed from the rows below.

## Upstream engine outputs (vendored unchanged)

| id | dataset | value(s) / file | as-of date | source | retrieval date | location | primary/secondary |
|---|---|---|---|---|---|---|---|
| U1 | FTP engine output | `upstream/alm-yield-curve-ftp_summary.json`; repo alm-yield-curve-ftp, generated_at 2026-12-08T03:12:12+00:00 | 2026-11-30 | sibling repo `outputs/summary.json` (copied byte for byte; SHA-256 in `outputs/summary.json`) | 2026-12-08 | whole file | upstream engine output (calibration: no single bank; Mandiri/BCA-scale proxies; term liquidity premium illustrative) |
| U2 | IRRBB engine output | `upstream/alm-irrbb-repricing-engine_summary.json`; repo alm-irrbb-repricing-engine, generated_at 2026-12-08T03:27:33+00:00 | 2026-11-30 (BCA book 2026-09-30, BCA IRRBB table 2026-06-30) | sibling repo `outputs/summary.json` | 2026-12-08 | whole file | upstream engine output (calibration: BCA consolidated) |
| U3 | LCR/NSFR engine output | `upstream/alm-basel3-liquidity-engine_summary.json`; repo alm-basel3-liquidity-engine, generated_at 2026-12-08T03:12:45+00:00 | 2026-11-30 (Mandiri position 2026-09-30) | sibling repo `outputs/summary.json` | 2026-12-08 | whole file | upstream engine output (calibration: Mandiri bank-only) |

## Bank data used directly by this repo

| id | dataset | value(s) / file | as-of date | source URL | retrieval date | location in source | primary/secondary |
|---|---|---|---|---|---|---|---|
| M1 | Mandiri bank-only income statement, nine months: interest income, interest expense, NII | `mandiri_9m_bank_only_2026q3.json`: 9M2026 IDR 97,270,028 / 36,070,277 / 61,199,751 mn; 9M2025 IDR 90,836,418 / 33,208,903 / 57,627,515 mn | 9M to 2026-09-30 and 2025-09-30 | https://www.bankmandiri.co.id/documents/38265486/0/Publikasi+Q3+2026_English+Final.pdf/2eb16d34-6e4b-0404-5ddd-95f1490e1c30?t=1792770058375 (Indonesian version: https://www.bankmandiri.co.id/documents/38265486/0/Publikasi+Q3+2026_Indonesia+Final+%282%29.pdf/5f6f1ec2-e9c9-6e70-4408-4a8f16c0d631?t=1792770155676) | 2026-12-08 | Income statement, "Individual" columns; read in both language versions, same values; income minus expense equals NII in both periods (tested) | primary |
| M2 | Mandiri NIM | 4.21% (9M26), 4.59% (9M25) | 2026-09-30 / 2025-09-30 | same PDF | 2026-12-08 | Ratios table (labelled by position; table header does not say Individual or Consolidated). Basis cross-check: in the same table, 2026/2025 gross NPL 0.98%/1.03%, CIR 36.08%/43.05%, CAR 18.39%, ROE 23.62% match press figures quoted as bank-only (row M4) | primary, column mapping verified indirectly |
| M3 | Mandiri LDR | 91.20% (2026-09-30), 92.55% (2025-09-30) | as above | same PDF | 2026-12-08 | Ratios table. 91.20% also appears in the alm-basel3-liquidity-engine SOURCES balance-sheet row | primary |
| M4 | Cross-checks for M1-M3 | Interest income IDR 97.3 tn (+7.08% YoY), NII IDR 61.2 tn (+6.2% YoY); bank-only gross NPL 0.98% (from 1.03%), CIR 36.1% (from 43%), CAR 18.4%, ROE 23.6%; bank-only loans IDR 1,605.8 tn | 9M26 | https://keuangan.kontan.co.id/news/pendapatan-bunga-bank-mandiri-tumbuh-708-jadi-rp-973-triliun-pada-kuartal-iii-2026 ; https://katadata.co.id/finansial/korporasi/6adb72519e4aa/kinerja-bank-mandiri-menguat-di-q3-2026-kredit-dpk-dan-laba-naik | 2026-12-08 | article bodies | secondary (used only to cross-check, not as inputs) |
| B1 | BCA IRRBB NII-ratio denominator (projected income) and reported worst NII loss | `bca_irrbb_nii_base_2026h1.json`: consolidated projected income IDR 88,330,685 mn; reported max NII loss IDR 2,216,850 mn; ratio 2.51% | 2026-06-30 | https://www.bca.co.id/-/media/Feature/Report/File/S8/Laporan-Triwulan/2026/20260731-laporan-eksposur-risiko-dan-permodalan-juni-2026-ind.pdf (via alm-irrbb-repricing-engine `data/raw/bca_irrbb_headline_2026-06-30.csv`, row Consolidated NII_combined) | 2026-12-08 | "Pengungkapan Eksposur IRRBB", consolidated NII table | primary (value copied from the upstream repo's vendored raw file, which transcribes the BCA table) |
| M5 | Mandiri RIM (macroprudential intermediation ratio), bank-only | `mandiri_rim_2026q3_bank_only.json`: 88.08% | 2026-09-30 | https://www.bankmandiri.co.id/documents/38265486/0/Report+Bank+mandiri+consol+interim+30+September+2026+FINAL+++DS.pdf/9aebd8d9-ee6f-d0f7-58f6-6860f05d3991?t=1792770081500 | 2026-12-08 | Note 62B (liquidity risk): "RIM Bank Mandiri saja sebesar 88,08%" | primary |

## Regulatory limits (rows live in the upstream repos' SOURCES.md; reused here)

| id | parameter | value | source | location | primary/secondary |
|---|---|---|---|---|---|
| R1 | LCR minimum | 100% | POJK 42/POJK.03/2015 Pasal 2(4), as amended by POJK 19/2024; https://peraturan.go.id/files/ojk42-2015bt.pdf (see alm-basel3-liquidity-engine SOURCES row "POJK 42/POJK.03/2015") | Pasal 2(4) | primary, read through a summarising tool |
| R2 | NSFR minimum | 100% | POJK 50/POJK.03/2017 Pasal 2(4), as amended by POJK 20/2024; https://peraturan.go.id/files/ojk50-2017bt.pdf | Pasal 2(4) | primary, read through a summarising tool |
| R3 | EVE outlier threshold | 15% of Tier 1 | SEOJK 12/SEOJK.03/2018 Bagian IV.2 (BCBS SRP31 cross-check); https://www.ojk.go.id/id/regulasi/Documents/Pages/Penerapan-Manajemen-Risiko-Pengukuran-Risiko-Pendekatan-Standar-untuk-Risiko-Suku-Bunga-dalam-Banking-Book-bagi-Bank-Umum/seojk%2012-2018.pdf (see alm-irrbb-repricing-engine SOURCES) | Bagian IV.2 | primary |
| R4 | RIM target band, conventional banks | 84% to 94% | PADG No. 23 Tahun 2025 Pasal 7; https://www.bi.go.id/id/publikasi/peraturan/Documents/PADG_232025.pdf (kept at 84-94% by the BI Board meeting of 20-21 Oct 2026; see alm-basel3-liquidity-engine SOURCES) | Pasal 7 | primary |

## Not retrieved (see `docs/DATA_GAPS.md`)

| item | status |
|---|---|
| Mandiri interest income by earning-asset class; interest expense by funding class | not in the Q3 2026 publication; the long-form statements for Q3 2026 and any investor presentation were not found at the cutoff |
| Mandiri average balances or balances at 2025-09-30 by class | not retrievable (publication carries 31 Dec 2025 and 30 Sep 2026 columns; text extraction of the balance sheet was ambiguous) |
| BCA NII base at 2026-09-30 | BCA's consolidated IRRBB disclosure is semiannual |

## Design assumptions and fictional wording (not real-world figures)

| file | content |
|---|---|
| `data/processed/decisions_illustrative.yaml` | Decision wording and fictional owner roles. Contains no figures; every figure is a reference into U1-U3 |
| Upstream design assumptions | Liquidity (U3): daily outflow profile, retail and facility run-off multipliers, loan-renewal cut and TD Valas size (shock sizes and repo terms are sourced). FTP (U1): none for the TLP, which is now the PHEI AAA spread. IRRBB (U2): fictional case-bank scale, fixed-loan share, hike size and concession |
