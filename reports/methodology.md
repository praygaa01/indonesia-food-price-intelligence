# Methodology

## Source
Daily retail prices in traditional markets from PIHPS (Bank Indonesia), 10 commodity groups, 34 provinces, 1 January 2018 to 29 December 2026. Each commodity-year is saved unchanged before any processing.

## Cleaning
Nothing is silently deleted. Doubtful daily prices stay in `fact_price_daily` with a flag.

| Rule | Treatment |
|---|---|
| "Dum" listed as a province (4 prices, 15 Dec 2021) | Excluded: a placeholder row |
| `-` or empty | Kept as missing |
| National holiday or collective leave | Flagged; not used in weekly prices |
| Holiday price identical to the previous one | Flagged as suspected carry-forward |
| Fewer than 25 provinces reporting that day | Flagged as low coverage; not used in weekly prices |
| Price jumps over about 65% (log 0.5) and reverses the next day | Flagged as suspicious (27 cases); not used in weekly prices |
| Large move that lasts | Kept: treated as a real price movement |

**Weekly price:** mean of usable days, with at least two required.
**National price:** equal-weight mean of provinces, after filling province gaps of up to four weeks. It is not weighted by population. BI's national figure averages traders instead; monthly values correlate at 0.994 or higher.
**Food price index:** 2018 = 100, using the 2012 consumer basket weights in the PIHPS FAQ. It is an indicator, not official inflation.

## Analysis
- **Volatility:** standard deviation of weekly log price changes in the median province. CV is also reported, but it mixes long-term trend with instability.
- **Regional gap:** average difference from the median province in the same month.
- **Co-movement:** share of a province's weekly change explained by the average of all other provinces (R2).
- **Holidays:** average price 4-2 weeks before, 1 week before and 1-4 weeks after the event, against 8-5 weeks before. Results are compared with the same calculation for ordinary weeks.
- **STL:** weekly log prices, 52-week season, robust fitting. Eid moves through the calendar, so STL does not capture it.
- **Anomalies:** robust z-score (median and MAD) above 3.5 **and** a move of at least 5%. Levels use the previous 26 weeks and changes the previous 52. Future data is never used. An IQR check is recorded in `iqr_agrees`. Consecutive weeks count as one episode.
- **Scope:** Local below 20% of provinces, Multi-region 20-50%, Nationwide above 50%.
- **Forecasts:** one month ahead. SARIMA settings were chosen on 2025; January-November 2026 was the untouched test.
- **Early warning:** 8-week volatility above the 80th percentile of the previous 104 weeks, tested on 2025-2026.

## Limitations
- Prices are nominal, not adjusted for inflation.
- PIHPS covers sampled cities, not whole provinces, and does not separate the newer Papua provinces.
- Item quality can differ between cities, so part of a regional gap may be quality.
- For cooking oil, the site's data says kg and its FAQ says litre. Percentage results are unaffected.
- Nine Eids and eight Christmases are a small sample. With 90 event comparisons, some patterns will appear by chance.
- BPS data has not been used yet.
