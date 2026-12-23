# Gulf Coast refinery fundamentals: 2025 snapshot
Independent descriptive research | 23 December 2026

Source: U.S. Energy Information Administration (16 December 2026 release displayed on the historical tables, accessed 23 December 2026). The 2025 weekly values were manually transcribed into the versioned source snapshot after the XLS and bulk downloads failed with HTTP 403. No raw HTML file is represented as saved. The four government survey series contain 52 common week-ending dates and 208 observations. No missing weeks or imputation within this pilot.

| Series | Unit | Mean | Minimum (week) | Maximum (week) |
|---|---|---:|---|---|
| utilization_pct | Percent | 92.346 | 79.1 (2025-01-24) | 97.8 (2025-12-26) |
| crude_input_kbpd | Thousand Barrels per Day | 8977.885 | 7868 (2025-01-24) | 9546 (2025-06-06) |
| gasoline_stocks_kbbl | Thousand Barrels | 83865.500 | 76580 (2025-10-31) | 91617 (2025-01-24) |
| distillate_stocks_kbbl | Thousand Barrels | 43210.981 | 37078 (2025-03-14) | 49685 (2025-12-26) |

## Quarterly descriptive means

| Quarter | Utilization (%) | Crude inputs (kb/d) | Gasoline stocks (kbbl) | Distillate stocks (kbbl) |
|---|---:|---:|---:|---:|
| Q1 | 86.700 | 8551.154 | 84974.692 | 40120.923 |
| Q2 | 93.538 | 9234.077 | 84951.615 | 42446.000 |
| Q3 | 95.369 | 9125.538 | 83292.615 | 44186.846 |
| Q4 | 93.777 | 9000.769 | 82243.077 | 46090.154 |

The quarterly numbers describe a single observed year, not a seasonal baseline. Weekly changes are differences in levels (percentage points for utilization), not returns. The first-to-last change compares 3 January with 26 December 2025, not a full calendar-year change measured from 2024 year-end.

## Provenance and limitations
One calendar year; no multi-year seasonality estimate, point-in-time vintage or financial price series. Unweighted means of weekly values are not official annual aggregates. Inventory changes are not consumption or trade flows. No trading signal, forecast or crack-spread backtest. Source table values transcribed, not independently downloaded raw workbooks.

Source snapshot SHA-256: `73374d36e788b4e2856bfc9f12e448b55b54208bfbfcddb2642896c56a631b0c`. Reproduce with `python refinery_fundamentals.py`.

- [Weekly Gulf Coast (PADD 3) Percent Utilization of Refinery Operable Capacity (Percent)](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s=W_NA_YUP_R30_PER)
- [Weekly Gulf Coast (PADD 3) Refiner Net Input of Crude Oil (Thousand Barrels per Day)](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s=WCRRIP32)
- [Weekly Gulf Coast (PADD 3) Ending Stocks of Total Gasoline (Thousand Barrels)](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s=WGTSTP31)
- [Weekly Gulf Coast (PADD 3) Ending Stocks of Distillate Fuel Oil (Thousand Barrels)](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s=WDISTP31)
- [EIA copyright and reuse policy](https://www.eia.gov/about/copyrights_reuse.php). No institutional endorsement.
