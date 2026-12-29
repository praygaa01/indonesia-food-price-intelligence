"""Project settings in one place. Other scripts import from here."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "pihps"
EXTERNAL_DIR = ROOT / "data" / "external"
REPORTS_DIR = ROOT / "reports"

PIHPS_URL = "https://www.bi.go.id/hargapangan/WebSite/TabelHarga/GetGridDataKomoditas"
USER_AGENT = "indonesia-food-price-intelligence/0.1 (student portfolio project)"
TIMEOUT_SECONDS = 90
PAUSE_SECONDS = 2  # wait between requests, to be polite to the server

START_YEAR = 2018
END_YEAR = 2026
EXPECTED_PROVINCES = 34
MARKET_TYPE_ID = 1  # 1 = Pasar Tradisional
DAILY_REPORT = 1    # 1 = Laporan Harian

# PIHPS commodity groups. The unit is the site's own label.
# NOTE: for Minyak Goreng the site's data says kg, but its FAQ says litre.
COMMODITIES = {
    "cat_1": ("Beras", "kg"),
    "cat_2": ("Daging Ayam", "kg"),
    "cat_3": ("Daging Sapi", "kg"),
    "cat_4": ("Telur Ayam", "kg"),
    "cat_5": ("Bawang Merah", "kg"),
    "cat_6": ("Bawang Putih", "kg"),
    "cat_7": ("Cabai Merah", "kg"),
    "cat_8": ("Cabai Rawit", "kg"),
    "cat_9": ("Minyak Goreng", "kg"),
    "cat_10": ("Gula Pasir", "kg"),
}

PROCESSED_DIR = ROOT / "data" / "processed"

# Cleaning rules
MIN_PROVINCES_PER_DAY = 25   # fewer reporting provinces = low coverage day
MIN_DAYS_PER_WEEK = 2        # a weekly price needs at least this many usable days
SUSPICIOUS_JUMP = 0.5        # a one-day log move this large that reverses at once is flagged

# Consumer basket weights shown in the PIHPS FAQ (BPS cost of living survey 2012).
# They are old, so the index is an indicator, not official inflation.
WEIGHTS = {
    "Beras": 3.81, "Daging Ayam": 1.20, "Telur Ayam": 0.67, "Daging Sapi": 0.59,
    "Minyak Goreng": 0.57, "Gula Pasir": 0.53, "Cabai Merah": 0.37,
    "Bawang Merah": 0.29, "Bawang Putih": 0.17, "Cabai Rawit": 0.13,
}
INDEX_BASE_YEAR = 2018
BIG_MONTHLY_MOVE = 0.10      # a "significant" month-on-month change

# Anomaly rules
ROBUST_Z = 3.5               # common cut-off for median/MAD z-scores
LEVEL_WINDOW = 26            # weeks of history for price level
CHANGE_WINDOW = 52           # weeks of history for weekly changes
MIN_MOVE = 0.05              # ignore moves under 5%, even if unusual

# "Dum" is a one-day placeholder row left in PIHPS on 15 December 2021, not a province.
NOT_PROVINCES = {"Dum"}
