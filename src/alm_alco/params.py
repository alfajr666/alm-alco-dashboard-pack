"""Constants and file locations. Regulatory limits live in data/processed/regulatory_limits.yaml
with citations; no invented internal limits."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
UPSTREAM_DIR = RAW / "upstream"
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"

AS_OF = "2026-11-30"
UPSTREAM_FILES = {
    "ftp": "alm-yield-curve-ftp_summary.json",
    "irrbb": "alm-irrbb-repricing-engine_summary.json",
    "liq": "alm-basel3-liquidity-engine_summary.json",
}
UPSTREAM_REPOS = {
    "ftp": "alm-yield-curve-ftp",
    "irrbb": "alm-irrbb-repricing-engine",
    "liq": "alm-basel3-liquidity-engine",
}
# Calibration bank and as-of date for each upstream engine (from the upstream summaries and
# their SOURCES.md files; see docs/METHODOLOGY.md section 2).
CALIBRATION = {
    "ftp": {
        "bank": (
            "No single bank: SBN curve 2026-11-30; "
            "Mandiri/BCA-scale proxies (secondary); TLP = PHEI AAA spread"
        ),
        "as_of": "2026-11-30",
    },
    "irrbb": {
        "bank": "BCA consolidated (IRRBB table 2026-06-30; book and Tier 1 2026-09-30)",
        "as_of": "2026-09-30",
    },
    "liq": {"bank": "Mandiri bank-only", "as_of": "2026-09-30"},
    "mandiri": {"bank": "Mandiri bank-only", "as_of": "2026-09-30"},
    "case": {
        "bank": (
            "Bank Nusantara Sejahtera (fictional): scaled-down BCA book in the P2 engine; "
            "fixed-loan share BRI 2026-09-30; hike = BI 2022-23 cycle"
        ),
        "as_of": "2026-09-30",
    },
}
PERIOD_MONTHS = 9
BP = 1e4
IDR_MN_PER_BN = 1000.0

BANNER = (
    "Illustrative scenario. Bank Nusantara Sejahtera is a composite fictional bank. Its metrics "
    "come from three separately calibrated engines (FTP: market data and Mandiri/BCA-scale "
    "proxies; IRRBB: BCA, with BRI's fixed-loan share; liquidity: Mandiri bank-only). They are "
    "not one bank's real figures. The bank, its committee and its characters are fictional."
)
