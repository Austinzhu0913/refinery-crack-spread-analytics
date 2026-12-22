"""Offline, illustrative refinery gross-margin scenarios (USD per crude barrel)."""
import argparse
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# Deliberately synthetic inputs; not vendor quotes or historical observations.
# Units: Brent USD/bbl; ULSD and RBOB US cents/gal.
SCENARIOS = {
    "baseline": (75.0, 240.0, 220.0),
    "stress-test": (115.0, 500.0, 320.0),
}
STANDARD = (2, 1)  # gasoline, distillate
DISTILLATE_HEAVY = (1, 2)


def cents_gallon_to_barrel(price):
    """Convert US cents per US gallon to USD per barrel."""
    if not math.isfinite(price) or price < 0:
        raise ValueError("Product price must be finite and nonnegative")
    return price * 42 / 100


def gross_margin(crude, gasoline, distillate, weights=STANDARD):
    """Indicative gross margin, with all three prices in USD/bbl."""
    if not all(math.isfinite(p) and p >= 0 for p in (crude, gasoline, distillate)):
        raise ValueError("Prices must be finite and nonnegative")
    if len(weights) != 2 or any(not math.isfinite(w) or w < 0 for w in weights) or not math.isfinite(sum(weights)) or sum(weights) <= 0:
        raise ValueError("Product weights must be finite, nonnegative and sum to a positive value")
    g, d = weights
    return (g * gasoline + d * distillate) / (g + d) - crude


def generate_scenario(mode, days=250, seed=None):
    """Synthetic correlated paths ending at illustrative inputs; no forecast."""
    if mode not in SCENARIOS:
        raise ValueError("Unsupported scenario")
    if not isinstance(days, int) or isinstance(days, bool) or days < 1:
        raise ValueError("days must be a positive integer")
    crude, diesel_cents, gasoline_cents = SCENARIOS[mode]
    end = np.array([crude, cents_gallon_to_barrel(diesel_cents), cents_gallon_to_barrel(gasoline_cents)])
    rng = np.random.default_rng((42 if mode == "baseline" else 101) if seed is None else seed)
    vols = np.array([.28, .38, .32] if mode == "baseline" else [.45, .70, .50])
    corr = np.array([[1., .85, .82], [.85, 1., .78], [.82, .78, 1.]])
    shocks = (rng.standard_normal((days - 1, 3)) @ np.linalg.cholesky(corr).T) * vols / np.sqrt(252)
    paths = np.empty((days, 3))
    paths[-1] = end
    for t in range(days - 2, -1, -1):
        paths[t] = paths[t + 1] * np.exp(-shocks[t])
    if not np.isfinite(paths).all() or (paths <= 0).any():
        raise ValueError("Scenario produced nonfinite or nonpositive prices")
    df = pd.DataFrame(paths, columns=["Brent_bbl", "ULSD_bbl", "RBOB_bbl"])
    df.index.name = "scenario_day"
    df["standard_321"] = (2 * df.RBOB_bbl + df.ULSD_bbl) / 3 - df.Brent_bbl
    df["distillate_heavy"] = (df.RBOB_bbl + 2 * df.ULSD_bbl) / 3 - df.Brent_bbl
    return df


def export_scenario(mode, output_dir, days=250, seed=None):
    """Write reproducible CSV and clearly labeled illustrative chart."""
    df = generate_scenario(mode, days, seed)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / f"{mode}.csv"
    png_path = output_dir / f"crack_spread_{mode}.png"
    df.to_csv(csv_path, float_format="%.10f")
    fig, axes = plt.subplots(2, 1, sharex=True, figsize=(10, 6))
    df[["Brent_bbl", "ULSD_bbl", "RBOB_bbl"]].plot(ax=axes[0])
    df[["standard_321", "distillate_heavy"]].plot(ax=axes[1])
    axes[0].set_ylabel("USD / barrel")
    axes[1].set_ylabel("USD / crude barrel")
    axes[1].set_xlabel("Synthetic scenario day (not calendar date)")
    axes[1].axhline(0, color="gray", linewidth=.8)
    fig.suptitle(f"{mode}: illustrative synthetic scenario (not historical market data)")
    fig.tight_layout()
    fig.savefig(png_path, dpi=150)
    plt.close(fig)
    return csv_path, png_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["baseline", "stress-test", "both"], default="both")
    parser.add_argument("--days", type=int, default=250)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    for mode in ("baseline", "stress-test") if args.mode == "both" else (args.mode,):
        csv_path, png_path = export_scenario(mode, args.output, args.days, args.seed)
        print(f"{mode}: {csv_path}, {png_path}")


if __name__ == "__main__":
    main()
