# Refinery Crack Spread Analytics

Independent research prototype | synthetic margin scenarios and public refinery fundamentals

Compares a conventional gasoline-weighted 3:2:1 gross crack spread with an alternative distillate-heavy yield proxy. It is a transparent unit-conversion, margin-calculation and scenario-analysis exercise, not a live data feed, refinery valuation or trading signal.

## Methodology

All prices are normalized to USD per barrel (US cents per gallon × 42 / 100). The conventional 3:2:1 benchmark uses two barrels of gasoline (RBOB) and one of distillate (ULSD) per three barrels of crude. The alternative swaps the product weights. For each case, subtract the crude cost from the weighted mean product price.

- Conventional: (2 × gasoline + distillate) / 3 − crude.
- Distillate-heavy: (gasoline + 2 × distillate) / 3 − crude.
- The difference (alternative minus conventional) equals (distillate − gasoline) / 3.

Sources for the conventional definition and unit conversion:
- [CME Group: Trading Crack Spreads](https://www.cmegroup.com/articles/2024/trading-crack-spreads.html)
- [EIA: An introduction to crack spreads](https://www.eia.gov/TodayinEnergy/detail.php?id=1630)

The original prototype used the distillate-heavy weights under the conventional label. This maintenance revision corrects that ambiguity while retaining the alternative explicitly. Brent is used as an illustrative feedstock proxy; the conventional CME example uses WTI.

## Synthetic inputs and expected terminal margins

These round-number scenario assumptions are deliberately synthetic, not Bloomberg or exchange settlements, and are not current market prices. No proprietary vendor data is needed for the new code or tests.

| Scenario | Brent USD/bbl | ULSD US cents/gal | RBOB US cents/gal | Conventional USD/bbl | Distillate-heavy USD/bbl |
|---|---:|---:|---:|---:|---:|
| Baseline | 75 | 240 | 220 | 20.20 | 23.00 |
| Stress test | 115 | 500 | 320 | 44.60 | 69.80 |

The seeded correlated log-return paths are generated backward from these terminal prices using illustrative volatility and correlation assumptions. They are not observed history, forecasts, fitted stochastic models or statistically calibrated stress tests. Scenario day is an integer index, not a settlement date. Gross crack is not net refinery profit: operating costs, yield losses, quality differentials, delivery dates, hedging and basis risk are excluded.

## Real-data track: Gulf Coast refinery fundamentals (2025)

[Research brief](docs/eia_padd3_2025.md) · [Results JSON](results/eia_padd3_2025.json) · [Versioned source snapshot](data/eia_padd3_2025.json).

This separate descriptive module uses 52 Friday week-ending dates and 208 actual U.S. Energy Information Administration (EIA) survey-derived observations: PADD 3 refinery utilization, refiner net crude input, total gasoline stocks and distillate fuel oil stocks. The original XLS and official keyless bulk endpoints returned HTTP 403 in Actions. Instead, the 2025 values were manually transcribed from the four public EIA historical HTML tables (displayed release 16 December 2026; accessed 23 December 2026), with exact dates, values, source identifiers, units and links preserved. No raw HTML or successful automated ingestion is claimed. The attempted decade-long importer is not part of this release; no access controls were bypassed.

```bash
python -m unittest -v
python refinery_fundamentals.py --output outputs/fundamentals
```

The pipeline checks source metadata, the complete 52-week grid and numeric values, computes annual and quarterly unweighted means, extrema and adjacent one-week/four-week level changes, and verifies CSV round-trip consistency. All outputs are deterministic, with a SHA-256 fingerprint of the transcribed input. CI rebuilds twice and compares the published summary and brief. The historical table is a later vintage, not an archive of releases available on each original week; one year cannot establish seasonality. These data do not contain observed prices or crack spreads, and do not establish consumption, trading returns or forecasts.

Sources: [utilization](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s=W_NA_YUP_R30_PER), [crude input](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s=WCRRIP32), [gasoline stocks](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s=WGTSTP31), [distillate stocks](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s=WDISTP31), [EIA reuse policy](https://www.eia.gov/about/copyrights_reuse.php). Attribution: U.S. Energy Information Administration (December 16, 2026). No third-party price data redistributed. No endorsement.

## Reproduce

Python 3.10+.

```bash
python -m pip install -r requirements.txt
python -m unittest -v
python crack.py --mode both --output outputs
```

Optional arguments: `--days 250`, `--seed 42`. The default seeds differ by scenario. Each run writes a CSV and a clearly labeled PNG to the chosen output directory. Previously committed PNGs are legacy outputs from the earlier model and should not be used to interpret this revision. They are not regenerated by default.

Tests cover units, both formulas, input validation, price paths, deterministic scenarios and CLI output. Dependency ranges are not a lockfile; exact rendering and random-number streams may vary with library versions.
