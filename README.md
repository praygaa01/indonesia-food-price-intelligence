# Indonesia Food Price Intelligence

Regional price volatility, seasonal trends and anomaly detection for 10 staple foods in 34 Indonesian provinces, from January 2018 to December 2026.

![National overview](reports/dashboard/1_national_overview.png)

## Executive summary

I built a Python pipeline and a five-page Power BI dashboard on about 798,000 daily price rows from Bank Indonesia.

- **Chillies are the least stable staple.** Cabai merah swings 11.1% in a typical week; rice moves 0.5%.
- **Prices are highest in the east.** Papua, Papua Barat and Maluku Utara are consistently above the median province.
- **Eid does not lift every price.** Beef and chicken rose before Eid in 9 of 9 years. Cabai merah rose in only 3 of 9.
- **Holiday data needs care.** Since 2023, 87-91% of public-holiday prices simply repeat the previous one, so I left holidays out.
- **Past instability is a weak predictor.** I tested an early-warning signal and report its limits openly.

**Skills shown:** data collection, data cleaning, time series analysis, anomaly detection, forecasting, data modelling, DAX, Power BI, automated tests.

## Business problem

Sudden food price increases hurt low-income households most, because food takes a larger share of their spending. Governments, distributors and retailers need to know which foods are unstable, where, and whether a jump is local or nationwide. National averages hide this, and on holidays they can be misleading.

## Questions

1. Which commodities are most volatile?
2. Which provinces have the highest and lowest prices?
3. Do prices rise around Ramadan, Eid and Christmas?
4. When did abnormal movements happen?
5. Can past patterns point to future instability?
6. Are movements national or regional?

## Dashboard

| Page | Preview |
|---|---|
| Commodity volatility | ![Volatility](reports/dashboard/2_commodity_volatility.png) |
| Regional price analysis | ![Regional](reports/dashboard/3_regional_analysis.png) |
| Seasonality and anomalies | ![Seasonality](reports/dashboard/4_seasonality_anomalies.png) |
| Forecast and early warning | ![Forecast](reports/dashboard/5_forecast_early_warning.png) |

Open `powerbi/indonesia_food_price_intelligence.pbip` in Power BI Desktop, set the `DataFolder` parameter to your own `data\processed\powerbi\` folder (keep the final backslash), then click **Refresh**.

## Data

| Source | Use |
|---|---|
| [PIHPS, Bank Indonesia](https://www.bi.go.id/hargapangan/) | Daily retail prices in traditional markets. Used for all results. |
| BPS (Statistics Indonesia) | Planned as a trend check and inflation adjustment. **Not used yet.** |

Price data is not included in this repository because PIHPS is marked all rights reserved. The scripts download it.

### Data dictionary

**`fact_price_daily`** (one row per commodity, province and day)

| Column | Meaning |
|---|---|
| `date` | Survey date, Monday to Friday |
| `province` | One of 34 provinces |
| `commodity` | One of 10 commodity groups |
| `price` | Rupiah per unit; empty if not reported |
| `unit` | PIHPS label (kg) |
| `data_source`, `retrieved_at` | PIHPS, and the download time |
| `is_holiday` | National holiday or collective leave |
| `is_suspected_carry_forward` | Holiday price identical to the previous one |
| `quality_flag` | ok, missing, suspicious or low_coverage |

**`fact_price_weekly`**: `week` (Monday), `commodity`, `province`, `price` (mean of usable days), `days` (number of usable days).

## Method

| Step | Approach |
|---|---|
| Cleaning | Flag doubtful prices, never silently delete them |
| Volatility | Standard deviation of weekly log changes in the median province |
| Seasonality | Weeks before and after each event compared with ordinary weeks; STL |
| Anomalies | Rolling robust z-score using past data only, with an IQR check |
| Forecasting | SARIMA against two simple baselines, tested on unseen 2026 data |

Details are in [methodology.md](reports/methodology.md).

## Findings and recommendations

| Finding | Recommendation |
|---|---|
| Chillies are least stable, and much of the movement is local | Monitor chillies weekly by province, not only nationally |
| Beef, chicken and eggs usually rise before Eid | Plan supply of these three ahead of Eid |
| Eggs rose before Christmas in 8 of 8 years | Review egg supply from November |
| Garlic moves most in step across provinces | Treat garlic as a national supply issue |
| SARIMA is only slightly better than "no change" for 7 of 10 commodities | Do not base decisions on the forecast alone |

These are patterns, not proof of cause. The full list, with hypotheses kept separate, is in [findings.md](reports/findings.md).

## Limitations

- Prices are nominal, not adjusted for inflation.
- PIHPS covers sampled cities, and does not separate the newer Papua provinces.
- Part of a regional gap may come from differences in quality.
- The PIHPS data labels cooking oil per kg, but its FAQ says per litre.
- Nine Eids and eight Christmases are a small sample.
- December 2026 is incomplete.

## How to reproduce (Windows)

Double-click in this order: `setup_and_test.bat`, `run_collection.bat` (about 20 minutes), `run_pipeline.bat`. Or run:

```
py -3 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest -q tests
.venv\Scripts\python src\access_test.py
.venv\Scripts\python src\data_collection.py
.venv\Scripts\python src\run_pipeline.py
```

To update, run the last two steps again. For a new year, change `END_YEAR` in `src/config.py`.

## Project structure

```
data/        raw and processed prices (local only), event and province tables
notebooks/   five explained notebooks, from exploration to anomalies
powerbi/     dashboard project (.pbip)
reports/     findings, methodology, result tables, dashboard pictures
src/         collection, cleaning, analysis and pipeline scripts
tests/       automated tests
```
