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

## Real-data track: Gulf Coast refinery fundamentals

Separately from the synthetic crack-spread scenarios, this module acquires four U.S. Energy Information Administration (EIA) weekly survey-derived PADD 3 series: refinery utilization, net crude input, total gasoline stocks and distillate stocks. The fixed 2016–2025 Friday grid has 522 expected weeks. The importer validates source-key identity, stores only the four original JSONL series records and SHA-256 hashes from the official keyless bulk PET.zip distribution, distinguishes reported missing values from absent weeks and computes one-week changes without filling gaps. Annual summaries are arithmetic means of observed weekly estimates, not official EIA annual aggregates.

Sources: [utilization](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s=W_NA_YUP_R30_PER), [crude input](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s=WCRRIP32), [gasoline stocks](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s=WGTSTP31), [distillate stocks](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s=WDISTP31); [EIA data reuse](https://www.eia.gov/about/copyrights_reuse.php). Attribution: U.S. Energy Information Administration, Weekly Petroleum Status Report, source download dates and hashes in quality.json. EIA historical spot quotes identify third-party Refinitiv data; they are not imported or redistributed here.

```bash
python -m pip install -r requirements.txt
python -m unittest -v
python refinery_fundamentals.py
python refinery_fundamentals.py --archive outputs/fundamentals/raw --output outputs/fundamentals-replay
```

The [EIA bulk facility](https://www.eia.gov/opendata/v1/bulkfiles.php) requires no key. The full ZIP is downloaded once into a bounded temporary file, streamed without extracting it, and discarded; only the four government survey records are retained. Series identity, frequency, source, copyright field and units must pass validation. The original XLS route failed HTTP 403; no access controls are bypassed. CI compares the regenerated weekly CSV byte-for-byte using the archived records. The weekly estimates are a retrieved historical vintage, not point-in-time publication vintages. This is not an observed price/crack-spread series, trading backtest or forecast. Stock levels and refinery inputs have different units and are not interchangeable. Archive outputs are retained in workflow artifacts subject to retention.

## Reproduce

Python 3.10+.

```bash
python -m pip install -r requirements.txt
python -m unittest -v
python crack.py --mode both --output outputs
```

Optional arguments: `--days 250`, `--seed 42`. The default seeds differ by scenario. Each run writes a CSV and a clearly labeled PNG to the chosen output directory. Previously committed PNGs are legacy outputs from the earlier model and should not be used to interpret this revision. They are not regenerated by default.

Tests cover units, both formulas, input validation, price paths, deterministic scenarios and CLI output. Dependency ranges are not a lockfile; exact rendering and random-number streams may vary with library versions.
