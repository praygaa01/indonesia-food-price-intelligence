# Findings

Data: PIHPS, January 2018 to 29 December 2026. December 2026 is incomplete. Supporting tables are in `reports/tables/`.

## Executive summary
Chillies are Indonesia's least stable staple: their weekly price swings are about 20 times those of rice. Prices are consistently highest in Papua, Papua Barat and Maluku Utara. Beef, chicken and egg prices usually rise into Eid al-Fitr, but chilli prices usually do not. Egg prices rose before Christmas in all eight years studied.

## Observations

**1. Volatility.** Typical weekly movement: cabai merah 11.1%, cabai rawit 10.3%, bawang merah 5.9%, bawang putih 4.4%. Rice is lowest at 0.5%.

**2. Regions.** (Median across commodities. The dashboard shows the mean, so its figures differ slightly.) Papua is typically 28% above the median province, Papua Barat 21% and Maluku Utara 17%. Sulawesi Selatan (-10%), Jawa Timur (-9%) and Sulawesi Barat (-9%) are the lowest. Prices are least stable in Papua Barat, Gorontalo and Sulawesi Utara.

**3. Eid al-Fitr (nine years).** Final week before Eid against 5-8 weeks before:

| Commodity | Median change | Years it rose |
|---|---|---|
| Beef | +1.5% | 9 of 9 |
| Chicken | +2.9% | 9 of 9 |
| Eggs | +4.0% | 8 of 9 |
| Cabai merah | -12.8% | 3 of 9 |
| Cabai rawit | -13.0% | 4 of 9 |

Beef is the clearest case: only about 2% of ordinary weeks show a rise that large. The chicken rise is common in ordinary weeks too (27%).

**4. Christmas (eight years).** Eggs rose in 8 of 8 years (median +8.3%). Cabai rawit rose in 7 of 8 (median +14.5%).

**5. Abnormal movements.** 4,675 episodes were flagged; 18% of flagged province-weeks were nationwide. The broadest sudden moves were cooking oil in the week of 21 March 2022 (94% of provinces, median +18%) and garlic in the week of 3 February 2020 (85%, median +44%).

**6. National or regional?** Mixed. Other provinces explain 55% of a typical province's weekly garlic movement, about 40% for chillies and 13% for rice.

**7. Long-term change, 2018 to 2026 average.** Cabai rawit +76%, cooking oil +66%, cabai merah +59%, rice +37%, chicken +15%. The food price index averaged 136.5 in 2026 (2018 = 100).

**8. Can history predict instability?** Only weakly.
- Assuming next month's price equals this month's was hard to beat. SARIMA was better for 7 of 10 commodities, mostly by small margins, and worse for cabai rawit.
- After elevated volatility, a move above 10% followed in 31% of cases, against 24% otherwise. The signal caught only 24% of big moves, so it is a monitoring aid and not a reliable warning.

## Hypotheses (not tested here)
- Chilli swings may reflect harvest cycles, weather and short shelf life.
- High prices in eastern provinces may reflect transport cost and distance.
- The March 2022 oil jump may be linked to policy changes on cooking oil prices.
- The early 2020 garlic jump may be linked to import supply.

## Recommendations
- **Policymakers:** monitor chillies weekly and by province, since much of their movement is local. Watch garlic nationally.
- **Before Eid:** focus on beef, chicken and eggs. **Before Christmas:** focus on eggs and cabai rawit.
- **Distributors and retailers:** avoid fixed-price chilli commitments, and review egg supply from November.
- **Investigate first:** the oil and garlic events above, and persistent price gaps in Papua, Papua Barat and Maluku Utara.
